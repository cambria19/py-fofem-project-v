import logging
import math

from .utils import InchToMilMeter, MilMeterToInch, tpa_to_mtph
from .datatypes import HSFBDCon, FuelloadInput, e_Covergroup, e_FuelCat, e_Region, PointDynamic

# Functions for doing duff calculations (from FOF_DUF.cpp)
# Equation numbers come from FOFEM user manual /https://www.firelab.org/sites/default/files/2021-02/FOFEM_6-7_User_Guide.pdf
# default equation: duff_eq2


# Equation 1:
# Used for predicting percent duff consumption (%DC) from lower duff moisture (LDM) content in the Interior West and Pacific West for activity fuels and natural fuels other than ponderosa pine cover groups.
#   If LDM <=160% then %DC = 97.1 - 0.519 LDM,
#   If LDM > 160% the %DC = 13.6,
# Source: Brown, J.K., Marsden, M.M., Ryan, K.C., Reinhardt, E.D. 1985. Predicting duff and woody fuel consumed by prescribed fire in the northern Rocky Mountains. USDA Forest
# Service Res. Pap. INT-337.


#def duff_eq1(hsfbdcon: HSFBDCon, env_var: PointDynamic):
#    if env_var.duff_moisture <= 160:
#        hsfbdcon.f_per = 97.1 - (0.519 * env_var.duff_moisture)
#    elif env_var.duff_moisture <= (97.1 / 0.519):
#        hsfbdcon.f_DufPer = 16.3
#        return hsfbdcon.f_DufPer


# Equation 2:
# Used for predicting percent duff consumption (%DC) from entire or average duff moisture (EDM) content in the Interior West and Pacific West.  This equation is also the default equation that FOFEM uses when it cannot find another duff consumption algorithm.
#  %DC = 83.7 - 0.426 EDM
# Source: Brown, J.K., Marsden, M.M., Ryan, K.C., Reinhardt, E.D. 1985. Predicting duff and woody fuel consumed by prescribed fire in the northern Rocky Mountains. USDA Forest Service Res. Pap. INT-337.


def duff_eq2(hsfbdcon: HSFBDCon, env_var: PointDynamic):
    hsfbdcon.f_DufPer = max(83.7 - (0.426 * env_var.duff_moisture), 0)
    return hsfbdcon.f_DufPer

# Equation 3:
# Used for predicting percent duff consumption (%DC) from NFDR 1000 hour moisture (NFDTH) content in the Interior West, Pacific West, and North East.
# %DC = 114.7 - 4.20 NFDTH
# Source: Brown, J.K., Marsden, M.M., Ryan, K.C., Reinhardt, E.D. 1985. Predicting duff and woody fuel consumed by prescribed fire in the northern Rocky Mountains. USDA Forest Service Res. Pap. INT-337


#def duff_eq3(hsfbdcon: HSFBDCon, env_var: PointDynamic):
#    # env_var.duff_moisture = moistdw1000
#    hsfbdcon.f_DufPer = 117.7 - (4.2 * env_var.duff_moisture)
#    return hsfbdcon.f_DufPer


# Equation 4:
# Used for predicting percent duff consumption (%DC) from lower duff moisture (LDM) content in the Interior West and Pacific West for natural fuels in the ponderosa pine groups.
#%DC = 89.9 - 0.55 LDM
# Source: Harrington, M.G. 1987. Predicting reduction of natural fuels by prescribed burning under ponderosa pine in southeastern Arizona. USDA Forest Service Res. Note  RM-472.


#def duff_eq4(hsfbdcon: HSFBDCon, env_var: PointDynamic):
#    hsfbdcon.f_DufPer = 89.9 - (0.55 * env_var.duff_moisture)
#    return hsfbdcon.f_DufPer
#

# Equation 5: Used for predicting duff depth consumption (DDC) from lower duff moisture (LDM) content in the Interior West and Pacific West (DPRE = pre fire duff depth).
# DDC = 1.028 - 0.0089 LDM + 0.417 DPRE
# percent consumed = depth reduction/depth *100
# Source: Brown, J.K., Marsden, M.M., Ryan, K.C., Reinhardt, E.D. 1985. Predicting duff and woody fuel consumed by prescribed fire in the northern Rocky Mountains. USDA Forest Service Res. Pap. INT-337.


