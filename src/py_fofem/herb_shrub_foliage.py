
import math
import logging
from .duff import duff_manager
from .utils import Ton_To_Mega, Mega_To_Ton, kgsq_to_tpa
from .datatypes import FuelloadInput, e_Covergroup, e_Season, e_Region, ConOutput, PointDynamic, ConOutput



def hsf_manager(flinput: FuelloadInput, con_out: ConOutput, env_var:PointDynamic):
    """
    Herb, Shrub, Foliage, and duff consumption top level function - this is everything burnup doesn't do.
    Equation numbers come from FOFEM user manual /https://www.firelab.org/sites/default/files/2021-02/FOFEM_6-7_User_Guide.pdf

    Parameters
    ----------
    flinput : FuelloadInput
        An instance of the FuelloadInput class, containing the fuel load input data.
    con_out : ConOutput
        An instance of the ConOutput class, containing the consumption output data.
    env_var : PointDynamic
        An instance of the PointDynamic class, containing the environmental variables.
    """
    duff_manager(con_out, flinput, env_var)
    calc_herb_con(flinput, con_out)
    calc_shrub_con(flinput, env_var, con_out)
    calc_foliage_con(flinput, con_out, env_var)
    calc_branch_con(flinput, con_out, env_var)
    
    if con_out.herb_pre > 0 or con_out.shrub_pre > 0:
        con_out.hershr_per = (con_out.herb_con + con_out.shrub_con)/(con_out.herb_pre + con_out.shrub_pre) * 100
    #Canopy totals
    con_out.canopy_con = con_out.branch_con + con_out.foliage_con    
    con_out.canopy_post = con_out.branch_post + con_out.foliage_post
    con_out.canopy_pre = con_out.branch_pre + con_out.foliage_per 

    if con_out.lit_eq == 30: #Special case for coastal plains, normally litter is handled in burnup
        con_out.lit_con = (con_out.lit_per * flinput.litter) / 100
        con_out.lit_post = con_out.lit_pre - con_out.lit_con
        

def select_shrub_equ(flinput: FuelloadInput, con_out: ConOutput):
    """
    Select the correct shrub consumption equation based on season, covergroup and region.

    Parameters
    ----------
    flinput : FuelloadInput
        An instance of the FuelloadInput class, containing the initial fuel load inputs.
    con_out : ConOutput
        An instance of the ConOutput class, containing the pre and post burn fuel loads.
    """
    
    #lists, array and dict required for shrub and herb consumption
    list_all_covertypes = e_Covergroup.list()
    list_all_regions = e_Region.list()
    list_all_seasons = e_Season.list()
        
    shrub_case_array = [
        #(equ, season, region, covergroup), 
        [233, e_Season.Fall.name, list_all_regions, e_Covergroup.SageBrush.name],
        [232, [e_Season.Spring.name, e_Season.Summer.name, e_Season.Winter.name], list_all_regions, e_Covergroup.SageBrush.name],
        [233, [e_Season.Spring.name, e_Season.Winter.name], e_Region.SouthEast.value, e_Covergroup.Pocosin.name],
        [235, [e_Season.Summer.name, e_Season.Fall.name], e_Region.SouthEast.value, e_Covergroup.Pocosin.name],
        [236, list_all_seasons, list_all_regions, e_Covergroup.PinFlaWoo.name],
        [231, list_all_seasons, list_all_regions, e_Covergroup.ShrubGroup.name],
        [234, list_all_seasons, e_Region.SouthEast.value, list_all_covertypes]
    ]
    
    con_out.shrub_eq = 23 #default
    keys = [flinput.season, flinput.region, flinput.covergroup]
    for case in shrub_case_array: #loop through cases that determine which shrub equation number to use
        case_found = 1
        for key, case_entry in zip(keys, case[1:]): 
            if(type(case_entry) != list): #check if case entry is a list (ie multiple possible seasons, regions or cgs)
                case_entry = [case_entry] 
            if(not key in case_entry): #check if keys (season, region, and covergroup) match a case entry
                case_found = 0
                break
        if(case_found): #set equation number if case found
            con_out.shrub_eq = case[0]
            break
    
        
def apply_shrub_equ(flinput: FuelloadInput, con_out: ConOutput, env_var: PointDynamic):
    """
    Apply the shrub consumption equation or factor.

    Parameters
    ----------
    flinput : FuelloadInput
        An instance of the FuelloadInput class, containing the initial fuel load inputs.
    con_out : ConOutput
        An instance of the ConOutput class, containing the pre and post burn fuel loads.
    env_var : PointDynamic
        An instance of the PointDynamic class, containing the environmental variables at a specific point in time.

    Returns
    -------
    float
        The amount of shrub consumed.
    """
    
    shrub_equation_dict = {
        #eq num, mulitiplication factor
        23 : 0.60,
        231 : 0.80,
        232 : 0.50,
        233 : 0.90,
        235 : 0.80,
    }
    
    for shrub_equ in shrub_equation_dict: #apply consumption factors
        if con_out.shrub_eq == shrub_equ:        
            return flinput.shrub * shrub_equation_dict[shrub_equ]
            
    if con_out.shrub_eq == 234: # coastal plains special case
        percent_con = Equ_234_Per(flinput, env_var)
        return flinput.shrub * percent_con
    
    if con_out.shrub_eq == 236:  # Pine Flatwoods special case
        return PFW_Shrub_Eq236(flinput)
    
    if con_out.shrub_eq == 0: #no equation
        logging.warning("No shrub equation found")

