import csv
import py_fofem.herb_shrub_foliage as hf
import logging
import os
import py_fofem.burnup as brn
import py_fofem.utils as utils
import numpy as np
from py_fofem.__init__ import ureg, Q_
from py_fofem.datatypes import FuelloadInput, EmissionFactor, GlobalStatic, ConOutput, PointDynamic, e_Region, e_Covergroup, Consumption, ComponentInteraction, FuelComponent, SigmaVals, e_DuffType, e_FuelCat, Emission, EmiOutput
from py_fofem.use_known_fuelloads import use_known_fuelloads


def row_to_emifactor(row: list) -> EmissionFactor:
    """
    Convert a row of data to an EmissionFactor object.

    Parameters
    ----------
    row : list
        A list of data values.

    Returns
    -------
    EmissionFactor
        An EmissionFactor object with the data from the row.
    """
    factor = EmissionFactor()
    factor.set_d_flame_ef(row[-3])
    factor.set_d_duff_ef(row[-2])
    factor.set_d_smolder1k_ef(row[-1])


def row_to_flinput(input:FuelloadInput, row: list) -> FuelloadInput:
    """
    Convert a row of data to a FuelloadInput object.
    
    Map initial fuel loads for all strata in the fccs fuelbed from the csv file to the FuelloadInput class. Duff and all down woody fuels are converted to kg m-2, the rest remain in ton ac-1 for now.
    Parameters
    
    ----------
    input : FuelloadInput
        A FuelloadInput object to populate with data.
    row : list
        A list of fuel loadings for each fccs fuelbed component

    Returns
    -------
    FuelloadInput
        A FuelloadInput object with the data from the row in fccs csv file.
    """
    input.set_fuelbed_id(row[4])
    input.set_litter(utils.tpa_to_kisq(float(row[6])))
    input.set_dw1(utils.tpa_to_kisq(float(row[11])))
    input.set_dw10(utils.tpa_to_kisq(float(row[12])))
    input.set_dw100(utils.tpa_to_kisq(float(row[13])))
    input.set_dw3_9_sound(utils.tpa_to_kisq(float(row[14])))
    input.set_dw3_9_rot(utils.tpa_to_kisq(float(row[17])))
    input.set_dw9_20_sound(utils.tpa_to_kisq(float(row[15])))
    input.set_dw9_20_rot(utils.tpa_to_kisq(float(row[18])))
    input.set_dw20_sound(utils.tpa_to_kisq(float(row[16])))
    input.set_dw20_rot(utils.tpa_to_kisq(float(row[19])))
    input.set_crofol(float(row[20]))
    input.set_crobra(float(row[21]))
    input.set_herb(float(row[10]))
    input.set_shrub(float(row[9]))
    input.set_duff(utils.tpa_to_kisq(float(row[7])))
    input.set_duffdepth(float(row[8]))
    input.set_covergroup(row[22])
    return input


def load_fuel_data(lat:float, lon:float, date_time:str, fuelcat:e_FuelCat, dufftype:e_DuffType, fuelbed_name:str, flinput:FuelloadInput, load_ob):
    """
    Load fuel data from a CSV file and populate a FuelloadInput object.

    Parameters
    ----------
    lat : float
        The latitude of the location.
    lon : float
        The longitude of the location.
    date_time : datetime
        The date and time.
    fuelcat : enum
        The fuel category.
    dufftype : enum
        The duff type.
    fuelbed_name : str
        The name of the fuel bed.
    flinput : FuelloadInput
        A FuelloadInput object to populate with data.

    Returns
    -------
    None
    """
    
    fccs_data_path =  os.path.join(os.path.dirname(__file__), "data", "fof_fccs.csv")
    # Populate all fields in the flinput, type FuelloadInput. Region determined by lat lon, season by date, fuelcat and duff type by user. All loads come from the fccs csv file. 
    flinput.set_region(lat,lon) # set region
    flinput.set_season(date_time) # set season
    flinput.fuelcat = fuelcat 
    flinput.dufftype = dufftype
    
    if load_ob == False: # normal fofem run
        fccs_data_path =  os.path.join(os.path.dirname(__file__), "data", "fof_fccs.csv")
        with open(fccs_data_path, newline="") as fccs_csv: # open csv file with fccs fuelbed data
            fuelload_reader = csv.reader(fccs_csv, delimiter=",")
            next(fuelload_reader)  # skip header row

            for i, row in enumerate(fuelload_reader):
                if row[4] == fuelbed_name: # check if this is the desired fuelbed
                    logging.info(f'{row[4]}')
                    row_to_flinput(flinput, row) # populate fuel loads
                    break
    else: use_known_fuelloads(flinput, fuelbed_name, load_ob)
    

            
