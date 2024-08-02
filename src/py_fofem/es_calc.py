import logging
import numpy as np
import pandas as pd

from .datatypes import SigmaVals, GlobalStatic, Consumption, Emission, ConOutput, ComponentInteraction, FuelloadInput, EmissionFactor, Expanded_EmissionFactor, e_expEF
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


"""
Name: FIC_Put
Desc: for the current time step save each components info
       The emission function can then see if an individual
       component went up in flame or smolder
"""

def populate_fic(sigma, dry_density, component_fireintensity, local_fireintensity, component_con_noduff, combustion_phase, fi_class):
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
        


"""
Name: FIC_Percent
Desc: Calculates the percent of consumption that occured as smoldering
"""


def get_tot_smocon(fi_class):
    amount_consumed_smo = 0
    amount_consumed_fla = 0  

    for i, sigma in enumerate(fi_class.sigma):
        if sigma < 0:
            break
        if fi_class.combustion_phase[i] == "S":
            amount_consumed_smo += fi_class.component_con_noduff[i]
        elif fi_class.combustion_phase[i] == "F":
            amount_consumed_fla += fi_class.component_con_noduff[i]

    amount_consumed = amount_consumed_smo + amount_consumed_fla
    percent_smocon = amount_consumed_smo / amount_consumed if amount_consumed != 0 else 0
    return percent_smocon

"""            
Name: SetComponents
 Desc: Return the amount of 1000k ( 3+ inch) that is consumed
        for each time step.
       This is done by getting and saving the remaining fuel
        loads at everytime step and take the difference from
        the current remaining fuel loads.
 Note-1: fuel compenent stuff is kept in a big arrary for
         the simulation, there seems to be more than one
         entry for a component, and the loc(x,x) functions 
         determines where they are.
 Note-2: We determine what is 3+ wood by looking at the the sigma
         array which is the SAV Surface Area to Volume ratio, 
         the entries correspond to the fuel load array
         I need to add a slight amount to the 3+ SAV to get it
         to do the compare right, probaby due to it being a 
         double to float compare or something like that
 Note-3: Figure out the burn out time by taking diff of last remaining 
         load and current that gives us a consumed amount, then we keep 
         saving the current time as long as there is a consumed amount, 
         so the time represents the last time we had something consumed, 

 Things to keep in mind:
       burnup simimulation itself only does lit,1,10,100 and 1000k fuels
        so we don't deal with duff, herb, shrb, foli branch here
       the only fuel components we'll see here are the ones loaded
        into burnup, so if there was no 100 Hr fuels inputed than
        we won't see any here.
   In: iS_Init.....1 to init, this must be done before any
                   burnup time step is done
  Out: af_TPA......consumed amount in tons per acre 
                   This is done for local_fireintensity
  Ret: the consumed amount in burnup units, Kg Sq m
"""

    
def save_consumed_amounts(all_fuels:list, interactions:ComponentInteraction, con:Consumption, flinput:FuelloadInput, s_FIC:FireIntensityClass, d_Time:int):
    sigma_vals = SigmaVals()
    interaction_index = 0
    amount_consumed_1k = 0
    tot_con_1k_tpa = 0
    
    con.reset_con_per_dt()
    
    for i, fuel_component in enumerate(all_fuels): #loop through fuel components

        row_length = i + 2  #each 'row' contains i+2 elements (i+1 elements plus 'alone' element)
        con.current_loads[i] = sum(interactions.WOO[interaction_index : interaction_index + row_length])
        con.current_cons[i] = con.last_loads[i] - con.current_loads[i] #take difference sine last timestep to get acount consumed this timestep

        if con.current_cons[i] > 0:
            con.time_out = np.append(con.time_out, d_Time)
        con.current_cons[i] = con.last_loads[i] - con.current_loads[i] #take difference sine last timestep to get acount consumed this timestep

        if fuel_component.sigma == sigma_vals.sigma_lit:
            flinput.litter += con.current_loads[i]
            con.lit_con += con.current_cons[i]
            con.percent_litsmo = get_percent_smoldering(sigma_vals.sigma_lit, s_FIC)
        elif fuel_component.sigma == sigma_vals.sigma_dw100:
            flinput.dw100 += con.last_loads[i]
            con.dw100_con += con.current_cons[i]
            con.percent_dw100smo = get_percent_smoldering(sigma_vals.sigma_dw100, s_FIC)
        elif fuel_component.sigma == sigma_vals.sigma_dw10:
            flinput.dw10 += con.last_loads[i]
            con.dw10_con += con.current_cons[i]
            con.percent_dw10smo = get_percent_smoldering(sigma_vals.sigma_dw10, s_FIC)
        elif fuel_component.sigma == sigma_vals.sigma_dw1:
            flinput.dw1 += con.last_loads[i]
            con.dw1_con += con.current_cons[i]
            con.percent_dw1smo = get_percent_smoldering(sigma_vals.sigma_dw1, s_FIC)
        else:
            fuel_component.sigma <= sigma_vals.sigma_dw3_6
            flinput.dw20_rot += con.last_loads[i]
            con.dw1k_con += con.current_cons[i]
            con.percent_dw1ksmo = get_percent_smoldering(fuel_component.sigma, s_FIC)
            
            


        if fuel_component.sigma <= sigma_vals.sigma_dw3_6:
            amount_consumed_1k += con.current_cons[i]
        amount_consumed_1k_tpa = kgsq_to_tpa(amount_consumed_1k)
        con.tot_con_tpa += amount_consumed_1k_tpa
        tot_con_1k_tpa += amount_consumed_1k_tpa

        # calc total wood lit consumed in smoldering
        con.percent_dwsmo = get_tot_smocon(s_FIC)

        con.last_loads[i] = con.current_loads[i]
        interaction_index = interaction_index + row_length

    return amount_consumed_1k

 


