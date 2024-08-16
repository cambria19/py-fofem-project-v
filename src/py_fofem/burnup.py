import logging
import math
import numpy as np
from .datatypes import FuelloadInput, FuelComponent, ComponentInteraction, GlobalStatic, PointDynamic, Consumption, ConOutput, e_DuffType, Emission, EmissionFactor, Expanded_EmissionFactor, EmiOutput
from .sfi import consume_hershr_firstmin, consume_hershr
from .es_calc import populate_fic, calc_emissions, FireIntensityClass, save_consumed_amounts
import csv
from .utils import tpa_to_kisq, handle_litter_cases



# Run Burnup

def fire_intensity_bymass(amount_consumed, timestep_s):
    """
    Calculate Burn Intensity of a given volume of fuel (Tons acre-1) in kW m-2.

    Parameters
    ----------
    amount_consumed : float
        The amount of fuel consumed in Tons per acre.
    timestep_s : float
        The time step in seconds.

    Returns
    -------
    float
        The burn intensity in kW m-2.
        
    Notes
    -----
     A = heat content BTU/lb
     B = convert tons to lb
     C = convert ft2 to acre
     D = convert min to sec
     E = convert BTU/ft2/sec to kW/m2
    """
    a = 8000
    b = 2000
    c = 43560
    d = timestep_s
    e = 11.35
    f = a * b / c / d * e
    f = f * amount_consumed
    return f



def consume_duff(available_duff_load, consumption_rate, time_sec):
    """
    Calculate the Duff Consumed per time step in Kg m-2 s-1. This also adjusts the total Duff remaining to be consumed.

    Parameters
    ----------
    available_duff_load : float
        The available duff load in Kg m-2.
    consumption_rate : float
        The rate of duff consumption in Kg m-2 s-1.
    time_sec : float
        The time step in seconds.

    Returns
    -------
    tuple
        The amount of duff consumed and the remaining available duff load.
    """
    
    if available_duff_load == 0:  # no duff left
        amount_consumed =  0
    if consumption_rate == 0:  # nothing being consumed
        amount_consumed = 0
    
    amount_consumed = consumption_rate * time_sec

    if available_duff_load >= amount_consumed:  # check if there is enough left to consumed
        available_duff_load = available_duff_load - amount_consumed  # reduce total 
    else:  # not enough left so consumed the rest
        amount_consumed = available_duff_load
        available_duff_load = 0
    return amount_consumed, available_duff_load


def calc_fire_intensity(all_fuels, interactions:ComponentInteraction, con_per_dt:Consumption, sim_params:GlobalStatic):
    # Computes site avg fire intensity given the burning rates of all interacting pairs of fuel components [ wodot ], the mineral ash content of 
    # each component [ ash ] , and heat of combustion value [ htval ] of each component.
    # fire intensity is in kW / sq m , while htval is in J / kg.
    # fint( component ) is the correction to fire intensity to adjust the intensity level to be the local value where the component is burning.
    """
    Computes site average fire intensity given the burning rates of all interacting pairs of fuel components (wodot), the mineral ash content of 
    each component, and heat of combustion value of each component.
    Fire intensity is in kW / sq m , while combustion heat is in J / kg.
    fint is the correction to fire intensity to adjust the intensity level to be the local value where the component is burning.

    Parameters
    ----------
    all_fuels : list
        A list of all fuel components.
    interactions : ComponentInteraction
        An instance of the ComponentInteraction class, containing the interactions between fuel components.
    con : Consumption
        An instance of the Consumption class, containing the consumption rates of fuel components.
    sim_params : GlobalStatic
        An instance of the GlobalStatic class, containing the global static parameters.

    Returns
    -------
    float
        The average fire intensity in kW / sq m.
    """ 
    
    total_flaming = 0
    total_smoldering = 0
    fi_sum = 0
    interaction_index = 0 
    
    if con_per_dt.fi_fudgefac1 != 0:                                   # A kludge to save what the    
          interactions.wodot[0]= con_per_dt.fi_fudgefac1               # 'Start' function was trashing
          con_per_dt.fi_fudgefac1 = 0                                  # This will only happen on the first time step 
    if con_per_dt.fi_fudgefac2 != 0:                              
          interactions.wodot[1]= con_per_dt.fi_fudgefac2
          con_per_dt.fi_fudgefac2 = 0
           
    fi_class = FireIntensityClass(all_fuels)
    
    for i, fuel_component in enumerate(all_fuels): #loop through fuel components
        row_length = i + 2  #each 'row' contains i+2 elements (i+1 elements plus 'alone' element)
        component_con_noduff = sum(interactions.wodot[interaction_index + 1 : interaction_index + row_length]) #sum dry loading loss rate of larger component for all interactions
        component_con = component_con_noduff + interactions.wodot[interaction_index]
        component_fireintensity = (1.0 - sim_params.ash) * sim_params.combustion_heat * component_con * 1e-03 #non ash fuel * heat of combustion * comsumption rate * 1e-3
                
        if fuel_component.area > 1e-8: 
            fuel_component.fint = component_fireintensity / fuel_component.area - component_fireintensity  # fint = correction to fi to compute local intensity that may be different due to i burning
        else: 
            fuel_component.fint = 0
            
        if component_con_noduff > 0.0:
            local_fire_intensity = ((component_con_noduff / component_con) * fuel_component.fint)
        else:
            local_fire_intensity = 0
        # smoldering or flaming decision
        if local_fire_intensity >= 15 / fuel_component.area - 15:  # 15 KW m-2 is switch
            total_flaming = total_flaming + component_con_noduff
            phase = "F"
        else:
            total_smoldering = total_smoldering + component_con_noduff
            phase = "S"

        populate_fic(fuel_component.sigma, fuel_component.dendry, component_fireintensity, local_fire_intensity, component_con_noduff, phase, fi_class)
        fi_sum = fi_sum + component_fireintensity #total fire intensity for all components
        interaction_index = interaction_index + row_length

    return fi_sum, fi_class


def calc_fire_env_temp(fire_intensity, r, tamb):
    """
    Calculate the fire environment temperature.

    Parameters
    ----------
    fire_intensity : float
        The fire intensity in kW / square meter.
    r : float
        The dimensionless mixing parameter.
    tamb : float
        The ambient temperature in Kelvins.

    Returns
    -------
    float
        The fire environment temperature.
    """
    err = 1.0e-04
    aa = 20.0

    if fire_intensity != 0: # check because this would do a divide by 0
        term = r / (aa * fire_intensity)
    else:
        term = 0
    rlast = r
    while True:
        den = 1.0 + term * (rlast + 1.0) * (rlast * rlast + 1.0)
        rnext = 0.5 * (rlast + 1.0 + r / den)
        test = math.fabs(rnext - rlast)

        if test < err:
            fire_env_temp = rnext * tamb
            break

        rlast = rnext

    return fire_env_temp





def ff(x, fire_env_temp, ignition_temp, tamb):
    """
    Get factor required for predicting ignition time.

    Parameters
    ----------
    x : float
        The variable x.
    fire_env_temp : float
        The fire environment temperature.
    ignition_temp : float
        The ignition temperature.
    tamb : float
        The ambient temperature in Kelvins.

    Returns
    -------
    float
        The factor required for predicting ignition time.
    """
    a03 = -1.3371565
    a13 = 0.4653628
    a23 = -0.1282064

    b03 = a03 * (fire_env_temp - ignition_temp) / (fire_env_temp - tamb)
    return b03 + x * (a13 + x * (a23 + x))


def calc_ignition_time(drying_temp, ignition_temp, fire_env_temp, cond, capacity, fmois, density, hbar, tamb):
    """
    Predicts time of ignition in seconds.

    Parameters
    ----------
    drying_temp : float
        The fuel temperature at start of drying in Kelvins.
    ignition_temp : float
        The fuel surface temperature at ignition in K
    fire_env_temp : float
        The fire environment temperature in K
    cond : float
        The fuel ovendry thermal conductivity in W / m K
    capacity : float
        The fuel ovendry specific heat capacity in J / kg K
    fmois : float
        The fuel moisture in fraction dry weight.
    density : float
        The fuel density in kg / cu m.
    hbar : float
        effective film heat transfer coefficient in W / sq m K.
    tamb : float
        The ambient temperature in Kelvins.
        
    Returns
    -------
    float
        The time of ignition in seconds.
    """
    
    pinv = 2.125534
    heat_vap = 2.177e06
    wet_capacity = 4186.0
    conc = 4.27e-04

    xlo = 0.0
    xhi = 1.0

    for count in range(10000):
        xav = 0.5 * (xlo + xhi)
        fav = ff(xav, fire_env_temp, ignition_temp, tamb)

        if abs(fav) > 1e-8:
            if fav < 0.0:
                xlo = xav
            if fav > 0.0:
                xhi = xav
        elif xlo == 1 and xhi == 1:
            logging.warning("TIgnite loop forced stop, not on its own")
            break
        else:
            break
    if xav == 0:
        beta = 0
    else:
        beta = pinv * (1.0 - xav) / xav
    wet_conductivity = cond + conc * density * fmois
    dt_dry = drying_temp - tamb
    dt_ignition = ignition_temp - tamb
    ratio = (heat_vap + wet_capacity * dt_dry) / (capacity * dt_ignition)
    rhoc = density * capacity * (1.0 + fmois * ratio)
    ignition_time = math.pow(beta / hbar, 2) * wet_conductivity * rhoc

    return ignition_time