def set_env_var(env_var:PointDynamic, fuel_moistures:list, ambient_temp:float, windspeed:float, percent_crown_burn:float):
    """
    Set environmental variables for a PointDynamic object.

    Parameters
    ----------
    env_var : PointDynamic
        The PointDynamic object to set environmental variables for.
    fuel_moistures : list
        A list of fuel moisture values.
    ambient_temp : float
        The ambient temperature.
    windspeed : float
        The wind speed.
    percent_crown_burn : float
        The percent of the crown that has burned.

    Returns
    -------
    None
    """ 
    env_var.set_fmois_dw1k(fuel_moistures[0])
    env_var.set_fmois_dw100(fuel_moistures[1])
    env_var.set_fmois_dw10(fuel_moistures[2])
    env_var.set_fmois_dw1(fuel_moistures[3])
    env_var.set_fmois_lit(fuel_moistures[4])
    env_var.set_fmois_duff(fuel_moistures[5])
    env_var.set_tamb(ambient_temp + 273) #TODO confirm what is ambient temp
    env_var.set_u(windspeed) #TODO confirm what is wind speed, height, direction
    env_var.set_percent_crownburn(percent_crown_burn)
    
def save_inital_load(con_out:ConOutput, fuelload:FuelloadInput):
    """
    Save initial loads for each fuel component.

    Parameters
    ----------
    con_out : ConOutput
        The ConOutput object to save initial loads to.
    fuelload : FuelloadInput
        The FuelloadInput object to get initial loads from.

    Returns
    -------
    None
    """
    con_out.lit_pre = fuelload.litter 
    con_out.dw1_pre = fuelload.dw1
    con_out.dw10_pre = fuelload.dw10
    con_out.dw100_pre = fuelload.dw100
    con_out.dw1k_pre = fuelload.dw20_rot +  fuelload.dw9_20_rot + fuelload.dw3_9_rot + fuelload.dw20_sound +  fuelload.dw9_20_sound + fuelload.dw3_9_sound 
    con_out.duff_pre = fuelload.duff
    con_out.herb_pre = fuelload.herb
    con_out.shrub_pre = fuelload.shrub
    con_out.foliage_pre = fuelload.crown_foliage
    con_out.branch_pre = fuelload.crown_branch
    con_out.canopy_pre = fuelload.crown_foliage + fuelload.crown_branch
    
def adjust_fmois_rot(fmois):
    """
    Adjust fuel moisture of rotten 1k hour fuels to differentiate from sound 1k hour fuels.

    Parameters
    ----------
    fmois : float
        The fuel moisture value.

    Returns
    -------
    float
        The adjusted fuel moisture value.
    """  
    fmois_adj = fmois * 2.5             
    if ( fmois_adj > 3):
     fmois_adj = 3                          
    return fmois_adj

def handle_litter_cases(load:float, covergroup:e_Covergroup, region:e_Region, fmoisdw10):
    """
    Handle special cases where litter loads are modified.

    Parameters
    ----------
    load : float
        The load value.
    covergroup : e_Covergroup
        The covergroup of the fuel, enum.
    region : e_Region
        The region of the fuel, enum
    fuel_moistures : list
        A list of fuel moisture values.

    Returns
    -------
    float
        The adjusted load value.
    """
    if covergroup == e_Covergroup.PinFlaWoo:
        load_tonha = load * 10 # kg m-2 to ton ha-1
        adjusted_load = (0.2871 + (0.914 * np.sqrt(load_tonha)) - (0.0101 * fmoisdw10 * 100))**2
        new_load = min(adjusted_load, load_tonha) / 10 #back to kg m-2

    elif region == e_Region.SouthEast:
        new_load = load * 0.8
    else:
        new_load = load
    return new_load 

    
