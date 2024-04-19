# In[1]:
import math
import logging
from .duff import duff_eq16, duff_manager
from .utils import Ton_To_Mega, Mega_To_Ton
from .datatypes import (
    FuelloadInput,
    e_Covergroup,
    e_Season,
    e_Region,
    ConOutput,
    HSFBDCon,
    PointDynamic
)


# In[2]:


# From fof_hsf.cpp, HSF Herb,Shrub,Foliage Consumerd Manager - this is everything burnup doesn't do
# Does Foilage Crown and Branch and The Mineral Soil Exposed


# In[3]:


# Name: HSF_Mngr
# Desc: Consumed Manager this does
# Duff, Duff Depth, Mineral Soil Exposer, Herb, Shrub, Foliage, Branch
# In: a_CI.....See the notes at the top of this file
# Out: a_CO.....Output values


def HSF_Mngr(flinput: FuelloadInput, con_out: ConOutput, hsfbdcon: HSFBDCon, env_var:PointDynamic):
        #TODO add coastal plains litter
    # DUF_Init(s_Duf)

    # Duff
    con_out.f_DufPre = flinput.f_Duff
    duff_manager(hsfbdcon, flinput, env_var)
    con_out.f_DufCon = hsfbdcon.f_DufCon
    con_out.i_DufEqu = hsfbdcon.i_DufPerEqu
    con_out.f_DufPos = hsfbdcon.f_DufPost
    con_out.f_DufPer = hsfbdcon.f_DufPer

    # Duff Depth
    con_out.f_DufDepPre = flinput.f_DuffDepth
    # con_out.f_DufDepPos, con_out.f_DufDepPer = DUF_GetDepRed(a_CI, s_Duf)
    con_out.f_DufDepCon = hsfbdcon.f_DufRed
    # con_out.i_DufDepEqu = hsfbdcon.i_RedEqu
    #con_out.f_MSEPer = con_out.f_MSEPer
    #con_out.i_MSEEqu = con_out.i_MSEEqu

    # Herb
    con_out.f_HerPre = flinput.f_Herb
    con_out.i_HerEqu = Calc_Herb(flinput, hsfbdcon)
    con_out.f_HerCon = hsfbdcon.f_HerCon
    con_out.f_HerPos = hsfbdcon.f_HerPost
    con_out.f_HerPer = hsfbdcon.f_HerPer

    # Shrub
    con_out.f_ShrPre = flinput.f_Shrub
    con_out.i_ShrEqu = Calc_Shrub(flinput, env_var, hsfbdcon)
    con_out.f_ShrCon = hsfbdcon.f_ShrCon
    con_out.f_ShrPos = hsfbdcon.f_ShrPost
    con_out.f_ShrPer = hsfbdcon.f_ShrPer

    # Foliage
    con_out.f_FolPre = flinput.f_CroFol
    con_out.i_FolEqu = Calc_CrownFoliage(flinput, hsfbdcon, env_var)
    con_out.f_FolCon = hsfbdcon.f_FolCon
    con_out.f_FolPos = hsfbdcon.f_FolPost
    con_out.f_FolPer = hsfbdcon.f_FolPer

    # Branch
    con_out.f_BraPre = flinput.f_CroBra
    con_out.i_BraEqu = Calc_CrownBranch(flinput, hsfbdcon, env_var)
    con_out.f_BraCon = hsfbdcon.f_BraCon
    con_out.f_BraPos = hsfbdcon.f_BraPost
    con_out.f_BraPer = hsfbdcon.f_BraPer
    
    #Canopy
    con_out.f_CanCon = con_out.f_BraCon + con_out.f_FolCon    
    con_out.f_CanPos = con_out.f_BraPos + con_out.f_FolPos
    con_out.f_CanPre = con_out.f_BraPre + con_out.f_FolPer  

    # Coastal Plain Litter
    #We only need to deal with litter here if the Coastal Plain Duff eq did    */
    #the litter, else litter is done in burnup 
    if hsfbdcon.i_LitEqu == 30:
        _CalcCP_Lit(flinput, Con, hsfbdcon)

#Name: _CalcCP_Lit
# Desc: Calc the Coastal Plain Litter amounts into the CO (consumed
#          output) struct.
#        THIS functin is only used for the cover type Coastal Plain because
#         litter consumed is calc'd along with the Duff and put in the
#         d_DUF struct.
#        NORMALLY litter is done in Burnup
# * NOTE: See the fof_bcm.c BCM_Mngr() where we deal with this again
        
def _CalcCP_Lit(flinput: FuelloadInput, con_out: ConOutput, hsfbdcon: HSFBDCon):
    if hsfbdcon.i_LitEqu != 30:
        return
    con_out.i_LitEqu = hsfbdcon.i_LitEqu
    con_out.f_LitPre = flinput.f_Lit
    con_out.f_LitCon = (hsfbdcon.f_PerLit * flinput.f_Lit) / 100
    con_out.f_LitPos = con_out.f_LitPre - con_out.f_LitCon
    con_out.f_LitPer = hsfbdcon.f_PerLit

