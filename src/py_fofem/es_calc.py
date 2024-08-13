import logging
import numpy as np
import pandas as pd

from .datatypes import SigmaVals, GlobalStatic, Consumption, Emission, EmiOutput, ConOutput, ComponentInteraction, FuelloadInput, EmissionFactor, Expanded_EmissionFactor, e_expEF
from .utils import kgsq_to_tpa


# sigma input parameters used by burnup
# sigma is Surface Area to Volume ratio (SAV)
# e_SURat_Lit = 8200
# e_SURat_DW1 = 1480
# e_SURat_DW10 = 394
# e_SURat_DW100 = 105
# e_SURat_DWk_3_6 = 39.4
# e_SURat_DWk_6_9 = 21.9
# e_SURat_DWk_9_20 = 12.7
# e_SURat_DWk_20 = 5.91

class FireIntensityClass:
    def __init__(self, all_fuels):
        self.sigma = np.array([])
        self.dry_density = np.array([])
        for component in all_fuels:
            self.sigma = np.append(self.sigma, component.sigma)
            self.dry_density = np.append(self.dry_density, component.dendry)
            
        # Initialize term, local_fireintensity, component_con_noduff, and combustion_phase with the length of F
        self.component_fireintensity = np.zeros(len(self.sigma))
        self.local_fireintensity = np.zeros(len(self.sigma))
        self.component_con_noduff = np.zeros(len(self.sigma))
        self.combustion_phase = np.array([" "] * len(self.sigma), dtype=str)

        self.initialize_s_FIC()

    def initialize_F(self):
        F = [
            {
                'sigma': sigma,
                'dendry': dry_density,
                'fire_intensity': 0,
                'local_fireintensity': 0,
                'component_con_noduff': 0,
                'combustion_phase': " "
            } for sigma, dry_density in zip(self.sigma, self.dry_density)
        ]
        return F
    
    def initialize_s_FIC(self):
        F = self.initialize_F()  # Assuming you've implemented initialize_F() method
        
        for i, f in enumerate(F):
            self.component_fireintensity[i] = f['fire_intensity']
            self.local_fireintensity[i] = f['local_fireintensity']
            self.component_con_noduff[i] = f['component_con_noduff']
            self.combustion_phase[i] = f['combustion_phase']


def populate_fic(sigma, dry_density, component_fireintensity, local_fireintensity, component_con_noduff, combustion_phase, fi_class):
    """
    Populate the fire intensity class (FIC) with the relevant data for each component.

    Parameters
    ----------
    sigma : float
        The surface area to volume ratio of the fuel component.
    dry_density : float
        The dry density of the fuel component.
    component_fireintensity : float
        The fire intensity of the specific component.
    local_fireintensity : float
        The local fire intensity of the components environment. 
    component_con_noduff : float
        The amount of consumption that occurred, not including the alone/duff interaction.
    combustion_phase : str
        The phase of combustion, either 'F' for flaming or 'S' for smoldering.
    fi_class : object
        The fire intensity class object to be populated.

    Returns
    -------
    fi_class : object
        The updated fire intensity class object.
    """
    sigma_vals = SigmaVals()
    for i, component_sigma in enumerate(fi_class.sigma):
        if sigma < (sigma_vals.sigma_dw3_6 + 1):  # 1000 h fuel case
            if component_sigma == sigma and fi_class.dry_density[i] == dry_density:
                fi_class.component_fireintensity[i] = component_fireintensity
                fi_class.local_fireintensity[i] = local_fireintensity
                fi_class.component_con_noduff[i] = component_con_noduff
                fi_class.combustion_phase[i] = combustion_phase
        elif sigma > (sigma_vals.sigma_dw3_6 + 1):
            if component_sigma == sigma:
                fi_class.component_fireintensity[i] = component_fireintensity
                fi_class.local_fireintensity[i] = local_fireintensity
                fi_class.component_con_noduff[i] = component_con_noduff
                fi_class.combustion_phase[i] = combustion_phase

    return fi_class


