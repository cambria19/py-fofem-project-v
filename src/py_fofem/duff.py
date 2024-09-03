import logging
import math
import pint

from .utils import InchToMilMeter, MilMeterToInch, tpa_to_mtph
from .datatypes import ConOutput, FuelloadInput, e_Covergroup, e_FuelCat, e_Region, PointDynamic
from .utils import kgsq_to_tpa

def duff_eq2(con_out: ConOutput, env_var: PointDynamic):
    """
    Predict percent duff consumption (%DC) from entire or average duff moisture (EDM) content in the Interior West and Pacific West. This equation is also the default equation that FOFEM uses when it cannot find another duff consumption algorithm.

    Parameters
    ----------
    con_out : ConOutput
        Class with pre and post burn fuel loads.
    env_var : PointDynamic
        Class with environmental variables.

    Notes
    -----
    Source: Brown, J.K., Marsden, M.M., Ryan, K.C., Reinhardt, E.D. 1985. Predicting duff and woody fuel consumed by prescribed fire in the northern Rocky Mountains. USDA Forest Service Res. Pap. INT-337.
    """
    con_out.duff_per = max(83.7 - (0.426 * env_var.fmois_duff*100), 0)

def duff_eq15(con_out: ConOutput, flinput: FuelloadInput, env_var: PointDynamic):
    """
    This equation was based on data assimilated from many studies and is used where a more site specific equation is lacking.

    Parameters
    ----------
    con_out : ConOutput
        Class with pre and post burn fuel loads.
    flinput : FuelloadInput
        Class with initial fuel load inputs.
    env_var : PointDynamic
        Class with environmental variables.

    Notes
    -----
    Source: Reinhardt, E.D., Keane, R.E., Brown, J.K., Turner, D.L. 1991. Duff consumption from prescribed fire in the U.S. and Canada: a broadly based empirical approach. Proceedings, 11th Conference on Fire and Forest Meteorology.
    """

    if flinput.covergroup == e_Covergroup.RedJacPin:
        pine = 1
    else:
        pine = 0
        
    residual_duff_depth = max(0, -0.791 + (0.004 * env_var.fmois_duff*100) + (0.8 * flinput.duffdepth) + (0.56 * pine))
    f_DufRed = min(flinput.duffdepth - residual_duff_depth, flinput.duffdepth)
    
    if flinput.duffdepth > 0:
        con_out.duff_per = f_DufRed / flinput.duffdepth * 100
    else:
        con_out.duff_per = 0

def duff_eq16(con_out: ConOutput, flinput: FuelloadInput, env_var: PointDynamic):
    """
    Predict duff consumption (%DR) in the Southeast except in pocosin cover groups.

    Parameters
    ----------
    con_out : ConOutput
        Class with pre and post burn fuel loads.
    flinput : FuelloadInput
        Class with initial fuel load inputs.
    env_var : PointDynamic
        Class with environmental variables at a specific point in time.

    Notes
    -----
    Source: Hough, W.A. 1978. Estimating available fuel weight consumed by prescribed fires in the south. USDA Forest Service Res. Pap. SE-187.
    """
    lit_load_tpa = kgsq_to_tpa(flinput.litter) #undo modifications made for burnup
    duff_load_tpa = kgsq_to_tpa(flinput.duff)
    lit_duff_load = lit_load_tpa + duff_load_tpa

    if lit_duff_load > 0:
        new_load = 3.4958 + (0.3833 * lit_duff_load) - (0.0237 * env_var.fmois_duff*100) - (5.6075 / lit_duff_load)
    else:
        new_load = 0

    if new_load < 0 or new_load <= lit_load_tpa or lit_duff_load == 0:
        con_out.duff_per = 0
    else:
        con_out.duff_per = min(max(100 * ((new_load - lit_load_tpa) / (lit_duff_load - lit_load_tpa)), 0), 100)
        

