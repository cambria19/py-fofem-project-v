import logging
import math
import numpy as np


from .datatypes import FuelloadInput, FuelComponent, ComponentInteraction, GlobalStatic, PointDynamic, Consumption, HSFBDCon, ConOutput
from .duff import duff_manager
from .es_calc import es_calc
from .utils import loc, tpa_to_kisq


# Run Burnup

# Name: BRN_Intensity
# Desc: Calculate Intensity for Herb, Shrub, Foliage and Branch
# A = heat content BTU/lb
# B = convert tons to lb
# C = convert ft2 to acre
# D = convert min to sec
# E = convert BTU/ft2/sec to kW/m2
# In: f_Con....Consumed amount (herb+shrub+foliage+branch)
# Ret: intensity


def BRN_Intensity(f_con, f_sec):
    a = 8000
    b = 2000
    c = 43560
    d = f_sec
    e = 11.35
    f = a * b / c / d * e
    f = f * f_con
    return f


# Name: Duff_CPTS
# Desc: Calc the Duff Consumed per time step.
#    This also adjusts the total Duff that is remaining to be consumed
#    This function maintains the Total amount of Duff that has not be used yet, so when the Total gets down to or near 0 the function will return 0 or the small remaining amount.
# In: d_Duf_CPT.....duff to be consumed per second
#    d_timeSec.....number of seconds
# In/Out: *ad_Duf_ConTot.....running amount of Total Duff, whatever is
#                            calculated and returned is deducted from here
# Ret:  d_AmtCon......Amount Consumed.


def Duff_CPTS(con, d_Duf_CPT, d_timeSec):
    if con.ad_Duf_ConTot == 0:  # no duff left
        return 0
    if d_Duf_CPT == 0:  # nothing being consumed
        return 0

    d_AmtCon = d_Duf_CPT * d_timeSec

    if con.ad_Duf_ConTot >= d_AmtCon:  # check if there is enough left to consumed
        con.ad_Duf_ConTot = con.ad_Duf_ConTot - d_AmtCon  # reduce total
        return d_AmtCon
    else:  # not enough left so consumed the rest
        d_AmtCon = con.ad_Duf_ConTot
        con.ad_Duf_ConTot = 0
        return d_AmtCon


# wodot , ash , htval , maxno , number , maxkl , area , fint , fi )
# Computes fi = site avg fire intensity given the burning rates of all
# interacting pairs of fuel components [ wodot ] , the mineral ash content
# of each component [ ash ] , the heat of combustion value [ htval ] for
# each , and the number of fuel components [ number ] , where max = maxno.
# fi is in kW / sq m , while htval is in J / kg.
# fint( k ) is the correction to fi to adjust
# the intensity level to be the local value where size k is burning.
# Out: ad_pcSmoCon......percent that was consumed in Smoldering
# Ret: Fire Intensity


def FireIntensity(all_fuels, interactions:ComponentInteraction):
    #TODO check how moisture is handled, latent heat?
    sim_params = GlobalStatic()
    con = Consumption()
    d_TotFla = 0
    d_TotSmo = 0
    fi_sum = 0
    noduffsum = 0
    wnoduffsum = 0
    interaction_index = 0 
 
    for i, fuel_component in enumerate(all_fuels): #loop through fuel components
        row_length = i + 2  #each 'row' contains i+2 elements (i+1 elements plus 'alone' element)
        wnoduff = sum(interactions.wodot[interaction_index + 1 : interaction_index + row_length]) #sum dry loading loss rate of larger component for all interactions
        wdotk = wnoduff + interactions.wodot[interaction_index]
        term = (1.0 - sim_params.ash) * fuel_component.htval * wdotk * 1e-03 #non ash fuel * heat of combustion * comsumption rate * 1e-3
        noduffterm = (1.0 - sim_params.ash) * fuel_component.htval * wnoduff * 1e-03 #non ash fuel * heat of combustion * comsumption rate * 1e-3
        
        
        if fuel_component.area > sim_params.e_small: 
            fuel_component.fint = term / fuel_component.area - term  # fint = correction to fi to compute local intensity that may be different due to k burning
        else: 
            fuel_component.fint = 0
            
        if wnoduff > 0.0:
            test = ((wnoduff / wdotk) * fuel_component.fint)
        else:
            test = 0
        # smoldering or flaming decision
        if test >= 15 / fuel_component.area - 15:  # 15 KW m-2 is switch
            d_TotFla = d_TotFla + wnoduff
            phase = "F"
        else:
            d_TotSmo = d_TotSmo + wnoduff
            phase = "S"
        #TODO save  sigma , dendry, term, test, wnoduff, ForS in FIC struct/array 
        fi_sum = fi_sum + term
        noduffsum = noduffsum + noduffterm
        wnoduffsum = wnoduffsum + wnoduff
        interaction_index = interaction_index + row_length


    d = d_TotFla + d_TotSmo  # save total consumed
    if d > 0:
        con.d_cn_SmoConPC = max(d_TotSmo / d, 0)
    return fi_sum


# Name: tempf
# Desc: Returns a fire environment temperature , TEMPF , given the fire intensity
#      q in kW / square meter , the ambient temperature tamb in Kelvins, and the
#      dimensionless mixing parameter r.


def TempF(q, r, tamb):
    err = 1.0e-04
    aa = 20.0

    # check because this would do a divide by 0,
    if q != 0:
        term = r / (aa * q)
    else:
        term = 0
    rlast = r
    while True:
        den = 1.0 + term * (rlast + 1.0) * (rlast * rlast + 1.0)
        rnext = 0.5 * (rlast + 1.0 + r / den)
        test = math.fabs(rnext - rlast)

        if test < err:
            tempf = rnext * tamb
            break

        rlast = rnext

    return tempf


