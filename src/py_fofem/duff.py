import logging
import math

from .utils import InchToMilMeter, MilMeterToInch, tpa_to_mtph
from .datatypes import ConOutput, FuelloadInput, e_Covergroup, e_FuelCat, e_Region, PointDynamic
from .utils import kisq_to_tpa

def duff_eq2(con_out: ConOutput, env_var: PointDynamic):
    # Used for predicting percent duff consumption (%DC) from entire or average duff moisture (EDM) content in the Interior West and Pacific West.  This equation is also the default equation that FOFEM uses when it cannot find another duff consumption algorithm.
    # Source: Brown, J.K., Marsden, M.M., Ryan, K.C., Reinhardt, E.D. 1985. Predicting duff and woody fuel consumed by prescribed fire in the northern Rocky Mountains. USDA Forest Service Res. Pap. INT-337.
    con_out.f_DufPer = max(83.7 - (0.426 * env_var.dfm*100), 0)

def duff_eq15(con_out: ConOutput, flinput: FuelloadInput, env_var: PointDynamic):
    # This equation was based on data assimilated from many studies and is used where a more site specific equation is lacking.
    # Source: Reinhardt, E.D., Keane, R.E., Brown, J.K., Turner, D.L. 1991. Duff consumption from prescribed fire in the U.S. and Canada: a broadly based empirical approach. Proceedings, 11th Conference on Fire and Forest Meteorology.

    if flinput.covergroup == e_Covergroup.RedJacPin:
        pine = 1
    else:
        pine = 0
        
    residual_duff_depth = max(0, -0.791 + (0.004 * env_var.dfm*100) + (0.8 * flinput.f_DuffDepth) + (0.56 * pine))
    f_DufRed = max(flinput.f_DuffDepth - residual_duff_depth, flinput.f_DuffDepth)
    
    if flinput.f_DuffDepth > 0:
        con_out.f_DufPer = f_DufRed / flinput.f_DuffDepth * 100
    else:
        con_out.f_DufPer = 0

def duff_eq16(con_out: ConOutput, flinput: FuelloadInput, env_var: PointDynamic):
    # Used for predicting duff consumption (%DR) in the Southeast except in pocosin cover groups.
    # Source: Hough, W.A. 1978. Estimating available fuel weight consumed by prescribed fires in the south. USDA Forest Service Res. Pap. SE-187.
    lit_load_tpa = kisq_to_tpa(flinput.f_Lit)/0.8 #undo modifications made for burnup
    duff_load_tpa = kisq_to_tpa(flinput.f_Duff)
    f_WPRE = lit_load_tpa + duff_load_tpa

    if f_WPRE > 0:
        f_W = 3.4958 + (0.3833 * f_WPRE) - (0.0237 * env_var.dfm*100) - (5.6075 / f_WPRE)
    else:
        f_W = 0

    if f_W < 0 or f_W <= lit_load_tpa or f_WPRE == 0:
        con_out.f_DufPer = 0
    else:
        con_out.f_DufPer = min(max(100 * ((f_W - lit_load_tpa) / (f_WPRE - lit_load_tpa)), 0), 100)