#def duff_eq5(hsfbdcon: HSFBDCon, env_var: PointDynamic, flinput: FuelloadInput):
#    hsfbdcon.f_Red = 1.028 - (0.0089 * env_var.duff_moisture) + (0.417 * flinput.f_DuffDepth)
#    hsfbdcon.f_DufPer = hsfbdcon.f_Red / flinput.f_DuffDepth * 100
#    return hsfbdcon.f_DufPer

# Equation 6:  Used for predicting duff depth consumption (DDC) from entire or average duff moisture (EDM) content in the Interior West and Pacific West
#   (DPRE = pre fire duff depth). This equation is also the default equation that FOFEM uses when it cannot find another duff consumption algorithm.
# DDC = 0.8811 - 0.0096 EDM + 0.439 DPRE
# percent consumed = depth reduction/depth *100
# Source: Brown, J.K., Marsden, M.M., Ryan, K.C., Reinhardt, E.D. 1985. Predicting duff and woody fuel consumed by prescribed fire in the northern Rocky Mountains. USDA Forest Service Res. Pap. INT-337.


#def duff_eq6(
#    hsfbdcon: HSFBDCon,
#    env_var: PointDynamic,
#    flinput: FuelloadInput,
#):
#    hsfbdcon.f_Red = 0.8811 - (0.0096 * env_var.duff_moisture) + (0.439 * flinput.f_DuffDepth)
#    hsfbdcon.f_DufPer = hsfbdcon.f_Red / flinput.f_DuffDepth * 100
#    return hsfbdcon.f_DufPer


# Equation 7: Used for predicting duff depth consumption (DDC) from NFDR 1000 hour moisture (NFDTH) content in the Interior West, Pacific West, and North East (DPRE = pre fire duff depth).
# DDC = 1.773 - 0.1051 NFDTH + 0.399 DPRE
# percent consumed = depth reduction/depth *100
# Source: Brown, J.K., Marsden, M.M., Ryan, K.C., Reinhardt, E.D. 1985. Predicting duff and woody fuel consumed by prescribed fire in the northern Rocky Mountains. USDA Forest Service Res. Pap. INT-337.


#def duff_eq7(hsfbdcon: HSFBDCon, env_var: PointDynamic, flinput: FuelloadInput):
#    # env_var.duff_moisture = moistdw1000
#    hsfbdcon.f_Red = 1.773 - (0.1051 * env_var.duff_moisture) + (0.399 * flinput.f_DuffDepth)
#    hsfbdcon.f_DufPer = hsfbdcon.f_Red / flinput.f_DuffDepth * 100
#    return hsfbdcon.f_DufPer


# Equation 15:  Used for predicting residual duff depth (RD) from average duff moisture (EDM) and preburn duff depth (DPRE). (PINE=1 if cover group is jack pine or 0 if other).
# This equation was based on data assimilated from many studies and is used where a more site specific equation is lacking.
# RD = -0.791 + 0.004 EDM + 0.8 DPRE + 0.56 PINE
# subtract from DPRE to get depth reduction
# percent consumed = depth reduction/depth *100
# Source: Reinhardt, E.D., Keane, R.E., Brown, J.K., Turner, D.L. 1991. Duff consumption from prescribed fire in the U.S. and Canada: a broadly based empirical approach. Proceedings, 11th Conference on Fire and Forest Meteorology.


def duff_eq15(hsfbdcon: HSFBDCon, flinput: FuelloadInput, env_var: PointDynamic):
    # env_var.duff_moisture = moistdw1000

    if flinput.covergroup == e_Covergroup.RedJacPin:
        pine = 1
        logging.debug("pine = 1")
    else:
        pine = 0
        logging.debug("pine = 0")

    residual_duff_depth = -0.791 + (0.004 * env_var.duff_moisture) + (0.8 * flinput.f_DuffDepth) + (0.56 * pine)

    hsfbdcon.f_DufRed = flinput.f_DuffDepth - residual_duff_depth

    if hsfbdcon.f_DufRed > flinput.f_DuffDepth:
        hsfbdcon.f_DufRed = flinput.f_DuffDepth

    if residual_duff_depth < 0:
        residual_duff_depth = 0
    if flinput.f_DuffDepth > 0:
        hsfbdcon.f_DufPer = hsfbdcon.f_DufRed / flinput.f_DuffDepth * 100
    else:
        hsfbdcon.f_DufPer = 0
    return hsfbdcon.f_DufPer


