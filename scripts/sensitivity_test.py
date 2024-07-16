'''
import pkg_resources
import logging
import csv
import matplotlib.pyplot as plt
from py_fofem.run_fofem import main 
from py_fofem.datatypes import e_DuffType, e_FuelCat
import numpy as np
fccs_data_path = pkg_resources.resource_stream("py_fofem", "/".join(("data", "fof_fccs.csv"))).name
    

with open(fccs_data_path, newline="") as fccs_csv:
    fuelload_reader = csv.reader(fccs_csv, delimiter=",")
    next(fuelload_reader)  # skip header row
    
    p_fuelbednames = []
    for row in fuelload_reader:
        #if row[0] == "P":
            p_fuelbednames.append(row[4])
            
fuel_moistures = [0.15,  0.12,  0.10,  0.079, 0.1, 0.40]
            
timestep_list = [15, 10, 5, 1]
fig, ax = plt.subplots(figsize = (14, 10))
for timestep in timestep_list:
    for fuelbed_name in p_fuelbednames:
        allcon_py, season, region, gf_TotConTPA = main(37.40786, -121.59111, "2020-08-01_00:00:00", fuelbed_name, timestep, fuel_moistures, 21, 0.3, 0, e_FuelCat.Natural, e_DuffType.DuffLow)
        last_con = 1500 
        large_sum = np.sum([allcon_py[:last_con, 5], allcon_py[:last_con, 6], allcon_py[:last_con, 7], allcon_py[:last_con, 8], allcon_py[:last_con, 9], allcon_py[:last_con, 10]], axis = 0)
        print(large_sum)
        small_sum =  np.sum([allcon_py[:last_con, 0], allcon_py[:last_con, 1], allcon_py[:last_con, 2], allcon_py[:last_con, 3], allcon_py[:last_con, 4]], axis = 0)
        
    num_fuelbeds = len(p_fuelbednames)
    large_mean = large_sum/num_fuelbeds
    small_mean = small_sum/num_fuelbeds
    large_norm =  large_mean/np.max(large_sum)*100
    small_norm = small_mean/np.max(small_sum)*100
        
    timesteps = np.arange(last_con) * timestep / (60*60)
    plt.plot(timesteps, large_norm, label = f"1k hour Fuels, timestep = {timestep}")
    plt.plot(timesteps, small_norm, label = f"Fuels smaller than 1k hour, timestep = {timestep}")

# Add labels and legend
plt.xlabel('Time (hour)', fontsize=18)
plt.ylabel('Fraction of Fuelload Availible for Consumption', fontsize=18)
plt.title("Mean Normalized Consumption of Fuels in the Pacific West", fontsize=20)
plt.legend(fontsize=12)
plt.show()
'''