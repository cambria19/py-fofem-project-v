# %%
from .datatypes import ConOutput, FuelloadInput, Consumption, GlobalStatic
import numpy as np
from .utils import tpa_to_kisq

# %%
# Name: Brn_SFI.cpp        Soil Fire Intensity
# Desc: Save the fire intensity for soil model

# %%
# Max Tons that can be consumed in a minute


# %%
# Soil Heating Fire Intensity Array
# Store fire intensity to be used by soil heating model
# each position of the array is 15 seconds
# These fire intensity values are used to do the non-duff soil
# so we only store the fire intensity for wood liter herb shrub


# %%
def HSBI_Next(load_rm, sim_params:GlobalStatic):
    if load_rm < sim_params.hs_maxload15:
        amount_consumed = load_rm
        load_rm = 0
    else:
        amount_consumed = sim_params.hs_maxload15
        load_rm = load_rm - amount_consumed
    
    hsfi = xBRN_Intensity(amount_consumed, 15.0)
    return hsfi, load_rm


# %%
# Name:
# Desc: Calculate the Herb/Shrub fire intensity for the first
# minute, put into first 15 second elements of the
# array.
# We need to ramp up the intensity in the first minute
# For the first minute we cannot consume more than one
# half of the specifed maximum consumed amount that is
# used consuming in minutes, 2,3...
# Note-1: We can consume entire herb/shrub in the first minute
# so divy it accordingly
# In: f_HS...Total Herb Shrub load... comes from d_HerShr in BrnRun() in Burnup
# f_LWfi..Litter Wood fire intensity,
# Out: af_Con...amount of Herb Shrub consumed
# af_FI....fire intenstiy from Herb Shrub
def HSBI_FirstMinute(f_HS, sim_params:GlobalStatic):
  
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

    if f_HS < half_maxload60 :
        # Define multiplying factors
        f_TotCon = 0
        for factor in smallload_factors:
            f_TotCon += f_HS * smallload_factors[factor]

    else:
        load_sum = 0
        for factor in bigload_factors:
            load_sum += sim_params.hs_maxload15 * bigload_factors[factor]
        A = half_maxload60 - load_sum
        f_TotCon = load_sum + A
        
    # Fire intensity for entire load for 1 minute
    load_rm = max(f_HS - f_TotCon, 0)
    hsfi = xBRN_Intensity(f_TotCon, 60.0)
    return hsfi, load_rm


# %%
def xBRN_Intensity(f_Con, f_Seconds):
    a = 8000
    b = 2000
    c = 43560
    d = f_Seconds
    e = 11.35
    f = a * b / c / d * e
    f = f * f_Con
    return f

#Name: HSB_Get **Will need to add to burnup! just waiting to avoid conflicts
#Calc the amount of Herb/shrub/branch consumed per timestep
#Assuming all herb/shrub is consumed in first 60 secs
#The amount consumed is calculated based on a linear decay function
#Getting consumed amounts from previous herb/shrub calcs in HSF
#in: f_Seconds
#Con: The sum of consumed output for herb and shrub for a timestep, d_HSt in cpp and burnup
def HSB_Get(Con: ConOutput, Cons: Consumption, f_Seconds):
    HerShr = Con.f_ShrCon + Con.f_HerCon #sum of consumed amounts for herb and shrub
    def calc_HS_consumed(HerShr, f_Seconds):
        if f_Seconds >= 60.0:
            return HerShr #full consumed amount since Herb/Shrub is depleted after 60 seconds
        else:
            HSremain = HerShr * (1 - (f_Seconds / 60.0)) #remaining amount that has yet to be consumed
            Cons.d_HSt = HerShr - HSremain #total amount that has been consumed
            return Cons.d_HSt
    calc_HS_consumed(HerShr, f_Seconds)