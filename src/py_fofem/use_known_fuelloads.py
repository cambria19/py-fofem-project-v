from py_fofem.datatypes import FuelloadInput
from py_fofem import utils

# In the case that you have fuelload observations for the fire you are modelling with FOFEM, you can use those loads as inputs with this script. FCCS fuelbeds are still used to determine what portions of the fuelload is distributed to each fuel component. 

      
def get_new_loads(fuelbed_name, load_ob):
    load_ob_understory = load_ob[0]
    load_ob_can = load_ob[1]
    fuelbed_array = utils.fccs_csv_to_array()
    fccs_fuelbed_adj = {}
    #calculate what fraction of the total fuel load each fuel component contributes based on the FCCS fuelbed
    #calculate new fuel loads based on total fuel load observation
    #load ob is the observed total fuelload, load_ob_can is the canopy fuelload
    for i in range(len(fuelbed_array)):
        if fuelbed_name == fuelbed_array[i][4]:
            understory_fccs_load = sum(float(fuelbed_array[i][j]) for j in [6, 7, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19])
            can_fccs_load = sum(float(fuelbed_array[i][j]) for j in [20, 21])

            fccs_fuelbed_adj["fuelbed_name"] = fuelbed_array[i][4]
            fccs_fuelbed_adj["duff_depth"] = float(fuelbed_array[i][8])
            fccs_fuelbed_adj["covergroup"] = fuelbed_array[i][22]

            if understory_fccs_load > 0:
                fccs_fuelbed_adj["litter"] = (float(fuelbed_array[i][6]) / understory_fccs_load) * load_ob_understory  
                fccs_fuelbed_adj["duff"] = (float(fuelbed_array[i][7]) / understory_fccs_load) * load_ob_understory  
                fccs_fuelbed_adj["shrub"] = (float(fuelbed_array[i][9]) / understory_fccs_load) * load_ob_understory  
                fccs_fuelbed_adj["herb"] = (float(fuelbed_array[i][10]) / understory_fccs_load) * load_ob_understory 
                fccs_fuelbed_adj["dw1h"] = (float(fuelbed_array[i][11]) / understory_fccs_load) * load_ob_understory 
                fccs_fuelbed_adj["dw10h"] = (float(fuelbed_array[i][12]) / understory_fccs_load) * load_ob_understory 
                fccs_fuelbed_adj["dw100h"] = (float(fuelbed_array[i][13]) / understory_fccs_load) * load_ob_understory 
                fccs_fuelbed_adj["dw1khsound_3_9"] = (float(fuelbed_array[i][14]) / understory_fccs_load) * load_ob_understory 
                fccs_fuelbed_adj["dw1khsound_9_20"] = (float(fuelbed_array[i][15]) / understory_fccs_load) * load_ob_understory 
                fccs_fuelbed_adj["dw1khsound_20"] = (float(fuelbed_array[i][16]) / understory_fccs_load) * load_ob_understory 
                fccs_fuelbed_adj["dw1khrot_3_9"] = (float(fuelbed_array[i][17]) / understory_fccs_load) * load_ob_understory 
                fccs_fuelbed_adj["dw1khrot_9_20"] = (float(fuelbed_array[i][18]) / understory_fccs_load) * load_ob_understory 
                fccs_fuelbed_adj["dw1khrot_20"] = (float(fuelbed_array[i][19]) / understory_fccs_load) * load_ob_understory 
            else: 
                fccs_fuelbed_adj["litter"] = float(fuelbed_array[i][6])   
                fccs_fuelbed_adj["duff"] = float(fuelbed_array[i][7])   
                fccs_fuelbed_adj["shrub"] = float(fuelbed_array[i][9])   
                fccs_fuelbed_adj["herb"] = float(fuelbed_array[i][10])  
                fccs_fuelbed_adj["dw1h"] = float(fuelbed_array[i][11])  
                fccs_fuelbed_adj["dw10h"] = float(fuelbed_array[i][12])  
                fccs_fuelbed_adj["dw100h"] = float(fuelbed_array[i][13])  
                fccs_fuelbed_adj["dw1khsound_3_9"] = float(fuelbed_array[i][14])  
                fccs_fuelbed_adj["dw1khsound_9_20"] = float(fuelbed_array[i][15])  
                fccs_fuelbed_adj["dw1khsound_20"] = float(fuelbed_array[i][16]) 
                fccs_fuelbed_adj["dw1khrot_3_9"] = float(fuelbed_array[i][17])  
                fccs_fuelbed_adj["dw1khrot_9_20"] = float(fuelbed_array[i][18])  
                fccs_fuelbed_adj["dw1khrot_20"] = float(fuelbed_array[i][19])   
            if can_fccs_load > 0:
                fccs_fuelbed_adj["foli"] = (float(fuelbed_array[i][20])  / can_fccs_load) * load_ob_can 
                fccs_fuelbed_adj["branch"] = (float(fuelbed_array[i][21]) / can_fccs_load) * load_ob_can  
            else: 
                fccs_fuelbed_adj["foli"] = float(fuelbed_array[i][20])  
                fccs_fuelbed_adj["branch"] = float(fuelbed_array[i][21])   
            break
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
    print(fccs_fuelbed_adj.get("fuelbed_name"))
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

def use_known_fuelloads(flinput, fuelbed_name, load_ob):
    fccs_fuelbed_adj = get_new_loads(fuelbed_name, load_ob)
    row_to_flinput_scaled(flinput, fccs_fuelbed_adj)

    
        
    
    
            
            
