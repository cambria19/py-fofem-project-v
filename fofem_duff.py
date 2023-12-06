from fofem_datatypes import*
from fofem_globdefines import *
import math
import logging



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
def duff_eq1(duff:DuffCon, params:SimParams):      
    if params.f_DFM <= 160:
        duff.f_per = 97.1-(0.519*params.f_DFM)
    elif params.f_DFM <= (97.1/0.519):
        duff.f_Per = 16.3
      
      
'''
Equation 2:    
 Used for predicting percent duff consumption (%DC) from entire or average duff moisture (EDM) content in the Interior West and Pacific West.  This equation is also the default equation that FOFEM uses when it cannot find another duff consumption algorithm.
  %DC = 83.7 - 0.426 EDM   
 Source: Brown, J.K., Marsden, M.M., Ryan, K.C., Reinhardt, E.D. 1985. Predicting duff and woody fuel consumed by prescribed fire in the northern Rocky Mountains. USDA Forest Service Res. Pap. INT-337. 
'''
def duff_eq2(duff:DuffCon, params:SimParams):
    duff.f_Per = 83.7-(0.426*params.f_DFM)



'''
Equation 3:
 Used for predicting percent duff consumption (%DC) from NFDR 1000 hour moisture (NFDTH) content in the Interior West, Pacific West, and North East.  
 %DC = 114.7 - 4.20 NFDTH 
 Source: Brown, J.K., Marsden, M.M., Ryan, K.C., Reinhardt, E.D. 1985. Predicting duff and woody fuel consumed by prescribed fire in the northern Rocky Mountains. USDA Forest Service Res. Pap. INT-337
'''    
def duff_eq3(duff:DuffCon, params:SimParams):
    #params.f_DFM = moistdw1000
    duff.f_Per = 117.7 - (4.2*params.f_DFM)
 

'''
Equation 4: 
Used for predicting percent duff consumption (%DC) from lower duff moisture (LDM) content in the Interior West and Pacific West for natural fuels in the ponderosa pine groups. 
%DC = 89.9 - 0.55 LDM   
 Source: Harrington, M.G. 1987. Predicting reduction of natural fuels by prescribed burning under ponderosa pine in southeastern Arizona. USDA Forest Service Res. Note  RM-472. 
'''
def duff_eq4(duff:DuffCon, params:SimParams):
    duff.f_Per = 89.9 - (0.55*params.f_DFM)


'''
Equation 5: Used for predicting duff depth consumption (DDC) from lower duff moisture (LDM) content in the Interior West and Pacific West (DPRE = pre fire duff depth).
DDC = 1.028 - 0.0089 LDM + 0.417 DPRE
percent consumed = depth reduction/depth *100
Source: Brown, J.K., Marsden, M.M., Ryan, K.C., Reinhardt, E.D. 1985. Predicting duff and woody fuel consumed by prescribed fire in the northern Rocky Mountains. USDA Forest Service Res. Pap. INT-337. 
'''
def duff_eq5(duff:DuffCon, params:SimParams): 
    duff.f_Red = 1.028 - (0.0089*params.f_DFM) + (0.417*flinput.f_Depth)
    duff.f_Per = duff.f_Red/flinput.f_Depth*100
  

'''
 Equation 6:  Used for predicting duff depth consumption (DDC) from entire or average duff moisture (EDM) content in the Interior West and Pacific West
   (DPRE = pre fire duff depth). This equation is also the default equation that FOFEM uses when it cannot find another duff consumption algorithm.
DDC = 0.8811 - 0.0096 EDM + 0.439 DPRE 
percent consumed = depth reduction/depth *100
Source: Brown, J.K., Marsden, M.M., Ryan, K.C., Reinhardt, E.D. 1985. Predicting duff and woody fuel consumed by prescribed fire in the northern Rocky Mountains. USDA Forest Service Res. Pap. INT-337.
'''
def duff_eq6(duff:DuffCon, params:SimParams,):
    duff.f_Red = 0.8811 - (0.0096*params.f_DFM) + (0.439*flinput.f_Depth)
    duff.f_Per = duff.f_Red/flinput.f_Depth*100
  
    
