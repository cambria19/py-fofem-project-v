from cffi import FFI
import logging
import pytest
import csv
import csv
import numpy as np
import os

from py_fofem.run_fofem import main
from py_fofem import utils

def run_fccs_test_cases():
    input_data_path = os.path.join(os.path.dirname(__file__), "tests/func/", "test_fofem_fccs_inputdata.csv")

    input_data = utils.csv_to_array(input_data_path)
    all_fuelbednames = utils.get_fuelbed_names() 
    #all_fuelbednames = ["003 Douglas-fir forest"] #or run test for a single fuelbed specified here, comment out this line otherwise

    for fuelbed_name in all_fuelbednames:
        for test_case in input_data:
            case_num = test_case[0]
            lat = test_case[1]
            lon = test_case[2]
            date = test_case[3]
            per_cro_brn = test_case[4]
            fuelcat = test_case[5]
            dufftype = test_case[6]
            fmois1kh = test_case[7]
            fmois100h = test_case[8]
            fmois10h = test_case[9]
            fmois1h = test_case[10]
            fmoislit = test_case[11]
            fmoisduff = test_case[12]
            tamb = test_case[13]
            windspeed = test_case[14]
            timestep = 15
            cri_int = -10
            which_efs = "default"
            fire_type = "wildfire"
            
            con_outfile_name = ""
            emi_outfile_name = ""
            
            allcon_py, allemi_py, season, region = run_pyfofem_tests(lat, lon, date, fuelbed_name, timestep, fmois1kh, fmois100h, fmois10h, fmois1h, fmoislit, fmoisduff, per_cro_brn, fuelcat, dufftype, windspeed, tamb, which_efs, fire_type)
            
            run_fofem_cpp_tests(fuelbed_name, region, season, per_cro_brn, fuelcat, dufftype, fmois1kh, fmois10h, fmoisduff, tamb, windspeed, cri_int, con_outfile_name, emi_outfile_name)

def run_pyfofem_tests(lat, lon, date, fuelbed_name, timestep, fmois1kh, fmois100h, fmois10h, fmois1h, fmoislit, fmoisduff, per_cro_brn, fuelcat, dufftype, windspeed, tamb, which_efs, fire_type):
    #run py_fofem
    met_data_array = utils.generate_met_data_array(windspeed, tamb)
    allcon_py, allemi_py, season, region = main(lat, lon, date, fuelbed_name, timestep, fmois1kh, fmois100h, fmois10h, fmois1h, fmoislit, fmoisduff, per_cro_brn, fuelcat, dufftype, met_data_array, which_efs, fire_type)
    return allcon_py, allemi_py, season, region
    
    
def run_fofem_cpp_tests(fuelbed_name, region, season, per_cro_brn, fuelcat, dufftype, fmois1kh, fmois10h, fmoisduff, tamb, windspeed, cri_int, con_outfile_name, emi_outfile_name):
    fccs_data_path =  os.path.join(os.path.dirname(__file__), "src/py_fofem/data", "fof_fccs.csv")
    path_dylib_fofem = os.path.join(os.path.dirname(__file__), "tests/SpatialFOFEM/build/", "libspatialfofem_debug_c.dylib")
    header_paths = [os.path.join(os.path.dirname(__file__), "tests/ffi_headers", "spatial_cffi_structs.cffih"), os.path.join(os.path.dirname(__file__), "tests/ffi_headers", "spatial_cffi_funcs.cffih")] #FFI-style headers - these files describe functions in ffi c-like format.

    #read cffi header files, initialize ffi object and open the cpp as a python library
    for path in header_paths:
        with open(path, 'r') as myfile:
            source = myfile.read()
            ffi.cdef(source)
           
    ffi = FFI()
    c_fofem_lib = ffi.dlopen(path_dylib_fofem)


    #set up to run cpp SpatialFOFEM
    with open(fccs_data_path, newline="") as fccs_csv:
        fuelload_reader = csv.reader(fccs_csv, delimiter=",")
        next(fuelload_reader)  # skip header row
        
        for i, row in enumerate(fuelload_reader):
            if row[4] == fuelbed_name:
                logging.debug(f'setting c loads: {i}, {row[4]}')
                errmess_cchar= ffi.new('char [100]')
                cons_cstruct = ffi.new('d_CI *')
                conout_cstruct = ffi.new("d_CO *")
                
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
                cons_cstruct.cr_Region =  str(region)[9:].encode('ascii')
                cons_cstruct.cr_Season =  str(season)[9:].encode('ascii')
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
        #logging.debug(f"c errror message {b''.join([errmess_cchar[x] for x in range(100)]).decode()}")
        
        es_cstruct = c_fofem_lib.get_ES_struct()
        allcon_c = es_cstruct.all_con_components  
        allemi_c = es_cstruct.all_emissions 
        
        emi_out_path = os.path.join(os.path.dirname(__file__), "tests/func/cpp_outfiles", emi_outfile_name)
        con_out_path = os.path.join(os.path.dirname(__file__), "tests/func/cpp_outfiles", con_outfile_name)
        
        con_headers = ["time", "duff_consumed", "herb_shrub_canopy_consumed", "litter_consumed", "1hr_consumed", "10hr_consumed", "100hr_consumed", "1khr_consumed", "frac_lit_smoldering", "frac_1hr_smoldering", "frac_10smo", "frac_100hr_smoldering", "frac_1khr_smoldering", "consumed_flaming", "flaming_duration", "consumed_smoldering", "smoldering_duration", "smoldering_fraction"]
        with open(con_out_path, 'w') as f:
            writer = csv.writer(f)
            writer.writerow(con_headers)  # Write headers
            writer.writerows(allcon_c)
        
        emi_headers = ["time", "pm25_flaming", "ch4_flaming", "co_flaming", "co2_flaming", "pm10_flaming", "nox_flaming", "so2_flaming" "pm25_smoldering", "ch4_smoldering", "co_smoldering", "co2_smoldering", "pm10_smoldering", "nox_smoldering", "so2_smoldering", "fire_intensity"]
        with open(emi_out_path, 'w') as f:
            writer = csv.writer(f)
            writer.writerow(emi_headers)  # Write headers
            writer.writerows(allemi_c)
        
        