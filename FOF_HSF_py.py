#!/usr/bin/env python
# coding: utf-8

# In[1]:


import os
import numpy as np
import math 
import pandas as pd
from copy import deepcopy
from fofem_duff import*


# In[2]:


#From fof_hsf.cpp, HSF Herb,Shrub,Foliage Consumerd Manager - this is everything burnup doesn't do 
#Does Foilage Crown and Branch and The Mineral Soil Exposed


# In[3]:


#Name: HSF_Mngr
#Desc: Consumed Manager this does
#Duff, Duff Depth, Mineral Soil Exposer, Herb, Shrub, Foliage, Branch
#In: a_CI.....See the notes at the top of this file
#Out: a_CO.....Output values

def HSF_Mngr(a_CI, a_CO, cr_ErrMes):
    s_Duf = DUF()

    cr_ErrMes = ""
    DUF_Init(s_Duf)

    if not HSF_Check(a_CI, cr_ErrMes):
        return 0

    # Duff
    a_CO.f_DufPre = a_CI.f_Duff
    DUF_Mngr(a_CI, s_Duf)

    if s_Duf.cr_ErrMess:
        cr_ErrMes = s_Duf.cr_ErrMess
        return 0

    a_CO.i_DufEqu, a_CO.f_DufCon, a_CO.f_DufPos, a_CO.f_DufPer = DUF_Calc(a_CI, s_Duf)

    # Duff Depth
    a_CO.f_DufDepPre = a_CI.f_DufDep
    a_CO.f_DufDepPos, a_CO.f_DufDepPer = DUF_GetDepRed(a_CI, s_Duf)
    a_CO.f_DufDepCon = s_Duf.f_Red
    a_CO.i_DufDepEqu = s_Duf.i_RedEqu
    a_CO.f_MSEPer = s_Duf.f_MSEPer
    a_CO.i_MSEEqu = s_Duf.i_MSEEqu


# In[4]:


#Name: Calc_Shrub
#Desc: Calculate Amount of Shrub Reduction in tons per acre
#Note-1: See notes in the called function
#In: a_CI.....Consume Input struct
#Out: af.......Amount of Shrub Reduction in tons per acre
#Ret: shrub reduction equation used to make calculation
def Calc_Shrub(a_CI):
    if CI_isSageBrush(a_CI):
        if CI_isFall(a_CI):
            i_Equ = 233
        else:
            i_Equ = 232
    elif CI_isPinFlaWoo(a_CI):
        i_Equ = 236
    elif CI_isShrubGroup(a_CI):
        i_Equ = 231
    elif CI_isSouthEast(a_CI):
        if CI_isPocosin(a_CI):
            if CI_isSpring(a_CI) or CI_isWinter(a_CI):
                i_Equ = 233
            else:
                i_Equ = 235
        else:
            i_Equ = 234
    else:
        i_Equ = 23
    af_Con = Shrub_Equ(a_CI, i_Equ)
#If doing Batch with User specified Equation # and there is a non-missing  */
#equations number to use, if not keep the value done above, we previously  */
#checked for invalid eq # */   
def process_equation(a_CI, af_Con, af_Post, af_Percent, i_Equ):
    if not a_CI.cr_BatchEqu.lower() == "yes":
        if a_CI.i_EqShrub > 0:
            af_Con = Shrub_Equ(a_CI, a_CI.i_EqShrub)
            i_Equ = a_CI.i_EqShrub

    if af_Con > a_CI.f_Shrub:
        af_Con = a_CI.f_Shrub  # Can't consume more than we started with

    if af_Con < 0:
        af_Con = 0  # Make sure it's not less than 0

    if a_CI.f_Shrub != 0:
        af_Post = a_CI.f_Shrub - af_Con  # Post Amount
        af_Percent = (af_Con / a_CI.f_Shrub) * 100  # Percentage
    else:
        af_Con = af_Post = af_Percent = 0

    return i_Equ, af_Post, af_Percent  # Equation used