'''
Equation 7: Used for predicting duff depth consumption (DDC) from NFDR 1000 hour moisture (NFDTH) content in the Interior West, Pacific West, and North East (DPRE = pre fire duff depth). 
DDC = 1.773 - 0.1051 NFDTH + 0.399 DPRE 
percent consumed = depth reduction/depth *100
Source: Brown, J.K., Marsden, M.M., Ryan, K.C., Reinhardt, E.D. 1985. Predicting duff and woody fuel consumed by prescribed fire in the northern Rocky Mountains. USDA Forest Service Res. Pap. INT-337.
'''
def duff_eq7(duff:DuffCon, params:SimParams):
    #params.f_DFM = moistdw1000
    duff.f_Red = 1.773 - (0.1051*params.f_DFM) + (0.399*flinput.f_Depth)
    duff.f_Per = duff.f_Red/flinput.f_Depth*100
  

'''
Equation 15:  Used for predicting residual duff depth (RD) from average duff moisture (EDM) and preburn duff depth (DPRE). (PINE=1 if cover group is jack pine or 0 if other). 
This equation was based on data assimilated from many studies and is used where a more site specific equation is lacking. 
RD = -0.791 + 0.004 EDM + 0.8 DPRE + 0.56 PINE 
subtract from DPRE to get depth reduction
percent consumed = depth reduction/depth *100
Source: Reinhardt, E.D., Keane, R.E., Brown, J.K., Turner, D.L. 1991. Duff consumption from prescribed fire in the U.S. and Canada: a broadly based empirical approach. Proceedings, 11th Conference on Fire and Forest Meteorology. 
'''
def duff_eq15(duff:DuffCon, flinput:FuelloadInput, params:SimParams):
    #params.f_DFM = moistdw1000

    if flinput.covergroup == e_Covergroup.RedJacPin:
        pine = 1
    else:
        pine = 0

    residual_duff_depth = -0.791 - (0.004*params.f_DFM) + (0.8*flinput.f_Depth) + (0.56*pine)  
    
    duff.f_Red = flinput.f_Depth - residual_duff_depth  

    if duff.f_Red > flinput.f_Depth:
        duff.f_Red = flinput.f_Depth
        
    if residual_duff_depth < 0:
        residual_duff_depth  = 0 
    if flinput.f_Depth > 0:
        duff.f_Per = duff.f_Red/flinput.f_Depth*100
    else:
        duff.f_Per = 0
        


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
def duff_eq16(duff:DuffCon, flinput:FuelloadInput, params:SimParams):

    duff_litter_load = flinput.f_Lit + flinput.f_Duff + flinput.f_DW1 + flinput.f_DW10
    litter_load = flinput.f_Lit + flinput.f_DW1 + flinput.f_DW10
 

    if duff_litter_load > 0:
        duff_litter_consumed = 3.4958 * (0.3833*duff_litter_load) - (0.237*params.f_DFM)-(5.6075/duff_litter_load)
    else:
        duff_litter_consumed = 0
        
    if duff_litter_consumed <= litter_load:
        duff.f_Per = 0
    
    if (duff_litter_load - litter_load) != 0:
        duff.f_Per = max(100*((duff_litter_load - litter_load)/(duff_litter_consumed-litter_load)), 0)
    else:
        duff.f_Per = 0
        
'''
Equation 17: Piles: FOFEM assumes nominal duff consumption in pile burning (Below the piles). 
%DR=% duff reduction %DR = 10% 
Source: Anecdotal evidence 
'''
def duff_eq17(duff:DuffCon):
        duff.f_Per = 10
      
    

'''
Equation 19: Chaparral: FOFEM assumes complete duff consumption in chaparral types.
 %DR=% duff reduction %DR = 100%
Source: Anecdotal evidence 
'''
def duff_eq19(duff:DuffCon):
        duff.f_Per = 100
        

        

