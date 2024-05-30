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
from py_fofem.datatypes import FuelloadInput, EmissionFactor, GlobalStatic, ConOutput, HSFBDCon, PointDynamic, e_Region, e_Covergroup, Consumption, ComponentInteraction, FuelComponent, SigmaVals, e_DuffType


def row_to_emifactor(row: list) -> EmissionFactor:
    factor = EmissionFactor()
    factor.set_d_flame_ef(row[-3])
    factor.set_d_duff_ef(row[-2])
    factor.set_d_smolder1k_ef(row[-1])


def row_to_flinput(input:FuelloadInput,row: list, covergroup, region, fuel_moistures) -> FuelloadInput:
    #TODO figure out if depth is fuelbed or duff depth

    input.set_s_ID(row[4])
    input.set_f_Lit(handle_litter_cases(float(row[6]), covergroup, region, fuel_moistures))
    input.set_f_DW1(utils.tpa_to_kisq(float(row[11])))
    input.set_f_DW10(utils.tpa_to_kisq(float(row[12])))
    input.set_f_DW100(utils.tpa_to_kisq(float(row[13])))
    input.set_f_Snd_DW3_9(utils.tpa_to_kisq(float(row[14])))
    input.set_f_Rot_DW3_9(utils.tpa_to_kisq(float(row[17])))
    input.set_f_Snd_DW9_20(utils.tpa_to_kisq(float(row[15])))
    input.set_f_Rot_DW9_20(utils.tpa_to_kisq(float(row[18])))
    input.set_f_Snd_DW20(utils.tpa_to_kisq(float(row[16])))
    input.set_f_Rot_DW20(utils.tpa_to_kisq(float(row[19])))
    input.set_f_CroFol(utils.tpa_to_kisq(float(row[20])))
    input.set_f_CroBra(utils.tpa_to_kisq(float(row[21])))
    input.set_f_Herb(utils.tpa_to_kisq(float(row[10])))
    input.set_f_Shrub(utils.tpa_to_kisq(float(row[9])))
    input.set_f_Duff(utils.tpa_to_kisq(float(row[7])))
    input.set_f_Depth(float(row[8]))
    input.set_covergroup(row[22])
    return input


def load_fuel_data(lat, lon, date, fuelcat, dufftype, fuelbed_name, fuel_moistures, flinput:FuelloadInput):
    fccs_data_path = pkg_resources.resource_stream("py_fofem", "/".join(("data", "fof_fccs.csv"))).name
    region_flinput(flinput, lat,lon)
    season_flinput(flinput, date)
    flinput.fuelcat = fuelcat 
    flinput.dufftype = dufftype
    
    with open(fccs_data_path, newline="") as fccs_csv:
        fuelload_reader = csv.reader(fccs_csv, delimiter=",")
        next(fuelload_reader)  # skip header row
        
        for i, row in enumerate(fuelload_reader):
            if row[4] == fuelbed_name:
                print(f'{i}, {row[4]}')
                row_to_flinput(flinput, row, flinput.covergroup, flinput.region, fuel_moistures)
                break
        

def handle_litter_cases(load, covergroup, region, fuel_moistures):
    if covergroup == e_Covergroup.PinFlaWoo:
        load_mgperha =  utils.Ton_To_Mega(load)    #Megagrams per hectare 
        adjusted_load = (0.2871+(0.914*np.sqrt(load_mgperha))-(0.0101*fuel_moistures[4]))**2
        new_load = max(utils.Mega_To_Ton(adjusted_load), load) #back to Tons per acre  

    elif region == e_Region.SouthEast:
        new_load = load*0.8
    else:
        new_load = load
    return utils.tpa_to_kisq(new_load) #kilogram/m-2
        
        
    
def region_flinput(input:FuelloadInput, lat,lon):
    #TODO get full fccs fuelbed map
    input.set_region(lat,lon)
    
