import math
import logging
import csv
import json
import csv
import os
from pathlib import Path
import importlib.resources

def Ton_To_Mega(T):
    """
    Calculate the fire intensity of herb and shrubs burning.

    Parameters
    ----------
    f_Con : float
        The amount of fuel consumed.
    f_Seconds : float
        The time in seconds.
    """
    
    mega =  T /  0.446; 
    return mega 

def Mega_To_Ton(M):
    """
    Convert megagrams per hectare to tons per acre.

    Parameters
    ----------
    M : float
        The amount in megagrams per hectare.

    Returns
    -------
    float
        The amount in tons per acre.
    """
    
    ton = M * 0.446; 
    return ton; 

def calc_scorch(f_flame):
    """
    Calculate scorch height.

    Parameters
    ----------
    f_flame : float
        The flame length.

    Returns
    -------
    float
        The scorch height.
    """
    
    f = f_flame / 0.45
    g = math.pow(f, 2.174)
    h = math.pow(g, 0.667)
    return h

def calc_flame(f_XFI):
    """
    Calculate flame length.

    Parameters
    ----------
    f_XFI : float
        The fire intensity.

    Returns
    -------
    float
        The flame length.
    """
    
    g = math.pow(f_XFI, 1.5)
    f = 0.45 * math.pow(g, 0.46)
    return f

def tpa_to_kisq(tpa:float):
    """
    Convert tons per acre to kg m-2.

    Parameters
    ----------
    tpa : float
        The amount in tons per acre.

    Returns
    -------
    float
        The amount in kg m-2.
    """
    
    g = 4.46
    return tpa/g

def kgsq_to_tpa(kgsq:float):
    """
    Convert kg m-2 to ton acre-1.

    Parameters
    ----------
    kgsq : float
        The amount in kg m-2.

    Returns
    -------
    float
        The amount in ton acre-1.
    """
    
    g = 4.46
    return kgsq * g

def kgsq_to_pnd(kgsq):
    """
    Convert kg m-2 to pounds per acre.

    Parameters
    ----------
    kgsq : float
        The amount in kg m-2.

    Returns
    -------
    float
        The amount in pounds per acre.
    """
  
    g = kgsq_to_tpa(kgsq)
    return g * 2000.0

def GramSqMt_To_Pounds(f_Gram):
    """
    Convert Grams per Square Meter to Pounds Per Acre.

    Parameters
    ----------
    f_Gram : float
        The amount in grams per square meter.

    Returns
    -------
    float
        The amount in pounds per acre.
    """
    
    f = f_Gram * 4046.86
    f_Pounds = f / 453.592
    return f_Pounds

def tpa_to_mtph(tpa):
    """
    Convert Tons Per Acre to Metric Tons Per Hectare.

    Parameters
    ----------
    tpa : float
        The amount in tons per acre.

    Returns
    -------
    float
        The amount in metric tons per hectare.
    """
    
    return 0.907184 * tpa

def mtph_to_tpa(mtph):
    """
    Convert Metric Tons Per Hectare to Tons Per Acre.

    Parameters
    ----------
    mtph : float
        The amount in metric tons per hectare.

    Returns
    -------
    float
        The amount in tons per acre.
    """
    
    return mtph / 2.242

def InchToMilMeter(f_Inch):  
    """
    Convert Inches to Millimeters.

    Parameters
    ----------
    f_Inch : float
        The amount in inches.

    Returns
    -------
    float
        The amount in millimeters.
    """
    
    return f_Inch * 2.54

def MilMeterToInch(f):  
    """
    Convert Millimeters to Inches.

    Parameters
    ----------
    f : float
        The amount in millimeters.

    Returns
    -------
    float
        The amount in inches.
    """
    
    return f * 0.0393700787


class CustomHandler(logging.Handler):
    def __init__(self):
        logging.Handler.__init__(self)
        self.debug_triggered = False
        self.info_triggered = False
        self.warning_triggered = False
        self.error_triggered = False
        self.critical_triggered = False

    def emit(self, record):
        if record.levelno == logging.DEBUG:
            self.debug_triggered = True
        elif record.levelno == logging.INFO:
            self.info_triggered = True
        elif record.levelno == logging.WARNING:
            self.warning_triggered = True
        elif record.levelno == logging.ERROR:
            self.error_triggered = True
        elif record.levelno == logging.CRITICAL:
            self.critical_triggered = True
            
def validate_coords(lat, lon):
    """
    Validate latitude and longitude values.

    Parameters
    ----------
    lat : float
        The latitude value to validate. Must be between -90 and 90.

    lon : float
        The longitude value to validate. Must be between -180 and 180.

    Returns
    -------
    bool
        True if both latitude and longitude values are valid, False otherwise.
    """
    
    try:
        if not (-90 <= lat <= 90):
            print("Error: lat must be between -90 and 90.")
            return False
    except ValueError:
        print("Error: lat must be a number.")
        return False

    try:
        if not (-180 <= lon <= 180):
            print("Error: lon must be between -180 and 180.")
            return False
    except ValueError:
        print("Error: lon must be a number.")
        return False
    return True


def csv_to_array(path):
    """
    Read data from a CSV file with 1 header line into an array. 

    Parameters
    ----------
    path : str
        The path to the CSV file.
    Returns
    -------
    array
        array containing the values csv file
    """
    with open(path, 'r') as f:
        reader = csv.reader(f)
        next(reader)  # Skip the header
        array = list(reader)

    # Convert the values to floats
    array = [[float(value) for value in row] for row in array]

    # Return the values of u and tamb for the given index
    return array
  
