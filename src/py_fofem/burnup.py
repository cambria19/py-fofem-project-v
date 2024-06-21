import logging
import json
import math
import numpy as np
from .datatypes import FuelloadInput, FuelComponent, ComponentInteraction, GlobalStatic, PointDynamic, Consumption, ConOutput, e_DuffType, SigmaVals, Emission
from .duff import duff_manager
from .es_calc import save_consumed_amounts, es_calc
from .utils import loc, tpa_to_kisq
from .sfi import HSBI_FirstMinute, HSBI_Next
import csv

from cffi import FFI
import pytest




#make an FFI object
ffi = FFI()

#FFI-style headers - these files describe functions in ffi c-like format.
headers_directory = "tests/ffi_headers"
header_paths = [f"{headers_directory}/spatial_cffi_structs.cffih", f"{headers_directory}/spatial_cffi_funcs.cffih"]


for path in header_paths:
    with open(path, 'r') as myfile:
        source = myfile.read()
        ffi.cdef(source)
        
#ffi.cdef("int myfunc(int input, int *output);")
#TODO: make sure that dylib filenames are always correct
#path_dylib_fofem = "tests/fofem/build/libfofem_debug_c.dylib"
path_dylib_fofem = "tests/SpatialFOFEM/build/libspatialfofem_debug_c.dylib"
c_fofem_lib = ffi.dlopen('tests/SpatialFOFEM/build/libspatialfofem_debug_c.dylib')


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


def Duff_CPTS(effective_duff_load, d_Duf_CPT, d_timeSec):
    if effective_duff_load == 0:  # no duff left
        d_AmtCon =  0
    if d_Duf_CPT == 0:  # nothing being consumed
        d_AmtCon = 0
    
    d_AmtCon = d_Duf_CPT * d_timeSec

    if effective_duff_load >= d_AmtCon:  # check if there is enough left to consumed
        effective_duff_load = effective_duff_load - d_AmtCon  # reduce total 
    else:  # not enough left so consumed the rest
        d_AmtCon = effective_duff_load
        effective_duff_load = 0
    return d_AmtCon, effective_duff_load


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


def FireIntensity(all_fuels, interactions:ComponentInteraction, con:Consumption, sim_params:GlobalStatic):
    #TODO check how moisture is handled, latent heat?, 
    d_TotFla = 0
    d_TotSmo = 0
    fi_sum = 0
    noduffsum = 0
    wnoduffsum = 0
    interaction_index = 0 
    
    if con.fi_fudgefac1 != 0:                 # A kludge to save what the    
          interactions.wodot[0]= con.fi_fudgefac1               # 'Start' function was trashing
          con.fi_fudgefac1 = 0                         # This will only happen on the 
    if con.fi_fudgefac2 != 0:                 # first time step              
          interactions.wodot[1]= con.fi_fudgefac2
          con.fi_fudgefac2 = 0 
 
    for i, fuel_component in enumerate(all_fuels): #loop through fuel components
        row_length = i + 2  #each 'row' contains i+2 elements (i+1 elements plus 'alone' element)
        wnoduff = sum(interactions.wodot[interaction_index + 1 : interaction_index + row_length]) #sum dry loading loss rate of larger component for all interactions
        wdotk = wnoduff + interactions.wodot[interaction_index]
        term = (1.0 - sim_params.ash) * sim_params.htval * wdotk * 1e-03 #non ash fuel * heat of combustion * comsumption rate * 1e-3
        noduffterm = (1.0 - sim_params.ash) * sim_params.htval * wnoduff * 1e-03 #non ash fuel * heat of combustion * comsumption rate * 1e-3
        
        
        if fuel_component.area > 1e-8: 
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


def HeatExchange(dia, tf, ts, cond, u, d):
    g = 9.8  # gravity
    vis = 7.5e-5
    a = 8.75e-3
    b = 5.75e-5
    rad = 5.67e-08
    fmfac = 0.382
    hradf = 0.5

    
    if dia > b:
        v = math.sqrt((u * u) + (0.53 * g * d))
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
    hf_x, hb_x, en_x = HeatExchange(interactions.diam[interaction_index], fire_env_temp, mean_surface_temp, conwet, env_var.u, env_var.d)
    dryt = DryTime(en_x, theta) #dimentionless time required to acheive dimensionless temperature rise required for the start of drying
    cpwet = sim_params.cheat + fuel_component.fmois * sim_params.ch2o #heat capacity of wet componant
    fac = ((0.5 *interactions.diam[interaction_index]) ** 2 / conwet) * fuel_component.dendry * cpwet #account for changing fac as drying occurs
    return fac * dryt #acount for change in time required for drying as the heat capacity and conductivity of the wood change as it dries. 

