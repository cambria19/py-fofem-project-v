import csv
import pkg_resources
import numpy as np
import matplotlib.pyplot as plt
import logging
#from .datatypes import FuelloadInput, EmissionFactor, HSFBDCon, ConOutput, HSFBCon, PointDynamic
#from .heatflux import heatflux_mngr
#from .herb_shrub_foliage import HSF_Mngr

import py_fofem.herb_shrub_foliage as hf
import logging
import py_fofem.duff as fd
from py_fofem.datatypes import FuelloadInput, EmissionFactor, GlobalStatic, ConOutput, HSFBDCon, PointDynamic, e_Region, e_Season



import csv
import pkg_resources
import numpy as np
import matplotlib.pyplot as plt
import py_fofem.herb_shrub_foliage as hf
import logging
import py_fofem.duff as fd
from py_fofem.datatypes import FuelloadInput, EmissionFactor, GlobalStatic, ConOutput, HSFBDCon, PointDynamic, e_Region, e_Season


def row_to_emifactor(row: list) -> EmissionFactor:
    factor = EmissionFactor()
    factor.set_d_flame_ef(row[-3])
    factor.set_d_duff_ef(row[-2])
    factor.set_d_smolder1k_ef(row[-1])


def row_to_flinput(row: list) -> FuelloadInput:
    #TODO figure out if depth is fuelbed or duff depth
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
    input.set_covergroup(row[22])
    return input

def load_fuel_data(location):
    fccs_data_path = pkg_resources.resource_stream("py_fofem", "/".join(("data", "fof_fccs.csv"))).name
    
    #select_region(location)
    
    fccs_data = []
    with open(fccs_data_path, newline="") as fccs_csv:
        fuelload_reader = csv.reader(fccs_csv, delimiter=",")
        next(fuelload_reader)  # skip header row
        for row in fuelload_reader:
            fccs_data.append(row_to_flinput(row))

def region_flinput(lat,lon):
    input = FuelloadInput()
    input.set_region(lat,lon)

            
def set_env_var(fuel_moisture, ambient_temp, windspeed, percent_crown_burn):
    env_var = PointDynamic()
    env_var.set_fuel_moisture = fuel_moisture
    env_var.set_tamb = ambient_temp
    env_var.set_u = windspeed
    env_var.set_f_Pc_CroBrn = percent_crown_burn
    
# def set_sim_params():
    
    
            
def main(location, fuel_moisture, ambient_temp, windspeed, percent_crown_burn):
    flinput = FuelloadInput()
    Con = ConOutput()
    hsfbdcon = HSFBDCon()
    env_var = PointDynamic()
    
    load_fuel_data()
    set_env_var(fuel_moisture, ambient_temp, windspeed, percent_crown_burn)
    set_sim_params()
    
    #bcm_mngr()
    hf.HSF_Mngr(flinput, Con, hsfbdcon, env_var)
    #cm_tot
    return
    

'''
#plots for NASA presentation



dry_rems = [[] for x in range(4)]
dry_cons = [[] for x in range(4)]
moist_cons = [[] for x in range(4)]
titles = ["Duff", "Shrubs", "Herbaceous", "Canopy"]
labels_1 = ['Consumed (120% moisture content)', 'Consumed', "Consumed", '' ]
labels_2 = ['Consumed (12% moisture content)', '', '', 'Consumed']



fuelbeds = fccs_data[182:201]
Con = ConOutput()

#fueltypes_array = [["duf", Con.f_DufCon, Con.f_DufPos],  ["can", Con.f_CanCon, Con.f_CanPos], ["her", Con.f_HerCon, Con.f_HerPos], ["shr", Con.f_ShrCon, Con.f_ShrPos]]

def getfuelparams(Con:ConOutput, type:int) -> tuple:
    fueltypes = [(Con.f_DufPos, Con.f_DufCon), (Con.f_ShrPos, Con.f_ShrCon), (Con.f_HerPos, Con.f_HerCon), (Con.f_CanPos, Con.f_CanCon)]
    return fueltypes[type]


for index in range(4):
    
    for fuelbed in fuelbeds:
        Con = ConOutput()
        env_var = PointDynamic()
        hsfbdcon = HSFBDCon()
        flinput = FuelloadInput()

        flinput.season == e_Season.Summer
        env_var.duff_moisture = 12 #dry
        env_var.f_Pc_CroBrn = 80 #crownfire
        hf.HSF_Mngr(fuelbed, Con, hsfbdcon, env_var)
        
        (pos, con) = getfuelparams(Con, index)

        dry_rems[index].append(pos)
        dry_cons[index].append(con)

        flinput.season == e_Season.Winter
        env_var.duff_moisture = 120 #moist
        env_var.f_Pc_CroBrn = 0 #surface fire 
        hf.HSF_Mngr(fuelbed, Con, hsfbdcon, env_var)
        
        (pos, con) = getfuelparams(Con, index)
        
        moist_cons[index].append(con)

    #Data
    values1 = moist_cons[index]
    values2 = [dry - moist for (dry, moist) in zip(dry_cons[index], moist_cons[index])]
    values3 = dry_rems[index]

    # Width of each bar
    bar_width = 0.5

    # Positions of bars on x-axis
    r = np.arange(len(fuelbeds))

    # Create the plot
    plt.figure(index)
    plt.bar(r, values1, color='goldenrod', alpha = 0.9, width=bar_width, edgecolor='grey', label=labels_1[index])
    plt.bar(r, values2, bottom=values1, color='darkolivegreen', alpha = 0.9, width=bar_width, edgecolor='grey', label= labels_2[index])
    plt.bar(r, values3, bottom=np.add(values1, values2), color='royalblue', alpha = 0.9, width=bar_width, edgecolor='grey', label='Pre Burn Fuel load')
    #
    # Add labels
    plt.xlabel('FCCS Fuelbeds')
    plt.ylabel('Fuel load (Tons/Acre)')
    plt.title(titles[index])
    plt.xticks(r, fuelbeds)
    plt.xticks(rotation=90)
    #
    ## Add legend
    plt.legend()

    #Show plot
    plt.show()
'''    