def duff_eq20(con_out: ConOutput, flinput: FuelloadInput, env_var: PointDynamic):
    # Pocosin: Calculates root mat percent biomass consumption (%DR) for deep organic soils in the pocosin cover groups in the southeast US.
    # This equations does not predict consumption of muck soils underlying the root mat.  The root mat and is divided into layers of no more than 4” thickness.
    # Consumption of each layer is calculated separately then summed as the total estimated consumption. 
    # Source: Reardon 2016, per. comm.; Reardon, James; Hungerford, Roger; Ryan, Kevin 2007. Factors affecting sustained smoldering in organic soils from pocosin and pond pine woodland wetlands. International Journal of Wildland Fire. 16: 107-118.
    
    mineral_content = 5.0
    if flinput.f_DuffDepth > 0:
        duff_load10th = flinput.f_Duff / (flinput.f_DuffDepth * 10)  # amount of duff per 10th of inch
    else:
        con_out.f_DufPer = 0
        return

    if flinput.f_DuffDepth >= 4:  # have at least one layer
        duff_per_layer = duff_load10th * 40  # duff in a 4 inch layer
    else:
        duff_per_layer = flinput.f_Duff  # only one layer, use all flinput.f_Duff

    depth_remaining = flinput.f_DuffDepth
    duff_remaining = flinput.f_Duff
    mc_layer = env_var.dfm*100  # moisture content of layer, increases with depth
    moisture_increment = 0
    total_duff_consumed = 0

    for layer in range(250): # loop through the layers
        if mc_layer < 10:
            f_DufPer = 1
        elif (mc_layer >= 10) and (mc_layer < 30):
            f_DufPer = 1 - (mc_layer * 0.00167)
        elif (mc_layer >= 30) and (mc_layer < 140):
            f_DufPer = 1.0 / (1.0 + (math.exp(-1.0 * (2.033 - (0.043 * mc_layer) + (0.44 * mineral_content)))))
        elif (mc_layer >= 140) and (mc_layer < 170):
            f_DufPer = 0.143441 - ((mc_layer - 140.0) * 0.0049)
        elif mc_layer >= 170:
            f_DufPer = 0

        total_duff_consumed = total_duff_consumed + (duff_per_layer * f_DufPer)

        if depth_remaining < 4:
            break

        depth_remaining = depth_remaining - 4
        duff_remaining = duff_remaining - duff_per_layer

        if depth_remaining < 4:
            duff_per_layer = duff_remaining

        moisture_increment = moisture_increment + 3
        if moisture_increment > 12:
            moisture_increment = 12

        mc_layer = mc_layer + moisture_increment
        # end loop

    con_out.f_DufPer = (total_duff_consumed / flinput.f_Duff) * 100


def Equ_CP_Red(flinput: FuelloadInput, con_out: ConOutput):
    # Calc amount of Duff+Lit layer reduction in Coastal Plains
    # Calc amount of Duff layer reduction
    # This equations was developed by Geoff Wang, Clemson Univ. South
    # Carolina,
    # This equation works different that all other duff reduction eqs in that it works on duff + litter depth
    
    if flinput.f_DuffDepth <= 0:
        return
    e_LitLay = 20.0   #assume there is at least 20 millimeter litter layer if any
    Td = InchToMilMeter(flinput.f_DuffDepth)  #Tot depth in millimeters

    if kisq_to_tpa(flinput.f_Lit) > 0:
        Td += e_LitLay
    
    Y = min(max(-9.939+(0.896 * Td)-(29.582 / Td), Td), 0)
    Dr = min(Y - e_LitLay, 0)  #take away the lit thickness
    con_out.f_DufRed = MilMeterToInch(Dr)  #Amount of reductin in inches
  
def Equ_CP_Per(flinput: FuelloadInput, con_out: ConOutput, env_var:PointDynamic):
    # Duff AND Litter percent of reduction for Coastal Pains
    # This equations was developed by Geoff Wang, Clemson Univ. South Carolina, Unlike all other duff reduction equations this one also does litter and uses litter moisture (not duff moisture)
    # The eq gives the total amount consumed, from that we determine how much litter was consumed and how much duff gets consumed.
    # We assume that any & all litter gets consumed before any duff.
    
    lit_load_tpa = kisq_to_tpa(flinput.f_Lit)
    con_out.f_DufEq = 30  #the equations number 

    if lit_load_tpa + flinput.f_Duff <= 0:
        return
    Ll = tpa_to_mtph(lit_load_tpa)   #Get to Metric Tons
    Dl = tpa_to_mtph(flinput.f_Duff)  #Lit Load and Duff Load

    X1_Load = Ll + Dl
    X2_LitMoi = env_var.f_LitMoi
                          
    Tc = min(max(-3.893 + ( (0.944*X1_Load) - (0.078*X2_LitMoi)), 0), X1_Load) #Total amount consumed, includes litter and duff 
    Dc = max(Tc - Ll, 0)    #Tot consmd minus pre-fir Lit load 
    Lc = Tc - Dc    #Lit consmd is total - Duf consumed
    
    # Now determine the results as percents,  0 -> 100                          
    # Duff and Litter percents consumed are each kept separate 
    if Dl <= 0:
        con_out.f_DufPer = 0
    else:
        con_out.f_DufPer = min(100.0 * (Dc / Dl), 100)

    if Ll <= 0:
        con_out.f_LitPer = 0
    else:
        con_out.f_LitPer = min(100.0 * (Lc / Ll), 100)


