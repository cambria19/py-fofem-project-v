
from .datatypes import ConOutput, Consumption, GlobalStatic
import numpy as np



def consume_hershr(load_rm, sim_params:GlobalStatic):
    """
    Calculate fire intensity from herbs and shrubs, and update amount left for consumption.

    Parameters
    ----------
    load_rm : float
        The remaining load of herbs and shrubs.
    sim_params : GlobalStatic
        An instance of the GlobalStatic class, containing the global static parameters.
    """
    if load_rm < sim_params.hs_maxload15:
        amount_consumed = load_rm
        load_rm = 0
    else:
        amount_consumed = sim_params.hs_maxload15
        load_rm = load_rm - amount_consumed
    
    hsfi = calc_hershr_fi(amount_consumed, 15.0)
    return hsfi, load_rm

def consume_hershr_firstmin(hershr_load, sim_params:GlobalStatic):
    """
    Special consumption for the first minute, need to ramp up the intensity.
    Cannot consume more than one half of the specified maximum consumed amount.

    Parameters
    ----------
    hershr_load : float
        The load of herbs and shrubs.
    sim_params : GlobalStatic
        An instance of the GlobalStatic class, containing the global static parameters.
    """
  
    half_maxload60 = sim_params.hs_maxload60 / 2.0
    smallload_factors = {
            'A': 0.10, 
            'B': 0.20, 
            'C': 0.30,
            'D': 0.40,
            }
    bigload_factors = {
            'B': 0.34, 
            'C': 0.54,
            'D': 1.0,
            }

    if hershr_load < half_maxload60 :
        # Define multiplying factors
        f_TotCon = 0
        for factor in smallload_factors:
            f_TotCon += hershr_load * smallload_factors[factor]

    else:
        load_sum = 0
        for factor in bigload_factors:
            load_sum += sim_params.hs_maxload15 * bigload_factors[factor]
        A = half_maxload60 - load_sum
        f_TotCon = load_sum + A
        
    # Fire intensity for entire load for 1 minute
    load_rm = max(hershr_load - f_TotCon, 0)
    hsfi = calc_hershr_fi(f_TotCon, 60.0)
    return hsfi, load_rm

def calc_hershr_fi(f_Con, f_Seconds):
    """
    Calculate the fire intensity of herb and shrubs burning.

    Parameters
    ----------
    f_Con : float
        The amount of fuel consumed.
    f_Seconds : float
        The time in seconds.
        
    Returns:
    ---------
    float
        fire intensity from herb and shrub burning. 
    """
    a = 8000
    b = 2000
    c = 43560
    d = f_Seconds
    e = 11.35
    fire_intensity = a * b / c / d * e
    tot_fire_intensity = fire_intensity * f_Con
    return tot_fire_intensity


#def HSB_Get(Con: ConOutput, Cons: Consumption, f_Seconds):
#    # Calc the amount of Herb/shrub/branch consumed per timestep
#    # Assuming all herb/shrub is consumed in first 60 secs
#    # The amount consumed is calculated based on a linear decay function
#    # Getting consumed amounts from previous herb/shrub calcs in HSF
#    HerShr = Con.f_ShrCon + Con.f_HerCon #sum of consumed amounts for herb and shrub
#    def calc_HS_consumed(HerShr, f_Seconds):
#        if f_Seconds >= 60.0:
#            return HerShr #full consumed amount since Herb/Shrub is depleted after 60 seconds
#        else:
#            HSremain = HerShr * (1 - (f_Seconds / 60.0)) #remaining amount that has yet to be consumed
#            Cons.d_HSt = HerShr - HSremain #total amount that has been consumed
#            return Cons.d_HSt
#    calc_HS_consumed(HerShr, f_Seconds)