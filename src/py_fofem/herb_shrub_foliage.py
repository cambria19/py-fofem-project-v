
import math
import logging
from .duff import duff_manager
from .utils import Ton_To_Mega, Mega_To_Ton, kisq_to_tpa
from .datatypes import ( FuelloadInput, e_Covergroup, e_Season, e_Region, ConOutput, PointDynamic, ConOutput)



def HSF_Mngr(flinput: FuelloadInput, con_out: ConOutput, env_var:PointDynamic):
    # Herb, Shrub, Foliage, and duff Consumtion top level function - this is everything burnup doesn't do
    # Equation numbers come from FOFEM user manual /https://www.firelab.org/sites/default/files/2021-02/FOFEM_6-7_User_Guide.pdf
    
    duff_manager(con_out, flinput, env_var)
    Calc_Herb(flinput, con_out)
    Calc_Shrub(flinput, env_var, con_out)
    Calc_CrownFoliage(flinput, con_out, env_var)
    Calc_CrownBranch(flinput, con_out, env_var)
    
    #Canopy totals
    con_out.f_CanCon = con_out.f_BraCon + con_out.f_FolCon    
    con_out.f_CanPos = con_out.f_BraPos + con_out.f_FolPos
    con_out.f_CanPre = con_out.f_BraPre + con_out.f_FolPer 

    if con_out.f_LitEq == 30: #Special case for coastal plains, normally litter is handled in burnup
        con_out.f_LitCon = (con_out.f_LitPer * flinput.f_Lit) / 100
        con_out.f_LitPos = con_out.f_LitPre - con_out.f_LitCon



#lists, array and dict required for shrub and herb consumption
#list_all_covertypes = e_Covergroup.list()
#list_all_regions = e_Region.list()
#list_all_seasons = e_Season.list()

list_all_covertypes = [e_Covergroup.SageBrush, e_Covergroup.ShrubGroup, e_Covergroup.ShrubGroupChaparral , e_Covergroup.Pocosin, e_Covergroup.Ponderosa, e_Covergroup.WhiPinHem, e_Covergroup.RedJacPin , e_Covergroup.BalBRWSpr , e_Covergroup.PinFlaWoo , e_Covergroup.GrassGroup, e_Covergroup.CoastPlain, e_Covergroup.CGNone]
list_all_seasons = [e_Season.Spring, e_Season.Summer, e_Season.Winter, e_Season.Fall]
list_all_regions = [e_Region.No_Region, e_Region.SouthEast, e_Region.InteriorWest, e_Region.PacificWest, e_Region.NorthEast] 
    
shrub_case_array = [
    #(equ, season, region, covergroup), 
    [233, e_Season.Fall, list_all_regions, e_Covergroup.SageBrush],
    [232, [e_Season.Spring, e_Season.Summer, e_Season.Winter], list_all_regions, e_Covergroup.SageBrush],
    [233, [e_Season.Spring, e_Season.Winter], e_Region.SouthEast, e_Covergroup.Pocosin],
    [235, [e_Season.Summer, e_Season.Fall], e_Region.SouthEast, e_Covergroup.Pocosin],
    [236, list_all_seasons, list_all_regions, e_Covergroup.PinFlaWoo],
    [231, list_all_seasons, list_all_regions, e_Covergroup.ShrubGroup],
    [234, list_all_seasons, e_Region.SouthEast, list_all_covertypes]
    ]

shrub_equation_dict = {
    #eq num, mulitiplication factor
     23 : 0.60,
     231 : 0.80,
     232 : 0.50,
     233 : 0.90,
     235 : 0.80,
     }

herb_equation_dict = { 
    #equ_num:  factor,
    223 : 0.9944,
    221 : 0.9,
    22 : 1  
}

def select_shrub_equ(flinput: FuelloadInput, con_out: ConOutput):
    print(list_all_seasons)
    #select the correct shrub consumption equation based on season, covergroup and region. 
    con_out.f_ShrEq = 23 #default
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
            con_out.f_ShrEq = case[0]
            break
    
        
