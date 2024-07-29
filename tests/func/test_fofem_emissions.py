import pytest
from cffi import FFI

from py_fofem.datatypes import *
from py_fofem.run_fofem import main, set_env_var, build_fuelbed, save_inital_load
from py_fofem.herb_shrub_foliage import hsf_manager
from py_fofem.burnup import brn_run
from py_fofem.utils import tpa_to_kisq
from py_fofem.es_calc import FIC
import pkg_resources



#make an FFI object
ffi = FFI()

#FFI-style headers - these files describe functions in ffi c-like format.
headers_directory = "tests/ffi_headers"
header_paths = [f"{headers_directory}/spatial_cffi_structs.cffih", f"{headers_directory}/spatial_cffi_funcs.cffih"]


for path in header_paths:
    with open(path, 'r') as myfile:
        source = myfile.read()
        ffi.cdef(source)
        
#ffi.cdef("int myfunc(int input, int *output);")
#TODO: make sure that dylib filenames are always correct
#path_dylib_fofem = "tests/fofem/build/libfofem_debug_c.dylib"
path_dylib_fofem = "tests/SpatialFOFEM/build/libspatialfofem_debug_c.dylib"
c_fofem_lib = ffi.dlopen('tests/SpatialFOFEM/build/libspatialfofem_debug_c.dylib')

#test burn_run

fuel_moistures1 = [0.15,  0.12,  0.10,  0.08, 0.1, 0.40] #mois_1kh, mois_100h, mois_10h, mois_1h, mois_lit, mois_duff
fuel_moistures2 = [0.1,  0.1,  0.1,  0.05, 0.05, 0.10]
fuel_moistures3 = [0.4,  0.3,  0.2,  0.1, 0.1, 0.80]

component_index_dict = {
   0 : "time", 
   1 : "hsfb_con",          
   2 : "time",
   3 : "lit_con",                   
   4 : "dw1_con",                 
   5 : "dw10_con",                
   6 : "dw100_con",               
   7 : "dw1k_con",                
   8 : "percent_litsmo",         
   9 : "percent_dw1smo",         
   10 : "percent_dw10smo",        
   11 : "percent_dw100smo",      
   12 : "percent_dw1ksmo",     
   13 : "percent_dwsmo",        
   14 : "con_fla",                  
   15 : "fla_duration", 
   16 : "con_smo_1k",       
   17 : "con_smo",               
   18 : "con_fla_1k",         
   19 : "smo_duration",              
   20 : "smo_per",
   }

@pytest.mark.parametrize("tamb, u, dufftype, region, fuelcat, covergroup, season", [
                                                                                    (21, 0.3, e_DuffType.DuffHigh, e_Region.InteriorWest, e_FuelCat.Natural, e_Covergroup.SageBrush, e_Season.Summer), #tnext >= tdone, larger component will burn out this timestep
                                                                                    #(18, 5, e_DuffType.DuffHigh, e_Region.PacificWest, e_FuelCat.Natural, e_Covergroup.ShrubGroupChaparral, e_Season.Spring), #tnow >= tlit, fuel is ignited j=0
                                                                                    #(35, 1, e_DuffType.DuffLow, e_Region.NorthEast, e_FuelCat.Piles, e_Covergroup.SageBrush, e_Season.Summer), #tnow >= tlit, fuel is ignited
                                                                                    #(40, 4.5, e_DuffType.DuffLow, e_Region.SouthEast, e_FuelCat.Natural, e_Covergroup.Pocosin, e_Season.Fall), #tnow >= tdone, larger component has burned out
                                                                                    #(15, 0, e_DuffType.PeatHigh, e_Region.InteriorWest, e_FuelCat.Natural, e_Covergroup.WhiPinHem, e_Season.Summer), #tnow < dryt, still coming up to drying temp
                                                                                    ]) 