# In[4]:


# Name: Calc_Shrub
# Desc: Calculate Amount of Shrub Reduction in tons per acre
# Note-1: See notes in the called function
# In: a_CI.....Consume Input struct
# Out: af.......Amount of Shrub Reduction in tons per acre
# Ret: shrub reduction equation used to make calculation

list_all_seasons = [e_Season.Spring, e_Season.Summer, e_Season.Winter, e_Season.Fall]
list_all_regions = [e_Region.SouthEast,e_Region.InteriorWest, e_Region.PacificWest, e_Region.NorthEast]
list_all_covertypes = [e_Covergroup.SageBrush, e_Covergroup.ShrubGroup, e_Covergroup.ShrubGroupChaparral, e_Covergroup.Pocosin, e_Covergroup.Ponderosa,   e_Covergroup.WhiPinHem,  e_Covergroup.RedJacPin,  e_Covergroup.BalBRWSpr,  e_Covergroup.PinFlaWoo,  e_Covergroup.GrassGroup, e_Covergroup.CoastPlain]

shrub_case_array = [
    #(equ, season, region, covergroup),
    #TODO try to imporve, look at hash functions
    [233, e_Season.Fall, list_all_regions, e_Covergroup.SageBrush],
    [232, [e_Season.Spring, e_Season.Summer, e_Season.Winter], list_all_regions, e_Covergroup.SageBrush],
    [233, [e_Season.Spring, e_Season.Winter], e_Region.SouthEast, e_Covergroup.Pocosin],
    [235, [e_Season.Summer, e_Season.Fall], e_Region.SouthEast, e_Covergroup.Pocosin],
    [236, list_all_seasons, list_all_regions, e_Covergroup.PinFlaWoo],
    [231, list_all_seasons, list_all_regions, e_Covergroup.ShrubGroup],
    [234, list_all_seasons, e_Region.SouthEast, list_all_covertypes]
    ]

def Calc_Shrub(flinput: FuelloadInput, env_var: PointDynamic, hsfbdcon: HSFBDCon):
    case_found = 0
    #TODO get rid of case_found 
    keys = [flinput.season, flinput.region, flinput.covergroup]
    for case in shrub_case_array: #loop through cases that determine which shrub equation number to use
        case_found = 1
        for key, case_entry in zip(keys, case[1:]): 
            if(type(case_entry) != list): #check if case entry is a list (ie multiple possible seasons, regions or cgs)
                case_entry = [case_entry] 
            if(not key in case_entry): #check if keys (season, region, and covergroup) match a case entry
                case_found = 0
                break
        if(case_found): #set equation number if case found
            hsfbdcon.i_ShrPerEqu = case[0]
            break
    
    if case_found == 0: #if no case found use equation number 23
        hsfbdcon.i_ShrPerEqu = 23
        
    #TODO seperate into 2 functions
    shrub_consumed = max(Shrub_Equ(flinput, hsfbdcon, env_var), 0)

    if shrub_consumed > flinput.f_Shrub:
        shrub_consumed = flinput.f_Shrub  # Can't consume more than we started with
    
    if flinput.f_Shrub != 0:
        hsfbdcon.f_ShrPost = flinput.f_Shrub - shrub_consumed  # Post Amount
        hsfbdcon.f_ShrPer = (shrub_consumed / flinput.f_Shrub) * 100  # Percentage

    else:
        shrub_consumed = hsfbdcon.f_ShrPost = hsfbdcon.f_ShrPer = 0
    hsfbdcon.f_ShrCon = shrub_consumed

    return hsfbdcon.i_ShrPerEqu  # Equation used


# In[5]:


# Shrub_Equ
# In: a_FUL.....Fuel Loading Struct, this has tons per acre, moiture etc.
# i_Equ....equation to use
# Ret: amount of shrub reduction

shrub_equation_dict = {
    #eq num, mulitiplication factor
     23 : 0.60,
     231 : 0.80,
     232 : 0.50,
     233 : 0.90,
     235 : 0.80,
     }

def Shrub_Equ(flinput: FuelloadInput, hsfbdcon: HSFBDCon, env_var: PointDynamic):
    
    for shrub_equ in shrub_equation_dict:
        
        if hsfbdcon.i_ShrPerEqu == shrub_equ:        
            return flinput.f_Shrub * shrub_equation_dict[shrub_equ]
            
    if hsfbdcon.i_ShrPerEqu == 234:
        f_Percent = Equ_234_Per(flinput, env_var, hsfbdcon)
        return flinput.f_Shrub * f_Percent
    
    if hsfbdcon.i_ShrPerEqu == 236:  # Pine Flatwoods
        f = PFW_Shrub_Eq236(flinput)
        return f


