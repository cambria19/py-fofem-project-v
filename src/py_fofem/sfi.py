# %%
from .datatypes import ConOutput, FuelloadInput, Consumption
import numpy as np
from .utils import tpa_to_kisq

# %%
# Name: Brn_SFI.cpp        Soil Fire Intensity
# Desc: Save the fire intensity for soil model

# %%
# Max Tons that can be consumed in a minute
e_MaxLoa60 = 10.0
e_MaxLoa15 = e_MaxLoa60 / 4.0

# %%
# Soil Heating Fire Intensity Array
# Store fire intensity to be used by soil heating model
# each position of the array is 15 seconds
# These fire intensity values are used to do the non-duff soil
# so we only store the fire intensity for wood liter herb shrub
eC_SFI = 6000  # Soil Heating fire intensity array
fr_SFI = [-1.0] * eC_SFI
fr_SFIhs = [-1.0] * eC_SFI

# %%
def HSBI_Next(f_HS, f_LWfi, Con: Consumption):
    iX_SFI = 4
    fr_SFI = np.zeros(eC_SFI + 1)
    fr_SFIhs = np.zeros(eC_SFI + 1)
    HSBI_FirstMinute(f_HS, f_LWfi, Con)
    #fix f_Con
    # Conditionally execute Put()
    if Con.SFI_gfbox <= 0:
        fr_SFIhs[iX_SFI] = Con.SFI_HSFI  # Herb Shrub fire intensity
        # TODO: what is f_LWfi? should be an input?
        fr_SFI[iX_SFI] = f_LWfi  # Litter wood fire intensity
        iX_SFI = iX_SFI + 1
        if iX_SFI > eC_SFI:
            iX_SFI = eC_SFI

    elif Con.SFI_gfbox < e_MaxLoa15:
        f_Con = Con.SFI_gfbox
        Con.SFI_gfbox = 0
    else:
        f_Con = e_MaxLoa15
        Con.SFI_gfbox = Con.SFI_gfbox - f_Con

    Con.SFI_conN = f_Con
    Con.SFI_HSFI = xBRN_Intensity(f_Con, 15.0)
    return 1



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
def HSBI_FirstMinute(f_HS, f_LWfi, Cons: Consumption):
    # fr_SFI = np.zeros(shape = (0, eC_SFI + 1))
    # fr_SFIhs = np.zeros(shape = (0, eC_SFI + 1))

    x = e_MaxLoa60 / 2.0

    if f_HS < x :
        # Define multiplying factors
        multiplying_factors = {
            'A': 0.10, 
            'B': 0.20, 
            'C': 0.30,
            'D': 0.40,
            }
        f_TotCon = 0
        for i, element in enumerate(multiplying_factors):
            f_TotCon += f_HS * multiplying_factors[element]
            fr_SFIhs[i] = xBRN_Intensity(f_HS * multiplying_factors[element], 15.0) 
        
        iX_SFI = 4

        # Fire intensity for entire load for 1 minute
        fi = xBRN_Intensity(f_TotCon, 60.0)

        Cons.SFI_conFM = f_TotCon
        af_FI = fi

        Cons.SFI_gfbox = f_HS - f_TotCon

        if Cons.SFI_gfbox < 0:
            Cons.SFI_gfbox = 0

    else:
        f = e_MaxLoa15
        multiplying_factors = {
            'B': 0.34, 
            'C': 0.54,
            'D': 1.0,
            }
        g = 0
        for i, element in enumerate(multiplying_factors):
            g += f * multiplying_factors[element]
            A = x - g

        f_TotCon = g + A
        Cons.SFI_conFM = f_TotCon

        Cons.SFI_gfbox = f_HS - f_TotCon

        if Cons.SFI_gfbox < 0:
            Cons.SFI_gfbox = 0

    # Store the Litter Wood fire intensity           */
    # fire intenstiy = 1 watt = 1 joule per second   */
    # Ramp up intensity for first minute,            */
    # take to total jouls, divide into 1/4 minutes  */
    f = f_LWfi * 60.0
    lwfi_multiplying_factors = {
        'a': 0.10, 
        'b': 0.20, 
        'c': 0.30,
        'd': 0.40,
        }
    for i, element in enumerate(lwfi_multiplying_factors):
        fr_SFI[i] = ((f * lwfi_multiplying_factors[element]) / 15.0)
    return 1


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
            HSremain = HerShr * (1 - f_Seconds / 60.0) #remaining amount that has yet to be consumed
            Cons.d_HSt = HerShr - HSremain #total amount that has been consumed
            return Cons.d_HSt
    calc_HS_consumed(HerShr, f_Seconds)

        
      
  