def calc_shrub_con(flinput: FuelloadInput, env_var: PointDynamic, con_out: ConOutput):
    """
    Calculate shrub consumption in Tons Per Acre (TPA), save equation number, percent consumed, amount consumed and post burn load.

    Parameters
    ----------
    flinput : FuelloadInput
        An instance of the FuelloadInput class, containing the initial fuel load inputs.
    env_var : PointDynamic
        An instance of the PointDynamic class, containing the environmental variables at a specific point in time.
    con_out : ConOutput
        An instance of the ConOutput class, containing the pre and post burn fuel loads.
    """
    select_shrub_equ(flinput, con_out)
    shrub_consumed = min(max(apply_shrub_equ(flinput, con_out, env_var), 0), flinput.shrub) #cannot be less than 0 or more than it started with
    
    if flinput.shrub != 0:
        con_out.shrub_post = flinput.shrub - shrub_consumed  # Post Amount
        con_out.shrub_per = (shrub_consumed / flinput.shrub) * 100  # Percentage
    else:
        shrub_consumed = con_out.shrub_post = con_out.shrub_per = 0
        
    con_out.shrub_con = shrub_consumed


def Equ_234_Per(flinput: FuelloadInput, env_var:PointDynamic):
    """
    Used to predict percent shrub consumption for non-pocosin group in the southeast region.

    Parameters
    ----------
    flinput : FuelloadInput
        An instance of the FuelloadInput class, containing the initial fuel load inputs.
    env_var : PointDynamic
        An instance of the PointDynamic class, containing the environmental variables at a specific point in time.

    Returns
    -------
    float
        The percent shrub consumption.

    Notes
    -----
    Sources: Hough, W.A. 1968. Fuel consumption and fire behavior of hazard reduction burns. USDA
    Forest Service Res. Pap. SE-36. Hough, W.A. 1978. Estimating available fuel weight consumed by
    prescribed fires in the south. USDA Forest Service Res. Pap. SE-187.
    """
    
    lit_load_tpa = kgsq_to_tpa(flinput.litter)/0.8 #undue modifications made for burnup
    duff_load_tpa = kgsq_to_tpa(flinput.duff)
    dw10_tpa = kgsq_to_tpa(flinput.dw10)
    dw1_tpa = kgsq_to_tpa(flinput.dw1)
    
    non_shrub_load = max(lit_load_tpa + duff_load_tpa + dw1_tpa + dw10_tpa, 0)
    if non_shrub_load != 0:
        ajd_non_shrub_load = max(3.4958 + (.3833 * non_shrub_load) - (.0237 * env_var.fmois_duff*100) - (5.6075 / non_shrub_load), 0)
    shrub_load = flinput.shrub

    if non_shrub_load > 0 and shrub_load > 0: 
        return min(max((((3.2484 + 0.4322 * non_shrub_load + 0.6765 * shrub_load - 0.0276 * env_var.fmois_duff*100 - 5.0796 / non_shrub_load) - ajd_non_shrub_load) / shrub_load), 0),100)
    return 0


def calc_herb_con(flinput: FuelloadInput, con_out: ConOutput):
    """
    Calculate herb consumption in Tons Per Acre (TPA), save equation number, amount consumed, percent consumed and post burn load.

    Parameters
    ----------
    flinput : FuelloadInput
        An instance of the FuelloadInput class, containing the initial fuel load inputs.
    con_out : ConOutput
        An instance of the ConOutput class, containing the pre and post burn fuel loads.
    """
    select_herb_equ(flinput, con_out)
    herb_consumed = min(max(apply_herb_equ(flinput, con_out), 0), flinput.herb)

    if flinput.herb != 0:
        con_out.herb_post = flinput.herb - herb_consumed  # Post Amount
        con_out.herb_per = (herb_consumed / flinput.herb) * 100  # Percentage
    else:
        herb_consumed = con_out.herb_post = con_out.herb_per = 0
    con_out.herb_con = herb_consumed


def select_herb_equ(flinput: FuelloadInput, con_out: ConOutput):
    """
    Select the herbacious consumption equation based on region, covergroup and season.

    Parameters
    ----------
    flinput : FuelloadInput
        An instance of the FuelloadInput class, containing the initial fuel load inputs.
    con_out : ConOutput
        An instance of the ConOutput class, containing the pre and post burn fuel loads.
    """
    if flinput.covergroup == e_Covergroup.PinFlaWoo.name:  # Pine Flatwoods
        con_out.herb_eq = 223
    elif flinput.region == e_Region.SouthEast.value: 
        con_out.herb_eq = 222
    elif flinput.covergroup == e_Covergroup.GrassGroup.name and flinput.season == e_Season.Spring.name:
        con_out.herb_eq = 221
    else:
        con_out.herb_eq = 22
        