def get_percent_smoldering(sigma, fi_class):
    """
    Calculate the percent of consumption that occurred as smoldering.

    Parameters
    ----------
    sigma : float
        The surface area to volume ratio of the fuel component.
    fi_class : object
        The fire intensity class object containing combustion data.

    Returns
    -------
    percent_smoldering : float
        The percentage of smoldering consumption.
    """
    sigma_vals = SigmaVals()
    percent_smoldering = 0
    if sigma >= sigma_vals.sigma_dw100: #fuels 100 hr and less can be either 100% flaming or 100% smoldering
        for i, sigma_value in enumerate(fi_class.sigma):
            if sigma_value == sigma and fi_class.combustion_phase[i] == "S":
                percent_smoldering = 1.0
    else: #1000 hour fuels can be both flaming and smoldering
        total_lossrate = 0
        smoldering_load = 0
        for i, sigma in enumerate(fi_class.sigma):
            if sigma >= sigma_vals.sigma_dw100:
                continue 
            total_lossrate += fi_class.component_con_noduff[i] 
            if fi_class.combustion_phase[i] == "S": 
                smoldering_load += fi_class.component_con_noduff[i]

        if smoldering_load == 0:
            percent_smoldering = 0
        else:
            percent_smoldering = smoldering_load / total_lossrate

    return percent_smoldering
        


def get_tot_con(fi_class):
    """
    Calculate the total consumption and the percentage of smoldering consumption.

    Parameters
    ----------
    fi_class : object
        The fire intensity class object containing combustion data.

    Returns
    -------
    percent_smocon : float
        The percentage of smoldering consumption.
    total_dw_con : float
        The total consumption.
    """
    amount_consumed_smo = 0
    amount_consumed_fla = 0  

    for i, sigma in enumerate(fi_class.sigma):
        if sigma < 0:
            break
        if fi_class.combustion_phase[i] == "S":
            amount_consumed_smo += fi_class.component_con_noduff[i]
        elif fi_class.combustion_phase[i] == "F":
            amount_consumed_fla += fi_class.component_con_noduff[i]

    total_dw_con = amount_consumed_smo + amount_consumed_fla
    percent_smocon = amount_consumed_smo / total_dw_con if total_dw_con != 0 else 0
    return percent_smocon, total_dw_con

 
def save_consumed_amounts(all_fuels:list, interactions:ComponentInteraction, con_per_dt:Consumption, flinput:FuelloadInput, s_FIC:FireIntensityClass, d_Time:int):
    """
    Save the consumed amounts for each fuel component for the current timestep.

    Parameters
    ----------
    all_fuels : list
        A list of all fuel components.
    interactions : ComponentInteraction
        An object containing interaction data.
    con_per_dt : Consumption
        An object containing consumption data per timestep.
    flinput : FuelloadInput
        An object containing fuel load input data.
    s_FIC : FireIntensityClass
        The fire intensity class object containing combustion data.
    d_Time : int
        The current timestep.

    Returns
    -------
    None
    """
    sigma_vals = SigmaVals()
    interaction_index = 0
    amount_consumed_1k = 0
    tot_con_1k_tpa = 0
    
    con_per_dt.reset_con_per_dt()
    
    for i, fuel_component in enumerate(all_fuels): #loop through fuel components

        row_length = i + 2  #each 'row' contains i+2 elements (i+1 elements plus 'alone' element)
        con_per_dt.current_loads[i] = sum(interactions.WOO[interaction_index : interaction_index + row_length])
        con_per_dt.current_cons[i] = con_per_dt.last_loads[i] - con_per_dt.current_loads[i] #take difference sine last timestep to get acount consumed this timestep

        if con_per_dt.current_cons[i] > 0:
            con_per_dt.time_out = np.append(con_per_dt.time_out, d_Time)
        con_per_dt.current_cons[i] = con_per_dt.last_loads[i] - con_per_dt.current_loads[i] #take difference sine last timestep to get acount consumed this timestep

        if fuel_component.sigma == sigma_vals.sigma_lit:
            flinput.litter += con_per_dt.current_loads[i]
            con_per_dt.lit_con += con_per_dt.current_cons[i]
            con_per_dt.percent_litsmo = get_percent_smoldering(sigma_vals.sigma_lit, s_FIC)
        elif fuel_component.sigma == sigma_vals.sigma_dw100:
            flinput.dw100 += con_per_dt.last_loads[i]
            con_per_dt.dw100_con += con_per_dt.current_cons[i]
            con_per_dt.percent_dw100smo = get_percent_smoldering(sigma_vals.sigma_dw100, s_FIC)
        elif fuel_component.sigma == sigma_vals.sigma_dw10:
            flinput.dw10 += con_per_dt.last_loads[i]
            con_per_dt.dw10_con += con_per_dt.current_cons[i]
            con_per_dt.percent_dw10smo = get_percent_smoldering(sigma_vals.sigma_dw10, s_FIC)
        elif fuel_component.sigma == sigma_vals.sigma_dw1:
            flinput.dw1 += con_per_dt.last_loads[i]
            con_per_dt.dw1_con += con_per_dt.current_cons[i]
            con_per_dt.percent_dw1smo = get_percent_smoldering(sigma_vals.sigma_dw1, s_FIC)
        else:
            fuel_component.sigma <= sigma_vals.sigma_dw3_6
            flinput.dw20_rot += con_per_dt.last_loads[i]
            con_per_dt.dw1k_con += con_per_dt.current_cons[i]
            con_per_dt.percent_dw1ksmo = get_percent_smoldering(fuel_component.sigma, s_FIC)

        if fuel_component.sigma <= sigma_vals.sigma_dw3_6:
            amount_consumed_1k += con_per_dt.current_cons[i]

        # calc total wood lit consumed in smoldering
        con_per_dt.smo_per, con_per_dt.dw_con = get_tot_con(s_FIC)

        con_per_dt.last_loads[i] = con_per_dt.current_loads[i]
        interaction_index = interaction_index + row_length



