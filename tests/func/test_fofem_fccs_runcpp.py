from cffi import FFI
import logging
import pytest
import csv
import numpy as np
import os
from pathlib import Path
import sys
from py_fofem import utils
    
def write_output_tocsv(fuelbed_name, headers, model_out_array, filename):  
    
    test_fofem_cpp_path = os.path.join(os.path.dirname(__file__), "cpp_outfiles", filename)
    row_length = len(headers)
        
    with open(test_fofem_cpp_path, 'a') as file: 
        writer = csv.writer(file)
        writer.writerow([f"simulation_start: {fuelbed_name}"]) # mark end of simulation
        writer.writerow(headers)  # Write consumption headers
        for row in model_out_array:
            valid_row = row[0:row_length]
            if(all(x == 0 for x in valid_row)):
                break
            else:
                writer.writerow(valid_row)
  
    
def run_fofem_cpp_test(ffi_object, c_fofem_lib, testcase_num, fuelbed_name, input_data):
    project_root = Path(__file__).resolve().parents[2]
    fccs_data_path =  os.path.join(project_root, "src","py_fofem","data", "fof_fccs.csv")
    
    per_cro_brn = float(input_data[testcase_num][4])
    fuelcat = input_data[testcase_num][5]
    dufftype = input_data[testcase_num][6] 
    fmois1kh = float(input_data[testcase_num][7])
    fmois10h = float(input_data[testcase_num][8])
    fmoisduff = float(input_data[testcase_num][9])
    tamb = float(input_data[testcase_num][10])
    windspeed = float(input_data[testcase_num][11])
    region = input_data[testcase_num][12]
    season = input_data[testcase_num][13]
    cri_int = -10
                
    #set up to run cpp SpatialFOFEM
    with open(fccs_data_path, newline="") as fccs_csv:
        fuelload_reader = csv.reader(fccs_csv, delimiter=",")
        next(fuelload_reader)  # skip header row
        
        errmess_cchar= ffi_object.new('char [100]')
        cons_cstruct = ffi_object.new('d_CI *')
        conout_cstruct = ffi_object.new("d_CO *")
        
        for i, row in enumerate(fuelload_reader):
            if row[4] == fuelbed_name:
                logging.debug(f'setting c loads: {i}, {row[4]}')
                
                covergroup = (row[22])
                #set fuelbed data in c
                c_fofem_lib.CI_Init(cons_cstruct)
                cons_cstruct.f_Duff = float(row[7])           
                cons_cstruct.f_DufDep = float(row[8])             
                cons_cstruct.f_Lit = float(row[6])          
                cons_cstruct.f_DW1 = float(row[11])           
                cons_cstruct.f_DW10 = float(row[12])           
                cons_cstruct.f_DW100 = float(row[13])          
                cons_cstruct.f_Snd_DW3 = float(row[14])      
                cons_cstruct.f_Snd_DW6 = 0     
                cons_cstruct.f_Snd_DW9 = float(row[15])
                cons_cstruct.f_Snd_DW20 = float(row[16])
                cons_cstruct.f_Rot_DW3 = float(row[17])
                cons_cstruct.f_Rot_DW6 = 0
                cons_cstruct.f_Rot_DW9 = float(row[18])
                cons_cstruct.f_Rot_DW20 = float(row[19])
                cons_cstruct.f_Herb = float(row[10])
                cons_cstruct.f_Shrub = float(row[9])
                cons_cstruct.cr_Region =  str(region).encode('ascii')
                cons_cstruct.cr_Season =  str(season).encode('ascii')
                cons_cstruct.cr_FuelCategory =  str(fuelcat).encode('ascii')
                cons_cstruct.cr_DufMoiMet =  b'Entire'
                cons_cstruct.cr_CoverGroup = str(covergroup).encode('ascii')
                cons_cstruct.cr_DuffType = str(dufftype).encode('ascii')
                cons_cstruct.f_Pc_CroBrn = per_cro_brn
                break

        #set environmental variables
        cons_cstruct.f_MoistDW10 = fmois10h*100
        cons_cstruct.f_MoistDW1000 = fmois1kh*100
        cons_cstruct.f_MoistDuff = fmoisduff*100
        cons_cstruct.cr_LoadFN =  b""
        cons_cstruct.cr_EmiFN =  b""
        cons_cstruct.cr_FirIntFil =  b""
        cons_cstruct.cr_BatchEqu =  b"No"
        #cons_cstruct.f_LitMoi = fmoislit
        #set sim params
        cons_cstruct.l_MAX_TIMES =        3000 
        cons_cstruct.f_INTENSITY =        50
        cons_cstruct.f_IG_TIME =          60.00
        cons_cstruct.f_WINDSPEED =        windspeed
        cons_cstruct.f_DEPTH =            0.3
        cons_cstruct.f_AMBIENT_TEMP =     tamb   
        cons_cstruct.f_R0 =               1.83
        cons_cstruct.f_DR =               0.4
        cons_cstruct.f_TIMESTEP =         15
        cons_cstruct.f_CriInt =           cri_int
        
        #run cpp SpatialFOFEM
        c_fofem_lib.do_BRN_Init()
        c_fofem_lib.do_BCM_SetInputs(cons_cstruct, conout_cstruct)
        c_fofem_lib.do_CM_Mngr(cons_cstruct, conout_cstruct, errmess_cchar)
        error_message = {b''.join([errmess_cchar[x] for x in range(100)]).decode()}
        if(len(error_message) > 1):
            print(f"c errror message {b''.join([errmess_cchar[x] for x in range(100)]).decode()}")
            exit(5)
        
        es_cstruct = c_fofem_lib.get_ES_struct()
        allcon_c = es_cstruct.all_con_components
        allemi_c = es_cstruct.all_emissions
        
    return allcon_c, allemi_c