def calc_heatflux(dia, fire_env_temp, surf_temp, cond, u, d):
    """
    Given horizontal windspeed u at height d [top of fuelbed], cylindrical
    fuel particle diameter dia, fire environment temperature, and mean
    surface temperature, returns film heat transfer coefficient
    hfm and an "effective" film heat transfer coefficient including radiation
    heat transfer, hbar.  Using the wood's thermal conductivity, cond, the
    modified Nusselt number [ enu ] used to estimate onset of surface drying
    is returned as well.

    Parameters
    ----------
    dia : float
        The diameter of the fuel particle.
    fire_env_temp : float
        The fire environment temperature.
    surf_temp : float
        The mean surface temperature.
    cond : float
        The wood's thermal conductivity.
    u : float
        The horizontal windspeed at height d.
    d : float
        The height of the top of the fuelbed.

    Returns
    -------
    tuple
        The film heat transfer coefficient (hfm), the "effective" film heat transfer coefficient including radiation heat transfer (hbar), and the modified Nusselt number (enu).
    """
    g = 9.8  # gravity
    vis = 7.5e-5
    a = 8.75e-3
    b = 5.75e-5
    rad = 5.67e-08
    fmfac = 0.382
    hrad_factor = 0.5

    
    if dia > b:
        v = math.sqrt((u * u) + (0.53 * g * d))
        re = (v * dia) / vis
        enu_air = 0.344 * math.pow(re, 0.56)
        cond_air = a + (b * fire_env_temp)
        fac = math.sqrt(abs(fire_env_temp - surf_temp) / dia)
        hfmin = fmfac * math.sqrt(fac)
        hfm = max(((enu_air * cond_air) / dia), hfmin)
    else:
        hfm = 0

    radient_heat_transfer = hrad_factor * rad * (fire_env_temp + surf_temp) * ((fire_env_temp**2) + (surf_temp**2)) 
    hbar = hfm + radient_heat_transfer
    enu = (hbar * dia) / cond
    return (hfm, hbar, enu)


def calc_time_till_drying(enu, theta):
    """
    Given a Nusselt number (actually Biot number = h D / k) and the dimensionless temperature rise required for the start
    of surface drying (theta), returns the dimensionless time (tau) needed to achieve it. The time is given multiplied by thermal
    diffusivity and divided by radius squared. Solution by binary search.

    Parameters
    ----------
    enu : float
        The Nusselt number.
    theta : float
        The dimensionless temperature rise required for the start of surface drying.

    Returns
    -------
    float
        The dimensionless time required to achieve the dimensionless temperature rise.
    """
    p = 0.47047
    xl = 0
    xh = 1
    for n in range(0, 15):
        xm = 0.5 * (xl + xh)
        if get_drytime_fac(xm, theta) < 0:
            xl = xm
        else:
            xh = xm
    x = (1 / xm - 1) / p
    tau = (0.5 * x / enu) ** 2
    return tau


def get_drytime_fac(h, theta):
    """
    Get factor required to calculate the dimensionless time until drying starts.

    Parameters
    ----------
    h : float
        The variable h.
    theta : float
        The dimensionless temperature rise required for the start of surface drying.

    Returns
    -------
    float
        The factor required to calculate the dimensionless time until drying starts.
    """
    a = 0.7478556
    b = 0.4653628
    c = 0.1282064
    return h * (b - h * (c - h)) - (1.0 - theta) / a



# Subroutines of Start
def adjust_drytime(interaction_index, fire_env_temp, mean_surface_temp, theta, wet_cond, fuel_component:FuelComponent, interactions:ComponentInteraction, env_var:PointDynamic, sim_params:GlobalStatic):
    """
    Estimate the time when a fuel component will start to experience surface drying.

    Parameters
    ----------
    interaction_index : int
        The index of the interaction matrices.
    fire_env_temp : float
        The fire environment temperature in K.
    mean_surface_temp : float
        The mean surface temperature in K.
    theta : float
        The dimensionless temperature rise required for the start of surface drying.
    wet_cond : float
        The thermal conductivity of moist fuel.
    fuel_component : FuelComponent
        An instance of the FuelComponent class, containing the fuel component data.
    interactions : ComponentInteraction
        An instance of the ComponentInteraction class, containing the interactions between fuel components.
    env_var : PointDynamic
        An instance of the PointDynamic class, containing the environmental variables at a specific point in time.
    sim_params : GlobalStatic
        An instance of the GlobalStatic class, containing the global static parameters.
    
    Returns
    -------
    float
        The time when a fuel component will start to experience surface drying.
    """
    hf, hb, en = calc_heatflux(interactions.diam[interaction_index], fire_env_temp, mean_surface_temp, wet_cond, env_var.u, env_var.d)
    # hf = film heat transfer coefficient
    # hb = "effective" film heat transfer coefficient including radiation heat transfer
    # en = themodified Nusselt number used to estimate onset of surface drying
    time_till_drying = calc_time_till_drying(en, theta) #dimentionless time required to acheive dimensionless temperature rise required for the start of drying
    wet_capacity = sim_params.dry_htcapacity + fuel_component.fmois * sim_params.h2o_htcapacity #heat capacity of wet fuel component
    fac = ((0.5 *interactions.diam[interaction_index]) ** 2 / wet_cond) * fuel_component.dendry * wet_capacity #account for changing fac as drying occurs
    drying_start_time = fac * time_till_drying #acount for change in time required for drying as the heat capacity and conductivity of the wood change as it dries. 
    return drying_start_time

def get_time_to_ignition(dt, fire_env_temp, interaction_index, fuel_component:FuelComponent, interactions:ComponentInteraction, sim_params:GlobalStatic, env_var:PointDynamic):
    """
    Estimate the time until ignition in seconds including drying and ignition delay.

    Parameters
    ----------
    dt : float
        The time step.
    fire_env_temp : float
        The fire environment temperature in K.
    interaction_index : int
        The index of the interaction matrix.
    fuel_component : FuelComponent
        An instance of the FuelComponent class, containing the fuel component data.
    interactions : ComponentInteraction
        An instance of the ComponentInteraction class, containing the interactions between fuel components.
    sim_params : GlobalStatic
        An instance of the GlobalStatic class, containing the global static parameters.
    env_var : PointDynamic
        An instance of the PointDynamic class, containing the environmental variables at a specific point in time.

    Returns
    -------
    float
        The time until ignition in seconds.
    """
    surf_temp = 0.5 * (sim_params.dry_temp + fuel_component.tpig) #surface temperature = average surface drying temp and ignition temp
    hf, hb, en = calc_heatflux(interactions.diam[interaction_index], fire_env_temp, surf_temp, sim_params.dry_cond, env_var.u, env_var.d) 
    # hf = film heat transfer coefficient
    # hb = "effective" film heat transfer coefficient including radiation heat transfer
    # en = themodified Nusselt number used to estimate onset of surface drying)
    # u = wind speed 
    # d = fuelbed height
    interactions.tcum[interaction_index]  = max((fire_env_temp - surf_temp) * (dt-interactions.tdry[interaction_index]), 0.0) 
    interactions.qcum[interaction_index]  = hb * interactions.tcum[interaction_index] #cumulative heat input to larger of pair , J / sq m 
    dt_ignition = calc_ignition_time( sim_params.dry_temp, fuel_component.tpig, fire_env_temp, sim_params.dry_cond, sim_params.dry_htcapacity, fuel_component.fmois, fuel_component.dendry, hb, env_var.tamb)
    return interactions.tdry[interaction_index] + dt_ignition 

def get_burn_rate_factor(fuel_component:FuelComponent, sim_params:GlobalStatic):
    """
    Calculate the empirical burn rate factor (J/cu m -K).

    Parameters
    ----------
    fuel_component : FuelComponent
        An instance of the FuelComponent class, containing the fuel component data.
    sim_params : GlobalStatic
        An instance of the GlobalStatic class, containing the global static parameters.

    Returns
    -------
    float
        The empirical burn rate factor.
    """
    fuel_component.alfa = sim_params.dry_cond / (fuel_component.dendry * sim_params.dry_htcapacity) # dry thermal diffusivity of component , sq m / s
    delm = 1.67 * fuel_component.fmois                  # effect of moisture on burning rate (scale factor)
    component_heat = fuel_component.dendry / 446.0      # effect of componant mass density (empirical)
    return component_heat * 2.01e06 * (1.0 + delm)      # normalize out driving temperature difference to average value of experiments used to find above constants
    