def calc_fla_smo_dt(con_per_dt: Consumption):
    smo_frac_list = [con_per_dt.percent_litsmo, con_per_dt.percent_dw1smo, con_per_dt.percent_dw10smo, con_per_dt.percent_dw100smo, con_per_dt.percent_dw1ksmo]
    con_list = [con_per_dt.lit_con, con_per_dt.dw1_con, con_per_dt.dw10_con, con_per_dt.dw100_con, con_per_dt.dw1k_con]
    """
    Calculate the total flaming and smoldering consumption for the current timestep.

    Parameters
    ----------
    con_per_dt : Consumption
        An object containing consumption data per timestep.

    Returns
    -------
    None
    """
    
    smo_amount = 0
    fla_amount = 0
    for con_amount, smo_frac in zip(con_list, smo_frac_list):
        fla_frac = 1 - smo_frac
        smo_amount = smo_amount + (con_amount * smo_frac)
        fla_amount = fla_amount + (con_amount * fla_frac)
        
    con_per_dt.con_smo_dw = smo_amount    
    con_per_dt.con_fla_dw = fla_amount
    con_per_dt.con_fla = con_per_dt.con_fla_dw + con_per_dt.hsfb_con
    con_per_dt.con_smo = con_per_dt.con_smo_dw + con_per_dt.duff_con
    
def calc_running_totals(con:Consumption, con_out:ConOutput, emi_per_dt:Emission, emi_out:EmiOutput):
    """
    Add the current timestep consumption and emissions to the running totals to get the cumulative total amounts for the whole burning period.

    Parameters
    ----------
    time_steps : list of int
        List of timesteps.
    con_per_dt : Consumption
        The consumption instance for the current timestep.
    con_so_far : Consumption
        The consumption instance for the running total.

    Returns
    -------
    None
    """
    
    # Consumed Running totals for Flame and Smoldering
    con_out.fla_con += con.con_fla
    con_out.smo_con += con.con_smo
    con_out.hsfb_con += con.hsfb_con
    con_out.dw1_con += con.dw1_con
    con_out.dw10_con += con.dw10_con
    con_out.dw100_con += con.dw100_con
    con_out.dw1k_con += con.dw1k_con
    con_out.lit_con += con.lit_con
    
    emi_out.total_pm25_fla +=  emi_per_dt.pm25_fla
    emi_out.total_pm10_fla +=  emi_per_dt.pm10_fla
    emi_out.total_ch4_fla  +=  emi_per_dt.ch4_fla 
    emi_out.total_co2_fla  +=  emi_per_dt.co2_fla 
    emi_out.total_co_fla   +=  emi_per_dt.co_fla  
    emi_out.total_nox_fla  +=  emi_per_dt.nox_fla 
    emi_out.total_so2_fla  +=  emi_per_dt.so2_fla 
                       
    emi_out.total_pm25_smo +=  emi_per_dt.pm25_smo
    emi_out.total_pm10_smo +=  emi_per_dt.pm10_smo
    emi_out.total_ch4_smo  +=  emi_per_dt.ch4_smo
    emi_out.total_co2_smo  +=  emi_per_dt.co2_smo 
    emi_out.total_co_smo   +=  emi_per_dt.co_smo  
    emi_out.total_nox_smo  +=  emi_per_dt.nox_smo 
    emi_out.total_so2_smo  +=  emi_per_dt.so2_smo
    
    
