
from .datatypes import ConOutput, Consumption, GlobalStatic
import numpy as np



def consume_hershr(current_load, sim_params:GlobalStatic):
    """
    Calculate fire intensity from herbs and shrubs, and update amount left for consumption.

    Parameters
    ----------
    load_rm : float
        The remaining load of herbs and shrubs.
    sim_params : GlobalStatic
        An instance of the GlobalStatic class, containing the global static parameters.
    """
    if current_load < sim_params.hs_maxload15:
        amount_consumed = current_load
        current_load = 0
    else:
        amount_consumed = sim_params.hs_maxload15
        current_load = current_load - amount_consumed
    
    hershr_fireintensity = calc_hershr_fi(amount_consumed, 15.0)
    return hershr_fireintensity, current_load, amount_consumed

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
        amount_consumed = 0
        for factor in smallload_factors:
            amount_consumed += hershr_load * smallload_factors[factor]

    else:
        load_sum = 0
        for factor in bigload_factors:
            load_sum += sim_params.hs_maxload15 * bigload_factors[factor]
        A = half_maxload60 - load_sum
        amount_consumed = load_sum + A
        
    # Fire intensity for entire load for 1 minute
    current_load = max(hershr_load - amount_consumed, 0)
    hershr_fireintensity = calc_hershr_fi(amount_consumed, 60.0)
    return hershr_fireintensity, current_load, amount_consumed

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
