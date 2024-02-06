import csv
import pkg_resources

import logging
#from .datatypes import FuelloadInput, EmissionFactor, HSFBDCon, ConOutput, HSFBCon, PointDynamic
#from .heatflux import heatflux_mngr
#from .herb_shrub_foliage import HSF_Mngr

import py_fofem.herb_shrub_foliage as hf
import logging
import py_fofem.duff as fd
from py_fofem.datatypes import FuelloadInput, EmissionFactor, GlobalStatic, ConOutput, HSFBDCon, PointDynamic, e_Region, e_Season

logging.basicConfig(level=logging.DEBUG)


###############################

# import fuelbed data
fccs_data_path = pkg_resources.resource_stream("py_fofem", "/".join(("data", "fof_fccs.csv"))).name

# headers
# reg,reg,reg,reg,Num-Name,F,Litter,Duff,Depth,Shrub,Herb,1Hr,10Hr,100Hr,3-9S,9-20S,20+S,3-9R,9-20R,20+R,Foli,Bran,CTG, Flame EF,Duff EF, Smolder 1K EF


def row_to_flinput(row: list) -> FuelloadInput:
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


def row_to_emifactor(row: list) -> EmissionFactor:
    factor = EmissionFactor()
    factor.set_ef_flame(row[-3])
    factor.set_ef_duff(row[-2])
    factor.set_ef_smolder1k(row[-1])


fccs_data = []
with open(fccs_data_path, newline="") as fccs_csv:
    fuelload_reader = csv.reader(fccs_csv, delimiter=",")
    next(fuelload_reader)  # skip header row
    for row in fuelload_reader:
        fccs_data.append(row_to_flinput(row))
    for row in fuelload_reader:
        fccs_data.append(row_to_emifactor(row))


flinput = fccs_data[5]
logging.debug("FCCS fuelbed is " + str(flinput))
hsfbdcon = HSFBDCon()


def CM_Mngr(flinput: FuelloadInput, Con: ConOutput, hsfbdcon: HSFBDCon, env_var: PointDynamic):
    #env_var.dfm = 172
    env_var.duff_moisture = 10
    hf.HSF_Mngr(flinput, Con, hsfbdcon, env_var)
    return 


Con = ConOutput
env_var = PointDynamic
CM_Mngr(flinput, Con, hsfbdcon, env_var)  
print(    
    "herb pre " + str(flinput.f_Herb ),  
    "herb post " + str(hsfbdcon.f_HerPost),   
    "herb con " + str(hsfbdcon.f_HerCon ),  
    "shrub pre " + str(flinput.f_Shrub ),  
    "shrub post " + str(hsfbdcon.f_ShrPost),  
    "shrub con " + str(hsfbdcon.f_ShrCon ),  
    "branch pre " + str(flinput.f_CroBra ), 
    "branch post " + str(hsfbdcon.f_BraPost), 
    "branch con " + str(hsfbdcon.f_BraCon ), 
    "foliage pre " + str(flinput.f_CroFol ), 
    "foliage post " + str(hsfbdcon.f_FolPost), 
    "foliage con " + str(hsfbdcon.f_FolCon ), 
    "duff pre " + str(Con.f_DufPre),
    "duf post " + str(Con.f_DufPos),
    "duf con " + str(Con.f_DufCon))
     
#test_duff_mng0 = fd.duff_manager(duff, flinput, params)                

#print("test_duff_mng0 = " + str(test_duff_mng0)) 
                          
#Name: main
#Desc: top level function
#out: surf_sensible_heatflux, surf_latent_heatflux, surf_emission_tot, surf_emmisions for all chemical species (PM25, PM10, CH4, CO2, CO, NOX, SO2)
#     crown_sensible_heatflux, crown_latent_heatflux, crown_emission_tot, crown_emmisions for all chemical species  (PM25, PM10, CH4, CO2, CO, NOX, SO2)


def main():
    load_fuel_data()
    # TODO: Add CM_Mngr
    # CM_Mngr
    #heatflux_mngr()

    return


def load_fuel_data(fuelbed, fuelbed_data):
    # TODO: add load_fuel_data
    return row