def time_to_ignition(dt, tf, interaction_index, fuel_component:FuelComponent, interactions:ComponentInteraction, sim_params:GlobalStatic, env_var:PointDynamic):
    ts = 0.5 * (sim_params.tpdry + fuel_component.tpig) #surface temperature = average surface drying temp and ignition temp
    hf, hb, en = HeatExchange(interactions.diam[interaction_index], tf, ts, sim_params.condry, env_var.u, env_var.d)   
    interactions.tcum[interaction_index]  = max((tf - ts) * (dt-interactions.tdry[interaction_index]), 0.0) #difference between fire env temp and surface temp * timestep 
    interactions.qcum[interaction_index]  = hb * interactions.tcum[interaction_index] #cumulative heat input to larger of pair , J / sq m 

    dtign = TIgnite( sim_params.tpdry, fuel_component.tpig, tf, sim_params.condry, sim_params.cheat, fuel_component.fmois, fuel_component.dendry, hb, env_var.tamb, sim_params)
    return interactions.tdry[interaction_index] + dtign #time to ignition including drying and ignition delay

def empirical_burn_rate_factor(fuel_component:FuelComponent, sim_params:GlobalStatic):
    fuel_component.alfa = sim_params.condry / (fuel_component.dendry * sim_params.cheat) # dry thermal diffusivity of component , sq m / s
    delm = 1.67 * fuel_component.fmois          # effect of moisture on burning rate (scale factor)
    heatk = fuel_component.dendry / 446.0       # effect of componant mass density (empirical)
    return heatk * 2.01e06 * (1.0 + delm)       # empirical burn rate factor J/cu m -K
    
def calc_dw_burning_rates(dt, tf, rindef, ad_Con, all_fuels:list, fuel_component:FuelComponent, interactions:ComponentInteraction, env_var:PointDynamic, sim_params:GlobalStatic, con:Consumption):
    #Go through all component pairs and establish burning rates
    #for all componants that are ignited, extrapolate to end time dt
    interaction_index = 0
    for i, fuel_component in enumerate(all_fuels): #loop through fuel components
        row_length = i + 2
        if fuel_component.flit == 0.0:      #not ignited
            for j in range(row_length):
                interactions.ddot[interaction_index] = 0.0 #diameter reduction rate , larger of pair , m / s
                interactions.tout[interaction_index] = rindef #burnout time of larger component of pairs
                interactions.wodot[interaction_index] = 0.0 #dry loading loss rate for larger of pair
                interaction_index = interaction_index + 1
        else: #ignited
            ts = sim_params.tchar #surface temp is char temp
            
            for j in range(row_length):
                hf, hb, en = HeatExchange(interactions.diam[interaction_index], tf, ts, sim_params.condry, env_var.u, env_var.d) #calc hf (film heat transfer coefficient), 
                                                              #hb ("effective" film heat transfer coefficient including radiation heat transfer), 
                                                              #c (wood's thermal conductivity)
                                                              #en (themodified Nusselt number used to estimate onset of surface drying)
                interactions.qdot[interaction_index][0] = hb * max((tf - ts), 0.0) #history ( post ignite ) of heat transfer rate 
                aint = (sim_params.condry / hb) ** 2
                ddt = dt - interactions.tign[interaction_index] #time since ignition
                interactions.acum[interaction_index] = aint * ddt #heat pulse area for historical rate averaging
                interactions.ddot[interaction_index] = interactions.qdot[interaction_index][0] * fuel_component.work #diameter reduction rate , larger of pair , m / s
                interactions.tout[interaction_index] = interactions.diam[interaction_index] / interactions.ddot[interaction_index]       #time burned out is diameter/diameter reduction rate
                dnext = max(0.0, (interactions.diam[interaction_index] - ddt * interactions.ddot[interaction_index])) #new diameter = old diameter - time since ignition * diameter reduction rate
                wnext = interactions.WOO[interaction_index] * ((dnext / interactions.diam[interaction_index]) ** 2) #update fuel load
                interactions.wodot[interaction_index] = (interactions.WOO[interaction_index] - wnext) / ddt #dry loading loss rate for larger of pair
                interactions.diam[interaction_index] = dnext #set new diameter
                ad_Con = ad_Con + (interactions.WOO[interaction_index] -  wnext) #consumed woody fuels and litter

                interactions.WOO[interaction_index] = wnext #set new dry loading of ignition pairs
            
                df = 0.0
                if dnext <= 0.0: #no fuel left
                    df = interactions.xmat[interaction_index] #consolidated interaction matrix
                    if interaction_index == 0:
                        con.fi_fudgefac1 = interactions.wodot[interaction_index]
                    elif interaction_index == 1:
                        con.fi_fudgefac2 = interactions.wodot[interaction_index]
                    interactions.wodot[interaction_index] = 0
                    interactions.ddot[interaction_index] = 0

                fuel_component.flit -= df #update fraction of each component currently alight
                fuel_component.fout += df #update fraction of each component currently gone out
                interaction_index = interaction_index + 1
        
    return ad_Con
    