#
# Name: ES_FlaSmo
# Desc: Total up consumed amounts of smolder and flame, save to
#  out: af_Smo...1,10,100, lit
#       af_Fla...1,10,100, lit
#       af_1kSmo...1000 hr smolder
#       af_1kFla...1000 hr flaming


def ES_FlaSmo(con: Consumption):
    f, s = 0, 0

    s += con.lit_con * con.percent_litsmo
    f += con.lit_con * (1.0 - con.percent_litsmo)

    s += con.dw1_con * con.percent_dw1smo
    f += con.dw1_con * (1.0 - con.percent_dw1smo)

    s += con.dw10_con * con.percent_dw10smo
    f += con.dw10_con * (1.0 - con.percent_dw10smo)

    s += con.dw100_con * con.percent_dw100smo
    f += con.dw100_con * (1.0 - con.percent_dw100smo)

    con.con_smo_1k = con.dw1k_con * con.percent_dw1ksmo
    con.con_fla_1k = con.dw1k_con * (1.0 - con.percent_dw1ksmo)

    con.con_smo_small = s
    con.con_fla_small = f 

# Name: ES_Calc
# -----> Revised 8-25-18
#        Stopped using d_pcSmo (from FireIntensity()) and started using the
#        individual fuel component flame/smolder info acquired in
#        FireIntensity
# Desc: Calculate the Emissions and save totals (keeps running totals)
#       This function gets called for each time step.
#       The amounts and totals are put in the ES (Emission Struct)
# NOTE: The ES struct has to be initialized 'ES_Init' function before
#        using so final total variables in the struct get zero'd
#
#
# Note-2: 8-20-18 start using the percent smoldering calculated from the
#          individual consumed amounts - insted of values passed into
#          this function
# Note-3: Looking at the indivual component loads and the Wood Liter amount
#         coming into this function (both from FireIntensity) seem to be
#         the same, but using the indivual amounts is a better reflection
#         or whats in flaming or smolder, verse the overall percent
#         smoldering that gets passed in here
# NOTE: input consumed amounts are ---> Kilograms per square meter
#       emissions are calculated ----> Grams per square meter
#
#   In: d_WooLit.....Wood and Litter consumed for current time step
#
#       d_Duff.......Duff consumed for current time step
#       d_HSFB.......Herb,Shrub,Foliage,Branch, comsumed amounts
#
# NOTE: Not Used with new revised procedure
#       d_pcSmo......percent of Wood/Litter load that was consumed by
#                     smoldering
#
#       d_time.......time in seconds of time step, 60,75,90, etc..
# In/Out: a_ES........The emission amounts for the time step are placed
#                      in here, also they are added to the running totals
#                      that are alss in this struct
#  Ret: 1 OK - 0 Error