#  subroutine TIGNIT( tpam , tpdr , tpig , tpfi , cond ,
#   +                   chtd , fmof , dend , hbar , tmig )
#   tpam = ambient temperature , K
#   tpdr = fuel temperature at start of drying , K
#   tpig = fuel surface temperature at ignition , K
#   tpfi = fire environment temperature , K
#   cond = fuel ovendry thermal conductivity , W / m K
#   chtd = fuel ovendry specific heat capacity , J / kg K
#   fmof = fuel moisture content , fraction dry weight
#   dend = fuel ovendry density , kg / cu m
#   hbar = effective film heat transfer coefficient [< HEATX] W / sq m K
#   tmig = predicted time to piloted ignition , s


def ff(x, tpfi, tpig, tamb):
    a03 = -1.3371565
    a13 = 0.4653628
    a23 = -0.1282064

    b03 = a03 * (tpfi - tpig) / (tpfi - tamb)
    return b03 + x * (a13 + x * (a23 + x))


def TIgnite(tpdr, tpig, tpfi, cond, chtd, fmof, dend, hbar, tamb, sim_params:GlobalStatic):
    # TODO, C code gets stuck in infinite loop for certain values like high tamb
    pinv = 2.125534
    hvap = 2.177e06
    cpm = 4186.0
    conc = 4.27e-04

    xlo = 0.0
    xhi = 1.0

    for count in range(10000):
        xav = 0.5 * (xlo + xhi)
        fav = ff(xav, tpfi, tpig, tamb)

        if abs(fav) > sim_params.e_small:
            if fav < 0.0:
                xlo = xav
            if fav > 0.0:
                xhi = xav
        elif xlo == 1 and xhi == 1:
            logging.warning("TIgnite loop forced stop, not on its own")
            break
        else:
            break

    beta = pinv * (1.0 - xav) / xav
    conw = cond + conc * dend * fmof
    dtb = tpdr - tamb
    dti = tpig - tamb
    ratio = (hvap + cpm * dtb) / (chtd * dti)
    rhoc = dend * chtd * (1.0 + fmof * ratio)
    tmig = math.pow(beta / hbar, 2) * conw * rhoc

    return tmig


# Name: HeatExchange
# Desc: Given horizontal windspeed u at height d [top of fuelbed], cylindrical
# fuel particle diameter dia, fire environment temperature tf, and mean
# surface temperature, ts, returns film heat transfer coefficient
# hfm and an "effective" film heat transfer coefficient including radiation
# heat transfer, hbar.  Using the wood's thermal conductivity, cond, the
# modified Nusselt number [ enu ] used to estimate onset of surface drying
# is returned as well.
# in: u ....horizontal windspeed at top of fuelbed
#    d ....height of fuelbed
#    dia ..fuel particle diameter
#    tf ...fire environment temp
#    ts ...mean surface temp
#    cond .woods thermal conductivity
# out:
# ret:hfm ...film heat transfer coefficient
#    hbar ..radiation heat transfer coefficient
#    enu...Nussult number


def HeatExchange(dia, tf, ts, cond, interactions:ComponentInteraction, env_var:PointDynamic):
    g = 9.8  # gravity
    vis = 7.5e-5
    a = 8.75e-3
    b = 5.75e-5
    rad = 5.67e-08
    fmfac = 0.382
    hradf = 0.5

    
    if dia > b:
        v = math.sqrt((env_var.u * env_var.u) + (0.53 * g * env_var.d))
        re = (v * dia) / vis
        enuair = 0.344 * math.pow(re, 0.56)
        conair = a + (b * tf)
        fac = math.sqrt(abs(tf - ts) / dia)
        hfmin = fmfac * math.sqrt(fac)
        hfm = max(((enuair * conair) / dia), hfmin)
    else:
        hfm = 0

    hrad = hradf * rad * (tf + ts) * ((tf**2) + (ts**2)) 
    hbar = hfm + hrad
    enu = (hbar * dia) / cond
    return (hfm, hbar, enu)


def DryTime(enu, theta):
    p = 0.47047
    xl = 0
    xh = 1
    for n in range(0, 15):
        xm = 0.5 * (xl + xh)
        if func(xm, theta) < 0:
            xl = xm
        else:
            xh = xm
    x = (1 / xm - 1) / p
    tau = (0.5 * x / enu) ** 2
    return tau


def func(h, theta):
    a = 0.7478556
    b = 0.4653628
    c = 0.1282064
    return h * (b - h * (c - h)) - (1.0 - theta) / a


# Name: Start
# Desc: Initialize time varying quantities and set up work( k )
#      The diameter reduction rate of fuel component k is given
#      by the product of the rate of heat transfer to it, per
#      unit surface area, and the quantity work( k )

def adjust_drytime(interaction_index, fire_env_temp, mean_surface_temp, theta, conwet, fuel_component:FuelComponent, interactions:ComponentInteraction, env_var:PointDynamic, sim_params:GlobalStatic):
    # hf = film heat transfer coefficient), hb = "effective" film heat transfer coefficient including radiation heat transfer, en = themodified Nusselt number used to estimate onset of surface drying)
    hf_x, hb_x, en_x = HeatExchange(interactions.diam[interaction_index], fire_env_temp, mean_surface_temp, conwet, interactions, env_var) 
    dryt = DryTime(en_x, theta) #dimentionless time required to acheive dimensionless temperature rise required for the start of drying
    cpwet = sim_params.cheat + fuel_component.fmois * sim_params.ch2o #heat capacity of wet componant
    fac = ((0.5 *interactions.diam[interaction_index]) ** 2 / conwet) * fuel_component.dendry * cpwet #account for changing fac as drying occurs
    return fac * dryt #acount for change in time required for drying as the heat capacity and conductivity of the wood change as it dries. 