def season_flinput(input:FuelloadInput, date:str): #date format YYYY-MM-DD_HH:MM:SS
    #TODO get full fccs fuelbed map
    input.set_season(date)

            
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
        component.wdry = flinput.f_Lit
        component.fmois = fuel_moistures[3]
        component.sigma = sigma_vals.e_SURat_Lit
        component.tpig = sim_params.Snd_tpig
        component.dendry = sim_params.Snd_dendry
        all_fuels.append(component)        
    if(flinput.f_DW1):
        component = FuelComponent()
        component.wdry = flinput.f_DW1
        component.fmois = fuel_moistures[3]
        component.sigma = sigma_vals.e_SURat_DW1
        component.tpig = sim_params.Snd_tpig
        component.dendry = sim_params.Snd_dendry
        all_fuels.append(component)
    if(flinput.f_DW10):
        component = FuelComponent()
        component.wdry = flinput.f_DW10
        component.fmois = fuel_moistures[2]
        component.sigma = sigma_vals.e_SURat_DW10
        component.tpig = sim_params.Snd_tpig
        component.dendry = sim_params.Snd_dendry
        all_fuels.append(component)
    if(flinput.f_DW100):
        component = FuelComponent()
        component.wdry = flinput.f_DW100
        component.fmois = fuel_moistures[1]
        component.sigma = sigma_vals.e_SURat_DW100
        component.tpig = sim_params.Snd_tpig
        component.dendry = sim_params.Snd_dendry
        all_fuels.append(component)
    if(flinput.f_Snd_DW3_9):
        component = FuelComponent()
        component.wdry = flinput.f_Snd_DW3_9
        component.fmois = fuel_moistures[0]
        component.sigma = sigma_vals.e_SURat_DWk_3_6
        component.tpig = sim_params.Snd_tpig
        component.dendry = sim_params.Snd_dendry
        all_fuels.append(component)
    if(flinput.f_Rot_DW3_9):
        component = FuelComponent()
        component.wdry = flinput.f_Rot_DW3_9
        component.fmois = adjust_fmois_rot(fuel_moistures[0])
        component.sigma = sigma_vals.e_SURat_DWk_3_6
        component.tpig = sim_params.Rot_tpig
        component.dendry = sim_params.Rot_dendry
        all_fuels.append(component)
    if(flinput.f_Snd_DW9_20):
        component = FuelComponent()
        component.wdry = flinput.f_Snd_DW9_20
        component.fmois = fuel_moistures[0]
        component.sigma = sigma_vals.e_SURat_DWk_9_20
        component.tpig = sim_params.Snd_tpig
        component.dendry = sim_params.Snd_dendry
        all_fuels.append(component)
    if(flinput.f_Rot_DW9_20):
        component = FuelComponent()
        component.wdry = flinput.f_Rot_DW9_20
        component.fmois = adjust_fmois_rot(fuel_moistures[0])
        component.sigma = sigma_vals.e_SURat_DWk_9_20
        component.tpig = sim_params.Rot_tpig
        component.dendry = sim_params.Rot_dendry
        all_fuels.append(component)
    if(flinput.f_Snd_DW20):
        component = FuelComponent()
        component.wdry = flinput.f_Snd_DW20
        component.fmois = fuel_moistures[0]
        component.sigma = sigma_vals.e_SURat_DWk_20
        component.tpig = sim_params.Snd_tpig
        component.dendry = sim_params.Snd_dendry
        all_fuels.append(component)
    if(flinput.f_Rot_DW20):
        component = FuelComponent()
        component.wdry = flinput.f_Rot_DW20
        component.fmois = adjust_fmois_rot(fuel_moistures[0])
        component.sigma = sigma_vals.e_SURat_DWk_20
        component.tpig = sim_params.Rot_tpig
        component.dendry = sim_params.Rot_dendry
        all_fuels.append(component)
    return all_fuels

    
    
      
            
def main(lat, lon, date, fuelbed_name, timestep, fuel_moistures:list, ambient_temp, windspeed, percent_crown_burn, fuelcat, dufftype):
    flinput = FuelloadInput()
    con_out = ConOutput()
    hsfbdcon = HSFBDCon()
    env_var = PointDynamic()
    con = Consumption()
    interactions = ComponentInteraction()
    fuel_component = FuelComponent()
    sim_params = GlobalStatic()
    sigma_vals = SigmaVals()
         
    load_fuel_data(lat, lon, date, fuelcat, dufftype, fuelbed_name, fuel_moistures, flinput) 
    component_list = build_fuelbed(flinput, fuel_moistures, sigma_vals, sim_params)
    save_inital_load(con_out, flinput)
    set_env_var(env_var,fuel_moistures, ambient_temp, windspeed, percent_crown_burn)
    hf.HSF_Mngr(flinput, con_out, hsfbdcon, env_var)
    #brn run includes timeloop
    brn.brn_run(component_list, timestep, hsfbdcon, flinput, con_out, con, env_var, interactions, sim_params, "Duff_High")
    
    logging.debug(f"season = {flinput.season}, region = {flinput.region}, fuelcat = {fuelcat}")
    return con.all_consumption, con_out.final_dict, flinput.season, flinput.region, con.gf_TotConTPA
    

#plotting

#component_list = ("Litter", "1 Hour", "10 Hour", "100 Hour")
#fuelbed_namelist = ["003 Douglas-fir forest", "014 California black oak woodland", "023 Lodgepole pine forest", "012 Red fir -- mountain hemlock -- lodgepole pine -- western", "001 Black cottonwood -- Douglas-fir -- quaking aspen riparia"]
#fuel_moistures = [0.15000000596046448,  0.12000000476837158,  0.10000000149011612,  0.079999998211860657, 0.1, 0.40]
#timesteps_list = [5, 50, 100, 200]
#
##dw1k_sum = np.sum([con_data[:, 5], con_data[:, 6], con_data[:, 7], con_data[:, 8], con_data[:, 9], con_data[:, 10]], axis = 0)
##litter_data = con_data[:,1]
##dw1_data = con_data[:,2]
##dw10_data = con_data[:,3]
##dw100_data = con_data[:,4]
#
#
#con_data_list = []
#for fuelbed_name in fuelbed_namelist:
#    con_data = main(0, 0, fuelbed_name, 15, fuel_moistures, 21, 0.5, 0) 
#    con_data_list.append(con_data)
    
        

