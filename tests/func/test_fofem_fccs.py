from cffi import FFI
import logging
import pytest
import csv
import pkg_resources
import math
import csv
import json

from py_fofem.datatypes import *
from py_fofem.run_fofem import main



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
#TODO: make sure that dylib filenames are always correct
#path_dylib_fofem = "tests/fofem/build/libfofem_debug_c.dylib"
path_dylib_fofem = "tests/SpatialFOFEM/build/libspatialfofem_debug_c.dylib"
c_fofem_lib = ffi.dlopen('tests/SpatialFOFEM/build/libspatialfofem_debug_c.dylib')

#test burn_run

fuel_moistures1 = [0.15,  0.12,  0.10,  0.079, 0.1, 0.40] #mois_1kh, mois_100h, mois_10h, mois_1h, mois_lit, mois_duff
fuel_moistures2 = [0.1,  0.1,  0.1,  0.05, 0.05, 0.10]
fuel_moistures3 = [0.4,  0.3,  0.2,  0.1, 0.1, 0.80]

@pytest.mark.parametrize("lat, lon, date, tamb, u, fuel_moistures, per_cro_brn, fuelcat, dufftype", [#(37.4422246, -120.8096457, "2021-10-23_00:00:00", 23, 0.5, fuel_moistures1, 0, "Natural", e_DuffType.DuffHigh),  #pacificwest
                                                                                           #(37.4422246, -120.8096457, "2020-08-01_00:00:00", 30, 1, fuel_moistures1, 50, "Natural", e_DuffType.DuffLow), #pacificwest
                                                                                           #(37.4422246, -120.8096457, "2023-04-15_00:00:00", 15, 2, fuel_moistures1, 25, "Piles", e_DuffType.PeatLow), #pacificwest
                                                                                           #(33.1781212, -86.8722401, "2021-10-23_00:00:00", 23, 0.5, fuel_moistures1, 0, "Natural", e_DuffType.DuffHigh),  #southeast
                                                                                           #(33.1781212, -86.8722401, "2020-08-01_00:00:00", 30, 1, fuel_moistures1, 50, "Natural", e_DuffType.PeatHigh),#southeast
                                                                                           #(33.1781212, -86.8722401, "2023-04-15_00:00:00", 15, 2, fuel_moistures1, 25, "Slash", e_DuffType.DuffLow),#southeast
                                                                                           #(42.3082579, -84.9200788, "2021-10-23_00:00:00", 23, 0.5, fuel_moistures1, 0, "Natural", e_DuffType.DuffHigh),#northeast
                                                                                           (42.3082579, -84.9200788, "2020-08-013_00:00:00", 30, 1, fuel_moistures1, 50, "Natural", e_DuffType.DuffLow),#northeast
                                                                                           #(42.3082579, -84.9200788, "2023-04-15_00:00:00", 15, 2, fuel_moistures1, 25, "Piles", e_DuffType.DuffLow),#northeast
                                                                                           #(39.0284634, -115.0822209, "2021-10-23_00:00:00", 23, 0.5, fuel_moistures1, 0, "Natural", e_DuffType.DuffHigh),#interiorwest
                                                                                           #(39.0284634, -115.0822209, "2020-08-01_00:00:00", 30, 1, fuel_moistures1, 50, "Natural", e_DuffType.DuffLow),#interiorwest
                                                                                           #(39.0284634, -115.0822209, "2023-04-15_00:00:00", 15, 2, fuel_moistures1, 25, "Slash", e_DuffType.DuffLow)#interiorwest
                                                                                             ])
   