def time_to_ignition(dt, tf, interaction_index, fuel_component:FuelComponent, interactions:ComponentInteraction, sim_params:GlobalStatic, env_var:PointDynamic):
    ts = 0.5 * (sim_params.tpdry + fuel_component.tpig) #surface temperature = average surface drying temp and ignition temp
    hf, hb, en = HeatExchange(interactions.diam[interaction_index], tf, ts, fuel_component.condry, interactions, env_var)   
    interactions.tcum[interaction_index]  = max((tf - ts) * (dt-interactions.tdry[interaction_index]), 0.0) #difference between fire env temp and surface temp * timestep 
    interactions.qcum[interaction_index]  = hb * interactions.tcum[interaction_index] #cumulative heat input to larger of pair , J / sq m 

    dtign = TIgnite( sim_params.tpdry, fuel_component.tpig, tf, fuel_component.condry, sim_params.cheat, fuel_component.fmois, fuel_component.dendry, hb, env_var.tamb, sim_params)
    return interactions.tdry[interaction_index] + dtign #time to ignition including drying and ignition delay

def empirical_burn_rate_factor(fuel_component:FuelComponent, sim_params:GlobalStatic):
        fuel_component.alfa = fuel_component.condry / (fuel_component.dendry * sim_params.cheat) # dry thermal diffusivity of component , sq m / s
        delm = 1.67 * fuel_component.fmois          # effect of moisture on burning rate (scale factor)
        heatk = fuel_component.dendry / 446.0       # effect of componant mass density (empirical)
        return heatk * 2.01e06 * (1.0 + delm)       # empirical burn rate factor J/cu m -K
    
def calc_dw_burning_rates(dt, tf, rindef, all_fuels:list, interactions:ComponentInteraction, env_var:PointDynamic, sim_params:GlobalStatic):
    #Go through all component pairs and establish burning rates
    #for all componants that are ignited, extrapolate to end time dt
    interaction_index = 0
    ad_Con = 0
    for i, fuel_component in enumerate(all_fuels): #loop through fuel components
        row_length = i + 2
        if fuel_component.flit == 0.0:      #not ignited
            for j in range(0, row_length):
                interactions.ddot[interaction_index] = 0.0 #diameter reduction rate , larger of pair , m / s
                interactions.tout[interaction_index] = rindef #burnout time of larger component of pairs
                interactions.wodot[interaction_index] = 0.0 #dry loading loss rate for larger of pair
                interaction_index = interaction_index + 1
        else: #ignited
            ts = sim_params.tchar #surface temp is char temp
            
            for j in range(0, row_length):
                hf, hb, en = HeatExchange(interactions.diam[interaction_index], tf, ts, fuel_component.condry, interactions, env_var) #calc hf (film heat transfer coefficient), 
                                                              #hb ("effective" film heat transfer coefficient including radiation heat transfer), 
                                                              #c (wood's thermal conductivity)
                                                              #en (themodified Nusselt number used to estimate onset of surface drying)
                interactions.qdot[interaction_index - 1] = hb * max((tf - ts), 0.0) #history ( post ignite ) of heat transfer rate 
                aint = (fuel_component.condry / hb) ** 2
                ddt = dt - interactions.tign[interaction_index] #time since ignition
                interactions.acum[interaction_index] = aint * ddt #heat pulse area for historical rate averaging
                interactions.ddot[interaction_index] = interactions.qdot[interaction_index - 1] * fuel_component.work #diameter reduction rate , larger of pair , m / s
                interactions.tout[interaction_index] = interactions.diam[interaction_index] / interactions.ddot[interaction_index]       #time burned out is diameter/diameter reduction rate
                dnext = max(0.0, (interactions.diam[interaction_index] - ddt * interactions.ddot[interaction_index])) #new diameter = old diameter - time since ignition * diameter reduction rate
                wnext = interactions.WOO[interaction_index] * (dnext / interactions.diam[interaction_index]) ** 2 #update fuel load
                interactions.wodot[interaction_index] = (interactions.WOO[interaction_index] - wnext) / ddt #dry loading loss rate for larger of pair
                interactions.diam[interaction_index] = dnext #set new diameter
                ad_Con = ad_Con + (interactions.WOO[interaction_index] -  wnext) #consumed woody fuels and litter

                interactions.WOO[interaction_index] = wnext #set new dry loading of ignition pairs
            
                df = 0.0
                if dnext <= 0.0: #no fuel left
                    df = interactions.xmat[interaction_index] #consolidated interaction matrix

                fuel_component.flit -= df #update fraction of each component currently alight
                fuel_component.fout += df #update fraction of each component currently gone out
                interaction_index = interaction_index + 1
        
    return ad_Con
    