# Equation 16:   Used for predicting duff consumption (%DR) in the Southeast except in pocosin cover groups.
# PreDL110=litter load+duff load+1-hr load+10-hr load,
# EDM=entire duff moisture,
# PreL110=preburn litter load+1-hr+10-hr,
# DuLittCons=load of litter+duff consumed
# DuLittCons = 3.4958 + (0.3833 PreDL110) – (0.0237 EDM) – (5.6075/PreDL110)
# If DuLittCons <= PreL110 then %DR = 0
# If DuLittCons > PreL110 then %DR = ((DuLittCons – PreL110) / (PreDL110 – PreL110)) * 100%
# Source: Hough, W.A. 1978. Estimating available fuel weight consumed by prescribed fires in the south. USDA Forest Service Res. Pap. SE-187.


def duff_eq16(hsfbdcon: HSFBDCon, flinput: FuelloadInput, env_var: PointDynamic):

    f_WPRE = flinput.f_Lit + flinput.f_Duff

    if f_WPRE > 0:
        f_W = 3.4958 + (0.3833 * f_WPRE) - (0.0237 * env_var.duff_moisture) - (5.6075 / f_WPRE)
    else:
        f_W = 0

    if f_W < 0 or f_W <= flinput.f_Lit or f_WPRE == 0:
        hsfbdcon.f_DufPer = 0
    else:
        hsfbdcon.f_DufPer = min(max(100 * ((f_W - flinput.f_Lit) / (f_WPRE - flinput.f_Lit)), 0), 100)
    return hsfbdcon.f_DufPer

# Equation 17: Piles: FOFEM assumes nominal duff consumption in pile burning (Below the piles).
#%DR=% duff reduction %DR = 10%
# Source: Anecdotal evidence


def duff_eq17(hsfbdcon: HSFBDCon):
    hsfbdcon.f_DufPer = 10
    return hsfbdcon.f_DufPer

# Equation 19: Chaparral: FOFEM assumes complete duff consumption in chaparral types.
# %DR=% duff reduction %DR = 100%
# Source: Anecdotal evidence


def duff_eq19(hsfbdcon: HSFBDCon):
    hsfbdcon.f_DufPer = 100
    return hsfbdcon.f_DufPer


# Equation 20:  Pocosin: Calculates root mat percent biomass consumption (%DR) for deep organic soils in the pocosin cover groups in the southeast US.
# NOTE: This equations does not predict consumption of muck soils underlying the root mat.  The root mat and is divided into layers of no more than 4” thickness.
# Consumption of each layer is calculated separately then summed as the total estimated consumption. Moisture content of layer 1 (MCLayer) is the duff moisture content set on the UI.
# Moisture content of layers 2, 3, 4, and 5 are 3%, 9%, 18% and 30% greater, respectively, than the moisture content of layer 1.
# Moisture content of layers 6 and greater are 12% higher than each previous layer. Percent consumption of each layer is calculated using the following logic:
# If MCLayer <10 then %DR=100%
# If MCLayer > 10 and MCLayer <30 then %DR = Load * (0.949932 + ((30- MCLayer)*0.00251))
# If MCLayer > 30 and MCLayer < 140 then %DR =  Load *(1/(1 + (EXP(-1*(2.033-(0.043* MCLayer) + (0.44*Mineral Content*))))))
# If MCLayer > 140 and MCLayer < 170 then %DR = Load * (0.143441-((MCLayer -140)*0.0049))
# If MCLayer > 170 then %DR=0% *Mineral content is set to 5%
# Source: Reardon 2016, per. comm.; Reardon, James; Hungerford, Roger; Ryan, Kevin 2007. Factors affecting sustained smoldering in organic soils from pocosin and pond pine woodland wetlands. International Journal of Wildland Fire. 16: 107-118.