def calc_burning_rates(dt, fire_env_temp, rindef, amount_consumed, all_fuels:list, fuel_component:FuelComponent, interactions:ComponentInteraction, env_var:PointDynamic, sim_params:GlobalStatic, con_per_dt:Consumption):
    """
    Go through all component pairs and establish burning rates (wodot) in kg m-2 s-1 and amount consumed (WOO). For all components that are ignited, extrapolate to end of timestep dt.

    Parameters
    ----------
    dt : float
        The time step.
    fire_env_temp : float
        The fire environment temperature in K.
    rindef : float
        The index of the interaction.
    amount_consumed : float
        The amount of fuel consumed.
    all_fuels : list
        A list of all fuels.
    fuel_component : FuelComponent
        An instance of the FuelComponent class, containing the fuel component data.
    interactions : ComponentInteraction
        An instance of the ComponentInteraction class, containing the interactions between fuel components.
    env_var : PointDynamic
        An instance of the PointDynamic class, containing the environmental variables at a specific point in time.
    sim_params : GlobalStatic
        An instance of the GlobalStatic class, containing the global static parameters.
    con : Consumption
        An instance of the Consumption class, containing the consumption data.
        
    Returns:
    --------
    float
        The amount of fuel consumed.
    """
    interaction_index = 0
    for i, fuel_component in enumerate(all_fuels): #loop through fuel components
        row_length = i + 2
        if fuel_component.flit == 0.0: #not ignited
            for j in range(row_length):
                interactions.ddot[interaction_index] = 0.0    # diameter reduction rate , larger of pair , m / s
                interactions.tout[interaction_index] = rindef # burnout time of larger component of pairs
                interactions.wodot[interaction_index] = 0.0   # dry loading loss rate for larger of pair
                interaction_index = interaction_index + 1
        else: #ignited
            surf_temp = sim_params.char_temp # surface temp is char temp
            for j in range(row_length):
                hf, hb, en = calc_heatflux(interactions.diam[interaction_index], fire_env_temp, surf_temp, sim_params.dry_cond, env_var.u, env_var.d)
                # hf = film heat transfer coefficient
                # hb = "effective" film heat transfer coefficient including radiation heat transfer
                # en = themodified Nusselt number used to estimate onset of surface drying) 
                interactions.qdot[interaction_index][0] = hb * max((fire_env_temp - surf_temp), 0.0) # history ( post ignite ) of heat transfer rate 
                burn_time = dt - interactions.tign[interaction_index] # time since ignition
                interactions.acum[interaction_index] = (sim_params.dry_cond / hb) ** 2 * burn_time # heat pulse area for historical rate averaging
                interactions.ddot[interaction_index] = interactions.qdot[interaction_index][0] * fuel_component.work # diameter reduction rate, larger of pair (m/s)
                interactions.tout[interaction_index] = interactions.diam[interaction_index] / interactions.ddot[interaction_index]       # time burned out is diameter/diameter reduction rate
                dia_next = max(0.0, (interactions.diam[interaction_index] - burn_time * interactions.ddot[interaction_index])) # new diameter = old diameter - time since ignition * diameter reduction rate
                w_next = interactions.WOO[interaction_index] * ((dia_next / interactions.diam[interaction_index]) ** 2) # update fuel load
                interactions.wodot[interaction_index] = (interactions.WOO[interaction_index] - w_next) / burn_time # dry loading loss rate for larger of pair
                interactions.diam[interaction_index] = dia_next # set new diameter
                amount_consumed = amount_consumed + (interactions.WOO[interaction_index] -  w_next) # consumed woody fuels and litter
                interactions.WOO[interaction_index] = w_next # set new dry loading of ignition pairs
            
                df = 0.0
                if dia_next <= 0.0: # no fuel left
                    df = interactions.xmat[interaction_index] # consolidated interaction matrix
                    if interaction_index == 0:
                        con_per_dt.fi_fudgefac1 = interactions.wodot[interaction_index]
                    elif interaction_index == 1:
                        con_per_dt.fi_fudgefac2 = interactions.wodot[interaction_index]
                    interactions.wodot[interaction_index] = 0
                    interactions.ddot[interaction_index] = 0

                fuel_component.flit -= df #update fraction of each component currently alight
                fuel_component.fout += df #update fraction of each component currently gone out
                interaction_index = interaction_index + 1
        
    return amount_consumed
    
def start(all_fuels, dt, interactions:ComponentInteraction, env_var:PointDynamic, sim_params:GlobalStatic, con:Consumption):
    """
    Initialize time varying quantities and make first estimate of drying times for all components. This is the first time step of the BURNUP model.
    The diameter reduction rate of fuel component i is given by the product of the rate of heat transfer to it, 
    per unit surface area, and the quantity work(i).

    Parameters
    ----------
    all_fuels : list
        A list of all fuel components.
    dt : float
        The time step.
    interactions : ComponentInteraction
        An instance of the ComponentInteraction class, containing the interactions between fuel components.
    env_var : PointDynamic
        An instance of the PointDynamic class, containing the environmental variables at a specific point in time.
    sim_params : GlobalStatic
        An instance of the GlobalStatic class, containing the global static parameters.
    con : Consumption
        An instance of the Consumption class, containing the consumption data.

    Returns
    -------
    float
        0
    """
    amount_consumed = 0
    for i, fuel_component in enumerate(all_fuels): # loop through fuel components
        burn_rate_factor =  get_burn_rate_factor(fuel_component, sim_params)
        fuel_component.work = 1.0 / (255.0 * burn_rate_factor) 
    
    #make first estimate of drying times for all componants, these times are usually brief and make litte or no difference
    r = env_var.r0 + 0.25 * env_var.dr                              # calc mixing parameter r where r = min r + (max r - min r) = max r
    fire_env_temp = calc_fire_env_temp(env_var.fire_intensity, r, env_var.tamb) # calc temp of fire environment 
    surf_temp = env_var.tamb                                        # surface temperature is ambient temperature

    if fire_env_temp <= (sim_params.dry_temp + 10.0): #check if the fire environment temp is hotter (by 10 K) than the temp where all fuel componants start drying
        logging.critical("Fire not hot enough to dry fuel")
        return 1            #stop, fire cannot dry fuel

    theta = (sim_params.dry_temp - surf_temp) / (fire_env_temp - surf_temp) #calc theta, the dimensionless temperature rise required for the start of surface drying
    tx = 0.5 * (surf_temp + sim_params.dry_temp) #average between surface temp and temp required for all fuel componants to start drying

    interaction_index = 0
    for i, fuel_component in enumerate(all_fuels): #loop through fuel components
        conwet = sim_params.dry_cond + 4.27e-04 * fuel_component.dendry * fuel_component.fmois #thermal conductivity of component adjusted for moisture
        row_length = i + 2
        for j in range(0, row_length):
            interactions.tdry[interaction_index] = adjust_drytime(interaction_index, fire_env_temp, tx, theta, conwet, fuel_component, interactions, env_var, sim_params) #save dimentionless time required to acheive dimensionless temperature rise required for the start of drying
            
            # Next, determine which componants are alight in spreading fire
            if interactions.tdry[interaction_index] >= dt: #check if the the time required for the start of drying is longer than a timestep
                continue
            if  fire_env_temp <= (fuel_component.tpig + 10.0): #check if fire env temp has reached temp of ignition
                continue
    
            dt_ignition = get_time_to_ignition(dt, fire_env_temp, interaction_index, fuel_component, interactions, sim_params, env_var)
            interactions.tign[interaction_index] = 0.5 * dt_ignition
            if dt > dt_ignition:
                fuel_component.flit = fuel_component.flit + interactions.xmat[interaction_index]
            interaction_index = interaction_index + 1
            
    num_components_lit = 0
    dt_ignition = sim_params.rindef
    
    #determine minimum ignition time and verify ignition exists
    interaction_index = 0
    for i, fuel_component in enumerate(all_fuels): #loop through fuel components
        if fuel_component.flit > 0.0: #check if fraction of each component currently alight is greater than 0
            num_components_lit += 1
        row_length = i + 2
        for j in range(0, row_length):
            dt_ignition = min(dt_ignition, interactions.tign[interaction_index])
            interaction_index = interaction_index + 1

    if num_components_lit == 0:
        logging.critical("START ignites no fuel")
        return 1  # stop, START ignites no fuel

    # deduct time to ignition from all time estimates, resetting time origin
    interaction_index = 0
    for i, fuel_component in enumerate(all_fuels): #loop through fuel components
        row_length = i + 2
        for j in range(0, row_length):
            if interactions.tdry[interaction_index] < sim_params.rindef:
                interactions.tdry[interaction_index] -= dt_ignition
            if interactions.tign[interaction_index] < sim_params.rindef:
                interactions.tign[interaction_index] -= dt_ignition
            interaction_index = interaction_index + 1
                
    amount_consumed = calc_burning_rates(dt, fire_env_temp, sim_params.rindef, amount_consumed, all_fuels, fuel_component, interactions, env_var, sim_params, con)
    return 0