def apply_herb_equ(flinput: FuelloadInput, con_out: ConOutput):
    """
    Apply the herbacious consumption equation or factor.

    Parameters
    ----------
    flinput : FuelloadInput
        An instance of the FuelloadInput class, containing the initial fuel load inputs.
    con_out : ConOutput
        An instance of the ConOutput class, containing the pre and post burn fuel loads.

    Returns
    -------
    float
        The amount of herb consumed.
    """
    
    herb_equation_dict = { 
        #equ_num:  factor,
        223 : 0.9944,
        221 : 0.9,
        22 : 1  
    }

    if con_out.herb_eq == 222:
        return Herb_Eq222(flinput)

    for herb_equ in herb_equation_dict:
        if con_out.herb_eq == herb_equ:
            return flinput.herb * herb_equation_dict[herb_equ]
        else:
            logging.warning("No herb equation found")
    
def Herb_Eq222(flinput: FuelloadInput):
    """
    Used to predict herbacious consumption in the southeast non coastal plains fuelbeds.

    Parameters
    ----------
    flinput : FuelloadInput
        An instance of the FuelloadInput class, containing the initial fuel load inputs.

    Returns
    -------
    float
        The amount of herb consumed.
    """
    lit_load_tpa = kgsq_to_tpa(flinput.litter)/0.8 #undue modifications made for burnup
    return -0.059 + (0.004 * lit_load_tpa) + (0.917 * flinput.herb)



def calc_branch_con(flinput: FuelloadInput, con_out: ConOutput, env_var: PointDynamic):
    """
    Calculate crown branch consumption in Tons Per Acre (TPA). Save percent consumed, amount consumed, and post burn load.

    Parameters
    ----------
    flinput : FuelloadInput
        An instance of the FuelloadInput class, containing the initial fuel load inputs.
    con_out : ConOutput
        An instance of the ConOutput class, containing the pre and post burn fuel loads.
    env_var : PointDynamic
        An instance of the PointDynamic class, containing the environmental variables at a specific point in time.
    """
    f = env_var.percent_crownburn / 100  
    branch_con = flinput.crown_branch * 0.50 * f  

    if flinput.crown_branch != 0: 
        con_out.branch_post = flinput.crown_branch - branch_con  # Post Amount
        con_out.branch_per = (branch_con / flinput.crown_branch) * 100  # percent
    else:
        branch_con = con_out.branch_post = con_out.branch_per = 0
    con_out.branch_con = branch_con
    

def calc_foliage_con(flinput: FuelloadInput, con_out: ConOutput, env_var: PointDynamic):
    """
    Calculate crown foliage consumption in Tons Per Acre (TPA). Save percent consumed, amount consumed, and post burn load.

    Parameters
    ----------
    flinput : FuelloadInput
        An instance of the FuelloadInput class, containing the initial fuel load inputs.
    con_out : ConOutput
        An instance of the ConOutput class, containing the pre and post burn fuel loads.
    env_var : PointDynamic
        An instance of the PointDynamic class, containing the environmental variables at a specific point in time.
    """
    if flinput.crown_foliage == 0:  # No Crn Folag to start with
        con_out.foliage_con = 0  
        con_out.foliage_per = 0  
    else:
        f = env_var.percent_crownburn / 100  # % Crown Burn that will burn
        con_out.foliage_con = flinput.crown_foliage * f  # amount consumed
        con_out.foliage_post = flinput.crown_foliage - con_out.foliage_con  # Post Amount
        con_out.foliage_per = env_var.percent_crownburn  # percent
        

def PFW_Shrub_Eq236(flinput: FuelloadInput):
    """
    Shrub Consumption equation for pine flatwoods in the southeast.
    Equation uses megagrams per hectares, but loads get passed in as TPA.

    Parameters
    ----------
    flinput : FuelloadInput
        An instance of the FuelloadInput class, containing the initial fuel load inputs.

    Returns
    -------
    float
        The amount of shrub consumed.
    """

    load_mgperha = Ton_To_Mega(flinput.shrub)  # Tons per acre --> megagrams per hectare
    if flinput.season == e_Season.Summer.name or flinput.season == e_Season.Spring.name:
        season = 1.0
    else:
        season = 0

    log_load = math.log(load_mgperha)
    amount_consumed = math.exp(-0.1889 + (0.9049 * log_load) + (0.0676 * season))

    return min(Mega_To_Ton(amount_consumed), flinput.shrub)  # Convert back to Tons per acre

def PFW_Litter_Eq997(load, moist):
    """
    Shrub Consumption equation for pine flatwoods in the southeast.
    Equation uses megagrams per hectares, but loads get passed in as TPA.

    Parameters
    ----------
    flinput : FuelloadInput
        An instance of the FuelloadInput class, containing the initial fuel load inputs.

    Returns
    -------
    float
        The amount of shrub consumed.
    """

    Load = Ton_To_Mega(load)  # Megagrams per hectare
    amount_consumed = (0.2871 + (0.914 * math.sqrt(Load)) - (0.0101 * moist))**2  
    return min(Mega_To_Ton(amount_consumed), load)  # Convert back to Tons per acre
    