def build_fuelbed(flinput:FuelloadInput, sigma_vals:SigmaVals, env_var:PointDynamic):
   
    """
    Create a list of all fuel components for burnup, type FuelComponent, where each one contains the component's load (kg m-2), moisture, surface area to volume ratio (sigma), temperature of ignition, and oveen dry density. By making the list this way the components are pre sorted by increasing size (decreasing sigma), moisture and density.

    Parameters
    ----------
    flinput : FuelloadInput
        The FuelloadInput object to build the fuel bed from.
    fuel_moistures : list
        The fuel moisture values of the fuel components.
    sigma_vals : SigmaVals
        The surface area to volume ratios of the fuel components.

    Returns
    -------
    List:
        List of fuel components where each one is type FuelComponent and has properties (wdry, fmois, sigma, tpig, dendry). 
    """
    all_fuels = []
    flinput.litter = handle_litter_cases(flinput.litter, flinput.covergroup, flinput.region, env_var.fmois_dw10)
    if(flinput.litter):
        component = FuelComponent()
        component.wdry = flinput.litter
        component.fmois = env_var.fmois_lit
        component.sigma = sigma_vals.sigma_lit
        component.tpig = GlobalStatic.snd_ignition_temp
        component.dendry = GlobalStatic.sound_density
        all_fuels.append(component)        
    if(flinput.dw1):
        component = FuelComponent()
        component.wdry = flinput.dw1
        component.fmois = env_var.fmois_dw1
        component.sigma = sigma_vals.sigma_dw1
        component.tpig = GlobalStatic.snd_ignition_temp
        component.dendry = GlobalStatic.sound_density
        all_fuels.append(component)
    if(flinput.dw10):
        component = FuelComponent()
        component.wdry = flinput.dw10
        component.fmois = env_var.fmois_dw10
        component.sigma = sigma_vals.sigma_dw10
        component.tpig = GlobalStatic.snd_ignition_temp
        component.dendry = GlobalStatic.sound_density
        all_fuels.append(component)
    if(flinput.dw100):
        component = FuelComponent()
        component.wdry = flinput.dw100
        component.fmois = env_var.fmois_dw100
        component.sigma = sigma_vals.sigma_dw100
        component.tpig = GlobalStatic.snd_ignition_temp
        component.dendry = GlobalStatic.sound_density
        all_fuels.append(component)
    if(flinput.dw3_9_sound):
        component = FuelComponent()
        component.wdry = flinput.dw3_9_sound
        component.fmois = env_var.fmois_dw1k
        component.sigma = sigma_vals.sigma_dw3_6
        component.tpig = GlobalStatic.snd_ignition_temp
        component.dendry = GlobalStatic.sound_density
        all_fuels.append(component)
    if(flinput.dw3_9_rot):
        component = FuelComponent()
        component.wdry = flinput.dw3_9_rot
        component.fmois = adjust_fmois_rot(env_var.fmois_dw1k)
        component.sigma = sigma_vals.sigma_dw3_6
        component.tpig = GlobalStatic.rot_ignition_temp
        component.dendry = GlobalStatic.rot_density
        all_fuels.append(component)
    if(flinput.dw9_20_sound):
        component = FuelComponent()
        component.wdry = flinput.dw9_20_sound
        component.fmois = env_var.fmois_dw1k
        component.sigma = sigma_vals.sigma_dw9_20
        component.tpig = GlobalStatic.snd_ignition_temp
        component.dendry = GlobalStatic.sound_density
        all_fuels.append(component)
    if(flinput.dw9_20_rot):
        component = FuelComponent()
        component.wdry = flinput.dw9_20_rot
        component.fmois = adjust_fmois_rot(env_var.fmois_dw1k)
        component.sigma = sigma_vals.sigma_dw9_20
        component.tpig = GlobalStatic.rot_ignition_temp
        component.dendry = GlobalStatic.rot_density
        all_fuels.append(component)
    if(flinput.dw20_sound):
        component = FuelComponent()
        component.wdry = flinput.dw20_sound
        component.fmois = env_var.fmois_dw1k
        component.sigma = sigma_vals.sigma_dw20
        component.tpig = GlobalStatic.snd_ignition_temp
        component.dendry = GlobalStatic.sound_density
        all_fuels.append(component)
    if(flinput.dw20_rot):
        component = FuelComponent()
        component.wdry = flinput.dw20_rot
        component.fmois = adjust_fmois_rot(env_var.fmois_dw1k)
        component.sigma = sigma_vals.sigma_dw20
        component.tpig = GlobalStatic.rot_ignition_temp
        component.dendry = GlobalStatic.rot_density
        all_fuels.append(component)
    return all_fuels

