# %%
import math
from fofem_datatypes import FuelloadInput, e_Covergroup, e_Season, e_Region, DuffCon , ConOutput, SimParams
import fofem_duff as fd

# %%
#Name: Brn_SFI.cpp        Soil Fire Intensity
#Desc: Save the fire intensity for soil model 

# %%
# Max Tons that can be consumed in a minute
e_MaxLoa60 = 10.0
e_MaxLoa15 = e_MaxLoa60 / 4.0

# %%
#Soil Heating Fire Intensity Array                                  
#Store fire intensity to be used by soil heating model              
#each position of the array is 15 seconds                           
#These fire intensity values are used to do the non-duff soil       
#so we only store the fire intensity for wood liter herb shrub 
eC_SFI = 6000 #Soil Heating fire intensity array 

# Create empty arrays
fr_SFI = [0.0] * (eC_SFI + 1)
fr_SFIhs = [0.0] * (eC_SFI + 1)

# %%
def HSBI_Next(Con: ConOutput, gf_Box):
    f_Con = Con.f_BraCon + Con.f_HerCon + Con.f_ShrCon + Con.f_FolCon
    global gf_Box
    def Put():
        fr_SFIhs[iX_SFI] = f_FI  # Herb Shrub fire intensity
        fr_SFI[iX_SFI] = f_LWfi #Litter wood fire intensity
        iX_SFI = iX_SFI + 1
        if iX_SFI > eC_SFI:
            iX_SFI = eC_SFI

        af_Con[0] = f_Con
        af_FI[0] = f_FI
        return 1

    # Conditionally execute Put()
    if gf_Box <= 0:
        Put()
        return  # Exit the function after Put() is executed
    elif gf_Box < e_MaxLoa15:
        f_Con = gf_Box
    else:
        f_Con = e_MaxLoa15
        gf_Box = gf_Box - f_Con

    f_FI = xBRN_Intensity(f_Con, 15.0)
    return 1

# %%
#Name: 
#Desc: Calculate the Herb/Shrub fire intensity for the first
#minute, put into first 15 second elements of the 
#array. 
#We need to ramp up the intensity in the first minute
#For the first minute we cannot consume more than one 
#half of the specifed maximum consumed amount that is
#used consuming in minutes, 2,3...
#Note-1: We can consume entire herb/shrub in the first minute
   #so divy it accordingly 
   #In: f_HS...Total Herb Shrub load 
   #f_LWfi..Litter Wood fire intensity, 
   #Out: af_Con...amount of Herb Shrub consumed
   #af_FI....fire intenstiy from Herb Shrub
def HSBI_FirstMinute(Con: ConOutput, f_LWfi,):
    global eC_SFI, fr_SFI, fr_SFIhs, xBRN_Intensity, iX_SFI, e_MaxLoa60, e_MaxLoa15, gf_Box
    fr_SFI = [-1.0] * (eC_SFI + 1)
    fr_SFIhs = [1.0] * (eC_SFI + 1)

    for i in range(eC_SFI + 1):  # Init fire intensity arrays
        fr_SFI[i] = -1.0
        fr_SFIhs[i] = 1.0
        
    x = e_MaxLoa60 / 2.0

    f_HerShr = Con.f_HerCon + Con.f_ShrCon #Total herb and shrub consumed

    def FirInt():
        #Total Herb and Shrub Load
        nonlocal A, B, C, D #nonlocal because of nested functions
        fr_SFIhs[0] = xBRN_Intensity(A, 15.0)
        fr_SFIhs[1] = xBRN_Intensity(B, 15.0)
        fr_SFIhs[2] = xBRN_Intensity(C, 15.0)
        fr_SFIhs[3] = xBRN_Intensity(D, 15.0)
        global iX_SFI
        iX_SFI = 4

        f_TotCon = A + B + C + D

        gf_Box = f_HerShr - f_TotCon
        if gf_Box < 0:
            gf_Box = 0
        # Fire intensity for entire load for 1 minute
        fi = xBRN_Intensity(f_TotCon, 60.0)

        af_Con[0] = f_TotCon
        af_FI[0] = fi

    if f_HerShr < x:
        D = f_HerShr *  0.40
        C = f_HerShr *  0.30
        B = f_HerShr *  0.20
        A = f_HerShr * 0.10
        FirInt()
    else: 
        f = e_MaxLoa15
        D = f * 1.0
        C = f * 0.54
        B = f * 0.34
        g = D + C + B
        A = x - g   
        
#Store the Litter Wood fire intensity           */
#fire intenstiy = 1 watt = 1 joule per second   */
#Ramp up intensity for first minute,            */
#take to total jouls, divide into 1/4 minutes  */
        f = f_LWfi * 60.0
        a =  f * 0.10
        b = f * 0.20
        c = f * 0.30
        d = f * 0.40

        fr_SFI[0] = a / 15.0 
        fr_SFI[1] = b / 15.0 
        fr_SFI[2] = c / 15.0 
        fr_SFI[3] = d / 15.0

    return 1

# %%
def xBRN_Intensity (Con: ConOutput, f_Seconds):
    f_Con = Con.f_BraCon + Con.f_HerCon + Con.f_ShrCon + Con.f_FolCon
    a = 8000
    b = 2000
    c = 43560
    d = f_Seconds
    e = 11.35
    f = a * b / c / d * e
    f = f * f_Con
    return f
