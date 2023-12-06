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

#funciton definitions:

''' 
Name: BRN_Intensity
Desc: Calculate Intensity for Herb, Shrub, Foliga and Branch,it will be added to first line in Emissions File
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
Name: FireIntensity
Desc:  Computes fi = site avg fire intensity given the burning rates of all
interacting pairs of fuel components [ wodot ] , the mineral ash content
of each component [ ash ] , the heat of combustion value [ htval ] for
each , and the number of fuel components [ number ] , where max = maxno.
fi is in kW / sq m , while htval is in J / kg.
fint( k ) is the correction to fi to adjust
the intensity level to be the local value where size k is burning.
In: 
Out: ad_pcSmokeCon .......percent that was consumed by smoldering
Ret: Fire Intensity
'''
def FireIntensity():
    
    d_TotSmo = 0
    d_TotFla = 0

    wnoduff_sum = 0
    noduffsum = wnoduff_sum
    sum = noduffsum

    for k in range(1, number):
        wdotk = wnoduff = 0
        for l in range(0, k):
            kl = loc(kl)
            wdotk = wdotk + wodot[kl]
        term =(1-ash[k-1])*htval[k-1]*wdotk*0.001
        ark = area[kl]
        if ark > e_small:
            fint[k-1] = term/ark-term
        else:
            fint[k-1] = 0
        
        ko = loc[k, 0]
        wnoduff = wdotk - wodot[k0]

        noduffterm = (1-ash[k-1])*htval[k-1]*wnoduff*0.001

        if wnoduff > 0:
            fracf = wnoduff/wdotk
            test = fracf*fint[k-1]
        else:
            test = 0

        #smoldering or flaming decision
        if test > 15/ark-15: #15 KW m-2 is switch
            d_TotFla = dTotFla + wnoduff
        else:
            d_TotSno = d_TotSmo + wnoduff

        sum = sum + term
        noduffsum = noduffsum + noduffterm
        wnoduffsum = wnoduffsum + wnoduff
    
    d = d_TotFla + d_TotSmo  #total consumed
    if d != 0:
        ad_pcSmoCon = d_TotSmo/d
    else:
        ad_pcSmoCon = 0
    return sum

'''
Name: DryTime
Desc: subroutine DRYTIM( enu , theta , tau )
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
