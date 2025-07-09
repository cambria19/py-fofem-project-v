# run py_fofem and print the setup and results for easy comparison with the fortran version
import pytest
import logging
import csv
import os
from pathlib import Path
from py_fofem.run_fofem import main, load_fuel_data, set_env_var, build_fuelbed, save_inital_load
from py_fofem.herb_shrub_foliage import hsf_manager
from py_fofem.burnup import run_burnup
from py_fofem import utils
from py_fofem.datatypes import e_Season, e_DuffType, e_Region, e_FuelCat, e_Covergroup, ComponentInteraction, ConOutput, Consumption, EmiOutput, Emission, EmissionFactor, PointDynamic, FuelloadInput, SigmaVals

logging.basicConfig(level=logging.DEBUG)

project_root = Path(__file__).resolve().parents[2]
fccs_fuelbeds_path =  os.path.join(project_root, "src","py_fofem","data", "fof_fccs.csv")
fortran_results_path = os.path.join(project_root, "fofem_python", "scripts", "fortran_tests.csv")

# Read in fortran results

fortran_output = []
with open(fortran_results_path, mode='r') as file:
    csv_reader = csv.reader(file)
    next(csv_reader)  # Skip header line
    for row in csv_reader:
        fortran_output.append(row)

# FCCS fuelbed in wrf in the row number in the table file, need to convert to the actual fccsid
wrf_fccs_id_dict = {
    2    : 2,   
    3    : 3,  
    33   : 34,
    42   : 44,
    59   : 62,
    62   : 66,
    64   : 69,
    116  : 138,
    119  : 143, 
    134  : 168, 
    143  : 182 
}

#make dictionary of fofem fuelbed names and fofem fuelbed numbers (universal)
num_name_dict = utils.make_fuelbed_num_nume_dict()

def assert_approx_equal(name, py_val, fortran_val, tol):
    diff = abs(py_val - fortran_val)
    if py_val == pytest.approx(fortran_val, tol):
        print(f"{name} passed: Python = {py_val}, Fortran = {fortran_val}, Difference = {diff} (within {tol} tolerance)")
    else:
        print(f"Assertion failed for {name}:")
        print(f"Python value  = {py_val}")
        print(f"Fortran value = {fortran_val}")
        print(f"Difference    = {diff} (tolerance {tol})")
        raise AssertionError(f"{name} failed: {py_val} ≠ {fortran_val} (difference {diff})")



# set up to run fofem

interactions = ComponentInteraction()
env_var = PointDynamic()
flinput = FuelloadInput()
con_out = ConOutput()
con_per_dt = Consumption()
sigma_vals = SigmaVals()
emi = Emission()
ef = EmissionFactor()
emi_out = EmiOutput()

env_var.ti = 15 * 60
timestep = 15 * 60
which_efs = "default"
fire_type = "wildfire" 

# Process fortan outputs into py_fofem inputs:
region_index = float(fortran_output[0][11])
if region_index == 1:  
    region = "PacificWest"
    lat = 37.4422246
    lon = -120.8096457
elif region_index == 2: 
    region = "InteriorWest"
    lat = 39.028463409
    lon = -115.08222
elif region_index == 3:
    region = "NorthEast"
    lat = 42.3082579
    lon = -84.9200788
elif region_index == 4:              
    region = "SouthEast"
    lat = 33.1781212
    lon = -86.8722401
else:
    print("region error")

season_index = float(fortran_output[0][12])
if season_index == 1:  
    season = "Winter"
    date = f"2024-01-06_00:00:00"
elif season_index == 2: 
    season = "Spring"
    date = "2023-04-15_00:00:00"  
elif season_index == 3: 
    season = "Summer"
    date = "2023-08-15_00:00:00"
elif season_index == 4:
    season = "Fall"                    
    date = "2023-10-15_00:00:00"
else:
    print("season error")

dufftype_index = float(fortran_output[0][13])
if dufftype_index == 1:
    dufftype =  "DuffLow" 
