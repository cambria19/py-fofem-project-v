import pytest
from cffi import FFI
import os
from pathlib import Path

from py_fofem.datatypes import e_Covergroup, e_DuffType, e_Region, e_FuelCat, e_Season, ComponentInteraction, FuelloadInput, SigmaVals, GlobalStatic, Emission, EmiOutput, Consumption, ConOutput, EmissionFactor, PointDynamic
from py_fofem.run_fofem import set_env_var, build_fuelbed, save_inital_load, set_emission_factors
from py_fofem.herb_shrub_foliage import hsf_manager
from py_fofem.burnup import brn_run
from py_fofem.utils import tpa_to_kisq, csv_to_array



#FFI-style headers - these files describe functions in ffi c-like format.
project_root = Path(__file__).resolve().parents[2]
path_dylib_fofem = os.path.join(project_root,"tests","SpatialFOFEM", "build", "libspatialfofem_debug_c.dylib")
header_paths = [os.path.join(project_root,"tests","ffi_headers", "spatial_cffi_structs.cffih"), os.path.join(project_root,"tests","ffi_headers", "spatial_cffi_funcs.cffih")]
        
@pytest.mark.parametrize("u, tamb, dufftype, region, fuelcat, covergroup, season, metdata, group_num_str, fire_type", [
                                                                                    #(0.3, 21, e_DuffType.DuffHigh, e_Region.InteriorWest, e_FuelCat.Natural, e_Covergroup.SageBrush, e_Season.Summer, 'static_metdata1.csv', "3", "prescribed") ,
                                                                                    (5, 18, e_DuffType.DuffHigh, e_Region.PacificWest, e_FuelCat.Natural, e_Covergroup.ShrubGroupChaparral, e_Season.Spring, 'static_metdata2.csv', "5", "wildfire"), 
                                                                                    #(0.3, 21, e_DuffType.DuffLow, e_Region.SouthEast, e_FuelCat.Natural, e_Covergroup.Pocosin, e_Season.Fall, 'static_metdata1.csv', "1", "wildfire"), 
                                                                                    #(5, 18, e_DuffType.PeatHigh, e_Region.InteriorWest, e_FuelCat.Natural, e_Covergroup.WhiPinHem, e_Season.Summer, 'static_metdata2.csv', "4", "wildfire"), 
                                                                                    ])