# Equation 234:
# Used to predict percent shrub consumption for non-pocosin group in the southeast region.
# Percent consumption = (((3.2484 + (0.4322 * preburn litter and hsfbdcon loading) + (0.6765 * preburn
# shrub and regeneration loading) – (0.0276* hsfbdcon moisture) – (5.0796 / preburn litter and hsfbdcon loading))
# – litter and hsfbdcon consumption) / preburn shrub and regeneration loading) * 100%.
# Sources: Hough, W.A. 1968. Fuel consumption and fire behavior of hazard reduction burns. USDA
# Forest Service Res. Pap. SE-36. Hough, W.A. 1978. Estimating available fuel weight consumed by
# prescribed fires in the south. USDA Forest Service Res. Pap. SE-187.


def Equ_234_Per(flinput: FuelloadInput, env_var:PointDynamic, hsfbdcon: HSFBDCon):
    
    f_W = max(Equation_16(flinput, env_var), 0)

    f_WPRE = max(flinput.f_Lit + flinput.f_Duff + flinput.f_DW10 + flinput.f_DW1, 0)

    f_ShrReg = max(flinput.f_Shrub, 0)

    if f_WPRE > 0: #TODO maybe shold be 1e-9
        return min(max((((3.2484 + 0.4322 * f_WPRE + 0.6765 * f_ShrReg - 0.0276 * env_var.dfm*100 - 5.0796 / f_WPRE) - f_W) / f_ShrReg), 0),100)
    return 0

def Equation_16(flinput: FuelloadInput, env_var: PointDynamic):
    f_WPRE = flinput.f_Lit + flinput.f_Duff + flinput.f_DW10 + flinput.f_DW1
    if f_WPRE == 0:
        return 0
    f_W = 3.4958 + (.3833 * f_WPRE) - (.0237 * env_var.dfm*100) - (5.6075 / f_WPRE)
    return f_W


# In[44]:


# Name: Calc_Herb
# Desc: Calculate Amount of Herbacious Reduction in tons per acre
# Note-1: New Herb consumed, this new way treats Southeast differently
# originaly all regions would consume 100 percent

def Calc_Herb(flinput: FuelloadInput, hsfbdcon: HSFBDCon):
    #TODO make dictionary
    if flinput.covergroup == e_Covergroup.PinFlaWoo:  # Pine Flatwoods
        hsfbdcon.i_HerPerEqu = 223

    elif flinput.region == e_Region.SouthEast:  # Using casefold for case-insensitive comparison
        hsfbdcon.i_HerPerEqu = 222

    elif flinput.covergroup == e_Covergroup.GrassGroup and flinput.season == e_Season.Spring:
        hsfbdcon.i_HerPerEqu = 221

    else:
        hsfbdcon.i_HerPerEqu = 22
        
    #TODO seperate into 2 funcs
    herb_consumed = max(Herb_Equ(flinput, hsfbdcon), 0)

    if herb_consumed > flinput.f_Herb:
        herb_consumed = flinput.f_Herb  # Don't make consumed more than we start with

    if flinput.f_Herb != 0:
        hsfbdcon.f_HerPost = flinput.f_Herb - herb_consumed  # Post Amount
        hsfbdcon.f_HerPer = (herb_consumed / flinput.f_Herb) * 100  # Percentage
    else:
        herb_consumed = hsfbdcon.f_HerPost = hsfbdcon.f_HerPer = 0
    hsfbdcon.f_HerCon = herb_consumed

    return hsfbdcon.i_HerPerEqu

herb_equation_dict = { 
    #equ_num:  factor,
    223 : 0.9944,
    221 : 0.9,
    22 : 1
    
}

def Herb_Equ(flinput: FuelloadInput, hsfbdcon: HSFBDCon):
    if hsfbdcon.i_HerPerEqu == 222:
        return Herb_Eq222(flinput)

    for herb_equ in herb_equation_dict:
        if hsfbdcon.i_HerPerEqu == herb_equ:
            return flinput.f_Herb * herb_equation_dict[herb_equ]
        else:
            logging.warning("No herb equation")
    


# Herb_Eq222
def Herb_Eq222(flinput: FuelloadInput):
    return -0.059 + (0.004 * flinput.f_Lit) + (0.917 * flinput.f_Herb)


# In[10]:


## Herb_Eq221
#def Herb_Eq221(flinput: FuelloadInput):
#    f = flinput.f_Herb * 0.9
#    return f
#
#
## In[11]:
#
#
## Herb_Eq22
#def Herb_Eq22(flinput: FuelloadInput):
#    return flinput.f_Herb  # /* 100 percent */


# In[14]:


# Name: LitterSouthEast
# It's Burnup's job to do litter so this function will get called
# to short circut Burnup.
#def LitterSouthEast(flinput: FuelloadInput):
#    return flinput.f_Litter * 0.8


# In[15]:


# Name: Calc_CrownBranch
# Desc: Calculate Amount of Crown Branch
# Everything gets reduced by 50 percent equation 38
# Note-1: According to the Fofem Manual Equation 38, 50 percent gets
# burned, but as per request E.R. 1/6/00 we now use % Crown Wnd
# and apply that to calculation.
# For example if user enters 10 in % Crown Burn Wnd then we
# take 10 percent of 50 percent and do reset of calculation.
def Calc_CrownBranch(flinput: FuelloadInput, hsfbdcon: HSFBDCon, env_var: PointDynamic):
    #TODO why return equation number? maybe needs to be 2 funcs
    f = env_var.f_Pc_CroBrn / 100  # % Crown Burn from Wnd

    crownbr_consumed = flinput.f_CroBra * 0.50 * f  # Note-1

    if flinput.f_CroBra != 0: #TODO make > 1e-09?
        hsfbdcon.f_BraPost = flinput.f_CroBra - crownbr_consumed  # Post Amount
        hsfbdcon.f_BraPer = (crownbr_consumed / flinput.f_CroBra) * 100  # percent
    else:
        crownbr_consumed = hsfbdcon.f_BraPost = hsfbdcon.f_BraPer = 0
    hsfbdcon.f_BraCon = crownbr_consumed
    
    return 38 #equation number always 38


# Name: Calc_CrownFoliage
# Desc: Calculate Amount of Crown Foliage Consumed, Consumed amount is
# simply calculated from percent send in
def Calc_CrownFoliage(flinput: FuelloadInput, hsfbdcon: HSFBDCon, env_var: PointDynamic):
    #TODO why return equation number? maybe needs to be 2 funcs
    if flinput.f_CroFol == 0:  # No Crn Folag to start with
        hsfbdcon.f_FolCon = 0  # so none consumed
        hsfbdcon.f_FolPer = 0
        
    else:
        f = env_var.f_Pc_CroBrn / 100  # % Crown Burn that will burn
        hsfbdcon.f_FolCon = flinput.f_CroFol * f  # amount consumed
        hsfbdcon.f_FolPost = flinput.f_CroFol - hsfbdcon.f_FolCon  # Post Amount
        hsfbdcon.f_FolPer = env_var.f_Pc_CroBrn  # percent
        
    return 37  # Equ 37 for all


# In[17]:


# Pine Flatwoods Equations
# Name: PFW_Shrub_Eq236
# Desc: Pine Flatwoods - southeast
# Shrub consumed
# This function works in megagrams per hectare
# but caller will send in load as tons per acre
# In: LS....shrub load - tons per acre
# Ret: consumed amount - tons per acre


def PFW_Shrub_Eq236(flinput: FuelloadInput):

    ls = Ton_To_Mega(flinput.f_Shrub)  # Tons per acre --> megagrams per hectare
    if flinput.season == e_Season.Summer or flinput.season == e_Season.Spring:
        season = 1.0
    else:
        season = 0

    load = math.log(ls)
    Cs = math.exp(-0.1889 + (0.9049 * load) + (0.0676 * season))

    f = Mega_To_Ton(Cs)  # Convert back to Tons per acre

    if f > flinput.f_Shrub:  # Might happen on small loads
        f = flinput.f_Shrub

    return f


# In[18]:


# Name: PFW_Litter_Eq997
# Desc: Pine Flatwoods - southeast
# I tested this against DL's spreadsheet
# NOTE: see comments in PFW_Shrub_Eq236()
# In: load....litter load (tons per acre)
# moist....moisture percent 0 -> 100 (gravimetric)
def PFW_Litter_Eq997(load, moist):

    Load = Ton_To_Mega(load)  # Megagrams per hectare

    g = 0.2871 + (0.914 * math.sqrt(Load)) - (0.0101 * moist)  # Mine

    f = math.pow(g, 2.0)

    g = Mega_To_Ton(f)  # Convert back to Tons per acre

    if g > load:  # Might consume slightly more than load
        g = load  # So, don't let it

    return g


# In[19]:


# Name: PFW_Herb_Eq223
# Desc: Pine Flatwoods Herb consumption
# this operates in metric - but we don't need to
# do any coversion because it just a fixed percent
# amount that gets consumed
# Ch = Lh * 0.9944
# Ch = herb load consumed
# Lh = prefire herb loading
# In:    Lh....pre herb load (tons per acre)
#               See note above
# Out:  ai_EqNum...equation number
# Ret: consumed load - tons per acre


#def PFW_Herb_Eq223(flinput: FuelloadInput):
#    return flinput.f_Herb * 0.9944
    