def duff_eq20(hsfbdcon: HSFBDCon, flinput: FuelloadInput, env_var: PointDynamic):
    logging.debug("starting duff eq 20")
    logging.debug("depth is " + str(flinput.f_DuffDepth) + ", type" + str(type(flinput.f_DuffDepth)))

    mineral_content = 5.0
    if flinput.f_DuffDepth > 0:
        duff_load10th = flinput.f_Duff / (flinput.f_DuffDepth * 10)  # amount of duff per 10th of inch
    else:
        hsfbdcon.f_DufPer = 0
        logging.debug("No duff consumption because there is no duff")
        return

    if flinput.f_DuffDepth >= 4:  # have at least one layer
        duff_per_layer = duff_load10th * 40  # duff in a 4 inch layer
        logging.debug("multiple layers of duff remain")
    else:
        duff_per_layer = flinput.f_Duff  # only one layer, use all flinput.f_Duff
        logging.debug("last layer of duff")

    depth_remaining = flinput.f_DuffDepth
    duff_remaining = flinput.f_Duff
    mc_layer = env_var.duff_moisture  # moisture content of layer, increases with depth

    moisture_increment = 0
    total_duff_consumed = 0

    # loop through the layers

    for layer in range(250):
        if mc_layer < 10:
            f_DufPer = 1
            logging.debug("moisture content case 1")
        elif (mc_layer >= 10) and (mc_layer < 30):
            f_DufPer = 1 - (mc_layer * 0.00167)
            logging.debug("moisture content case 2")
        elif (mc_layer >= 30) and (mc_layer < 140):
            f_DufPer = 1.0 / (1.0 + (math.exp(-1.0 * (2.033 - (0.043 * mc_layer) + (0.44 * mineral_content)))))
            logging.debug("moisture content case 3")
        elif (mc_layer >= 140) and (mc_layer < 170):
            f_DufPer = 0.143441 - ((mc_layer - 140.0) * 0.0049)
            logging.debug("moisture conetent case 4")
        elif mc_layer >= 170:
            f_DufPer = 0
            logging.debug("moisture content case 5")

        total_duff_consumed = total_duff_consumed + (duff_per_layer * f_DufPer)
        logging.debug("total duff consumed up to this point = " + str(total_duff_consumed))

        if depth_remaining < 4:
            logging.debug("end function because all duff layers have been accounted for")
            break

        logging.debug("on to next duff layer")
        depth_remaining = depth_remaining - 4
        duff_remaining = duff_remaining - duff_per_layer

        if depth_remaining < 4:
            duff_per_layer = duff_remaining

        moisture_increment = moisture_increment + 3
        if moisture_increment > 12:
            moisture_increment = 12

        mc_layer = mc_layer + moisture_increment
        logging.debug("new mc_layer is =" + str(mc_layer))
        # end loop

    hsfbdcon.f_DufPer = (total_duff_consumed / flinput.f_Duff) * 100
    return hsfbdcon.f_DufPer

#Name: Equ_CP_Red       Coastal Plain
# Desc: Calc amount of Duff+Lit layer reduction
# Calc amount of Duff layer reduction
# This equations was developed by Geoff Wang, Clemson Univ. South
# Carolina,
# This equation works different that all other duff reduction eqs
#        in that it works on duff + litter depth,
# Note-1: Wang said to assume that there is 2 centimeters (20 millimeters)
#         of litter in the forest floor depth, so I check, and as long as
#         there is some litter (load) present then I add the 2 cm
#     In: a_CI->f_DufDep
#    Out: a_Duf->i_RedEqu..Equation number
#         a_Duf->f_Red.....Amuont of duff reduction