# Name: ES_Calc
def es_calc(con:Consumption, emi:Emission, ef: EmissionFactor, interactions: ComponentInteraction, flinput: FuelloadInput, con_out:ConOutput, all_fuels, s_FIC, d_DuffCon, d_HSFB, time):

    d_Coarse = save_consumed_amounts(all_fuels, interactions, con, flinput, s_FIC, time)
#/* Get wood lit consumed in smolder and Flame */
# f_SmoWL, f_FlaWL, f_Smo1k, f_Fla1k = ES_FlaSmo(con)
#/* 8-20-18 - See Note-2 above */ 
    Smocon = [ ]
    Flacon = [ ]
    d_pcSmo = con.percent_dwsmo 
    d_pcFla = 1.0 - d_pcSmo                 #/* % Consmd Flam, see Note-1  */
    con.smo_per = d_pcSmo

    ES_FlaSmo(con) 
    # d_FlaCon = con.con_fla_small + con.con_fla_1k + d_HSFB 
    # d_SmoCon = con.con_smo_small + con.con_smo_1k + d_DuffCon

    # con.con_fla = d_FlaCon = np.array([Flacon])
    # con.con_smo = d_SmoCon = np.array([Smocon])
    con.con_fla = con.con_fla_small + con.con_fla_1k + d_HSFB 
    con.con_smo = con.con_smo_small + con.con_smo_1k + d_DuffCon

    Flacon = np.array([con.con_fla])  # Assuming Flacon is to store d_FlaCon values
    Smocon = np.array([con.con_smo])  # Assuming Smocon is to store d_SmoCon values


    con.duff_con = d_DuffCon
    con.hsfb_con = d_HSFB

    # Consumed Running totals for Flame and Smoldering
    con_out.fla_con = sum(np.array([Flacon]))
    con_out.smo_con = sum(np.array([Smocon]))
    con_out.duff_con += d_DuffCon
    con_out.hsfb_con += d_HSFB
    
    #save last timestep with consumed amounts
    if con.con_fla > 0.00001:
        con_out.fla_duration = time   
    if con.con_smo > 0.00001:
        con_out.smo_duration = time

    #Emissions each time step 
    emi.d_PM25F = ef.d_pm25f * con.con_fla
    emi.d_PM10F = ef.d_pm10f * con.con_fla
    emi.d_CH4F  = ef.d_ch4f  * con.con_fla
    emi.d_CO2F  = ef.d_co2f  * con.con_fla
    emi.d_COF   = ef.d_cof   * con.con_fla
    emi.d_NOXF  = ef.d_noxf  * con.con_fla
    emi.d_SO2F  = ef.d_so2f  * con.con_fla
                                    
    emi.d_PM25S = ef.d_pm25s * con.con_smo
    emi.d_PM10S = ef.d_pm10s * con.con_smo
    emi.d_CH4S  = ef.d_ch4s  * con.con_smo
    emi.d_CO2S  = ef.d_co2s  * con.con_smo
    emi.d_COS   = ef.d_cos   * con.con_smo
    emi.d_NOXS  = ef.d_noxs  * con.con_smo
    emi.d_SO2S  = ef.d_so2s  * con.con_smo  

    #Just Duff - NOTE the above smoldering emission INCLUDE duff */
    emi.d_PM25S_Duff = ef.d_pm25s * con.duff_con
    emi.d_PM10S_Duff = ef.d_pm10s * con.duff_con 
    emi.d_CH4S_Duff  = ef.d_ch4s  * con.duff_con
    emi.d_CO2S_Duff  = ef.d_co2s  * con.duff_con
    emi.d_COS_Duff   = ef.d_cos   * con.duff_con
    emi.d_NOXS_Duff  = ef.d_noxs  * con.duff_con
    emi.d_SO2S_Duff  = ef.d_so2s  * con.duff_con

    #Emissions each time step - combined flame + smolder */
    emi.d_PM25 = emi.d_PM25F + emi.d_PM25S
    emi.d_PM10 = emi.d_PM10F + emi.d_PM10S
    emi.d_CH4  = emi.d_CH4F  + emi.d_CH4S
    emi.d_CO2  = emi.d_CO2F  + emi.d_CO2S
    emi.d_CO   = emi.d_COF   + emi.d_COS  
    emi.d_NOX  = emi.d_NOXF  + emi.d_NOXS 
    emi.d_SO2  = emi.d_SO2F  + emi.d_SO2S 

    #Emission Running Totals for Flame & Smoldering.....................................  */
    emi.dN_PM25F +=  emi.d_PM25F
    emi.dN_PM10F +=  emi.d_PM10F
    emi.dN_CH4F  +=  emi.d_CH4F 
    emi.dN_CO2F  +=  emi.d_CO2F 
    emi.dN_COF   +=  emi.d_COF  
    emi.dN_NOXF  +=  emi.d_NOXF 
    emi.dN_SO2F  +=  emi.d_SO2F 
                                    
    emi.dN_PM25S +=  emi.d_PM25S
    emi.dN_PM10S +=  emi.d_PM10S
    emi.dN_CH4S  +=  emi.d_CH4S
    emi.dN_CO2S  +=  emi.d_CO2S 
    emi.dN_COS   +=  emi.d_COS  
    emi.dN_NOXS  +=  emi.d_NOXS 
    emi.dN_SO2S  +=  emi.d_SO2S 

    #Emission Run Total for JUST DUFF - NOTE above Smolder includes Duff */
    emi.dN_PM25S_Duff   +=   emi.d_PM25S_Duff 
    emi.dN_PM10S_Duff   +=   emi.d_PM10S_Duff 
    emi.dN_CH4S_Duff    +=   emi.d_CH4S_Duff  
    emi.dN_CO2S_Duff    +=   emi.d_CO2S_Duff  
    emi.dN_COS_Duff     +=   emi.d_COS_Duff   
    emi.dN_NOXS_Duff    +=   emi.d_NOXS_Duff  
    emi.dN_SO2S_Duff    +=   emi.d_SO2S_Duff  

