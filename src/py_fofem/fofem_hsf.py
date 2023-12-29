# In[1]:
import math

from . import fofem_duff as fd
from .fofem_datatypes import (
    FuelloadInput,
    e_Covergroup,
    e_Season,
    e_Region,
    DuffCon,
    ConOutput,
    SimParams,
    HSFBCon,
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


def HSF_Mngr(
    flinput: FuelloadInput, duff: DuffCon, Con: ConOutput, params: SimParams, hsf: HSFBCon, LS, Lh
):
    # DUF_Init(s_Duf)

    # Duff
    Con.f_DufPre = flinput.f_Duff
    fd.duff_manager(duff, flinput, params)

    Con.i_DufEqu = fd.calc_duff_consumed(duff, flinput)

    # Duff Depth
    Con.f_DufDepPre = flinput.f_DuffDepth
    # Con.f_DufDepPos, Con.f_DufDepPer = DUF_GetDepRed(a_CI, s_Duf)
    Con.f_DufDepCon = duff.f_Red
    # Con.i_DufDepEqu = duff.i_RedEqu
    Con.f_MSEPer = Con.f_MSEPer
    Con.i_MSEEqu = Con.i_MSEEqu

    # Herb
    Con.f_HerPre = flinput.f_Herb
    Con.i_HerEqu = Calc_Herb(flinput, hsf, Lh)

    # Shrub
    Con.f_ShrPre = flinput.f_Shrub
    Con.i_ShrEqu = Calc_Shrub(flinput, params, hsf, LS)

    # Foliage
    Con.f_FolPre = flinput.f_CroFol
    Con.i_FolEqu = Calc_CrownFoliage(flinput, hsf)

    # Branch
    Con.f_BraPre = flinput.f_CroBra
    Con.i_BraEqu = Calc_CrownBranch(flinput, hsf)


# In[4]:


# Name: Calc_Shrub
# Desc: Calculate Amount of Shrub Reduction in tons per acre
# Note-1: See notes in the called function
# In: a_CI.....Consume Input struct
# Out: af.......Amount of Shrub Reduction in tons per acre
# Ret: shrub reduction equation used to make calculation
def Calc_Shrub(flinput: FuelloadInput, params: SimParams, hsf: HSFBCon, LS):
    if flinput.covergroup == e_Covergroup.SageBrush:
        if flinput.season == e_Season.Fall:
            hsf.i_ShrPerEqu = 233
        else:
            hsf.i_ShrPerEqu = 232
    elif flinput.covergroup == e_Covergroup.PinFlaWoo:
        hsf.i_ShrPerEqu = 236
    elif flinput.covergroup == e_Covergroup.ShrubGroup:
        hsf.i_ShrPerEqu = 231
    elif flinput.region == e_Region.SouthEast:
        if flinput.covergroup == e_Covergroup.Pocosin:
            if flinput.season == e_Season.Spring or flinput.season == e_Season.Winter:
                hsf.i_ShrPerEqu = 233
            else:
                hsf.i_ShrPerEqu = 235
        else:
            hsf.i_ShrPerEqu = 234
    else:
        hsf.i_ShrPerEqu = 23
    shrub_consumed = Shrub_Equ(flinput, hsf, params, LS)
    # If doing Batch with User specified Equation # and there is a non-missing  */
    # equations number to use, if not keep the value done above, we previously  */
    # checked for invalid eq # */
    # if not a_CI.cr_BatchEqu.lower() == "yes":
    # if a_CI.i_EqShrub > 0:
    # shrub_consumed = Shrub_Equ(a_CI, a_CI.i_EqShrub)
    # i_Equ = a_CI.i_EqShrub

    if shrub_consumed > flinput.f_Shrub:
        shrub_consumed = flinput.f_Shrub  # Can't consume more than we started with
        return shrub_consumed
    if shrub_consumed < 0:
        shrub_consumed = 0  # Make sure it's not less than 0
        return shrub_consumed
    if flinput.f_Shrub != 0:
        shrub_post = flinput.f_Shrub - shrub_consumed  # Post Amount
        hsf.f_ShrPer = (shrub_consumed / flinput.f_Shrub) * 100  # Percentage
        return hsf.f_ShrPer
    else:
        shrub_consumed = shrub_post = hsf.f_ShrPer = 0

    return hsf.f_ShrPer  # Equation used


# In[5]:


# Shrub_Equ
# In: a_FUL.....Fuel Loading Struct, this has tons per acre, moiture etc.
# i_Equ....equation to use
# Ret: amount of shrub reduction
def Shrub_Equ(flinput: FuelloadInput, hsf: HSFBCon, params: SimParams, LS):
    if hsf.i_ShrPerEqu == 23:
        return flinput.f_Shrub * 0.60
    if hsf.i_ShrPerEqu == 231:
        return flinput.f_Shrub * 0.80
    if hsf.i_ShrPerEqu == 232:
        return flinput.f_Shrub * 0.50
    if hsf.i_ShrPerEqu == 233:
        return flinput.f_Shrub * 0.90
    if hsf.i_ShrPerEqu == 235:
        return flinput.f_Shrub * 0.80

    if hsf.i_ShrPerEqu == 234:
        f_Percent = Equ_234_Per(flinput, params)
        return flinput.f_Shrub * f_Percent

    if hsf.i_ShrPerEqu == 236:  # Pine Flatwoods
        f = PFW_Shrub_Eq236(flinput, LS)
        return f


# In[6]:


# Equation 234:
# Used to predict percent shrub consumption for non-pocosin group in the southeast region.
# Percent consumption = (((3.2484 + (0.4322 * preburn litter and duff loading) + (0.6765 * preburn
# shrub and regeneration loading) – (0.0276* duff moisture) – (5.0796 / preburn litter and duff loading))
# – litter and duff consumption) / preburn shrub and regeneration loading) * 100%.
# Sources: Hough, W.A. 1968. Fuel consumption and fire behavior of hazard reduction burns. USDA
# Forest Service Res. Pap. SE-36. Hough, W.A. 1978. Estimating available fuel weight consumed by
# prescribed fires in the south. USDA Forest Service Res. Pap. SE-187.


def Equ_234_Per(flinput: FuelloadInput, params: SimParams):
    f_W = Equation_16(flinput, params)
    if f_W == 0:
        return 0

    f_WPRE = flinput.f_Lit + flinput.f_Duff + flinput.f_DW10 + flinput.f_DW1
    if f_WPRE == 0:
        return 0

    f_ShrReg = flinput.f_Shrub
    if f_ShrReg == 0:
        return 0

    f = (
        (3.2484 + 0.4322 * f_WPRE + 0.6765 * f_ShrReg - 0.0276 * params.f_DFM - 5.0796 / f_WPRE) - f_W
    ) / f_ShrReg

    if f < 0:
        f = 0
    if f > 100:
        f = 100
    return f


# In[7]:


# Equation 16:
# Used for predicting duff consumption (%DR) in the Southeast except in pocosin cover groups.
# PreDL110=litter load+duff load+1-hr load+10-hr load, EDM=entire duff moisture, PreL110=preburn
# litter load+1-hr+10-hr, DuLittCons=load of litter+duff consumed
# DuLittCons = 3.4958 + (0.3833 PreDL110) – (0.0237 EDM) – (5.6075/PreDL110)
# If DuLittCons <= PreL110 then %DR = 0
# If DuLittCons > PreL110 then %DR = ((DuLittCons – PreL110) / (PreDL110 – PreL110)) * 100%
# Source: Hough, W.A. 1978. Estimating available fuel weight consumed by prescribed fires in the south.
# USDA Forest Service Res. Pap. SE-187


def Equation_16(flinput: FuelloadInput, params: SimParams):
    f_WPRE = flinput.f_Lit + flinput.f_Duff + flinput.f_DW10 + flinput.f_DW1
    if f_WPRE == 0:
        return 0

    f_W = 3.4958 + (0.3833 * f_WPRE) - (0.0237 * params.f_DFM) - (5.6075 / f_WPRE)
    return f_W


# In[44]:


# Name: Calc_Herb
# Desc: Calculate Amount of Herbacious Reduction in tons per acre
# Note-1: New Herb consumed, this new way treats Southeast differently
# originaly all regions would consume 100 percent
def Calc_Herb(flinput: FuelloadInput, hsf: HSFBCon, Lh):
    if flinput.covergroup == e_Covergroup.PinFlaWoo:  # Pine Flatwoods
        hsf.i_HerPerEqu = 223

    elif flinput.region == e_Region.SouthEast:  # Using casefold for case-insensitive comparison
        hsf.i_HerPerEqu = 222

    elif flinput.covergroup == e_Covergroup.GrassGroup and flinput.season == e_Season.Spring:
        hsf.i_HerPerEqu = 221

    else:
        hsf.i_HerPerEqu = 22

    herb_consumed = Herb_Equ(flinput, hsf, Lh)

    if herb_consumed > flinput.f_Herb:
        herb_consumed = flinput.f_Herb  # Don't make consumed more than we start with

    if herb_consumed < 0:
        herb_consumed = 0

    if flinput.f_Herb != 0:
        herb_post = flinput.f_Herb - herb_consumed  # Post Amount
        hsf.f_HerPer = (herb_consumed / flinput.f_Herb) * 100  # Percentage
    else:
        herb_consumed = herb_post = hsf.f_HerPer = 0

    return hsf.f_HerPer


def Herb_Equ(flinput: FuelloadInput, hsf: HSFBCon, Lh):
    if hsf.i_HerPerEqu == 223:
        return PFW_Herb_Eq223(flinput, Lh)
    if hsf.i_HerPerEqu == 222:
        return Herb_Eq222(flinput)
    if hsf.i_HerPerEqu == 221:
        return Herb_Eq221(flinput)
    if hsf.i_HerPerEqu == 22:
        return Herb_Eq22(flinput)


# In[9]:


# Herb_Eq222
def Herb_Eq222(flinput: FuelloadInput):
    f = -0.059 + (0.004 * flinput.f_Lit) + (0.917 * flinput.f_Herb)
    return f


# In[10]:


# Herb_Eq221
def Herb_Eq221(flinput: FuelloadInput):
    f = flinput.f_Herb * 0.9
    return f


# In[11]:


# Herb_Eq22
def Herb_Eq22(flinput: FuelloadInput):
    return flinput.f_Herb  # /* 100 percent */


# In[14]:


# Name: LitterSouthEast
# It's Burnup's job to do litter so this function will get called
# to short circut Burnup.
def LitterSouthEast(flinput: FuelloadInput):
    return flinput.f_Litter * 0.8


# In[15]:


# Name: Calc_CrownBranch
# Desc: Calculate Amount of Crown Branch
# Everything gets reduced by 50 percent equation 38
# Note-1: According to the Fofem Manual Equation 38, 50 percent gets
# burned, but as per request E.R. 1/6/00 we now use % Crown Wnd
# and apply that to calculation.
# For example if user enters 10 in % Crown Burn Wnd then we
# take 10 percent of 50 percent and do reset of calculation.
def Calc_CrownBranch(flinput: FuelloadInput, hsf: HSFBCon):
    f = flinput.f_Pc_CroBrn / 100  # % Crown Burn from Wnd

    crownbr_consumed = flinput.f_CroBra * 0.50 * f  # Note-1

    if flinput.f_CroBra != 0:
        crownbr_post = flinput.f_CroBra - crownbr_consumed  # Post Amount
        hsf.f_BraPer = (crownbr_consumed / flinput.f_CroBra) * 100  # percent
    else:
        crownbr_consumed = crownbr_post = hsf.f_BraPer = 0

    return hsf.f_BraPer


# In[16]:


# Name: Calc_CrownFoliage
# Desc: Calculate Amount of Crown Foliage Consumed, Consumed amount is
# simply calculated from percent send in
def Calc_CrownFoliage(flinput: FuelloadInput, hsf: HSFBCon):
    if flinput.f_CroFol == 0:  # No Crn Folag to start with
        crownfo_consumed = 0  # so none consumed
        hsf.f_FolPer = 0
        crownfo_post = 0
        return hsf.f_FolPer  # Equ 37 for all
    else:
        f = flinput.f_Pc_CroBrn / 100  # % Crown Burn that will burn
        crownfo_consumed = flinput.f_CroFol * f  # amount consumed
        crownfo_post = flinput.f_CroFol - crownfo_consumed  # Post Amount
        hsf.f_FolPer = flinput.f_Pc_CroBrn  # percent

    return hsf.f_FolPer  # Equ 37 for all


# In[17]:


# Pine Flatwoods Equations
# Name: PFW_Shrub_Eq236
# Desc: Pine Flatwoods - southeast
# Shrub consumed
# This function works in megagrams per hectare
# but caller will send in load as tons per acre
# In: LS....shrub load - tons per acre
# Ret: consumed amount - tons per acre


def PFW_Shrub_Eq236(flinput: FuelloadInput, LS):

    Ls = Ton_To_Mega(LS)  # Tons per acre --> megagrams per hectare
    if flinput.season == e_Season.Summer or flinput.season == e_Season.Spring:
        season = 1.0
    else:
        season = 0

    load = math.log(Ls)
    Cs = math.exp(-0.1889 + (0.9049 * load) + (0.0676 * season))

    f = Mega_To_Ton(Cs)  # Convert back to Tons per acre

    if f > LS:  # Might happen on small loads
        f = LS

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


def PFW_Herb_Eq223(flinput: FuelloadInput, Lh):
    Ch = Lh * 0.9944
    return Ch


# In[20]:


# To convert tons per acre --> megagrams per hectare
# and back. The conversion factor was taken from DL's
# email document - see notes in PFW_Shrub_Eq236


def Ton_To_Mega(T):
    mega = T / 0.446
    return mega


def Mega_To_Ton(M):
    ton = M * 0.446
    return ton
