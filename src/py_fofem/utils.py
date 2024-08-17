import math
import logging
import csv
import pkg_resources
import json
import csv
import os
from py_fofem.datatypes import e_Covergroup, e_Region, PointDynamic
import numpy as np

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
    fccs_data_path = pkg_resources.resource_stream("py_fofem", "/".join(("data", "fof_fccs.csv"))).name
    
    with open(fccs_data_path, newline="") as fccs_csv:
            fuelload_reader = csv.reader(fccs_csv, delimiter=",")
            next(fuelload_reader)  # skip header row
            
            all_fuelbednames = []
            for row in fuelload_reader: #create list of all fccs fuelbeds to test them all
                all_fuelbednames.append(row[4])
    return all_fuelbednames
            
def get_user_confirmation(prompt):
    response = input(prompt).strip().lower()
    if response == '' or response == 'y':
        return True
    return False
 
def load_config():
    config_path = os.path.join(os.path.dirname(__file__), '../..', 'config', 'model_inputs.json')
    with open(config_path, 'r') as file:
        config = json.load(file)
    # Remove comments from the configuration
    config = {k: v for k, v in config.items() if not k.startswith('_')}
    config['simulation'] = {k: v for k, v in config['simulation'].items() if not k.startswith('_')}
    return config

def save_config(config):
    config_path = os.path.join(os.path.dirname(__file__), '../..', 'config', 'model_inputs.json')
    with open(config_path, 'w') as file:
        json.dump(config, file, indent=4)
        
def generate_met_data_array(wind_speed, ambient_temp): 
    met_data_array = []
    time = 0  # Start at 0 seconds
    while time <= 30000:
        met_data_array.append([time, wind_speed, ambient_temp])
        if time == 0:
            time = 60  # First increment to 60 seconds
        else:
            time += 15  # Increment by 15 seconds thereafter
    #met_data_array = np.array(data)
    return met_data_array
  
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
        #TODO fix units
        load_mgperha =  Ton_To_Mega(load)    # Megagrams per hectare 
        adjusted_load = (0.2871 + (0.914 * np.sqrt(load_mgperha)) - (0.0101 * fmois_lit))**2
        new_load = max(Mega_To_Ton(adjusted_load), load) # back to Tons per acre  

    elif region == e_Region.SouthEast:
        new_load = load * 0.8
    else:
        new_load = load
    return new_load 
  
