import csv
from datetime import datetime, timedelta
import os   
from py_fofem.run_fofem import main
import py_fofem.utils as utils
from pathlib import Path
import logging
#run multiple cases in fofem 

logging.basicConfig(level=logging.DEBUG)
is_crown = "nocrown"
is_crown = "crown"
#define paths
project_root = Path(__file__).resolve().parents[2]
fccs_fuelbeds_path =  os.path.join(project_root, "fofem_python","src","py_fofem","data", "fof_fccs.csv")
model_data_path = f"YOUR PATH HERE"
# out files
fi_out_path = os.path.join(project_root, "fofem_python", "out_files", f"wf_{is_crown}_spatial_fi.csv") 
model_totals_path = os.path.join(project_root, "fofem_python", "out_files", f"wf_{is_crown}_spatial_runs.csv")

#make dictionary of fofem fuelbed names and fofem fuelbed numbers (universal)
num_name_dict = {}
with open(fccs_fuelbeds_path, mode='r') as fccs_file:
    reader = csv.reader(fccs_file)
    next(reader)  # Skip header if there is one
    for row in reader:
        num_name = row[4]  
        num, name = num_name.split(' ', 1)
        num_name_dict[int(num)] = num_name

#read in model inputs
model_inputs = []
with open(model_data_path, mode='r') as model_file:
    reader = csv.reader(model_file)
    header = next(reader)  # Read header
    fuelbed_name_index = header.index('fuelbed_name')
    # Update model data with fuelbed name instead of number and format date_time
    for row in reader:
        fuelbed_name = int(float(row[fuelbed_name_index]))
        row[fuelbed_name_index] = num_name_dict.get(fuelbed_name, "-999 No Data")
        model_inputs.append(row)
 
output_totals_array = []  
output_alltimes_array = []
output_fi_array = [] 
fi_array = []
sim_num = 0       
for row in model_inputs:
    
    lat = float(row[0])
    lon = float(row[1])
    date_time = row[2]
    fuelbed_name = row[3]
    timestep = int(row[4])
    fmois1kh = float(row[5])
    fmois100h = float(row[6])
    fmois10h = float(row[7])
    fmois1h = float(row[8])
    fmoislit = float(row[9])
    fmoisduff = float(row[10])
    percent_crown_burn = max((float(row[11]) * 100), 0)
    fuelcat = row[12]
    dufftype = row[13]
    met_dat_path = row[14]
    ambient_temp = float(row[15])
    windspeed = float(row[16])
    emission_factors = row[17]
    fire_type = row[18]
    
    if is_crown == "scaled":
        load_ob = (float(row[19]), float(row[20])) #understory, canopy
    else:
        load_ob = False
    
    #pre processing
    if met_dat_path == "false" or met_dat_path == "FALSE" or met_dat_path == False:
        metdat_array = utils.generate_met_data_array(windspeed, ambient_temp)
    else:
        metdat_array =  utils.csv_to_array(met_dat_path)
        

    #run model
    if utils.validate_all_inputs(lat, lon, date_time, fuelbed_name, timestep, fmois1kh, fmois100h, fmois10h, fmois1h, fmoislit, fmoisduff, percent_crown_burn, fuelcat, dufftype, metdat_array, emission_factors, fire_type, load_ob):
        print(f"{sim_num} of {len(model_inputs)}")
        all_consumption, all_emissions, season, region, sim_length_seconds = main(lat, lon, date_time, fuelbed_name, timestep, fmois1kh, fmois100h, fmois10h, fmois1h, fmoislit, fmoisduff, percent_crown_burn, fuelcat, dufftype, metdat_array, emission_factors, fire_type, load_ob)
        sim_num = sim_num + 1
        #post processing   
        date_time = datetime.strptime(date_time, "%Y-%m-%d_%H:%M:%S")           
        consumed_flaming = 0
        consumed_smoldering = 0
        for time_index in range(len(all_consumption)):
            consumed_flaming = consumed_flaming + all_consumption[time_index][13]
            consumed_smoldering = consumed_smoldering + all_consumption[time_index][15]

        pm25, pm10, co, co2, ch4, nox, so2 = 0, 0, 0, 0, 0, 0, 0

        burning = True
        num_timesteps = min(int((sim_length_seconds - 60)/15) + 1, 3000)
        for time_index in range(num_timesteps):
            duff_fi = all_emissions[time_index][16]
            crown_fi = all_emissions[time_index][17]
            fi = all_emissions[time_index][15] + duff_fi + crown_fi # Dead woody + herb + shrub + duff + crown fire intensity
            pm25 += all_emissions[time_index][1] + all_emissions[time_index][8]
            pm10 += all_emissions[time_index][5] + all_emissions[time_index][12]
            co += all_emissions[time_index][3] + all_emissions[time_index][10]
            co2 += all_emissions[time_index][4] + all_emissions[time_index][11]
            ch4 += all_emissions[time_index][9] + all_emissions[time_index][2]
            nox += all_emissions[time_index][6] + all_emissions[time_index][13]
            so2 += all_emissions[time_index][7] + all_emissions[time_index][14]

            # Calculate the time for each heat flux time step
            heatflux_time = date_time + timedelta(seconds=(60 + (time_index * 15)))

            fi_array.append([str(heatflux_time), lon, lat, fi, duff_fi, crown_fi])
            model_output_list = [consumed_flaming, consumed_smoldering, pm25, pm10, co, co2, ch4, nox, so2]
        new_row = list(row) + model_output_list
        output_totals_array.append(new_row)
    else:
        print("Did not pass validation")
         
#write csvs 
if is_crown == "scaled":
    totals_headers = ["lat", "lon", "date_time", "fuelbed_name", "timestep", "fmois1kh", "fmois100h", "fmois10h", "fmois1h", "fmoislit", "fmoisduff", "percent_crown_burn", "fuelcat", "dufftype", "met_dat_path", "ambient_temp", "windspeed", "emission_factors", "fire_type", "uf_load_ob", "cf_load_ob", "consumed_flaming", "consumed_smoldering", "pm25", "pm10", "co", "co2", "ch4", "nox", "so2"] 
else:
    totals_headers = ["lat", "lon", "date_time", "fuelbed_name", "timestep", "fmois1kh", "fmois100h", "fmois10h", "fmois1h", "fmoislit", "fmoisduff", "percent_crown_burn", "fuelcat", "dufftype", "met_dat_path", "ambient_temp", "windspeed", "emission_factors", "fire_type", "consumed_flaming", "consumed_smoldering", "pm25", "pm10", "co", "co2", "ch4", "nox", "so2"] 
fi_headers = ["date_time", "lon", "lat", "fi", "duff_fi", "crown_fi"]
       
with open(model_totals_path, mode='w', newline='') as outfile: 
    writer = csv.writer(outfile)
    writer.writerow(totals_headers)         # Write the header
    writer.writerows(output_totals_array)   # Write the data rows
    
with open(fi_out_path, mode='w', newline='') as outfile: 
    writer = csv.writer(outfile)
    writer.writerow(fi_headers)         # Write the header
    writer.writerows(fi_array)          # Write the data rows
    
