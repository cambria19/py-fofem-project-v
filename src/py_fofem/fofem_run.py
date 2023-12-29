from .fofem_datatypes import *
from .fofem_globdefines import *
from .fofem_utils import *
from .fofem_es_calc import *
from . import fofem_duff as fd
#from fofem_hsf import*
import logging
import csv
#TODO remove import *

logging.basicConfig(level = logging.DEBUG)


###############################

#import fuelbed data
FCCS_FILE = "/Users/jessica/Documents/SJSU/Work/fofem_python/src/py_fofem/data/fof_fccs.csv"
#headers
# reg,reg,reg,reg,Num-Name,F,Litter,Duff,Depth,Shrub,Herb,1Hr,10Hr,100Hr,3-9S,9-20S,20+S,3-9R,9-20R,20+R,Foli,Bran,CTG, Flame EF,Duff EF, Smolder 1K EF

def row_to_flinput(row:list) -> FuelloadInput:
    input = FuelloadInput()
    input.set_s_ID(row[4])
    input.set_f_Lit(row[6])                             
    input.set_f_DW1(row[11])                      
    input.set_f_DW10(row[12])                       
    input.set_f_DW100(row[13])                          
    input.set_f_Snd_DW6(row[14])     
    input.set_f_Snd_DW9(row[15])                  
    input.set_f_Snd_DW20(row[16])                         
    input.set_f_Rot_DW6(row[17]) 
    input.set_f_Rot_DW9(row[18]) 
    input.set_f_Rot_DW20(row[19]) 
    input.set_f_CroFol(row[20])                                                
    input.set_f_CroBra(row[21])                                                                 
    input.set_f_Herb(row[10])                                                            
    input.set_f_Shrub(row[9])
    input.set_f_Duff(row[7])
    input.set_f_Depth(row[8])
    input.set_region(row[0])
    input.set_covergroup(row[22])
    return input  

def row_to_emifactor(row:list) -> EmissionFactor:
    factor = EmissionFactor()
    factor.set_ef_flame(row[-3])
    factor.set_ef_duff(row[-2])
    factor.set_ef_smolder1k(row[-1])

fccs_data = []
with open(FCCS_FILE, newline = '') as fccs_csv:
    fuelload_reader = csv.reader(fccs_csv, delimiter = ',')
    next(fuelload_reader) #skip header row
    for row in fuelload_reader:
        fccs_data.append(row_to_flinput(row))
    for row in fuelload_reader:
        fccs_data.append(row_to_emifactor(row))
  
        
        
flinput = fccs_data[139]
logging.debug("FCCS fuelbed is " + str(flinput))
duff = DuffCon()
params = SimParams()
        
#test_duff_mng0 = fd.duff_manager(duff, flinput, params)                

#print("test_duff_mng0 = " + str(test_duff_mng0)) 
                          
#Name: main
#Desc: top level function
#out: surf_sensible_heatflux, surf_latent_heatflux, surf_emission_tot, surf_emmisions for all chemical species (PM25, PM10, CH4, CO2, CO, NOX, SO2)
#     crown_sensible_heatflux, crown_latent_heatflux, crown_emission_tot, crown_emmisions for all chemical species  (PM25, PM10, CH4, CO2, CO, NOX, SO2)

def main():
#TODO
    load_fuel_data()
    CM_Mngr
    Heatflux_Mngr()
    
    return

def load_fuel_data(fuelbed, fuelbed_data):
    #TODO
    return row
    
    
    
    