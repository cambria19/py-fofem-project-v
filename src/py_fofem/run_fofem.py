import csv
import py_fofem.herb_shrub_foliage as hf
import logging
import os
import py_fofem.burnup as brn
import py_fofem.utils as utils
import numpy as np
from py_fofem.__init__ import ureg, Q_
from py_fofem.datatypes import FuelloadInput, EmissionFactor, GlobalStatic, ConOutput, PointDynamic, e_Region, e_Covergroup, Consumption, ComponentInteraction, FuelComponent, SigmaVals, e_DuffType, e_FuelCat, Emission, EmiOutput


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


def row_to_flinput(input:FuelloadInput, row: list, covergroup:e_Covergroup, region:e_Region, fuel_moistures:list) -> FuelloadInput:
    # Map initial fuel loads for all strata in the fccs fuelbed from the csv file to the FuelloadInput class. Duff and all down woody fuels are converted to kg m-2, the rest remain in ton ac-1 for now.
    """
    Convert a row of data to a FuelloadInput object.
    
    Map initial fuel loads for all strata in the fccs fuelbed from the csv file to the FuelloadInput class. Duff and all down woody fuels are converted to kg m-2, the rest remain in ton ac-1 for now.
    Parameters
    
    ----------
    input : FuelloadInput
        A FuelloadInput object to populate with data.
    row : list
        A list of data values.
    covergroup : e_Covergroup
        The covergroup of the fuel, enum.
    region : e_Region
        The region of the fuel, enum.
    fuel_moistures : list
        A list of fuel moisture values.

    Returns
    -------
    FuelloadInput
        A FuelloadInput object with the data from the row in fccs csv file.
    """
    #litter_quantity = Q_(float(row[6]), ureg.ton / ureg.acre)
    #dw1_quantity = Q_(float(row[11]), ureg.ton / ureg.acre)
    #dw10_quantity = Q_(float(row[12]), ureg.ton / ureg.acre)
    #dw100_quantity = Q_(float(row[13]), ureg.ton / ureg.acre)
    #dw3_9_sound_quantity = Q_(float(row[14]), ureg.ton / ureg.acre)
    #dw3_9_rot_quantity = Q_(float(row[17]), ureg.ton / ureg.acre)
    #dw9_20_sound_quantity = Q_(float(row[15]), ureg.ton / ureg.acre)
    #dw9_20_rot_quantity = Q_(float(row[18]), ureg.ton / ureg.acre)
    #dw20_sound_quantity = Q_(float(row[16]), ureg.ton / ureg.acre)
    #dw20_rot_quantity = Q_(float(row[19]), ureg.ton / ureg.acre)
    #crofol_quantity = Q_(float(row[20]), ureg.ton / ureg.acre)
    #crobra_quantity = Q_(float(row[21]), ureg.ton / ureg.acre)
    #herb_quantity = Q_(float(row[10]), ureg.ton / ureg.acre)
    #shrub_quantity = Q_(float(row[9]), ureg.ton / ureg.acre)
    #duff_quantity = Q_(float(row[7]), ureg.ton / ureg.acre)
    #duffdepth_quantity = Q_(float(row[8]), ureg.inches)
    #covergroup = row[22]
    #fuelbed_id = row[4]
    
    #input.set_fuelbed_id(fuelbed_id)
    #input.set_litter(litter_quantity.to(ureg.kilogram / ureg.meter**2)) 
    #input.set_dw1(dw1_quantity.to(ureg.kilogram / ureg.meter**2))
    #input.set_dw10(dw10_quantity.to(ureg.kilogram / ureg.meter**2))
    #input.set_dw100(dw100_quantity.to(ureg.kilogram / ureg.meter**2))
    #input.set_dw3_9_sound(dw3_9_sound_quantity.to(ureg.kilogram / ureg.meter**2))
    #input.set_dw3_9_rot(dw3_9_rot_quantity.to(ureg.kilogram / ureg.meter**2))
    #input.set_dw9_20_sound(dw9_20_sound_quantity.to(ureg.kilogram / ureg.meter**2))
    #input.set_dw9_20_rot(dw9_20_rot_quantity.to(ureg.kilogram / ureg.meter**2))
    #input.set_dw20_sound(dw20_sound_quantity.to(ureg.kilogram / ureg.meter**2))
    #input.set_dw20_rot(dw20_rot_quantity.to(ureg.kilogram / ureg.meter**2))
    #input.set_crofol(crofol_quantity)
    #input.set_crobra(crobra_quantity)
    #input.set_herb(herb_quantity)
    #input.set_shrub(shrub_quantity)
    #input.set_duff(duff_quantity.to(ureg.kilogram / ureg.meter**2))
    #input.set_duffdepth(duffdepth_quantity)
    #input.set_covergroup(covergroup)
    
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


