from fofem_datatypes import *
from fofem_globdefines import *
from fofem_utils import *

#import fuelbed data
FCCS_FILE = "/Users/jessica/Documents/SJSU/Work/fofem code/fofem fccs inputs.csv"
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

fuelbed_id = fof_fccs['Fuelbed']
duff_load = fof_fccs['Duff']
depth = fof_fccs['Depth']
litter = fof_fccs['Litter'] 
woody_1h = fof_fccs['1Hr']
woody_10h = fof_fccs['10Hr']
cover_group = fof_fccs['CTG'].map(cover_group_dict).fillna(fof_fccs['CTG']) #remap cover group codes with names, preserve empty covergroups

"""!!!!!!!USER INPUTS!!!!!!!"""
dfm = 0.1  #this will come from real data eventually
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
def duff_eq1(dfm):      
    if dfm <= 160:
        f_DufConPerCent = 97.1-(0.519*dfm)
    elif dfm <= (97.1/0.519):
        f_DufConPerCent = 16.3
     
    else:
        f_DufConPerCent = 0
    
    return f_DufConPerCent
    
      
'''
Equation 2:    
 Used for predicting percent duff consumption (%DC) from entire or average duff moisture (EDM) content in the Interior West and Pacific West.  This equation is also the default equation that FOFEM uses when it cannot find another duff consumption algorithm.
  %DC = 83.7 - 0.426 EDM   
 Source: Brown, J.K., Marsden, M.M., Ryan, K.C., Reinhardt, E.D. 1985. Predicting duff and woody fuel consumed by prescribed fire in the northern Rocky Mountains. USDA Forest Service Res. Pap. INT-337. 
'''
def duff_eq2(dfm):
    if dfm >= (87.7/0.426):
      f_DufConPerCent = 0
    else:
      f_DufConPerCent = 87.7-(0.426*dfm)

    return f_DufConPerCent

'''
Equation 3:
 Used for predicting percent duff consumption (%DC) from NFDR 1000 hour moisture (NFDTH) content in the Interior West, Pacific West, and North East.  
 %DC = 114.7 - 4.20 NFDTH 
 Source: Brown, J.K., Marsden, M.M., Ryan, K.C., Reinhardt, E.D. 1985. Predicting duff and woody fuel consumed by prescribed fire in the northern Rocky Mountains. USDA Forest Service Res. Pap. INT-337
'''    
def duff_eq3(dfm):
    #dfm = moistdw1000
    f_DufConPerCent = 117.7 - (4.2*dfm)
    if f_DufConPerCent < 0:
        f_DufConPerCent = 0
        
    return f_DufConPerCent

'''
Equation 4: 
Used for predicting percent duff consumption (%DC) from lower duff moisture (LDM) content in the Interior West and Pacific West for natural fuels in the ponderosa pine groups. 
%DC = 89.9 - 0.55 LDM   
 Source: Harrington, M.G. 1987. Predicting reduction of natural fuels by prescribed burning under ponderosa pine in southeastern Arizona. USDA Forest Service Res. Note  RM-472. 
'''
def duff_eq4(dfm):
    f_DufConPerCent = 89.9 - (0.55*dfm)
    if f_DufConPerCent < 0:
        f_DufConPerCent = 0
        
    return f_DufConPerCent
'''
Equation 5: Used for predicting duff depth consumption (DDC) from lower duff moisture (LDM) content in the Interior West and Pacific West (DPRE = pre fire duff depth).
DDC = 1.028 - 0.0089 LDM + 0.417 DPRE
percent consumed = depth reduction/depth *100
Source: Brown, J.K., Marsden, M.M., Ryan, K.C., Reinhardt, E.D. 1985. Predicting duff and woody fuel consumed by prescribed fire in the northern Rocky Mountains. USDA Forest Service Res. Pap. INT-337. 
'''
def duff_eq5(dfm, depth): 
    depth_reduction = 1.028 - (0.0089*dfm) + (0.417*depth)
    if depth_reduction < 0:
        depth_reduction = 0
    
    f_DufConPerCent = depth_reduction/depth*100

    return f_DufConPerCent

'''
 Equation 6:  Used for predicting duff depth consumption (DDC) from entire or average duff moisture (EDM) content in the Interior West and Pacific West
   (DPRE = pre fire duff depth). This equation is also the default equation that FOFEM uses when it cannot find another duff consumption algorithm.
DDC = 0.8811 - 0.0096 EDM + 0.439 DPRE 
percent consumed = depth reduction/depth *100
Source: Brown, J.K., Marsden, M.M., Ryan, K.C., Reinhardt, E.D. 1985. Predicting duff and woody fuel consumed by prescribed fire in the northern Rocky Mountains. USDA Forest Service Res. Pap. INT-337.
'''
def duff_eq6(dfm, depth):
    depth_reduction = 0.8811 - (0.0096*dfm) + (0.439*depth)
    if depth_reduction < 0:
        depth_reduction = 0

    f_DufConPerCent = depth_reduction/depth*100

    return f_DufConPerCent


'''
Equation 7: Used for predicting duff depth consumption (DDC) from NFDR 1000 hour moisture (NFDTH) content in the Interior West, Pacific West, and North East (DPRE = pre fire duff depth). 
DDC = 1.773 - 0.1051 NFDTH + 0.399 DPRE 
percent consumed = depth reduction/depth *100
Source: Brown, J.K., Marsden, M.M., Ryan, K.C., Reinhardt, E.D. 1985. Predicting duff and woody fuel consumed by prescribed fire in the northern Rocky Mountains. USDA Forest Service Res. Pap. INT-337.
'''
def duff_eq7(dfm, depth):
    #dfm = moistdw1000
    depth_reduction = 1.773 - (0.1051*dfm) + (0.399*depth)
    if depth_reduction < 0:
        depth_reduction = 0

    f_DufConPerCent = depth_reduction/depth*100

    return f_DufConPerCent