# Subroutines of Step
def get_preignite_params(i, j, duff_fi, env_var:PointDynamic, interacting_component:FuelComponent):
    """
    Set mixing ratio and fire intensity for a given component interaction scenario.

    Parameters
    ----------
    i : int
        The index of the current fuel component.
    j : int
        The index of the interacting fuel component.
    duff_fi : float
        The fire intensity of the duff.
    env_var : PointDynamic
        An instance of the PointDynamic class, containing the environmental variables at a specific point in time.
    interacting_component : FuelComponent
        An instance of the FuelComponent class, representing the interacting fuel component.

    Returns
    -------
    float
        The mixing ratio.
    float
        The fire intensity.
    """
    if j == 0: # Interacts with duff, not other components
       r = env_var.r0
       fire_intensity = env_var.fire_intensity + duff_fi
    elif (i + 1) == j: # Interacts with self
       r = env_var.r0
       fire_intensity = env_var.fire_intensity
    else: # Interacts with components smaller than itself
       r = env_var.r0 + 0.5 * interacting_component.flit * env_var.dr
       fire_intensity = env_var.fire_intensity + interacting_component.flit * interacting_component.fint
    return r, fire_intensity

def calc_mean_heatflux(interaction_index, tnext, dt, fire_intensity, r, tamb, diameter, surf_temp, ignition_time, tifi, fuel_component:FuelComponent, interactions:ComponentInteraction, env_var:PointDynamic, sim_params:GlobalStatic):
    """
    Calculate average heat transfer per second J m-2 s-1.

    Parameters
    ----------
    interaction_index : int
        The index of the current interaction.
    tnext : float
        The next at the start of the next timestep.
    dt : float
        The time step.
    fire_intensity : float
        The fire intensity.
    r : float
        The mixing ratio.
    tamb : float
        The ambient temperature in K.
    diameter : float
        The diameter of the fuel component.
    surf_temp : float
        The surface temperature of the fuel component in K.
    ignition_time : float
        The time of ignition in s.
    tifi : float
        The end of the ignition phase in s.
    fuel_component : FuelComponent
        An instance of the FuelComponent class, representing the current fuel component.
    interactions : ComponentInteraction
        An instance of the ComponentInteraction class, containing the interactions between fuel components.
    env_var : PointDynamic
        An instance of the PointDynamic class, containing the environmental variables at a specific point in time.
    sim_params : GlobalStatic
        An instance of the GlobalStatic class, containing the global static parameters.
    """
    fire_env_temp = calc_fire_env_temp(fire_intensity, r, tamb)
    hf, hb, en = calc_heatflux(diameter, fire_env_temp, surf_temp, sim_params.dry_cond, env_var.u, env_var.d)
    heatflux = hb * max(fire_env_temp - surf_temp, 0.0) # heat transfer rate
    ignition_timing = max(ignition_time, tifi) # time of ignition or end of ignition phase
    nspan = max(1, round((tnext - ignition_timing) / dt))  # number of timesteps since ignition
    if nspan <= sim_params.maxstep: 
        interactions.qdot[interaction_index][nspan-1] = heatflux
    else:
        for mu in range(2, sim_params.maxstep + 1):
            interactions.qdot[interaction_index][mu-2] = interactions.qdot[interaction_index][mu-1]
        interactions.qdot[interaction_index][sim_params.maxstep-1] = heatflux
    interactions.acum[interaction_index] = interactions.acum[interaction_index] + ((sim_params.dry_cond / hb)**2 * dt) #heat pulse area for historical rate averaging
    tav1 = tnext - ignition_time
    tav2 = interactions.acum[interaction_index] / fuel_component.alfa 
    tav3 = (diameter / 4.0)**2 / fuel_component.alfa
    tavg = tav1
    if tav2 < tavg: 
        tavg = tav2
    if tav3 < tavg:
        tavg = tav3 
    index = min(nspan, sim_params.maxstep);  
    qdsum = 0.0 
    tspan = 0.0 # amount of time passed since ignition
    deltim = dt 
    for index in range(min(nspan, sim_params.maxstep)-1, -1, -1):
        if index == 0:  
            deltim = tnext - tspan - ignition_time #alone case
        if (tspan + deltim) >= tavg:
            deltim = tavg - tspan
        qdsum = qdsum + (interactions.qdot[interaction_index][index] * deltim) #sum of heat energy since ignition
        tspan = tspan + deltim
        if tspan >= tavg:
            break
        
    return max(0.0, qdsum / tspan) #average heat/second


def drying_not_burning(i, j, interaction_index, dt, tnext, tnow, drying_time, duff_fi, rindef, amount_consumed, env_var:PointDynamic, fuel_component:FuelComponent, interacting_component:FuelComponent, interactions:ComponentInteraction, sim_params:GlobalStatic):
    """
    Update heat transfer related values for fuel components that are experiencing surface drying but not burning, and make a new estimate of ignition time.

    Parameters
    ----------
    i : int
        The index of the current fuel component.
    j : int
        The index of the interacting fuel component.
    interaction_index : int
        The index of the current interaction.
    dt : float
        The time step.
    tnext : float
        The next at the start of the next timestep.
    tnow : float
        The current time.
    drying_time : float
        The time when drying starts.
    duff_fi : float
        The fire intensity of the duff.
    rindef : float
        The mixing ratio.
    amount_consumed : float
        The amount of fuel consumed.
    env_var : PointDynamic
        An instance of the PointDynamic class, containing the environmental variables at a specific point in time.
    fuel_component : FuelComponent
        An instance of the FuelComponent class, representing the current fuel component.
    interacting_component : FuelComponent
        An instance of the FuelComponent class, representing the interacting fuel component.
    interactions : ComponentInteraction
        An instance of the ComponentInteraction class, containing the interactions between fuel components.
    sim_params : GlobalStatic
        An instance of the GlobalStatic class, containing the global static parameters.
    """
    r, fire_intensity = get_preignite_params(i, j, duff_fi, env_var, interacting_component)
    fire_env_temp = calc_fire_env_temp(fire_intensity, r, env_var.tamb)
    surf_temp = env_var.tamb
    dia = interactions.diam[interaction_index]
    hf, hb, en = calc_heatflux(interactions.diam[interaction_index], fire_env_temp, surf_temp, sim_params.dry_cond, env_var.u, env_var.d)
    # hf = film heat transfer coefficient
    # hb = "effective" film heat transfer coefficient including radiation heat transfer
    # en = themodified Nusselt number used to estimate onset of surface drying)
    dqdt = hb * max(0.0, fire_env_temp - surf_temp) #heat transfer rate
    interactions.qcum[interaction_index] += dqdt * dt # cumulative heat input to larger of pair , J / sq m
    interactions.tcum[interaction_index] += max(0.0, fire_env_temp - surf_temp) * dt # cumulative temp integral for qcum ( drying )
    dt_eff = interactions.tcum[interaction_index] / (tnext - drying_time) #effective timestep
    heatflux_eff = interactions.qcum[interaction_index] / interactions.tcum[interaction_index] #effective heat transfer rate
    eff_fire_env_temp = surf_temp + dt_eff #effective fire environment temp
    dt_ignition = rindef
    #calc time of ignition
    if eff_fire_env_temp > (fuel_component.tpig + 10.0):
        dt_ignition = calc_ignition_time( sim_params.dry_temp, fuel_component.tpig, eff_fire_env_temp, sim_params.dry_cond, sim_params.dry_htcapacity , fuel_component.fmois, fuel_component.dendry, heatflux_eff, env_var.tamb)
    interactions.tign[interaction_index] = 0.5 * (drying_time + dt_ignition)
    # If larger component will ignite before time step over, must interpolate
    if tnext > interactions.tign[interaction_index]:
        ignite_before_tnext(fire_env_temp, dia, amount_consumed, interaction_index, dt, tnext, tnow, env_var, fuel_component, interactions, sim_params)
        