def load_fuel_data(lat:float, lon:float, date_time:str, fuelcat:e_FuelCat, dufftype:e_DuffType, fuelbed_name:str, fuel_moistures:list, flinput:FuelloadInput):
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
    fuel_moistures : list
        A list of fuel moisture values.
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
    
    with open(fccs_data_path, newline="") as fccs_csv: # open csv file with fccs fuelbed data
        fuelload_reader = csv.reader(fccs_csv, delimiter=",")
        next(fuelload_reader)  # skip header row
        
        for i, row in enumerate(fuelload_reader):
            if row[4] == fuelbed_name: # check if this is the desired fuelbed
                logging.info(f'{row[4]}')
                row_to_flinput(flinput, row, flinput.covergroup, flinput.region, fuel_moistures) # populate fuel loads
                break
    

            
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

def handle_litter_cases(load:float, covergroup:e_Covergroup, region:e_Region, fmois_lit):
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
        adjusted_load = (0.2871 + (0.914 * np.sqrt(load_tonha)) - (0.0101 * fmois_lit))**2
        new_load = max(utils.Mega_To_Ton(adjusted_load), load_tonha) # back to Tons per acre  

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
    flinput.litter = handle_litter_cases(flinput.litter, flinput.covergroup, flinput.region, env_var.fmois_lit)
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
    urbanski_efs_path = os.path.join(os.path.dirname(__file__), "data/", "urbanski_emmision_factors.csv")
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
        logging.debug(f"{species}f = {getattr(ef, f"{species}f")}") 
        logging.debug(f"{species}s = {getattr(ef, f"{species}s")}")
    
            
def main(lat:float, lon:float, date_time:str, fuelbed_name:str, timestep:int, fmois1kh:float, fmois100h:float, fmois10h:float, fmois1h:float, fmoislit:float, fmoisduff:float, percent_crown_burn:float, fuelcat:str, dufftype:str, metdat_array:list, which_efs:int, fire_type:str):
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
    load_fuel_data(lat, lon, date_time, fuelcat_enum, dufftype, fuelbed_name, fuel_moistures, flinput) 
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
        
        brn.brn_run(component_list, timestep, metdat_array, flinput, con_out, con_per_dt, env_var, interactions, dufftype_enum, emi_per_dt, emi_factor, emi_out, which_efs, fire_type) # Run burnup, this loops calculates fire intensity, all loads (including duff, herb, shr), and diameter reduction of down woody fuels each timestep. 
        logging.info(f"burnup done, percent dw consumed = {con_out.percent_dw_con}")
        logging.info("FOFEM done")
        
    else:
        logging.CRITICAL("Error in inputs")

    return con_per_dt.all_con_components, emi_per_dt.all_emissions, flinput.season, flinput.region
    
#TODO move this
#plotting