#Equation 20:  Pocosin: Calculates root mat percent biomass consumption (%DR) for deep organic soils in the pocosin cover groups in the southeast US.  
#NOTE: This equations does not predict consumption of muck soils underlying the root mat.  The root mat and is divided into layers of no more than 4” thickness. 
#Consumption of each layer is calculated separately then summed as the total estimated consumption. Moisture content of layer 1 (MCLayer) is the duff moisture content set on the UI. 
#Moisture content of layers 2, 3, 4, and 5 are 3%, 9%, 18% and 30% greater, respectively, than the moisture content of layer 1. 
#Moisture content of layers 6 and greater are 12% higher than each previous layer. Percent consumption of each layer is calculated using the following logic: 
#If MCLayer <10 then %DR=100%  
#If MCLayer > 10 and MCLayer <30 then %DR = Load * (0.949932 + ((30- MCLayer)*0.00251)) 
#If MCLayer > 30 and MCLayer < 140 then %DR =  Load *(1/(1 + (EXP(-1*(2.033-(0.043* MCLayer) + (0.44*Mineral Content*)))))) 
#If MCLayer > 140 and MCLayer < 170 then %DR = Load * (0.143441-((MCLayer -140)*0.0049))
#If MCLayer > 170 then %DR=0% *Mineral content is set to 5%
#Source: Reardon 2016, per. comm.; Reardon, James; Hungerford, Roger; Ryan, Kevin 2007. Factors affecting sustained smoldering in organic soils from pocosin and pond pine woodland wetlands. International Journal of Wildland Fire. 16: 107-118.  

def duff_eq20(duff:DuffCon, flinput:FuelloadInput, params:SimParams):
    logging.debug('starting duff eq 20')
    mineral_content = 5.0
    
    if flinput.f_Depth > 0:
        duff_load10th = flinput.f_Duff/(flinput.f_Depth*10) #amount of duff per 10th of inch
    else:
        duff.f_Per = 0
        logging.debug("No duff consumption because there is no duff")
        return

    if flinput.f_Depth >= 4:                            #have at least one layer
        duff_per_layer = duff_load10th*40             #duff in a 4 inch layer
        logging.debug('multiple layers of duff remain')
    else:
        duff_per_layer = flinput.f_Duff               #only one layer, use all flinput.f_Duff
        logging.debug('last layer of duff')

    depth_remaining = flinput.f_Depth
    duff_remaining = flinput.f_Duff
    mc_layer = params.f_DFM #moisture content of layer, increases with depth

    moisture_increment = 0
    total_duff_consumed = 0

    #loop through the layers

    for layer in range(250):
        if mc_layer < 10: 
            f_Per = 1
            logging.debug("moisture content case 1")
        elif (mc_layer >= 10) and (mc_layer < 30): 
            f_Per = 1-(mc_layer*0.00167)
            logging.debug("moisture content case 2")
        elif (mc_layer >= 30) and (mc_layer < 140):
            f_Per = (1.0 /(1.0 + ( math.exp(-1.0 *(2.033 - (0.043 * mc_layer) + ( 0.44 * mineral_content))))))
            logging.debug("moisture content case 3")
        elif (mc_layer >= 140) and (mc_layer < 170):
            f_Per = 0.143441 - (( mc_layer - 140.0) * 0.0049)
            logging.debug("moisture conetent case 4")
        elif (mc_layer >= 170):
            f_Per = 0
            logging.debug("moisture content case 5")
        
        total_duff_consumed = total_duff_consumed + (duff_per_layer * f_Per)
        logging.debug("total duff consumed up to this point = " + str(total_duff_consumed))

        if depth_remaining < 4:
            logging.debug("end function because all duff layers have been accounted for")
            break
        
        logging.debug("on to next duff layer")    
        depth_remaining = depth_remaining - 4
        duff_remaining = duff_remaining-duff_per_layer

        if depth_remaining < 4:
            duff_per_layer = duff_remaining

        moisture_increment = moisture_increment + 3
        if moisture_increment > 12:
            moisture_increment = 12
        
        mc_layer = mc_layer + moisture_increment
        logging.debug('new mc_layer is =' + str(mc_layer))
        #end loop
        
    duff.f_Per = (total_duff_consumed/flinput.f_Duff)*100
    

   


#end numbered duff equations

def calc_duff_consumed(duff:DuffCon, flinput:FuelloadInput):
    #calculate amount of duff consumed
    if flinput.f_Duff != 0:
        duff_consumed = flinput.f_Duff*(duff.f_Per/100)
    if duff.f_Per > flinput.f_Duff:
        duff_consumed = flinput.f_Duff
    return duff_consumed


