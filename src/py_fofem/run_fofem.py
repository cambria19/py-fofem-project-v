import csv
import pkg_resources
import numpy as np
import matplotlib.pyplot as plt
import py_fofem.herb_shrub_foliage as hf
import logging
import py_fofem.duff as fd
import py_fofem.burnup as brn
import py_fofem.es_calc as es
import py_fofem.utils as utils
from py_fofem.datatypes import FuelloadInput, EmissionFactor, GlobalStatic, ConOutput, HSFBDCon, PointDynamic, e_Region, e_Season, Consumption, ComponentInteraction, FuelComponent, SigmaVals, e_DuffType


def row_to_emifactor(row: list) -> EmissionFactor:
    factor = EmissionFactor()
    factor.set_d_flame_ef(row[-3])
    factor.set_d_duff_ef(row[-2])
    factor.set_d_smolder1k_ef(row[-1])


def row_to_flinput(input:FuelloadInput,row: list) -> FuelloadInput:
    #TODO figure out if depth is fuelbed or duff depth
    input.set_s_ID(row[4])
    input.set_f_Lit(row[6])
    input.set_f_DW1(row[11])
    input.set_f_DW10(row[12])
    input.set_f_DW100(row[13])
    input.set_f_Snd_DW3_9(row[14])
    input.set_f_Snd_DW9_20(row[15])
    input.set_f_Snd_DW20(row[16])
    input.set_f_Rot_DW3_9(row[17])
    input.set_f_Rot_DW9_20(row[18])
    input.set_f_Rot_DW20(row[19])
    input.set_f_CroFol(row[20])
    input.set_f_CroBra(row[21])
    input.set_f_Herb(row[10])
    input.set_f_Shrub(row[9])
    input.set_f_Duff(row[7])
    input.set_f_Depth(row[8])
    input.set_covergroup(row[22])
    return input

def load_fuel_data(lat, lon, fuelbed_name):
    fccs_data_path = pkg_resources.resource_stream("py_fofem", "/".join(("data", "fof_fccs.csv"))).name
    region_flinput(lat,lon)
    
    with open(fccs_data_path, newline="") as fccs_csv:
        fuelload_reader = csv.reader(fccs_csv, delimiter=",")
        next(fuelload_reader)  # skip header row
        
        for i, row in enumerate(fuelload_reader):
            if row[4] == fuelbed_name:
                print(f'{i}, {row[4]}')
                row_to_flinput(row)
                break


def region_flinput(input:FuelloadInput, lat,lon):
    #TODO get full fccs fuelbed map
    input.set_region(lat,lon)

            
def set_env_var(env_var, fuel_moistures:list, ambient_temp, windspeed, percent_crown_burn):
    env_var.set_f_MoisDW1000(fuel_moistures[0])
    env_var.set_f_MoisDW100(fuel_moistures[1])
    env_var.set_f_MoisDW10(fuel_moistures[2])
    env_var.set_f_MoisDW1(fuel_moistures[3])
    env_var.set_f_LitMoi(fuel_moistures[4])
    env_var.set_dfm(fuel_moistures[5])
    env_var.set_tamb(ambient_temp + 273) #TODO confirm what is ambient temp
    env_var.set_u(windspeed) #TODO confirm what is wind speed, height, direction
    env_var.set_f_Pc_CroBrn(percent_crown_burn) 
    
def save_inital_load(con_out:ConOutput, fuelload:FuelloadInput):
    con_out.f_LitPre = fuelload.f_Lit 
    con_out.f_DW1Pre = fuelload.f_DW1
    con_out.f_DW10Pre = fuelload.f_DW10
    con_out.f_DW100Pre = fuelload.f_DW100
    con_out.f_DW1kPre = fuelload.f_Rot_DW20 +  fuelload.f_Rot_DW9_20 + fuelload.f_Rot_DW3_9 + fuelload.f_Snd_DW20 +  fuelload.f_Snd_DW9_20 + fuelload.f_Snd_DW3_9 
    con_out.f_DufPre = fuelload.f_Duff
    con_out.f_HerPre = fuelload.f_Herb
    con_out.f_ShrPre = fuelload.f_Shrub
    con_out.f_FolPre = fuelload.f_CroFol
    con_out.f_BraPre = fuelload.f_CroBra
    con_out.f_CanPre = fuelload.f_CroFol + fuelload.f_CroBra
    
def adjust_fmois_rot(fmois):
    fmois_adj = fmois * 2.5             
    if ( fmois_adj > 3):
     fmois_adj = 3                          
    return fmois_adj

    
