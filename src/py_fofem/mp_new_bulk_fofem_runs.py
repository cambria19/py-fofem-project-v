import csv
import pandas as pd
import json
import copy
from datetime import datetime
import glob
import os
import logging
import multiprocessing as mp
from pathlib import Path
current_path = Path(__file__).resolve()
print(f"Resolved path: {current_path}")

for i in range(5):  # Adjust the range to the number of levels you're interested in
    print(f"Parent[{i}]: {current_path.parents[i]}")
import py_fofem.utils as utils
from py_fofem.run_fofem import main
import py_fofem.utils as utils

logging.basicConfig( level=logging.DEBUG, format='%(asctime)s - %(levelname)s - %(message)s' )

# Function to split fofem inputs into chunks for multiprocessing
def chunk_inputs(data, chunk_size):
    for i in range(0, len(data), chunk_size):
        yield data[i:i + chunk_size]
output_totals_chunk = []

# Function to process a chunk of fofem inputs
def process_chunk(chunk, num_name_dict):
    sim_num = 0
    for chunk_row in chunk:
        lat = float(chunk_row[0])
        lon = float(chunk_row[1])
        date_time = (chunk_row[2])
        fuelbed_name = chunk_row[3]
        timestep = int(chunk_row[4])
        fmois1kh = float(chunk_row[5])
        fmois100h = float(chunk_row[6])
        fmois10h = float(chunk_row[7])
        fmois1h = float(chunk_row[8])
        fmoislit = float(chunk_row[9])
        fmoisduff = float(chunk_row[10])
        percent_crown_burn = float(chunk_row[11])
        fuelcat = chunk_row[12]
        dufftype = chunk_row[13]
        met_dat_path = False
        ambient_temp = float(chunk_row[15])
        windspeed = float(chunk_row[16])
        emission_factors = chunk_row[17]
        fire_type = chunk_row[18]
        con_ob = False
        
        #pre processing
        if met_dat_path == "false" or met_dat_path == "FALSE" or met_dat_path == False:
            metdat_array = utils.generate_met_data_array(windspeed, ambient_temp)
        else:
            metdat_array =  utils.csv_to_array(met_dat_path)

        #run model
        all_consumption, all_emissions, season, region, sim_length_seconds = main(lat, lon, date_time, fuelbed_name, timestep, fmois1kh, fmois100h, fmois10h, fmois1h, fmoislit, fmoisduff, percent_crown_burn, fuelcat, dufftype, metdat_array, emission_factors, fire_type, con_ob)
        sim_num = sim_num + 1
        #post processing               
        consumed_flaming = 0
        consumed_smoldering = 0
        for time_index in range(len(all_consumption)):
            consumed_flaming = consumed_flaming + all_consumption[time_index][13]
            consumed_smoldering = consumed_smoldering + all_consumption[time_index][15]   
            
        pm25, pm10, co, co2, ch4, nox, so2, fi_max, fi_last = 0, 0, 0, 0, 0, 0, 0, 0, 0
        
        burning = True
        num_timesteps = int((sim_length_seconds - 60)/15)
        for time_index in range(num_timesteps):
            duff_fi = all_emissions[time_index][16]
            fi_cur = all_emissions[time_index][15] + duff_fi # Dead woody + herb + shrub + duff fire intensity (no crown)
   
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
        
            model_output_list = [consumed_flaming, consumed_smoldering, pm25, pm10, co, co2, ch4, nox, so2, fi_cur, time_index]
            chunk_row = list(chunk_row)
            new_row = chunk_row[:-3] + model_output_list + chunk_row[-3:]
            output_totals_chunk.append(new_row)


    return output_totals_chunk
    
# Main multiprocessing function
# def process_model_inputs(model_inputs, num_name_dict, chunk_size=200):
#     pool = mp.Pool(processes=8)
#     results = []

#     # Step 1: Split model inputs into chunks
#     chunks = list(chunk_inputs(model_inputs, chunk_size))

#     # Step 2: Process chunks in parallel
#     for chunk in chunks:
#         result = pool.apply_async(process_chunk, (chunk, num_name_dict))
#         results.append(result)

#     # Step 3: Gather all results
#     output_totals_array = []
    
#     for result in results:
#         output_totals_chunk = result.get()
#         output_totals_array.extend(output_totals_chunk)
    
#     # Step 4: Close pool and wait for all processes to finish
#     pool.close()
#     pool.join()

#     return output_totals_array

def process_model_inputs(model_inputs, num_name_dict, chunk_size=50):
    # Split model inputs into smaller chunks
    chunks = list(chunk_inputs(model_inputs, chunk_size))
    chunk_args = [(chunk, num_name_dict) for chunk in chunks]
    
    num_processes = min(mp.cpu_count(), len(chunks))

    with mp.Pool(processes=num_processes) as pool:
        results = pool.map(process_chunk_wrapper, chunk_args, chunksize=1)

    output_totals_array = [item for sublist in results for item in sublist]
    return output_totals_array

def process_chunk_wrapper(args):
    chunk, num_name_dict = args
    return process_chunk(chunk, num_name_dict)

# Write output arrays to CSV files
def write_output_to_csv(output_totals_array):
    # Path to output files
    model_totals_path = os.path.join("/uufs/chpc.utah.edu/common/home/u6043241/lin-group22/CW/Fire_Atlas_CA/creekfire/fofout_FA_creekfire.csv") 
    # model_totals_path = '/Users/newuser/Desktop/WildfireRP/PostPros/Fire_atlas/test_fofem_run_creekfire/creekfire_FA_fofem_outputs_ORIGFCCS.csv'
    
    # CSV headers
    totals_headers = ["lat", "lon", "date_time", "fuelbed_name", "timestep", "fmois1kh", "fmois100h", "fmois10h", "fmois1h", "fmoislit", "fmoisduff", "percent_crown_burn", "fuelcat", "dufftype", "met_dat_path", "ambient_temp", "windspeed", "emission_factors", "fire_type", "consumed_flaming", "consumed_smoldering", "pm25", "pm10", "co", "co2", "ch4", "nox", "so2", "fi", "timeidx","con_ob","fire_id","hourly_growth"]

    # Write output_totals_array to output CSV
    with open(model_totals_path, mode='w', newline='') as outfile:
        writer = csv.writer(outfile)
        writer.writerow(totals_headers)  # Write the header
        for row in output_totals_array:
            # Check if the first six columns are all zeroes
            if not all(value == 0 for value in row[22:29]):     # Check columns pm25 to fi (emisions and fire intensity) for when they are not all equal to zero
                writer.writerow(row)

    print(f"Output written to {model_totals_path}")

if __name__ == '__main__':
    # Create the num_name_dict from fccs_path
    num_name_dict = {}
    project_root = Path(__file__).resolve().parents[3]
    fccs_fuelbeds_path =  os.path.join(project_root, "fofem_python","src","py_fofem","data", "fof_fccs.csv")
    model_data_path = os.path.join("/uufs/chpc.utah.edu/common/home/u6043241/fire_atlas/hdwi/growth_partitioning/creekfire_FA_fofem_inputs.csv")   #change this to your input data csv
    # model_data_path = '/Users/newuser/Desktop/WildfireRP/PostPros/Fire_atlas/test_fofem_run_creekfire/creekfire_FA_fofem_inputs.csv'
    
    #make dictionary of fofem fuelbed names and fofem fuelbed numbers (universal)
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

    # Process inputs in parallel
    output_totals_array = process_model_inputs(model_inputs, num_name_dict)
    
    # Write results to CSV files
    write_output_to_csv(output_totals_array)