#*** New Emission System (NES)
# * Name: FOF_NES.cpp
# * Desc: New Emission System
# *       The new emission system contains the extensive list of emission factors
# *       and replace the original way we did emssions 
# * NOTES about the input file
# *       The file format has to be exact
# *       Note the 1st row, 1st column is blank, just the lone comma followed by ##
# *       The first 8 componets need to be as shown below they are the major ones that
# *       FOFEM deals with, after these the others can come in any order becuase
# *       they will be tied to the text names in the column headings 
# *       I do some checks in the code to make sure the format is correct, if it's not
# *       the program will pop up a message the first time it tries to use it and the file
# *       will need to be fixed
# *       Don't use any blank lines in the first portion of the file, at this point i'm not
# *        sure if we'll use the descriptions on the end of the file and if there will be
# *        any blanks lines there 
# *       File Format......
# *          ,##,Carbon Dioxide,Carbon Monoxide,Methane,Nitrogen Oxides,Ammonia,Sulfur Dioxide,PM2.5 ,PM10, ......  
# *          Group #,# Cover Type,CO2,CO,CH4,NOx as NO,NH3,SO2,PM2.5 ,PM10. ........
# *          1,Southeastern Forest,1703,76,2.32,1.70,0.14,1.06,12.58,14.8, .......
# *
# * SPECIAL NOTES 
# *      > Smoldering Emission Factor records are indentified by the 
# *        "RSC" text found in their Cover Type Name. 
# *      >             
# *
# * Date: 7-30-14
 
#Default Urbanski STFS emissions used are for the Western Forest - Rx (prescribed fire) cover type
def GetUrbanski_EFs(expEF: Expanded_EmissionFactor, x, Covtype):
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
###
### Type: specify flaming, smoldering, or duff EFs by "F","S", or "D"
def GetUserinput_EFs(expEF: Expanded_EmissionFactor, filepath, filter_by, filter_value, Brntype, emission_mapping, skiprows):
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


    # root_ext = os.path.splitext(filepath) 
    # if root_ext == ".csv": 
    #     #For Flaming EFs
    #     df = pd.read_csv(filepath, sep = ",")
    #     filtered_row = df.iloc[""]
    #     column_names = df.iloc[0].tolist()
    #     for index, row_value in filtered_row.iteritems():
    #         objects.extend(create_objects_from_row(row_value, column_names))
    #     return objects
    
    #     #For Smoldering EFs
    #     #For Duff EFs

    # elif root_ext == ".txt":
    #     pd.read_csv(filepath)
    #     #For Flaming EFs
    #     #For Smoldering EFs
    #     #For Duff EFs

     