def update_efs(row_index, key, ef:EmissionFactor):
    urbanski_efs_path = os.path.join(os.path.dirname(__file__), "data", "urbanski_emmision_factors.csv")
    with open(urbanski_efs_path, 'r') as f:
        reader = csv.reader(f)
        next(reader)  # Skip the header
        urbanski_efs = list(reader)

    # Convert the values to floats
    urbanski_efs = [[value for value in row] for row in urbanski_efs]
    
    setattr(ef, f"co2{key}", float(urbanski_efs[row_index][3]))
    setattr(ef, f"co{key}", float(urbanski_efs[row_index][4]))
    setattr(ef, f"ch4{key}", float(urbanski_efs[row_index][5]))
    setattr(ef, f"nox{key}", float(urbanski_efs[row_index][6]))
    setattr(ef, f"so2{key}", float(urbanski_efs[row_index][7]))
    setattr(ef, f"pm25{key}", float(urbanski_efs[row_index][8]))
    setattr(ef, f"pm10{key}", float(urbanski_efs[row_index][9]))
    
def set_emission_factors(ef:EmissionFactor, flinput:FuelloadInput, fire_type, which_efs):
    default_efs = {
    "pm25f": 67.4 - GlobalStatic.flaming_efficiency * 66.8,
    "ch4f": 42.7 - GlobalStatic.flaming_efficiency * 43.2,
    "cof": 961 - GlobalStatic.flaming_efficiency * 984.0,
    "co2f": GlobalStatic.flaming_efficiency * 1833.0,
    "pm10f": (67.4 - GlobalStatic.flaming_efficiency * 66.8) * 1.18,
    "noxf": 3.2,
    "so2f": 1.0,
    
    "pm25s": 67.4 - GlobalStatic.smoldering_efficiency * 66.8,
    "ch4s": 42.7 - GlobalStatic.smoldering_efficiency * 43.2,
    "cos": 961 - GlobalStatic.smoldering_efficiency * 984.0,
    "co2s": GlobalStatic.smoldering_efficiency * 1833.0,
    "pm10s": (67.4 - GlobalStatic.smoldering_efficiency * 66.8) * 1.18,
    "noxs": 0,
    "so2s": 1.0
    }
    
    species_list = ['pm25', 'ch4', 'co', 'co2', 'pm10', 'nox', 'so2']       
    if which_efs == "urbanski": 
        #choose which emission factors to use for flaming combustion
        if flinput.region == e_Region.SouthEast: 
            update_efs(0, "f", ef)  
        elif flinput.covergroup == e_Covergroup.GrassGroup:
            update_efs(5, "f", ef)  
        elif flinput.covergroup == e_Covergroup.ShrubGroup or flinput.covergroup == e_Covergroup.ShrubGroupChaparral:
            update_efs(4, "f", ef)  
        elif flinput.region == e_Region.InteriorWest or flinput.region == e_Region.PacificWest:
            if fire_type == "prescribed":
                update_efs(2, "f", ef)  
            if fire_type == "wildfire":
                update_efs(3, "f", ef)
        else:
            logging.info("No Urbanski emission factors found for this fire, using default emission factors instead") 
            for species in species_list:
                setattr(ef, f"{species}f", default_efs[f"{species}f"])
                setattr(ef, f"{species}s", default_efs[f"{species}s"])
    
        update_efs(7, "d", ef)   # emission factors for duff
        update_efs(6, "s", ef)   # emission factors for smoldering
    else:
        for species in species_list:
            setattr(ef, f"{species}f", default_efs[f"{species}f"])
            setattr(ef, f"{species}s", default_efs[f"{species}s"])

    for species in species_list:
        logging.debug(f"{species}f = {getattr(ef, str(species) + "f")}") 
        logging.debug(f"{species}s = {getattr(ef, str(species) + "s")}")
    
            