# In[5]:


#Shrub_Equ
#In: a_FUL.....Fuel Loading Struct, this has tons per acre, moiture etc.
#i_Equ....equation to use
#Ret: amount of shrub reduction
def Shrub_Equ(a_CI, i_Equ):
    if i_Equ == 23:
        return a_CI.f_Shrub * 0.60
    if i_Equ == 231:
        return a_CI.f_Shrub * 0.80
    if i_Equ == 232:
        return a_CI.f_Shrub * 0.50
    if i_Equ == 233:
        return a_CI.f_Shrub * 0.90
    if i_Equ == 235:
        return a_CI.f_Shrub * 0.80

    if i_Equ == 234:
        f_Percent = Equ_234_Per(a_CI)
        return a_CI.f_Shrub * f_Percent

    if i_Equ == 236:  # Pine Flatwoods
        f = PFW_Shrub_Eq236(a_CI.f_Shrub, a_CI)
        return f

    cr = f"ERROR - Shrub_Equ - Shrub Equation {i_Equ} Not Implemented"
    LEM_Put("Shrub_Equ()", cr)
    return -1

    


# In[6]:


#Equation 234:
#Used to predict percent shrub consumption for non-pocosin group in the southeast region.
#Percent consumption = (((3.2484 + (0.4322 * preburn litter and duff loading) + (0.6765 * preburn
#shrub and regeneration loading) – (0.0276* duff moisture) – (5.0796 / preburn litter and duff loading))
#– litter and duff consumption) / preburn shrub and regeneration loading) * 100%.
#Sources: Hough, W.A. 1968. Fuel consumption and fire behavior of hazard reduction burns. USDA
#Forest Service Res. Pap. SE-36. Hough, W.A. 1978. Estimating available fuel weight consumed by
#prescribed fires in the south. USDA Forest Service Res. Pap. SE-187.

def Equ_234_Per(a_CI):
    f_W = Equation_16(a_CI)  
    if f_W == 0:
        return 0

    f_WPRE = a_CI.f_Lit + a_CI.f_Duff + a_CI.f_DW10 + a_CI.f_DW1
    if f_WPRE == 0:
        return 0

    f_ShrReg = a_CI.f_Shrub
    if f_ShrReg == 0:
        return 0
    
    f = (((3.2484 + 0.4322 * f_WPRE + 0.6765 * f_ShrReg - 0.0276 * a_CI.f_MoistDuff - 5.0796 / f_WPRE) - f_W) / f_ShrReg)

    if f < 0:
        f = 0
    if f > 100:
        f = 100
    return f


# In[7]:


#Equation 16:
#Used for predicting duff consumption (%DR) in the Southeast except in pocosin cover groups.
#PreDL110=litter load+duff load+1-hr load+10-hr load, EDM=entire duff moisture, PreL110=preburn
#litter load+1-hr+10-hr, DuLittCons=load of litter+duff consumed
#DuLittCons = 3.4958 + (0.3833 PreDL110) – (0.0237 EDM) – (5.6075/PreDL110)
#If DuLittCons <= PreL110 then %DR = 0
#If DuLittCons > PreL110 then %DR = ((DuLittCons – PreL110) / (PreDL110 – PreL110)) * 100%
#Source: Hough, W.A. 1978. Estimating available fuel weight consumed by prescribed fires in the south.
#USDA Forest Service Res. Pap. SE-187

def Equation_16(a_CI):
    f_WPRE = a_CI.f_Lit + a_CI.f_Duff + a_CI.f_DW10 + a_CI.f_DW1
    if f_WPRE == 0:
        return 0
    
    f_W = 3.4958 + (.3833 * f_WPRE) - (0.237 * a_CI.f_MoistDuff) - (5.6075/f_WPRE)
    return f_W


# In[44]:


#Name: Calc_Herb
# Desc: Calculate Amount of Herbacious Reduction in tons per acre
# Note-1: New Herb consumed, this new way treats Southeast differently
# originaly all regions would consume 100 percent 
def Calc_Herb(a_CI):
    if CI_isPinFlaWoo(a_CI):  # Pine Flatwoods
        af_Con, i_Equ = PFW_Herb_Eq223(a_CI.f_Herb)
        
    elif a_CI["cr_Region"].casefold() == "southeast":  # Using casefold for case-insensitive comparison
        af_Con = Herb_Eq222(a_CI.f_Lit, a_CI.f_Herb, i_Equ)
        
    elif CI_isGrassGroup(a_CI) and CI_isSpring(a_CI):
        af_Con = Herb_Eq221(a_CI.f_Herb, i_Equ)
        
    else: 
        af_Con = Herb_Eq22(a_CI.f_Herb, i_Equ)
#/* If running Batch with User Specified Equation numbers */ 
#/* Note, af_Con and i_Equ will return as set above if there is no */
#/* user equation number set
def consume_equation(a_CI, af_Con, i_Equ, cr_ErrMes):
    # Check if it's a batch with user-specified equation numbers
    if not a_CI.cr_BatchEqu.lower() == "yes":
        BUE_Herb(a_CI, af_Con, i_Equ, cr_ErrMes)  # previous check for a bad equation number

def CON(a_CI, af_Con, af_Post, af_Percent):
    if af_Con > a_CI.f_Herb:
        af_Con = a_CI.f_Herb  # Don't make consumed more than we start with

    if af_Con < 0:
        af_Con = 0

    if a_CI.f_Herb != 0:
        af_Post = a_CI.f_Herb - af_Con  # Post Amount
        af_Percent = (af_Con / a_CI.f_Herb) * 100  # Percentage
    else:
        af_Con = af_Post = af_Percent = 0

    return i_Equ, af_Post, af_Percent


# In[9]:


#Herb_Eq222
def Herb_Eq222(f_Lit, f_Herb, ai_Equ):
    f = -0.059 + (0.004 * f_Lit) + (0.917 * f_Herb)
    ai_Equ = 222
    return f, ai_Equ


# In[10]:


#Herb_Eq221
def Herb_Eq221(f_Herb, ai_Equ):
    f = f_Herb * 0.9
    ai_Equ =221
    return f, ai_Equ


# In[11]:


#Herb_Eq22
def Herb_Eq22(f_Herb, ai_Equ):
    ai_Equ =22
    return f_Herb, ai_Equ #/* 100 percent */


# In[12]:


#Name: BUE_Herb
#Desc: Used for Batch user specifed equation numbers
#In: af_Con, ai_Equ ---> NOTE fill these in with the values you 
#want returned if there is 'missing/no' equation number 
def BUE_Herb(a_CI, af_Con, ai_Equ, cr_ErrMes):

    if a_CI.i_EqHerb <= 0:  # No Equation number specified
        return 1  # See Notes above

    if a_CI.i_EqHerb == 223:
        af_Con = PFW_Herb_Eq223(a_CI.f_Herb, ai_Equ)
    elif a_CI.i_EqHerb == 22:
        af_Con = Herb_Eq22(a_CI.f_Herb, ai_Equ)
    elif a_CI.i_EqHerb == 221:
        af_Con = Herb_Eq221(a_CI.f_Herb, ai_Equ)
    elif a_CI.i_EqHerb == 222:
        af_Con = Herb_Eq222(a_CI.f_Lit, a_CI.f_Herb, ai_Equ)
    else:
        cr_ErrMes = "Invalid Herbaceous equations number: {}\n".format(a_CI.i_EqHerb)
        cr_ErrMes += "    Valid Numbers: 22, 221, 222, 223"
        return 0

    return 1, af_Con


# In[13]:


#Name: HerbConsumed
#New Herb consumed, this new way treats Southeast differently
#originaly all regions would consume 100 percent 
#DL sent to me in an email approx Nov 2014, implemented
#Jan 2015
def HerbConsumed(a_CI, ai_Eq):
    ai_Eq = 22
    if a_CI.cr_Region != "SOUTHEAST":
        return a_CI.f_Herb
    
    f = -0.059 + (0.004 * a_CI.f_Lit) + (0.917 * a_CI.f_Herb)
    
    if f < 0:
        f = 0
    return f, ai_Eq


# In[14]:


#Name: LitterSouthEast
#It's Burnup's job to do litter so this function will get called
#to short circut Burnup. 
def LitterSouthEast(f_Litter, ai_Equ):
    ai_Equ = 998;
    return f_Litter * 0.8, ai_Equ


# In[15]:


#Name: Calc_CrownBranch
#Desc: Calculate Amount of Crown Branch
#Everything gets reduced by 50 percent equation 38
#Note-1: According to the Fofem Manual Equation 38, 50 percent gets
#burned, but as per request E.R. 1/6/00 we now use % Crown Wnd
#and apply that to calculation.
#For example if user enters 10 in % Crown Burn Wnd then we
#take 10 percent of 50 percent and do reset of calculation.
def Calc_CrownBranch(a_CI, af_Con, af_Post, af_Percent):
    f = a_CI.f_Pc_CroBrn / 100  # % Crown Burn from Wnd

    af_Con = a_CI.f_CroBra * 0.50 * f  # Note-1

    if a_CI.f_CroBra != 0:
        af_Post = a_CI.f_CroBra - af_Con  # Post Amount
        af_Percent = (af_Con / a_CI.f_CroBra) * 100  # percent
    else:
        af_Con = af_Post = af_Percent = 0

    return 38  # Equ 38 for all
    return af_Post, af_Percent

# In[16]:


#Name: Calc_CrownFoliage
#Desc: Calculate Amount of Crown Foliage Consumed, Consumed amount is
#simply calculated from percent send in
def Calc_CrownFoliage(a_CI, af_Con, af_Post, af_Percent):
    if a_CI.f_CroFol == 0:  # No Crn Folag to start with
        af_Con = 0  # so none consumed
        af_Percent = 0
        af_Post = 0
        return 37  # Equ 37 for all

    f = a_CI.f_Pc_CroBrn / 100  # % Crown Burn that will burn
    af_Con = a_CI.f_CroFol * f  # amount consumed
    af_Post = a_CI.f_CroFol - af_Con  # Post Amount
    af_Percent = a_CI.f_Pc_CroBrn  # percent

    return 37  # Equ 37 for all
    return af_Post, af_Percent

# In[17]:


#Pine Flatwoods Equations
#Name: PFW_Shrub_Eq236
#Desc: Pine Flatwoods - southeast 
#Shrub consumed 
#This function works in megagrams per hectare 
#but caller will send in load as tons per acre 
#In: LS....shrub load - tons per acre
#Ret: consumed amount - tons per acre

def PFW_Shrub_Eq236(LS, a_CI):
    
    Ls = Ton_To_Mega(LS)  # Tons per acre --> megagrams per hectare
    season = 0.0
    if CI_isSummer(a_CI):
        season = 1.0
    if CI_isSpring(a_CI):
        season = 1.0

    load = math.log(Ls)
    Cs = math.exp(-0.1889 + (0.9049 * load) + (0.0676 * season))

    f = Mega_To_Ton(Cs)  # Convert back to Tons per acre

    if f > LS:  # Might happen on small loads
        f = LS

    return f


# In[18]:


#Name: PFW_Litter_Eq997
#Desc: Pine Flatwoods - southeast
#I tested this against DL's spreadsheet 
#NOTE: see comments in PFW_Shrub_Eq236()
#In: load....litter load (tons per acre)
#moist....moisture percent 0 -> 100 (gravimetric)
def PFW_Litter_Eq997(load, moist, ai_EqNum):

    Load = Ton_To_Mega(load)  # Megagrams per hectare

    g = (0.2871 + (0.914 * math.sqrt(Load)) - (0.0101 * moist))  # Mine

    f = math.pow(g, 2.0)

    g = Mega_To_Ton(f)  # Convert back to Tons per acre

    if g > load:  # Might consume slightly more than load
        g = load  # So, don't let it

    ai_EqNum = 997

    return g, ai_EqNum