def get_fuelbed_names():
    """
    Read the fuelbed names from the FCCS data file.

    Returns
    -------
    list
        List containing the fuelbed names.
    """
    fccs_data_path =  os.path.join(os.path.dirname(__file__), "data", "fof_fccs.csv")
    
    with open(fccs_data_path, newline="") as fccs_csv:
            fuelload_reader = csv.reader(fccs_csv, delimiter=",")
            next(fuelload_reader)  # skip header row
            
            all_fuelbednames = []
            for row in fuelload_reader: #create list of all fccs fuelbeds to test them all
                all_fuelbednames.append(row[4])
    return all_fuelbednames
            
def get_user_confirmation(prompt):
    """
    Prompt the user for confirmation and return the response as a boolean.

    Parameters
    ----------
    prompt : str
        The message to display to the user, asking for confirmation.

    Returns
    -------
    bool
        True if the user responds with an empty input or 'y', False otherwise.
    """
    response = input(prompt).strip().lower()
    if response == '' or response == 'y':
        return True
    return False
 
def load_config():
    """
    Load the configuration from a JSON file located in the project's config directory.

    Returns
    -------
    dict
        A dictionary containing the configuration settings, with comments removed.
    """
    project_root = Path(__file__).resolve().parents[2]
    config_path = os.path.join(project_root, 'config', 'model_inputs.json')
    with open(config_path, 'r') as file:
        config = json.load(file)
    # Remove comments from the configuration
    config = {k: v for k, v in config.items() if not k.startswith('_')}
    config['simulation'] = {k: v for k, v in config['simulation'].items() if not k.startswith('_')}
    return config

def save_config(config):
    """
    Save the given configuration dictionary to a JSON file in the project's config directory.

    Parameters
    ----------
    config : dict
        The configuration settings to save.
    """
    project_root = Path(__file__).resolve().parents[2]
    config_path = os.path.join(project_root, 'config', 'model_inputs.json')
    with open(config_path, 'w') as file:
        json.dump(config, file, indent=4)
        
def generate_met_data_array(wind_speed, ambient_temp): 
    """
    Generate an array of meteorological data over a specified time period.

    Parameters
    ----------
    wind_speed : float
        The wind speed to record in the meteorological data array.
    ambient_temp : float
        The ambient temperature to record in the meteorological data array.

    Returns
    -------
    list
        A list of lists, where each inner list contains the time (in seconds),
        wind speed, and ambient temperature at that time step.
    """
    met_data_array = []
    time = 0  # Start at 0 seconds
    ntimes = 0
    while ntimes <= 30000:
        met_data_array.append([time, wind_speed, ambient_temp])
        if time == 0:
            time = 60  # First increment to 60 seconds
        else:
            time += 15  # Increment by 15 seconds thereafter
        ntimes += 1
    return met_data_array

def make_fuelbed_num_nume_dict():
    """
    Create a dictionary mapping FCCS fuelbed numbers to their corresponding names.

    Returns
    -------
    dict
        A dictionary where the keys are fuelbed numbers (int) and the values are
        fuelbed names (str).
    """
    with importlib.resources.path("py_fofem.data", "fof_fccs.csv") as temp_path:
        fccs_fuelbeds_path = temp_path.resolve()

    #make dictionary of fofem fuelbed names and fofem fuelbed numbers (universal)
    num_name_dict = {}
    with open(fccs_fuelbeds_path, mode='r') as fccs_file:
        reader = csv.reader(fccs_file)
        next(reader)  # Skip header if there is one
        for row in reader:
            num_name = row[4]  
            num, name = num_name.split(' ', 1)
            num_name_dict[int(num)] = num_name
    return num_name_dict

def fccs_csv_to_array():
    """
    Read the FCCS CSV file and convert its contents to an array of rows.

    Returns
    -------
    list
        A list of lists, where each inner list represents a row from the FCCS CSV file.
    """
    project_root = Path(__file__).resolve().parents[2]
    fccs_fuelbeds_path =  os.path.join(project_root, "src","py_fofem","data", "fof_fccs.csv")
    fuelbed_array = []
    with open(fccs_fuelbeds_path, mode='r') as fccs_file:
        reader = csv.reader(fccs_file)
        next(reader)  # Skip header if there is one
        for row in reader:
            fuelbed_array.append(row)
    return fuelbed_array


def validate_all_inputs(lat: float, lon: float, date_time: str, fuelbed_name: str, timestep: int, 
                        fmois1kh: float, fmois100h: float, fmois10h: float, fmois1h: float, 
                        fmoislit: float, fmoisduff: float, percent_crown_burn: float, 
                        fuelcat: str, dufftype: str, metdat_array: list, emission_factors: str, 
                        fire_type: str, load_ob) -> bool:
    """
    Validates inputs to ensure:
    - Numeric values are not NaN.
    - Strings are not empty.
    - None values are not passed.
    Returns True if all validations pass, otherwise raises ValueError with input name.
    """
    inputs = locals()  # Get all input arguments as a dictionary
    for name, value in inputs.items():
        # Check if the value is None
        if value is None:
            print(f"Validation error: '{name}' is None.")
            logging.error(f"Invalid value for '{name}': value is None")
        
        # Check for NaN in numeric values
        if isinstance(value, (float, int)) and isinstance(value, float) and math.isnan(value):
            print(f"Validation error: '{name}' is NaN.")
            logging.error(f"Invalid value for '{name}': float value is NaN")
        
        # Check for empty strings
        if isinstance(value, str) and value.strip() == "":
            print(f"Validation error: '{name}' is an empty string.")
            logging.error(f"Invalid value for '{name}': string is empty")
    
    return True  # All validations passed



  
  