def main(lat:float, lon:float, date_time:str, fuelbed_name:str, timestep:int, fmois1kh:float, fmois100h:float, fmois10h:float, fmois1h:float, fmoislit:float, fmoisduff:float, percent_crown_burn:float, fuelcat:str, dufftype:str, metdat_array:list, which_efs:str, fire_type:str, load_ob):
    """
    Main function to run FOFEM.

    Parameters
    ----------
    lat : float
        Latitude of the location in decimal degrees.
    lon : float
        Longitude of the location in decimal degrees.
    date_time : str
        Date of the simulation, (YYYY-MM-DD_HH:MM:SS).
    fuelbed_name : str
        Name of the FCCS fuel bed.
    timestep : int
        Time step of the simulation.
    fmois1kh : float
        Fuel moisture of 1k hour fuels.
    fmois100h : float
        Fuel moisture of 100 hour fuels.
    fmois10h : float
        Fuel moisture of 10 hour fuels.
    fmois1h : float
        Fuel moisture of 1 hour fuels.
    fmoislit : float
        Fuel moisture of litter.
    fmoisduff : float
        Fuel moisture of duff.
    ambient_temp : float
        Ambient temperature, K.
    windspeed : float
        Wind speed, m/s.
    percent_crown_burn : float
        Percentage of crown burn.
    fuelcat : enum
        Fuel category.
    dufftype : enum
        Duff type.

    Returns
    -------
    tuple
        all_consumption: Array containing the consumption of each fuel component at each timestep.
        all_emissions: Array containing the emissions of each fuel component at each timestep.
        region: The region of the burn.
        season: The season of the burn.
    """
    #create instances of required classes
    flinput = FuelloadInput()
    con_out = ConOutput()
    env_var = PointDynamic()
    con_per_dt = Consumption()
    interactions = ComponentInteraction()
    sigma_vals = SigmaVals()
    emi_out = EmiOutput()
    emi_per_dt = Emission()
    emi_factor = EmissionFactor()
    handler = utils.CustomHandler()
    logging.getLogger().addHandler(handler)
    
    fuel_moistures = [fmois1kh, fmois100h, fmois10h, fmois1h, fmoislit, fmoisduff]
    dufftype_enum = e_DuffType(dufftype)   
    fuelcat_enum = e_FuelCat(fuelcat)
    logging.info("Starting FOFEM run")
    load_fuel_data(lat, lon, date_time, fuelcat_enum, dufftype, fuelbed_name, flinput, load_ob) 
    logging.info("loaded fuel data") 
    save_inital_load(con_out, flinput)
    logging.info("saved inital load")
    set_env_var(env_var, fuel_moistures, metdat_array[0][2], metdat_array[0][1], percent_crown_burn)
    logging.info("set environmental variables")
    set_emission_factors(emi_factor, flinput, fire_type, which_efs)
    logging.info("set_emission_factors")
    
    #check if all inputs are within the expected range
    if not handler.warning_triggered and not handler.error_triggered and not handler.critical_triggered:
        
        hf.hsf_manager(flinput, con_out, env_var) # Calculate percent consumption of all non down woody fuels (herbaceous, shrub, canopy, duff), one time calculation
        logging.info(f"hsf manager done, duff percent consumption = {con_out.duff_per}, herb shrub percent consumption = {con_out.hershr_per}")
        
        component_list = build_fuelbed(flinput, sigma_vals, env_var)
        logging.info("built fuelbed")
        
        sim_length_seconds = brn.run_burnup(component_list, timestep, metdat_array, flinput, con_out, con_per_dt, env_var, interactions, dufftype_enum, emi_per_dt, emi_factor, emi_out, which_efs, fire_type) # Run burnup, this loops calculates fire intensity, all loads (including duff, herb, shr), and diameter reduction of down woody fuels each timestep. 
        logging.info(f"burnup done, percent dw consumed = {con_out.percent_dw_con}")
        logging.info("FOFEM done")
        
    else:
        logging.CRITICAL("Error in inputs")

    return con_per_dt.all_con_components, emi_per_dt.all_emissions, flinput.season, flinput.region, sim_length_seconds
    