# Consumption data headers
con_headers = [
    "time", "duff_consumed", "herb_shrub_canopy_consumed", "litter_consumed",
    "1hr_consumed", "10hr_consumed", "100hr_consumed", "1khr_consumed",
    "frac_lit_smoldering", "frac_1hr_smoldering", "frac_10smo", 
    "frac_100hr_smoldering", "frac_1khr_smoldering", "consumed_flaming",
    "flaming_duration", "consumed_smoldering", "smoldering_duration", "smoldering_fraction"
]
#    Emission data headers
emi_headers = [
    "time", "pm25_flaming", "ch4_flaming", "co_flaming", "co2_flaming", 
    "pm10_flaming", "nox_flaming", "so2_flaming", "pm25_smoldering", 
    "ch4_smoldering", "co_smoldering", "co2_smoldering", "pm10_smoldering", 
    "nox_smoldering", "so2_smoldering", "fire_intensity"
] 
    
# call the tests      
input_data_path = os.path.join(os.path.dirname(__file__), "test_fofem_fccs_inputdata.csv")
project_root = Path(__file__).resolve().parents[2]
path_dylib_fofem = os.path.join(project_root,"tests","SpatialFOFEM", "build", "libspatialfofem_debug_c.dylib")
header_paths = [os.path.join(project_root,"tests","ffi_headers", "spatial_cffi_structs.cffih"), os.path.join(project_root,"tests","ffi_headers", "spatial_cffi_funcs.cffih")]

#read cffi header files, initialize ffi object and open the cpp as a python library
ffi = FFI()

for path in header_paths:
    with open(path, 'r') as myfile:
        source = myfile.read()
        ffi.cdef(source)
       
c_fofem_lib = ffi.dlopen(path_dylib_fofem)

#read in input data
with open(input_data_path, 'r') as f:
    reader = csv.reader(f)
    next(reader)  # Skip the header
    array = list(reader)
input_data = [[value for value in row] for row in array]

all_fuelbednames = utils.get_fuelbed_names() 
#all_fuelbednames = ["003 Douglas-fir forest"] #or run test for a single fuelbed specified here, comment out this line otherwise
fuelbed_num = int(sys.argv[1])
testcase_num = int(sys.argv[2])

#fuelbed_num = 3
#testcase_num = 0

if fuelbed_num < 0 or fuelbed_num >= len(all_fuelbednames):
    print("invalid fuelbed name index")
    exit(1)
elif testcase_num < 0 or testcase_num >= len(input_data):
    print("invalid test case index")
    exit(2)
else:
    fuelbed_name = all_fuelbednames[fuelbed_num]
    allcon_c, allemi_c = run_fofem_cpp_test(ffi, c_fofem_lib, testcase_num, fuelbed_name, input_data)
    write_output_tocsv(fuelbed_name, con_headers, allcon_c, f"con_out_cpp{testcase_num}.csv")
    write_output_tocsv(fuelbed_name, emi_headers, allemi_c, f"emi_out_cpp{testcase_num}.csv")