#component_list = ("Litter", "1 Hour", "10 Hour", "100 Hour")
#fuelbed_namelist = ["003 Douglas-fir forest", "014 California black oak woodland", "023 Lodgepole pine forest", "012 Red fir -- mountain hemlock -- lodgepole pine -- western", "001 Black cottonwood -- Douglas-fir -- quaking aspen riparia"]
#fuel_moistures = [0.15000000596046448,  0.12000000476837158,  0.10000000149011612,  0.079999998211860657, 0.1, 0.40]
#timesteps_list = [5, 50, 100, 200]
#
##dw1k_sum = np.sum([con_data[:, 5], con_data[:, 6], con_data[:, 7], con_data[:, 8], con_data[:, 9], con_data[:, 10]], axis = 0)
##litter_data = con_data[:,1]
##dw1_data = con_data[:,2]
##dw10_data = con_data[:,3]
##dw100_data = con_data[:,4]
#
#
#con_data_list = []
#for fuelbed_name in fuelbed_namelist:
#    con_data = main(0, 0, fuelbed_name, 15, fuel_moistures, 21, 0.5, 0) 
#    con_data_list.append(con_data)
    
        

#for i in range(0, len(component_list) + 1):
#    index = 1
#    fig, ax = plt.subplots(figsize = (10, 10))
#    timesteps = np.arange(timesteps_list[i]) * 15 / 60
#    for j, fuelbed_data in enumerate(con_data_list):
#        plt.plot(timesteps, fuelbed_data[:timesteps_list[i],index], label = fuelbed_namelist[j])
#    # Add labels and legend
#    plt.xlabel('Time (min)')
#    plt.ylabel('Fuel Load (Kg/m^2)')
#    plt.title(component_list[i])
#    plt.legend()
#    index = index + 1

    
#for fuelbed_name in fuelbed_namelist:
#    last_con = 1500   
#    con_data = main(0, 0, fuelbed_name, 15, fuel_moistures, 21, 0.5, 0) 
#    fig, ax = plt.subplots(figsize = (10, 10))
#    timesteps = np.arange(last_con) * 15 / (60*60)
#    dw1k_sum = np.sum([con_data[:last_con, 5], con_data[:last_con, 6], con_data[:last_con, 7], con_data[:last_con, 8], con_data[:last_con, 9], con_data[:last_con, 10]], axis = 0)
#    
#    lit_norm =  con_data[:last_con,1]/max(con_data[:last_con,1])*100
#    dw1_norm =  con_data[:last_con,2]/max(con_data[:last_con,2])*100
#    dw10_norm =  con_data[:last_con,3]/max(con_data[:last_con,3])*100
#    dw100_norm =  con_data[:last_con,4]/max(con_data[:last_con,4])*100
#    dw1k_norm =  dw1k_sum/max(dw1k_sum)*100
#    
#    plt.plot(timesteps, lit_norm, label = "Litter")
#    plt.plot(timesteps, dw1_norm, label = "1 Hour Woody Fuels")
#    plt.plot(timesteps, dw10_norm, label = "10 Hour Woody Fuels")
#    plt.plot(timesteps, dw100_norm, label = "100 Hour Woody Fuels")
#    plt.plot(timesteps, dw1k_norm, label = "1000 Hour Woody Fuels")
#    # Add labels and legend
#    plt.xlabel('Time (hour)', fontsize=18)
#    plt.ylabel('Percent of Fuelload Availible for Consumption', fontsize=18)
#    plt.title(fuelbed_name, fontsize=20)
#    plt.legend(fontsize=18)
#    plt.show()

#fuel_moistures1 = [0.15,  0.12,  0.10,  0.079, 0.1, 0.40]
#fuel_moistures2 = [0.1,  0.1,  0.1,  0.05, 0.05, 0.10]
#fuel_moistures3 = [0.4,  0.3,  0.2,  0.1, 0.1, 0.80]
#env_conditions_list = [#[fuel_moistures1, 21],
#                       [fuel_moistures2, 30],
#                       [fuel_moistures3, 15]]
#    
#for moistures, temp in env_conditions_list: 
#    last_con = 800  
#    con_data = main(0, 0, "003 Douglas-fir forest", 15, moistures, temp, 0.5, 0) 
#    dw1k_sum = np.sum([con_data[:last_con, 5], con_data[:last_con, 6], con_data[:last_con, 7], con_data[:last_con, 8], con_data[:last_con, 9], con_data[:last_con, 10]], axis = 0)
#    fig, ax = plt.subplots(figsize = (10, 10))
#    timesteps = np.arange(last_con) * 15 / 60
#    plt.plot(timesteps, con_data[:last_con,1], label = "Litter")
#    plt.plot(timesteps, con_data[:last_con,2], label = "1 Hour Woody Fuels")
#    plt.plot(timesteps, con_data[:last_con,3], label = "10 Hour Woody Fuels")
#    plt.plot(timesteps, con_data[:last_con,4], label = "100 Hour Woody Fuels")
#    plt.plot(timesteps, dw1k_sum, label = "1000 Hour Woody Fuels")
#    # Add labels and legend
#    plt.xlabel('Time (min)', fontsize = 18)
#    plt.ylabel('Fuel Load (Kg/m^2)', fontsize = 18)
#    plt.title(f"003 Douglas-fir forest \n Fuel Moistures = {moistures[:4]} \n Temperature = {temp} °C", fontsize = 20)
#    plt.legend(fontsize = 18)
#    plt.show()