def ignite_before_tnext(fire_env_temp, dia, amount_consumed, interaction_index, dt, tnext, tnow, env_var:PointDynamic, fuel_component:FuelComponent, interactions:ComponentInteraction, sim_params:GlobalStatic):
    """
    If larger component will ignite before time step is over, interpolate the consumed amounts.

    Parameters
    ----------
    fire_env_temp : float
        The fire environment temperature.
    dia : float
        The diameter of the fuel component.
    amount_consumed : float
        The amount of fuel consumed.
    interaction_index : int
        The index of the current interaction.
    dt : float
        The time step.
    tnext : float
        The next at the start of the next timestep.
    tnow : float
        The current time.
    env_var : PointDynamic
        An instance of the PointDynamic class, containing the environmental variables at a specific point in time.
    fuel_component : FuelComponent
        An instance of the FuelComponent class, representing the current fuel component.
    interactions : ComponentInteraction
        An instance of the ComponentInteraction class, containing the interactions between fuel components.
    sim_params : GlobalStatic
        An instance of the GlobalStatic class, containing the global static parameters.
    """
    surf_temp = sim_params.char_temp
    hf, hb, en = calc_heatflux(interactions.diam[interaction_index], fire_env_temp, surf_temp, sim_params.dry_cond, env_var.u, env_var.d)
    # hf = film heat transfer coefficient
    # hb = "effective" film heat transfer coefficient including radiation heat transfer
    # en = themodified Nusselt number used to estimate onset of surface drying) 
    interactions.qdot[interaction_index][0] = hb * max(fire_env_temp - surf_temp, 0.0)
    interactions.ddot[interaction_index] = interactions.qdot[interaction_index][0] * fuel_component.work
    time_alight = tnext - interactions.tign[interaction_index]
    dia_next = max(0.0, dia - (time_alight * interactions.ddot[interaction_index]))
    w_next = interactions.WOO[interaction_index] * (dia_next / dia)**2
    if dia_next == 0.0:
      interactions.tout[interaction_index] = tnow + dia / interactions.ddot[interaction_index]
    elif (dia_next > 0.0) and (dia_next < dia):
      rate = dia / (dia - dia_next)
      interactions.tout[interaction_index] = tnow + rate * dt
    if (interactions.tout[interaction_index] > tnow):
      burn_period = min(dt, (interactions.tout[interaction_index] - tnow))
      interactions.wodot[interaction_index] = (interactions.WOO[interaction_index] - w_next) / burn_period
    else:
      interactions.wodot[interaction_index] = 0.0
    interactions.diam[interaction_index] = dia_next
    amount_consumed = amount_consumed + (interactions.WOO[interaction_index] - w_next)
    interactions.WOO[interaction_index] = w_next
    


def step(all_fuels, dt, curent_timestep, current_time, duff_fi, interactions:ComponentInteraction, env_var:PointDynamic, sim_params:GlobalStatic):
    # Update status of all fuel component pairs. This is run every timestep. 
    # Parameters updated
    #  flit =  fraction of each component currently alight
    #  fout =  fraction of each component currently gone out
    #  tdry =  time of drying start of the larger of each fuel component pair
    #  tign =  ignition time for the larger of each fuel component pair
    #  tout =  burnout time of larger component of pairs
    #  qcum =  cumulative heat input to larger of pair , J / sq m
    #  tcum =  cumulative temp integral for qcum ( drying )
    #  acum =  heat pulse area for historical rate averaging
    #  qdot =  history ( post ignite ) of heat transfer rate to the larger of component pair , W / sq m
    #  ddot =  diameter reduction rate , larger of pair , m / s
    #  wodot = dry loading loss rate for larger of pair
    """
    Update status of all fuel component pairs. This is run every timestep.

    Parameters
    ----------
    all_fuels : list
        A list of all fuels.
    dt : float
        The time step.
    curent_timestep : int
        The number of timesteps that have already occured including the current one.
    current_time : float
        The current time.
    duff_fi : float
        The fire intensity of the duff.
    interactions : ComponentInteraction
        An instance of the ComponentInteraction class, containing the interactions between fuel components.
    env_var : PointDynamic
        An instance of the PointDynamic class, containing the environmental variables at a specific point in time.
    sim_params : GlobalStatic
        An instance of the GlobalStatic class, containing the global static parameters.

    Returns
    -------
    float
        The amount of fuel consumed.
    """
    
    tnow = current_time
    tnext = tnow + dt 
    tifi = tnow - ((curent_timestep - 1) * dt)  # time when fire ignition phase ended ( at now = 1 )
    amount_consumed = 0
    
    interaction_index = 0
    for i, fuel_component in enumerate(all_fuels): #loop through fuel components
        for j, interacting_component in enumerate([FuelComponent()] + all_fuels[:i+1]):
            time_out = interactions.tout[interaction_index]     # time when component went out
            if tnow >= time_out:                                # see if larger component of pair has burned out
                interactions.ddot[interaction_index] = 0.0  # no more diameter reduction
                interactions.wodot[interaction_index] = 0.0 # no more mass loss
                interaction_index = interaction_index + 1
                continue  

            if tnext >= time_out: #check if component will burn out in the next timestep
                interactions.ddot[interaction_index] = interactions.diam[interaction_index] / (time_out - tnow) #diameter reduction in time left to burnout 
                interactions.wodot[interaction_index] = interactions.WOO[interaction_index] / (time_out - tnow) #mass loss in time left to burnout
                amount_consumed = amount_consumed + interactions.WOO[interaction_index] #add all remaining fuel to consumption total
                interactions.WOO[interaction_index] = 0.0 #no fuel left
                interactions.diam[interaction_index] = 0.0 
                interaction_index = interaction_index + 1
                continue

            # Larger component has not yet burned out, check if it is ignited
            time_ignited = interactions.tign[interaction_index]
            if tnow >= time_ignited: 
                surf_temp = sim_params.char_temp
                if j == 0:
                    r = env_var.r0 + 0.5 * env_var.dr #mixing ratio for alone case
                    fire_intensity = env_var.fire_intensity + duff_fi
                elif j == (i + 1):
                    r = env_var.r0 + 0.5 * (1.0 + fuel_component.flit) * env_var.dr
                    fire_intensity = env_var.fire_intensity + fuel_component.flit * fuel_component.fint
                else:                                      
                    r = env_var.r0 + 0.5 * (1.0 + interacting_component.flit) * env_var.dr #mixing ratio
                    fire_intensity = env_var.fire_intensity + fuel_component.fint + interacting_component.flit * interacting_component.fint
                    
                qdavg = calc_mean_heatflux(interaction_index, tnext, dt, fire_intensity, r, env_var.tamb, interactions.diam[interaction_index], surf_temp, time_ignited, tifi, fuel_component, interactions, env_var, sim_params)
                interactions.ddot[interaction_index] = qdavg * fuel_component.work #diameter reduction rate
                dia_next = max(0.0, interactions.diam[interaction_index] - dt * interactions.ddot[interaction_index]) #next diameter size
                w_next = interactions.WOO[interaction_index] * (dia_next / interactions.diam[interaction_index])**2 #next fuel load

                if dia_next <= 0.0 and interactions.ddot[interaction_index] > 0.0: #consumption finishes this timestep
                    interactions.tout[interaction_index] = tnow + interactions.diam[interaction_index] / interactions.ddot[interaction_index]
                elif dia_next != interactions.diam[interaction_index]: #still fuel left to consume
                    interactions.tout[interaction_index] = tnow + (interactions.diam[interaction_index] / (interactions.diam[interaction_index] - dia_next)) * dt 

                if qdavg <= sim_params.maxstep:  
                    interactions.tout[interaction_index] = 0.5 * (tnow + tnext) #time when component will burnout

                burn_period = min(dt, (interactions.tout[interaction_index] - tnow))
                interactions.wodot[interaction_index] = (interactions.WOO[interaction_index] - w_next) / burn_period #update consumption rate
                interactions.diam[interaction_index] = dia_next #update diameter size
                amount_consumed = amount_consumed + (interactions.WOO[interaction_index] -  w_next) #total amount consumed
                interactions.WOO[interaction_index] = w_next #update remaining fuel load
                interaction_index = interaction_index + 1
                continue

            # See if larger component has reached outer surface drying stage yet
            start_dry_time = interactions.tdry[interaction_index]
            if tnow >= start_dry_time and tnow < time_ignited: #check of drying has started but ignition has not occured
                drying_not_burning(i, j, interaction_index, dt, tnext, tnow, start_dry_time, duff_fi, sim_params.rindef, amount_consumed, env_var, fuel_component, interacting_component, interactions, sim_params)
                interaction_index = interaction_index + 1
                continue

            # If larger component still coming up to drying temperature , accumulate
            # heat input and driving temperature difference , predict drying start
            if tnow < start_dry_time:
                factor = fuel_component.fmois * fuel_component.dendry
                wet_cond = sim_params.dry_cond + 4.27e-04 * factor
                r, fire_intensity = get_preignite_params(i, j, duff_fi, env_var, interacting_component)
                fire_env_temp = calc_fire_env_temp(fire_intensity, r, env_var.tamb)
                if fire_env_temp <= (sim_params.dry_temp + 10.0):
                    continue
                
                dia = interactions.diam[interaction_index]
                surf_temp = 0.5 * (env_var.tamb + sim_params.dry_temp)
    
                hf, hb, en = calc_heatflux(dia, fire_env_temp, surf_temp, sim_params.dry_cond, env_var.u, env_var.d)
    
                dtemp_dt = max((fire_env_temp - surf_temp) * dt, 0.0)
                interactions.tcum[interaction_index] = interactions.tcum[interaction_index] + dtemp_dt
                interactions.qcum[interaction_index] = interactions.qcum[interaction_index] + (hb * dtemp_dt)
                eff_heatflux = interactions.qcum[interaction_index] / interactions.tcum[interaction_index]
                theta = (sim_params.dry_temp - env_var.tamb) / (interactions.tcum[interaction_index] / tnext)
    
                if theta > 0.9:
                    continue
                
                biot = eff_heatflux * dia / wet_cond
                start_dry_time = calc_time_till_drying(biot, theta)
                wet_capacity = sim_params.dry_htcapacity + sim_params.h2o_htcapacity * fuel_component.fmois
                fac = (0.5 * dia)**2 / wet_cond
                fac = fac * wet_capacity * fuel_component.dendry
                interactions.tdry[interaction_index] = fac * start_dry_time

                if interactions.tdry[interaction_index] < tnext:
                    surf_temp = sim_params.dry_temp
                    hf, hb, en = calc_heatflux(dia, fire_env_temp, surf_temp, sim_params.dry_cond, env_var.u, env_var.d)
                    dqdt = hb * (fire_env_temp - surf_temp)
                    burn_period = tnext - interactions.tdry[interaction_index]
                    interactions.qcum[interaction_index] = dqdt * burn_period
                    interactions.tcum[interaction_index] = (fire_env_temp - surf_temp) * burn_period

        
                    #See if ignition to occur before time step complete 
                    if fire_env_temp <= (fuel_component.tpig + 10.0):
                        continue
                    
                    dt_ignition = calc_ignition_time( sim_params.dry_temp, fuel_component.tpig, fire_env_temp, sim_params.dry_cond, sim_params.dry_htcapacity , fuel_component.fmois, fuel_component.dendry, hb, env_var.tamb)
                    interactions.tign[interaction_index] = 0.5 * (interactions.tdry[interaction_index] + dt_ignition)

                    if tnext > interactions.tign[interaction_index]:
                        surf_temp = sim_params.char_temp
                        interactions.qdot[interaction_index][0] = hb * max(fire_env_temp - surf_temp, 0.0)
            interaction_index = interaction_index + 1


    # update fractions ignited and burned out, to apply to next step start
    interaction_index = 0
    for i, fuel_component in enumerate(all_fuels): #loop through fuel components
        row_length = i + 2
        fuel_component.flit = 0.0
        fuel_component.fout = 0.0
        for j in range(0, row_length):
            flag = tnext >= interactions.tign[interaction_index]
            if flag and tnext <= interactions.tout[interaction_index]:
                fuel_component.flit = fuel_component.flit + interactions.xmat[interaction_index]
            if tnext > interactions.tout[interaction_index]:
                fuel_component.fout = fuel_component.fout + interactions.xmat[interaction_index]
            interaction_index = interaction_index + 1
            