# In[19]:


#Name: PFW_Herb_Eq223
#Desc: Pine Flatwoods Herb consumption
#this operates in metric - but we don't need to
#do any coversion because it just a fixed percent
#amount that gets consumed 
#Ch = Lh * 0.9944
#Ch = herb load consumed
#Lh = prefire herb loading
#In:    Lh....pre herb load (tons per acre)
#               See note above
#Out:  ai_EqNum...equation number 
#Ret: consumed load - tons per acre

def PFW_Herb_Eq223(Lh, ai_EqNum):
    ai_EqNum = 223  # Set ai_EqNum to 223

    Ch = Lh * 0.9944

    return Ch, ai_EqNum


# In[20]:


#To convert tons per acre --> megagrams per hectare
#and back. The conversion factor was taken from DL's 
#email document - see notes in PFW_Shrub_Eq236

def Ton_To_Mega(T):
    mega = T / 0.446
    return mega

def Mega_To_Ton(M):
    ton = M * 0.446
    return ton


# In[21]:


class Conditions:
    def __init__(self, f_Lit=0.0, f_Duff=0.0, f_DW10=0.0, f_DW1=0.0, f_MoistDuff=0.0, f_Shrub=0.0, cr_Region=" ", f_Herb=0.0, cr_BatchEqu=" ", ai_Eq=0.0, af_Con=0.0, af_Post=0.0, af_Percent=0.0, i_EqHerb=0.0, ai_Equ=0.0, i_Equ=0.0, i_EqShrub=0.0,f_Litter=0.0,f_Pc_CroBrn=0.0, f_CroBra=0.0,f_CroFol=0.0):
        self.f_Lit = f_Lit
        self.f_Duff = f_Duff
        self.f_DW10 = f_DW10
        self.f_DW1 = f_DW1
        self.f_MoistDuff = f_MoistDuff
        self.f_Shrub = f_Shrub
        self.cr_Region = cr_Region
        self.f_Herb = f_Herb
        self.cr_BatchEqu = cr_BatchEqu
        self.ai_Eq = ai_Eq
        self.af_Con = af_Con
        self.af_Post = af_Post
        self.af_Percent = af_Percent
        self.i_EqHerb = i_EqHerb
        self.ai_Equ = ai_Equ
        self.i_Equ = i_Equ
        self.i_EqShrub = i_EqShrub
        self.f_Litter = f_Litter
        self.f_Pc_CroBrn = f_Pc_CroBrn
        self.f_CroBra = f_CroBra
        self.f_CroFol = f_CroFol


# In[22]:


## Calc_Shrub Test

def CI_isSageBrush(a_CI):
    return a_CI.get('CI_isSageBrush', False)

def CI_isFall(a_CI):
    return a_CI.get('CI_isFall', False)

def CI_isPinFlaWoo(a_CI):
    return a_CI.get('CI_isPinFlaWoo', False)

def CI_isShrubGroup(a_CI):
    return a_CI.get('CI_isShrubGroup', False)

def CI_isSouthEast(a_CI):
    return a_CI.get('CI_isSouthEast', False)

def CI_isPocosin(a_CI):
    return a_CI.get('CI_isPocosin', False)

def CI_isSpring(a_CI):
    return a_CI.get('CI_isSpring', False)

def CI_isWinter(a_CI):
    return a_CI.get('CI_isWinter', False)

def Shrub_Equ(a_CI, i_Equ):
    # Your implementation of Shrub_Equ function goes here
    # For testing purposes, you can just return the value of i_Equ
    return i_Equ