def start(all_fuels, dt, fuel_component:FuelComponent, interactions:ComponentInteraction, env_var:PointDynamic, sim_params:GlobalStatic):
    rindef = 1.0e30
    interaction_index = 0
    for i, fuel_component in enumerate(all_fuels): #loop through fuel components
        interaction_index = interaction_index + 1
        heatk =  empirical_burn_rate_factor(fuel_component, sim_params)
        fuel_component.work = 1.0 / (255.0 * heatk) # normalize out driving temperature difference (Tfire-Tchar) to average value of ab experiments used to find above constants
    
    #make first estimate of drying times for all componants
    #these times are usually brief and make litte or no difference
    r = env_var.r0 + 0.25 * env_var.dr #calc mixing parameter r where r = min r + (max r - min r) = max r
    tf = TempF(env_var.fi, r, env_var.tamb) #calc temp of fire environment, inputs are fire intensity and mixing parameter 
    ts = env_var.tamb #surface temperature is ambient temperature

    if tf <= (sim_params.tpdry + 10.0): #check if the fire environment temperature is hotter (by 10 K) than the temp where all fuel componants start drying
        logging.critical("Fire not hot enough to dry fuel")
        return 1            #stop, fire cannot dry fuel

    thd = (sim_params.tpdry - ts) / (tf - ts) #calc theta, the dimensionless temperature rise required for the start of surface drying
    tx = 0.5 * (ts + sim_params.tpdry) #average between surface temp and temp required for all fuel componants to start drying

    interaction_index = 0
    for i, fuel_component in enumerate(all_fuels): #loop through fuel components
        conwet = fuel_component.condry + 4.27e-04 * fuel_component.dendry * fuel_component.fmois #thermal conductivity of component adjusted for moisture
        interaction_index = interaction_index + 1
        for interacting_component in all_fuels[:i + 1]:
            interactions.tdry[interaction_index] = adjust_drytime(interaction_index, tf, tx, thd, conwet, fuel_component, interactions, env_var, sim_params) #save dimentionless time required to acheive dimensionless temperature rise required for the start of drying
            
            # Next, determine which componants are alight in spreading fire
            if interactions.tdry[interaction_index] >= dt: #check if the the time required for the start of drying is longer than a timestep
                continue
            if  tf <= (fuel_component.tpig + 10.0): #check if fire env temp has reached temp of ignition
                continue
    
            trt = time_to_ignition(dt, tf, interaction_index, fuel_component, interactions, sim_params, env_var)
            interactions.tign[interaction_index] = 0.5 * trt
            if dt > trt:
                fuel_component.flit = fuel_component.flit + interactions.xmat[interaction_index]
            interaction_index = interaction_index + 1
            
    nlit = 0
    trt = rindef
    
    #determine minimum ignition time and verify ignition exists
    interaction_index = 0
    for i, fuel_component in enumerate(all_fuels): #loop through fuel components
        if fuel_component.flit > 0.0: #check if fraction of each component currently alight is greater than 0
            nlit += 1
        interaction_index = interaction_index + 1
        for interacting_component in all_fuels[:i + 1]:
            trt = min(trt, interactions.tign[interaction_index])

    if nlit == 0:
        logging.critical("START ignites no fuel")
        return 2  # stop, START ignites no fuel

    # deduct trt from all time estimates, resetting time origin
    interaction_index = 0
    for i, fuel_component in enumerate(all_fuels): #loop through fuel components
        interaction_index = interaction_index + 1
        for interacting_component in all_fuels[:i + 1]:
            if interactions.tdry[interaction_index] < rindef:
                interactions.tdry[interaction_index] -= trt
            if interactions.tign[interaction_index] < rindef:
                interactions.tign[interaction_index] -= trt
            interaction_index = interaction_index + 1
                
    ad_Con = calc_dw_burning_rates(dt, tf, rindef, all_fuels, interactions, env_var, sim_params)

    return ad_Con


# subroutine STEP( dt , MXSTEP , now , maxno , number , wo , alfa ,
#  +                 dendry , fmois , cheat , condry , diam , tpig ,
#  +                 tchar , xmat , tambb , tpdry , fi , flit , fout ,
#  +                 tdry , tign , tout , qcum , tcum , acum , qdot ,
#  +                 ddot , wodot , work , u , d , r0 , dr , ch2o ,
#  +                 ncalls , maxkl , tin , fint , fid )#
# Updates status of all fuel component pairs and returns a snapshot#
#  Input parameters:#
#       tin =           start of current time step
#       dt =            time step , sec
#       MXSTEP =        max dimension of historical sequences
#       now =           index marks end of time step
#       maxno =         max number of fuel components
#       number =        actual number of fuel components
#       wo =            current ovendry loading for the larger of
#                       each component pair, kg / sq m
#       alfa =          dry thermal diffusivity of component , sq m / s
#       dendry =        ovendry density of component , kg / cu m
#       fmois =         moisture fraction of component
#       cheat =         specific heat capacity of component , J / kg K
#       condry =        ovendry thermal conductivity , w / sq m K
#       diam =          current diameter of the larger of each
#                       fuel component pair , m
#       tpig =          ignition temperature ( K ) , by component
#       tchar =         end - pyrolysis temperature ( K ) , by component
#       xmat =          table of influence fractions between components
#       tambb =         ambient temperature ( K )
#       tpdry =         temperature ( all components ) start drying ( K )
#       fi =            current fire intensity ( site avg ) , kW / sq m
#       work( k ) =     factor of heat transfer rate hbar * (Tfire - Tchar)
#                       that yields ddot( k )
#       fint( k ) =     correction to fi to compute local intensity
#                       that may be different due to k burning
#       fid =           fire intensity due to duff burning ... this is
#                       used to up the fire intensity for fuel pieces
#                       that are burning without interacting with others
#       plus the following constants and bookkeeping parameters
#       u , d , r0 , dr , ch20 , ncalls , maxkl#
#  Parameters updated [input and output]#
#       ncalls =        counter of calls to this routine ...
#                               = 0 on first call or reset
#                               cumulates after first call
#       flit =          fraction of each component currently alight
#       fout =          fraction of each component currently gone out
#       tdry =          time of drying start of the larger of each
#                       fuel component pair
#       tign =          ignition time for the larger of each
#                       fuel component pair
#       tout =          burnout time of larger component of pairs
#       qcum =          cumulative heat input to larger of pair , J / sq m
#       tcum =          cumulative temp integral for qcum ( drying )
#       acum =          heat pulse area for historical rate averaging
#       qdot =          history ( post ignite ) of heat transfer rate
#                       to the larger of component pair , W / sq m
#       ddot =          diameter reduction rate , larger of pair , m / s
#       wodot =         dry loading loss rate for larger of pair#
#  Constant parameters#
#       u =             mean horizontal windspeed at top of fuelbed
#       d =             fuelbed depth
#       r0 =            minimum value of mixing parameter
#       dr =            max - min value of mixing parameter
#       ch2o =          specific heat capacity of water , J / kg K
#       hvap =          heat of vaporization of water , J / kg

def get_preignite_params(i, j, fid, env_var:PointDynamic, fuel_component:FuelComponent):
    if j == 0: #alone case
       r = env_var.r0
       gi = env_var.fi + fid
    elif i == j: #self interaction case
       r = env_var.r0
       gi = env_var.fi
    else:  
       r = env_var.r0 + 0.5 * fuel_component.flit * env_var.dr
       gi = env_var.fi + fuel_component.flit * fuel_component.fint
    return r, gi

                    