def Equ_CP_Red(flinput: FuelloadInput, hsfbdcon: HSFBDCon):
    e_LitLay = 20.0   #20 millimeter litter layer

    hsfbdcon.i_RedEqu = 31

    if flinput.f_DuffDepth <= 0:
        return
    Td = InchToMilMeter(flinput.f_DuffDepth)  #Tot depth in millimeters

    if flinput.f_Lit > 0:
        Td += e_LitLay
    
    Y = -9.939+(0.896 * Td)-(29.582 / Td)

    if Y > Td:    #Shouldn't Happen, check  Consumd
        Y = Td    #doesn't exceed, total depth

    if Y < 0:
        Y = 0

    Dr = Y - e_LitLay  #take away the lit thickness
    if Dr < 0:    #would mean lit wasn't all consmed
        Dr = 0

    hsfbdcon.f_DufRed = MilMeterToInch(Dr)  #Amount of reductin in inches

    return hsfbdcon.f_DufRed

# Name:  Equ_CP_Per      Coastal Plain
#  Desc:  Duff AND Litter percent of reduction
#         This equations was developed by Geoff Wang, Clemson Univ. South
#          Carolina,
#         Unlike all other duff reduction equations this one also does
#          litter and uses litter moisture (not duff moisture)
#  How it Works:
#         The eq gives the total amount consumed, from that we determine
#          how much litter was consumed and how much duff gets consumed.
#         We assume that any & all litter gets consumed before any duff.
#         So if:
#             prefire Lit = 5 and Duf = 5
#             Total Consumed = 2.5
#             Then, 50 percent of the litter is consumed, but no Duff
#         If:
#             Total Consumed = 7.5
#             Then, 100 percent of litter and 50 percent of duff is consumed
#  Note-1: I ask and they said this was in 0 -> 100
# 
#    In:  a_CI.....see below
#   Out:  a_DUF....see below this return Litter and Duff percents
    
def Equ_CP_Per(flinput: FuelloadInput, hsfbdcon: HSFBDCon):

    hsfbdcon.i_DufPerEqu = 30  #the equations number 
    hsfbdcon.i_LitEqu = 30  #the equations number 

    if flinput.f_Lit + flinput.f_Duff <= 0:
        return
    Ll = tpa_to_mtph(flinput.f_Lit)   #Get to Metric Tons
    Dl = tpa_to_mtph(flinput.f_Duff)  #Lit Load and Duff Load

    X1_Load = Ll + Dl
    X2_LitMoi = flinput.f_LitMoi

#Total amount consumed, includes litter and duff                         
    Tc = -3.893 + ( (0.944*X1_Load) - (0.078*X2_LitMoi))

    if Tc > X1_Load:
        Tc = X1_Load
    if Tc < 0:
        Tc = 0
    
    Dc = Tc - Ll    #Tot consmd minus pre-fir Lit load 
    if Dc <= 0:     #get amount of duff consumed
        Dc = 0
    
    Lc = Tc - Dc    #Lit consmd is total - Duf consmd
# Now determine the results as percents,  0 -> 100                          
# Duff and Litter percents consumed are each kept separate 
    if Dl <= 0:
        hsfbdcon.f_DufPer = 0
    else:
        hsfbdcon.f_DufPer = 100.0 * (Dc / Dl)

    if Ll <= 0:
        hsfbdcon.f_PerLit = 0
    else:
        hsfbdcon.f_PerLit = 100.0 * (Lc / Ll)

#checks prevent any small over runs like - 100.00123  
    if hsfbdcon.f_PerLit > 100.0:
        hsfbdcon.f_PerLit = 100.0
    
    if hsfbdcon.f_DufPer > 100.0:
        hsfbdcon.f_DufPer = 100.0
    return hsfbdcon.f_DufPer

# Name: Equ_CP_MSE
# Desc: Coastal Plain - Calculate Percent or Mineral Soil Exposure
def Equ_CP_MSE(hsfbdcon: HSFBDCon):
    hsfbdcon.f_MSEPer = 5.0
    hsfbdcon.i_MSEEqu = 32

# end numbered duff equations


def calc_duff_consumed(hsfbdcon: HSFBDCon, flinput: FuelloadInput):
    # calculate amount of duff consumed
    duff_consumed = 0
    if flinput.f_Duff != 0:
        duff_consumed = flinput.f_Duff * (hsfbdcon.f_DufPer / 100)
    if duff_consumed > flinput.f_Duff:
        duff_consumed = flinput.f_Duff
    return duff_consumed


