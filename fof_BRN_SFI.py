# %%
import os
import numpy as np
import math 
import pandas as pd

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
def HSBI_Next(f_LWfi, af_Con, af_FI):
    global gf_Box
    if gf_Box <= 0:
        pass
    else:
        if gf_Box < e_MaxLoa15:
            f_Con = gf_Box
        else:
            f_Con = e_MaxLoa15
            gf_Box = gf_Box - f_Con

    f_FI = xBRN_Intensity(f_Con, 15.0)

    #  emulating the 'goto Put'
    def Put():
        fr_SFI[iX_SFI] = f_FI  # Herb Shrub fire intensity
        fr_SFI[iX_SFI] = f_LWfi
        iX_SFI += 1
        if iX_SFI > eC_SFI:
            iX_SFI = eC_SFI

        af_Con[0] = f_Con
        af_FI[0] = f_FI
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
def HSBI_FirstMinute(f_HS,f_LWfi,af_Con,af_FI):
    global eC_SFI, fr_SFI, fr_SFIhs, xBRN_Intensity, iX_SFI, e_MaxLoa60, e_MaxLoa15, gf_Box
    
    def FirInt():
        nonlocal A, B, C, D #nonlocal because of nested functions
        fr_SFIhs[0] = xBRN_Intensity(A, 15.0)
        fr_SFIhs[1] = xBRN_Intensity(B, 15.0)
        fr_SFIhs[2] = xBRN_Intensity(C, 15.0)
        fr_SFIhs[3] = xBRN_Intensity(D, 15.0)
        global iX_SFI
        iX_SFI = 4

        f_TotCon = A + B + C + D

        gf_Box = f_HS - f_TotCon
        if gf_Box < 0:
            gf_Box = 0
        # Fire intensity for entire load for 1 minute
        fi = xBRN_Intensity(f_TotCon, 60.0)

        af_Con[0] = f_TotCon
        af_FI[0] = fi
        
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
        
    eC_SFI = 10  # Assuming a value for eC_SFI, please replace it with the actual value

    fr_SFI = [-1.0] * (eC_SFI + 1)
    fr_SFIhs = [1.0] * (eC_SFI + 1)

    for i in range(eC_SFI + 1):  # Init fire intensity arrays
        fr_SFI[i] = -1.0
        fr_SFIhs[i] = 1.0
        
    x = e_MaxLoa60 / 2.0
    if f_HS < x:
        D = f_HS *  0.40
        C = f_HS *  0.30
        B = f_HS *  0.20
        A = f_HS * 0.10
        FirInt()
    else: 
        f = e_MaxLoa15
        D = f * 1.0
        C = f * 0.54
        B = f * 0.34
        g = D + C + B
        A = x - g   
    return 1

# %%
def xBRN_Intensity (f_Con, f_Seconds):
    a = 8000
    b = 2000
    c = 43560
    d = f_Seconds
    e = 11.35
    f = a * b / c / d * e
    f = f * f_Con
    return f

# %%
###TESTING
#Testing size of Soil Heating Fire Intensity Array(s)
print("fr_SFI Array Size:",np.shape(fr_SFI))
print("fr_SFIhs Array Size:",np.shape(fr_SFIhs))

# %%
#HSBI_Next Test 1: 1st else condition
def HSBI_Next(f_LWfi, af_Con, af_FI):
    global gf_Box
    e_MaxLoa15 = 15  # Assuming a value for e_MaxLoa15
    iX_SFI = 0  # Assuming initial value for iX_SFI
    eC_SFI = 10  # Assuming a value for eC_SFI

    gf_Box = 20  # Setting gf_Box greater than e_MaxLoa15 for testing

    if gf_Box <= 0:
        pass
    else:
        if gf_Box < e_MaxLoa15:
            f_Con = gf_Box
        else:
            f_Con = e_MaxLoa15
            gf_Box = gf_Box - f_Con

        f_FI = xBRN_Intensity(f_Con, 15.0)

        # Emulating the 'goto Put'
        def Put():
            global iX_SFI, gf_Box  
            fr_SFI[iX_SFI] = f_FI  # Herb Shrub fire intensity
            fr_SFI[iX_SFI] = f_LWfi
            iX_SFI += 1
            if iX_SFI > eC_SFI:
                iX_SFI = eC_SFI

            af_Con[0] = f_Con
            af_FI[0] = f_FI
            return 1

    return f_Con, f_FI, gf_Box  # Return values for testing