def start(all_fuels, dt, interactions:ComponentInteraction, env_var:PointDynamic, sim_params:GlobalStatic, con:Consumption):
    rindef = 1.0e30
    ad_Con = 0
    for i, fuel_component in enumerate(all_fuels): #loop through fuel components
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
        conwet = sim_params.condry + 4.27e-04 * fuel_component.dendry * fuel_component.fmois #thermal conductivity of component adjusted for moisture
        row_length = i + 2
        for j in range(0, row_length):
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
        row_length = i + 2
        for j in range(0, row_length):
            trt = min(trt, interactions.tign[interaction_index])
            interaction_index = interaction_index + 1

    if nlit == 0:
        logging.critical("START ignites no fuel")
        return 2  # stop, START ignites no fuel

    # deduct trt from all time estimates, resetting time origin
    interaction_index = 0
    for i, fuel_component in enumerate(all_fuels): #loop through fuel components
        row_length = i + 2
        for j in range(0, row_length):
            if interactions.tdry[interaction_index] < rindef:
                interactions.tdry[interaction_index] -= trt
            if interactions.tign[interaction_index] < rindef:
                interactions.tign[interaction_index] -= trt
            interaction_index = interaction_index + 1
                
    ad_Con = calc_dw_burning_rates(dt, tf, rindef, ad_Con, all_fuels, fuel_component, interactions, env_var, sim_params, con)
    return 0
    #return ad_Con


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

def get_preignite_params(i, j, fid, env_var:PointDynamic, interacting_component:FuelComponent):
    if j == 0: #alone case
       r = env_var.r0
       gi = env_var.fi + fid
    elif (i + 1) == j: #self interaction case
       r = env_var.r0
       gi = env_var.fi
    else:  
       r = env_var.r0 + 0.5 * interacting_component.flit * env_var.dr
       gi = env_var.fi + interacting_component.flit * interacting_component.fint
    return r, gi

def calc_avg_heat_per_sec(interaction_index, tnext, dt, gi, r, tamb, diameter, ts, tlit, tifi, fuel_component:FuelComponent, interactions:ComponentInteraction, env_var:PointDynamic, sim_params:GlobalStatic):
    #calc average heat per second
    tf = TempF(gi, r, tamb)
    hf, hb, en = HeatExchange(diameter, tf, ts, sim_params.condry, env_var.u, env_var.d)
    qqq = hb * max(tf - ts, 0.0) #heat transfer rate
    tst = max(tlit, tifi) #time of ignition or end of ignition phase
    nspan = max(1, round((tnext - tst) / dt))  #number of timesteps since t
    if nspan <= sim_params.MXSTEP: #check if max dimension of historical sequences is less than timesteps since tst
        interactions.qdot[interaction_index][nspan-1] = qqq
    else:
        for mu in range(2, sim_params.MXSTEP + 1):
            interactions.qdot[interaction_index][mu-2] = interactions.qdot[interaction_index][mu-1]
        interactions.qdot[interaction_index][sim_params.MXSTEP-1] = qqq
    aint = (sim_params.condry / hb)**2
    interactions.acum[interaction_index] = interactions.acum[interaction_index] + (aint * dt) #heat pulse area for historical rate averaging
    tav1 = tnext - tlit
    tav2 = interactions.acum[interaction_index] / fuel_component.alfa 
    tav3 = (diameter / 4.0)**2 / fuel_component.alfa
    tavg = tav1
    if tav2 < tavg: 
        tavg = tav2
    if tav3 < tavg:
        tavg = tav3 
    index = min(nspan, sim_params.MXSTEP);  
    qdsum = 0.0 
    tspan = 0.0 #amount of time passed since ignition to current timestep
    deltim = dt #timestep
    for index in range(min(nspan, sim_params.MXSTEP)-1, -1, -1):
        if index == 0:  
            deltim = tnext - tspan - tlit #alone case
        if (tspan + deltim) >= tavg:
            deltim = tavg - tspan
        qdsum = qdsum + (interactions.qdot[interaction_index][index] * deltim) #sum of heat energy since ignition
        tspan = tspan + deltim
        if tspan >= tavg:
            break
        
    return max(0.0, qdsum / tspan) #average heat/second