def duff_burn(duff_load, duff_moisture, percent_duff_con, dufftype:e_DuffType):
    """
    Calculate duff burning rate (intensity), duff duration of burning, and amount duff consumed per timestep.

    Parameters
    ----------
    duff_load : float
        The duff load in kg/m^2.
    duff_moisture : float
        The moisture content of the duff.
    percent_duff_con : float
        The percentage of duff consumed.
    dufftype : e_DuffType
        The type of duff.

    Returns
    -------
    dcon_dt : float
        The amount of duff consumed per timestep.
    burn_duration : float
       Time untill duff will burn out.
    duff_fireintensity : float
        The intensity of the duff fire.
    """
    duff_fireintensity = 0
    burn_duration = 0
    dcon_dt = 0

    if duff_load <= 0 or duff_moisture >= 1.96:  # no consumption will occur
        percent_duff_con = 0

    duff_fireintensity = get_duff_fireintensity(duff_moisture, dufftype)
    
    if percent_duff_con >= 0 and percent_duff_con <= 100:
        frac_duff_con = percent_duff_con/100
    else:
        frac_duff_con=0.837-0.426*duff_moisture #this is the older version
    burn_duration = 10000 * frac_duff_con * duff_load / (7.5 - 2.7 * duff_moisture)

    if burn_duration == 0:  # prevent division by 0
        dcon_dt = 0
    else:
        dcon_dt = (frac_duff_con * duff_load) / burn_duration

    return dcon_dt, burn_duration, duff_fireintensity # duff consumed per timestep

def get_duff_fireintensity(mois, dufftype:e_DuffType):
    """
    Calculate the intensity of the duff fire.

    Parameters
    ----------
    duff_moisture : float
        The moisture content of the duff.
    dufftype : e_DuffType
        The type of duff.

    Returns
    -------
    duff_fireintensity : float
        The intensity of the duff fire.
    """
    if dufftype == e_DuffType.PeatLow:
        fire_intensity = 11.25 - (4.05 * mois)   
    elif dufftype == e_DuffType.PeatHigh:
        fire_intensity = 15.00 - (5.40 * mois)
    elif dufftype == e_DuffType.DuffLow:
        fire_intensity = 18.75 - (6.75 * mois)
    elif dufftype == e_DuffType.DuffHigh:
        fire_intensity = 22.50 - ( 8.10 * mois )
    else:    
        fire_intensity = 11.25 - (4.05 * mois) #default
    return fire_intensity
    
    

def get_area_of_influence(fuel_component:FuelComponent, interacting_component:FuelComponent):
    """
    Calculate the area around a fuel component that will experience heatflux from said component burning.

    Parameters
    ----------
    fuel_component : FuelComponent
        An instance of the FuelComponent class representing the fuel component that is burning.
    interacting_component : FuelComponent
        An instance of the FuelComponent class representing the fuel component that is interacting with the burning fuel component.

    Returns
    -------
    area : float
        The area around the fuel component that will experience heatflux from said component burning.
    """   
    ak = 3.25 * math.exp(-20.0 * (interacting_component.fmois ** 2)) # ak is a dimensionless parameter that scales the platform area of a particle to its area of influence.
    scaled_sigma = ak * fuel_component.sigma / math.pi #scaled surface area to volume ratio
    area = scaled_sigma * interacting_component.wdry / interacting_component.dendry #multiply sigma (A/V) by volume (mass/density) to get area
    return area


def init_interactions(all_fuels:list, interactions:ComponentInteraction):    
    """
    Compute the interaction array (xmat) which apportions the influence of smaller and equal size pieces on each size class for the
    purpose of establishing the rates at which the elements burn out.
    It is assumed that the fuel components in the all_fuels list are ordered on size class (nonincreasing surface / volume ratio (sigma)), increassing fuel moisture, and density. List "alone" gives the fraction of each loading that is not influenced by any other category. The alone element does not interact with any other components, but it may interact with duff. 

    Parameters
    ----------
    all_fuels : list
        A list of all fuel components, each represented by an instance of the FuelComponent class.
    interactions : ComponentInteraction
        An instance of the ComponentInteraction class, containing the interactions between fuel components.
    """
    
    interaction_index = 0 #start at the unused element of the matrix
    for i, fuel_component in enumerate(all_fuels): #loop through fuel components
        
        interaction_index = interaction_index + 1 #skip over the 'alone' index, we will fill in later
            
        for interacting_component in all_fuels[:i]: #loop through interacting fuel components
            area_ofinfluence = get_area_of_influence(fuel_component, interacting_component)
            interactions.xmat[interaction_index] = min(1.0, area_ofinfluence) #store cross coupling factor
            interaction_index = interaction_index + 1
            
        #fill in 'self interaction' with self area
        area_ofinfluence_self = get_area_of_influence(fuel_component, fuel_component) # special case where the component is interacting with itself 
        fuel_component.area = max(1.0 - math.exp(-area_ofinfluence_self), 1e-30)      # area decreases exponentially
        interactions.xmat[interaction_index] = fuel_component.area                    # store cross coupling factor
        interaction_index = interaction_index + 1
    
    interaction_index = 0
    for i, fuel_component in enumerate(all_fuels): # loop through fuel components
        row_length = i + 2  #each 'row' contains i+2 elements (i+1 elements plus 'alone' element)

        frac = sum(interactions.xmat[interaction_index + 1 : interaction_index + row_length]) #fraction of each loading influenced by interacting components
        #if row adds to more than one then normalize all non-alone indexes to 1 (if it is less than one it will be padded out with 'alone' below)
        if frac > 1.0:
            for j in range(1, row_length):
                interactions.xmat[interaction_index + j] = interactions.xmat[interaction_index + j] / frac
                
            interactions.xmat[interaction_index] = 0 # alone index
        else:
            interactions.xmat[interaction_index] = 1.0-frac # the fraction of each loading that is not influenced by interacting components
                
        interaction_index = interaction_index + row_length # increment by previous row length