def apply_shrub_equ(flinput: FuelloadInput, con_out: ConOutput, env_var: PointDynamic):
    #Apply the shrub consumption equation or factor
    
    for shrub_equ in shrub_equation_dict: #apply consumption factors
        if con_out.f_ShrEq == shrub_equ:        
            return flinput.f_Shrub * shrub_equation_dict[shrub_equ]
            
    if con_out.f_ShrEq == 234: # coastal plains special case
        f_Percent = Equ_234_Per(flinput, env_var, con_out)
        return flinput.f_Shrub * f_Percent
    
    if con_out.f_ShrEq == 236:  # Pine Flatwoods special case
        return PFW_Shrub_Eq236(flinput)

    

def Calc_Shrub(flinput: FuelloadInput, env_var: PointDynamic, con_out: ConOutput):
    #calculate shrub consumption in Tons Per Acre (TPA), save eq num, percent consumed, amount consumed and post burn load. 
    select_shrub_equ(flinput, con_out)
    shrub_consumed = min(max(apply_shrub_equ(flinput, con_out, env_var), 0), flinput.f_Shrub) #cannot be less than 0 or more than it started with
    
    if flinput.f_Shrub != 0:
        con_out.f_ShrPos = flinput.f_Shrub - shrub_consumed  # Post Amount
        con_out.f_ShrPer = (shrub_consumed / flinput.f_Shrub) * 100  # Percentage
    else:
        shrub_consumed = con_out.f_ShrPos = con_out.f_ShrPer = 0
        
    con_out.f_ShrCon = shrub_consumed


def Equ_234_Per(flinput: FuelloadInput, env_var:PointDynamic, con_out: ConOutput):
    # Used to predict percent shrub consumption for non-pocosin group in the southeast region.
    # Sources: Hough, W.A. 1968. Fuel consumption and fire behavior of hazard reduction burns. USDA
    # Forest Service Res. Pap. SE-36. Hough, W.A. 1978. Estimating available fuel weight consumed by
    # prescribed fires in the south. USDA Forest Service Res. Pap. SE-187.
    
    lit_load_tpa = kisq_to_tpa(flinput.f_Lit)/0.8 #undue modifications made for burnup
    duff_load_tpa = kisq_to_tpa(flinput.f_Duff)
    dw10_tpa = kisq_to_tpa(flinput.f_DW10)
    dw1_tpa = kisq_to_tpa(flinput.f_DW1)
    
    non_shrub_load = max(lit_load_tpa + duff_load_tpa + dw1_tpa + dw10_tpa, 0)
    ajd_non_shrub_load = max(3.4958 + (.3833 * non_shrub_load) - (.0237 * env_var.dfm*100) - (5.6075 / non_shrub_load), 0)
    shrub_load = flinput.f_Shrub

    if non_shrub_load > 0 and shrub_load > 0: 
        return min(max((((3.2484 + 0.4322 * non_shrub_load + 0.6765 * shrub_load - 0.0276 * env_var.dfm*100 - 5.0796 / non_shrub_load) - ajd_non_shrub_load) / shrub_load), 0),100)
    return 0


def Calc_Herb(flinput: FuelloadInput, con_out: ConOutput):
    #calculate herb consumption in Tons Per Acre (TPA), save equation number, amount consumed, percent consumed and post burn load
    
    select_herb_equ(flinput, con_out)
    herb_consumed = min(max(apply_herb_equ(flinput, con_out), 0), flinput.f_Herb)

    if flinput.f_Herb != 0:
        con_out.f_HerPos = flinput.f_Herb - herb_consumed  # Post Amount
        con_out.f_HerPer = (herb_consumed / flinput.f_Herb) * 100  # Percentage
    else:
        herb_consumed = con_out.f_HerPos = con_out.f_HerPer = 0
    con_out.f_HerCon = herb_consumed