def drying_not_burning(i, j, interaction_index, dt, tnext, tnow, dryt, fid, rindef, ad_Con, env_var:PointDynamic, fuel_component:FuelComponent, interacting_component:FuelComponent, interactions:ComponentInteraction, sim_params:GlobalStatic):
    r, gi = get_preignite_params(i, j, fid, env_var, interacting_component)
    tf = TempF(gi, r, env_var.tamb)
    ts = env_var.tamb
    dia = interactions.diam[interaction_index]
    hf, hb, en = HeatExchange(interactions.diam[interaction_index], tf, ts, sim_params.condry, env_var.u, env_var.d)
    dqdt = hb * max(0.0, tf - ts) #heat transfer rate
    interactions.qcum[interaction_index] += dqdt * dt # cumulative heat input to larger of pair , J / sq m
    interactions.tcum[interaction_index] += max(0.0, tf - ts) * dt # cumulative temp integral for qcum ( drying )
    dteff = interactions.tcum[interaction_index] / (tnext - dryt) #effective timestep
    heff = interactions.qcum[interaction_index] / interactions.tcum[interaction_index] #effective heat transfer rate
    tfe = ts + dteff #effective fire environment temp
    dtlite = rindef
    #calc time of ignition
    if tfe > (fuel_component.tpig + 10.0):
        dtlite = TIgnite( sim_params.tpdry, fuel_component.tpig, tfe, sim_params.condry, sim_params.cheat , fuel_component.fmois, fuel_component.dendry, heff, env_var.tamb, sim_params)
    interactions.tign[interaction_index] = 0.5 * (dryt + dtlite)
    # If larger component will ignite before time step over , must interpolate
    if tnext > interactions.tign[interaction_index]:
        ignite_before_tnext(tf, dia, ad_Con, interaction_index, dt, tnext, tnow, env_var, fuel_component, interactions, sim_params)
        

def ignite_before_tnext(tf, dia, ad_Con, interaction_index, dt, tnext, tnow, env_var:PointDynamic, fuel_component:FuelComponent, interactions:ComponentInteraction, sim_params:GlobalStatic):
    # If larger component will ignite before time step over , must interpolate
    ts = sim_params.tchar
    hf, hb, en = HeatExchange(interactions.diam[interaction_index], tf, ts, sim_params.condry, env_var.u, env_var.d)
    interactions.qdot[interaction_index][0] = hb * max(tf - ts, 0.0)
    interactions.ddot[interaction_index] = interactions.qdot[interaction_index][0] * fuel_component.work
    delt = tnext - interactions.tign[interaction_index]
    dnext = max(0.0, dia - delt * interactions.ddot[interaction_index])
    wnext = interactions.WOO[interaction_index] * (dnext / dia)**2
    if dnext == 0.0:
      interactions.tout[interaction_index] = tnow + dia / interactions.ddot[interaction_index]
    elif (dnext > 0.0) and (dnext < dia):
      rate = dia / (dia - dnext)
      interactions.tout[interaction_index] = tnow + rate * dt
    if (interactions.tout[interaction_index] > tnow):
      ddt = min(dt, (interactions.tout[interaction_index] - tnow))
      interactions.wodot[interaction_index] = (interactions.WOO[interaction_index] - wnext) / ddt
    else:
      interactions.wodot[interaction_index] = 0.0
    interactions.diam[interaction_index] = dnext
    ad_Con = ad_Con + (interactions.WOO[interaction_index] - wnext)
    interactions.WOO[interaction_index] = wnext
    


