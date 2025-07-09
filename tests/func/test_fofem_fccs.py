import logging
import pytest
import csv
import numpy as np
import os
from pathlib import Path
from py_fofem.run_fofem import main
from py_fofem import utils
from py_fofem.datatypes import e_Covergroup
import random

logging.basicConfig(level=logging.DEBUG)

project_root = Path(__file__).resolve().parents[2]
fccs_fuelbeds_path =  os.path.join(project_root, "src","py_fofem","data", "fof_fccs.csv")

#make dictionary of fofem fuelbed names and fofem fuelbed numbers (universal)
num_name_dict = utils.make_fuelbed_num_nume_dict()

def read_input_data(path):
    #read in input data as dictionary
    with open(path, mode='r', encoding='utf-8-sig') as file:
        reader = csv.DictReader(file)
        input_data_dict = [row for row in reader]
    return input_data_dict

def read_cpp_data(path):
    # Initialize dictionary to store data
    cpp_data = {}
    current_fuelbed = None

    # Read the CSV file as dictionary where each fuelbed name corresponds to an array with all the data from that simualtion
    with open(path, mode='r', newline='', encoding='utf-8') as file:
        reader = csv.reader(file)
        
        for row in reader:
            if row[0].startswith("simulation_start"):
                # Extract fuelbed name
                current_fuelbed = row[0].split(": ", 1)[1]
                # Initialize a new entry in the dictionary
                cpp_data[current_fuelbed] = []
            elif current_fuelbed is not None:
                # Append data rows to the current fuelbed
                cpp_data[current_fuelbed].append(row)
    return cpp_data

def select_random_fuelbeds():
    # select a subset of fccs fuelbeds to test fofem, minimum is 10.
    # randomly select at least 1 fuelbed from each of the 10 covergroups
    number_of_fuelbeds = 15 #min 10
    num_name_dict = utils.make_fuelbed_num_nume_dict()
    name_num_dict = {v: k for k, v in num_name_dict.items()}
    all_fuelbed_names = utils.get_fuelbed_names()
    all_fuelbed_nums = [name_num_dict.get(name) for name in all_fuelbed_names]
    fccs_fuelbed_array = utils.fccs_csv_to_array()
    all_covertypes = ["SB","SG","SGC","PC","PN","WPH","RJP","BBS","PFL","GG",""]
    selected_fuelbeds = []
    
    #select fuelbed for each covergroup
    for covergroup in all_covertypes: 
        covergroup_fuelbeds = [fuelbed[4] for fuelbed in fccs_fuelbed_array if fuelbed[22] == covergroup]
        selected_fuelbed = random.choice(covergroup_fuelbeds)
        selected_fuelbeds.append(int(name_num_dict.get(selected_fuelbed)))
    
    #select extra fuelbeds if needed
    num_extra_fuelbeds = number_of_fuelbeds - len(selected_fuelbeds)
    if num_extra_fuelbeds > 0:
        remaining_fuelbed_nums = [num for num in all_fuelbed_nums if num not in selected_fuelbeds]
        selected_fuelbeds.extend(random.sample(remaining_fuelbed_nums, min(num_extra_fuelbeds, len(remaining_fuelbed_nums))))
    print(f"fuelbeds for testing = {selected_fuelbeds}")
    return selected_fuelbeds

def test_fofem():    
    project_root = Path(__file__).resolve().parents[2]
    input_data_path = os.path.join(os.path.dirname(__file__), "test_fofem_fccs_inputdata.csv")
    
    input_data_dict = read_input_data(input_data_path)  
    fuelbed_numbers = select_random_fuelbeds()
    
    timestep = 15
    which_efs = "default"
    fire_type = "wildfire" 
    
    for test_case_num in range(0,11):
        
        cpp_con_data_path = os.path.join(project_root, "tests", "func", "cpp_outfiles", f"con_out_cpp{test_case_num}.csv")
        cpp_emi_data_path = os.path.join(project_root, "tests", "func", "cpp_outfiles", f"emi_out_cpp{test_case_num}.csv")
        cpp_con_dict = read_cpp_data(cpp_con_data_path)
        cpp_emi_dict = read_cpp_data(cpp_emi_data_path)
        
        lat = float(input_data_dict[test_case_num]["lat"])
        lon = float(input_data_dict[test_case_num]["lon"])
        date = input_data_dict[test_case_num]["date"]
        per_cro_brn = float(input_data_dict[test_case_num]["per_cro_brn"])
        fuelcat = input_data_dict[test_case_num]["fuelcat"]
        dufftype = input_data_dict[test_case_num]["dufftype"]
        fmois1kh = float(input_data_dict[test_case_num]['fmois1kh'])
        fmois10h = float(input_data_dict[test_case_num]['fmois10h'])
        fmoisduff = float(input_data_dict[test_case_num]['fmoisduff'])
        tamb = float(input_data_dict[test_case_num]["tamb"])
        windspeed = float(input_data_dict[test_case_num]["windspeed"])
        fmois100h = fmois10h + 0.02
        fmois1h = fmois10h - 0.02
        fmoislit = fmois10h - 0.02

        for fuelbed in fuelbed_numbers: 
            fuelbed_name = num_name_dict.get(fuelbed)
            logging.info(f"fuelbed = {fuelbed_name}")
            con_data_rows = cpp_con_dict[fuelbed_name][1:]
            cpp_con_dict[fuelbed_name] = [list(map(float, row)) for row in con_data_rows]
            emi_data_rows = cpp_emi_dict[fuelbed_name][1:]
            cpp_emi_dict[fuelbed_name] = [list(map(float, row)) for row in emi_data_rows]
            
            met_data_array = utils.generate_met_data_array(windspeed, tamb)
            allcon_py, allemi_py, season, region, sim_length_seconds = main(lat, lon, date, fuelbed_name, timestep, fmois1kh, fmois100h, fmois10h, fmois1h, fmoislit, fmoisduff, per_cro_brn, fuelcat, dufftype, met_data_array, which_efs, fire_type, False)
            
            con_current_fuelbed_cpp = cpp_con_dict[fuelbed_name]
            emi_current_fuelbed_cpp = cpp_emi_dict[fuelbed_name]

            #asserts     
            for time in range(1, len(con_current_fuelbed_cpp)):
                for component_index in range(1, 18):
                    if np.isnan(con_current_fuelbed_cpp[time][component_index]):
                        con_current_fuelbed_cpp[time][component_index] = 0
                    assert allcon_py[time][component_index] == pytest.approx(con_current_fuelbed_cpp[time][component_index], abs = 1e-5), f"failed at time: {time}, index: {component_index}, python = {allcon_py[time][component_index]}, c = {con_current_fuelbed_cpp[time][component_index]}, fuelbed = {fuelbed_name}, testcase = {test_case_num}"  

                for chem_index in range(1,14):
                    assert allemi_py[time][chem_index] == pytest.approx(emi_current_fuelbed_cpp[time][chem_index], abs = 1e-2), f"failed at time: {time}, index: {chem_index}, python = {allemi_py[time][chem_index]}, c = {emi_current_fuelbed_cpp[time][chem_index]}, fuelbed = {fuelbed_name}, testcase = {test_case_num}"