def step(all_fuels, dt, now, tin, fid, fuel_component:FuelComponent, interactions:ComponentInteraction, env_var:PointDynamic, sim_params:GlobalStatic):
    
    now = now + 1 #timstep number, index marks end of time step
    tnow = tin #run time in seconds
    tnext = tnow + dt 
    tifi = tnow - ((now - 1) * dt)  # time when fire ignition phase ended ( at now = 1 )
    rindef = 1.0e30
    ad_Con = 0
    
    interaction_index = 0
    for i, fuel_component in enumerate(all_fuels): #loop through fuel components
        #interaction_index = interaction_index + 1
        row_length = i + 2
        for j in range(0, row_length):
            tdun = interactions.tout[interaction_index] #time when component went out
            if tnow >= tdun:  # see if larger component of has pair burned out
                interactions.ddot[interaction_index] = 0.0 #no more diameter reduction
                interactions.wodot[interaction_index] = 0.0 #no more mass loss
                continue  

            if tnext >= tdun: #check if component will burn out in the next timestep
                interactions.ddot[interaction_index] = interactions.diam[interaction_index] / (tdun - tnow) #diameter reduction in time left to burnout 
                interactions.wodot[interaction_index] = interactions.WOO[interaction_index] / (tdun - tnow) #mass loss in time left to burnout
                ad_Con = ad_Con + interactions.WOO[interaction_index] #add all remaining fuel to consumption total
                interactions.WOO[interaction_index] = 0.0 #no fuel left
                interactions.diam[interaction_index] = 0.0 
                continue

            # Larger component has not yet burned out, check if it is ignited
            tlit = interactions.tign[interaction_index]
            if tnow >= tlit: 
                ts = sim_params.tchar
                if j == 0:
                    r = env_var.r0 + 0.5 * env_var.dr #mixing ratio for alone case
                    gi = env_var.fi + fid
                else:                                      
                    r = env_var.r0 + 0.5 * (1.0 + fuel_component.flit) * env_var.dr #mixing ratio
                    gi = env_var.fi + fuel_component.fint + fuel_component.flit * fuel_component.fint
                    
                #calc average heat per second
                tf = TempF(gi, r, env_var.tamb)
                hf, hb, en = HeatExchange(interactions.diam[interaction_index], tf, ts, fuel_component.condry, interactions, env_var)
                qqq = hb * max(tf - ts, 0.0) #heat transfer rate
                tst = max(tlit, tifi) #time of ignition or burnout whichever happened later
                nspan = max(1, round((tnext - tst) / dt))  #number of timesteps since tst

                if nspan <= sim_params.MXSTEP: #check if max dimension of historical sequences is less than timesteps since tst
                    interactions.qdot[interaction_index - 1] = qqq
                else:
                    for interaction_index in range(2, sim_params.MXSTEP + 1):
                        interactions.qdot[interaction_index - 2] = interactions.qdot[interaction_index - 1]
                    interactions.qdot[interaction_index - 1] = qqq

                aint = (fuel_component.condry / hb)**2
                interactions.acum[interaction_index] = interactions.acum[interaction_index] + (aint * dt) #heat pulse area for historical rate averaging
                tav1 = tnext - tlit
                tav2 = interactions.acum[interaction_index] / fuel_component.alfa 
                tav3 = (interactions.diam[interaction_index] / 4.0)**2 / fuel_component.alfa
                tavg = tav1
                if tav2 < tavg: 
                    tavg = tav2
                if tav3 < tavg:
                    tavg = tav3   
                qdsum = 0.0 
                tspan = 0.0 #amount of time passed since ignition to current timestep
                deltim = dt #timestep
                for index in range(min(nspan, sim_params.MXSTEP), 0, -1):
                    if index == 0:  # ==1
                        deltim = tnext - tspan - tlit #alone case
                    if tspan + deltim >= tavg:
                        deltim = tavg - tspan
                    qdsum = qdsum + interactions.qdot[interaction_index] * deltim #sum of heat energy since ignition
                    tspan = tspan + deltim
                    if tspan >= tavg:
                        break

                qdavg = max(qdsum / tspan, 0.0) #average heat/second
                interactions.ddot[interaction_index] = qdavg * fuel_component.work #diameter reduction rate
                dnext = max(0.0, interactions.diam[interaction_index] - dt * interactions.ddot[interaction_index]) #next diameter size
                wnext = interactions.WOO[interaction_index] * (dnext / interactions.diam[interaction_index])**2 #next fuel load

                if dnext == 0.0 and interactions.ddot[interaction_index] > 0.0: #consume the last but of diameter
                    interactions.tout[interaction_index] = tnow + interactions.diam[interaction_index] / interactions.ddot[interaction_index]
                elif 0.0 < dnext < interactions.diam[interaction_index]: #still fuel left to consume
                    interactions.tout[interaction_index] = tnow + (interactions.diam[interaction_index] / (interactions.diam[interaction_index] - dnext)) * dt #time component will burnout

                if qdavg <= sim_params.MXSTEP:  
                    interactions.tout[interaction_index] = 0.5 * (tnow + tnext) #time component will burnout

                ddt = min(dt, (interactions.tout[interaction_index] - tnow))
                interactions.wodot[interaction_index] = (interactions.WOO[interaction_index] - wnext) / ddt #update consumption rate
                interactions.diam[interaction_index] = dnext #update diameter size
                ad_Con = ad_Con + (interactions.WOO[interaction_index] -  wnext) #total amount consumed
                interactions.WOO[interaction_index] = wnext #update remaining fuel load
                continue

            # See if larger component has reached outer surface drying stage yet
            dryt = interactions.tdry[interaction_index]
            if tnow >= dryt and tnow < tlit: #check of drying has started but ignition has not occured
                r, gi = get_preignite_params(i, j, fid, env_var, fuel_component)
                tf = TempF(gi, r, env_var.tamb)
                ts = env_var.tamb
                dia = interactions.diam[interaction_index]

                hf, hb, en = HeatExchange(interactions.diam[interaction_index], tf, ts, fuel_component.condry, interactions, env_var)
                dqdt = hb * max(0.0, tf - ts) #heat transfer rate
                interactions.qcum[interaction_index] += dqdt * dt # cumulative heat input to larger of pair , J / sq m
                interactions.tcum[interaction_index] += max(0.0, tf - ts) * dt # cumulative temp integral for qcum ( drying )
                dteff = interactions.tcum[interaction_index] / (tnext - dryt) #effective timestep
                heff = interactions.qcum[interaction_index] / interactions.tcum[interaction_index] #effective heat transfer rate
                tfe = ts + dteff #effective fire environment temp
                dtlite = rindef

                #calc time of ignition
                if tfe > (fuel_component.tpig + 10.0):
                    dtlite = TIgnite( sim_params.tpdry, fuel_component.tpig, tf, fuel_component.condry, sim_params.cheat , fuel_component.fmois, fuel_component.dendry, heff, env_var.tamb, sim_params)
                interactions.tign[interaction_index] = 0.5 * (dryt + dtlite)

                # If larger component will ignite before time step over , must interpolate
                if tnext > interactions.tign[interaction_index]:
                    ts = sim_params.tchar
                    hf, hb, en = HeatExchange(interactions.diam[interaction_index], tf, ts, fuel_component.condry, interactions, env_var)
                    interactions.qdot[interaction_index] = hb * max(tf - ts, 0.0)

                continue
            

            # If larger component still coming up to drying temperature , accumulate
            # heat input and driving temperature difference , predict drying start
            if tnow < dryt:
                factor = fuel_component.fmois * fuel_component.dendry
                conwet = fuel_component.condry + 4.27e-04 * factor
                r, gi = get_preignite_params(i, j, fid, env_var, fuel_component)
                tf = TempF(gi, r, env_var.tamb)
                if tf <= (sim_params.tpdry + 10.0):
                    continue
                
                dia = interactions.diam[interaction_index]
                ts = 0.5 * (env_var.tamb + sim_params.tpdry)
    
                hf, hb, en = HeatExchange(env_var.u, env_var.d, dia, tf, ts, fuel_component.condry)
    
                dtcum = max((tf - ts) * dt, 0.0)
                interactions.tcum[interaction_index] = interactions.tcum[interaction_index] + dtcum
                interactions.qcum[interaction_index] = interactions.qcum[interaction_index] + (hb * dtcum)
                he = interactions.qcum[interaction_index] / interactions.tcum[interaction_index]
                dtef = interactions.tcum[interaction_index] / tnext
                thd = (sim_params.tpdry - env_var.tamb) / dtef
    
                if thd > 0.9:
                    continue
                
                biot = he * dia / conwet
                dryt = DryTime(biot, thd)
                cpwet = sim_params.cheat + sim_params.ch2o * fuel_component.fmois
                fac = (0.5 * dia)**2 / conwet
                fac = fac * cpwet * fuel_component.dendry
                interactions.tdry[interaction_index] = fac * dryt

                if interactions.tdry[interaction_index] < tnext:
                    ts = sim_params.tpdry
                    hf, hb, en = HeatExchange(env_var.u, env_var.d, dia, tf, ts, fuel_component.condry)
                    dqdt = hb * (tf - ts)
                    delt = tnext - interactions.tdry[interaction_index]
                    interactions.qcum[interaction_index] = dqdt * delt
                    interactions.tcum[interaction_index] = (tf - ts) * delt

        
                    #See if ignition to occur before time step complete 
                    if tf <= (fuel_component.tpig + 10.0):
                        continue
                    
                    dtlite = TIgnite( sim_params.tpdry, fuel_component.tpig, tf, fuel_component.condry, sim_params.cheat , fuel_component.fmois, fuel_component.dendry, hb, env_var.tamb, sim_params)
                    interactions.tign[interaction_index] = 0.5 * (interactions.tdry[interaction_index] + dtlite)

                    if tnext > interactions.tign[interaction_index]:
                        ts = sim_params.tchar
                        interactions.qdot[interaction_index] = hb * max(tf - ts, 0.0)



    # update fractions ignited and burned out, to apply to next step start
    interaction_index = 0
    for i, fuel_component in enumerate(all_fuels): #loop through fuel components
        row_length = i + 2
        fuel_component.flit = 0.0
        fuel_component.fout = 0.0
        #interaction_index = interaction_index + 1
        for j in range(0, row_length):
            if tnext >= interactions.tign[interaction_index]:
                flag = True
            else:
                flag = False
            if flag and tnext <= interactions.tout[interaction_index]:
                fuel_component.flit = fuel_component.flit + interactions.xmat[interaction_index]
            if tnext > interactions.tout[interaction_index]:
                fuel_component.fout = fuel_component.fout + interactions.xmat[interaction_index]
            interaction_index = interaction_index + 1