def apply_emission_factors(emi_factor:EmissionFactor, con_per_dt:Consumption, emi_per_dt:Emission):
    """
    Apply emission factors to consumption data to compute emissions for various species during flaming and smoldering phases.

    This function calculates emissions for different species based on the consumption data provided, using the specified emission factors for both flaming and smoldering phases. The computed emissions are stored in the `emi_per_dt` instance.

    Parameters
    ----------
    emi_factor : EmissionFactor
        An instance of the `EmissionFactor` class that contains emission factors for different species. The emission factors are accessed using species-specific attributes for both flaming and smoldering phases.
    con_per_dt : Consumption
        An instance of the `Consumption` class that holds the consumption data for the flaming and smoldering phases. The consumption values are used to calculate the emissions based on the provided emission factors.
    emi_per_dt : Emission
        An instance of the `Emission` class where the calculated emissions for each species and phase will be stored. The attributes of this instance are updated with the computed values.

    Returns
    -------
    None
    """

    #select_emission_factors()
    species_list = ['pm25', 'ch4', 'co', 'co2', 'pm10', 'nox', 'so2']
    
    for species in species_list:
       flaming_factor = getattr(emi_factor, f"{species}f", 0)
       smoldering_factor = getattr(emi_factor, f"{species}s", 0)
       
       setattr(emi_per_dt, f"{species}_fla", flaming_factor * con_per_dt.con_fla)
       setattr(emi_per_dt, f"{species}_smo", smoldering_factor * con_per_dt.con_smo)    


def calc_emissions(con_per_dt:Consumption, emi_per_dt:Emission, emi_out:EmiOutput, emi_factor: EmissionFactor, interactions: ComponentInteraction, flinput: FuelloadInput, con_out:ConOutput, all_fuels, s_FIC, duff_con, hsfb_con, time):
    """
    Calculate emissions based on consumption data and update output objects accordingly.

    This function performs several key steps to compute emissions for each timestep:
    1. It saves the amounts of fuel consumed based on various inputs and interactions.
    2. It updates the consumption data with the amount of duff, herb, shrub, and canopy consumption.
    3. It calculates the consumption for both flaming and smoldering phases.
    4. It records the duration of flaming and smoldering phases.
    5. It calculates emissions for the current timestep by applying emission factors to the updated consumption data.
    6. It computes running totals of emissions and updates the output objects with the results.

    Parameters
    ----------
    con_per_dt : Consumption
        An instance of the `Consumption` class that contains consumption data for the current timestep. It is updated with duff and HSFB consumption and used to calculate emissions.
    emi_per_dt : Emission
        An instance of the `Emission` class where emissions for the current timestep are stored. It is updated with emissions calculated from the consumption data and emission factors.
    emi_out : EmiOutput
        An instance of the `EmiOutput` class used to store the running totals of emissions over time.
    emi_factor : EmissionFactor
        An instance of the `EmissionFactor` class that contains the emission factors for different species and phases (flaming and smoldering).
    interactions : ComponentInteraction
        An instance of the `ComponentInteraction` class that represents interactions between different components affecting fuel consumption.
    flinput : FuelloadInput
        An instance of the `FuelloadInput` class containing information about fuel loads and their characteristics.
    con_out : ConOutput
        An instance of the `ConOutput` class used to record the duration of flaming and smoldering phases.
    all_fuels : List
        A list of all fuel components, of type FuelComponent.
    s_FIC : FireIntensityClass
        An instance of the `FireIntensityClass` class that contains fire intensity data for different fuel components.
    duff_con : float
        The amount of duff consumed during the timestep.
    hsfb_con : float
        The amount of herb, shrub, duff, foliage and branch consumed during the timestep.
    time : float
        The current simulation time.

    Returns
    -------
    None
    """
    save_consumed_amounts(all_fuels, interactions, con_per_dt, flinput, s_FIC, time)
    con_per_dt.duff_con = duff_con
    con_per_dt.hsfb_con = hsfb_con
    calc_fla_smo_dt(con_per_dt) 
    
    #save last timestep with consumed amounts
    if con_per_dt.con_fla > 0.00001:
        con_out.fla_duration = time   
    if con_per_dt.con_smo > 0.00001:
        con_out.smo_duration = time

    #Emissions each time step 
    emi_per_dt.reset_emi_per_dt()
    apply_emission_factors(emi_factor, con_per_dt, emi_per_dt)
    calc_running_totals(con_per_dt, con_out, emi_per_dt, emi_out)
 