def Calc_Shrub(a_CI):
    if CI_isSageBrush(a_CI):
        if CI_isFall(a_CI):
            i_Equ = 233
        else:
            i_Equ = 232
    elif CI_isPinFlaWoo(a_CI):
        i_Equ = 236
    elif CI_isShrubGroup(a_CI):
        i_Equ = 231
    elif CI_isSouthEast(a_CI):
        if CI_isPocosin(a_CI):
            if CI_isSpring(a_CI) or CI_isWinter(a_CI):
                i_Equ = 233
            else:
                i_Equ = 235
        else:
            i_Equ = 234
    else:
        i_Equ = 23
    af_Con = Shrub_Equ(a_CI, i_Equ)
    return i_Equ, af_Con
# Test your function with sample data
#Test 1
sample_data = {
    "CI_isSageBrush": False,
    "CI_isFall": True,
    "CI_isPinFlaWoo": False,
    "CI_isShrubGroup": False,
    "CI_isSouthEast": False,
    "CI_isPocosin": False,
    "CI_isSpring": False,
    "CI_isWinter": False,
    "CI_isGrassGroup":False
}
#Test 2
sample_data2 = {
    "CI_isSageBrush": False,
    "CI_isFall": False,
    "CI_isPinFlaWoo": True,
    "CI_isShrubGroup": False,
    "CI_isSouthEast": False,
    "CI_isPocosin": False,
    "CI_isSpring": False,
    "CI_isWinter": False,
    "CI_isGrassGroup":False
}
#Test 3
sample_data3 = {
    "CI_isSageBrush": False,
    "CI_isFall": False,
    "CI_isPinFlaWoo": False,
    "CI_isShrubGroup": False,
    "CI_isSouthEast": True,
    "CI_isPocosin": False,
    "CI_isSpring": False,
    "CI_isWinter": False,
    "CI_isGrassGroup":False
}
#Test 4
sample_data4 = {
    "CI_isSageBrush": False,
    "CI_isFall": False,
    "CI_isPinFlaWoo": False,
    "CI_isShrubGroup": False,
    "CI_isSouthEast": True,
    "CI_isPocosin": True,
    "CI_isSpring": False,
    "CI_isWinter": False,
    "CI_isGrassGroup":False
}
result = Calc_Shrub(sample_data)
result2 = Calc_Shrub(sample_data2)
result3 = Calc_Shrub(sample_data3)
result4 = Calc_Shrub(sample_data4)
print("i_Equ value:", result)
print("i_Equ value2:", result2)
print("i_Equ value3:", result3)
print("i_Equ value4:", result4)


# In[23]:


##Shrub_Equ Test
def Shrub_Equ(a_CI, i_Equ):
    if i_Equ == 23:
        return a_CI.f_Shrub * 0.60
    if i_Equ == 231:
        return a_CI.f_Shrub * 0.80
    if i_Equ == 232:
        return a_CI.f_Shrub * 0.50
    if i_Equ == 233:
        return a_CI.f_Shrub * 0.90
    if i_Equ == 235:
        return a_CI.f_Shrub * 0.80

    if i_Equ == 234:
        f_Percent = Equ_234_Per(a_CI)
        return a_CI.f_Shrub * f_Percent

    if i_Equ == 236:  # Pine Flatwoods
        f = PFW_Shrub_Eq236(a_CI.f_Shrub, a_CI)
        return f

    cr = f"ERROR - Shrub_Equ - Shrub Equation {i_Equ} Not Implemented"
    LEM_Put("Shrub_Equ()", cr)
    return -1
##Shrub_Equ Test
#Test 1
test_ShrubEqu1 = Conditions(f_Shrub=0.80)
result = Shrub_Equ(test_ShrubEqu1, 23)
print("Result_ShrubEq1:",result)
#Test 2
test_ShrubEqu2 = Conditions(f_Shrub=0.30)
result = Shrub_Equ(test_ShrubEqu2, 231)
print("Result_ShrubEq2:",result)
#Test 3
test_ShrubEqu3 = Conditions(f_Shrub=1.0)
result = Shrub_Equ(test_ShrubEqu3, 233)
print("Result_ShrubEq3:",result)