# Name: DuffBurn
# Desc: Duff burning rate (ergo, intensity) and duration
#  In: f_DufConPerCent.....Duff Consumed Percent Fofem calculation
#                          as a whole number, we convert it in here
#      wdf......Duff Dry Weight
#      dfm......Duff Moisture
#
# Out: *dfi..........Duff Fire Intensity
#      *tdf..........Amount of Time Duff will burn out
#      *ad_Duf_CPTS..Amount of Duff Consumed Per Time Step


def DuffBurn(wdf, dfm, f_DufConPerCent):
    dfi = 0
    tdf = 0
    ad_Duf_CPTS = 0

    if wdf <= 0 or dfm >= 1.96:  # no consumption will occur
        f_DufConPerCent = 0

    dfi = FireInt_DuffType(dfm, e_DuffType)
    
    if f_DufConPerCent >= 0 and f_DufConPerCent <= 100:
        ff = f_DufConPerCent/100
    else:
        ff=0.837-0.426*dfm #this is the older version, now default
    tdf = 10000 * ff * wdf / (7.5 - 2.7 * dfm)

    if tdf == 0:  # prevent division by 0
        ad_Duf_CPTS = 0
    else:
        ad_Duf_CPTS = (ff * wdf) / tdf

    return ad_Duf_CPTS, tdf, dfi  # duff consumed per timestep