def duff_eq20(con_out: ConOutput, flinput: FuelloadInput, env_var: PointDynamic):
    """
    Calculate root mat percent biomass consumption (%DR) for deep organic soils in the pocosin cover groups in the southeast US.

    Parameters
    ----------
    con_out : ConOutput
        Class with pre and post burn fuel loads.
    flinput : FuelloadInput
        Class with initial fuel load inputs.
    env_var : PointDynamic
        Class with environmental variables at a specific point in time.

    Notes
    -----
    This equations does not predict consumption of muck soils underlying the root mat. The root mat and is divided into layers of no more than 4” thickness.
    Consumption of each layer is calculated separately then summed as the total estimated consumption.
    Source: Reardon 2016, per. comm.; Reardon, James; Hungerford, Roger; Ryan, Kevin 2007. Factors affecting sustained smoldering in organic soils from pocosin and pond pine woodland wetlands. International Journal of Wildland Fire. 16: 107-118.
    """
    
    mineral_content = 5.0
    if flinput.duffdepth > 0:
        duff_load10th = flinput.duff / (flinput.duffdepth * 10)  # amount of duff per 10th of inch
    else:
        con_out.duff_per = 0
        return

    if flinput.duffdepth >= 4:  # have at least one layer
        duff_per_layer = duff_load10th * 40  # duff in a 4 inch layer
    else:
        duff_per_layer = flinput.duff  # only one layer, use all flinput.f_Duff

    depth_remaining = flinput.duffdepth
    duff_remaining = flinput.duff
    duffmois_layer = env_var.fmois_duff*100  # moisture content of layer, increases with depth
    moisture_increment = 0
    total_duff_consumed = 0

    for layer in range(250): # loop through the layers
        if duffmois_layer < 10:
            percent_con = 1
        elif (duffmois_layer >= 10) and (duffmois_layer < 30):
            percent_con = 1 - (duffmois_layer * 0.00167)
        elif (duffmois_layer >= 30) and (duffmois_layer < 140):
            percent_con = 1.0 / (1.0 + (math.exp(-1.0 * (2.033 - (0.043 * duffmois_layer) + (0.44 * mineral_content)))))
        elif (duffmois_layer >= 140) and (duffmois_layer < 170):
            percent_con = 0.143441 - ((duffmois_layer - 140.0) * 0.0049)
        elif duffmois_layer >= 170:
            percent_con = 0

        total_duff_consumed = total_duff_consumed + (duff_per_layer * percent_con)

        if depth_remaining < 4:
            break

        depth_remaining = depth_remaining - 4
        duff_remaining = duff_remaining - duff_per_layer

        if depth_remaining < 4:
            duff_per_layer = duff_remaining

        moisture_increment = moisture_increment + 3
        if moisture_increment > 12:
            moisture_increment = 12

        duffmois_layer = duffmois_layer + moisture_increment
        # end loop

    con_out.duff_per = (total_duff_consumed / flinput.duff) * 100


def duff_eq30red(flinput: FuelloadInput, con_out: ConOutput):    
    """
    Calculate the amount of duff and litter layer reduction in Coastal Plains. 
    This equation works different that all other duff reduction eqs in that it works on duff + litter depth

    Parameters
    ----------
    flinput : FuelloadInput
        Class with initial fuel load inputs.
    con_out : ConOutput
        Class with pre and post burn fuel loads.
        
    Notes
    -----
    Source: Geoff Wang, Clemson Univ. South Carolina.
    """
    
    if flinput.duffdepth <= 0:
        return
    min_litdepth = 20.0   #assume there is at least 20 millimeter litter layer if any
    Td = InchToMilMeter(flinput.duffdepth)  #Tot depth in millimeters

    if kgsq_to_tpa(flinput.litter) > 0:
        Td += min_litdepth
    
    Y = min(max(-9.939+(0.896 * Td)-(29.582 / Td), Td), 0)
    Dr = max(Y - min_litdepth, 0)  #take away the lit thickness
    con_out.duff_red = MilMeterToInch(Dr)  #Amount of reductin in inches
  
def duff_eq30per(flinput: FuelloadInput, con_out: ConOutput, env_var:PointDynamic):
    """
    Calculate the percentage of duff and litter reduction for Coastal Plains.
    Unlike all other duff reduction equations this one also does litter and uses litter moisture (not duff moisture)
    The eq gives the total amount consumed, from that we determine how much litter was consumed and how much duff gets consumed.
    We assume that any & all litter gets consumed before any duff.

    Parameters
    ----------
    flinput : FuelloadInput
        Class with initial fuel load inputs.
    con_out : ConOutput
        Class with pre and post burn fuel loads.
    env_var : PointDynamic
        Class with environmental variables at a specific point in time.
        
    Notes
    -----
    Source: Geoff Wang, Clemson Univ. South Carolina.
    """
    
    lit_load_tpa = kgsq_to_tpa(flinput.litter) 
    duff_load_tpa = kgsq_to_tpa(flinput.duff)
    con_out.duff_eq = 30  #the equations number 
    con_out.lit_eq = 30

    if lit_load_tpa + flinput.duff <= 0:
        return
    lit_load = tpa_to_mtph(lit_load_tpa)    # Get to Metric Tons
    duff_load = tpa_to_mtph(duff_load_tpa)  # Lit Load and Duff Load
    dufflit_load = lit_load + duff_load
                          
    tot_con = min(max(-3.893 + ( (0.944*dufflit_load) - (0.078*env_var.fmois_lit)), 0), dufflit_load) # Total amount consumed, includes litter and duff 
    duff_con = max(tot_con - lit_load, 0)    # Tot consmd minus pre-fire Lit load 
    litter_con = tot_con - duff_con    # Litter consumed
    
    # Now determine the results as percents,  0 -> 100                          
    # Duff and Litter percents consumed are each kept separate 
    if duff_load <= 0:
        con_out.duff_per = 0
    else:
        con_out.duff_per = min(100.0 * (duff_con / duff_load), 100)

    if lit_load <= 0:
        con_out.lit_per = 0
    else:
        con_out.lit_per = min((litter_con / lit_load), 100) * 100