def select_herb_equ(flinput: FuelloadInput, con_out: ConOutput):
    #select the herbacious consumption equation based on region, covergroup and season
    if flinput.covergroup == e_Covergroup.PinFlaWoo:  # Pine Flatwoods
        con_out.f_HerEq = 223
    elif flinput.region == e_Region.SouthEast: 
        con_out.f_HerEq = 222
    elif flinput.covergroup == e_Covergroup.GrassGroup and flinput.season == e_Season.Spring:
        con_out.f_HerEq = 221
    else:
        con_out.f_HerEq = 22
        
def apply_herb_equ(flinput: FuelloadInput, con_out: ConOutput):
    if con_out.f_HerEq == 222:
        return Herb_Eq222(flinput)

    for herb_equ in herb_equation_dict:
        if con_out.f_HerEq == herb_equ:
            return flinput.f_Herb * herb_equation_dict[herb_equ]
        else:
            logging.warning("No herb equation")
    
def Herb_Eq222(flinput: FuelloadInput):
    #Used to predict herbacious consumption in the southeast non coastal plains fuelbeds
    return -0.059 + (0.004 * flinput.f_Lit) + (0.917 * flinput.f_Herb)



def Calc_CrownBranch(flinput: FuelloadInput, con_out: ConOutput, env_var: PointDynamic):
    #calculate crown branch consumption in Tons Per Acre (TPA). Save percent consumed, amount consumed, and post burn load.

    f = env_var.f_Pc_CroBrn / 100  
    crownbr_consumed = flinput.f_CroBra * 0.50 * f  

    if flinput.f_CroBra != 0: 
        con_out.f_BraPos = flinput.f_CroBra - crownbr_consumed  # Post Amount
        con_out.f_BraPer = (crownbr_consumed / flinput.f_CroBra) * 100  # percent
    else:
        crownbr_consumed = con_out.f_BraPos = con_out.f_BraPer = 0
    con_out.f_BraCon = crownbr_consumed
    

def Calc_CrownFoliage(flinput: FuelloadInput, con_out: ConOutput, env_var: PointDynamic):
    #calculate crown foliage consumption in Tons Per Acre (TPA). Save percent consumed, amount consumed, and post burn load.
    if flinput.f_CroFol == 0:  # No Crn Folag to start with
        con_out.f_FolCon = 0  
        con_out.f_FolPer = 0  
    else:
        f = env_var.f_Pc_CroBrn / 100  # % Crown Burn that will burn
        con_out.f_FolCon = flinput.f_CroFol * f  # amount consumed
        con_out.f_FolPos = flinput.f_CroFol - con_out.f_FolCon  # Post Amount
        con_out.f_FolPer = env_var.f_Pc_CroBrn  # percent
        

def PFW_Shrub_Eq236(flinput: FuelloadInput):
    # Shrub Consumption equation for pine flatwoods in the southeast
    # Equation uses megagrams per hectares, but loads get passed in as TPA

    load_mgperha = Ton_To_Mega(flinput.f_Shrub)  # Tons per acre --> megagrams per hectare
    if flinput.season == e_Season.Summer or flinput.season == e_Season.Spring:
        season = 1.0
    else:
        season = 0

    log_load = math.log(load_mgperha)
    amount_consumed = math.exp(-0.1889 + (0.9049 * log_load) + (0.0676 * season))

    return min(Mega_To_Ton(amount_consumed), flinput.f_Shrub)  # Convert back to Tons per acre

def PFW_Litter_Eq997(load, moist):
    # Litter Consumption equation for pine flatwoods in the southeast
    # Equation uses megagrams per hectares, but loads get passed in as TPA

    Load = Ton_To_Mega(load)  # Megagrams per hectare
    amount_consumed = (0.2871 + (0.914 * math.sqrt(Load)) - (0.0101 * moist))**2  
    return min(Mega_To_Ton(amount_consumed), load)  # Convert back to Tons per acre
    