def GetUrbanski_EFs(expEF: Expanded_EmissionFactor, x, Covtype):
    """
    Retrieve and assign emission factors from the Urbanski dataset to an Expanded_EmissionFactor instance.

    This function reads emission factors from a CSV file, cleans and processes the data, and assigns relevant emission factors to an instance of the `Expanded_EmissionFactor` class based on the specified cover type and emission type.

    Steps:
    1. Read the emission factors from a CSV file, skipping the header row and selecting relevant columns.
    2. Clean the dataset by removing unnecessary rows and columns, and handle any special cases for column names.
    3. Assign 'F' or 'S' to a new column 'TypeLetter' based on the type of emission (flaming or smoldering).
    4. For the default Western Forest - Rx (flaming type), filter the dataset and extract the emission factors for CO2, CO, CH4, NOx, SO2, PM2.5, and PM10.
    5. For other cover types, filter the dataset according to the specified `Covtype` and extract the relevant emission factors.
    6. Retrieve emission factors for duff and coarse/woody smoldering cover types, and assign these factors to the respective attributes of the `Expanded_EmissionFactor` instance.

    Parameters
    ----------
    expEF : Expanded_EmissionFactor
        An instance of the `Expanded_EmissionFactor` class where emission factors will be assigned.
    x : int
        An integer flag indicating whether to use the default Western Forest - Rx emission factors (x = 0) or another cover type (x != 0).
    Covtype : str
        A string representing the cover type to filter the emission factors for, used when x != 0.

    Returns
    -------
    None
        This function updates the `expEF` instance in place with the emission factors and does not return any value.
    """
    #Read in Urbanski Emission Factor File
    UrbanskiEFs = pd.read_csv('src/py_fofem/data/Emission_Factors.csv', sep = ",", skiprows= 1)
    #Clean up file, remove rows, isolate specific emissions
    UrbanskiEFs = UrbanskiEFs.iloc[:, :10] 
    UrbanskiEFs = UrbanskiEFs.iloc[:-9]
    #Add new column that copies PM2.5 column, get rid of issues indexing "." containing column name
    UrbanskiEFs['PM25'] = UrbanskiEFs.iloc[:, 8]

    #Assign "F" for flaming type emissions and "S" for smoldering type emissions
    UrbanskiEFs['TypeLetter'] = UrbanskiEFs['Type'].apply(lambda x: 'F' if x == 'STFS' else 'S' if 'RSC' in x else 'Unknown')


    #For STFS/Flaiming EFs
    if x == 0: #default Western Forest - Rx EFs
        # Filter the DataFrame for "Western Forest - Rx", these are EFs for STFS
        Fla_Urb = UrbanskiEFs[UrbanskiEFs['# Cover Type'] == 'Western Forest - Rx'].iloc[0]
        Fla_Urb = pd.Series(Fla_Urb)
        Fla_Urb = pd.DataFrame([Fla_Urb], columns= ['CO2', 'CO', 'CH4', 'NOx as NO', 'SO2', 'PM25', 'PM10', 'TypeLetter'])
        expEF.gf_fCO2 = Fla_Urb['CO2'].values[0]
        expEF.gf_fCO = Fla_Urb['CO'].values[0]
        expEF.gf_fCH4 = Fla_Urb['CH4'].values[0]
        expEF.gf_fNOX = Fla_Urb['NOx as NO'].values[0]
        expEF.gf_fSO2 = Fla_Urb['SO2'].values[0]
        expEF.gf_fPM25 = Fla_Urb['PM25'].values[0]
        expEF.gf_fPM10 = Fla_Urb['PM10'].values[0]
    else:
        # Covtype = ''
        Filt_Urb = UrbanskiEFs[UrbanskiEFs['# Cover Type'] == Covtype].iloc[0]
        
        Filt_Urb = pd.Series(Filt_Urb)
        Filt_Urb = pd.DataFrame([Filt_Urb], columns= ['CO2', 'CO', 'CH4', 'NOx as NO', 'SO2', 'PM25', 'PM10', 'TypeLetter'])
        expEF.gf_fCO2 = Filt_Urb['CO2'].values[0]
        expEF.gf_fCO = Filt_Urb['CO'].values[0]
        expEF.gf_fCH4 = Filt_Urb['CH4'].values[0]
        expEF.gf_fNOX = Filt_Urb['NOx as NO'].values[0]
        expEF.gf_fSO2 = Filt_Urb['SO2'].values[0]
        expEF.gf_fPM25 = Filt_Urb['PM25'].values[0]
        expEF.gf_fPM10 = Filt_Urb['PM10'].values[0]
    
    #For Duff EFs
    Duff_Urb =  UrbanskiEFs[UrbanskiEFs['# Cover Type'] == 'Duff RSC'].iloc[0]
    Duff_Urb = pd.Series(Duff_Urb)
    Duff_Urb = pd.DataFrame([Duff_Urb], columns= ['CO2', 'CO', 'CH4', 'NOx as NO', 'SO2', 'PM25', 'PM10', 'TypeLetter'])
    expEF.gf_dCO2 = Duff_Urb['CO2'].values[0]
    expEF.gf_dCO = Duff_Urb['CO'].values[0]
    expEF.gf_dCH4 = Duff_Urb['CH4'].values[0]
    expEF.gf_dNOX = Duff_Urb['NOx as NO'].values[0]
    expEF.gf_dSO2 = Duff_Urb['SO2'].values[0]
    expEF.gf_dPM25 = Duff_Urb['PM25'].values[0]
    expEF.gf_dPM10 = Duff_Urb['PM10'].values[0]

    #For Coarse/Woody Smoldering EFs
    Smo_Urb = UrbanskiEFs[UrbanskiEFs['# Cover Type'] == 'Woody RSC'].iloc[0]
    Smo_Urb = pd.Series(Smo_Urb)
    Smo_Urb = pd.DataFrame([Smo_Urb], columns= ['CO2', 'CO', 'CH4', 'NOx as NO', 'SO2', 'PM25', 'PM10', 'TypeLetter'])
    expEF.gf_sCO2 = Smo_Urb['CO2'].values[0]
    expEF.gf_sCO = Smo_Urb['CO'].values[0]
    expEF.gf_sCH4 = Smo_Urb['CH4'].values[0]
    expEF.gf_sNOX = Smo_Urb['NOx as NO'].values[0]
    expEF.gf_sSO2 = Smo_Urb['SO2'].values[0]
    expEF.gf_sPM25 = Smo_Urb['PM25'].values[0]
    expEF.gf_sPM10 = Smo_Urb['PM10'].values[0]