#regional duff calcs

def duff_default(duff:DuffCon):
    #if no other equations are better fits
    duff.i_PerEqu = 2
    

def duff_south_east(duff:DuffCon, flinput:FuelloadInput, params:SimParams):
    if flinput.covergroup == e_Covergroup.Pocosin:
        duff.i_PerEqu = 20
    else: 
        duff.i_PerEqu = 16
    
def duff_north_east(duff:DuffCon, flinput:FuelloadInput, params:SimParams):
    if flinput.covergroup == e_Covergroup.WhiPinHem:
        duff.i_PerEqu = 2
    elif (flinput.covergroup == e_Covergroup.RedJacPin) or (flinput.covergroup == e_Covergroup.BalBRWSpr):
        duff.i_PerEqu = 15
        
def call_duff_eq(duff:DuffCon, flinput:FuelloadInput, params:SimParams):
    if duff.i_PerEqu == 2:
        duff_eq2(duff, params)
    elif duff.i_PerEqu == 15:
        duff_eq15(duff, flinput, params) 
    elif duff.i_PerEqu == 16:
        duff_eq16(duff, flinput, params)
    elif duff.i_PerEqu == 17:
        duff_eq17(duff)
    elif duff.i_PerEqu == 19:
        duff_eq19(duff)
    elif duff.i_PerEqu == 20:
        duff_eq20(duff, flinput, params)
 
 
def duff_manager(duff:DuffCon, flinput:FuelloadInput, params:SimParams):
    #if params.f_DFM < 0.1: #params.f_DFM must be greater than 0.1 to prevent problems in the soil heating model
     #   duff.f_Per = 100 
    
    if flinput.f_Duff > 0:
        if e_FuelCat.Piles == fuel_cat:                      #calculate percent consumed for outliers
            #piles always consume 10%
            duff.i_PerEqu = 17
        elif flinput.covergroup == e_Covergroup.ShrubGroupChaparral:
            #always 100% consumption in chaparall
            duff.i_PerEqu = 19
        else:                                                 #calculate percent consumed for regions
            if flinput.region == e_Region.PacificWest or flinput.region == e_Region.InteriorWest:
                duff.i_PerEqu = 2                   
            elif flinput.region == e_Region.NorthEast:
                duff_north_east(duff, flinput, params)    
            elif flinput.region == e_Region.SouthEast:
                duff_south_east(duff, flinputs, params)
            else: duff.i_PerEqu = 2
    call_duff_eq(duff, flinput, params)
    
    if duff.f_Per < 0:
        duff.f_Per = 0
        
    logging.info('Percent duff calculated based on correct equation')    
    logging.debug('duff eq num is:' + str(duff.i_PerEqu))
    logging.debug('duff percent consumed is:' + str(duff.f_Per))

                 
        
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



test_duff_mng0 = duff_manager(duff, flinput, 0.5)                
#test_duff_mng1 = duff_manager(16, 4, 0.01, 'pocosin', 'south_east')  #low params.f_DFM 100% consumption
#test_duff_mng2 = duff_manager(0, 0, 0.5, 'pocosin', 'south_east')  #zero case
#test_duff_mng3 = duff_manager(55, 40, 0.5, 'pocosin', 'south_east')  #
#test_duff_mng4 = duff_manager(3, 0.5, 0.8, 'ponderosa', 'west' )  #
#test_duff_mng5 = duff_manager(2, 3, 0.12, 'piles', '')  # 10% 
#test_duff_mng6 = duff_manager(10, 3, 0.1, 'jack_red_pine', 'north_east')  #
#test_duff_mng7 = duff_manager(2, 3, 0.12, 'chaparral', '')  # 100% 


print("test_duff_mng0 = " + str(test_duff_mng0))        
#print("test_duff_mng1 = " + str(test_duff_mng1))
#print("test_duff_mng2 = " + str(test_duff_mng2))
#print("test_duff_mng3 = " + str(test_duff_mng3))
#print("test_duff_mng4 = " + str(test_duff_mng4))
#print("test_duff_mng5 = " + str(test_duff_mng5))
#print("test_duff_mng6 = " + str(test_duff_mng6))
#print("test_duff_mng7 = " + str(test_duff_mng7))
'''