def FireInt_DuffType(Rm, DuffType):
    if DuffType == e_DuffType.PeatLow:
        f = 11.25 - (4.05 * Rm)   
    elif DuffType == e_DuffType.PeatHigh:
        f = 15.00 - (5.40 * Rm)
    elif DuffType == e_DuffType.DuffLow:
        f = 18.75 - (6.75 * Rm)
    elif DuffType == e_DuffType.DuffHigh:
        f = 22.50 - ( 8.10 * Rm )
    else:    
        f = 11.25 - (4.05 * Rm) #default
    return f
    
    


# NAME: OvLaps
#
# wdry , sigma , dendry , ak , number , maxno , max , beta , elam , alone , area )
#  Computes the interaction matrix elam( j , k ) which apportions the
#  influence of smaller and equal size pieces on each size class for the
#  purpose of establishing the rates at which the elements burn out.
#  Input quantities are:  wdry , the ovendry mass per unit area of each
#  element available for burning after the passage of the igniting surface
#  fire;  sigma , the particle's surface / volume ratio , and dendry , the
# ovendry mass density of the particle; ak a dimensionless parameter that
#  scales the planform area of a particle to its area of influence. There
#  are "number" separate particle classes, of a maximum number = maxno.
#  It is assumed that the lists are ordered on size class (nonincreasing
#  surface / volume ratio). List "alone" gives the fraction of each loading
#  that is not influenced by any other category.
#  double wdry[MAXNO] , sigma[MAXNO] , dendry[MAXNO];
#  double beta[MAXKL] , elam[MAXNO][MAXNO] , alone[MAXNO];
#  double area[MAXNO];



def get_area_of_influence(fuel_component:FuelComponent, interacting_component:FuelComponent):
    ak = 3.25 * math.exp(-20.0 * (interacting_component.fmois ** 2)) #ak is a dimensionless parameter that scales the platform area of a particle to its area of influence.
    siga = ak * fuel_component.sigma / math.pi #scaled surface area to volume ratio
    a = siga * interacting_component.wdry / interacting_component.dendry #multiply sigma (A/V) by volume (mass/density) to get area

    return a

#def get_interaction_baseindex(i:int): # i is 0-indexed
#    return int(0.5 * (i+1) * (i+2))

def OverLaps(all_fuels:list, interactions:ComponentInteraction):
    interaction_index = 0 #start at the unused element of the matrix (see doc)
    
    for i, fuel_component in enumerate(all_fuels): #loop through fuel components
        
        interaction_index = interaction_index + 1 #skip over the 'alone' index, we will fill in later
            
        for interacting_component in all_fuels[:i]: #loop through interacting fuel components
            area_ofinfluence = get_area_of_influence(fuel_component, interacting_component)
            interactions.xmat[interaction_index] = min(1.0, area_ofinfluence) #store cross coupling factor
            interaction_index = interaction_index + 1
            
        #fill in 'self interaction' with self area
        area_ofinfluence_self = get_area_of_influence(fuel_component, fuel_component)#special case where the component is interacting with itself 
        fuel_component.area = max(1.0 - math.exp(-area_ofinfluence_self), 1e-30) #area decreases exponentially
        interactions.xmat[interaction_index] = fuel_component.area #store cross coupling factor
        interaction_index = interaction_index + 1
    
    interaction_index = 0
    for i, fuel_component in enumerate(all_fuels): #loop through fuel components
        row_length = i + 2  #each 'row' contains i+2 elements (i+1 elements plus 'alone' element)

        frac = sum(interactions.xmat[interaction_index + 1 : interaction_index + row_length]) #fraction of each loading influenced by interacting components
        #if row adds to more than one then normalize all non-alone indexes to 1 (if it is less than one it will be padded out with 'alone' below)
        if frac > 1.0:
            for j in range(1, row_length):
                interactions.xmat[interaction_index + j] = interactions.xmat[interaction_index + j] / frac
                
            interactions.xmat[interaction_index] = 0 #alone index
        else:
            interactions.xmat[interaction_index] = 1.0-frac #the fraction of each loading that is not influenced by interacting components
                
        interaction_index = interaction_index + row_length #increment by previous row length

# Name: Sorter
# Desc: Sorts fuel element list in order of increasing size (decreasing sigma)
#        For elements with same size, order determined on increasing moisture
#        content (fmois).  If items have same size and moisture content, order
#        on the basis of increasing mass density (dendry).  "number" elements are
#        included in the list, which has a maximum length of "maxno".  The integer
#        list:  key( j ) , j = 1 , number holds the indices in order, so other
#        fuel parameters can be ordered and associated as necessary.
# in:     maxno , number , sigma , fmois , dendry , key )


def Sorter(fuel_components:list):
    fuel_components.sort(key = lambda component: (-component.sigma, component.fmois, component.dendry))
 