'''
Equation 15:  Used for predicting residual duff depth (RD) from average duff moisture (EDM) and preburn duff depth (DPRE). (PINE=1 if cover group is jack pine or 0 if other). 
This equation was based on data assimilated from many studies and is used where a more site specific equation is lacking. 
RD = -0.791 + 0.004 EDM + 0.8 DPRE + 0.56 PINE 
subtract from DPRE to get depth reduction
percent consumed = depth reduction/depth *100
Source: Reinhardt, E.D., Keane, R.E., Brown, J.K., Turner, D.L. 1991. Duff consumption from prescribed fire in the U.S. and Canada: a broadly based empirical approach. Proceedings, 11th Conference on Fire and Forest Meteorology. 
'''
def duff_eq15(dfm, depth, cover_group):
    #dfm = moistdw1000

    if cover_group == "jack_red_pine":
        pine = 1
    else:
        pine = 0

    residual_duff_depth = -0.791 - (0.004*dfm) + (0.8*depth) + (0.56*pine)
    depth_reduction = depth - residual_duff_depth  

    if depth_reduction > depth:
        depth_reduction = depth
    if depth_reduction < 0:
        depth_reduction = 0
    
    f_DufConPerCent = depth_reduction/depth*100

    return f_DufConPerCent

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
def duff_eq16(duff_load, dfm, litter, woody_1h, woody_10h):

    duff_litter_load = litter + duff_load + woody_10h + woody_1h
    litter_load = litter + woody_10h + woody_1h

    if duff_litter_load > 0:
        duff_litter_consumed = 3.4958 * (0.3833*duff_litter_load) - (0.237*dfm)-(5.6075/duff_litter_load)
    else:
        duff_litter_consumed = 0
    if duff_litter_consumed <= litter_load:
        f_DufConPerCent = 0
    else:
        f_DufConPerCent = 100*((duff_litter_load - litter_load)/(duff_litter_consumed-litter_load))
        
    if f_DufConPerCent < 0:
        f_DufConPerCent = 0

    return f_DufConPerCent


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
def duff_eq20(duff_load, dfm, depth):
    mineral_content = 5.0
    
    duff_load10th = duff_load/(depth*10) #amount of duff per 10th of inch

    if depth >= 4:                     #have at least one layer
        duff_per_layer = duff_load10th*40   #duff in a 4 inch layer
    else:
        duff_per_layer = duff_load               #only one layer, use all duff_load

    depth_remaining = depth
    duff_remaining = duff_load
    mc_layer = dfm*100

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
    f_DufConPerCent = (total_duff_consumed/duff_load)*100
    
    return f_DufConPerCent

#end numbered duff equations


def calc_duff_consumed(duff_load, f_DufConPerCent):
    #calculate amount of duff consumed
    if duff_load != 0:
        duff_consumed = duff_load*(f_DufConPerCent/100)
    if f_DufConPerCent > duff_load:
        duff_consumed = duff_load
    return duff_consumed


#regional duff calcs

def duff_default(dfm): 
    #if no other equations are better fits
    f_DufConPerCent = duff_eq2(dfm) #eq 2
    return f_DufConPerCent

def duff_south_east(duff_load, dfm, depth, cover_group):
    if cover_group == 'pocosin':
        f_DufConPerCent = duff_eq20(duff_load, dfm, depth) #eq 20
    else: 
        f_DufConPerCent = duff_eq16(duff_load, dfm, litter, woody_1h, woody_10h) #eq 16
    return f_DufConPerCent
    
def duff_north_east(duff_load, dfm, depth, cover_group):
    if cover_group == 'white_pine_hemlock':
        duff_default(dfm) #eq 2
    elif (cover_group == 'jack_red_pine') or (cover_group == 'balsam_black_red_white_spruce'):
        f_DufConPerCent = duff_eq15(dfm, depth, cover_group) #eq 15
    return f_DufConPerCent
 

def duff_manager(duff_load, depth, dfm, cover_group, region):
    if dfm < 0.1: #dfm must be greater than 0.1 to prevent problems in the soil heating model
        f_DufConPerCent = 100 
        return f_DufConPerCent
        #do duff calculations
    if duff_load > 0:
        if cover_group == "piles":                      #calculate percent consumed for outlier cover_groups
            #piles always consume 10%
            f_DufConPerCent = 10
            return f_DufConPerCent 
        elif cover_group == "shrub_chaparral":
            #always 100% consumption in chaparall
            f_DufConPerCent = 100
            return f_DufConPerCent
        else:                                           #calculate percent consumed for regions
            if region == 'pacific_west' or region == 'interior_west':
                f_DufConPerCent = duff_default(dfm)
                                   
            elif region == 'north_east':
                f_DufConPerCent = duff_north_east(duff_load, depth, dfm, cover_group)  
                               
            elif region == 'south_east':
                f_DufConPerCent = duff_south_east(duff_load, depth, dfm, cover_group)
                
            else: f_DufConPerCent = f_DufConPerCent = duff_eq2(dfm) #eq 2
            return f_DufConPerCent
        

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
test_duff_mng1 = duff_manager(16, 4, 0.01, 'pocosin', 'south_east')  #low dfm 100% consumption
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