def build_fuelbed(flinput:FuelloadInput, fuel_moistures:dict, sigma_vals:SigmaVals, sim_params:GlobalStatic):
    all_fuels = []
    if(flinput.f_Lit):
        component = FuelComponent()
        component.wdry = utils.tpa_to_kisq(flinput.f_Lit)
        component.fmois = fuel_moistures[3]
        component.sigma = sigma_vals.e_SURat_Lit
        component.tpig = sim_params.Snd_tpig
        component.dendry = sim_params.Snd_dendry
        all_fuels.append(component)        
    if(flinput.f_DW1):
        component = FuelComponent()
        component.wdry = utils.tpa_to_kisq(flinput.f_DW1)
        component.fmois = fuel_moistures[3]
        component.sigma = sigma_vals.e_SURat_DW1
        component.tpig = sim_params.Snd_tpig
        component.dendry = sim_params.Snd_dendry
        all_fuels.append(component)
    if(flinput.f_DW10):
        component = FuelComponent()
        component.wdry = utils.tpa_to_kisq(flinput.f_DW10)
        component.fmois = fuel_moistures[2]
        component.sigma = sigma_vals.e_SURat_DW10
        component.tpig = sim_params.Snd_tpig
        component.dendry = sim_params.Snd_dendry
        all_fuels.append(component)
    if(flinput.f_DW100):
        component = FuelComponent()
        component.wdry = utils.tpa_to_kisq(flinput.f_DW100)
        component.fmois = fuel_moistures[1]
        component.sigma = sigma_vals.e_SURat_DW100
        component.tpig = sim_params.Snd_tpig
        component.dendry = sim_params.Snd_dendry
        all_fuels.append(component)
    if(flinput.f_Snd_DW3_9):
        component = FuelComponent()
        component.wdry = utils.tpa_to_kisq(flinput.f_Snd_DW3_9)
        component.fmois = fuel_moistures[0]
        component.sigma = sigma_vals.e_SURat_DWk_3_6
        component.tpig = sim_params.Snd_tpig
        component.dendry = sim_params.Snd_dendry
        all_fuels.append(component)
    if(flinput.f_Rot_DW3_9):
        component = FuelComponent()
        component.wdry = utils.tpa_to_kisq(flinput.f_Rot_DW3_9)
        component.fmois = adjust_fmois_rot(fuel_moistures[0])
        component.sigma = sigma_vals.e_SURat_DWk_6_9
        component.tpig = sim_params.Rot_tpig
        component.dendry = sim_params.Rot_dendry
        all_fuels.append(component)
    if(flinput.f_Snd_DW9_20):
        component = FuelComponent()
        component.wdry = utils.tpa_to_kisq(flinput.f_Snd_DW9_20)
        component.fmois = fuel_moistures[0]
        component.sigma = sigma_vals.e_SURat_DWk_3_6
        component.tpig = sim_params.Snd_tpig
        component.dendry = sim_params.Snd_dendry
        all_fuels.append(component)
    if(flinput.f_Rot_DW9_20):
        component = FuelComponent()
        component.wdry = utils.tpa_to_kisq(flinput.f_Rot_DW9_20)
        component.fmois = adjust_fmois_rot(fuel_moistures[0])
        component.sigma = sigma_vals.e_SURat_DWk_20
        component.tpig = sim_params.Rot_tpig
        component.dendry = sim_params.Rot_dendry
        all_fuels.append(component)
    if(flinput.f_Snd_DW20):
        component = FuelComponent()
        component.wdry = utils.tpa_to_kisq(flinput.f_Snd_DW20)
        component.fmois = fuel_moistures[0]
        component.sigma = sigma_vals.e_SURat_DWk_6_9
        component.tpig = sim_params.Snd_tpig
        component.dendry = sim_params.Snd_dendry
        all_fuels.append(component)
    if(flinput.f_Rot_DW20):
        component = FuelComponent()
        component.wdry = utils.tpa_to_kisq(flinput.f_Rot_DW20)
        component.fmois = adjust_fmois_rot(fuel_moistures[0])
        component.sigma = sigma_vals.e_SURat_DWk_20
        component.tpig = sim_params.Rot_tpig
        component.dendry = sim_params.Rot_dendry
        all_fuels.append(component)
    return all_fuels
    
    
      
            
def main(lat, lon, fuelbed_name, timestep, fuel_moistures:list, ambient_temp, windspeed, percent_crown_burn):
    flinput = FuelloadInput()
    con_out = ConOutput()
    hsfbdcon = HSFBDCon()
    env_var = PointDynamic()
    con = Consumption()
    interactions = ComponentInteraction()
    fuel_component = FuelComponent()
    sim_params = GlobalStatic()
    sigma_vals = SigmaVals()
    
#    def set_data_for_non_fccs(flinput, region, fuelcat, covergroup, season, dufftype):
#        flinput.set_region()
#        flinput.set_fuelcat()
#        flinput.set_covergroup()
#        flinput.set_season()
#        flinput.set_dufftype()
#        
        
    fuel_moistures = fuel_moistures #(1k, 100, 10, 1, lit, duff)
    #load_fuel_data(lat, lon, fuelbed_name) 
    component_list = build_fuelbed(flinput, fuel_moistures, sigma_vals, sim_params)
    save_inital_load(con_out, flinput)
    set_env_var(env_var,fuel_moistures, ambient_temp, windspeed, percent_crown_burn)
    hf.HSF_Mngr(flinput, con_out, hsfbdcon, env_var)
    #brn run includes timeloop
    brn.brn_run(component_list, timestep, hsfbdcon, flinput, con_out, con, env_var, interactions, fuel_component, sim_params, "Duff_High", sigma_vals)
    
    return con.all_consumption
    

#plotting


#fuel_moistures = [0.15000000596046448,  0.12000000476837158,  0.10000000149011612,  0.079999998211860657, 0.1, 0.40] #(1k, 100, 10, 1, lit, duff)
#con_data = main(0, 0, "003 Douglas-fir forest", 15, fuel_moistures, 21, 0.5, 0) 
#print(con_data)
#dw1k_sum = np.sum([con_data[:, 4], con_data[:, 5], con_data[:, 6], con_data[:, 7], con_data[:, 8], con_data[:, 9]], axis = 0)
#
#
#plt.plot(con_data[:,0], label = "litter")
#plt.plot(con_data[:,1], label = "DW1h")
#plt.plot(con_data[:,2], label = "DW10h")
#plt.plot(con_data[:,3], label = "DW100h")
#plt.plot(dw1k_sum, label = "DW1kh")
#
## Add labels and legend
#plt.xlabel('Time')
#plt.ylabel('Value')
#plt.title('Time Series for Each component')
#plt.legend()
##plt.show()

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