# Name: Arrays
# Desc: subroutine ARRAYS( maxno , number , wdry , ash , dendry , fmois ,
#    +                   sigma , htval , cheat , condry , tpig , tchar ,
#    +                   diam , key , work , ak , elam , alone , xmat ,
#    +                   wo , maxkl )
#  Orders the fuel description arrays according to the paradigm described in
#  subroutine SORTER and computes the interaction matrix xmat from the array
#  elam and the list alone returned from subroutine OVLAPS.  Parameters in
#  arrays are defined in terms of initial values as:
#       wdry            ovendry mass loading , kg / sq m
#       ash             mineral content , fraction dry mass
#       dendry          ovendry mass density , kg / cu m
#       fmois           moisture content , fraction dry mass
#       sigma           surface to volume ratio , 1 / m
#       htval           low heat of combustion , J / kg
#       cheat           specific heat capacity , ( J / K ) / kg dry mass
#       condry          thermal conductivity , W / m  K , ovendry
#       tpig            ignition temperature , K
#       tchar           char temperature , K
#       diam            initial diameter , m [ by interaction pairs ]
#       key             ordered index list
#       work            workspace array
#       elam            interaction matrix from OVLAPS
#       alone           noninteraction fraction list from OVLAPS
#       xmat            consolidated interaction matrix
#       wo              initial dry loading by interaction pairs


def Arrays(all_fuels, interactions:ComponentInteraction):
    

    Sorter(all_fuels)  # call SORTER( maxno , number , sigma , fmois , dendry , key 
        
    OverLaps(all_fuels, interactions)  # call OVLAPS( wdry , sigma , dendry , ak , number , maxno , maxkl , xmat , elam , alone )
        
    interaction_index = 0
    
    for i, fuel_component in enumerate(all_fuels): #loop through fuel components
        row_length = i + 2  #each 'row' contains i+2 elements (i+1 elements plus 'alone' element)
        
        componant_diam = 4.0 / fuel_component.sigma #diameter of fuel component
            
        for j in range(row_length): #loop through interacting fuel components
            interactions.diam[interaction_index] = componant_diam
            interaction_index = interaction_index + 1
            interactions.WOO[interaction_index]  = fuel_component.wdry * interactions.xmat[interaction_index]

            

# Name: BRN_Run
# Desc: Run burnup.
# Note-1: a negative value in gf_CriInt set by the caller indicates that
#         the user wants to do the emissions the old(original) way, otherwise
#         a positve value will cause the emissions to be done the new way with
#         the new factors.
#         When doing the old way the emission factors are already set here,
#         but when doing the new way the caller needs to supply them, see
#         the BRN_SetEmis() function
#
#   In: cr_LoadFN.........name of output Post Load (remaining load)
#                         if empty string then no file will be created
#       cr_EmisFN........name of output Emissions File, if the is an empty
#                         string then no file will be created.
#       f_DufConPerCent..Percent of Duff Consumed
#                         Send in as a whole number 0 -> 100
#                         NOTE: send in a -1 and this will calc duff the
#                         old way with a defualt
#
#  Ret: 1 - OK
#       2 - burnup can't ignite
#       0 - Error, the message is in the object

#all fuel is a list of all fuel components


def brn_run(hsfbdcon: HSFBDCon, flinput: FuelloadInput, con_out: ConOutput, env_var:PointDynamic, all_fuel:FuelComponent, sim_params:GlobalStatic):

    sim_params = GlobalStatic()  
    nruns = 0

    d_HerShr = con_out.f_HerCon + con_out.f_ShrCon  # total herb shrub load

    if sim_params.ntimes == 0 or sim_params.number == 0:
        print("sim_params.ntimes = 0 or sim_params.number = 0")
        ret = 0
        
    Arrays(all_fuel)
    now = 1
    d_Time = env_var.ti

    # Consume duff
    f_DufConPerCent = duff_manager(hsfbdcon, flinput, sim_params)  # percent duff consumed

    d_tdf, ad_Duf_CPTS = DuffBurn(env_var.wdf, env_var.dfm, f_DufConPerCent)
    d_Duf_Tot = ad_Duf_CPTS * d_tdf

    # do the first time step (60 seconds)
    i, d_ConWooLit = start(d_Time, now)
    if i != 0:
        i_ret = 2

    fi = FireIntensity()
    d_DuffCon = Duff_CPTS(d_Duf_Tot, ad_Duf_CPTS, 60)

    # TODO: what is d_ConBraFol
    f_ConBraFol = con_out.f_BraCon + con_out.f_FolCon
    d_FBfi = BRN_Intensity(f_ConBraFol, 60)

    d = tpa_to_kisq(d_HSt)
    d = d + tpa_to_kisq(f_ConBraFol)

    d_1FI = fi + d_HSfi

    # calculate consumption
    # TODO: what are con and d_HerShr? where are they defined?
    es_calc(con, d_ConWooLit, d_DuffCon, d_HerShr, d_Time, fi)

    fi = fi + d_HSfi + d_FBfi  # fire intensity for all fuels

    if d_Time > d_tdf:  # after this time duff will burn out
        d_DFI = 0

    # do timesteps (15s default)
    while now < -sim_params.number:  # max time steps to do
        Step(sim_params.dt, d_Time, d_DFI, nruns, d_ConWooLit)
        now = now + 1
        d_Time = d_Time + sim_params.dt

        if d_Time > d_tdf:  # past this time duff will burn out
            d_DFI = 0

        fi = FireIntensity()  # fire intensity wood litter
        # TODO: Add HSB_Get
        d_HSt = HSB_Get(sim_params.dt)  # herb shr consumed this time step
        d_HSfi = BRN_Intensity(d_HSt, sim_params.dt)
        d_HSkg = tpa_to_kisq(d_HSt)  # herb shrub to kilograms
        fi = fi + d_HSfi  # fire intensity wood litter herb shrub

        d_DuffCon = Duff_CPTS(d_Duf_Tot, ad_Duf_CPTS, 15)  # duff that burns this time step

        # calculate consumption
        es_calc(Con, d_ConWooLit, d_DuffCon, d_HerShr, d_Time, fi)

        # save outputs

        if fi <= sim_params.fimin:  # minimum fire intensity needed to maintain burning
            if d_Duf_Tot != 0:
                break

    return

    