def step(all_fuels, dt, now, tin, fid, interactions:ComponentInteraction, env_var:PointDynamic, sim_params:GlobalStatic):
    
    tnow = tin #run time in seconds
    tnext = tnow + dt 
    tifi = tnow - ((now - 1) * dt)  # time when fire ignition phase ended ( at now = 1 )
    rindef = 1.0e30
    ad_Con = 0
    
    interaction_index = 0
    for i, fuel_component in enumerate(all_fuels): #loop through fuel components
        for j, interacting_component in enumerate([FuelComponent()] + all_fuels[:i+1]):
            tdun = interactions.tout[interaction_index] #time when component went out
            if tnow >= tdun:  # see if larger component of has pair burned out
                interactions.ddot[interaction_index] = 0.0 #no more diameter reduction
                interactions.wodot[interaction_index] = 0.0 #no more mass loss
                interaction_index = interaction_index + 1
                continue  

            if tnext >= tdun: #check if component will burn out in the next timestep
                interactions.ddot[interaction_index] = interactions.diam[interaction_index] / (tdun - tnow) #diameter reduction in time left to burnout 
                interactions.wodot[interaction_index] = interactions.WOO[interaction_index] / (tdun - tnow) #mass loss in time left to burnout
                ad_Con = ad_Con + interactions.WOO[interaction_index] #add all remaining fuel to consumption total
                interactions.WOO[interaction_index] = 0.0 #no fuel left
                interactions.diam[interaction_index] = 0.0 
                interaction_index = interaction_index + 1
                continue

            # Larger component has not yet burned out, check if it is ignited
            tlit = interactions.tign[interaction_index]
            if tnow >= tlit: 
                ts = sim_params.tchar
                if j == 0:
                    r = env_var.r0 + 0.5 * env_var.dr #mixing ratio for alone case
                    gi = env_var.fi + fid
                elif j == (i + 1):
                    r = env_var.r0 + 0.5 * (1.0 + fuel_component.flit) * env_var.dr
                    gi = env_var.fi + fuel_component.flit * fuel_component.fint
                else:                                      
                    r = env_var.r0 + 0.5 * (1.0 + interacting_component.flit) * env_var.dr #mixing ratio
                    gi = env_var.fi + fuel_component.fint + interacting_component.flit * interacting_component.fint
                    
                qdavg = calc_avg_heat_per_sec(interaction_index, tnext, dt, gi, r, env_var.tamb, interactions.diam[interaction_index], ts, tlit, tifi, fuel_component, interactions, env_var, sim_params)
                interactions.ddot[interaction_index] = qdavg * fuel_component.work #diameter reduction rate
                dnext = max(0.0, interactions.diam[interaction_index] - dt * interactions.ddot[interaction_index]) #next diameter size
                wnext = interactions.WOO[interaction_index] * (dnext / interactions.diam[interaction_index])**2 #next fuel load

                if dnext <= 0.0 and interactions.ddot[interaction_index] > 0.0: #consumption finishes this timestep
                    interactions.tout[interaction_index] = tnow + interactions.diam[interaction_index] / interactions.ddot[interaction_index]
                else: #still fuel left to consume
                    interactions.tout[interaction_index] = tnow + (interactions.diam[interaction_index] / (interactions.diam[interaction_index] - dnext)) * dt 

                if qdavg <= sim_params.MXSTEP:  
                    interactions.tout[interaction_index] = 0.5 * (tnow + tnext) #time when component will burnout

                ddt = min(dt, (interactions.tout[interaction_index] - tnow))
                interactions.wodot[interaction_index] = (interactions.WOO[interaction_index] - wnext) / ddt #update consumption rate
                interactions.diam[interaction_index] = dnext #update diameter size
                ad_Con = ad_Con + (interactions.WOO[interaction_index] -  wnext) #total amount consumed
                interactions.WOO[interaction_index] = wnext #update remaining fuel load
                interaction_index = interaction_index + 1
                continue

            # See if larger component has reached outer surface drying stage yet
            dryt = interactions.tdry[interaction_index]
            if tnow >= dryt and tnow < tlit: #check of drying has started but ignition has not occured
                drying_not_burning(i, j, interaction_index, dt, tnext, tnow, dryt, fid, rindef, ad_Con, env_var, fuel_component, interacting_component, interactions, sim_params)
                interaction_index = interaction_index + 1
                continue

            # If larger component still coming up to drying temperature , accumulate
            # heat input and driving temperature difference , predict drying start
            if tnow < dryt:
                factor = fuel_component.fmois * fuel_component.dendry
                conwet = sim_params.condry + 4.27e-04 * factor
                r, gi = get_preignite_params(i, j, fid, env_var, interacting_component)
                tf = TempF(gi, r, env_var.tamb)
                if tf <= (sim_params.tpdry + 10.0):
                    continue
                
                dia = interactions.diam[interaction_index]
                ts = 0.5 * (env_var.tamb + sim_params.tpdry)
    
                hf, hb, en = HeatExchange(dia, tf, ts, sim_params.condry, env_var.u, env_var.d)
    
                dtcum = max((tf - ts) * dt, 0.0)
                interactions.tcum[interaction_index] = interactions.tcum[interaction_index] + dtcum
                interactions.qcum[interaction_index] = interactions.qcum[interaction_index] + (hb * dtcum)
                he = interactions.qcum[interaction_index] / interactions.tcum[interaction_index]
                thd = (sim_params.tpdry - env_var.tamb) / (interactions.tcum[interaction_index] / tnext)
    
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
                    hf, hb, en = HeatExchange(dia, tf, ts, sim_params.condry, env_var.u, env_var.d)
                    dqdt = hb * (tf - ts)
                    delt = tnext - interactions.tdry[interaction_index]
                    interactions.qcum[interaction_index] = dqdt * delt
                    interactions.tcum[interaction_index] = (tf - ts) * delt

        
                    #See if ignition to occur before time step complete 
                    if tf <= (fuel_component.tpig + 10.0):
                        continue
                    
                    dtlite = TIgnite( sim_params.tpdry, fuel_component.tpig, tf, sim_params.condry, sim_params.cheat , fuel_component.fmois, fuel_component.dendry, hb, env_var.tamb, sim_params)
                    interactions.tign[interaction_index] = 0.5 * (interactions.tdry[interaction_index] + dtlite)

                    if tnext > interactions.tign[interaction_index]:
                        ts = sim_params.tchar
                        interactions.qdot[interaction_index][0] = hb * max(tf - ts, 0.0)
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