elif dufftype_index == 2:
    dufftype =  "DuffHigh" 
elif dufftype_index == 3:
    dufftype =  "PeatLow" 
elif dufftype_index == 4:
    dufftype =  "PeatHigh" 
else:
    print("dufftype error")

# S,,,,168 Gallberry -- fetterbush shrubland,x,1.55,412,40,6.15,0.1,0,0,0,0,0,0,0,0,0,0.06,0.02,PC,1,8,7

fccs_id = wrf_fccs_id_dict[float(fortran_output[0][1])] # FCCS id in wrf in the row number in the table file, need to convert to the actual fccsid
fuelbed_name = num_name_dict.get(float(fccs_id))
fuelcat = "Natural"
time = float(fortran_output[0][0])
fmois1kh = float(fortran_output[0][2])
fmois100h = float(fortran_output[0][3])
fmois10h = float(fortran_output[0][4])
fmois1h = float(fortran_output[0][5])
fmoislit = float(fortran_output[0][6])
fmoisduff = float(fortran_output[0][7])
tamb = float(fortran_output[0][8]) - 273
windspeed = float(fortran_output[0][9])
per_cro_brn = float(fortran_output[0][10])

fuel_moistures = [fmois1kh, fmois100h, fmois10h, fmois1h, fmoislit, fmoisduff]
dufftype_enum = e_DuffType(dufftype)   
fuelcat_enum = e_FuelCat(fuelcat)

# run fofem
load_fuel_data(lat, lon, date, fuelcat_enum, dufftype, fuelbed_name, flinput, False)
set_env_var(env_var, fuel_moistures, tamb, windspeed, per_cro_brn) 
metdat_array = utils.generate_met_data_array(windspeed, tamb)
save_inital_load(con_out, flinput)
hsf_manager(flinput, con_out, env_var)
all_fuels = build_fuelbed(flinput, sigma_vals, env_var)
run_burnup(all_fuels, timestep, metdat_array, flinput, con_out, con_per_dt, env_var, interactions, dufftype, emi, ef, emi_out, which_efs, fire_type)

for time_index, timestep_data in enumerate(fortran_output):
    print(f"time = {float(timestep_data[0])}")
    fortran_litter_con = float(timestep_data[14])
    fortran_dw1_con = float(timestep_data[15])
    fortran_dw10_con = float(timestep_data[16])
    fortran_dw100_con = float(timestep_data[17])
    fortran_dw1k_con = sum(float(x) for x in timestep_data[18:24])
    fortran_hsfb = float(timestep_data[24]) + float(timestep_data[26])
    fortran_duff_con = float(timestep_data[25])

    assert_approx_equal("duff_con", con_per_dt.all_con_components[time_index][1], fortran_duff_con, 1e-3)
    assert_approx_equal("herb_shrub_con", con_per_dt.all_con_components[time_index][2], fortran_hsfb, 1e-3)
    assert_approx_equal("lit_con", con_per_dt.all_con_components[time_index][3], fortran_litter_con, 1e-3)
    assert_approx_equal("dw1_con", con_per_dt.all_con_components[time_index][4], fortran_dw1_con, 1e-3)
    assert_approx_equal("dw10_con", con_per_dt.all_con_components[time_index][5], fortran_dw10_con, 1e-3)
    assert_approx_equal("dw100_con", con_per_dt.all_con_components[time_index][6], fortran_dw100_con, 1e-3)
    assert_approx_equal("dw1k_con", con_per_dt.all_con_components[time_index][7], fortran_dw1k_con, 1e-3)
                

    #met_data_array = utils.generate_met_data_array(windspeed, tamb)
    #allcon_py, allemi_py, season, region, sim_length_seconds = main(lat, lon, date, fuelbed_name, timestep, fmois1kh, fmois100h, fmois10h, fmois1h, fmoislit, fmoisduff, per_cro_brn, fuelcat, dufftype, met_data_array, which_efs, fire_type, False)