# Manually test the function
af_Con = [0]
af_FI = [0]

result = HSBI_Next(0, af_Con, af_FI)
print("f_Con:", result[0])
print("f_FI:", result[1])
print("gf_Box:", result[2])

# %%
#HSBI_Next Test 2: 2nd else condition
def HSBI_Next(f_LWfi, af_Con, af_FI):
    global gf_Box
    e_MaxLoa15 = 15  # Assuming a value for e_MaxLoa15
    iX_SFI = 0  # Assuming initial value for iX_SFI
    eC_SFI = 10  # Assuming a value for eC_SFI

    gf_Box = 10  # Setting gf_Box between 0 and e_MaxLoa15 for testing

    if gf_Box <= 0:
        pass   
    else:
        if gf_Box < e_MaxLoa15:
            f_Con = gf_Box
        else:
            f_Con = e_MaxLoa15
            gf_Box = gf_Box - f_Con

        f_FI = xBRN_Intensity(f_Con, 15.0)
    def Put():
        global iX_SFI, gf_Box  
        fr_SFI[iX_SFI] = f_FI  # Herb Shrub fire intensity
        fr_SFI[iX_SFI] = f_LWfi
        iX_SFI += 1
        if iX_SFI > eC_SFI:
            iX_SFI = eC_SFI

        af_Con[0] = f_Con
        af_FI[0] = f_FI
        return 1
    return f_Con, f_FI, gf_Box  # Return values for testing

# Manually test the function
af_Con = [0]
af_FI = [0]

result = HSBI_Next(0, af_Con, af_FI)
print("f_Con:", result[0])
print("f_FI:", result[1])
print("gf_Box:", result[2])


# %%
#HSBI_Next Test 3: Testing put() function
def HSBI_Next(f_LWfi, af_Con, af_FI):
    global gf_Box
    e_MaxLoa15 = 15  # Assuming a value for e_MaxLoa15
    iX_SFI = 5  # Assuming initial value for iX_SFI
    eC_SFI = 10  # Assuming a value for eC_SFI

    gf_Box = 0  # Setting gf_Box to be equal to zero to skip past if statements, "goto" Put function

    if gf_Box <= 0:
        pass
    else:
        if gf_Box < e_MaxLoa15:
            f_Con = gf_Box
        else:
            f_Con = e_MaxLoa15
            gf_Box = gf_Box - f_Con

        f_FI = xBRN_Intensity(f_Con, 15.0)
    def Put():
        global iX_SFI, gf_Box  
        fr_SFI[iX_SFI] = f_FI  # Herb Shrub fire intensity
        fr_SFI[iX_SFI] = f_LWfi
        iX_SFI += 1
        if iX_SFI > eC_SFI:
            iX_SFI = eC_SFI

        af_Con[0] = f_Con
        af_FI[0] = f_FI
        return 1
    return af_Con[0], af_FI[0], fr_SFI # Return values for testing

# Manually test the function


result = HSBI_Next(10, af_Con, af_FI)
print("af_Con[0]:",result[0])
print("af_FI[0]:",result[1])

# %%
#xBRN_Intensity Test
print("x_BRN_Intensity Test 1:", xBRN_Intensity(500,1200))
print("x_BRN_Intensity Test 2:", xBRN_Intensity(1000,300))

