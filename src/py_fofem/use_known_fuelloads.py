import os
from pathlib import Path
import csv
from py_fofem.datatypes import FuelloadInput, e_Region, e_Covergroup
from py_fofem import utils

# In the case that you have fuelload observations for the fire you are modelling with FOFEM, you can use those loads as inputs with this script. FCCS fuelbeds are still used to determine what portions of the fuelload is distributed to each fuel component. 

      
def get_new_loads(fuelbed_name, load_ob):
    fuelbed_array = utils.fccs_csv_to_array()
    fccs_fuelbed_adj = {}
    #calculate what fraction of the total fuel load each fuel component contributes based on the FCCS fuelbed
    #calculate new fuel loads based on total fuel load observation
    #load ob is the observed total fuelload
    for i in range(len(fuelbed_array)):
        if fuelbed_name == fuelbed_array[4]:
            total_fccs_load = sum(fuelbed_array[j][i] for j in [6, 7, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21])
            fccs_fuelbed_adj["fuelbed_name"] = fuelbed_array[4][i]
            fccs_fuelbed_adj["litter"] = (fuelbed_array[6][i] / total_fccs_load) * load_ob  
            fccs_fuelbed_adj["duff"] = (fuelbed_array[7][i] / total_fccs_load) * load_ob  
            fccs_fuelbed_adj["duff_depth"] = fuelbed_array[8][i]
            fccs_fuelbed_adj["shrub"] = (fuelbed_array[9][i] / total_fccs_load) * load_ob  
            fccs_fuelbed_adj["herb"] = (fuelbed_array[10][i] / total_fccs_load) * load_ob 
            fccs_fuelbed_adj["dw1h"] = (fuelbed_array[11][i] / total_fccs_load) * load_ob 
            fccs_fuelbed_adj["dw10h"] = (fuelbed_array[12][i] / total_fccs_load) * load_ob 
            fccs_fuelbed_adj["dw100h"] = (fuelbed_array[13][i] / total_fccs_load) * load_ob 
            fccs_fuelbed_adj["dw1khsound_3_9"] = (fuelbed_array[14][i] / total_fccs_load) * load_ob 
            fccs_fuelbed_adj["dw1khsound_9_20"] = (fuelbed_array[15][i] / total_fccs_load) * load_ob 
            fccs_fuelbed_adj["dw1khsound_20"] = (fuelbed_array[16][i] / total_fccs_load) * load_ob 
            fccs_fuelbed_adj["dw1khrot_3_9"] = (fuelbed_array[17][i] / total_fccs_load) * load_ob 
            fccs_fuelbed_adj["dw1khrot_9_20"] = (fuelbed_array[18][i] / total_fccs_load) * load_ob 
            fccs_fuelbed_adj["dw1khrot_20"] = (fuelbed_array[19][i] / total_fccs_load) * load_ob 
            fccs_fuelbed_adj["foli"] = (fuelbed_array[20][i] / total_fccs_load) * load_ob 
            fccs_fuelbed_adj["branch"] = (fuelbed_array[21][i] / total_fccs_load) * load_ob 
            fccs_fuelbed_adj["covergroup"] = fuelbed_array[22][i]    
    return fccs_fuelbed_adj

def row_to_flinput_scaled(input:FuelloadInput, fccs_fuelbed_adj:dict) -> FuelloadInput:
    """
    Convert a row of data to a FuelloadInput object.
    
    Map initial fuel loads for all strata based on the observed total consumption divided among the fuel components based on fccs fractions. Duff and all down woody fuels are converted to kg m-2, the rest remain in ton ac-1 for now.
    Parameters
    
    ----------
    input : FuelloadInput
        A FuelloadInput object to populate with data.
    fccs_fuelbed_adj : dict
        A dictionary containing the fccs fuelbed information scaled so that the total load matches observed load. 

    Returns
    -------
    FuelloadInput
        A FuelloadInput object with the data from the row in fccs csv file.
    """
    input.set_fuelbed_id(fccs_fuelbed_adj.get("fuelbed_name"))
    input.set_litter(utils.tpa_to_kisq(fccs_fuelbed_adj.get("litter")))
    input.set_dw1(utils.tpa_to_kisq(fccs_fuelbed_adj.get("dw1h")))
    input.set_dw10(utils.tpa_to_kisq(fccs_fuelbed_adj.get("dw10h")))
    input.set_dw100(utils.tpa_to_kisq(fccs_fuelbed_adj.get("dw100h")))
    input.set_dw3_9_sound(utils.tpa_to_kisq(fccs_fuelbed_adj.get("dw1khsound_3_9")))
    input.set_dw3_9_rot(utils.tpa_to_kisq(fccs_fuelbed_adj.get("dw1khrot_3_9")))
    input.set_dw9_20_sound(utils.tpa_to_kisq(fccs_fuelbed_adj.get("dw1khsound_9_20")))
    input.set_dw9_20_rot(utils.tpa_to_kisq(fccs_fuelbed_adj.get("dw1khrot_9_20")))
    input.set_dw20_sound(utils.tpa_to_kisq(fccs_fuelbed_adj.get("dw1khsound_20")))
    input.set_dw20_rot(utils.tpa_to_kisq(fccs_fuelbed_adj.get("dw1khrot_20")))
    input.set_crofol(fccs_fuelbed_adj.get("foli"))
    input.set_crobra(fccs_fuelbed_adj.get("branch"))
    input.set_herb(fccs_fuelbed_adj.get("herb"))
    input.set_shrub(fccs_fuelbed_adj.get("duff"))
    input.set_duff(utils.tpa_to_kisq(fccs_fuelbed_adj.get("duff")))
    input.set_duffdepth(fccs_fuelbed_adj.get("duff_depth"))
    input.set_covergroup(fccs_fuelbed_adj.get("covergroup"))
    return input

def use_known_fuelloads(flinput):
    fccs_csv_to_array(fccs_fuelbeds_path)
    fccs_fuelbed_adj = get_new_loads
    row_to_flinput_scaled(flinput, fccs_fuelbed_adj)

    
        
    
    
            
            