'''
#plots for NASA presentation



dry_rems = [[] for x in range(4)]
dry_cons = [[] for x in range(4)]
moist_cons = [[] for x in range(4)]
titles = ["Duff", "Shrubs", "Herbaceous", "Canopy"]
labels_1 = ['Consumed (120% moisture content)', 'Consumed', "Consumed", '' ]
labels_2 = ['Consumed (12% moisture content)', '', '', 'Consumed']



fuelbeds = fccs_data[182:201]
Con = ConOutput()

#fueltypes_array = [["duf", Con.f_DufCon, Con.f_DufPos],  ["can", Con.f_CanCon, Con.f_CanPos], ["her", Con.f_HerCon, Con.f_HerPos], ["shr", Con.f_ShrCon, Con.f_ShrPos]]

def getfuelparams(Con:ConOutput, type:int) -> tuple:
    fueltypes = [(Con.f_DufPos, Con.f_DufCon), (Con.f_ShrPos, Con.f_ShrCon), (Con.f_HerPos, Con.f_HerCon), (Con.f_CanPos, Con.f_CanCon)]
    return fueltypes[type]


for index in range(4):
    
    for fuelbed in fuelbeds:
        Con = ConOutput()
        env_var = PointDynamic()
        hsfbdcon = HSFBDCon()
        flinput = FuelloadInput()

        flinput.season == e_Season.Summer
        env_var.duff_moisture = 12 #dry
        env_var.f_Pc_CroBrn = 80 #crownfire
        hf.HSF_Mngr(fuelbed, Con, hsfbdcon, env_var)
        
        (pos, con) = getfuelparams(Con, index)

        dry_rems[index].append(pos)
        dry_cons[index].append(con)

        flinput.season == e_Season.Winter
        env_var.duff_moisture = 120 #moist
        env_var.f_Pc_CroBrn = 0 #surface fire 
        hf.HSF_Mngr(fuelbed, Con, hsfbdcon, env_var)
        
        (pos, con) = getfuelparams(Con, index)
        
        moist_cons[index].append(con)

    #Data
    values1 = moist_cons[index]
    values2 = [dry - moist for (dry, moist) in zip(dry_cons[index], moist_cons[index])]
    values3 = dry_rems[index]

    # Width of each bar
    bar_width = 0.5

    # Positions of bars on x-axis
    r = np.arange(len(fuelbeds))

    # Create the plot
    plt.figure(index)
    plt.bar(r, values1, color='goldenrod', alpha = 0.9, width=bar_width, edgecolor='grey', label=labels_1[index])
    plt.bar(r, values2, bottom=values1, color='darkolivegreen', alpha = 0.9, width=bar_width, edgecolor='grey', label= labels_2[index])
    plt.bar(r, values3, bottom=np.add(values1, values2), color='royalblue', alpha = 0.9, width=bar_width, edgecolor='grey', label='Pre Burn Fuel load')
    #
    # Add labels
    plt.xlabel('FCCS Fuelbeds')
    plt.ylabel('Fuel load (Tons/Acre)')
    plt.title(titles[index])
    plt.xticks(r, fuelbeds)
    plt.xticks(rotation=90)
    #
    ## Add legend
    plt.legend()

    #Show plot
    plt.show()
'''    