def init_burnup_arrays(all_fuels, interactions:ComponentInteraction):
    """
    Set up initial interaction influences, diameters and loads for burnup.

    Parameters
    ----------
    all_fuels : list
        A list of all fuel components, each represented by an instance of the FuelComponent class.
    interactions : ComponentInteraction
        An instance of the ComponentInteraction class, containing the interactions between fuel components.
    """
    init_interactions(all_fuels, interactions)   
    interaction_index = 0
    for i, fuel_component in enumerate(all_fuels): #loop through fuel components
        row_length = i + 2  #each 'row' contains i+2 elements (i+1 elements plus 'alone' element)
        
        componant_diam = 4.0 / fuel_component.sigma #diameter of fuel component
            
        for j in range(row_length): #loop through interacting fuel components
            interactions.diam[interaction_index] = componant_diam
            interactions.WOO[interaction_index]  = fuel_component.wdry * interactions.xmat[interaction_index]
            interaction_index = interaction_index + 1
            

def save_con_per_dt(is_init, now, all_fuel, interactions:ComponentInteraction, con_per_dt:Consumption):
    interaction_index = 0
    """
    Save the amount of each component at the start of the timestep (lst), the end of the timestep (cur), and the amount consumed (dif).
    Similar to save_consumed_amounts, this version is just for testing. 

    Parameters
    ----------
    is_init : int
        A flag indicating whether it's the initial step.
    now : float
        The current time.
    all_fuel : list
        A list of all fuels, each represented by an instance of the FuelComponent class.
    interactions : ComponentInteraction
        An instance of the ComponentInteraction class, containing the interactions between fuel components.
    con : Consumption
        An instance of the Consumption class, containing the consumption data.
    """  
    for i, fuel_component in enumerate(all_fuel): #loop through fuel components
        row_length = i + 2  #each 'row' contains i+2 elements (i+1 elements plus 'alone' element)
        con_per_dt.current_loads[i] = sum(interactions.WOO[interaction_index : interaction_index + row_length])
        interaction_index = interaction_index + row_length
        
    for i, fuel_component in enumerate(all_fuel): #loop through fuel components
        if is_init == 1:
            con_per_dt.last_loads[i] = con_per_dt.current_loads[i]



def burnup_arrays_tocsv(fh, d_time, interactions):
    """
    Save the amount of each component at the start of the timestep (lst), the end of the timestep (cur), and the amount consumed (dif).
    This is used for debugging only. 

    Parameters
    ----------
    is_init : int
        A flag indicating whether it's the initial step.
    now : float
        The current time.
    all_fuel : list
        A list of all fuels, each represented by an instance of the FuelComponent class.
    interactions : ComponentInteraction
        An instance of the ComponentInteraction class, containing the interactions between fuel components.
    con : Consumption
        An instance of the Consumption class, containing the consumption data.
    """
    row = [interactions.xmat, interactions.tdry, interactions.tign, interactions.tout, interactions.WOO, interactions.wodot, interactions.diam, interactions.ddot, interactions.qcum, interactions.tcum, interactions.acum]
    
    verybignumber = 1000000
    
    for index, array in enumerate(row):
        row[index] = np.array2string(array, max_line_width=verybignumber, formatter={'float_kind':lambda x: f'{x:E}'})[1:-1]
    
    fh.writerow([f'{d_time:04d}'] + row)
    
def component_arrays_tocsv(fh, d_time, all_fuels):
    """
    Save all data from the burnup component arrays to a csv for testing/debugging.

    Parameters
    ----------
    fh : file handler
        The file handler for the csv file.
    d_time : float
        The current time.
    all_fuels : list
        A list of all fuels, each represented by an instance of the FuelComponent class.
    """
    maxno = 20

    wdry_list = np.zeros(maxno)
    fmois_list = np.zeros(maxno)
    dendry_list = np.zeros(maxno)
    sigma_list = np.zeros(maxno)
    alfa_list = np.zeros(maxno)
    tpig_list = np.zeros(maxno)
    flit_list = np.zeros(maxno)
    fout_list = np.zeros(maxno)
    fint_list = np.zeros(maxno)
    area_list = np.zeros(maxno)
    work_list = np.zeros(maxno)
    
    for index, component in enumerate(all_fuels):
        wdry_list[index] = component.wdry
        fmois_list[index] = component.fmois
        dendry_list[index] = component.dendry
        sigma_list[index] = component.sigma
        alfa_list[index] = component.alfa
        tpig_list[index] = component.tpig
        flit_list[index] = component.flit
        fout_list[index] = component.fout
        work_list[index] = component.work
        area_list[index] = component.area
        fint_list[index] = component.fint

    row = [wdry_list, fmois_list, dendry_list, sigma_list, alfa_list, tpig_list, flit_list, fout_list, fint_list, area_list, work_list] 
    verybignumber = 1000000
    
    for index, array in enumerate(row):
        row[index] = np.array2string(array, max_line_width=verybignumber, formatter={'float_kind':lambda x: f'{x:E}'})[1:-1]
    fh.writerow([f'{d_time:04d}'] + row)
    
def save_component_con(con_per_dt:Consumption, con_out:ConOutput, now, time):
    con_per_dt.all_con_components[now - 1][0] = time
    con_per_dt.all_con_components[now - 1][1] = con_per_dt.duff_con              # duff consumed this timestep  
    con_per_dt.all_con_components[now - 1][2] = con_per_dt.hsfb_con              # herb,shrub,foliage, branch consumed this time step
    con_per_dt.all_con_components[now - 1][3] = con_per_dt.lit_con               # litter consumed each timestep
    con_per_dt.all_con_components[now - 1][4] = con_per_dt.dw1_con               # 1h woody fuels consumed each timestep
    con_per_dt.all_con_components[now - 1][5] = con_per_dt.dw10_con              # 10h woody fuels consumed each timestep
    con_per_dt.all_con_components[now - 1][6] = con_per_dt.dw100_con             # 100h woody fueld consumed each timestep
    con_per_dt.all_con_components[now - 1][7] = con_per_dt.dw1k_con              # 1000h woody fuels consumed each timestep, smolder and flame
    con_per_dt.all_con_components[now - 1][8] = con_per_dt.percent_litsmo        # percent of litter that was smoldering this timestep, 0 or 1)
    con_per_dt.all_con_components[now - 1][9] = con_per_dt.percent_dw1smo        # percent of 1h that was smoldering this timestep, 0 or 1)
    con_per_dt.all_con_components[now - 1][10] = con_per_dt.percent_dw10smo       # percent of 10h that was smoldering this timestep, 0 or 1)
    con_per_dt.all_con_components[now - 1][11] = con_per_dt.percent_dw100smo      # percent of 100h that was smoldering this timestep, 0 or 1)
    con_per_dt.all_con_components[now - 1][12] = con_per_dt.percent_dw1ksmo       # percent of 1000h that was smoldering this timestep, 0 to 100)
    con_per_dt.all_con_components[now - 1][13] = con_per_dt.con_fla               # flaming consumed this timestep
    con_per_dt.all_con_components[now - 1][14] = con_out.fla_duration          # flaming duration
    con_per_dt.all_con_components[now - 1][15] = con_per_dt.con_smo               # fuels  consumed by smoldering this timestep
    con_per_dt.all_con_components[now - 1][16] = con_out.smo_duration          # smoldering duration
    con_per_dt.all_con_components[now - 1][17] = con_per_dt.smo_per               # smoldering percent
    
def save_emissions(emi_per_dt:Emission, now, time, fire_intensity):
    emi_per_dt.all_emissions[now - 1][0] = time
    emi_per_dt.all_emissions[now - 1][1] = emi_per_dt.pm25_fla
    emi_per_dt.all_emissions[now - 1][2] = emi_per_dt.ch4_fla
    emi_per_dt.all_emissions[now - 1][3] = emi_per_dt.co_fla
    emi_per_dt.all_emissions[now - 1][4] = emi_per_dt.co2_fla
    emi_per_dt.all_emissions[now - 1][5] = emi_per_dt.pm10_fla
    emi_per_dt.all_emissions[now - 1][6] = emi_per_dt.nox_fla
    emi_per_dt.all_emissions[now - 1][7] = emi_per_dt.so2_fla
    emi_per_dt.all_emissions[now - 1][8] = emi_per_dt.pm25_smo
    emi_per_dt.all_emissions[now - 1][9] = emi_per_dt.ch4_smo
    emi_per_dt.all_emissions[now - 1][10] = emi_per_dt.co_smo
    emi_per_dt.all_emissions[now - 1][11] = emi_per_dt.co2_smo
    emi_per_dt.all_emissions[now - 1][12] = emi_per_dt.pm10_smo
    emi_per_dt.all_emissions[now - 1][13] = emi_per_dt.nox_smo
    emi_per_dt.all_emissions[now - 1][14] = emi_per_dt.so2_smo
    emi_per_dt.all_emissions[now - 1][15] = fire_intensity
    
    