# In[24]:


#Equation_234 Test
#Test 1
test_Eq234 = Conditions(f_Lit=0.9, f_Duff=0.8, f_DW10=0.45, f_DW1=0.75, f_MoistDuff=0.65, f_Shrub=0.8)
result = Equ_234_Per(test_Eq234)
print("Result_Eq234:", result)
#Test 2
test_Eq2342 = Conditions(f_Lit=0.7, f_Duff=0.7, f_DW10=0.90, f_DW1=0.8, f_MoistDuff=0.6, f_Shrub=0.5)
result = Equ_234_Per(test_Eq2342)
print("Result_Eq234_2:", result)

#Equation_16 Test
#Test 1
test_Eq16 = Conditions(f_Lit=0.7, f_Duff=0.9, f_DW10=0.8, f_DW1=0.9, f_MoistDuff=0.77)
result = Equation_16(test_Eq16)
print("Result_Eq16:", result)
#Test 2
test_Eq162 = Conditions(f_Lit=0.5, f_Duff=0.6, f_DW10=0.75, f_DW1=0.8, f_MoistDuff=0.9)
result = Equation_16(test_Eq162)
print("Result_Eq16_2:", result)


# In[25]:


#Herb_Eq222 Test
#Test 1
test_Eq222 = Herb_Eq222(0.88, 0.9, 2.0)
print("Result_Eq222:",test_Eq222)
#Test 2
test_Eq222_2 = Herb_Eq222(0.77, 0.8, 2.0)
print("Result_Eq222_2:",test_Eq222_2)

#Herb_Eq221 Test
#Test1
test_Eq221 = Herb_Eq221(0.7, 222.0)
print("Result_Eq221:",test_Eq221)
#Test 2
test_Eq221_2 = Herb_Eq221(0.9, 222.0)
print("Result_Eq221_2:",test_Eq221_2)

#Herb_Eq22 Test
#Test 1
test_Eq22 = Herb_Eq22(0.65, 2.0)
print("Result_Eq22:",test_Eq22)
#Test 2
test_Eq22_2 = Herb_Eq22(0.8, 2.0)
print("Result_Eq22_2:",test_Eq22_2)


# In[26]:


#Herb_Consumed Test
#Test 1
input_HerbConsumed = Conditions(cr_Region="SOUTHEAST", f_Herb=0.5)
test_HerbConsumed = HerbConsumed(input_HerbConsumed, ai_Eq=22)
print("Result_HerbConsumed:",test_HerbConsumed)
#Test 2
input_HerbConsumed2 = Conditions(cr_Region="SOUTHEAST", f_Herb=0.8)
test_HerbConsumed = HerbConsumed(input_HerbConsumed2, ai_Eq=22)
print("Result_HerbConsumed2:",test_HerbConsumed)

#LitterSouthEast Test
#Test 1
test_LitterSouthEast = LitterSouthEast(0.7, ai_Equ=998)
print("Result_LitterSouthEast:",test_LitterSouthEast)
#Test 2
test_LitterSouthEast2 = LitterSouthEast(0.9, ai_Equ=998)
print("Result_LitterSouthEast2:",test_LitterSouthEast2)


# In[27]:


#Calc_CrownBranch Test
#Test 1
test_CalcCrownBranch = Conditions(f_Pc_CroBrn=0.8,f_CroBra=0.7)
af_Con, af_Post, af_Percent = 0, 0, 0
result = Calc_CrownBranch(test_CalcCrownBranch, af_Con, af_Post, af_Percent)
print("Result_CalcCrownBranch:", result)
#Test 2
test_CalcCrownBranch2 = Conditions(f_Pc_CroBrn=0.45,f_CroBra=0.8)
af_Con, af_Post, af_Percent = 0, 0, 0
result = Calc_CrownBranch(test_CalcCrownBranch2, af_Con, af_Post, af_Percent)
print("Result_CalcCrownBranch2:", result)