def calc_duff_consumed(con_out: ConOutput, flinput: FuelloadInput):
    """
    Calculate the amount of duff consumed.

    Parameters
    ----------
    con_out : ConOutput
        Class with pre and post burn fuel loads.
    flinput : FuelloadInput
        Class with initial fuel load inputs.

    Returns
    -------
    float
        The amount of duff consumed.
    """
    
    duff_consumed = 0
    if flinput.duff != 0:
        duff_consumed = flinput.duff * (con_out.duff_per / 100)
    if duff_consumed > flinput.duff:
        duff_consumed = flinput.duff
    return duff_consumed


def duff_south_east(con_out: ConOutput, flinput: FuelloadInput):
    """
    Determine the duff equation for the south east region based on the covergroup.

    Parameters
    ----------
    con_out : ConOutput
        Class with pre and post burn fuel loads.
    flinput : FuelloadInput
        Class with initial fuel load inputs.
    """
    if flinput.covergroup == e_Covergroup.Pocosin:
        con_out.duff_eq = 20
    elif flinput.covergroup == e_Covergroup.CoastPlain:
        con_out.duff_eq = 30
    else:
        con_out.duff_eq = 16


def duff_north_east(con_out: ConOutput, flinput: FuelloadInput):
    """
    Determine the duff equation for the north east region based on the covergroup.

    Parameters
    ----------
    con_out : ConOutput
        Class with pre and post burn fuel loads.
    flinput : FuelloadInput
        Class with initial fuel load inputs.
    """
    con_out.duff_eq = 2
    if (flinput.covergroup == e_Covergroup.RedJacPin) or (flinput.covergroup == e_Covergroup.BalBRWSpr):
        con_out.duff_eq = 15


def call_duff_eq(con_out: ConOutput, flinput: FuelloadInput, env_var: PointDynamic):
    """
    Call the appropriate duff equation based on the duff_eq attribute of the ConOutput object.

    Parameters
    ----------
    con_out : ConOutput
        Class with pre and post burn fuel loads.
    flinput : FuelloadInput
        Class with initial fuel load inputs.
    env_var : PointDynamic
        Class with environmental variables.
    """
    if con_out.duff_eq == 2:
        duff_eq2(con_out, env_var)
    elif con_out.duff_eq == 15:
        duff_eq15(con_out, flinput, env_var)
    elif con_out.duff_eq == 16:
        duff_eq16(con_out, flinput, env_var)
    elif con_out.duff_eq == 17:
        con_out.duff_per = 10 #Piles: FOFEM assumes nominal duff consumption in pile burning (Below the piles). Source: Anecdotal evidence
    elif con_out.duff_eq == 19:
        con_out.duff_per = 100 #Chaparral: FOFEM assumes complete duff consumption in chaparral types. Source: Anecdotal evidence
    elif con_out.duff_eq == 20:
        duff_eq20(con_out, flinput, env_var)
    elif con_out.duff_eq == 30:
        duff_eq30per(flinput, con_out, env_var)
        duff_eq30red(flinput, con_out)
        #Equ_CP_MSE(con_out)
    elif con_out.duff_eq == 0:
        con_out.duff_per = 100


def duff_manager(con_out: ConOutput, flinput: FuelloadInput, env_var: PointDynamic):
    #top level duff equation, duff equations will be selected based on region, fuel catagory and covertype and then percent consumed will be calculated accordingly. 
    # Equation numbers come from FOFEM user manual /https://www.firelab.org/sites/default/files/2021-02/FOFEM_6-7_User_Guide.pdf
    # default equation: duff_eq2
    """
    Manage the calculation of duff consumption.
    Duff equations will be selected based on region, fuel catagory and covertype and then percent consumed will be calculated accordingly. 
    Equation numbers come from FOFEM user manual /https://www.firelab.org/sites/default/files/2021-02/FOFEM_6-7_User_Guide.pdf
    default equation: duff_eq2

    Parameters
    ----------
    flinput : FuelloadInput
        Class with initial fuel load inputs.
    con_out : ConOutput
        Class with pre and post burn fuel loads.
    env_var : PointDynamic
        Class with environmental variables.
    """
    
    if flinput.fuelcat == e_FuelCat.Piles:  # calculate percent consumed for outliers
        # piles always consume 10%
        con_out.duff_eq = 17
    elif flinput.covergroup == e_Covergroup.ShrubGroupChaparral:
        # always 100% consumption in chaparall
        con_out.duff_eq = 19
    else:  # calculate percent consumed for regions
        if flinput.region == e_Region.PacificWest or flinput.region == e_Region.InteriorWest:
            con_out.duff_eq = 2
        elif flinput.region == e_Region.NorthEast:
            duff_north_east(con_out, flinput)
        elif flinput.region == e_Region.SouthEast:
            duff_south_east(con_out, flinput)
        else:
            con_out.duff_eq = 2
            logging.warning("No region match, using default duff eq")
    call_duff_eq(con_out, flinput, env_var)

    if env_var.fmois_duff <= 0.1:
        con_out.duff_per = 100

    if con_out.duff_per < 0:
        con_out.duff_per = 0
        
    con_out.duff_con = calc_duff_consumed(con_out, flinput)
    con_out.duff_post = flinput.duff - con_out.duff_con

    logging.info(f"Percent duff calculated = {str(con_out.duff_per)}, based on equation number {con_out.duff_eq}")

