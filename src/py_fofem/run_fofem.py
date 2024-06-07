import csv
import pkg_resources
import numpy as np
import matplotlib.pyplot as plt
import py_fofem.herb_shrub_foliage as hf
import logging
import py_fofem.duff as fd
import py_fofem.burnup as brn
from py_fofem.datatypes import FuelloadInput, EmissionFactor, GlobalStatic, ConOutput, HSFBDCon, PointDynamic, e_Region, e_Season, Consumption, ComponentInteraction, FuelComponent, SigmaVals, e_DuffType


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

def load_fuel_data(lat, lon):
    fccs_data_path = pkg_resources.resource_stream("py_fofem", "/".join(("data", "fof_fccs.csv"))).name
    region_flinput(lat,lon)
    
    fccs_data = []
    with open(fccs_data_path, newline="") as fccs_csv:
        fuelload_reader = csv.reader(fccs_csv, delimiter=",")
        next(fuelload_reader)  # skip header row
        for i, row in enumerate(fuelload_reader):
            print(f'{i}, {row[4]}')
            fccs_data.append(row_to_flinput(row))
    return fccs_data


def region_flinput(lat,lon):
    #TODO get full fccs fuelbed map
    input = FuelloadInput()
    input.set_region(lat,lon)

            
def set_env_var(fmois_1000h, fmois_100h, fmois_10h, fmois_1h, ambient_temp, windspeed, percent_crown_burn):
    env_var = PointDynamic()
    env_var.set_f_MoisDW1000 = fmois_1000h 
    env_var.set_f_MoisDW100 = fmois_100h
    env_var.set_f_MoisDW10 = fmois_10h
    env_var.set_f_MoisDW1 = fmois_1h
    env_var.set_f_LitMoi = fmois_1h
    env_var.set_dfm = fmois_1000h
    env_var.set_tamb = ambient_temp #TODO confirm what is ambient temp
    env_var.set_u = windspeed #TODO confirm what is wind speed, height, direction
    env_var.set_f_Pc_CroBrn = percent_crown_burn  
    
def save_inital_load(con_out:ConOutput, fuelload:FuelloadInput):
    con_out.f_LitPre = fuelload.f_Lit 
    con_out.f_DW1Pre = fuelload.f_DW1
    con_out.f_DW10Pre = fuelload.f_DW10
    con_out.f_DW100Pre = fuelload.f_DW100
    con_out.f_DW1kPre = fuelload.f_Rot_DW20 +  fuelload.f_Rot_DW9 + fuelload.f_Rot_DW6 
    con_out.f_DufPre = fuelload.f_Duff
    con_out.f_HerPre = fuelload.f_Herb
    con_out.f_ShrPre = fuelload.f_Shrub
    con_out.f_FolPre = fuelload.f_CroFol
    con_out.f_BraPre = fuelload.f_CroBra
    con_out.f_CanPre = fuelload.f_CroFol + fuelload.f_CroBra
    
def build_fuelbed(flinput:FuelloadInput, fuel_moistures:dict, sigmas:SigmaVals, sim_params:GlobalStatic):
    fuelbed = []
    if(flinput.f_Lit):
        component = FuelComponent()
        component.fmois = fuel_moistures['f_Lit']
        component.sigma = sigmas.f_Lit
        fuelbed.append(component)
    if(flinput.f_Lit):
        component = FuelComponent()
        component.fmois = fuel_moistures['f_Lit']
        component.sigma = sigmas.f_Lit
        fuelbed.append(component)
    
    
      
            
def main(lat, lon, timestep, fuelbed_name, fmois_1000h, fmois_100h, fmois_10h, fmois_1h, ambient_temp, windspeed, percent_crown_burn):
    flinput = FuelloadInput()
    con_out = ConOutput()
    hsfbdcon = HSFBDCon()
    env_var = PointDynamic()
    con = Consumption()
    interactions = ComponentInteraction()
    fuel_component = FuelComponent()
    sim_params = GlobalStatic()
    sigma_vals = SigmaVals()
    
    
    fccs_data = load_fuel_data(lat, lon, fuelbed_name, flinput)
    for fuelbed_candidate in fccs_data:
        if(fuelbed_candidate.s_ID == fuelbed_name):
            fuelbed = fuelbed_candidate
            break
        else: 
            logging.Critical("NO FUELBED")
        
    print(f"fuelbed = {fuelbed}")
    save_inital_load(con_out, flinput)
    set_env_var(fmois_1000h, fmois_100h, fmois_10h, fmois_1h, ambient_temp, windspeed, percent_crown_burn)
    hf.HSF_Mngr(flinput, con_out, hsfbdcon, env_var)
    #brn run includes timeloop
    brn.brn_run(fuelbed, timestep, hsfbdcon, flinput, con_out, con, env_var, interactions, fuel_component, sim_params, "Duff_Low", sigma_vals)

    print(f"100h consumed = {con_out.f_DW100Con}")
    print(f"10h consumed = {con_out.f_DW10Con}")
    print(f"1h consumed = {con_out.f_DW1Con}")
    print(f"1000h consumed = {con_out.f_DW1kCon}")
    print(f"lit consumed = {con_out.f_LitCon}")
    return
    
main(47, -188, 15, "003 Douglas-fir forest", 1.2, 1, 0.5, 0.12, 28, 3, 0.5)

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