def test_expanded_emissions(u, tamb, dufftype, region, fuelcat, covergroup, season, metdata, group_num_str, fire_type):
    interactions = ComponentInteraction()
    env_var = PointDynamic()
    flinput = FuelloadInput()
    con_out = ConOutput()
    con = Consumption()
    sigma_vals = SigmaVals()
    emi = Emission()
    ef = EmissionFactor()
    emi_out = EmiOutput()
    
    #make an FFI object
    ffi = FFI()

    #FFI-style headers - these files describe functions in ffi c-like format.
    project_root = Path(__file__).resolve().parents[2]
    path_dylib_fofem = os.path.join(project_root,"tests","SpatialFOFEM", "build", "libspatialfofem_debug_c.dylib")
    header_paths = [os.path.join(project_root,"tests","ffi_headers", "spatial_cffi_structs.cffih"), os.path.join(project_root,"tests","ffi_headers", "spatial_cffi_funcs.cffih")]

    for path in header_paths:
        with open(path, 'r') as myfile:
            source = myfile.read()
            ffi.cdef(source)

    c_fofem_lib = ffi.dlopen(path_dylib_fofem)
    
    project_root = Path(__file__).resolve().parents[2]
    path = os.path.join(project_root, "tests","SpatialFOFEM")
    cr_Grp_char = ffi.new('char[200]', group_num_str.encode('utf-8'))
    cr_Path_char = ffi.new('char[300]', path.encode('utf-8'))
    errmes_cchar = ffi.new('char[256]')   
    cons_cstruct = ffi.new('d_CI *')
    conout_cstruct = ffi.new("d_CO *")
    es_cstruct = c_fofem_lib.get_ES_struct()
    fuel_moistures = [0.15,  0.12,  0.1,  0.08, 0.08, 0.40] #(1k, 100, 10, 1, lit, duff)
    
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
    conout_cstruct.f_HerCon = 2.0
    conout_cstruct.f_ShrCon = 0.9
    conout_cstruct.f_FolCon = 0.5
    conout_cstruct.f_BraCon = 0.5
    cons_cstruct.cr_Region =  str(region)[9:].encode('ascii')
    cons_cstruct.cr_Season =  str(season)[9:].encode('ascii')
    cons_cstruct.cr_FuelCategory =  str(fuelcat)[10:].encode('ascii')
    cons_cstruct.cr_DufMoiMet =  b'Entire'
    cons_cstruct.cr_CoverGroup = str(covergroup)[13:].encode('ascii')
    cons_cstruct.cr_DuffType = str(dufftype)[11:].encode('ascii')
        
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
    
    flinput.herb = cons_cstruct.f_Herb
    flinput.shrub = cons_cstruct.f_Shrub
    flinput.crown_branch = conout_cstruct.f_BraCon
    flinput.crown_foliage = conout_cstruct.f_FolCon

    #set environmental variables
    cons_cstruct.f_MoistDW10 = 10
    cons_cstruct.f_MoistDW1000 = 15
    cons_cstruct.f_MoistDuff = 40
    cons_cstruct.cr_LoadFN =  b""
    cons_cstruct.cr_EmiFN =  b""
    cons_cstruct.cr_FirIntFil =  b""
    cons_cstruct.cr_BatchEqu =  b"No"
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
    cons_cstruct.f_CriInt =           15
    
    which_efs = "urbanski"

    c_fofem_lib.do_LoadFile(cr_Path_char, errmes_cchar)
    c_fofem_lib.do_BRN_Init()
    c_fofem_lib.do_SetEF_ShortTerm_FlaSmo(cr_Grp_char, cons_cstruct, errmes_cchar)
    c_fofem_lib.do_SetEF_CoarseWoodRSC("7".encode('utf-8'), cons_cstruct, errmes_cchar)
    c_fofem_lib.do_SetEF_DuffRSC("8".encode('utf-8'), cons_cstruct, errmes_cchar)
    c_fofem_lib.do_BCM_SetInputs(cons_cstruct, conout_cstruct)
    c_fofem_lib.do_CM_Mngr(cons_cstruct, conout_cstruct, errmes_cchar)
    c_gf_TotConTPA = c_fofem_lib.get_gf_TotConTPA()
        
    met_data_path = os.path.join(project_root, "src", "py_fofem", "data", metdata)
    metdat_array = csv_to_array(met_data_path)

    save_inital_load(con_out, flinput)
    hsf_manager(flinput, con_out, env_var)
    all_fuels = build_fuelbed(flinput, sigma_vals, env_var)
    set_emission_factors(ef, flinput, fire_type, which_efs)
    brn_run(all_fuels, 15, metdat_array, flinput, con_out, con, env_var, interactions, dufftype, emi, ef, emi_out, which_efs, fire_type)
    
    #test save consumed amounts
    allcon_component_c = es_cstruct.all_con_components  
    all_emissions_c = es_cstruct.all_emissions                   
    
    #test per timestep amounts            
    for time in range(0,100):                
        for component_index in range(1, 18):
            assert con.all_con_components[time][component_index] == pytest.approx(allcon_component_c[time][component_index], abs = 1e-5), f"failed at time: {time}, index: {component_index}, python = {con.all_con_components[time][component_index]}, c = {allcon_component_c[time][component_index]}"  
        for chem_index in range(1,14):
            assert emi.all_emissions[time][chem_index] ==pytest.approx(all_emissions_c[time][chem_index], abs = 1e-3), f"failed at time: {time}, index: {chem_index}, python = {emi.all_emissions[time][chem_index]}, c = {all_emissions_c[time][chem_index]}"


    #test totals
    assert con_out.duff_con == pytest.approx(es_cstruct.dN_DuffCon, abs = 1e-4)  # Total Duff Consumed
    assert con_out.hsfb_con == es_cstruct.dN_HSFBCon
    assert con_out.smo_duration == es_cstruct.d_SmoDur
    assert con_out.fla_duration == es_cstruct.d_FlaDur
    assert con_out.fla_con == pytest.approx(es_cstruct.dN_FlaCon, abs = 1e-4)   # Total Flame Consumed
    assert con_out.smo_con == pytest.approx(es_cstruct.dN_SmoCon, abs = 1e-4)   # Total Smold Consumed
    
    assert emi_out.total_pm10_fla == pytest.approx(es_cstruct.dN_PM10F, abs = 1e-4)  # Flaming
    assert emi_out.total_pm25_fla == pytest.approx(es_cstruct.dN_PM25F, abs = 1e-4)
    assert emi_out.total_ch4_fla == pytest.approx(es_cstruct.dN_CH4F, abs = 1e-4)
    assert emi_out.total_co_fla == pytest.approx(es_cstruct.dN_COF, abs = 1e-4)
    assert emi_out.total_co2_fla == pytest.approx(es_cstruct.dN_CO2F, abs = 1e-4)
    assert emi_out.total_nox_fla == pytest.approx(es_cstruct.dN_NOXF, abs = 1e-4)
    assert emi_out.total_so2_fla == pytest.approx(es_cstruct.dN_SO2F, abs = 1e-4)
    assert emi_out.total_pm10_smo == pytest.approx(es_cstruct.dN_PM10S, abs = 1e-4)  # Smoldering
    assert emi_out.total_pm25_smo == pytest.approx(es_cstruct.dN_PM25S, abs = 1e-4) 
    assert emi_out.total_ch4_smo == pytest.approx(es_cstruct.dN_CH4S, abs = 1e-4)
    assert emi_out.total_co_smo == pytest.approx(es_cstruct.dN_COS, abs = 1e-4)
    assert emi_out.total_co2_smo == pytest.approx(es_cstruct.dN_CO2S, abs = 1e-4)
    assert emi_out.total_nox_smo == pytest.approx(es_cstruct.dN_NOXS, abs = 1e-4)
    assert emi_out.total_so2_smo == pytest.approx(es_cstruct.dN_SO2S, abs = 1e-4)
    