# In[28]:


#Calc_CrownFoliage
#Test 1
test_CalcCrownFoliage = Conditions(f_Pc_CroBrn=0.6,f_CroBra=0.5,f_CroFol=0.8)
af_Con, af_Post, af_Percent = 0, 0, 0
result = Calc_CrownFoliage(test_CalcCrownFoliage, af_Con, af_Post, af_Percent)
print("Result_CalcCrownFoliage:", result)
#Test 2 
test_CalcCrownFoliage2 = Conditions(f_Pc_CroBrn=0.4,f_CroBra=0.7,f_CroFol=0.6)
af_Con, af_Post, af_Percent = 0, 0, 0
result = Calc_CrownFoliage(test_CalcCrownFoliage2, af_Con, af_Post, af_Percent)
print("Result_CalcCrownFoliage2:", result)


# In[29]:


#PFW_Shrub_Eq236 Test
#Test 1
def CI_isSpring(a_CI):
    return a_CI.get('CI_isSpring', False)
def CI_isSummer(a_CI):
    return a_CI.get('CI_isSummer', False)

LS = 60
a_CI = {
    "CI_isSpring" : False,
    "CI_isSummer" : True
}
result = PFW_Shrub_Eq236(LS, a_CI)
print("Result_PFWShrub236:",result)

#Test 2
def CI_isSpring(a_CI):
    return a_CI.get('CI_isSpring', False)
def CI_isSummer(a_CI):
    return a_CI.get('CI_isSummer', False)

LS = 80
a_CI = {
    "CI_isSpring" : True,
    "CI_isSummer" : False
}
result = PFW_Shrub_Eq236(LS, a_CI)
print("Result_PFWShrub236_2:",result)

#Test 3
def CI_isSpring(a_CI):
    return a_CI.get('CI_isSpring', False)
def CI_isSummer(a_CI):
    return a_CI.get('CI_isSummer', False)

LS = 80
a_CI = {
    "CI_isSpring" : False,
    "CI_isSummer" : False
}
result = PFW_Shrub_Eq236(LS, a_CI)
print("Result_PFWShrub236_3:",result)


# In[30]:


#PFW_Litter997 Test
#Test 1
result = PFW_Litter_Eq997(70, 10, 997)
print("Result_PFWLitter997:",result)
#Test 2
result = PFW_Litter_Eq997(100, 20, 997)
print("Result_PFWLitter997_2:",result)


# In[31]:


#PFW_Herb_Eq223 Test
#Test 1
result = PFW_Herb_Eq223(10, 223)
print("Result_PFW_Herb_Eq223:",result)
#Test 2
result = PFW_Herb_Eq223(40, 223)
print("Result_PFW_Herb_Eq223_2:",result)


# In[43]:


#Calc_Herb Test
def CI_isPinFlaWoo(a_CI):
    return a_CI.get('CI_isPinFlaWoo', False)
def CI_isGrassGroup(a_CI):
    return a_CI.get('CI_isGrassGroup', False)
def CI_isSpring(a_CI):
    return a_CI.get('CI_isSpring', False)

Sample_Data = {
    "CI_isPinFlaWoo" : True,
    "CI_isGrassGroup" : False,
    "CI_isSpring" : False,
    "cr_Region": "SOUTHEAST"
}
#f_Herb = SampleData(f_Herb=0.9)
#test_CalcHerb = SampleData(f_Lit=2.0, f_Herb=1.5, cr_Region="SOUTHEAST")
#test_Calc_Herb = a_CI(f_Lit=30,f_Herb=20,cr_Region="SOUTHEAST")
Calc_Herb(Sample_Data)


# In[ ]:





# In[ ]:




