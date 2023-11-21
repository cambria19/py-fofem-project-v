'''
Python Version of First Order Fire Effects Model (FOFEM)
'''
import os
import numpy as np
import pandas as pdß
import math

#import fuelbed data
FCCS_FILE = '!!!! PATH to fof_fccs.csv !!!!!!!'
fof_fccs = pd.read_csv(FCCS_FILE)

#covergroup code dictionary
cover_group_dict = {
    'GG' : 'grass', 
    'SG' : 'shrub',
    'SCG' : 'shrub_chaparral',
    'PN' : 'ponderosa',
    'PC' : 'pocosin',
    'BBS' : 'balsom_black_red_white_spruce',
    'RJP' : 'red_jack_pine',
    'WPH' : 'white_pine_hemlock',
    'PPL' : 'pine_flatwoods',
    '' : 'no_covergroup'
}

fuelbed_id = fof_fccs['Num-Name']
duff = fof_fccs['Duff']
depth = fof_fccs['Depth']
litter = fof_fccs['Litter'] 
woody_1h = fof_fccs['1Hr']
woody_10h = fof_fccs['10Hr']
cover_group = fof_fccs['CTG'].map(cover_group_dict).fillna(fof_fccs['CTG']) #remap cover group codes with names, preserve empty covergroups


"""!!!!!!!USER INPUTS!!!!!!!"""
duff_moisture = 0.1  #this will come from real data eventually
region = 'north_east' #must be one of : pacific_west, interior_west, north_east, south_east , this will come from the fire location eventually
fuelbed_input = '008 Western hemlock -- Douglas-fir -- western redcedar' #choose Num-Name from fof_fccs


'''
Functions for doing duff calculations (from FOF_DUF.cpp)
Equation numbers come from FOFEM user manual /https://www.firelab.org/sites/default/files/2021-02/FOFEM_6-7_User_Guide.pdf
default equation: duff_eq2

'''
'''
Equation 1:
Used for predicting percent duff consumption (%DC) from lower duff moisture (LDM) content in the Interior West and Pacific West for activity fuels and natural fuels other than ponderosa pine cover groups.   
   If LDM <=160% then %DC = 97.1 - 0.519 LDM, 
   If LDM > 160% the %DC = 13.6,  
Source: Brown, J.K., Marsden, M.M., Ryan, K.C., Reinhardt, E.D. 1985. Predicting duff and woody fuel consumed by prescribed fire in the northern Rocky Mountains. USDA Forest
Service Res. Pap. INT-337.
'''
def duff_eq1(duff_moisture):      
    if duff_moisture <= 160:
        percent_consumed = 97.1-(0.519*duff_moisture)
        
    elif duff_moisture <= (97.1/0.519):
        percent_consumed = 16.3
     
    else:
        percent_consumed = 0
    
    return percent_consumed
    
      
'''
Equation 2:    
 Used for predicting percent duff consumption (%DC) from entire or average duff moisture (EDM) content in the Interior West and Pacific West.  This equation is also the default equation that FOFEM uses when it cannot find another duff consumption algorithm.
  %DC = 83.7 - 0.426 EDM   
 Source: Brown, J.K., Marsden, M.M., Ryan, K.C., Reinhardt, E.D. 1985. Predicting duff and woody fuel consumed by prescribed fire in the northern Rocky Mountains. USDA Forest Service Res. Pap. INT-337. 
'''
def duff_eq2(duff_moisture):
    if duff_moisture >= (87.7/0.426):
      percent_consumed = 0
    else:
      percent_consumed = 87.7-(0.426*duff_moisture)

    return percent_consumed

'''
Equation 3:
 Used for predicting percent duff consumption (%DC) from NFDR 1000 hour moisture (NFDTH) content in the Interior West, Pacific West, and North East.  
 %DC = 114.7 - 4.20 NFDTH 
 Source: Brown, J.K., Marsden, M.M., Ryan, K.C., Reinhardt, E.D. 1985. Predicting duff and woody fuel consumed by prescribed fire in the northern Rocky Mountains. USDA Forest Service Res. Pap. INT-337
'''    
def duff_eq3(duff_moisture):
    #duff_moisture = moistdw1000
    percent_consumed = 117.7 - (4.2*duff_moisture)
    if percent_consumed < 0:
        percent_consumed = 0
        
    return percent_consumed

'''
Equation 4: 
Used for predicting percent duff consumption (%DC) from lower duff moisture (LDM) content in the Interior West and Pacific West for natural fuels in the ponderosa pine groups. 
%DC = 89.9 - 0.55 LDM   
 Source: Harrington, M.G. 1987. Predicting reduction of natural fuels by prescribed burning under ponderosa pine in southeastern Arizona. USDA Forest Service Res. Note  RM-472. 
'''
def duff_eq4(duff_moisture):
    percent_consumed = 89.9 - (0.55*duff_moisture)
    if percent_consumed < 0:
        percent_consumed = 0
        
    return percent_consumed
'''
Equation 5: Used for predicting duff depth consumption (DDC) from lower duff moisture (LDM) content in the Interior West and Pacific West (DPRE = pre fire duff depth).
DDC = 1.028 - 0.0089 LDM + 0.417 DPRE
percent consumed = depth reduction/depth *100
Source: Brown, J.K., Marsden, M.M., Ryan, K.C., Reinhardt, E.D. 1985. Predicting duff and woody fuel consumed by prescribed fire in the northern Rocky Mountains. USDA Forest Service Res. Pap. INT-337. 
'''
def duff_eq5(duff_moisture, depth): 
    depth_reduction = 1.028 - (0.0089*duff_moisture) + (0.417*depth)
    if depth_reduction < 0:
        depth_reduction = 0
    
    percent_consumed = depth_reduction/depth*100

    return percent_consumed

'''
 Equation 6:  Used for predicting duff depth consumption (DDC) from entire or average duff moisture (EDM) content in the Interior West and Pacific West
   (DPRE = pre fire duff depth). This equation is also the default equation that FOFEM uses when it cannot find another duff consumption algorithm.
DDC = 0.8811 - 0.0096 EDM + 0.439 DPRE 
percent consumed = depth reduction/depth *100
Source: Brown, J.K., Marsden, M.M., Ryan, K.C., Reinhardt, E.D. 1985. Predicting duff and woody fuel consumed by prescribed fire in the northern Rocky Mountains. USDA Forest Service Res. Pap. INT-337.
'''
def duff_eq6(duff_moisture, depth):
    depth_reduction = 0.8811 - (0.0096*duff_moisture) + (0.439*depth)
    if depth_reduction < 0:
        depth_reduction = 0

    percent_consumed = depth_reduction/depth*100

    return percent_consumed


'''
Equation 7: Used for predicting duff depth consumption (DDC) from NFDR 1000 hour moisture (NFDTH) content in the Interior West, Pacific West, and North East (DPRE = pre fire duff depth). 
DDC = 1.773 - 0.1051 NFDTH + 0.399 DPRE 
percent consumed = depth reduction/depth *100
Source: Brown, J.K., Marsden, M.M., Ryan, K.C., Reinhardt, E.D. 1985. Predicting duff and woody fuel consumed by prescribed fire in the northern Rocky Mountains. USDA Forest Service Res. Pap. INT-337.
'''
def duff_eq7(duff_moisture, depth):
    #duff_moisture = moistdw1000
    depth_reduction = 1.773 - (0.1051*duff_moisture) + (0.399*depth)
    if depth_reduction < 0:
        depth_reduction = 0

    percent_consumed = depth_reduction/depth*100

    return percent_consumed

'''
Equation 15:  Used for predicting residual duff depth (RD) from average duff moisture (EDM) and preburn duff depth (DPRE). (PINE=1 if cover group is jack pine or 0 if other). 
This equation was based on data assimilated from many studies and is used where a more site specific equation is lacking. 
RD = -0.791 + 0.004 EDM + 0.8 DPRE + 0.56 PINE 
subtract from DPRE to get depth reduction
percent consumed = depth reduction/depth *100
Source: Reinhardt, E.D., Keane, R.E., Brown, J.K., Turner, D.L. 1991. Duff consumption from prescribed fire in the U.S. and Canada: a broadly based empirical approach. Proceedings, 11th Conference on Fire and Forest Meteorology. 
'''
def duff_eq15(duff_moisture, depth, cover_group):
    #duff_moisture = moistdw1000

    if cover_group == "jack_red_pine":
        pine = 1
    else:
        pine = 0

    residual_duff_depth = -0.791 - (0.004*duff_moisture) + (0.8*depth) + (0.56*pine)
    depth_reduction = depth - residual_duff_depth  

    if depth_reduction > depth:
        depth_reduction = depth
    if depth_reduction < 0:
        depth_reduction = 0
    
    percent_consumed = depth_reduction/depth*100

    return percent_consumed

'''
Equation 16:   Used for predicting duff consumption (%DR) in the Southeast except in pocosin cover groups. 
PreDL110=litter load+duff load+1-hr load+10-hr load,
EDM=entire duff moisture,
PreL110=preburn litter load+1-hr+10-hr, 
DuLittCons=load of litter+duff consumed 
DuLittCons = 3.4958 + (0.3833 PreDL110) – (0.0237 EDM) – (5.6075/PreDL110)
If DuLittCons <= PreL110 then %DR = 0  
If DuLittCons > PreL110 then %DR = ((DuLittCons – PreL110) / (PreDL110 – PreL110)) * 100% 
Source: Hough, W.A. 1978. Estimating available fuel weight consumed by prescribed fires in the south. USDA Forest Service Res. Pap. SE-187. 
'''
def duff_eq16(duff, duff_moisture, litter, woody_1h, woody_10h):

    duff_litter_load = litter + duff + woody_10h + woody_1h
    litter_load = litter + woody_10h + woody_1h

    if duff_litter_load > 0:
        duff_litter_consumed = 3.4958 * (0.3833*duff_litter_load) - (0.237*duff_moisture)-(5.6075/duff_litter_load)
    else:
        duff_litter_consumed = 0
    if duff_litter_consumed <= litter_load:
        percent_consumed = 0
    else:
        percent_consumed = 100*((duff_litter_load - litter_load)/(duff_litter_consumed-litter_load))
        
    if percent_consumed < 0:
        percent_consumed = 0

    return percent_consumed


'''
Equation 17: Piles: FOFEM assumes nominal duff consumption in pile burning (Below the piles). 
%DR=% duff reduction %DR = 10% 
Source: Anecdotal evidence 
'''
'''
Equation 19: Chaparral: FOFEM assumes complete duff consumption in chaparral types.
 %DR=% duff reduction %DR = 100%
Source: Anecdotal evidence 
'''

'''
Equation 20:  Pocosin: Calculates root mat percent biomass consumption (%DR) for deep organic soils in the pocosin cover groups in the southeast US.  
NOTE: This equations does not predict consumption of muck soils underlying the root mat.  The root mat and is divided into layers of no more than 4” thickness. 
Consumption of each layer is calculated separately then summed as the total estimated consumption. Moisture content of layer 1 (MCLayer) is the duff moisture content set on the UI. 
Moisture content of layers 2, 3, 4, and 5 are 3%, 9%, 18% and 30% greater, respectively, than the moisture content of layer 1. 
Moisture content of layers 6 and greater are 12% higher than each previous layer. Percent consumption of each layer is calculated using the following logic: 
If MCLayer <10 then %DR=100%  
If MCLayer > 10 and MCLayer <30 then %DR = Load * (0.949932 + ((30- MCLayer)*0.00251)) 
If MCLayer > 30 and MCLayer < 140 then %DR =  Load *(1/(1 + (EXP(-1*(2.033-(0.043* MCLayer) + (0.44*Mineral Content*)))))) 
If MCLayer > 140 and MCLayer < 170 then %DR = Load * (0.143441-((MCLayer -140)*0.0049))
If MCLayer > 170 then %DR=0% *Mineral content is set to 5%
Source: Reardon 2016, per. comm.; Reardon, James; Hungerford, Roger; Ryan, Kevin 2007. Factors affecting sustained smoldering in organic soils from pocosin and pond pine woodland wetlands. International Journal of Wildland Fire. 16: 107-118.  
'''
def duff_eq20(duff, duff_moisture, depth):
    mineral_content = 5.0
    
    duff_load10th = duff/(depth*10) #amount of duff per 10th of inch

    if depth >= 4:                     #have at least one layer
        duff_per_layer = duff_load10th*40   #duff in a 4 inch layer
    else:
        duff_per_layer = duff               #only one layer, use all duff

    depth_remaining = depth
    duff_remaining = duff
    mc_layer = duff_moisture*100

    moisture_increment = 0
    total_duff_consumed = 0

    #loop through the layers
    layer = 1

    for layer in range(1000):
        if mc_layer < 10: 
            duff_consumed_layer = 1

        elif (mc_layer >= 10) and (mc_layer < 30): 
            duff_consumed_layer = 1-(mc_layer*0.00167)

        elif (mc_layer >= 30) and (mc_layer < 140):
            duff_consumed_layer = (1.0 /(1.0 + ( math.exp(-1.0 *(2.033 - (0.043 * mc_layer) + ( 0.44 * mineral_content))))))

        elif (mc_layer >= 140) and (mc_layer < 170):
            duff_consumed_layer = 0.143441 - (( mc_layer - 140.0) * 0.0049)

        elif (mc_layer >= 170):
            duff_consumed_layer = 0
        
        total_duff_consumed = total_duff_consumed + (duff_per_layer * duff_consumed_layer)

        if depth_remaining < 4:
            break
        depth_remaining = depth_remaining - 4
        duff_remaining = duff_remaining-duff_per_layer

        if depth_remaining < 4:
            duff_per_layer = duff_remaining

        moisture_increment = moisture_increment + 3
        if moisture_increment > 12:
            moisture_increment = 12
        
        mc_layer = mc_layer + moisture_increment

        layer = layer + 1

        #end loop
    percent_consumed = (total_duff_consumed/duff)*100
    
    return percent_consumed

#end numbered duff equations


def calc_duff_consumed(duff, percent_consumed):
    #calculate amount of duff consumed
    if duff != 0:
        duff_consumed = duff*(percent_consumed/100)
    if percent_consumed > duff:
        duff_consumed = duff
    return duff_consumed


#regional duff calcs

def duff_default(duff_moisture): 
    #if no other equations are better fits
    percent_consumed = duff_eq2(duff_moisture) #eq 2
    return percent_consumed

def duff_south_east(duff, duff_moisture, depth, cover_group):
    if cover_group == 'pocosin':
        percent_consumed = duff_eq20(duff, duff_moisture, depth) #eq 20
    else: 
        percent_consumed = duff_eq16(duff, duff_moisture, litter, woody_1h, woody_10h) #eq 16
    return percent_consumed
    
def duff_north_east(duff, duff_moisture, depth, cover_group):
    if cover_group == 'white_pine_hemlock':
        duff_west(duff_moisture) #eq 2
    elif (cover_group == 'jack_red_pine') or (cover_group == 'balsam_black_red_white_spruce'):
        percent_consumed = duff_eq15(duff_moisture, depth, cover_group) #eq 15
    return percent_consumed
 

def duff_manager(duff, depth, duff_moisture, cover_group, region):
    if duff_moisture < 0.1: #duff_moisture must be greater than 0.1 to prevent problems in the soil heating model
        percent_consumed = 100 
        return percent_consumed
        #do duff calculations
    if duff > 0:
        if cover_group == "piles":                      #calculate percent consumed for outlier cover_groups
            #piles always consume 10%
            percent_consumed = 10
            return percent_consumed 
        elif cover_group == "shrub_chaparral":
            #always 100% consumption in chaparall
            percent_consumed = 100
            return percent_consumed
        else:                                           #calculate percent consumed for regions
            if region == 'pacific_west' or region == 'interior_west':
                percent_consumed = duff_default(duff_moisture)
                                   
            elif region == 'north_east':
                percent_consumed = duff_north_east(duff, depth, duff_moisture, cover_group)  
                               
            elif region == 'south_east':
                percent_consumed = duff_south_east(duff, depth, duff_moisture, cover_group)
                
            else: percent_consumed = percent_consumed = duff_eq2(duff_moisture) #eq 2
            return percent_consumed
        
'''
#testing
test1_1 = duff_eq1(100)   
test1_2 = duff_eq1(170) 
test1_3 = duff_eq1(200)

print("test1_1 = " + str(test1_1))
print("test1_2 = " + str(test1_2))
print("test1_3 = " + str(test1_3))
        
test2_1 = duff_eq2(100)   
test2_2 = duff_eq2(250)  
        
print("test2_1 = " + str(test2_1))
print("test2_2 = " + str(test2_2))
test3_1 = duff_eq3(10)   
test3_2 = duff_eq3(250)  
        
print("test3_1 = " + str(test3_1))
print("test3_2 = " + str(test3_2))      
test4_1 = duff_eq4(50)   
test4_2 = duff_eq4(250)  
        
print("test4_1 = " + str(test4_1))
print("test4_2 = " + str(test4_2))
test5_1 = duff_eq5(0.21, 5)   
test5_2 = duff_eq5(0,-10)  
        
print("test5_1 = " + str(test5_1))
print("test5_2 = " + str(test5_2))
    
test6_1 = duff_eq6(0.21, 5)   
test6_2 = duff_eq6(0,-10)  
        
print("test6_1 = " + str(test6_1))
print("test6_2 = " + str(test6_2))
test7_1 = duff_eq7(0.21, 5)   
test7_2 = duff_eq7(0,-10)  
        
print("test7_1 = " + str(test7_1))
print("test7_2 = " + str(test7_2))

test15_1 = duff_eq15(0.21, 5, "jack_pine")   
test15_2 = duff_eq15(0.21,5, "")  
test15_3 = duff_eq15(1.2,5, "")
test15_4 = duff_eq15(0,-10, "")
        
print("test15_1 = " + str(test15_1))
print("test15_2 = " + str(test15_2))
print("test15_3 = " + str(test15_3))
print("test15_4 = " + str(test15_4))  

test16_1 = duff_eq16(16, 1.2, 1.3, 0.2, 0.8)   
test16_2 = duff_eq16(0.1, 0, 1.46, 2, 0)  
test16_3 = duff_eq16(16, 1.2, 0, 0.2, 0.8)
test16_4 = duff_eq16(0.1, 0.1, 1.46, 0, 0)
        
print("test16_1 = " + str(test16_1))
print("test16_2 = " + str(test16_2))
print("test16_3 = " + str(test16_3))
print("test16_4 = " + str(test16_4))

test20_1 = duff_eq20(10, 0.01, 3 )  #1 layer, low moisture 100% consumption
test20_2 = duff_eq20(16, 0.1, 10)   #first mc_layer case
test20_3 = duff_eq20(100, 0.29, 8)  #second mc_layer case, 2 layers
test20_4 = duff_eq20(8, 1, 40)      #third mc_layer case, 10 layers
test20_5 = duff_eq20(8, 1.5, 12.8)  #fourth mc_layer case, 4 layers
test20_6 = duff_eq20(8, 200, 20)    #fifth mc_layer case, no consumption
        
print("test20_1 = " + str(test20_1))
print("test20_2 = " + str(test20_2))
print("test20_3 = " + str(test20_3))
print("test20_4 = " + str(test20_4))
print("test20_4 = " + str(test20_5))
print("test20_6 = " + str(test20_6))

test_duff_mng0 = duff_manager(16, 4, 0.5, '', 'south_east')                
test_duff_mng1 = duff_manager(16, 4, 0.01, 'pocosin', 'south_east')  #low duff_moisture 100% consumption
test_duff_mng2 = duff_manager(0, 0, 0.5, 'pocosin', 'south_east')  #zero case
test_duff_mng3 = duff_manager(55, 40, 0.5, 'pocosin', 'south_east')  #
test_duff_mng4 = duff_manager(3, 0.5, 0.8, 'ponderosa', 'west' )  #
test_duff_mng5 = duff_manager(2, 3, 0.12, 'piles', '')  # 10% 
test_duff_mng6 = duff_manager(10, 3, 0.1, 'jack_red_pine', 'north_east')  #
test_duff_mng7 = duff_manager(2, 3, 0.12, 'chaparral', '')  # 100% 

print("test_duff_mng0 = " + str(test_duff_mng0))        
print("test_duff_mng1 = " + str(test_duff_mng1))
print("test_duff_mng2 = " + str(test_duff_mng2))
print("test_duff_mng3 = " + str(test_duff_mng3))
print("test_duff_mng4 = " + str(test_duff_mng4))
print("test_duff_mng5 = " + str(test_duff_mng5))
print("test_duff_mng6 = " + str(test_duff_mng6))
print("test_duff_mng7 = " + str(test_duff_mng7))
'''


"""
Code to run burnup
"""

#defines 

MAXNO = 20 #Max number of fuel loadings allowed
MAXTYPES = 3
MAXKL = (MAXNO * ( MAXNO + 1 ) / 2 + MAXNO )
MXSTEP = 20

number = 0 #fuel componants


e_htval = 18600.0          # low heat of combustion , J / kg          
e_Snd_dendry = 513.0      # ovendry mass density, kg/cum Sound       
e_Rot_dendry = 224.0      # ovendry mass density, kg/cum Rotten      
e_cheat = 2750.0     # specific heat capacity (J / K) / kg dry mass                   
e_condry = 0.133      # thermal conductivity W / m  K , ovendry  
e_Snd_tpig = 327.0      # ignition temperature , K   Sound         
e_Rot_tpig = 302.0      # ignition temperature , K   Rotten        
e_tchar = 377.0      # char temperature , K                     
e_ash =  0.05       # mineral content , fraction dry mass 

e_small = 1e-8 #lower fuel load limit
e_big = 1e6 #upper fuel load limit

e_dfm1 = 0.1 #duff moisture limits
e_dfm2 = 1.972

e_fms1 = 0.01 #moisture limits
e_fms2 = 3

w_wdf1 = 0.022 #(kg/m2) lower fuel load limit
e_wdf2 = 80 #(kg/m2) upper fuel load limit, 80 kg/m2 ~ 357 ton/ac


e_ComEffFla = 0.97 #combustion efficiency, flaming
e_ComEffSmo = 0.67 #combustion efficiency, smoldering

e_tpig_adj = 273 #adjustment factor for tpig
e_tchar_adj = 273 #adjustment factor for tchar


#DEFAULT SETTINGS FOR BURNUP INPUT PARAMETERS

e_MAX_TIMES = 3000
e_INTENSITY = 50.00
e_IG_TIME = 60.00
e_WINDSPEED = 0.00
e_DEPTH = 0.3
e_AMBIENT_TEMP = 21.0 
e_R0 = 1.83
e_DR = 0.40
e_TIMESTEP = 5.00

#sigma input parameters used by burnup
e_SURat_Lit = 8200.0
e_SURat_DW1 = 1480.0
e_SURat_DW10 = 394.0
e_SURat_DW100 = 105.0
e_SURat_DWk_3_6 = 39.4
e_SURat_DWk_6_9 = 21.9
e_SURat_DWk_9_20 = 12.7
e_SURat_DWk_20 = 5.91

#define Fire Intensity Componant array

s_FIC = [
    #[e_SURat, e_dendry, term, test, wnoduff, cr_FS]
    [e_SURat_Lit,     0,   0, 0, 0,  "" ],  
    [e_SURat_DW1,     0,   0, 0, 0,  "" ], 
    [e_SURat_DW10,     0,   0, 0, 0,  "" ],  
    [e_SURat_DW100,    0,   0, 0, 0,  "" ], 
                             
    [e_SURat_DWk_3_6,  e_Snd_dendry,   0, 0, 0,  "" ], 
    [e_SURat_DWk_6_9,  e_Snd_dendry,   0, 0, 0,  "" ],
    [e_SURat_DWk_9_20, e_Snd_dendry,   0, 0, 0,  "" ], 
    [e_SURat_DWk_20,   e_Snd_dendry,   0, 0, 0,  "" ],  
                                              
    [e_SURat_DWk_3_6,   e_Rot_dendry,   0, 0, 0,  ""],  
    [e_SURat_DWk_6_9,   e_Rot_dendry,   0, 0, 0,  "" ], 
    [e_SURat_DWk_9_20,  e_Rot_dendry,   0, 0, 0,  "" ],
    [e_SURat_DWk_20,    e_Rot_dendry,   0, 0, 0,  "" ], 

    [-1, 0, 0, 0, 0, ""]
   ]

ntimes = 0
number = 0
fi = 0.0
ti = 0.0
u = 0.0
d = 0.0
tamb = 0.0
ak = 0.0
r0 = 0.0
dr = 0.0
dt = 0.0
wdf = 0.0
dfm = 2.0

wdry = []
ash = []
htval =[]
fmois = []
dendry = []
sigma = []
cheat  = []
condry = []
alfa  = []
tpig = []
tchar = []
flit = []
fout = []
work = []
alone = []
area = []
fint = []



   
'''
#define array to hold final consumption outputs
burned_up = [
    headers: [d_FlaDur,     #last time step fuel was consumed by flaming
              d_SmoDur,     #last timestep fuel was consumed by smoldering
              d_DuffCon,    #total duff consumed
              d_HSFBCon,    #total HSFB consuemd
              d_FlameCon,   #total litter and woody fuels consumed by flaming
              d_SmolderCon] #total litter and woody fuels consumed by smoldering
    []*6
]
'''
#function definitions:

''' 
Name: BRN_Intensity
Desc: Calculate Intensity for Herb, Shrub, Foliage and Branch
A = heat content BTU/lb
B = convert tons to lb
C = convert ft2 to acre
D = convert min to sec
E = convert BTU/ft2/sec to kW/m2
In: f_Con....Consumed amount (herb+shrub+foliage+branch)
Ret: intensity
'''
def BRN_Intensity(f_con):
    a = 8000
    b = 2000
    c = 43560
    d = 60
    e = 11.35
    f = a * b / c / d * e
    f = f * f_Con
    return f


'''
Name: Duff_CPTS
Desc: Calc the Duff Consumed per time step.
    This also adjusts the total Duff that is remaining to be consumed
    This function maintains the Total amount of Duff that has not be used yet, so when the Total gets down to or near 0 the function will return 0 or the small remaining amount.
In: d_Duf_CPT.....duff to be consumed per second
    d_timeSec.....number of seconds
In/Out: *ad_Duf_ConTot.....running amount of Total Duff, whatever is
                            calculated and returned is deducted from here
Ret:  d_AmtCon......Amount Consumed.
'''
def Duff_CPTS(ad_Duf_ConTot, d_Duf_CPT, d_timeSec):
    if ad_Duf_ConTot == 0: #no duff left
        return 0
    if d_Duf_CPT == 0: #noting being consumed
        return  0 

    d_AmtCon = d_Duf_CPT*d_timeSec

    if ad_Duf_ConTot  >= d_AmtCon: #check if there is enough left to consumed
        ad_Duf_ConTot = ad_Duf_ConTot - d_AmtCon #reduce total
        return d_AmtCon
    else:                           #not enough left so consumed the rest
        d_AmtCon = ad_Duf_ConTot 
        ad_Duf_ConTot = 0
        return d_AmtCon  
    

'''
 Name: DuffBurn
 Desc: Duff burning rate (ergo, intensity) and duration
   In: f_DufConPerCent.....Duff Consumed Percent Fofem calculation
                           as a whole number, we convert it in here
       wdf......Duff Dry Weight
       dfm......Duff Moisture

  Out: *dfi..........Duff Fire Intensity
       *tdf..........Amount of Time Duff will burn out
       *ad_Duf_CPTS..Amount of Duff Consumed Per Time Step
'''
def DuffBurn(wdf, dfm, f_DufConPerCent):
    dfi = 0
    tdf = 0
    ad_Duf_CPTS = 0

    if wdf <= 0 or dfm >= 1.96: #no consumption will occur
        f_DufConPerCent = 0

    dfi = 11.25-4.05*dfm
    ff = f_DufConPerCent/100   
    tdf = 10000*ff*wdf/(7.5-2.7*dfm)

    if tdf == 0: #prevent division by 0
        ad_Duf_CPTS = 0
    else:
        ad_Duf_CPTS = (ff*wdf)/tdf 

    return ad_Duf_CPTS #duff consumed per timestep

'''
 Name: BRN_SetFuel
 Desc: set Fuel Load associtated values in to burnup variable arrays.
       THis basicaly does what is equivalent to a single fuel load line
        of a burnup input file.
 Note-1: Multiply by 1000 because that's what the orginal burnup code did when it would read in the value from input file
        cr_SR.....Sound or Rotten, "SND", "ROT"
        f_Load....fuel load
        f_Moist...moistuer
        f_Sigma...see defines caller is using
  In/Out: aiX....index where to put stuff into burnup arrays
                   this index will get incremented after use
  Out: cr_ErrMes...NULL or Error Message when one occurs
  Ret: 1 OK data was set,
       0 no load was sent in
       '''
       
def BRN_SetFuel():
   return


'''
Name: FireIntensity
Desc:  Computes fi = site avg fire intensity given the burning rates of all
interacting pairs of fuel components [ wodot ] , the mineral ash content
of each component [ ash ] , the heat of combustion value [ htval ] for
each , and the number of fuel components [ number ],
fi is in kW / sq m , while htval is in J / kg.
fint( k ) is the correction to fi to adjust
the intensity level to be the local value where size k is burning.
In: wodot ....burning rates of all interacting pairs of fuel components
    ash ......mineral ash content of each componant
    htval ....heat of combustion value (J/kg)
    number ...number of fuel componants
    area .....
    fint(k) ..... adjusts intensity level to be local value where size k is burning
    
Out: wnoduff ......................wood no duff load
     wdotk ........................burning rates of interacting pairs of fuel size k
     noduffsum, wnoduff_sum, sum ..sum of wood no duff load
     kl
     ark ..........................area of k?
     term .........................
     
Ret: ad_pcSmokeCon .......percent that was consumed by smoldering
     fi ..................fire intensity (kW/m2)
     
'''

def FireIntensity(ad_pcSmoCon):

    d_TotFla = 0
    d_TotSmo = 0
    
    #a kludge to save what the "Start" function was trashing, only happens 1st time step
    if gd_Fudge1 != 0:
        wodot[0] = gd_Fudge1
        gd_Fudge1 = 0

    if gd_Fudge2 != 0:
        wodot[1] = gd_Fudge2
        gd_Fudge2 = 0

    sum = noduffsum = wnoduffsum = 0.0

    for k in range(1, number + 1):
        wdotk = wnoduff = 0.0

        for l in range(k + 1):
            kl = loc(k, l)
            wdotk += wodot[kl]

        term = (1.0 - ash[k - 1]) * htval[k - 1] * wdotk * 1e-03
        ark = area[k - 1]

        if ark > e_small:
            fint[k - 1] = term / ark - term
        else:
            fint[k - 1] = 0.0

        k0 = loc(k, 0)
        wnoduff = wdotk - wodot[k0]

        noduffterm = (1.0 - ash[k - 1]) * htval[k - 1] * wnoduff * 1e-03

        if wnoduff > 0.0:
            fracf = wnoduff / wdotk
            test = fracf * fint[k - 1]
        else:
            test = 0.0

        x = 15.0 / ark - 15.0
        _CompDumpWrapper(test, x, term, cr, wnoduff, sigma[k - 1])

        sum += term
        noduffsum += noduffterm
        wnoduffsum += wnoduff

    d = d_TotFla + d_TotSmo

    if d != 0:
        ad_pcSmoCon[0] = d_TotSmo / d
    else:
        ad_pcSmoCon[0] = 0

    return sum

area = []
fint = []
wodot = []
def FireIntensity(ad_pcSmoCon):
            
    d_TotFla = 0
    d_TotSmo = 0
    
    #a kludge to save what the "Start" function was trashing, only happens 1st time step
    if gd_Fudge1 != 0:
        wodot[0] = gd_Fudge1
        gd_Fudge1 = 0

    if gd_Fudge2 != 0:
        wodot[1] = gd_Fudge2
        gd_Fudge2 = 0

    sum = noduffsum = wnoduffsum = 0.0

    for k in range(1, number + 1):
        wdotk = wnoduff = 0.0

        for l in range(k + 1):
            kl = loc(k, l)
            wdotk += wodot[kl]

        term = (1.0 - ash[k - 1]) * htval[k - 1] * wdotk * 1e-03
        ark = area[k - 1]

        if ark > e_small:
            fint[k - 1] = term / ark - term
        else:
            fint[k - 1] = 0.0

        k0 = loc(k, 0)
        wnoduff = wdotk - wodot[k0]

        noduffterm = (1.0 - ash[k - 1]) * htval[k - 1] * wnoduff * 1e-03

        if wnoduff > 0.0:
            fracf = wnoduff / wdotk
            test = fracf * fint[k - 1]
        else:
            test = 0.0

        #smoldering or flaming decision
        if test > 15/ark-15: #15 KW m-2 is switch
            d_TotFla = d_TotFla + wnoduff
            phase = "F"
        else:
            d_TotSmo = d_TotSmo + wnoduff
            phase = "S"
            

    #dump file for testing
    x = 15/ark-15
    CompDump(test, x, term, cr, wnoduff, sigma[k-1]):
    sum = sum + term
    noduffsum = noduffsum + noduffterm
    wnoduffsum = wnoduffsum + wnoduff
    
    d = d_TotFla + d_TotSmo  #total consumed
    if d != 0:
        ad_pcSmoCon = d_TotSmo/d
    else:
        ad_pcSmoCon = 0
        
    CompDump(sum, 0, 0, "Put", d, ad_pcSmoCon)
    return sum

'''
Name: _CompDump
 Desc: Test Code, to dump out FireIntensity() variables to a file
       This one function is used to do all the various functions needed
       included opening and closing file, see code below
  In: 
'''
def CompDump(test, cmpark, term, phase, wnoduff, sigma):
    return

'''
Name: DryTime
Desc: subroutine DRYTIME( enu , theta , tau )
Given a Nusselt number ( enu , actually Biot number = h D / k )
and the dimensionless temperature rise required for the start
of surface drying ( theta ), returns the dimensionless time ( tau )
needed to achieve it.  The time is given multiplied by thermal
diffusivity and divided by radius squared.  Solution by binary search.
in: enu.....Nussult number
    theta...dimentionless temprature required for the start of surface drying
out: tau....dementionless time required to acheive the start of surface drying
'''

def DryTime(enu, theta):
    p = 0.47047
    xl = 0
    xh = 1
    for n in range(0, 15):
        xm = 0.5*(xl+xh)
        if func(xm, theta) < 0:
            xl = xm
        else:
            xh = xm
    x = (1/xm -1)/p
    tau = (0.5*x/enu)**2
    return tau

def func(h, theta):
    a = 0.7478556
    b = 0.4653628
    c = 0.1282064
    return h*(b-h*(c-h))-(1.0-theta)/a


def loc(k, l):
    return k*(k+1)/2+l-1


'''
Name: HeatExchange
Desc: Given horizontal windspeed u at height d [top of fuelbed], cylindrical
fuel particle diameter dia, fire environment temperature tf, and mean
surface temperature, ts, returns film heat transfer coefficient
hfm and an "effective" film heat transfer coefficient including radiation
heat transfer, hbar.  Using the wood's thermal conductivity, cond, the
modified Nusselt number [ enu ] used to estimate onset of surface drying
is returned as well.
in: u ....horizontal windspeed at top of fuelbed
    d ....height of fuelbed
    dia ..fuel particle diameter
    tf ...fire environment temp
    ts ...mean surface temp
    cond .woods thermal conductivity
out:
ret:hfm ...film heat transfer coefficient
    hbar ..radiation heat transfer coefficient
    enu...Nussult number
    
'''
def HeatExchange(u, d, dia, tf, ts, hfm, hbar, cond):
    g = 9.8
    vis = 7.5e-5
    a = 8.75e-3
    b = 5.75e-5
    rad = 5.76e-8
    fmfac = 0.382
    hradf = 0.5
    hfm = 0

    if dia > b:
        v = math.sqrt(u*u*0.53*g*d)
        re = v*dia/vis
        enuair = 0.344*re**0.56
        conair = a+b*tf
        fac = math.sqrt(abs(tf-ts)/dia)
        hfmin = fmfac*math.sqrt(fac)
        hfm = max((enuair*conair/dia), hfmin)
    hrad = hradf*rad*(tf+ts)*(tf*tf+ts*ts) 
    hbar = hfm + hrad
    enu = hbar * dia / cond
    return enu, hrad, hbar

s_FIC = [
    #[e_SURat, e_dendry, term, test, wnoduff, cr_FS]
    [e_SURat_Lit,     0,   0, 0, 0,  "" ],  
    [e_SURat_DW1,     0,   0, 0, 0,  "" ], 
    [e_SURat_DW10,     0,   0, 0, 0,  "" ],  
    [e_SURat_DW100,    0,   0, 0, 0,  "" ], 
                             
    [e_SURat_DWk_3_6,  e_Snd_dendry,   0, 0, 0,  "" ], 
    [e_SURat_DWk_6_9,  e_Snd_dendry,   0, 0, 0,  "" ],
    [e_SURat_DWk_9_20, e_Snd_dendry,   0, 0, 0,  "" ], 
    [e_SURat_DWk_20,   e_Snd_dendry,   0, 0, 0,  "" ],  
                                              
    [e_SURat_DWk_3_6,   e_Rot_dendry,   0, 0, 0,  ""],  
    [e_SURat_DWk_6_9,   e_Rot_dendry,   0, 0, 0,  "" ], 
    [e_SURat_DWk_9_20,  e_Rot_dendry,   0, 0, 0,  "" ],
    [e_SURat_DWk_20,    e_Rot_dendry,   0, 0, 0,  "" ], 

    [-1, 0, 0, 0, 0, ""]
   ]
    


'''
Name: FIC_Percent
Desc: ???????????
'''

def FIC_Percent():
    Fla = 0
    Smo = 0
    for i in range(0, 100):
        if s_FIC[i][0] < 0:
            break
        if s_FIC[i][5] == "S":
            Smo = Smo + s_FIC[i][4] 
        elif s_FIC[i][5] == "F":
            Fla = Fla + s_FIC[i][4]
    f = Smo + Fla
    g = Smo/f
    return g
                

'''
Name: FIC_SmoPercent
Desc: Check if smoldering is occuring
ret: 1 if smoldering and 0 if not
'''
def FIC_SmoPercent(d_SURat):
    for i in range(0, 100):
        if s_FIC[i][0] == d_SURat:
            if s_FIC[i][5] == "S":
                return 1
            else:
                return 0

'''
Name: FIC_1kSmoPercent
Desc: Get the percent of 1k hout fuel that goes up in smoldering
'''
def FIC_1kSmoPercent():
    tot = 0
    smo = 0
    f = 0
    for i in range(0, 100):
        if s_FIC[i][0] < 0:
            break
        elif s_FIC[i][0]  > (e_SURat_DWk_3_6 + 1): #only want 1k fuels
            continue
        tot = tot + s_FIC[i][4]
        if s_FIC[i][5] == "F":
            continue #only want smoldering
        smo = smo + s_FIC[i][4] #total smoldering
        
    if smo == 0:
        f = 0
    else:
        f = smo/tot #take percent
    return f
        


'''
Name: FIC_Put
Desc: for the current time step save each compoents info
       The emission function can then see if an individual
       component went up in flame or smolder
 Note-1 wnoduff - wood no duff, not sure if this is the actual fuel
         consumed or not, but might use to get a percent of flame/smolder 
 Note-1: was have trouble compare doubles, 
'''

def FIC_Put(d_SURat, d_dendry, term, test, wnoduff, cr_FS):
    if d_SURat < (e_SURat_DWk_3_6 + 1): #1000 h fuel case
        for i in range(0, 12):
            if s_FIC[i][0] == d_SURat and s_FIC[i][1] == d_dendry:
                s_FIC[i][2] == term
                s_FIC[i][3] == test
                s_FIC[i][4] == wnoduff
                s_FIC[i][5] == cr_FS
                return
    else:                              #smaller than 1000h fuel case
        for i in range(0, 12):
            if s_FIC[i][0] == d_SURat:
                s_FIC[i][2] == term
                s_FIC[i][3] == test
                s_FIC[i][4] == wnoduff
                s_FIC[i][5] == cr_FS
                return
            

'''            
Name: ES_SetComponents
 Desc: Return the amount of 1000k ( 3+ inch) that is consumed
        for each time step.
       This is done by getting and saving the remaining fuel
        loads at everytime step and take the difference from
        the current remaining fuel loads.
 Note-1: fuel compenent stuff is kept in a big arrary for
         the simulation, there seems to be more than one
         entry for a component, and the loc(x,x) functions 
         determines where they are.
 Note-2: We determine what is 3+ wood by looking at the the sigma
         array which is the SAV Surface Area to Volume ratio, 
         the entries correspond to the fuel load array
         I need to add a slight amount to the 3+ SAV to get it
         to do the compare right, probaby due to it being a 
         double to float compare or something like that
 Note-3: Figure out the burn out time by taking diff of last remaining 
         load and current that gives us a consumed amount, then we keep 
         saving the current time as long as there is a consumed amount, 
         so the time represents the last time we had something consumed, 

 Things to keep in mind:
       burnup simimulation itself only does lit,1,10,100 and 1000k fuels
        so we don't deal with duff, herb, shrb, foli branch here
       the only fuel components we'll see here are the ones loaded
        into burnup, so if there was no 100 Hr fuels inputed than
        we won't see any here.
   In: iS_Init.....1 to init, this must be done before any
                   burnup time step is done
  Out: af_TPA......consumed amount in tons per acre 
                   This is done for test
  Ret: the consumed amount in burnup units, Kg Sq m
'''      

dr_Lst = [] * MAXNO
dr_Cur = [] * MAXNO
dr_Dif = [] * MAXNO
dr_Done = [] * MAXNO
dr_DD = [] * MAXNO
WOO = [] * MAXKL
    
def ES_SetComponents(iS_Init, af_TPA, d_Time, a_ES):
    if iS_Init == 1:
        global gf_TotConTPA
        gf_TotConTPA = 0
        for i in range(MAXNO):
            dr_Lst[i] = dr_Cur[i] = dr_Dif[i] = dr_Done[i] = dr_DD[i] = 0
    rem = 0
    
    for m in range(1, number + 1): #for each fuel componant
        rem = 0.0
        for n in range(m + 1):
            mn = loc(m, n)  #see note-1
            wd = WOO[mn] #get remaining fuel load
            rem += wd
        dr_Cur[m - 1] = rem #save the amount for each componant

    if iS_Init == 1:
        for i in range(number):
            dr_Lst[i] = dr_Cur[i]
        return 0
    #save the burn out time for each fuel componant, see note-3
    for i in range(number):
        d_Con = dr_Lst[i] - dr_Cur[i]
        if d_Con > 0:
            dr_Done[i] = d_Time

    for i in range(number):
        dr_Dif[i] = dr_Lst[i] - dr_Cur[i] #take the difference since last time step

    for i in range(number):
        ES_SetComp(i, dr_Lst[i], dr_Dif[i], a_ES)  

    a_ES.d_cn_SmoConPC = FIC_Percent()  #total woody litter consumed in smoldering

    for i in range(number):
        dr_Lst[i] = dr_Cur[i]

    d_Coarse = 0
    d_SAV = e_SURat_DWk_3_6 + 1.0  
    for i in range(number):
        s = sigma[i] 
        if s <= d_SAV:
            d_Coarse += dr_Dif[i]

    f = kgsq_to_tpa(float(d_Coarse))  
    af_TPA[0] = f

    global gf_TotConTPA
    gf_TotConTPA += f

    return d_Coarse

'''
 Name: BRN_SetFuel
 Desc: set Fuel Load associtated values in to burnup variable arrays.
       This is used to set some Burnup input variable when a Burnup input
        file is not being used.
       THis basicaly does what is equivalent to a single fuel load line
        of a burnup input file.
 Note-1: Multiply by 1000 because that's what the orginal burnup code did
          when it would read in the value from input file
        cr_SR.....Sound or Rotten, "SND", "ROT"
        f_Load....fuel load
        f_Moist...moistuer
        f_Sigma...see defines caller is using
  In/Out: aiX....index where to put stuff into burnup arrays
                   this index will get incremented after use
  Out: cr_ErrMes...NULL or Error Message when one occurs
  Ret: 1 OK data was set,
       0 no load was sent in, that's ok we just don't use it, but let
          caller
       -1 Error
'''


def brn_set_fuel(aiX, cr_SR, f_Load, f_Moist, f_Sigma):
    iX = aiX[0]
    
    if f_Load <= 0: #no load 
        return 0
    
    if iX >= MAXNO:
        LEM_Put("BRN_SetFuel", "fuel loads exceeds burnup array size")
        iX = MAXNO - 1 #see note-1
    
    if cr_SR == "SND": #sound wood
        dendry[iX] = e_Snd_dendry
        tpig[iX] = e_Snd_tpig + e_tpig_adj
    elif cr_SR == "ROT": #rotten wood
        dendry[iX] = e_Rot_dendry
        tpig[iX] = e_Rot_tpig + e_tpig_adj
    else:
        LEM_Put("BRN_SetFuel", "Internal Logic, Fuel Load type unknown, will assign 'Sound'")
        dendry[iX] = e_Snd_dendry
        tpig[iX] = e_Snd_tpig + e_tpig_adj
    
    wdry[iX] = f_Load #set fuel load
    htval[iX] = e_htval * 1000 #see note-1
    fmois[iX] = f_Moist
    sigma[iX] = f_Sigma
    cheat[iX] = e_cheat
    condry[iX] = e_condry
    tchar[iX] = e_tchar + e_tchar_adj
    ash[iX] = e_ash
    number += 1 #number of loads
    iX += 1 #up index
    aiX[0] = iX

# Define the constants
MAXNO = 100  # Adjust the value according to your needs
e_Snd_dendry = 1.0  # Example value, replace with actual value
e_Snd_tpig = 2.0  # Example value, replace with actual value
e_tpig_adj = 0.1  # Example value, replace with actual value
e_Rot_dendry = 3.0  # Example value, replace with actual value
e_Rot_tpig = 4.0  # Example value, replace with actual value
e_htval = 0.5  # Example value, replace with actual value
e_cheat = 0.6  # Example value, replace with actual value
e_condry = 0.7  # Example value, replace with actual value
e_tchar = 0.8  # Example value, replace with actual value
e_tchar_adj = 0.9  # Example value, replace with actual value
e_ash = 1.0  # Example value, replace with actual value

# Initialize the arrays
dendry = [0.0] * MAXNO
tpig = [0.0] * MAXNO
wdry = [0.0] * MAXNO
htval = [0.0] * MAXNO
fmois = [0.0] * MAXNO
sigma = [0.0] * MAXNO
cheat = [0.0] * MAXNO
condry = [0.0] * MAXNO
tchar = [0.0] * MAXNO
ash = [0.0] * MAXNO

'''
Name: BRN_ChkSwi
Desc: Checks to see if string is a valid switch
Ret:
'''
def brn_chk_swi(cr):
    switches = [
        "e_swMAX_TIMES",
        "e_swINTENSITY",
        "e_swIG_TIME",
        "e_swWINDSPEED",
        "e_swDEPTH",
        "e_swAMBIENT_TEMP",
        "e_swR0",
        "e_swDR",
        "e_swTIMESTEP",
        "e_swDUFF_LOAD",
        "e_swDUFF_MOIST"
    ]

    return any(swi.lower() in cr.lower() for swi in switches)

'''
 Name: ES_FlaSmo
 Desc: Total up consumed amounts of smolder and flame, save to 
  out: af_Smo...1,10,100, lit
       af_Fla...1,10,100, lit
       af_1kSmo...1000 hr smolder
       af_1kFla...1000 hr flaming 
'''
def FlaSmo(a, af_1kSmo, af_1kFla, af_Smo, af_Fla):
    
    f, s = 0, 0

    s += a.d_cn_Lit * a.d_cn_LitSmoPerCent
    f += a.d_cn_Lit * (1.0 - a.d_cn_LitSmoPerCent)

    s += a.d_cn_1Hr * a.d_cn_1HrSmoPerCent
    f += a.d_cn_1Hr * (1.0 - a.d_cn_1HrSmoPerCent)

    s += a.d_cn_10Hr * a.d_cn_10HrSmoPerCent
    f += a.d_cn_10Hr * (1.0 - a.d_cn_10HrSmoPerCent)

    s += a.d_cn_100Hr * a.d_cn_100HrSmoPerCent
    f += a.d_cn_100Hr * (1.0 - a.d_cn_100HrSmoPerCent)

    af_1kSmo = a.d_cn_1kHr * a.d_cn_1kSmoPerCent
    af_1kFla = a.d_cn_1kHr * (1.0 - a.d_cn_1kSmoPerCent)

    af_Smo = s
    af_Fla = f

    return 1
'''
 Name: Get_Cons
 Desc: Take the difference of the old new consumed values.
       This gets called from every place in 'Start' and 'Step' functions
       where the consumed amount is calculated.
 NOTE: The way Burnup works is that it replaces the old remaining load
        with  the new load, so we take the difference to get the consumed
   In: d_old, d_new.....old and new remaingin loads
  Ret: the consumed amount whick is the difference
'''
def get_cons(d_old,d_new):
    return(d_old - d_new)

'''
NAME: OvLaps

wdry , sigma , dendry , ak , number , maxno , maxkl , beta , elam , alone , area )
  Computes the interaction matrix elam( j , k ) which apportions the
  influence of smaller and equal size pieces on each size class for the
  purpose of establishing the rates at which the elements burn out.
  Input quantities are:  wdry , the ovendry mass per unit area of each
  element available for burning after the passage of the igniting surface
  fire;  sigma , the particle's surface / volume ratio , and dendry , the
 ovendry mass density of the particle; ak a dimensionless parameter that
  scales the planform area of a particle to its area of influence. There
  are "number" separate particle classes, of a maximum number = maxno.
  It is assumed that the lists are ordered on size class (nonincreasing
  surface / volume ratio). List "alone" gives the fraction of each loading
  that is not influenced by any other category.
  double wdry[MAXNO] , sigma[MAXNO] , dendry[MAXNO];
  double beta[MAXKL] , elam[MAXNO][MAXNO] , alone[MAXNO];
  double area[MAXNO];
'''

def OverLaps():
    def loc(j, k):
        return j * (j + 1) // 2 + k

    def Min(a, b):
        return a if a < b else b

    alone = [0.0] * number
    pi = math.fabs(math.acos(-1.0))

    frac = 0

    for j in range(1, number + 1):
        alone[j - 1] = 0.0
        for k in range(1, j + 1):
            kj = loc(j, k)
            xmat[kj] = 0.0

        for k in range(1, number + 1):
            elam[j - 1][k - 1] = 0.0

    for k in range(1, number + 1):
        for l in range(1, k + 1):
            ak = 3.25 * math.exp(-20.0 * (fmois[l - 1] ** 2))
            siga = ak * sigma[k - 1] / pi
            kl = loc(k, l)
            a = siga * wdry[l - 1] / dendry[l - 1]

            if k == l:
                bb = 1.0 - math.exp(-a)

                if bb < 1e-30:
                    bb = 1e-30

                area[k - 1] = bb
            else:
                bb = Min(1.0, a)

            xmat[kl] = bb

    if number == 1:
        elam[0][0] = xmat[1]
        alone[0] = 1.0 - elam[0][0]
        return

    for k in range(1, number + 1):
        frac = 0.0
        for l in range(1, k + 1):
            kl = loc(k, l)
            frac += xmat[kl]

        if frac > 1.0:
            for l in range(1, k + 1):
                kl = loc(k, l)
                elam[k - 1][l - 1] = xmat[kl] / frac

            alone[k - 1] = 0.0
        else:
            for l in range(1, k + 1):
                kl = loc(k, l)
                elam[k - 1][l - 1] = xmat[kl]

            alone[k - 1] = 1.0 - frac
            
'''
Name: Sorter
Desc: Sorts fuel element list in order of increasing size (decreasing sigma)
        For elements with same size, order determined on increasing moisture
        content (fmois).  If items have same size and moisture content, order
        on the basis of increasing mass density (dendry).  "number" elements are
        included in the list, which has a maximum length of "maxno".  The integer
        list:  key( j ) , j = 1 , number holds the indices in order, so other
        fuel parameters can be ordered and associated as necessary. 
in:     maxno , number , sigma , fmois , dendry , key )
'''

def Sorter():
    key = [i for i in range(MAXNO)]  # do j = 1, maxno

    for j in range(1, number):       #do j = 2, number
        s = 1.0 / sigma[j - 1]
        fm = fmois[j - 1]
        de = dendry[j - 1]
        keep = key[j - 1]

        i = j - 2
        while i >= 0:               # do i = ( j - 1 ) , 1 , -1         
            usi = 1.0 / sigma[i]

            if usi < s:
                diam = True
            else:
                diam = False

            if diam:
                break             #go to 10

            if usi == s:
                tied = True
            else:
                tied = False

            if tied:             #go to 5
                if fmois[i] < fm:
                    mois = True
                else:
                    mois = False

                if mois:
                    break       #go to 10

                if fmois[i] == fm:
                    tied = True
                else:
                    tied = False

                if tied:
                    if dendry[i] <= de:
                        dens = True
                    else:
                        dens = False

                    if dens:
                        break   #go to 10

            sigma[i + 1] = sigma[i]
            fmois[i + 1] = fmois[i]
            dendry[i + 1] = dendry[i]
            key[i + 1] = key[i]
            i -= 1

        sigma[i + 1] = 1.0 / s
        fmois[i + 1] = fm
        dendry[i + 1] = de
        key[i + 1] = keep
        
'''
Name: tempf
Desc: Returns a fire environment temperature , TEMPF , given the fire intensity
      q in kW / square meter , the ambient temperature tamb in Kelvins, and the
      dimensionless mixing parameter r.
'''
def TempF(q, r):
    err = 1.0e-04
    aa = 20.0

    #check because this would do a divide by 0,
    if q != 0:
        term = r / (aa * q)
    else:
        term = 0

    rlast = r
    while True:
        den = 1.0 + term * (rlast + 1.0) * (rlast * rlast + 1.0)
        rnext = 0.5 * (rlast + 1.0 + r / den)
        test = abs(rnext - rlast)

        if test < err:
            tempf = rnext * tamb  
            break

        rlast = rnext

    return tempf

'''
Name: Arrays
Desc: subroutine ARRAYS( maxno , number , wdry , ash , dendry , fmois ,
    +                   sigma , htval , cheat , condry , tpig , tchar ,
    +                   diam , key , work , ak , elam , alone , xmat ,
    +                   wo , maxkl )
  Orders the fuel description arrays according to the paradigm described in
  subroutine SORTER and computes the interaction matrix xmat from the array
  elam and the list alone returned from subroutine OVLAPS.  Parameters in
  arrays are defined in terms of initial values as:
       wdry            ovendry mass loading , kg / sq m
       ash             mineral content , fraction dry mass
       dendry          ovendry mass density , kg / cu m
       fmois           moisture content , fraction dry mass
       sigma           surface to volume ratio , 1 / m
       htval           low heat of combustion , J / kg
       cheat           specific heat capacity , ( J / K ) / kg dry mass
       condry          thermal conductivity , W / m  K , ovendry
       tpig            ignition temperature , K
       tchar           char temperature , K
       diam            initial diameter , m [ by interaction pairs ]
       key             ordered index list
       work            workspace array
       elam            interaction matrix from OVLAPS
       alone           noninteraction fraction list from OVLAPS
       xmat            consolidated interaction matrix
       wo              initial dry loading by interaction pairs 
'''
def Arrays():

    Sorter() #call SORTER( maxno , number , sigma , fmois , dendry , key )

    work = [0.0] * number

    for j in range(number):
        k = key[j]
        work[j] = wdry[k]

    wdry = work[:]

    for j in range(number):
        k = key[j]
        work[j] = ash[k]

    ash = work[:]

    for j in range(number):
        k = key[j]
        work[j] = htval[k]

    htval = work[:]

    for j in range(number):
        k = key[j]
        work[j] = cheat[k]

    cheat = work[:]

    for j in range(number):
        k = key[j]
        work[j] = condry[k]

    condry = work[:]

    for j in range(number):
        k = key[j]
        work[j] = tpig[k]

    tpig = work[:]

    for j in range(number):
        k = key[j]
        work[j] = tchar[k]

    tchar = work[:]

    OverLaps() #call OVLAPS( wdry , sigma , dendry , ak , number , maxno , maxkl , xmat , elam , alone )

    for k in range(1, number + 1): #do k=1, number
        diak = 4.0 / sigma[k - 1]
        wtk = wdry[k - 1]
        kl = loc(k, 0)
        diam[kl - 1] = diak
        xmat[kl - 1] = alone[k - 1]
        WOO[kl - 1] = wtk * xmat[kl - 1]

        for j in range(1, k + 1): #for j = 1, k
            kj = loc(k, j)
            diam[kj - 1] = diak
            xmat[kj - 1] = elam[k - 1][j - 1]
            WOO[kj - 1] = wtk * xmat[kj - 1]
            
'''
name: Tignit
tpam = ambient temperature , K
tpdr = fuel temperature at start of drying , K
tpig = fuel surface temperature at ignition , K
tpfi = fire environment temperature , K
cond = fuel ovendry thermal conductivity , W / m K
chtd = fuel ovendry specific heat capacity , J / kg K
fmof = fuel moisture content , fraction dry weight
dend = fuel ovendry density , kg / cu m
hbar = effective film heat transfer coefficient [< HEATX] W / sq m K
tmig = predicted time to piloted ignition , s
'''


def TIgnite(tpdr, tpig, tpfi, cond, chtd, fmof, dend, hbar):
    pinv = 2.125534
    hvap = 2.177e+06
    cpm = 4186.0
    conc = 4.27e-04

    xlo = 0.0
    xhi = 1.0

    while True:
        xav = 0.5 * (xlo + xhi)
        fav = ff(xav, tpfi, tpig)
        if abs(fav) > e_small:
            if fav < 0.0:
                xlo = xav
            if fav > 0.0:
                xhi = xav
        else:
            break

    beta = pinv * (1.0 - xav) / xav
    conw = cond + conc * dend * fmof
    dtb = tpdr - tamb
    dti = tpig - tamb
    ratio = (hvap + cpm * dtb) / (chtd * dti)
    rhoc = dend * chtd * (1.0 + fmof * ratio)
    tmig = beta**2 / hbar**2 * conw * rhoc

    return tmig

'''
Name: ff
Desc: approximate function of beta to be solved is ff( x ) where
      x  =  1 / ( 1 + p * beta )  { Hastings, Approximations for
      digital computers } and we employ      pinv  =  1 / p
      ff( x ) = b03 + x * ( a13 + x * ( a23 + x ) )
      radiant heating equivalent form gives end condition fixes beta
      b03 = a03 * ( tpfi - tpig ) / ( tpfi - tpam )
      '''

def ff(x, tpfi, tpig):
    a03 = -1.3371565
    a13 = 0.4653628
    a23 = -0.1282064

    b03 = a03 * (tpfi - tpig) / (tpfi - tamb)
    return b03 + x * (a13 + x * (a23 + x))


def loc(k, l):
    return k * (k + 1) // 2 + l - 1

def Nint(input):
    Input = int(input)
    if input - float(Input) >= 0.5:
        Input += 1
    return Input

'''
Name: ChkLimM
desc: check value against lower and upper limits
'''
def ChkLimM(d, low, hi):
    D = int(d * 100)
    LOW = int(low * 100)
    HI = int(hi * 100)

    if D < LOW or D > HI:
        return 0

    return 1

'''
Name: CheckData
Desc: check inputs before running burnup
'''
def BRN_CheckData(cr_ErrMes):
    tch1 = e_tch1 + e_tchar_adj
    tch2 = e_tch2 + e_tchar_adj

    tig1 = e_tig1 + e_tpig_adj
    tig2 = e_tig2 + e_tpig_adj

    cht1 = e_cht1
    cht2 = e_cht2

    ash1 = 0.0001
    ash2 = 0.1

    htv1 = 1.0e07
    htv2 = 3.0e7

    den1 = 200.0
    den2 = 1000.0

    sig1 = 4.0
    sig2 = 1.0e4

    con1 = 0.025
    con2 = 0.25

    fir1 = 40.0
    fir2 = 1.0e5

    ti1 = 10.0
    ti2 = 200.0

    u1 = 0.0
    u2 = 5.0

    d1 = 0.1
    d2 = 5.0

    tam1 = -40.0
    tam2 = 40.0

    cr_ErrMes = ""

    if ntimes <= 0:
        cr_ErrMes = f"Burnup: Number of iterations invalid, {ntimes}, must be > 0"
        return False

    for i in range(number):
        if not (e_small <= wdry[i] <= e_big):
            cr_ErrMes = f"Burnup: dry loading out of range ({e_KgSqM}): {wdry[i]}, Low:{e_small} Up:{e_big}"
            return False

        if not (ash1 <= ash[i] <= ash2):
            cr_ErrMes = f"Burnup: ash content out of range (fraction): {ash[i]}, Low:{ash1} Up:{ash2}"
            return False

        if not (htv1 <= htval[i] <= htv2):
            cr_ErrMes = f"Burnup: heat content out of range ({e_JoulKg}): {htval[i]}, Low:{htv1} Up:{htv2}"
            return False

        if not _ChkLimM(fmois[i], e_fms1, e_fms2):
            cr_ErrMes = f"Burnup: fuel moisture out of range (fraction): {fmois[i]}, (Limits:{e_fms1} ->{e_fms2})"
            return False

        if not (den1 <= dendry[i] <= den2):
            cr_ErrMes = f"Burnup: dry mass density out of range ({e_KgCuM}): {dendry[i]}, Low:{den1} Up:{den2}"
            return False

        if not (sig1 <= sigma[i] <= sig2):
            cr_ErrMes = f"Burnup: sigma out of range ({e_SAV}): {sigma[i]}, Low:{sig1} Up:{sig2}"
            return False

        if not (cht1 <= cheat[i] <= cht2):
            cr_ErrMes = f"Burnup: heat capacity out of range (J/kg/K: {cheat[i]}, Low:{cht1} Up:{cht2}"
            return False

        if not (con1 <= condry[i] <= con2):
            cr_ErrMes = f"Burnup: thermal conductivity out of range (W/m/K): {condry[i]}, Low:{con1} Up:{con2}"
            return False

        if not (tig1 <= tpig[i] <= tig2):
            cr_ErrMes = f"Burnup: ignition temperature out of range ({e_Celsius}): {tpig[i]-e_tpig_adj}, Limits: Lower:{tig1-e_tpig_adj}    Upper:{tig2-e_tpig_adj}"
            return False

        if not (tch1 <= tchar[i] <= tch2):
            cr_ErrMes = f"Burnup: char end pyrolysis temperature out of range ({e_Celsius}): {tchar[i]-e_tchar_adj}, Limits: Lower:{tch1-e_tchar_adj}   Upper:{tch2-e_tchar_adj}"
            return False
    #for i

    if not (fir1 <= fi <= fir2):
        cr_ErrMes = f"Burnup: igniting fire intensity out of range ({e_KwSqM})"

    elif not (ti1 <= ti <= ti2):
        cr_ErrMes = f"Burnup: igniting surface fire resistance time out of range ({e_Second})"

    elif not (u1 <= u <= u2):
        cr_ErrMes = f"windspeed at top of fuelbed out of range ({e_MetSec})"

    elif not (d1 <= d <= d2):
        cr_ErrMes = f"Burnup: depth of fuel bed out of range ({e_Meter})"
        cr_ErrMes += f"\nDepth: {d}, Limit Low:{d1}, High:{d2}"

    elif not (tam1 <= (tamb-273) <= tam2):
        cr_ErrMes = f"Burnup: ambient temperature out of range ({e_Celsius})"

    elif (e_wdf1 <= wdf <= e_wdf2 or wdf == 0) and not (e_dfm1 <= dfm <= e_dfm2):
        cr_ErrMes = f"Burnup: duff moisture out of range (fraction)"

    if cr_ErrMes:
        return False

    return True

'''
// subroutine STEP( dt , MXSTEP , now , maxno , number , wo , alfa ,
//   +                 dendry , fmois , cheat , condry , diam , tpig ,
//   +                 tchar , xmat , tambb , tpdry , fi , flit , fout ,
//   +                 tdry , tign , tout , qcum , tcum , acum , qdot ,
//   +                 ddot , wodot , work , u , d , r0 , dr , ch2o ,
//   +                 ncalls , maxkl , tin , fint , fid )
//
//  Updates status of all fuel component pairs and returns a snapshot
//
//   Input parameters:
//
//        tin =           start of current time step
//        dt =            time step , sec
//        MXSTEP =        max dimension of historical sequences
//        now =           index marks end of time step
//        maxno =         max number of fuel components
//        number =        actual number of fuel components
//        wo =            current ovendry loading for the larger of
//                        each component pair, kg / sq m
//        alfa =          dry thermal diffusivity of component , sq m / s
//        dendry =        ovendry density of component , kg / cu m
//        fmois =         moisture fraction of component
//        cheat =         specific heat capacity of component , J / kg K
//        condry =        ovendry thermal conductivity , w / sq m K
//        diam =          current diameter of the larger of each
//                        fuel component pair , m
//        tpig =          ignition temperature ( K ) , by component
//        tchar =         end - pyrolysis temperature ( K ) , by component
//        xmat =          table of influence fractions between components
//        tambb =         ambient temperature ( K )
//        tpdry =         temperature ( all components ) start drying ( K )
//        fi =            current fire intensity ( site avg ) , kW / sq m
//        work( k ) =     factor of heat transfer rate hbar * (Tfire - Tchar)
//                        that yields ddot( k )
//        fint( k ) =     correction to fi to compute local intensity
//                        that may be different due to k burning
//        fid =           fire intensity due to duff burning ... this is
//                        used to up the fire intensity for fuel pieces
//                        that are burning without interacting with others
//        plus the following constants and bookkeeping parameters
//        u , d , r0 , dr , ch20 , ncalls , maxkl
//
//   Parameters updated [input and output]
//
//        ncalls =        counter of calls to this routine ...
//                                = 0 on first call or reset
//                                cumulates after first call
//        flit =          fraction of each component currently alight
//        fout =          fraction of each component currently gone out
//        tdry =          time of drying start of the larger of each
//                        fuel component pair
//        tign =          ignition time for the larger of each
//                        fuel component pair
//        tout =          burnout time of larger component of pairs
//        qcum =          cumulative heat input to larger of pair , J / sq m
//        tcum =          cumulative temp integral for qcum ( drying )
//        acum =          heat pulse area for historical rate averaging
//        qdot =          history ( post ignite ) of heat transfer rate
//                        to the larger of component pair , W / sq m
//        ddot =          diameter reduction rate , larger of pair , m / s
//        wodot =         dry loading loss rate for larger of pair
//
//   Constant parameters
//
//        u =             mean horizontal windspeed at top of fuelbed
//        d =             fuelbed depth
//        r0 =            minimum value of mixing parameter
//        dr =            max - min value of mixing parameter
//        ch2o =          specific heat capacity of water , J / kg K
//        hvap =          heat of vaporization of water , J / kg
'''
def Step(dt, tin, fid, ncalls, ad_Con):
    nspan = 0
    now = ncalls
    tnow = tin
    tnext = tnow + dt
    tifi = tnow - ((now - 1) * dt) #time when fire ignition phase ended ( at now = 1 )

    rindef = 1.0e+30
    qdavg = 0.0
    qdsum = 0.0
    tspan = 0.0
    deltim = 0.0

    ad_Con = 0
    ncalls += 1

    for k in range(1, number + 1):
        c = condry[k - 1]

        for l in range(k + 1):
            kl = loc(k, l)
            tdun = tout[kl]

            if tnow >= tdun:  #see if k of ( k , l ) pair burned out
                ddot[kl] = 0.0
                wodot[kl] = 0.0
                continue #Go to 10

            if tnext >= tdun:
                tgo = tdun - tnow
                ddot[kl] = diam[kl] / tgo
                wodot[kl] = WOO[kl] / tgo
                ad_Con += Get_Cons(WOO[kl], 0.0)
                WOO[kl] = 0.0
                diam[kl] = 0.0
                continue
            
            # See if k of ( k , l ) pair burned out
            tlit = tign[kl]

            if tnow >= tlit:
                ts = tchar[k - 1]

                if l == 0:
                    r = r0 + 0.5 * dr
                    gi = fi + fid
                elif l == k:
                    r = r0 + 0.5 * (1.0 + flit[k - 1]) * dr
                    gi = fi + flit[k - 1] * fint[k - 1]
                else:                                       #(l!=0 && l!=k)
                    r = r0 + 0.5 * (1.0 + flit[l - 1]) * dr
                    gi = fi + fint[k - 1] + flit[l - 1] * fint[l - 1]

                tf = TempF(gi, r)
                dia = diam[kl]
                HeatExchange(dia, tf, ts, hf, hb, c, e)
                qqq = hb * max(tf - ts, 0.0)
                tst = max(tlit, tifi)
                nspan = max(1, Nint((tnext - tst) / dt)) #nint((tnext-tst)/dt))

                if nspan <= MXSTEP:
                    qdot[kl][nspan - 1] = qqq
                else:                                   #do mu = 2 , MXSTEP
                    for mu in range(2, MXSTEP + 1):
                        qdot[kl][mu - 2] = qdot[kl][mu - 1]
                    qdot[kl][MXSTEP - 1] = qqq

                aint = pow(2, c / hb)
                acum[kl] += (aint * dt)
                tav1 = tnext - tlit
                tav2 = acum[kl] / alfa[k - 1]
                tav3 = pow(2, dia / 4.0) / alfa[k - 1]
                tavg = tav1

                if tav2 < tavg:
                    tavg = tav2

                if tav3 < tavg:
                    tavg = tav3

                index = min(nspan, MXSTEP) #index = 1+min(nspan, MXSTEP)
                qdsum = 0.0
                tspan = 0.0
                deltim = dt

                for index in range(index, 0, -1):
                    index -= 1

                    if index == 0:                  #==1
                        deltim = tnext - tspan - tlit

                    if tspan + deltim >= tavg:
                        deltim = tavg - tspan

                    qdsum += (qdot[kl][index] * deltim)
                    tspan += deltim

                    if tspan >= tavg:
                        break

                qdavg = max(qdsum / tspan, 0.0)
                ddot[kl] = qdavg * work[k - 1]
                dnext = max(0.0, dia - dt * ddot[kl])
                wnext = WOO[kl] * pow(2, dnext / dia)

                if dnext == 0.0 and ddot[kl] > 0.0:
                    tout[kl] = tnow + dia / ddot[kl]
                elif 0.0 < dnext < dia:
                    rate = dia / (dia - dnext)
                    tout[kl] = tnow + rate * dt

                if qdavg <= MXSTEP:                 #<=20.0 in Albini's code
                    tout[kl] = 0.5 * (tnow + tnext)

                ddt = min(dt, (tout[kl] - tnow))
                wodot[kl] = (WOO[kl] - wnext) / ddt
                diam[kl] = dnext
                *ad_Con += Get_Cons(WOO[kl], wnext)
                WOO[kl] = wnext
                continue
            
            #See if k of ( k , l ) has reached outer surface drying stage yet
            dryt = tdry[kl]

            if tnow >= dryt and tnow < tlit:
                if l == 0:
                    r = r0
                    gi = fi + fid
                elif l == k:
                    r = r0
                    gi = fi
                else:                   #if(l!=0 && l!=k)
                    r = r0 + 0.5 * flit[l - 1] * dr
                    gi = fi + flit[l - 1] * fint[l - 1]

                tf = TempF(gi, r)
                ts = tamb
                dia = diam[kl]
                HeatExchange(dia, tf, ts, hf, hb, c, e)
                #call heatx( u , d , dia , tf , ts , hf , hb , c , e )
                dtemp = max(0.0, tf - ts)
                dqdt = hb * dtemp
                qcum[kl] += (dqdt * dt)
                tcum[kl] += (dtemp * dt)
                dteff = tcum[kl] / (tnext - dryt)
                heff = qcum[kl] / tcum[kl]
                tfe = ts + dteff
                dtlite = rindef

                if tfe > (tpig[k - 1] + 10.0):
                    dtlite = TIgnite(tpdry, tpig[k - 1], tfe, condry[k - 1], cheat[k - 1], fmois[k - 1], dendry[k - 1], heff)

                tign[kl] = 0.5 * (dryt + dtlite)
                
                #If k will ignite before time step over , must interpolate 
                if tnext > tign[kl]:
                    ts = tchar[k - 1]
                    HeatExchange(dia, tf, ts, hf, hb, c, e)
                    qdot[kl][0] = hb * max(tf - ts, 0.0)

                continue
            #end if
            
            # If k of ( k , l ) still coming up to drying temperature , accumulate 
            #heat input and driving temperature difference , predict drying start
            if tnow < dryt:
                factor = fmois[k- 1] * dendry[k - 1]
               conwet = condry[k - 1] + 4.27e-04 * factor
            if l == 0:
                   r = r0
                   gi = fi + fid
            elif l == k:
                   r = r0
                   gi = fi
            else:
                   r = r0 + 0.5 * flit[l - 1] * dr
                   gi = fi + flit[l - 1] * fint[l - 1]

            tf = TempF(gi, r)

            if tf <= (tpdry + 10.0):
                   continue

            dia = diam[kl]
            ts = 0.5 * (tamb + tpdry)

            HeatExchange(dia, tf, ts, hf, hb, c, e)

            dtcum = max((tf - ts) * dt, 0.0)
            tcum[kl] += dtcum
            qcum[kl] += (hb * dtcum)
            he = qcum[kl] / tcum[kl]
            dtef = tcum[kl] / tnext
            thd = (tpdry - tamb) / dtef

            if thd > 0.9:
                continue

            biot = he * dia / conwet
            dryt = DryTime(biot, thd)
            cpwet = cheat[k - 1] + ch2o * fmois[k - 1]
            fac = pow(2, 0.5 * dia) / conwet
            fac = fac * cpwet * dendry[k - 1]
            tdry[kl] = fac * dryt

            if tdry[kl] < tnext:
                ts = tpdry
                HeatExchange(dia, tf, ts, hf, hb, c, e)
                dqdt = hb * (tf - ts)
                delt = tnext - tdry[kl]
                qcum[kl] = dqdt * delt
                tcum[kl] = (tf - ts) * delt
            
            #tbar not used anywhere  tbar=0.5*(tpdry+tpig[k-1]);
            #See if ignition to occur before time step complete 
            if tf <= (tpig[k - 1] + 10.0):
                   continue

            dtlite = TIgnite(tpdry, tpig[k - 1], tf, condry[k - 1], cheat[k - 1], fmois[k - 1], dendry[k - 1], hb)
            tign[kl] = 0.5 * (tdry[kl] + dtlite)

            if tnext > tign[kl]:
                   ts = tchar[k - 1]
                   qdot[kl][0] = hb * max(tf - ts, 0.0)
            #end for l
            #end for k

#update fractions ignited and burned out, to apply to next step start
for k in range(1, number + 1):
    flit[k - 1] = 0.0
    fout[k - 1] = 0.0

    for l in range(k + 1):
        kl = loc(k, l)

        if tnext >= tign[kl]:
            flag = True
        else:
            flag = False

        if flag and tnext <= tout[kl]:
            flit[k - 1] += xmat[kl]

        if tnext > tout[kl]:
            fout[k - 1] += xmat[kl]
            
'''
Name: Start
Desc: Initialize time varying quantities and set up work( k )
      The diameter reduction rate of fuel component k is given
      by the product of the rate of heat transfer to it, per
      unit surface area, and the quantity work( k )
'''
def start(dt, now):
    rindef = 1.0e+30
    gd_Fudge1 = 0
    gd_Fudge2 = 0

    ad_Con = 0

    for k in range(1, number + 1): #do k = 1, number
        fout[k - 1] = 0.0
        flit[k - 1] = 0.0
        alfa[k - 1] = condry[k - 1] / (dendry[k - 1] * cheat[k - 1])

        #effect of moisture on burning rate (scale factor)
        delm = 1.67 * fmois[k - 1]
        #effect of componant mass density (empirical)
        heatk = dendry[k - 1] / 446.0
        #empirical burn rate factor J/cu m -K
        heatk = heatk * 2.01e+06 * (1.0 + delm)
        #normalize out driving temperature difference (Tfire-Tchar) to
        #average value of ab experiments used to find above constants
        work[k - 1] = 1.0 / (255.0 * heatk)

        for l in range(0, k + 1):  #do l = 0, k
            kl = loc(k, l)
            tout[kl] = rindef
            tign[kl] = rindef
            tdry[kl] = rindef
            tcum[kl] = 0.0
            qcum[kl] = 0.0
        #end for k
    
    #make first estimate of drying times for all componants
    #these times are usually brief and make litte or no difference
    r = r0 + 0.25 * dr
    tf = TempF(fi, r)
    ts = tamb

    if tf <= (tpdry + 10.0):
        return 1            #stop, igniting fire canno fry fuel

    thd = (tpdry - ts) / (tf - ts)
    tx = 0.5 * (ts + tpdry)

    for k in range(1, number + 1): #do k=1, number
        factor = dendry[k - 1] * fmois[k - 1]
        conwet = condry[k - 1] + 4.27e-04 * factor
        for l in range(0, k + 1):
            kl = loc(k, l)
            dia = diam[kl]
            hf, hb, c, en = HeatExchange(dia, tf, tx, conwet)
            dryt = DryTime(en, thd)
            cpwet = cheat[k - 1] + fmois[k - 1] * ch2o
            fac = (0.5 * dia) ** 2 / conwet
            fac = fac * dendry[k - 1] * cpwet
            dryt = fac * dryt
            tdry[kl] = dryt
            
    # Next, determine which conponants are alight in spreading fire
    tsd = tpdry                     #
    for k in range(1, number + 1): #do k = 1, number
        c = condry[k - 1]
        tigk = tpig[k - 1]
        for l in range(0, k + 1): #do l = 0, k
            kl = loc(k, l)
            dryt = tdry[kl]
            if dryt >= dt:
                continue
            dia = diam[kl]
            ts = 0.5 * (tsd + tigk)
            hf, hb, c, e = HeatExchange(dia, tf, ts, c)
            dtcum = max((tf - ts) * dt, 0.0)
            tcum[kl] += dtcum
            qcum[kl] += hb * dtcum
            he = qcum[kl] / tcum[kl]
            dtef = tcum[kl] / dt
            thd = (tpdry - tamb) / dtef
            if thd > 0.9:
                continue
            biot = he * dia / conwet
            dryt = DryTime(biot, thd)
            cpwet = cheat[k - 1] + ch2o * fmois[k - 1]
            fac = (0.5 * dia) ** 2 / conwet
            fac = fac * cpwet * dendry[k - 1]
            tdry[kl] = fac * dryt

    nlit = 0
    trt = rindef
    
    #determine minimum ignition time and verify ignition exists
    for k in range(1, number + 1): #do k = 1, number
        if flit[k - 1] > 0.0:
            nlit += 1
        for l in range(0, k + 1): #do l = 0, k
            kl = loc(k, l)
            trt = min(trt, tign[kl])

    if nlit == 0:
        return 2                #stop, START ignites no fuel
    
    #deduct trt from all time estimates, resetting time origin
    for k in range(1, number + 1): #do k = 1, number
        for l in range(0, k + 1): #do l =0, k
            kl = loc(k, l)
            if tdry[kl] < rindef:
                tdry[kl] -= trt
            if tign[kl] < rindef:
                tign[kl] -= trt
                
    #Now go through all omonent pairs and establish burning rates
    #for all componants that are ignited, extrapolate to end time dt
    for k in range(1, number + 1): #do k = 1, number
        if flit[k - 1] == 0.0:      
            for l in range(0, k + 1): #do l = 0, k
                kl = loc(k, l)
                ddot[kl] = 0.0
                tout[kl] = rindef
                wodot[kl] = 0.0
        else:
            ts = tchar[k - 1]
            c = condry[k - 1]
            for l in range(0, k + 1):
                kl = loc(k, l)
                dia = diam[kl]
                hf, hb, c, e = HeatExchange(dia, tf, ts, c)
                qdot[kl][now - 1] = hb * max((tf - ts), 0.0)
                aint = (c / hb) ** 2
                ddt = dt - tign[kl]
                acum[kl] = aint * ddt
                ddot[kl] = qdot[kl][now - 1] * work[k - 1]
                tout[kl] = dia / ddot[kl]
                dnext = max(0.0, (dia - ddt * ddot[kl]))
                wnext = WOO[kl] * (dnext / dia) ** 2
                wodot[kl] = (WOO[kl] - wnext) / ddt
                diam[kl] = dnext
                ad_Con += Get_Cons(WOO[kl], wnext)

                WOO[kl] = wnext

                df = 0.0
                if dnext <= 0.0:
                    df = xmat[kl]
                    if kl == 0:
                        gd_Fudge1 = wodot[kl]
                    else:
                        gd_Fudge2 = wodot[kl]
                    wodot[kl] = 0.0
                    ddot[kl] = 0.0

                flit[k - 1] -= df
                fout[k - 1] += df

    ncalls = 0
    return 0

'''
 Name: BRN_Run
 Desc: Run burnup.
 Note-1: a negative value in gf_CriInt set by the caller indicates that 
         the user wants to do the emissions the old(original) way, otherwise
         a positve value will cause the emissions to be done the new way with 
         the new factors. 
         When doing the old way the emission factors are already set here, 
         but when doing the new way the caller needs to supply them, see
         the BRN_SetEmis() function

   In: cr_LoadFN.........name of output Post Load (remaining load)
                         if empty string then no file will be created
       cr_EmisFN........name of output Emissions File, if the is an empty
                         string then no file will be created.
       f_DufConPerCent..Percent of Duff Consumed
                         Send in as a whole number 0 -> 100
                         NOTE: send in a -1 and this will calc duff the
                         old way with a defualt
       f_ConHSFB........total Tons Per Acre consumed of Herb, Shrub,
                        Foliage and Crown Branch,
                        NOTE: send in 0 when running from a 'user' input
                        file, because there is no calculated Herb,Shr,Fol,Bra
  Ret: 1 - OK
       2 - burnup can't ignite
       0 - Error, the message is in the object
'''