def DuffBurn(wdf, dfm, f_DufConPerCent, dufftype:e_DuffType):
    dfi = 0
    tdf = 0
    ad_Duf_CPTS = 0

    if wdf <= 0 or dfm >= 1.96:  # no consumption will occur
        f_DufConPerCent = 0

    dfi = FireInt_DuffType(dfm, dufftype)
    
    if f_DufConPerCent >= 0 and f_DufConPerCent <= 100:
        ff = f_DufConPerCent/100
    else:
        ff=0.837-0.426*dfm #this is the older version, now default
    tdf = 10000 * ff * wdf / (7.5 - 2.7 * dfm)

    if tdf == 0:  # prevent division by 0
        ad_Duf_CPTS = 0
    else:
        ad_Duf_CPTS = (ff * wdf) / tdf

    return ad_Duf_CPTS, tdf, dfi # duff consumed per timestep

def FireInt_DuffType(rm, dufftype:e_DuffType):
    if dufftype == e_DuffType.PeatLow:
        f = 11.25 - (4.05 * rm)   
    elif dufftype == e_DuffType.PeatHigh:
        f = 15.00 - (5.40 * rm)
    elif dufftype == e_DuffType.DuffLow:
        f = 18.75 - (6.75 * rm)
    elif dufftype == e_DuffType.DuffHigh:
        f = 22.50 - ( 8.10 * rm )
    else:    
        f = 11.25 - (4.05 * rm) #default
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
    #fuel_components.sort(key = lambda component: (-component.sigma, component.fmois, component.dendry))
    fuel_components.sort(key = lambda component: (-component.sigma))
    

    