def test_save_consumed_amounts(tamb, u, dufftype, region, fuelcat, covergroup, season):  
    interactions = ComponentInteraction()
    env_var = PointDynamic()
    sim_params = GlobalStatic()
    flinput = FuelloadInput()
    con_out = ConOutput()
    con = Consumption()
    sigma_vals = SigmaVals()
    emi = Emission()
    ef = EmissionFactor()
    expef = Expanded_EmissionFactor()
        
    
    errmess_cchar= ffi.new('char [100]')  
    cons_cstruct = ffi.new('d_CI *')
    conout_cstruct = ffi.new("d_CO *")
    es_cstruct = c_fofem_lib.get_ES_struct()

    #set fuelbed data 
    c_fofem_lib.CI_Init(cons_cstruct)
    cons_cstruct.f_Duff = 5.0           #TPA,  
    cons_cstruct.f_DufDep = 0.5         #TPA,    
    cons_cstruct.f_Lit = 0.9            #TPA,
    cons_cstruct.f_DW1 = 0.2            #TPA,
    cons_cstruct.f_DW10 = 0.8           #TPA,
    cons_cstruct.f_DW100 = 1.0          #TPA,
    cons_cstruct.f_Snd_DW3 = 0.375      #TPA,
    cons_cstruct.f_Snd_DW6 = 0      
    cons_cstruct.f_Snd_DW9 = 0.375
    cons_cstruct.f_Snd_DW20 = 0.375
    cons_cstruct.f_Rot_DW3 = 0.375
    cons_cstruct.f_Rot_DW6 = 0
    cons_cstruct.f_Rot_DW9 = 0.375
    cons_cstruct.f_Rot_DW20 = 0.375
    cons_cstruct.f_Herb = 2.0
    cons_cstruct.f_Shrub = 0.9
    cons_cstruct.cr_Region =  str(region)[9:].encode('ascii')
    cons_cstruct.cr_Season =  str(season)[9:].encode('ascii')
    cons_cstruct.cr_FuelCategory =  str(fuelcat)[10:].encode('ascii')
    cons_cstruct.cr_DufMoiMet =  b'Entire'
    cons_cstruct.cr_CoverGroup = str(covergroup)[13:].encode('ascii')
    
    flinput.litter = tpa_to_kisq(cons_cstruct.f_Lit)  # Litter
    flinput.dw1 = tpa_to_kisq(cons_cstruct.f_DW1)   # 1 Hr, 0->1/4 inch
    flinput.dw10 = tpa_to_kisq(cons_cstruct.f_DW10)   # 10 Hr, 1/4 -> 1 inch
    flinput.dw100 = tpa_to_kisq(cons_cstruct.f_DW100)   # 100 Hr, 1 -> 3 inch
    flinput.dw3_9_sound = tpa_to_kisq(cons_cstruct.f_Snd_DW3)
    flinput.dw9_20_sound = tpa_to_kisq(cons_cstruct.f_Snd_DW6 + cons_cstruct.f_Snd_DW9)
    flinput.dw20_sound = tpa_to_kisq(cons_cstruct.f_Snd_DW20)
    flinput.dw3_9_rot = tpa_to_kisq(cons_cstruct.f_Rot_DW3)
    flinput.dw9_20_rot = tpa_to_kisq(cons_cstruct.f_Rot_DW6 + cons_cstruct.f_Rot_DW9)
    flinput.dw20_rot= tpa_to_kisq(cons_cstruct.f_Rot_DW20)
    flinput.duff = tpa_to_kisq(cons_cstruct.f_Duff)  # Duff Load
    flinput.duffdepth = cons_cstruct.f_DufDep  # Depth
    flinput.region = region  # region
    flinput.season = season  # season
    flinput.fuelcat = fuelcat
    flinput.covergroup = covergroup  # covergroup
    cons_cstruct.cr_DuffType = str(dufftype)[11:].encode('ascii')
    
    flinput.herb = cons_cstruct.f_Herb
    flinput.shrub = cons_cstruct.f_Shrub

    #set environmental variables
    cons_cstruct.f_MoistDW10 = 10
    cons_cstruct.f_MoistDW1000 = 15
    cons_cstruct.f_MoistDuff = 40
    cons_cstruct.cr_LoadFN =  b""
    cons_cstruct.cr_EmiFN =  b""
    cons_cstruct.cr_FirIntFil =  b""
    cons_cstruct.cr_BatchEqu =  b"No"
    cons_cstruct.f_LitMoi = 10

    fuel_moistures = [0.15000000596046448,  0.12000000476837158,  0.10000000149011612,  0.079999998211860657, 0.1, 0.40] #(1k, 100, 10, 1, lit, duff)
    set_env_var(env_var, fuel_moistures, tamb, u, 0)
    
    cons_cstruct.l_MAX_TIMES =        3000 
    cons_cstruct.f_INTENSITY =        env_var.fire_intensity
    cons_cstruct.f_IG_TIME =          60.00
    cons_cstruct.f_WINDSPEED =        u
    cons_cstruct.f_DEPTH =            env_var.d
    cons_cstruct.f_AMBIENT_TEMP =     tamb
    cons_cstruct.f_R0 =               env_var.r0
    cons_cstruct.f_DR =               env_var.dr
    cons_cstruct.f_TIMESTEP =         15
    cons_cstruct.f_CriInt =           -10
    
   
    
    c_fofem_lib.do_BRN_Init()
    c_fofem_lib.do_BCM_SetInputs(cons_cstruct, conout_cstruct)
    c_fofem_lib.do_CM_Mngr(cons_cstruct, conout_cstruct, errmess_cchar)
    c_gf_TotConTPA = c_fofem_lib.get_gf_TotConTPA()
    
    #all_emi_c = c_fofem_lib.get_allemi()
    # for i in range(3001):
    #print("c_SmoCon[0]:", all_emi_c[1])
        
    all_fuels = build_fuelbed(flinput, fuel_moistures, sigma_vals, sim_params)
    met_data_path = pkg_resources.resource_stream("py_fofem", "/".join(("data", "static_metdata.csv"))).name
    metdat_array = utils.csv_to_array(met_data_path)

    save_inital_load(con_out, flinput)
    hsf_manager(flinput, con_out, env_var)
    brn_run(all_fuels, 15, metdat_array, flinput, con_out, con, env_var, interactions, sim_params, dufftype, emi, ef, expef)
    
    #test save consumed amounts
    allcon_c = c_fofem_lib.get_allcon()
    allcon_component_c = es_cstruct.all_con_components
                 
    for timestep in range(0,100):
        
        #for fuelbed_index in range(len(all_fuels)):
        #    assert con.all_consumption[timestep][fuelbed_index] == pytest.approx(allcon_c[(timestep*20)+fuelbed_index], abs = 1e-2), f"failed at index ({timestep},{fuelbed_index}), python = {con.all_consumption[timestep][fuelbed_index]}, c = {allcon_c[(timestep*20)+fuelbed_index]}"
            
        for component_index in range(1, 21):
            assert con.all_con_components[timestep][component_index] == pytest.approx(allcon_component_c[timestep][component_index], abs = 1e-2), f"failed at index ({timestep},{component_index}), python = {con.all_con_components[timestep][component_index]}, c = {allcon_component_c[timestep][component_index]}"
            logging.debug(f"c component = {allcon_component_c[component_index]}")

                                       
    #assert con.dw1_con ==          es_cstruct.d_cn_1Hr                        
    #assert con.dw10_con ==         es_cstruct.d_cn_10Hr                       
    #assert con.dw100_con ==        es_cstruct.d_cn_100Hr                      
    #assert con.dw1k_con ==         es_cstruct.d_cn_1kHr                      
    #assert con.percent_litsmo ==   es_cstruct.d_cn_LitSmoPerCent                       
    #assert con.percent_dw1smo ==   es_cstruct.d_cn_1HrSmoPerCent                        
    #assert con.percent_dw10smo ==  es_cstruct.d_cn_10HrSmoPerCent                        
    #assert con.percent_dw100smo == es_cstruct.d_cn_100HrSmoPerCent                      
    #assert con.percent_dw1ksmo ==  es_cstruct.d_cn_1kSmoPerCent             
    
    
    # for timestep in range(0,100):
        
    #     # for fuelbed_index in range(len(all_fuels)):
    #         assert con.all_emissions[timestep][1] == pytest.approx(all_emi_c[(timestep-1], abs = 1e-2), f"failed at index ({timestep},{fuelbed_index}), python = {con.all_consumption[timestep][fuelbed_index]}, c = {allcon_c[(timestep*20)+fuelbed_index]}"

    

    # print("py_CO2F:", emi.d_CO2F)
    # print("c_CO2F:", es_cstruct.d_CO2F)
    # # print("py_CO2S:", emi.d_CO2S)
    # print("py_totCO2F:", emi.dN_CO2F)
    # print("c_totCO2F:", es_cstruct.dN_CO2F)
    # print("py_totCO2S:", emi.dN_CO2S)
    # print("c_totCO2S:", es_cstruct.dN_CO2S)
    
    # for timestep in range(0,100):


    
    # print("c_CO2S:",es_cstruct.d_CO2S)
    
    
    
    # assert emi.d_CO2S == pytest.approx(es_cstruct.d_CO2S)
    
    # assert emi.d_COS == pytest.approx(es_cstruct.d_COS)
    
 #assert con.percent_dw1ksmo == es_cstruct.d_cn_1kSmoPerCent
 #assert con.percent_dw100smo == es_cstruct.d_cn_100HrSmoPerCent
 #assert con.percent_dw10smo== es_cstruct.d_cn_10HrSmoPerCent     
 #assert con.percent_dw1smo== es_cstruct.d_cn_1HrSmoPerCent
 #assert con.percent_litsmo == es_cstruct.d_cn_LitSmoPerCent  
 #assert con.percent_dwsmo == es_cstruct.d_cn_SmoConPC
 #assert flinput.dw20_rot == pytest.approx(es_cstruct.d_rm_1kHr, rel = 0.01)
 #assert flinput.dw100 == pytest.approx(es_cstruct.d_rm_100Hr, rel = 0.01)
 #assert flinput.dw10 == pytest.approx(es_cstruct.d_rm_10Hr)
 #assert flinput.dw1 == pytest.approx(es_cstruct.d_rm_1Hr)
 #assert flinput.litter == pytest.approx(es_cstruct.d_rm_Lit)
 #assert con.con_fla == pytest.approx(es_cstruct.d_FlaCon)
 #assert con.con_smo == pytest.approx(es_cstruct.d_SmoCon, rel= 0.01)
 #assert con.dw1k_con == pytest.approx(es_cstruct.d_cn_1kHr, rel = 0.01)
 #assert con.dw100_con == pytest.approx(es_cstruct.d_cn_100Hr, rel = 0.01)
 #assert con.dw10_con == pytest.approx(es_cstruct.d_cn_10Hr)
 #assert con.dw1_con == pytest.approx(es_cstruct.d_cn_1Hr)
 #assert con.lit_con == pytest.approx(es_cstruct.d_cn_Lit)


    
    # assert con.dw1k_con == es_cstruct.d_cn_1kHr
    
    # assert con.dw100_con == es_cstruct.d_cn_100Hr

    # assert con.dr_Cur
    # print("py_dr_Cur:", con.dr_Cur)
    
    # print("py_dr_Dif:", con.dr_Dif)
    
    # assert con.tot_con_tpa == pytest.approx(c_gf_TotConTPA) 
    
    
        




                
        

    

          