'''
 Name: _CompDump
 Desc: Test Code, to dump out FireIntensity() variables to a file
       This one function is used to do all the various functions needed
       included opening and closing file, see code below
 NOTE NOTE: Set percent rotten on GUI to 0 - so there will only be one 
            fuel compent for each of the 1000 Hour 3,6,9,20 or else
            there will be two for each and they will over write each
            other when they get saved (see below)
 NOTE: the file with no path used will go into \FOF_GUI
  In: see caller
      wnoduff.... doesn't appear to be the fuel load but we save and printf it out
                  anyway.
'''



                
'''
test1_HeatExchange = HeatExchange(10, 20, 1, 25, 36, 0.5, 0.5, 0.5)
test2_HeatExchange = HeatExchange(10, 20, 0, 25, 36, 0.5, 0.5, 0.5)

print('test1_HeatExchange = ' + str(test1_HeatExchange))
print('test2_HeatExchange = ' + str(test2_HeatExchange))


test1_loc = loc(16.2, 2)
test2_loc = loc(0, 0,)

print('test1_loc = ' + str(test1_loc))
print('test2_loc = ' + str(test2_loc))

test1_func = func(16.2, 2)
test2_func = func(0, 0,)

print('test1_func = ' + str(test1_func))
print('test2_func = ' + str(test2_func))

test1_DryTime = DryTime(2, 50)
test2_DryTime = DryTime(0.1, 2)
test3_DryTime = DryTime(5, 3)

print('test1_DryTime = ' + str(test1_DryTime))
print('test2_DryTime = ' + str(test2_DryTime))
print('test3_DryTime = ' + str(test3_DryTime))

test1_duff_burn = Duff_CPTS(16.2, 2, 87)
test2_duff_burn = Duff_CPTS(0, 2, 15)
test3_duff_burn = Duff_CPTS(16, 0.5, 51)


print('test1_duff_burn = ' + str(test1_duff_burn))
print('test2_duff_burn = ' + str(test2_duff_burn))
print('test3_duff_burn = ' + str(test3_duff_burn))


test1_duff_cpts = Duff_CPTS(16.2, 2, 15)
test2_duff_cpts = Duff_CPTS(0, 2, 15)
test3_duff_cpts = Duff_CPTS(16, 0, 15)
test4_duff_cpts = Duff_CPTS(16, 0, 0)

print('test1_duff_cpts = ' + str(test1_duff_cpts))
print('test2_duff_cpts = ' + str(test2_duff_cpts))
print('test3_duff_cpts = ' + str(test3_duff_cpts))
print('test4_duff_cpts = ' + str(test4_duff_cpts))
'''

#UTIL functions
'''
 Name: SetLen7
 Desc: Take a 6 char string and put a single blank space on the end.
       I use this for the Mortality species which a mostly 6 chars but
       some are 7, so when I display them I need to make them all the same.
  In: cr...string
'''
def set_len7(cr):
    if len(cr) == 6:
        cr += " "
'''       
Name: Basal_Area
Desc: Get the Basal Area of a number of trees
   In: f_DBH.....diam breast height
       f_Cnt.....number of trees to times by
  Ret: total basal area - square inches
def basal_area(f_DBH, f_Cnt):
    r = f_DBH / 2
    f = 3.14159 * (r * r)
    return f * f_Cnt
'''

def calc_scorch(f_flame):
    f = f_flame / 0.45
    g = math.pow(f, 2.174)
    h = math.pow(g, 0.667)
    return h

'''
 Name: Calc_Flame
 Desc: Calculate the flame length from the scorch height
  Orig FORTRAN statement  'SCORCH_TO_FLAME = 0.45 * (flame**1.5)**0.46'
   In: f_XFI......scorch height
  Ret: flame length
'''
def calc_flame(f_XFI):
    g = math.pow(f_XFI, 1.5)
    f = 0.45 * math.pow(g, 0.46)
    return f
'''
 Name: Blk_End_Line
 Desc: Go thru a string looking for a carriage ret or other char that
         specifies the end of a line (line of text from a file)
         from that point fill the reset of the string with blank chars
         and null term the string
   In: cr_Line......String
       i_Len........Length
  Out: cr_Line......String with end blanked out
'''
def blk_end_line(cr_Line, i_Len):
    j = 0
    for i in range(i_Len):
        if ord(cr_Line[i]) < 25:
            j = 1
        if j == 1:
            cr_Line = cr_Line[:i] + " " + cr_Line[i+1:]
    return cr_Line
'''
 Name: ToInt
 Desc: Get an integer from specified cols of a buffer, and convert it to an
       integer.
   In: cr_RB.....rec buffer
       iA_Col....starting Col  NOTE first col is 1
       iB_Col....ending Col
  Out: ai........convert integer
'''
def to_int(cr_RB, iA_Col, iB_Col):
    return int(cr_RB[iA_Col-1:iB_Col])
'''
 Name: ToStr
 Desc: Get a string from specified cols of a buffer, move and Null term it
   In: cr_Int....rec buffer
       iA_Col....starting Col  NOTE first col is 1
       iB_Col....ending Col
  Out: cr_Out....moved and Null terminated string
'''

def to_str(cr_RB, iA_Col, iB_Col):
    return cr_RB[iA_Col-1:iB_Col]

'''
Name: ToFlo
 Desc: Get a float  from specified cols of a buffer, and convert it to a
       float.
 NOTE: If missing set it to 0
   In: cr_RB.....rec buffer
       iA_Col....starting Col  NOTE first col is 1
       iB_Col....ending Col
  Out: af........convert float
'''

def to_flo(cr_RB, iA_Col, iB_Col):
    return float(cr_RB[iA_Col-1:iB_Col])
'''
Name: isBlank
 Desc: See if a line contains only blanks or is empty.
   In: cr......string
  Ret: 1....Blank Line
       0....not Empty
'''

def is_blank(cr):
    return not cr.strip()
'''
Name: isBlank_Tab
 Desc: See if a line contains only blanks, is empty
 NOTE: This also checks for tab charaters in the line, tabs will also
       make the line appear to be empty.
   In: cr......string
  Ret: 1....Blank Line
       0....not Empty
'''

def is_blank_tab(cr):
    return not cr.strip() or '\t' in cr
'''
 Name: isBlankCR
 Desc: See if a line contains only blanks and or car ret, line feed
   In: cr......string
  Ret: 1....Blank Line
       0....not Empty
'''

def is_blank_cr(cr):
    return not cr.strip() or '\n' in cr or '\r' in cr
'''
 Name: Trim_LT
 Desc: Remove Leading & Trailing blanks from a string.
 NOTE: This will leave any embedded blanks intact.
       see the Rem_LT_Blanks function
   In: cr.......String
'''

def trim_lt(cr):
    return cr.strip()

'''
Name: Left_Just
 Desc: Left Justify a null terminated string
'''

def left_just(cr):
    return cr.lstrip()
'''
 Name: StrRepChr
 Desc: Replace all the characters in a string with another character
       String must be NULL terminated
   In: c_This....find this char in string
       c_That....new char to be put into string
 In/Out:  cr.....null term string
'''

def str_rep_chr(cr, c_This, c_That):
    return cr.replace(c_This, c_That)
'''
  Name: Rem_Path
  Desc: Remove the path from a file name string. This can be
    In: cr_Arg......In string
   Out: cr_New......Extracted file name
'''

def rem_path(cr_Arg):
    iX = cr_Arg.rfind("\\")
    if iX != -1:
        return cr_Arg[iX+1:]
    return cr_Arg
'''
 Name: Remove_FN
 Desc: Remove the File name from a Path File Name string
   In: cr......Path File Name
  Out: cr......Path with File Name removed
'''
def remove_fn(cr):
    iX = cr.rfind("\\")
    if iX != -1:
        return cr[:iX+1]
    return cr

'''* Name: EndNull
* Desc: Take the blank chars off the end of a string by replacing the first
*       blank with a null char.
* In/Out: cr.....string
'''
def end_null(cr):
    i = 0
    for c in cr:
        if c == ' ':
            cr = cr[:i] + '0' + cr[i+1:]
            break
        i += 1
    return cr

'''
Name: isFile
 Desc: See if a path - file name is there,
   In: cr_PathFN...Path and file name
  Ret: 1  file is there,
       0  No File exists
'''

def is_file(cr_PathFN):
    try:
        with open(cr_PathFN, 'r'):
            return True
    except FileNotFoundError:
        return False
    
'''
 length unit conversions
'''

def inch_meter(f_Inch): #inch to meter
    f_InchinMeter = 39.37
    return f_Inch / f_InchinMeter

def inch_to_cent(f_Inch): #inch to centimeter
    return f_Inch * 2.54

def cent_to_inch(f_Cent): #centimeter to inch
    return f_Cent * 0.393701

def mm_to_inch(mm): #mm to inch
    return mm * 0.0393700787



'''
Name: TPA_To_KiSq
Desc: Convert Tons Per Acre to Kilograms per square meter
  Ret: answer
'''

def tpa_to_kisq(tpa):
    g = 4.46
    return tpa / g
'''
 Name: KgSq_To_TPA
 Desc: Convert Killgrams Squared to Tons Per Acre
  Ret: answer
'''

def kgsq_to_tpa(kgsq):
    f = 1 / tpa_to_kisq(1)
    return kgsq * f

'''
Name: KgSq_To_Pnd
Desc: Kilograms Square meter to pounds per acre
'''

def kgsq_to_pnd(kgsq):
    g = kgsq_to_tpa(kgsq)
    return g * 2000.0

'''
Name: PndAcre_To_GramSqMt
Desc: Conver Pounds per ace to Grams per square meter
  searched and found this on Google
  1 pounds per acre = 0.112085116 grams per (square meter)'''

def pndacre_to_gramsqmt(pnd):
    return pnd * 0.112085116

'''
 Name: HrMinSec
Desc: Covert a number of seconds to 'Hr:Mn:Se' as a string
       Example: 4984 will get you  '01:23:04'
   In: i_Seconds....total number of seconds
  Out: cr_Out.......out string, see above comments
'''

def hr_min_sec(seconds):
    i_sec = seconds % 60
    i = seconds // 60
    i_min = i % 60
    i = i // 60
    i_hr = i % 60
    return f"{i_hr:02d}:{i_min:02d}:{i_sec:02d}"

'''
 Name: _GetLine
 Desc: Get a single line of data from a larger string, the larger string
        is the text from an Window Edit Text Box on the screen, like the
        Species window.
 NOTE:  Lines are serparated with carrige return and line feeds, that's
        how text edit boxes end lines.
   In:  cr_Bur....larger string, to get line from
        i_Row.....row to extract, starting at 0
  Out:  cr_Line...line of text
  Ret:  1 ok,  0 no more lines...
'''

def get_line(bur, row):
    lines = bur.split('\n')
    if row < len(lines):
        return lines[row].strip()
    else:
        return None
'''
Name: TPA_To_MTPH
 Desc: Convert Tons Per Acre to Metric Tons Per Hectare
 A metric ton = a megagram (Mg)
   In: tons per acre
  Ret: metric tons per hectare
'''

def tpa_to_mtph(tpa):
    return 0.907184 * tpa

'''
Name: MTPH_To_TPA
 Desc: Convert Metric Tons Per Hectare to Tons Per Acre
       A metric ton = a megagram (Mg)
   In: metric tons per hactare
  Ret: tons per acre
'''

def mtph_to_tpa(mtph):
    return mtph / 2.242

'''
Name _stristr 
 Desc: My case insensitve find sub-string function
 Is the B string in the A string
'''
def stristr(a, b):
    return a.lower().find(b.lower())
'''
Name: LEM_Put
 Desc: Log logic error message
       This function was basically put in place while developing to catch
       any logic errors in the code. Chance are it will never to get 
       called now, so I have it doing nothing. But the output could get
       directed the console or a file. 
'''