#for i in range(0, len(component_list) + 1):
#    index = 1
#    fig, ax = plt.subplots(figsize = (10, 10))
#    timesteps = np.arange(timesteps_list[i]) * 15 / 60
#    for j, fuelbed_data in enumerate(con_data_list):
#        plt.plot(timesteps, fuelbed_data[:timesteps_list[i],index], label = fuelbed_namelist[j])
#    # Add labels and legend
#    plt.xlabel('Time (min)')
#    plt.ylabel('Fuel Load (Kg/m^2)')
#    plt.title(component_list[i])
#    plt.legend()
#    index = index + 1

    
#for fuelbed_name in fuelbed_namelist:
#    last_con = 1500   
#    con_data = main(0, 0, fuelbed_name, 15, fuel_moistures, 21, 0.5, 0) 
#    fig, ax = plt.subplots(figsize = (10, 10))
#    timesteps = np.arange(last_con) * 15 / (60*60)
#    dw1k_sum = np.sum([con_data[:last_con, 5], con_data[:last_con, 6], con_data[:last_con, 7], con_data[:last_con, 8], con_data[:last_con, 9], con_data[:last_con, 10]], axis = 0)
#    
#    lit_norm =  con_data[:last_con,1]/max(con_data[:last_con,1])*100
#    dw1_norm =  con_data[:last_con,2]/max(con_data[:last_con,2])*100
#    dw10_norm =  con_data[:last_con,3]/max(con_data[:last_con,3])*100
#    dw100_norm =  con_data[:last_con,4]/max(con_data[:last_con,4])*100
#    dw1k_norm =  dw1k_sum/max(dw1k_sum)*100
#    
#    plt.plot(timesteps, lit_norm, label = "Litter")
#    plt.plot(timesteps, dw1_norm, label = "1 Hour Woody Fuels")
#    plt.plot(timesteps, dw10_norm, label = "10 Hour Woody Fuels")
#    plt.plot(timesteps, dw100_norm, label = "100 Hour Woody Fuels")
#    plt.plot(timesteps, dw1k_norm, label = "1000 Hour Woody Fuels")
#    # Add labels and legend
#    plt.xlabel('Time (hour)', fontsize=18)
#    plt.ylabel('Percent of Fuelload Availible for Consumption', fontsize=18)
#    plt.title(fuelbed_name, fontsize=20)
#    plt.legend(fontsize=18)
#    plt.show()

#fuel_moistures1 = [0.15,  0.12,  0.10,  0.079, 0.1, 0.40]
#fuel_moistures2 = [0.1,  0.1,  0.1,  0.05, 0.05, 0.10]
#fuel_moistures3 = [0.4,  0.3,  0.2,  0.1, 0.1, 0.80]
#env_conditions_list = [#[fuel_moistures1, 21],
#                       [fuel_moistures2, 30],
#                       [fuel_moistures3, 15]]
#    
#for moistures, temp in env_conditions_list: 
#    last_con = 800  
#    con_data = main(0, 0, "003 Douglas-fir forest", 15, moistures, temp, 0.5, 0) 
#    dw1k_sum = np.sum([con_data[:last_con, 5], con_data[:last_con, 6], con_data[:last_con, 7], con_data[:last_con, 8], con_data[:last_con, 9], con_data[:last_con, 10]], axis = 0)
#    fig, ax = plt.subplots(figsize = (10, 10))
#    timesteps = np.arange(last_con) * 15 / 60
#    plt.plot(timesteps, con_data[:last_con,1], label = "Litter")
#    plt.plot(timesteps, con_data[:last_con,2], label = "1 Hour Woody Fuels")
#    plt.plot(timesteps, con_data[:last_con,3], label = "10 Hour Woody Fuels")
#    plt.plot(timesteps, con_data[:last_con,4], label = "100 Hour Woody Fuels")
#    plt.plot(timesteps, dw1k_sum, label = "1000 Hour Woody Fuels")
#    # Add labels and legend
#    plt.xlabel('Time (min)', fontsize = 18)
#    plt.ylabel('Fuel Load (Kg/m^2)', fontsize = 18)
#    plt.title(f"003 Douglas-fir forest \n Fuel Moistures = {moistures[:4]} \n Temperature = {temp} °C", fontsize = 20)
#    plt.legend(fontsize = 18)
#    plt.show()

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