def c_sorter(all_fuels:list):
    #for testing only
     for i, fuel_component in enumerate(all_fuels): #loop through fuel components
        #for j, interacting_component in enumerate([FuelComponent()] + all_fuels[:i+1]):
        fuel_component.key = i
        
     for j in range(2,len(all_fuels)+1):
        current_component = all_fuels[j-1]
        s = 1.0 / current_component.sigma
        fm = current_component.fmois
        de = current_component.dendry
        earlyout = False

        for i in range(j-2, -1, -1):
            earlyout = True
            usi = 1.0 / all_fuels[i].sigma
            if usi < s:
                break 
            if usi == s:
                if all_fuels[i].fmois < fm:
                    break
                if all_fuels[i].fmois == fm:
                    if all_fuels[i].dendry <= de:
                        break 

            all_fuels[i+1] = all_fuels[i]
            earlyout = False
            
        if not earlyout:
            i = 0
        all_fuels[i+1] = current_component

 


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
    

    #Sorter(all_fuels)  # call SORTER( maxno , number , sigma , fmois , dendry , key 
        
    OverLaps(all_fuels, interactions)  # call OVLAPS( wdry , sigma , dendry , ak , number , maxno , maxkl , xmat , elam , alone )
        
    interaction_index = 0
    
    for i, fuel_component in enumerate(all_fuels): #loop through fuel components
        row_length = i + 2  #each 'row' contains i+2 elements (i+1 elements plus 'alone' element)
        
        componant_diam = 4.0 / fuel_component.sigma #diameter of fuel component
            
        for j in range(row_length): #loop through interacting fuel components
            interactions.diam[interaction_index] = componant_diam
            interactions.WOO[interaction_index]  = fuel_component.wdry * interactions.xmat[interaction_index]
            interaction_index = interaction_index + 1
            
            

    

#def es_calc(sim_params:GlobalStatic):
#    if sim_params.gf_CriInt < 0:
#        es_calc_smolder()
#    else:
#        es_calc_flaming()
            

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

def save_con_per_dt(is_init, now, all_fuel, interactions:ComponentInteraction, con:Consumption):
    interaction_index = 0
    for i, fuel_component in enumerate(all_fuel): #loop through fuel components
        row_length = i + 2  #each 'row' contains i+2 elements (i+1 elements plus 'alone' element)
        con.dr_Cur[i] = sum(interactions.WOO[interaction_index : interaction_index + row_length])
        interaction_index = interaction_index + row_length
        
    for i, fuel_component in enumerate(all_fuel): #loop through fuel components
        if is_init == 1:
            con.dr_Lst[i] = con.dr_Cur[i]
            return 0

    for i, fuel_component in enumerate(all_fuel): #loop through fuel components
        con.dr_Dif[i] = con.dr_Lst[i] - con.dr_Cur[i]
        con.dr_Lst[i] = con.dr_Cur[i]

    return 0


def burnup_arrays_tocsv(fh, d_time, interactions):
    row = [interactions.xmat, interactions.tdry, interactions.tign, interactions.tout, interactions.WOO, interactions.wodot, interactions.diam, interactions.ddot, interactions.qcum, interactions.tcum, interactions.acum]
    
    verybignumber = 1000000
    
    for index, array in enumerate(row):
        row[index] = np.array2string(array, max_line_width=verybignumber, formatter={'float_kind':lambda x: f'{x:E}'})[1:-1]
    
    fh.writerow([f'{d_time:04d}'] + row)
    
def component_arrays_tocsv(fh, d_time, all_fuels):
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
    key_list = np.zeros(maxno)
    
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
        key_list[index] = component.key

    row = [wdry_list, fmois_list, dendry_list, sigma_list, alfa_list, tpig_list, flit_list, fout_list, fint_list, area_list, work_list, key_list] 
    verybignumber = 1000000
    
    for index, array in enumerate(row):
        row[index] = np.array2string(array, max_line_width=verybignumber, formatter={'float_kind':lambda x: f'{x:E}'})[1:-1]
    fh.writerow([f'{d_time:04d}'] + row)


    
    
def brn_run(all_fuel, dt, flinput: FuelloadInput, con_out: ConOutput, con:Consumption, env_var:PointDynamic, interactions:ComponentInteraction, sim_params:GlobalStatic, dufftype:e_DuffType):
    interactions_csv = open('brn_out_py.csv', 'w', newline='')
    brn_out_py = csv.writer(interactions_csv, quoting=csv.QUOTE_MINIMAL)
    brn_out_py.writerow(['time','xmat','tdry','tign','tout','WOO','wodot','diam','ddot','qcum','tcum','acum']) #write header of csv
    
    components_csv = open('brn_comp_py.csv', 'w', newline='')
    brn_comp_py = csv.writer(components_csv, quoting=csv.QUOTE_MINIMAL)
    brn_comp_py.writerow(['time','wdry','fmois','dendry','sigma','alfa','tpig','flit','fout','fint','area','work','key']) #write header of csv
    
    
    #TODO break first 60s up
    nruns = 0  
    d_HerShr = con_out.f_HerCon + con_out.f_ShrCon
    if  d_HerShr != 0:
     f_ShrPercent = con_out.f_ShrCon / d_HerShr
    else:
     f_ShrPercent = 0; 
     
    if (sim_params.ntimes & len(all_fuel) == 0):
        logging.info(f"ntimes = {sim_params.ntimes}, fuelbed size = {len(all_fuel)}") 
        
    Arrays(all_fuel, interactions)
    now = 1
    d_Time = env_var.ti

    component_arrays_tocsv(brn_comp_py, 0, all_fuel) #initial conditions

    ad_Duf_CPTS, d_tdf, d_dfi = DuffBurn(flinput.f_Duff, env_var.dfm, con_out.f_DufPer, dufftype)
    d_Duf_Tot = ad_Duf_CPTS * d_tdf
    effective_duff_load = con_out.f_DufPre * con_out.f_DufPer / 100
    


    # do the first time step (60 seconds)
    start(all_fuel, d_Time, interactions, env_var, sim_params, con)
    env_var.fi = FireIntensity(all_fuel, interactions, con, sim_params)
    d_DuffCon, effective_duff_load = Duff_CPTS(effective_duff_load, ad_Duf_CPTS, 60)
    f_ConBraFol = con_out.f_BraCon + con_out.f_FolCon
    d_FBfi = BRN_Intensity(f_ConBraFol, 60)
    hsfi, hs_loadrm = HSBI_FirstMinute(d_HerShr, sim_params)
    env_var.fi = env_var.fi + hsfi ##+ d_dfi  ,fire intensity for all fuels
    #es_calc(con, emi, con_out, sim_params, env_var.fi)
    save_con_per_dt(0, now, all_fuel, interactions, con)
    burnup_arrays_tocsv(brn_out_py, d_Time, interactions)
    component_arrays_tocsv(brn_comp_py, d_Time, all_fuel)
    
    for i in range (len(all_fuel)): #loop through fuel components
        con.all_consumption[0][i] = round(max(con.dr_Cur[i], 0), 5) #now is 1-indexed

    if (d_Time > d_tdf): #past time when duff is burned out
        d_dfi = 0
        
    #es_calc()
    #save_consumed_amounts(all_fuel, interactions, con, con_out, sigma_vals, flinput)
    #sim_params.ntimes = sim_params.ntimes + 60/dt

    # do timesteps (15s default)
    while now <= sim_params.ntimes:  # max time steps to do
        #logging.debug(f"now = {now}")
        step(all_fuel, dt, now, d_Time, d_dfi, interactions, env_var, sim_params)
        env_var.fi = FireIntensity(all_fuel, interactions, con, sim_params)  # fire intensity wood litter
        hsfi, hs_loadrm = HSBI_Next(hs_loadrm, sim_params)
        env_var.fi = env_var.fi + hsfi
        d_DuffCon, effective_duff_load = Duff_CPTS(effective_duff_load, ad_Duf_CPTS, 15)  # duff that burns this time step
        if d_DuffCon == 0:
            d_dfi = 0
        #es_calc(con, emi, con_out, sim_params, env_var.fi)
        save_con_per_dt(0, now, all_fuel, interactions, con)
        
        for i in range (len(all_fuel)): #loop through fuel components
            con.all_consumption[now][i] = round(max(con.dr_Cur[i], 0), 5) #now is 1-indexed
            
        now = now + 1
        d_Time = d_Time + dt
        burnup_arrays_tocsv(brn_out_py, d_Time, interactions)
        component_arrays_tocsv(brn_comp_py, d_Time, all_fuel)

        if env_var.fi <= 0.1:  # minimum fire intensity needed to maintain burning
            if d_Duf_Tot != 0:
                continue
            break
        
    interactions_csv.close()
    components_csv.close()
    
    return 0

    