#  Name: ES_Calc_NEW
# * Desc: Expanded Emissions
# * NOTE: Revised Aug 25 2018
# *       Flame and Smolder point is now based on the indiviual fuel compoents 
# *       flame/smolder point decission in the FireIntensity() function.
# *       Previously, all small wood/lit was flame/residual smolder, 1k had
# *       to be over 15 kw/m2 for flaming    
# * NOTE: Python: Urbanski EFs coming from GetUrbanski_EFs function      
def ES_Calc_New(con:Consumption, con_out:ConOutput, emi:Emission, expef: Expanded_EmissionFactor, flinput: FuelloadInput, interactions: ComponentInteraction, all_fuels, s_FIC, d_DuffCon, d_HSFB , d_Time):
    #set individual wood and lit fuel loads and percent smolder
    d_Coarse =  save_consumed_amounts(all_fuels, interactions, con, flinput, s_FIC, d_Time)

    Smocon = [ ]
    Flacon = [ ]
    # get wood lit consumed in smolder and flame
    ES_FlaSmo(con)

    # d_DuffCon = con.d_DuffCon
    # d_HSFBCon = con.d_HSFBCon
    d_Flame = con.con_fla_small + con.con_fla_1k + d_HSFB 
    d_Smolder = con.con_smo_small + con.con_smo_1k + d_DuffCon

    # logging.debug("d_Flame is" + str(d_Flame) + "d_Smolder is" + str(d_Smolder))
    # logging.debug("count is " + str(con.dN_count))

    #/* Clear all the Single Step totals */
    emi.d_PM25 = emi.d_PM25F = emi.d_PM25S = 0
    emi.d_CH4 = emi.d_CH4F = emi.d_CH4S = 0
    emi.d_CO = emi.d_COF = emi.d_COS = 0
    emi.d_CO2 = emi.d_CO2F = emi.d_CO2S = 0
    emi.d_PM10 = emi.d_PM10F = emi.d_PM10S = 0
    emi.d_NOX = emi.d_NOXF = emi.d_NOXS = 0
    emi.d_SO2 = emi.d_SO2F = emi.d_SO2S = 0
    # calc emissions

    emi.d_PM25 += expef.gf_fPM25 * d_Flame  # flaming
    emi.d_CH4 += expef.gf_fCH4 * d_Flame
    emi.d_CO += expef.gf_fCO * d_Flame
    emi.d_CO2 += expef.gf_fCO2 * d_Flame
    emi.d_PM10 += expef.gf_fPM10 * d_Flame
    emi.d_NOX += expef.gf_fNOX * d_Flame
    emi.d_SO2 += expef.gf_fSO2 * d_Flame

    emi.d_PM25F = expef.gf_fPM25 * d_Flame
    emi.d_CH4F = expef.gf_fCH4 * d_Flame
    emi.d_COF = expef.gf_fCO * d_Flame
    emi.d_CO2F = expef.gf_fCO2 * d_Flame
    emi.d_PM10F = expef.gf_fPM10 * d_Flame
    emi.d_NOXF = expef.gf_fNOX * d_Flame
    emi.d_SO2F = expef.gf_fSO2 * d_Flame

    emi.dN_PM25F += expef.gf_fPM25 * d_Flame
    emi.dN_CH4F += expef.gf_fCH4 * d_Flame
    emi.dN_COF += expef.gf_fCO * d_Flame
    emi.dN_CO2F += expef.gf_fCO2 * d_Flame
    emi.dN_PM10F += expef.gf_fPM10 * d_Flame
    emi.dN_NOXF += expef.gf_fNOX * d_Flame
    emi.dN_SO2F += expef.gf_fSO2 * d_Flame

    # Do  Sm1000 Hr - small wood liter smoldering emiss factors - consumed
    emi.d_PM25 += expef.gf_sPM25 * d_Smolder
    emi.d_CH4 += expef.gf_sCH4 * d_Smolder
    emi.d_CO += expef.gf_sCO * d_Smolder
    emi.d_CO2 += expef.gf_sCO2 * d_Smolder
    emi.d_PM10 += expef.gf_sPM10 * d_Smolder
    emi.d_NOX += expef.gf_sNOX * d_Smolder
    emi.d_SO2 += expef.gf_sSO2 * d_Smolder

    emi.d_PM25S += expef.gf_sPM25 * d_Smolder
    emi.d_CH4S += expef.gf_sCH4 * d_Smolder
    emi.d_COS += expef.gf_sCO * d_Smolder
    emi.d_CO2S += expef.gf_sCO2 * d_Smolder
    emi.d_PM10S += expef.gf_sPM10 * d_Smolder
    emi.d_NOXS += expef.gf_sNOX * d_Smolder
    emi.d_SO2S += expef.gf_sSO2 * d_Smolder

    emi.dN_PM25S += expef.gf_sPM25 * d_Smolder
    emi.dN_CH4S += expef.gf_sCH4 * d_Smolder
    emi.dN_COS += expef.gf_sCO * d_Smolder
    emi.dN_CO2S += expef.gf_sCO2 * d_Smolder
    emi.dN_PM10S += expef.gf_sPM10 * d_Smolder
    emi.dN_NOXS += expef.gf_sNOX * d_Smolder
    emi.dN_SO2S += expef.gf_sSO2 * d_Smolder

    #Duff - uses its own duff emssion factors, Duff always go to smolder  */
    emi.d_PM25  += expef.gf_dPM25 * d_DuffCon    # add to combined total emis (fla smo duff)
    emi.d_CH4   += expef.gf_dCH4  * d_DuffCon
    emi.d_CO    += expef.gf_dCO   * d_DuffCon
    emi.d_CO2   +=  expef.gf_dCO2  * d_DuffCon
    emi.d_PM10  +=  expef.gf_dPM10 * d_DuffCon
    emi.d_NOX   +=  expef.gf_dNOX  * d_DuffCon
    emi.d_SO2   +=  expef.gf_dSO2  * d_DuffCon
    
    emi.d_PM25S +=  expef.gf_dPM25 * d_DuffCon   #add it to the smolder amount 
    emi.d_CH4S  +=  expef.gf_dCH4  * d_DuffCon
    emi.d_COS   +=  expef.gf_dCO   * d_DuffCon
    emi.d_CO2S  +=  expef.gf_dCO2  * d_DuffCon
    emi.d_PM10S +=  expef.gf_dPM10 * d_DuffCon
    emi.d_NOXS  +=  expef.gf_dNOX  * d_DuffCon
    emi.d_SO2S  +=  expef.gf_dSO2  * d_DuffCon

    emi.dN_PM25S +=  expef.gf_dPM25 * d_DuffCon    #add to final totals  
    emi.dN_CH4S  +=  expef.gf_dCH4  * d_DuffCon
    emi.dN_COS   +=  expef.gf_dCO   * d_DuffCon
    emi.dN_CO2S  +=  expef.gf_dCO2  * d_DuffCon
    emi.dN_PM10S +=  expef.gf_dPM10 * d_DuffCon
    emi.dN_NOXS  +=  expef.gf_dNOX  * d_DuffCon

    emi.dN_Cnt = emi.dN_Cnt + 1

    # consumed running totals
    con.con_fla = d_Flame = np.array([Flacon])
    con.con_smo = d_Smolder = np.array([Smocon])
    con.duff_con = d_DuffCon
    con.hsfb_con = d_HSFB

    # Consumed Running totals for Flame and Smoldering
    con_out.fla_con = sum(np.array([Flacon]))
    con_out.smo_con = sum(np.array([Smocon]))
    con_out.duff_con += d_DuffCon
    con_out.hsfb_con += d_HSFB


    # # save last timestep with consumed amount
    # if f_FireInt > sim_params.gf_CriInt:
    #     if con.d_FlaCon > 0.00001:
    #         conout.f_FlaDur = d_Time
    # if conout.f_SmoDur > 0.0001:
    #     conout.f_SmoDur = d_Time
    # logging.info("last time step with consumed amount " + str(d_Time))
