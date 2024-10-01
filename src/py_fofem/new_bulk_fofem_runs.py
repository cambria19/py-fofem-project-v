import csv
import pandas as pd
import json
import copy
from datetime import datetime
import glob
import os
import logging
from py_fofem.run_fofem import main
import py_fofem.utils as utils
from pathlib import Path
#run multiple cases in fofem 


logging.basicConfig( level=logging.DEBUG, format='%(asctime)s - %(levelname)s - %(message)s' )

project_root = Path(__file__).resolve().parents[3]
model_data_path = os.path.join("/uufs/chpc.utah.edu/common/home/u6043241/FCCS_scripts/CreekFire/fromang/fofem_inputs/fof9_67_aggregated.csv")  #change this to your input data csv
fccs_fuelbeds_path =  os.path.join(project_root, "fofem_python","src","py_fofem","data", "fof_fccs.csv")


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
        fuelbed_name = int(row[fuelbed_name_index])
        row[fuelbed_name_index] = num_name_dict.get(fuelbed_name, '')
        model_inputs.append(row)
 
output_totals_array = []  
output_alltimes_array = []
output_fi_array = [] 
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
    percent_crown_burn = float(row[11])
    fuelcat = row[12]
    dufftype = row[13]
    met_dat_path = row[14]
    ambient_temp = float(row[15])
    windspeed = float(row[16])
    emission_factors = row[17]
    fire_type = row[18]
    
    #pre processing
    if met_dat_path == "false" or met_dat_path == "FALSE" or met_dat_path == False:
        metdat_array = utils.generate_met_data_array(windspeed, ambient_temp)
    else:
        metdat_array =  utils.csv_to_array(met_dat_path)

    #run model
    print(sim_num)
    all_consumption, all_emissions, season, region = main(lat, lon, date_time, fuelbed_name, timestep, fmois1kh, fmois100h, fmois10h, fmois1h, fmoislit, fmoisduff, percent_crown_burn, fuelcat, dufftype, metdat_array, emission_factors, fire_type)
    sim_num = sim_num + 1
    #post processing                 
    consumed_flaming = 0
    consumed_smoldering = 0
    for time_index in range(len(all_consumption)):
        consumed_flaming = consumed_flaming + all_consumption[time_index][13]
        consumed_smoldering = consumed_smoldering + all_consumption[time_index][15]   
        
    pm25 = 0 
    pm10 = 0
    co = 0
    co2 = 0
    ch4 = 0
    nox = 0
    so2 = 0 
    fi_max = 0
    fi_last = 0
    for time_index in range(len(all_emissions)):
        fi_now = all_emissions[time_index][15]
        if fi_now > fi_last:
            fi_max = fi_now
        fi_last = fi_now
        
        # pm25   = pm25 + all_emissions[time_index][1] + all_emissions[time_index][8]
        # pm10  = pm10 + all_emissions[time_index][5] + all_emissions[time_index][12]
        # co     = co  + all_emissions[time_index][3] + all_emissions[time_index][10]
        # co2    = co2 + all_emissions[time_index][4] + all_emissions[time_index][11] 
        # ch4    = ch4 + all_emissions[time_index][9] + all_emissions[time_index][2] 
        # nox    = nox + all_emissions[time_index][6] + all_emissions[time_index][13]
        # so2    = so2 + all_emissions[time_index][7] + all_emissions[time_index][14]
        
        #output emissions at each timestep instead of total
        pm25   = all_emissions[time_index][1] + all_emissions[time_index][8]
        pm10  = all_emissions[time_index][5] + all_emissions[time_index][12]
        co     = all_emissions[time_index][3] + all_emissions[time_index][10]
        co2    = all_emissions[time_index][4] + all_emissions[time_index][11] 
        ch4    = all_emissions[time_index][9] + all_emissions[time_index][2] 
        nox    = all_emissions[time_index][6] + all_emissions[time_index][13]
        so2    = all_emissions[time_index][7] + all_emissions[time_index][14]
        
        #fi_row = [date_time, fuelbed_name, time_index, all_emissions[time_index][15]]
        #output_fi_array.append(fi_row)
        
        #get current fire intesnity for each timestep
        fi_cur = all_emissions[time_index][15]
    
        model_output_list = [consumed_flaming, consumed_smoldering, pm25, pm10, co, co2, ch4, nox, so2, fi_cur, time_index]
        new_row = list(row) + model_output_list
        output_totals_array.append(new_row)
    
#write csvs 
fi_out_path = os.path.join(project_root, "fofem_python", "out_files", "fi_out.csv") 
model_totals_path = os.path.join("/uufs/chpc.utah.edu/common/home/u6043241/lin-group18/CW/fireint_casestudy/9_67_aggr_2020_out.csv") 
totals_headers = ["lat", "lon", "date_time", "fuelbed_name", "timestep", "fmois1kh", "fmois100h", "fmois10h", "fmois1h", "fmoislit", "fmoisduff", "percent_crown_burn", "fuelcat", "dufftype", "met_dat_path", "ambient_temp", "windspeed", "emission_factors", "fire_type", "consumed_flaming", "consumed_smoldering", "pm25", "pm10", "co", "co2", "ch4", "nox", "so2", "fi", "timeidx"]
fi_headers = ["date_time", "fuelbed_name", "timestep", "fi"]   
       
with open(model_totals_path, mode='w', newline='') as outfile: #write back to same file as inputs
    writer = csv.writer(outfile)
    writer.writerow(totals_headers)  # Write the header
    for row in output_totals_array:
        # Check if the first six columns are all zeroes
        if not all(value == 0 for value in row[22:29]):  # Check columns pm25 to fi (emisions and fire intensity) for when they are not all equal to zero
            writer.writerow(row)
    # writer.writerows(output_totals_array)   # Write the data rows
    
#with open(fi_out_path, mode='w', newline='') as outfile: #write back to same file as inputs
#    writer = csv.writer(outfile)
#    writer.writerow(fi_headers)  # Write the header
#    writer.writerows(output_fi_array)   # Write the data rows