# regional duff calcs


def duff_default(hsfbdcon: HSFBDCon):
    # if no other equations are better fits
    hsfbdcon.i_DufPerEqu = 2


def duff_south_east(hsfbdcon: HSFBDCon, flinput: FuelloadInput, env_var: PointDynamic):
    if flinput.covergroup == e_Covergroup.Pocosin:
        hsfbdcon.i_DufPerEqu = 20
    elif flinput.covergroup == e_Covergroup.CoastPlain:
        hsfbdcon.i_DufPerEqu = 30
    else:
        hsfbdcon.i_DufPerEqu = 16


def duff_north_east(hsfbdcon: HSFBDCon, flinput: FuelloadInput, env_var: PointDynamic):
    if flinput.covergroup == e_Covergroup.WhiPinHem:
        hsfbdcon.i_DufPerEqu = 2
    elif (flinput.covergroup == e_Covergroup.RedJacPin) or (flinput.covergroup == e_Covergroup.BalBRWSpr):
        hsfbdcon.i_DufPerEqu = 15


def call_duff_eq(hsfbdcon: HSFBDCon, flinput: FuelloadInput, env_var: PointDynamic):
    if hsfbdcon.i_DufPerEqu == 2:
        duff_eq2(hsfbdcon, env_var)
    elif hsfbdcon.i_DufPerEqu == 15:
        duff_eq15(hsfbdcon, flinput, env_var)
    elif hsfbdcon.i_DufPerEqu == 16:
        duff_eq16(hsfbdcon, flinput, env_var)
    elif hsfbdcon.i_DufPerEqu == 17:
        duff_eq17(hsfbdcon)
    elif hsfbdcon.i_DufPerEqu == 19:
        duff_eq19(hsfbdcon)
    elif hsfbdcon.i_DufPerEqu == 20:
        duff_eq20(hsfbdcon, flinput, env_var)
    elif hsfbdcon.i_DufPerEqu == 30:
        Equ_CP_Per(flinput, hsfbdcon)
        Equ_CP_Red(flinput, hsfbdcon)
        Equ_CP_MSE(hsfbdcon)
    elif hsfbdcon.i_DufPerEqu == 0:
        hsfbdcon.f_DufPer = 100


def duff_manager(hsfbdcon: HSFBDCon, flinput: FuelloadInput, env_var: PointDynamic):
    # if env_var.duff_moisture < 0.1: #env_var.duff_moisture must be greater than 0.1 to prevent problems in the soil heating model
    #   hsfbdcon.f_DufPer = 100

    if flinput.fuelcat == e_FuelCat.Piles:  # calculate percent consumed for outliers
        # piles always consume 10%
        hsfbdcon.i_DufPerEqu = 17
    elif flinput.covergroup == e_Covergroup.ShrubGroupChaparral:
        # always 100% consumption in chaparall
        hsfbdcon.i_DufPerEqu = 19
    else:  # calculate percent consumed for regions
        if flinput.region == e_Region.PacificWest or flinput.region == e_Region.InteriorWest:
            hsfbdcon.i_DufPerEqu = 2
        elif flinput.region == e_Region.NorthEast:
            duff_north_east(hsfbdcon, flinput, env_var)
        elif flinput.region == e_Region.SouthEast:
            duff_south_east(hsfbdcon, flinput, env_var)
        else:
            hsfbdcon.i_DufPerEqu = 0
            logging.warning("Duff equation not set")
    call_duff_eq(hsfbdcon, flinput, env_var)

    if env_var.duff_moisture <= 10:
        hsfbdcon.f_DufPer = 100

    if hsfbdcon.f_DufPer < 0:
        hsfbdcon.f_DufPer = 0
        
    hsfbdcon.f_DufCon = calc_duff_consumed(hsfbdcon, flinput)
    hsfbdcon.f_DufPost = flinput.f_Duff - hsfbdcon.f_DufCon
    
    
    return hsfbdcon.f_DufCon

    logging.info("Percent duff calculated based on equation number " + str(hsfbdcon.i_DufPerEqu))
    logging.debug("duff percent consumed is: " + str(hsfbdcon.f_DufPer))
