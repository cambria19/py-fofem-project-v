from cffi import FFI
import logging
import pytest
import csv
import pkg_resources
import math
import csv
import numpy as np

from py_fofem.run_fofem import main
from py_fofem import utils


#TODO fix testing in sequence issue
#make an FFI object
ffi = FFI()

#FFI-style headers - these files describe functions in ffi c-like format.
headers_directory = "tests/ffi_headers"
header_paths = [f"{headers_directory}/spatial_cffi_structs.cffih", f"{headers_directory}/spatial_cffi_funcs.cffih"]


for path in header_paths:
    with open(path, 'r') as myfile:
        source = myfile.read()
        ffi.cdef(source)
        
#ffi.cdef("int myfunc(int input, int *output);")
#path_dylib_fofem = "tests/fofem/build/libfofem_debug_c.dylib"
path_dylib_fofem = "tests/SpatialFOFEM/build/libspatialfofem_debug_c.dylib"
c_fofem_lib = ffi.dlopen('tests/SpatialFOFEM/build/libspatialfofem_debug_c.dylib')

#test burn_run

# fuel_moistures = [mois_1kh, mois_100h, mois_10h, mois_1h, mois_lit, mois_duff]
# fuel moistures must follow adjustemnt pattern in the c for this to work. 100h mois = 10h mois + 0.02, 1h fmois = 10h fmois - 0.02, 1h fmois = lit fmois
# when py_fofem is run on its own they can be whatever you want
fuel_moistures1 = [0.15,  0.12,  0.1,  0.08, 0.1, 0.40] 
fuel_moistures2 = [0.1,  0.12,  0.1,  0.08, 0.08, 0.10]
fuel_moistures3 = [0.4,  0.22,  0.2,  0.18, 0.18, 0.80]

#TODO fix consequtive run issue
@pytest.mark.parametrize("lat, lon, date, per_cro_brn, fuelcat, dufftype, fmois1kh, fmois100h, fmois10h, fmois1h, fmoislit, fmoisduff, tamb, windspeed",
                         [(37.4422246, -120.8096457, "2021-10-23_00:00:00", 0, "Natural",  "DuffHigh", 0.15,  0.12,  0.1,  0.08, 0.08, 0.40, 21, 0.3),  #pacificwest
                          (37.4422246, -120.8096457, "2020-08-01_00:00:00", 50, "Natural", "DuffLow", 0.15,  0.12,  0.1,  0.08, 0.08, 0.40, 15, 0), #pacificwest
                          (33.1781212, -86.8722401, "2020-08-01_00:00:00", 50, "Natural",  "PeatHigh", 0.4,  0.22,  0.2,  0.18, 0.18, 0.80, 30, 5), #southeast
                          (42.3082579, -84.9200788, "2021-10-23_00:00:00", 0, "Natural",   "DuffHigh", 0.15,  0.12,  0.1,  0.08, 0.08, 0.40, 10, 4),#northeast
                          (42.3082579, -84.9200788, "2020-08-013_00:00:00", 50, "Natural", "DuffLow", 0.1,  0.12,  0.1,  0.08, 0.08, 0.10, 18, 0.3), #northeast
                          (39.0284634, -115.0822209, "2021-10-23_00:00:00", 0, "Natural",  "DuffHigh", 0.4,  0.22,  0.2,  0.18, 0.18, 0.80, 21, 1), #interiorwest
                          (39.0284634, -115.0822209, "2020-08-01_00:00:00", 50, "Natural", "DuffLow", 0.15,  0.12,  0.1,  0.08, 0.08, 0.40, 35, 1.5), #interiorwest
                          (39.0284634, -115.0822209, "2023-04-15_00:00:00", 25, "Natural", "DuffLow", 0.4,  0.22,  0.2,  0.18, 0.18, 0.80, 21, 0.3),#interiorwest
                          (33.1781212, -86.8722401, "2023-04-15_00:00:00", 25, "Natural",  "DuffLow", 0.4,  0.22,  0.2,  0.18, 0.18, 0.80, 18, 2.1), #southeast
                                                                                             ])

def test_fofem(lat, lon, date, per_cro_brn, fuelcat, dufftype, fmois1kh, fmois100h, fmois10h, fmois1h, fmoislit, fmoisduff, tamb, windspeed):
    
    fccs_data_path = pkg_resources.resource_stream("py_fofem", "/".join(("data", "fof_fccs.csv"))).name
    all_fuelbednames = utils.get_fuelbed_names()    
    all_fuelbednames = ["003 Douglas-fir forest"] #or run test for a single fuelbed specified here, comment out this line otherwise

    timestep = 15
    which_efs = "default"
    fire_type = "wildfire" 
    for fuelbed_name in all_fuelbednames[:10]: #get rid of indexed range to run all fuelbeds, this is to save time
        logging.info(f"fuelbed = {fuelbed_name}")

        #run py_fofem
        met_data_array = utils.generate_met_data_array(windspeed, tamb)
        allcon_py, allemi_py, season, region = main(lat, lon, date, fuelbed_name, timestep, fmois1kh, fmois100h, fmois10h, fmois1h, fmoislit, fmoisduff, per_cro_brn, fuelcat, dufftype, met_data_array, which_efs, fire_type)
        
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
                    cons_cstruct.f_Duff = float(row[7])      #loads in TPA       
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
            cons_cstruct.f_CriInt =           -10.0

            #run cpp SpatialFOFEM
            c_fofem_lib.do_BRN_Init()
            c_fofem_lib.do_BCM_SetInputs(cons_cstruct, conout_cstruct)
            c_fofem_lib.do_CM_Mngr(cons_cstruct, conout_cstruct, errmess_cchar)

            logging.debug(f"c errror message {b''.join([errmess_cchar[x] for x in range(100)]).decode()}")
            es_cstruct = c_fofem_lib.get_ES_struct()
            allcon_c = es_cstruct.all_con_components  
            allemi_c = es_cstruct.all_emissions 
            

            #asserts     
            for time in range(1, 300):
                for component_index in range(1, 18):
                    if np.isnan(allcon_c[time][component_index]):
                        allcon_c[time][component_index] = 0
                    assert allcon_py[time][component_index] == pytest.approx(allcon_c[time][component_index], abs = 1e-5), f"failed at time: {time}, index: {component_index}, python = {allcon_py[time][component_index]}, c = {allcon_c[time][component_index]}, fuelbed = {fuelbed_name}"  
                
                for chem_index in range(1,14):
                    assert allemi_py[time][chem_index] == pytest.approx(allemi_c[time][chem_index], abs = 1e-3), f"failed at time: {time}, index: {chem_index}, python = {allemi_py[time][chem_index]}, c = {allemi_c[time][chem_index]}, fuelbed = {fuelbed_name}"