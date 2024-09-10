import csv
import pandas as pd
import json
import copy
from datetime import datetime
import glob
import os
from py_fofem.run_fofem import main
import py_fofem.utils as utils
from pathlib import Path
#run multiple cases in fofem 



#define paths
project_root = Path(__file__).resolve().parents[3]
input_csv_path = os.path.join(project_root, "fofem_python","src","py_fofem","data", "daily_emissions_fofem_runs.csv")  
config_json_path = os.path.join(project_root, "fofem_python","config", "model_inputs.json")
output_folder_path = os.path.join(project_root, "fofem_python","config")
fccs_fuelbeds_path =  os.path.join(project_root, "fofem_python","src","py_fofem","data", "fof_fccs.csv")
all_con_out_path = os.path.join(project_root, "fofem_python", "out_files", "all_con_out.csv")
fi_out_path = os.path.join(project_root, "fofem_python", "out_files", "fi_out.csv") 

input_csv_path = input("Enter the path for the input CSV file or press enter for default path: src/py_fofem/data/daily_emissions_fofem_runs.csv")
# Set default path if no input is provided
if not input_csv_path:
    input_csv_path = os.path.join(project_root, "fofem_python","src","py_fofem","data", "daily_emissions_fofem_runs.csv")
    
all_con_out_path = input("Enter the path for the output CSV file or press enter for default path: out_files/all_con_out.csv")
# Set default path if no input is provided
if not all_con_out_path:
    all_con_out_path = os.path.join(project_root, "fofem_python", "out_files", "all_con_out.csv")
    
fi_out_path = input("Enter the path for the output FI CSV file or press enter for default path: out_files/fi_out.csv")
# Set default path if no input is provided
if not fi_out_path:
    fi_out_path = os.path.join(project_root, "fofem_python", "out_files", "fi_out.csv")


#read in data
input_combinations = pd.read_csv(input_csv_path)
fccs_fuelbeds = pd.read_csv(fccs_fuelbeds_path)

#create dictionary of fccs fuelbed numbers and full names
num_name_dict = {}
for num_name in fccs_fuelbeds['Num-Name']:
    num, name = num_name.split(' ', 1)
    num_name_dict[int(num)] = num_name

# Preprocess input data
input_combinations['fuelbed_name'] = input_combinations['fuelbed_name'].apply(lambda x: num_name_dict.get(x)) #set correct fuelbed names based on fuelbed numbers
#input_combinations['fmois100h'] = input_combinations['fmois10h'] + 0.02
#input_combinations['fmois1h'] = input_combinations['fmois10h'] - 0.02
#input_combinations['fmoislit'] = input_combinations['fmois1h']
#input_combinations['fmoisduff'] = input_combinations['fmois1kh']
input_combinations['date_time'] = pd.to_datetime(input_combinations['date_time'].astype(str), format='%Y%m%d%H')
input_combinations['date_time'] = input_combinations['date_time'].dt.strftime('%Y-%m-%d_%H:%M:%S')

def run_bulk_fofem():
    # delete old files
    old_config_files = glob.glob(os.path.join(project_root, "config", "config_*"))
    for file_path in old_config_files:
            os.remove(file_path)

    # Create all the necessary config files
    with open(config_json_path, 'r') as file:
        config_json = json.load(file)

    # Iterate over each row in the CSV to create and save updated JSON configurations
    for index, row in input_combinations.iterrows():
        updated_config = copy.deepcopy(config_json)
        for key in row.index:
            if key in updated_config['simulation']:
                updated_config['simulation'][key] = row[key]
        # Save the updated configuration to a new JSON file
        output_file_path = f"{output_folder_path}config_{index}.json"
        with open(output_file_path, 'w') as file:
            json.dump(updated_config, file, indent=4)

    #run fofem for each configuration 
    config_file_path_pattern =  os.path.join(project_root, "fofem_python","config", "config_*.json")      
    config_files = glob.glob(config_file_path_pattern)

    emi_headers = ["time", "pm25_flaming", "ch4_flaming", "co_flaming", "co2_flaming", "pm10_flaming", "nox_flaming", "so2_flaming", "pm25_smoldering", "ch4_smoldering", "co_smoldering", "co2_smoldering", "pm10_smoldering", "nox_smoldering", "so2_smoldering", "fire_intensity"]

    con_headers = ["date_time", "fuelbed_name", "consumed_flaming", "consumed_smoldering", "pm25", "pm10", "co", "co2", "ch4", "nox", "so2", "fi"]
   
    with open(all_con_out_path, 'w') as con_f, \
        open(fi_out_path, 'w') as fi_f:
        total_writer = csv.writer(con_f)
        total_writer.writerow(con_headers)
        fi_writer = csv.writer(fi_f)

        for index, config in enumerate(config_files):
            # Load the JSON file
            with open(config, 'r') as file:
                data = json.load(file)

            simulation = data['simulation']
            met_dat_path = simulation.get('met_dat_path', '')
            if met_dat_path == "false" or met_dat_path == "FALSE" or met_dat_path == False:
                ambient_temp = simulation.get('ambient_temp')
                windspeed = simulation.get('windspeed')
                metdat_array = utils.generate_met_data_array(windspeed, ambient_temp)
            else:
                metdat_array =  utils.csv_to_array(met_dat_path)

            all_consumption, all_emissions, season, region = main(
                        simulation['lat'], simulation['lon'], simulation['date_time'], simulation['fuelbed_name'], simulation['timestep'],
                        simulation['fmois1kh'], simulation['fmois100h'], simulation['fmois10h'], simulation['fmois1h'], simulation['fmoislit'],
                        simulation['fmoisduff'], simulation['percent_crown_burn'], simulation['fuelcat'], simulation['dufftype'], metdat_array, simulation['emission_factors'], simulation["fire_type"])
            print(f"finished simulation {index}")

            consumed_flaming = 0
            consumed_smoldering = 0
            for time_index, row in enumerate(all_consumption):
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
            for time_index, row in enumerate (all_emissions):
                fi_now = all_emissions[time_index][15]
                if fi_now > fi_last:
                    fi_max = fi_now
                fi_last = fi_now

                pm25   = pm25 + all_emissions[time_index][1] + all_emissions[time_index][8]
                pm10  = pm10 + all_emissions[time_index][5] + all_emissions[time_index][12]
                co     = co  + all_emissions[time_index][3] + all_emissions[time_index][10]
                co2    = co2 + all_emissions[time_index][4] + all_emissions[time_index][11] 
                ch4    = ch4 + all_emissions[time_index][9] + all_emissions[time_index][2] 
                nox    = nox + all_emissions[time_index][6] + all_emissions[time_index][13]
                so2    = so2 + all_emissions[time_index][7] + all_emissions[time_index][14]

                fi_writer.writerow([simulation['date_time'], simulation['fuelbed_name'], all_emissions[time_index][15]])
            total_writer.writerow([simulation['date_time'], simulation['fuelbed_name'], consumed_flaming, consumed_smoldering, pm25, pm10, co, co2, ch4, nox, so2, fi_max])