def calc_duff_consumed(con_out: ConOutput, flinput: FuelloadInput):
    # calculate amount of duff consumed
    duff_consumed = 0
    if flinput.f_Duff != 0:
        duff_consumed = flinput.f_Duff * (con_out.f_DufPer / 100)
    if duff_consumed > flinput.f_Duff:
        duff_consumed = flinput.f_Duff
    return duff_consumed


def duff_south_east(con_out: ConOutput, flinput: FuelloadInput):
    if flinput.covergroup == e_Covergroup.Pocosin:
        con_out.f_DufEq = 20
    elif flinput.covergroup == e_Covergroup.CoastPlain:
        con_out.f_DufEq = 30
    else:
        con_out.f_DufEq = 16


def duff_north_east(con_out: ConOutput, flinput: FuelloadInput):
    con_out.f_DufEq = 2
    if (flinput.covergroup == e_Covergroup.RedJacPin) or (flinput.covergroup == e_Covergroup.BalBRWSpr):
        con_out.f_DufEq = 15


def call_duff_eq(con_out: ConOutput, flinput: FuelloadInput, env_var: PointDynamic):
    if con_out.f_DufEq == 2:
        duff_eq2(con_out, env_var)
    elif con_out.f_DufEq == 15:
        duff_eq15(con_out, flinput, env_var)
    elif con_out.f_DufEq == 16:
        duff_eq16(con_out, flinput, env_var)
    elif con_out.f_DufEq == 17:
        con_out.f_DufPer = 10 #Piles: FOFEM assumes nominal duff consumption in pile burning (Below the piles). Source: Anecdotal evidence
    elif con_out.f_DufEq == 19:
        con_out.f_DufPer = 100 #Chaparral: FOFEM assumes complete duff consumption in chaparral types. Source: Anecdotal evidence
    elif con_out.f_DufEq == 20:
        duff_eq20(con_out, flinput, env_var)
    elif con_out.f_DufEq == 30:
        Equ_CP_Per(flinput, con_out, env_var)
        Equ_CP_Red(flinput, con_out)
        #Equ_CP_MSE(con_out)
    elif con_out.f_DufEq == 0:
        con_out.f_DufPer = 100


def duff_manager(con_out: ConOutput, flinput: FuelloadInput, env_var: PointDynamic):
    #top level duff equation, duff equations will be selected based on region, fuel catagory and covertype and then percent consumed will be calculated accordingly. 
    # Equation numbers come from FOFEM user manual /https://www.firelab.org/sites/default/files/2021-02/FOFEM_6-7_User_Guide.pdf
    # default equation: duff_eq2
    
    if flinput.fuelcat == e_FuelCat.Piles:  # calculate percent consumed for outliers
        # piles always consume 10%
        con_out.f_DufEq = 17
    elif flinput.covergroup == e_Covergroup.ShrubGroupChaparral:
        # always 100% consumption in chaparall
        con_out.f_DufEq = 19
    else:  # calculate percent consumed for regions
        if flinput.region == e_Region.PacificWest or flinput.region == e_Region.InteriorWest:
            con_out.f_DufEq = 2
        elif flinput.region == e_Region.NorthEast:
            duff_north_east(con_out, flinput)
        elif flinput.region == e_Region.SouthEast:
            duff_south_east(con_out, flinput)
        else:
            con_out.f_DufEq = 2
            logging.warning("No region match, using default duff eq")
    call_duff_eq(con_out, flinput, env_var)

    if env_var.dfm <= 0.1:
        con_out.f_DufPer = 100

    if con_out.f_DufPer < 0:
        con_out.f_DufPer = 0
        
    con_out.f_DufCon = calc_duff_consumed(con_out, flinput)
    con_out.f_DufPos = flinput.f_Duff - con_out.f_DufCon

    logging.info(f"Percent duff calculated = {str(con_out.f_DufPer)}, based on equation number {con_out.f_DufEq}")