# %%
#HSBI_FirstMinute Test else condition
def HSBI_FirstMinute(f_HS,f_LWfi,af_Con,af_FI):
    global eC_SFI, fr_SFI, fr_SFIhs, xBRN_Intensity, iX_SFI, e_MaxLoa60, e_MaxLoa15, gf_Box
    
    def FirInt():
        nonlocal A, B, C, D #nonlocal because of nested functions
        fr_SFIhs[0] = xBRN_Intensity(A, 15.0)
        fr_SFIhs[1] = xBRN_Intensity(B, 15.0)
        fr_SFIhs[2] = xBRN_Intensity(C, 15.0)
        fr_SFIhs[3] = xBRN_Intensity(D, 15.0)
        global iX_SFI
        iX_SFI = 4

        f_TotCon = A + B + C + D

        gf_Box = f_HS - f_TotCon
        if gf_Box < 0:
            gf_Box = 0
        # Fire intensity for entire load for 1 minute
        fi = xBRN_Intensity(f_TotCon, 60.0)

        af_Con[0] = f_TotCon
        af_FI[0] = fi
        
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
    
    fr_SFI = [-1.0] * (eC_SFI + 1)
    fr_SFIhs = [1.0] * (eC_SFI + 1)
    
    e_MaxLoa60 = 50
    eC_SFI = 10  # Assuming a value for eC_SFI
    
    for i in range(eC_SFI + 1):  # Init fire intensity arrays
        fr_SFI[i] = -1.0
        fr_SFIhs[i] = 1.0
        
    x = e_MaxLoa60 / 2.0
    if f_HS < x:
        D = f_HS *  0.40
        C = f_HS *  0.30
        B = f_HS *  0.20
        A = f_HS * 0.10
        FirInt()
    else: 
        f = e_MaxLoa15
        D = f * 1.0
        C = f * 0.54
        B = f * 0.34
        g = D + C + B
        A = x - g  
        
    return A,B,f
#Testing
result= HSBI_FirstMinute(30,10,af_Con,af_FI) #changing f_HS value so that f_HS > x and else is executed (condition false)
print("A:",result[0])
print("B:",result[1])
print(result[2])
print(e_MaxLoa15)

# %%
#HSBI_FirstMinute Testing FireInt() Function
def HSBI_FirstMinute(f_HS, f_LWfi, af_Con, af_FI):
    global eC_SFI, fr_SFI, fr_SFIhs, xBRN_Intensity, iX_SFI, e_MaxLoa60, e_MaxLoa15, gf_Box

    def FirInt():
        nonlocal A, B, C, D  # nonlocal because of nested functions
        fr_SFIhs[0] = xBRN_Intensity(A, 15.0)
        fr_SFIhs[1] = xBRN_Intensity(B, 15.0)
        fr_SFIhs[2] = xBRN_Intensity(C, 15.0)
        fr_SFIhs[3] = xBRN_Intensity(D, 15.0)
        global iX_SFI
        iX_SFI = 4

        f_TotCon = A + B + C + D

        gf_Box = f_HS - f_TotCon
        if gf_Box < 0:
            gf_Box = 0
        # Fire intensity for the entire load for 1 minute
        fi = xBRN_Intensity(f_TotCon, 60.0)

        af_Con[0] = f_TotCon
        af_FI[0] = fi
        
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

    eC_SFI = 10  # Assuming a value for eC_SFI
    e_MaxLoa60 = 50

    fr_SFI = [-1.0] * (eC_SFI + 1)
    fr_SFIhs = [1.0] * (eC_SFI + 1)

    for i in range(eC_SFI + 1):  # Initialize fire intensity arrays
        fr_SFI[i] = -1.0
        fr_SFIhs[i] = 1.0

    x = e_MaxLoa60 / 2.0
    if f_HS < x:
        D = f_HS * 0.40
        C = f_HS * 0.30
        B = f_HS * 0.20
        A = f_HS * 0.10
        FirInt()
    else:
        f = e_MaxLoa15
        D = f * 1.0
        C = f * 0.54
        B = f * 0.34
        g = D + C + B
        A = x - g

    return A, B,fr_SFIhs[0], fr_SFIhs[1],gf_Box

# Testing
result = HSBI_FirstMinute(18, 10, af_Con, af_FI) #changing f_HS value so that f_HS < x and if condition is executed 
print("A:", result[0])
print("B:", result[1])
print("fr_SFIhs[0]:", result[2])
print("fr_SFIhs[1]:", result[3])
print("gf_Box:", result[4])