def brn_run(all_fuel, dt, metdat_array, flinput: FuelloadInput, con_out: ConOutput, con_per_dt:Consumption, env_var:PointDynamic, interactions:ComponentInteraction, sim_params:GlobalStatic, dufftype:e_DuffType, emi_per_dt: Emission, ef: EmissionFactor, emi_out: EmiOutput):
    """
    Run BURNUP.

    Parameters
    ----------
    all_fuel : list
        A list of all fuel components, each represented by an instance of the FuelComponent class.
    dt : float
        The time step.
    flinput : FuelloadInput
        An instance of the FuelloadInput class, containing the fuel load input data.
    con_out : ConOutput
        An instance of the ConOutput class, containing the consumption output data.
    con : Consumption
        An instance of the Consumption class, containing the consumption data.
    env_var : PointDynamic
        An instance of the PointDynamic class, containing the environmental variables.
    interactions : ComponentInteraction
        An instance of the ComponentInteraction class, containing the interactions between fuel components.
    sim_params : GlobalStatic
        An instance of the GlobalStatic class, containing the global static parameters.
    dufftype : e_DuffType
       Enum representing the type of duff.
       
    Notes
    -----
    
   A FuelComponent has a:
    dimensionless parameter that scales the planform area of a particle to its area of influence (ak),
    ovendry mass loading kg / sq m (wdry), moisture content ,
    fraction dry mass (fmois) ,
    ovendry mass density kg / cu m (dendry),
    surface to volume ratio 1 / m  (sigma),
    dry thermal diffusivity of component sq m / s (alfa),
    ignition temperature K (tpig),
    fraction currently alight (flit), 
    fraction currently out (fout),
    correction to fi to compute local intensity that may be different due to i burning (fint), 
    surface area of larger component (area), 
    factor of heat transfer rate (work) 
   
   Interactions arrays:
     Interaction matrix (xmat), 
     time of drying start of the larger of each fuel component pair (tdry),
     ignition time for the larger of each fuel component pair (tign), 
     burnout time of larger component of pairs (tout), 
     initial dry loading by interaction pairs (WOO), 
     dry loading loss rate for larger of pair (wodot),
     initial diameter , m [ by interaction pairs ] (diam),
     diameter reduction rate , larger of pair , m / s (ddot),
     cumulative heat input to larger of pair , J / sq m (qcum),
     cumulative temp integral for qcum ( drying), (tcum),
     heat pulse area for historical rate averaging (acum)
   
   The "alone" component does not interact with other components but may interact with duff if it has not burned out yet. Parameters related to the component interactions are saved in arrays that are in the ComponentInteraction Class. These are indexed as triangle 
   matricies where each row is of length component index + 2 to account for the alone case. i is the component index and j is the interacting component index
   the interaction_index is the overall index for the interaction arrays, which are lower triangle matricies packed into a single dimensional arrays with the
   zeroes ommited. By definition the alone component can not interact with itself. 
   Therefore, "row length" = i + 2, and interaction_index = (row_length - 1)! + j - 1.  
    """
    # open csvs where all the data gets dumped for debugging
    interactions_csv = open('brn_out_py.csv', 'w', newline='')
    brn_out_py = csv.writer(interactions_csv, quoting=csv.QUOTE_MINIMAL)
    brn_out_py.writerow(['time','xmat','tdry','tign','tout','WOO','wodot','diam','ddot','qcum','tcum','acum']) #write header of csv
    components_csv = open('brn_comp_py.csv', 'w', newline='')
    brn_comp_py = csv.writer(components_csv, quoting=csv.QUOTE_MINIMAL)
    brn_comp_py.writerow(['time','wdry','fmois','dendry','sigma','alfa','tpig','flit','fout','fint','area','work','key']) #write header of csv
    
     
    if (sim_params.ntimes == 0 & len(all_fuel) == 0): #nothing to run
        logging.warning(f"ntimes = {sim_params.ntimes}, fuelbed size = {len(all_fuel)}") 
        
    init_burnup_arrays(all_fuel, interactions)
    now = 1
    time = env_var.ti
    duff_con_dt, duff_burn_duration, duff_fireintensity = duff_burn(flinput.duff, env_var.fmois_duff, con_out.duff_per, dufftype) #fire intensity due to duff burning is used to up the fire intensity for fuel pieces that are burning without interacting with others (alone)
    available_duff = flinput.duff * con_out.duff_per / 100
    available_hershr = con_out.herb_con + con_out.shrub_con #total herbaceous and shrub load available for consumption
    flinput.litter = handle_litter_cases(flinput.litter, flinput.covergroup, flinput.region, env_var.fmois_lit)

    component_arrays_tocsv(brn_comp_py, 0, all_fuel) # save initial conditions to debugging csv
    #save_con_per_dt(1, 0, all_fuel, interactions, con)
    
    interaction_index = 0
    for i in range(0, len(all_fuel)+1): #loop through fuel components
        row_length = i + 2  #each 'row' contains i+2 elements (i+1 elements plus 'alone' element)
        con_per_dt.current_loads[i] = sum(interactions.WOO[interaction_index : interaction_index + row_length])
        con_per_dt.last_loads[i] = con_per_dt.current_loads[i] # save initial conditions 
        interaction_index = interaction_index + row_length
    
    start(all_fuel, time, interactions, env_var, sim_params, con_per_dt)
    env_var.fire_intensity, fic = calc_fire_intensity(all_fuel, interactions, con_per_dt, sim_params)
    duff_consumed, available_duff = consume_duff(available_duff, duff_con_dt, 60)
    # hershr_consumed = hershr_consumefirst(con_out, 60)
    crown_fireintensity = fire_intensity_bymass(con_out.canopy_con, 60) # calc fi from crown fire
    hershr_fireintensity, available_hershr, hershr_con = consume_hershr_firstmin(available_hershr, sim_params) # calc fi from herbaceous and shrubs
    hershr_con_kg = tpa_to_kisq(hershr_con)
    env_var.fire_intensity = env_var.fire_intensity + hershr_fireintensity 
    calc_emissions(con_per_dt, emi_per_dt, emi_out, ef, interactions, flinput, con_out, all_fuel, fic, duff_consumed, hershr_con_kg, time) # save consumed amounts and apply emission factors

        
    if (time > duff_burn_duration): # past time when duff is burned out
        duff_fireintensity = 0
    
    # save things for testing and debugging
    #save_con_per_dt(0, now, all_fuel, interactions, con)
    burnup_arrays_tocsv(brn_out_py, time, interactions)
    component_arrays_tocsv(brn_comp_py, time, all_fuel)
    for i in range (len(all_fuel)): 
        con_per_dt.all_consumption[0][i] = round(max(con_per_dt.current_loads[i], 0), 5) #now is 1-indexed
    save_component_con(con_per_dt, con_out, now, time)
    save_emissions(emi_per_dt, now, time, env_var.fire_intensity)
    
    # do timesteps (15s default)
    while now <= sim_params.ntimes:  # max time steps to do
        env_var.set_tamb(metdat_array[now][2] + 273) 
        env_var.set_u(metdat_array[now][1])
        
        step(all_fuel, dt, now, time, duff_fireintensity, interactions, env_var, sim_params) # update parameters that vary with time
        now = now + 1
        time = time + dt
        # print("current timestep:", time)
        env_var.fire_intensity, fic = calc_fire_intensity(all_fuel, interactions, con_per_dt, sim_params) 
        hershr_fireintensity, available_hershr, hershr_con = consume_hershr(available_hershr, sim_params)
        hershr_con_kg = tpa_to_kisq(hershr_con)
        env_var.fire_intensity = env_var.fire_intensity + hershr_fireintensity
        duff_consumed, available_duff = consume_duff(available_duff, duff_con_dt, 15)  # duff that burns this time step
        if duff_consumed == 0:
            duff_fireintensity = 0
        calc_emissions(con_per_dt, emi_per_dt, emi_out, ef, interactions, flinput, con_out, all_fuel, fic, duff_consumed, hershr_con_kg, time)

        
        #save things for testing
        #save_con_per_dt(0, now, all_fuel, interactions, con)
        for i in range (len(all_fuel)): #loop through fuel components
            con_per_dt.all_consumption[now - 1][i] = round(max(con_per_dt.current_loads[i], 0), 5) #now is 1-indexed
        save_component_con(con_per_dt, con_out, now, time)
        save_emissions(emi_per_dt, now, time, env_var.fire_intensity)
        
        
        # save things for debugging
        burnup_arrays_tocsv(brn_out_py, time, interactions)
        component_arrays_tocsv(brn_comp_py, time, all_fuel)

        if env_var.fire_intensity <= sim_params.fi_min:  # simulation ends when minumum fire intensity is reached and there is no more duff to consume
            if available_duff != 0:
                continue
            break
    #total dw consumed
    con_out.dw_con = con_out.dw1_con + con_out.dw10_con + con_out.dw100_con + con_out.dw1k_con + con_out.lit_con
    dw_pre = con_out.dw100_pre + con_out.dw10_pre + con_out.dw1_pre + con_out.dw1k_pre + con_out.lit_pre
    if dw_pre > 0:
        con_out.percent_dw_con = (con_out.dw_con / dw_pre) * 100
           
    interactions_csv.close()
    components_csv.close()
    
    return 0