def test_brn_run(lat, lon, date, tamb, u, fuel_moistures, per_cro_brn, fuelcat, dufftype):
    
    fccs_data_path = pkg_resources.resource_stream("py_fofem", "/".join(("data", "fof_fccs.csv"))).name
    
    errmess_cchar= ffi.new('char [100]')  
    cons_cstruct = ffi.new('d_CI *')
    conout_cstruct = ffi.new("d_CO *")
    
    with open(fccs_data_path, newline="") as fccs_csv:
        fuelload_reader = csv.reader(fccs_csv, delimiter=",")
        next(fuelload_reader)  # skip header row
        
        all_fuelbednames = []
        for row in fuelload_reader:
            all_fuelbednames.append(row[4])
        #all_fuelbednames = ["030 Turbinella oak -- alderleaf mountain mahogany shrubland"]
                
    timestep = 15
    for fuelbed_name in all_fuelbednames:
        logging.info(f"fuelbed = {fuelbed_name}")
        allcon_py, final_dict_py, season, region, gf_TotConTPA = main(lat, lon, date, fuelbed_name, timestep, fuel_moistures, tamb, u, per_cro_brn, fuelcat, dufftype)
        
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
                    cons_cstruct.f_Snd_DW6 = float(row[15])     
                    cons_cstruct.f_Snd_DW9 = 0
                    cons_cstruct.f_Snd_DW20 = float(row[16])
                    cons_cstruct.f_Rot_DW3 = float(row[17])
                    cons_cstruct.f_Rot_DW6 = float(row[18])
                    cons_cstruct.f_Rot_DW9 = 0
                    cons_cstruct.f_Rot_DW20 = float(row[19])
                    cons_cstruct.f_Herb = float(row[10])
                    cons_cstruct.f_Shrub = float(row[9])
                    cons_cstruct.cr_Region =  str(region)[9:].encode('ascii')
                    cons_cstruct.cr_Season =  str(season)[9:].encode('ascii')
                    cons_cstruct.cr_FuelCategory =  str(fuelcat).encode('ascii')
                    cons_cstruct.cr_DufMoiMet =  b'Entire'
                    cons_cstruct.cr_CoverGroup = str(covergroup).encode('ascii')
                    cons_cstruct.cr_DuffType = str(dufftype)[11:].encode('ascii')
                    break
    
            #set environmental variables
            cons_cstruct.f_MoistDW10 = fuel_moistures[2]*100
            cons_cstruct.f_MoistDW1000 = fuel_moistures[0]*100
            cons_cstruct.f_MoistDuff = fuel_moistures[5]*100
            cons_cstruct.cr_LoadFN =  b""
            cons_cstruct.cr_EmiFN =  b""
            cons_cstruct.cr_FirIntFil =  b""
            cons_cstruct.cr_BatchEqu =  b"No"

            #set sim params
            cons_cstruct.l_MAX_TIMES =        3000 
            cons_cstruct.f_INTENSITY =        50
            cons_cstruct.f_IG_TIME =          60.00
            cons_cstruct.f_WINDSPEED =        u
            cons_cstruct.f_DEPTH =            0.3
            cons_cstruct.f_AMBIENT_TEMP =     tamb   
            cons_cstruct.f_R0 =               1.83
            cons_cstruct.f_DR =               0.4
            cons_cstruct.f_TIMESTEP =         15
            cons_cstruct.f_CriInt =           15.0
            
    
            c_fofem_lib.do_BRN_Init()
            c_fofem_lib.do_BCM_SetInputs(cons_cstruct, conout_cstruct)
            c_fofem_lib.do_CM_Mngr(cons_cstruct, conout_cstruct, errmess_cchar) 

            logging.debug(f"c errror message {b''.join([errmess_cchar[x] for x in range(100)]).decode()}")
            c_gf_TotConTPA = c_fofem_lib.get_gf_TotConTPA()
            allcon_c = c_fofem_lib.get_allcon()

                 
            for time in range(1, 10):
                for fuelbed_index in range(20):
                    c_value = allcon_c[(time*20)+fuelbed_index]
                    if math.isnan(allcon_py[time][fuelbed_index]):
                        allcon_py[time][fuelbed_index] = 0
    
                    assert allcon_py[time][fuelbed_index] == pytest.approx(allcon_c[(time*20)+fuelbed_index], abs = 1e-3), f"failed at index ({fuelbed_name}, {time},{fuelbed_index}), python = {allcon_py[time][fuelbed_index]}, c = {c_value}"
                    #assert allcon_py[time][4] + allcon_py[time][5] == pytest.approx(allcon_c[(time*20)+4] + allcon_c[(time*20)+ 5], abs = 1e-2), f"failed at index ({fuelbed_name}, {time}, {4,5}), python = {allcon_py[time][4] + allcon_py[time][5]}, c = {allcon_c[(time*20)+4] + allcon_c[(time*20)+ 5]}"
                    #assert allcon_py[time][6] + allcon_py[time][7] == pytest.approx(allcon_c[(time*20)+6] + allcon_c[(time*20)+ 7], abs = 1e-2), f"failed at index ({fuelbed_name}, {time}, {6,7}), python = {allcon_py[time][6] + allcon_py[time][7]}, c = {allcon_c[(time*20)+6] + allcon_c[(time*20)+ 7]}"
                    #assert allcon_py[time][8] + allcon_py[time][9] == pytest.approx(allcon_c[(time*20)+8] + allcon_c[(time*20)+ 9], abs = 1e-2), f"failed at index ({fuelbed_name}, {time}, {8,9}), python = {allcon_py[time][8] + allcon_py[time][9]}, c = {allcon_c[(time*20)+8] + allcon_c[(time*20)+ 9]}"
                    #
                    #for fuelbed_index in range(4):
                    #    assert allcon_py[time][fuelbed_index] == pytest.approx(allcon_c[(time*20)+fuelbed_index], abs = 1e-2), f"failed at index ({fuelbed_name}, {time},{fuelbed_index}), python = {allcon_py[time][fuelbed_index]}, c = {c_value}"y



                
        

    

          