def GetUserinput_EFs(expEF: Expanded_EmissionFactor, filepath, filter_by, filter_value, Brntype, emission_mapping, skiprows):
    """
    Load and assign emission factors from a user-specified CSV file to an Expanded_EmissionFactor instance.

    This function reads emission factors from a CSV file, processes the data based on user-defined filters, and assigns the emission factors to an instance of the `Expanded_EmissionFactor` class. The function allows customization of column mappings and filtering criteria.

    Steps:
    1. Define default emission mappings if none are provided. These mappings associate standard emission names with possible column names in the CSV file.
    2. Load the CSV file, handling potential errors in case of incorrect delimiter usage.
    3. Filter the data based on the specified column and value.
    4. Clean column names to remove periods and avoid indexing issues.
    5. Check if the filtered data is empty and log a warning if no data is found.
    6. Extract emission values based on the provided emission mapping and assign these values to the `Expanded_EmissionFactor` instance attributes based on the specified burning type.

    Parameters
    ----------
    expEF : Expanded_EmissionFactor
        An instance of the `Expanded_EmissionFactor` class where emission factors will be assigned.
    filepath : str
        The path to the CSV file containing emission factors.
    filter_by : str
        The column name used to filter the data.
    filter_value : str
        The value used to filter the data in the specified column.
    Brntype : str
        The burning type which determines which emission factors to assign:
        - "F" for flaming
        - "S" for smoldering
        - "D" for duff
    emission_mapping : dict, optional
        A dictionary mapping standard emission names to possible column names in the CSV file. If None, default mappings are used.
    skiprows : int
        The number of rows to skip at the beginning of the file.

    Returns
    ------------
    None
    """
    # Load the data
    if emission_mapping is None:
        emission_mapping = {
            "CO2": ["Carbon Dioxide", "CO2", "carbon dioxide", "CO2", "co2"],
            "CO": ["Carbon Monoxide", "CO", "carbon monoxide", "co"],
            "CH4": ["Methane", "CH4", "methane", "ch4"],
            "NOx": ["Nitrogen Oxides", "NOx as NO", "NOx", "nitrogen oxides", "NOx NO", "nox"],
            "SO2": ["Sulfur Dioxide", "SO2", "sulfur dioxide", "sulphur dioxide", "SO2", "so2"],
            "PM25": ["PM2.5", "PM 2.5", "pm2.5", "PM2.5", "Particulate Matter 2.5, PM25, pm25"],
            "PM10": ["PM10", "PM 10", "pm10", "PM10", "Particulate Matter 10"]
        }
    try:
        data = pd.read_csv(filepath, sep=',', skiprows = skiprows)
    except pd.errors.ParserError:
        data = pd.read_csv(filepath, sep='\t', skiprows = skiprows)

    # Filter the data
    filtered_data = data[data[filter_by] == filter_value]
    #Get rid of periods in column names to avoid indexing errors
    filtered_data.columns = filtered_data.columns.str.strip()
    # Filter the data
  

    # Check if the filtered data is not empty
    if filtered_data.empty:
        logging.warning(f"No data found for {filter_by} = {filter_value}")
    
    # Extract emission values based on the provided emission mapping
    emission_values = {}
    for standard_name, possible_names in emission_mapping.items():
        for name in possible_names:
            if name in filtered_data.columns:
                emission_values[standard_name] = filtered_data[name].values[0]
                break
        else:
            print("Filtered Data Columns:", filtered_data.columns.tolist())
            raise ValueError(f"No column found for emission: {standard_name}")
    if Brntype ==  "F":
        expEF.gf_fCO2 = emission_values['CO2']
        expEF.gf_fCO = emission_values['CO']
        expEF.gf_fCH4 = emission_values['CH4']
        expEF.gf_fNOX = emission_values['NOx']
        expEF.gf_fSO2 = emission_values['SO2']
        expEF.gf_fPM25 = emission_values['PM25']
        expEF.gf_fPM10 = emission_values['PM10']

    elif Brntype == "S":
        expEF.gf_sCO2 = emission_values['CO2']
        expEF.gf_sCO = emission_values['CO']
        expEF.gf_sCH4 = emission_values['CH4']
        expEF.gf_sNOX = emission_values['NOx']
        expEF.gf_sSO2 = emission_values['SO2']
        expEF.gf_sPM25 = emission_values['PM25']
        expEF.gf_sPM10 = emission_values['PM10']

    elif Brntype == "D":
        expEF.gf_dCO2 = emission_values['CO2']
        expEF.gf_dCO = emission_values['CO']
        expEF.gf_dCH4 = emission_values['CH4']
        expEF.gf_dNOX = emission_values['NOx']
        expEF.gf_dSO2 = emission_values['SO2']
        expEF.gf_dPM25 = emission_values['PM25']
        expEF.gf_dPM10 = emission_values['PM10']




