from cffi import FFI
import logging
import math
import pytest
import numpy as np
import ctypes
import pandas as pd
import os
import csv

from py_fofem.datatypes import SigmaVals, FuelComponent, Emission, EmissionFactor, EmiOutput, Consumption, ConOutput, GlobalStatic, FuelloadInput, ComponentInteraction, Expanded_EmissionFactor, e_Region, e_DuffType, e_FuelCat, e_Covergroup, e_Season, PointDynamic
import py_fofem.utils as utils
import py_fofem.es_calc as fe
import py_fofem.burnup as fb
from py_fofem.run_fofem import build_fuelbed, set_env_var
import py_fofem.herb_shrub_foliage as hs

#make an FFI object
ffi = FFI()
#FFI-style headers - these files describe functions in ffi c-like format.
headers_directory = "tests/ffi_headers"
header_paths = [f"{headers_directory}/spatial_cffi_structs.cffih", f"{headers_directory}/spatial_cffi_funcs.cffih"]
for path in header_paths:
    with open(path, 'r') as myfile:
        source = myfile.read()
        ffi.cdef(source)
      
path_dylib_fofem = "tests/SpatialFOFEM/build/libspatialfofem_debug_c.dylib"
c_fofem_lib = ffi.dlopen('tests/SpatialFOFEM/build/libspatialfofem_debug_c.dylib')

@pytest.mark.parametrize("lit, onehr , tenhr, hunhr, thouhr, litper, oneper, tenper, hunper, thouper", [
    (0.50, .12, .35, 1.0, 4.0, 20, 35, 15,  40, 20),
    (0.75, .18, .55, 2.0, 6.0, 20, 45, 25, 20, 25), 
    ])
def test_ES_FlaSmo(lit, onehr , tenhr, hunhr, thouhr, litper, oneper, tenper, hunper, thouper):
    con = Consumption()
    f_SmoWL_cfloat = ffi.new('float *')
    f_FlaWL_cfloat = ffi.new('float *')
    f_Smo1k_cfloat = ffi.new('float *')
    f_Fla1k_cfloat = ffi.new('float *')
    es_cstruct = c_fofem_lib.get_ES_struct()
    # print(c_fofem_lib.get_ES_struct())
    # print(es_cstruct)
    # d_ES = ffi.new("d_ES *")
    # ES_cstruct

    con.lit_con = lit
    con.dw1_con = onehr
    con.dw10_con = tenhr
    con.dw100_con = hunhr
    con.dw1k_con = thouhr
    con.percent_litsmo = litper
    con.percent_dw1smo = oneper
    con.percent_dw10smo = tenper
    con.percent_dw100smo = hunper
    con.percent_dw1ksmo = thouper

    es_cstruct.d_cn_Lit = lit
    es_cstruct.d_cn_1Hr = onehr
    es_cstruct.d_cn_10Hr = tenhr
    es_cstruct.d_cn_100Hr = hunhr
    es_cstruct.d_cn_1kHr = thouhr
    es_cstruct.d_cn_LitSmoPerCent = litper
    es_cstruct.d_cn_1HrSmoPerCent = oneper
    es_cstruct.d_cn_10HrSmoPerCent = tenper
    es_cstruct.d_cn_100HrSmoPerCent = hunper
    es_cstruct.d_cn_1kSmoPerCent = thouper
  
    

    # f_Fla1k ,f_Smo1k,f_FlaWL, f_SmoWL, = fe.ES_FlaSmo(con)
    fe.ES_FlaSmo(con)
    #es_struct_ptr = c_fofem_lib.get_ES_struct()
    c_fofem_lib.do_ES_FlaSmo(es_cstruct, f_SmoWL_cfloat, f_FlaWL_cfloat, f_Smo1k_cfloat, f_Fla1k_cfloat )
    assert con.f_Fla1k == f_Fla1k_cfloat[0]
    assert con.f_FlaWL == pytest.approx(f_FlaWL_cfloat[0])
    assert con.f_SmoWL == pytest.approx(f_SmoWL_cfloat[0])
    assert con.f_Smo1k == f_Smo1k_cfloat[0]


sigma_vals = SigmaVals()
sim_params = GlobalStatic()
@pytest.mark.parametrize("d_SURat, d_dendry, term, test, wnoduff, cr_FS", [
                (sigma_vals.sigma_lit,     1,              2, 0.5, 1,  "F" ),
                (sigma_vals.sigma_dw1,     2,              5, 0.4, 10,  "F" ),
                (sigma_vals.sigma_dw10,     3,              6, 0.3, 20,  "S" ),
                (sigma_vals.sigma_dw100,    4,              8, 0.2, 100,  "S" ),  
                # (sigma_vals.sigma_dw3_6 , sim_params.sound_density, 1, 5, 2, "F"),
                (sigma_vals.sigma_dw3_6 , sim_params.sound_density,   2, 5, 8,  "S"),
                (sigma_vals.sigma_dw6_9 , sim_params.sound_density,   1, 2, 3,  "F"),
                (sigma_vals.sigma_dw9_20, sim_params.sound_density,   2, 5, 6,  "S"),
                (sigma_vals.sigma_dw20  , sim_params.sound_density,   1, 100, 40,  "F"),
                (sigma_vals.sigma_dw3_6 , sim_params.rot_density,   2, 0.5, 20,  "S"),
                (sigma_vals.sigma_dw6_9 , sim_params.rot_density,   3, 0.1, 0.5,  "S"),
                (sigma_vals.sigma_dw9_20, sim_params.rot_density,   4, -2, -1,  "S"),
                (sigma_vals.sigma_dw20,   sim_params.rot_density,   6, 8.4, 100,  "S"),
])
def test_fic_funcs(d_SURat, d_dendry, term, test, wnoduff, cr_FS):

    sigma_cdouble = ffi.new('double[20]')
    d_dendry_cdouble = ffi.new('double[20]')
    term_cdouble = ffi.new('double[20]')
    test_cdouble = ffi.new('double[20]')
    wnoduff_cdouble = ffi.new('double[20]')
    FS_cchar = ffi.new('char[]', cr_FS.encode('ascii'))

    fuelbed_def =  [
                #(sigma, dendry,)
                (sigma_vals.sigma_lit,     1),
                (sigma_vals.sigma_dw1,     2),
                (sigma_vals.sigma_dw10,     3),
                (sigma_vals.sigma_dw100,    4),  
                (sigma_vals.sigma_dw3_6     , sim_params.sound_density),
                (sigma_vals.sigma_dw3_6 , sim_params.sound_density),
                (sigma_vals.sigma_dw6_9 , sim_params.sound_density),
                (sigma_vals.sigma_dw9_20, sim_params.sound_density),
                (sigma_vals.sigma_dw20  , sim_params.sound_density),
                (sigma_vals.sigma_dw3_6 , sim_params.rot_density),
                (sigma_vals.sigma_dw6_9 , sim_params.rot_density),
                (sigma_vals.sigma_dw9_20, sim_params.rot_density),
                (sigma_vals.sigma_dw20  , sim_params.rot_density),
    
    ]
    all_fuels = [FuelComponent() for _ in fuelbed_def]

    # Set the sigma and dendry attributes
    for fuel_component, (sigma, dendry) in zip(all_fuels, fuelbed_def):
        fuel_component.sigma = sigma
        fuel_component.dendry = dendry


    for i, fuel_component in enumerate(all_fuels):
        sigma_cdouble[i] = fuel_component.sigma
        d_dendry_cdouble[i] = fuel_component.dendry


    s_FIC = fe.FIC_Put(d_SURat, d_dendry, term, test, wnoduff, cr_FS, all_fuels)
    py_out_fic1k = fe.FIC_1kSmoPercent(s_FIC)
  
    # py_out_ficsmopercent = fe.FIC_SmoPercent(d_SURat, s_FIC)
    py_out_ficpercent = fe.FIC_Percent(s_FIC)
    
    c_fofem_lib.do_FIC_Init()
    c_fofem_lib.do_FIC_Put(d_SURat, d_dendry, term, test, wnoduff, FS_cchar)
    
    # print("FS_cchar:", ffi.string(FS_cchar).decode('ascii'))

    if d_SURat >= sigma_vals.e_SURat_DW100:
        py_out_ficsmopercent = fe.FIC_SmoPercent(d_SURat, s_FIC)
        c_out_ficsmopercent = c_fofem_lib.do_FIC_SmoPercent(d_SURat)

        assert py_out_ficsmopercent == c_out_ficsmopercent
    else: 
        pytest.skip(f"Skipping FIC_SmoPercent test for invalid d_SURat value: {d_SURat}")
        
    c_out_fic1k = c_fofem_lib.do_FIC_1kSmoPercent()
    print("ficfuncsc1k:", c_out_fic1k)
    c_out_ficpercent = c_fofem_lib.do_FIC_Percent()

    # print("d_SURat:", d_SURat)
    assert py_out_ficpercent == c_out_ficpercent
    assert py_out_ficsmopercent == c_out_ficsmopercent
    assert py_out_fic1k == c_out_fic1k

# @pytest.mark.parametrize("tamb, u, dufftype, region, fuelcat, covergroup, season, term, test, wnoduff, cr_FS, d_Time, iS_Init", [ # (21, 0.5, e_DuffType.DuffHigh, e_Region.InteriorWest, e_FuelCat.Natural, e_Covergroup.SageBrush, e_Season.Summer,   2, 0.5, 1,  "F", 10, 1 ), #tnext >= tdone, larger component will burn out this timestep
#                                                                                     # (18, 5, e_DuffType.DuffHigh, e_Region.PacificWest, e_FuelCat.Natural, e_Covergroup.ShrubGroupChaparral, e_Season.Spring, 8, 0.2, 100,  "S", 20, 1), #tnow >= tlit, fuel is ignited j=0
#                                                                                     (35, 1, e_DuffType.DuffLow, e_Region.NorthEast, e_FuelCat.Piles, e_Covergroup.SageBrush, e_Season.Summer,   85, 5, .008,  "S", 30, 1), #tnow >= tlit, fuel is ignited
#                                                                                     (40, 4.5, e_DuffType.DuffLow, e_Region.SouthEast, e_FuelCat.Natural, e_Covergroup.Pocosin, e_Season.Fall, 1, 100, .040,  "F", 40, 1), #tnow >= tdone, larger component has burned out
#                                                                                     (15, 0, e_DuffType.PeatHigh, e_Region.InteriorWest, e_FuelCat.Natural, e_Covergroup.WhiPinHem, e_Season.Summer,  60, 0.3, .020,  "S", 50, 1), #tnow < dryt, still coming up to drying temp
#                                                                                     ]) 
# def test_save_consumed_amounts(tamb, u, dufftype, region, fuelcat, covergroup, season, term, test, wnoduff, cr_FS, d_Time, iS_Init):  
#     interactions = ComponentInteraction()
#     env_var = PointDynamic()
#     sim_params = GlobalStatic()
#     hsfbdcon = HSFBDCon()
#     flinput = FuelloadInput()
#     con_out = ConOutput()
#     con = Consumption()
#     fuel_component = FuelComponent()
#     sigma_vals = SigmaVals()
        
    
#     errmess_cchar= ffi.new('char [100]')  
#     filename_cchar= ffi.new('char [100]') 
#     cons_cstruct = ffi.new('d_CI *')
#     conout_cstruct = ffi.new("d_CO *")
#     d_FIC_array = ffi.new('d_FIC[14]')
#     c_gf_TotConTPA = ffi.new('double [20]')
#     af_TPA_cfloat = ffi.new('float *')
#     es_cstruct = c_fofem_lib.get_ES_struct()
#     FS_cchar = ffi.new('char[10]')
#     # FS_cchar = ffi.new('char[]', cr_FS.encode('ascii'))
    
#     # d_FIC_cstruct.cr_FS = cr_FS.encode('ascii')
#     # print(d_FIC_cstruct.cr_FS)
    
#     #set fuelbed data 
#     c_fofem_lib.CI_Init(cons_cstruct)
#     cons_cstruct.f_Duff = 5.0           #TPA,  
#     cons_cstruct.f_DufDep = 0.5         #TPA,    
#     cons_cstruct.f_Lit = 0.9            #TPA,
#     cons_cstruct.f_DW1 = 0.2            #TPA,
#     cons_cstruct.f_DW10 = 0.8           #TPA,
#     cons_cstruct.f_DW100 = 1.0          #TPA,
#     cons_cstruct.f_Snd_DW3 = 0.375      #TPA,
#     cons_cstruct.f_Snd_DW6 = 0      
#     cons_cstruct.f_Snd_DW9 = 0.375
#     cons_cstruct.f_Snd_DW20 = 0.375
#     cons_cstruct.f_Rot_DW3 = 0.375
#     cons_cstruct.f_Rot_DW6 = 0
#     cons_cstruct.f_Rot_DW9 = 0.375
#     cons_cstruct.f_Rot_DW20 = 0.375
#     cons_cstruct.f_Herb = 0
#     cons_cstruct.f_Shrub = 0
#     cons_cstruct.cr_Region =  str(region)[9:].encode('ascii')
#     cons_cstruct.cr_Season =  str(season)[9:].encode('ascii')
#     cons_cstruct.cr_FuelCategory =  str(fuelcat)[10:].encode('ascii')
#     cons_cstruct.cr_DufMoiMet =  b'Entire'
#     cons_cstruct.cr_CoverGroup = str(covergroup)[13:].encode('ascii')
    
#     flinput.f_Lit = utils.tpa_to_kisq(cons_cstruct.f_Lit)  # Litter
#     flinput.f_DW1 = utils.tpa_to_kisq(cons_cstruct.f_DW1)   # 1 Hr, 0->1/4 inch
#     flinput.f_DW10 = utils.tpa_to_kisq(cons_cstruct.f_DW10)   # 10 Hr, 1/4 -> 1 inch
#     flinput.f_DW100 = utils.tpa_to_kisq(cons_cstruct.f_DW100)   # 100 Hr, 1 -> 3 inch
#     flinput.f_Snd_DW3_9 = utils.tpa_to_kisq(cons_cstruct.f_Snd_DW3)
#     flinput.f_Snd_DW9_20 = utils.tpa_to_kisq(cons_cstruct.f_Snd_DW6 + cons_cstruct.f_Snd_DW9)
#     flinput.f_Snd_DW20 = utils.tpa_to_kisq(cons_cstruct.f_Snd_DW20)
#     flinput.f_Rot_DW3_9 = utils.tpa_to_kisq(cons_cstruct.f_Rot_DW3)
#     flinput.f_Rot_DW9_20 = utils.tpa_to_kisq(cons_cstruct.f_Rot_DW6 + cons_cstruct.f_Rot_DW9)
#     flinput.f_Rot_DW20 = utils.tpa_to_kisq(cons_cstruct.f_Rot_DW20)
#     flinput.f_Duff = utils.tpa_to_kisq(cons_cstruct.f_Duff)  # Duff Load
#     flinput.f_DuffDepth = cons_cstruct.f_DufDep  # Depth
#     flinput.region = region  # region
#     flinput.season = season  # season
#     flinput.fuelcat = fuelcat
#     flinput.covergroup = covergroup  # covergroup
#     cons_cstruct.cr_DuffType = str(dufftype)[11:].encode('ascii')
    
#     #set environmental variables
#     cons_cstruct.f_MoistDW10 = 10
#     cons_cstruct.f_MoistDW1000 = 15
#     cons_cstruct.f_MoistDuff = 40
#     cons_cstruct.cr_LoadFN =  b""
#     cons_cstruct.cr_EmiFN =  b""
#     cons_cstruct.cr_FirIntFil =  b""
#     cons_cstruct.cr_BatchEqu =  b"No"
    
#     fuel_moistures = [0.15000000596046448,  0.12000000476837158,  0.10000000149011612,  0.079999998211860657, 0.1, 0.40] #(1k, 100, 10, 1, lit, duff)
#     set_env_var(env_var, fuel_moistures, tamb, u, 0)
    
#     cons_cstruct.l_MAX_TIMES =        3000 
#     cons_cstruct.f_INTENSITY =        env_var.fi
#     cons_cstruct.f_IG_TIME =          60.00
#     cons_cstruct.f_WINDSPEED =        u
#     cons_cstruct.f_DEPTH =            env_var.d
#     cons_cstruct.f_AMBIENT_TEMP =     tamb
#     cons_cstruct.f_R0 =               env_var.r0
#     cons_cstruct.f_DR =               env_var.dr
#     cons_cstruct.f_TIMESTEP =         15
#     cons_cstruct.f_CriInt =           15.0
    
#     c_fofem_lib.do_BRN_Init()
#     c_fofem_lib.do_BCM_SetInputs(cons_cstruct, conout_cstruct)
    
#     all_fuels = build_fuelbed(flinput, fuel_moistures, sigma_vals, sim_params)
#     # for fuel in all_fuels:
#     #     print(fuel.sigma)
#     # print(all_fuels)
#     # for component in all_fuels:
#         # print(f"component.sigma: {component.sigma}")
#     # c_fofem_lib.do_CM_Mngr(cons_cstruct, conout_cstruct, errmess_cchar) 
#     hs.HSF_Mngr(flinput, con_out, hsfbdcon, env_var)
#     fb.brn_run(all_fuels, 15, hsfbdcon, flinput, con_out, con, env_var, interactions, sim_params, dufftype)
    
#     logging.debug(f"c errror message {b''.join([errmess_cchar[x] for x in range(100)]).decode()}")

    # c_fofem_lib.do_BRN_Init()
    # c_fofem_lib.do_BCM_SetInputs(cons_cstruct, conout_cstruct)
    # c_fofem_lib.do_CM_Mngr(cons_cstruct, conout_cstruct, errmess_cchar)
    
    # for component in all_fuels:                

# @pytest.mark.parametrize("d_SURat, d_dendry, term, test, wnoduff, cr_FS, d_Time, iS_Init", [
#                 (sigma_vals.sigma_dw1     , 300,                         1, 5, 2, "F", 60, 0),
#                 (-100     , 300,                         1, 5, 2, "F", 55, 0),
#                 (sigma_vals.sigma_dw10    , 301.5,                       -0.1, -2, 4.5, "F", 50, 1),
#                 (sigma_vals.sigma_dw100   , 455,                         0.2, 0.1, 10, "S", 40, 0),
#                 (sigma_vals.sigma_dw3_6 , glob_defines.sound_density,   0, 0, 0,  "F", 20, 1),
#                 (sigma_vals.sigma_dw6_9 , glob_defines.sound_density,   1, 2, 3,  "F", 10, 0),
#                 (sigma_vals.sigma_dw9_20, glob_defines.sound_density,   2, 5, 6,  "S", 0, 1),
#                 (sigma_vals.sigma_dw20  , glob_defines.sound_density,   1, 100, 40,  "F", 60, 0),
#                 # (sigma_vals.sigma_dw3_6 , glob_defines.rot_density,   2, 0.5, 20,  "S", 50, 1),
#                 # (sigma_vals.sigma_dw6_9 , glob_defines.rot_density,   3, 0.1, 0.5,  "S", 40, 0),
#                 # (sigma_vals.sigma_dw9_20, glob_defines.rot_density,   4, -2, -1,  "S", 30, 1),
#                 # (sigma_vals.sigma_dw20  , glob_defines.rot_density,   6, 8.4, 100,  "S", 20, 0),
#                 (1600  , 300,                         1, 5, 2, "F", 60, 0)
# ])
@pytest.mark.parametrize("tamb, u, dufftype, region, fuelcat, covergroup, season, d_SURat, d_dendry, term, test, wnoduff, cr_FS, d_Time, iS_Init", [
                                                                                    # (21, 0.5, e_DuffType.DuffHigh, e_Region.InteriorWest, e_FuelCat.Natural, e_Covergroup.SageBrush, e_Season.Summer, sigma_vals.sigma_lit,     1,              2, 0.5, 1,  "F", 10, 1 ), #tnext >= tdone, larger component will burn out this timestep
                                                                                    # (18, 5, e_DuffType.DuffHigh, e_Region.PacificWest, e_FuelCat.Natural, e_Covergroup.ShrubGroupChaparral, e_Season.Spring, sigma_vals.sigma_dw100,    4,              8, 0.2, 100,  "S", 20, 1), #tnow >= tlit, fuel is ignited j=0
                                                                                    # (35, 1, e_DuffType.DuffLow, e_Region.NorthEast, e_FuelCat.Piles, e_Covergroup.SageBrush, e_Season.Summer, sigma_vals.sigma_dw3_6 ,sim_params.sound_density,   2, 5, 8,  "S", 30, 1), #tnow >= tlit, fuel is ignited
                                                                                    # (40, 4.5, e_DuffType.DuffLow, e_Region.SouthEast, e_FuelCat.Natural, e_Covergroup.Pocosin, e_Season.Fall, sigma_vals.sigma_dw20  , sim_params.sound_density,   1, 100, 40,  "F", 40, 1), #tnow >= tdone, larger component has burned out
                                                                                    (15, 0, e_DuffType.PeatHigh, e_Region.InteriorWest, e_FuelCat.Natural, e_Covergroup.WhiPinHem, e_Season.Summer, sigma_vals.sigma_dw10,     3,              6, 0.3, 20,  "S", 50, 1), #tnow < dryt, still coming up to drying temp
                                                                                    ]) 
def test_save_consumed_amounts(tamb, u, dufftype, region, fuelcat, covergroup, season, d_SURat, d_dendry, term, test, wnoduff, cr_FS, d_Time, iS_Init):  
    interactions = ComponentInteraction()
    env_var = PointDynamic()
    sim_params = GlobalStatic()
    flinput = FuelloadInput()
    con_out = ConOutput()
    con = Consumption()
    fuel_component = FuelComponent()
    sigma_vals = SigmaVals()
        
    
    errmess_cchar= ffi.new('char [100]')  
    filename_cchar= ffi.new('char [100]') 
    cons_cstruct = ffi.new('d_CI *')
    conout_cstruct = ffi.new("d_CO *")
    c_gf_TotConTPA = ffi.new('double [20]')
    af_TPA_cfloat = ffi.new('float *')
    es_cstruct = c_fofem_lib.get_ES_struct()
    FS_cchar = ffi.new('char[]', cr_FS.encode('ascii'))
    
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
    cons_cstruct.f_Herb = 0
    cons_cstruct.f_Shrub = 0
    cons_cstruct.cr_Region =  str(region)[9:].encode('ascii')
    cons_cstruct.cr_Season =  str(season)[9:].encode('ascii')
    cons_cstruct.cr_FuelCategory =  str(fuelcat)[10:].encode('ascii')
    cons_cstruct.cr_DufMoiMet =  b'Entire'
    cons_cstruct.cr_CoverGroup = str(covergroup)[13:].encode('ascii')
    
    flinput.f_Lit = utils.tpa_to_kisq(cons_cstruct.f_Lit)  # Litter
    flinput.f_DW1 = utils.tpa_to_kisq(cons_cstruct.f_DW1)   # 1 Hr, 0->1/4 inch
    flinput.f_DW10 = utils.tpa_to_kisq(cons_cstruct.f_DW10)   # 10 Hr, 1/4 -> 1 inch
    flinput.f_DW100 = utils.tpa_to_kisq(cons_cstruct.f_DW100)   # 100 Hr, 1 -> 3 inch
    flinput.f_Snd_DW3_9 = utils.tpa_to_kisq(cons_cstruct.f_Snd_DW3)
    flinput.f_Snd_DW9_20 = utils.tpa_to_kisq(cons_cstruct.f_Snd_DW6 + cons_cstruct.f_Snd_DW9)
    flinput.f_Snd_DW20 = utils.tpa_to_kisq(cons_cstruct.f_Snd_DW20)
    flinput.f_Rot_DW3_9 = utils.tpa_to_kisq(cons_cstruct.f_Rot_DW3)
    flinput.f_Rot_DW9_20 = utils.tpa_to_kisq(cons_cstruct.f_Rot_DW6 + cons_cstruct.f_Rot_DW9)
    flinput.f_Rot_DW20 = utils.tpa_to_kisq(cons_cstruct.f_Rot_DW20)
    flinput.f_Duff = utils.tpa_to_kisq(cons_cstruct.f_Duff)  # Duff Load
    flinput.f_DuffDepth = cons_cstruct.f_DufDep  # Depth
    flinput.region = region  # region
    flinput.season = season  # season
    flinput.fuelcat = fuelcat
    flinput.covergroup = covergroup  # covergroup
    cons_cstruct.cr_DuffType = str(dufftype)[11:].encode('ascii')
    
    #set environmental variables
    cons_cstruct.f_MoistDW10 = 10
    cons_cstruct.f_MoistDW1000 = 15
    cons_cstruct.f_MoistDuff = 40
    cons_cstruct.cr_LoadFN =  b""
    cons_cstruct.cr_EmiFN =  b""
    cons_cstruct.cr_FirIntFil =  b""
    cons_cstruct.cr_BatchEqu =  b"No"
    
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
    cons_cstruct.f_CriInt =           15.0
    
    c_fofem_lib.do_BRN_Init()
    c_fofem_lib.do_BCM_SetInputs(cons_cstruct, conout_cstruct)
    
    all_fuels = build_fuelbed(flinput, fuel_moistures, sigma_vals, sim_params)
    
    # c_fofem_lib.do_CM_Mngr(cons_cstruct, conout_cstruct, errmess_cchar) 
    hs.HSF_Mngr(flinput, con_out, env_var)
    fb.brn_run(all_fuels, 15, flinput, con_out, con, env_var, interactions, sim_params, dufftype)
    
    logging.debug(f"c errror message {b''.join([errmess_cchar[x] for x in range(100)]).decode()}")
    
    
    
    c_gf_TotConTPA = c_fofem_lib.get_gf_TotConTPA()
    
    # allcon_c = c_fofem_lib.get_allcon()
                 
    # for timestep in range(0,100):
        
    #     #assert con.all_consumption[timestep][4] + con.all_consumption[timestep][5] == pytest.approx(allcon_c[(timestep*20)+4] + allcon_c[(timestep*20)+ 5], abs = 1e-2), f"failed at index ({timestep},{45}), python = {con.all_consumption[timestep][4] + con.all_consumption[timestep][5]}, c = {allcon_c[(timestep*20)+4] + allcon_c[(timestep*20)+ 5]}"
    #     #assert con.all_consumption[timestep][6] + con.all_consumption[timestep][7] == pytest.approx(allcon_c[(timestep*20)+6] + allcon_c[(timestep*20)+ 7], abs = 1e-2), f"failed at index ({timestep},{67}), python = {con.all_consumption[timestep][6] + con.all_consumption[timestep][7]}, c = {allcon_c[(timestep*20)+6] + allcon_c[(timestep*20)+ 7]}"
    #     #assert con.all_consumption[timestep][8] + con.all_consumption[timestep][9] == pytest.approx(allcon_c[(timestep*20)+8] + allcon_c[(timestep*20)+ 9], abs = 1e-2), f"failed at index ({timestep},{89}), python = {con.all_consumption[timestep][8] + con.all_consumption[timestep][9]}, c = {allcon_c[(timestep*20)+8] + allcon_c[(timestep*20)+ 9]}"
        
    #     for fuelbed_index in range(len(all_fuels)):
    #         assert con.all_consumption[timestep][fuelbed_index] == pytest.approx(allcon_c[(timestep*20)+fuelbed_index], abs = 1e-2), f"failed at index ({timestep},{fuelbed_index}), python = {con.all_consumption[timestep][fuelbed_index]}, c = {allcon_c[(timestep*20)+fuelbed_index]}"
    # assert con.gf_TotConTPA == c_gf_TotConTPA
    
    s_FIC = fe.FIC_Put(d_SURat, d_dendry, term, test, wnoduff, cr_FS, all_fuels)
    fe.save_consumed_amounts(all_fuels, interactions, con, flinput, fuel_component, s_FIC, d_Time)
    fb.init_burnup_arrays(all_fuels, interactions)
    
    c_fofem_lib.do_Arrays()
    c_fofem_lib.do_FIC_Init()
    c_fofem_lib.do_FIC_Put(d_SURat, d_dendry, term, test, wnoduff, FS_cchar)
    c_fofem_lib.do_ES_SetComponents(iS_Init, af_TPA_cfloat, d_Time, es_cstruct)
 
    # assert con.d_cn_1kHr == es_cstruct.d_cn_1kHr
    # assert con.d_cn_10Hr == es_cstruct.d_cn_10Hr
    # assert con.d_cn_100HrSmoPerCent == es_cstruct.d_cn_100HrSmoPerCent
    # assert flinput.f_DW100 == es_cstruct.d_rm_100Hr

    #     c_fofem_lib.do_Arrays()
    #     c_fofem_lib.do_FIC_Init()
    #     for fic in d_FIC_array:
    #         fic.cr_FS = cr_FS.encode('ascii')
    #         fic.d_SIRat = component.sigma
    #         fic.d_dendry = component.dendry

    #     sigma_cdouble= ffi.new('double [20]')
    #     # sigma_cdouble[0] = 8200.0
    #     c_fofem_lib.set_sigma(sigma_cdouble)
    #     c_fofem_lib.do_ES_SetComponents(iS_Init, af_TPA_cfloat, d_Time, es_cstruct)
    #     # c_fofem_lib.do_FIC_Put(component.sigma, component.dendry, term, test, wnoduff, FS_cchar)

        # print(con.af_TPA)
        # print(flinput.f_DW100)
        # assert con.af_TPA == af_TPA_cfloat[0]
        # assert flinput.f_DW100 == es_cstruct.d_rm_100Hr
        

@pytest.mark.parametrize("d_DuffCon, d_HSFB, lit, onehr , tenhr, hunhr, thouhr, litper, oneper, tenper, hunper, thouper, d_Time, iS_Init, d_SURat, d_dendry, term, test, wnoduff, cr_FS", [
        (6800, 2300, 0.50, .12, .35, 1.0, 4.0, 20, 35, 15,  40, 20, 15, 0, sigma_vals.sigma_lit,     1,              2, 0.5, 1,  "F" ),
        (3693, 2000, 0.75, .18, .55, 2.0, 6.0, 20, 45, 25, 20, 25, 45, 1, sigma_vals.sigma_dw1,     2,              5, 0.4, 10,  "F" ), 
        (1800, 2000, 0.95, .28, .55, 2.0, 7.0, 20, 25, 85, 10, 19, 60, 1, sigma_vals.sigma_dw10,     3,              6, 0.3, 20,  "S" ), 
        ])
def test_es_calc(d_DuffCon, d_HSFB, lit, onehr , tenhr, hunhr, thouhr, litper, oneper, tenper, hunper, thouper, d_Time, iS_Init,d_SURat, d_dendry, term, test, wnoduff, cr_FS):
    con = Consumption()
    emi = Emission()
    ef = EmissionFactor()
    flinput = FuelloadInput()
    interactions = ComponentInteraction()
    fuel_component = FuelComponent()
    con_out = ConOutput()
    
    all_fuels = []
    d_WooLit_cdouble = ffi.new('double *')
    d_Duff_cdouble = ffi.new('double *')
    d_HSFB_cdouble = ffi.new('double *')
    d_pcSmo_cdouble = ffi.new('double *')
    d_time_cdouble = ffi.new('double *')
    af_TPA_cfloat = ffi.new('float *')
    es_cstruct = c_fofem_lib.get_ES_struct()

    d_WooLit_value = d_WooLit_cdouble[0]
    d_Duff_value = d_Duff_cdouble[0]
    d_HSFB_value = d_HSFB_cdouble[0]
    d_pcSmo_value = d_pcSmo_cdouble[0]
    d_time_value = d_time_cdouble[0]

    con.lit_con = lit
    con.dw1_con = onehr
    con.dw10_con = tenhr
    con.dw100_con = hunhr
    con.dw1k_con = thouhr
    con.percent_litsmo = litper
    con.percent_dw1smo = oneper
    con.percent_dw10smo = tenper
    con.percent_dw100smo = hunper
    con.percent_dw1ksmo = thouper

    es_cstruct.d_cn_Lit = lit
    es_cstruct.d_cn_1Hr = onehr
    es_cstruct.d_cn_10Hr = tenhr
    es_cstruct.d_cn_100Hr = hunhr
    es_cstruct.d_cn_1kHr = thouhr
    es_cstruct.d_cn_LitSmoPerCent = litper
    es_cstruct.d_cn_1HrSmoPerCent = oneper
    es_cstruct.d_cn_10HrSmoPerCent = tenper
    es_cstruct.d_cn_100HrSmoPerCent = hunper
    es_cstruct.d_cn_1kSmoPerCent = thouper

    c_fofem_lib.do_FIC_Init()
    c_fofem_lib.do_ES_SetComponents(iS_Init, af_TPA_cfloat, d_Time, es_cstruct)
    c_fofem_lib.do_ES_Calc(es_cstruct, d_WooLit_value, d_DuffCon, d_HSFB, d_pcSmo_value, d_time_value)
    s_FIC = fe.FIC_Put(d_SURat, d_dendry, term, test, wnoduff, cr_FS, all_fuels)
    fe.es_calc(con, emi, ef, interactions, flinput, fuel_component, con_out, all_fuels, s_FIC, d_DuffCon, d_HSFB, d_Time)
    # assert con.d_DuffCon == es_cstruct.d_DuffCon
    # assert con.d_SmoCon == pytest.approx(es_cstruct.d_SmoCon)
    # assert con.d_FlaCon == pytest.approx(es_cstruct.d_FlaCon)
    # assert emi.d_PM25F == pytest.approx(es_cstruct.d_PM25F)
    assert con.con_smo == pytest.approx(es_cstruct.dN_SmoCon)
    assert con.con_fla == pytest.approx(es_cstruct.dN_FlaCon)
    assert emi.d_CO2S == pytest.approx(es_cstruct.d_CO2S)
    assert emi.dN_CO2S == pytest.approx(es_cstruct.dN_CO2S)
    assert emi.dN_PM10F == pytest.approx(es_cstruct.dN_PM10F)

@pytest.mark.parametrize("d_DuffCon, d_HSFB, lit, onehr , tenhr, hunhr, thouhr, litper, oneper, tenper, hunper, thouper, d_Time, x, Covtyp,d_SURat, d_dendry, term, test, wnoduff, cr_FS ", [
        (6800, 2300, 0.50, .12, .35, 1.0, 4.0, 20, 35, 15,  40, 20, 15, 0, 0, sigma_vals.sigma_lit, 1, 2, 0.5, 1,  "F" ),
        (3693, 2000, 0.75, .18, .55, 2.0, 6.0, 20, 45, 25, 20, 25, 45, 0, 0,  2, sigma_vals.sigma_dw1, 5, 0.4, 10,  "F"), 
        (1800, 2000, 0.95, .28, .55, 2.0, 7.0, 20, 25, 85, 10, 19, 60, 0, 0,  3, sigma_vals.sigma_dw10, 6, 0.3, 20,  "S" ), 
        ])
def test_es_calcnew(d_DuffCon, d_HSFB, lit, onehr , tenhr, hunhr, thouhr, litper, oneper, tenper, hunper, thouper, d_Time, x, Covtyp, d_SURat, d_dendry, term, test, wnoduff, cr_FS):
    con = Consumption()
    conout = ConOutput()
    emi = Emission()
    expEF = Expanded_EmissionFactor()
    flinput = FuelloadInput()
    interactions = ComponentInteraction()
    expef = Expanded_EmissionFactor()
    fuel_component = FuelComponent()
    con_out = ConOutput()
    all_fuels = []

    d_WooLit_cdouble = ffi.new('double *')
    d_Duff_cdouble = ffi.new('double *')
    d_HSFB_cdouble = ffi.new('double *')
    d_time_cdouble = ffi.new('double *')
    f_FirInt_cfloat = ffi.new('float *')
    es_cstruct = c_fofem_lib.get_ES_struct()

    d_WooLit_value = d_WooLit_cdouble[0]
    d_Duff_value = d_Duff_cdouble[0]
    d_HSFB_value = d_HSFB_cdouble[0]
    d_time_value = d_time_cdouble[0]
    f_FirInt_value = f_FirInt_cfloat[0]

    con.lit_con = lit
    con.dw1_con = onehr
    con.dw10_con = tenhr
    con.dw100_con = hunhr
    con.dw1k_con = thouhr
    con.percent_litsmo = litper
    con.percent_dw1smo = oneper
    con.percent_dw10smo = tenper
    con.percent_dw100smo = hunper
    con.percent_dw1ksmo = thouper

    es_cstruct.d_cn_Lit = lit
    es_cstruct.d_cn_1Hr = onehr
    es_cstruct.d_cn_10Hr = tenhr
    es_cstruct.d_cn_100Hr = hunhr
    es_cstruct.d_cn_1kHr = thouhr
    es_cstruct.d_cn_LitSmoPerCent = litper
    es_cstruct.d_cn_1HrSmoPerCent = oneper
    es_cstruct.d_cn_10HrSmoPerCent = tenper
    es_cstruct.d_cn_100HrSmoPerCent = hunper
    es_cstruct.d_cn_1kSmoPerCent = thouper

    s_FIC = fe.FIC_Put(d_SURat, d_dendry, term, test, wnoduff, cr_FS, all_fuels)
    c_fofem_lib.do_ES_Calc_NEW(es_cstruct, d_WooLit_value, d_DuffCon, d_HSFB, d_time_value, f_FirInt_value)
    fe.GetUrbanski_EFs(expEF, x, Covtyp)
    fe.ES_Calc_New(con, con_out, emi, expef, flinput, interactions, fuel_component, all_fuels, s_FIC, d_DuffCon, d_HSFB , d_Time)
    #Testing only consumption for now
    assert con.con_smo == pytest.approx(es_cstruct.dN_SmoCon)
    assert con.con_fla == pytest.approx(es_cstruct.dN_FlaCon)


# Test case for 'Western Forest - Rx'
@pytest.mark.parametrize("x, Covtype, f_CriInt, cr_Fla, cr_Duff, cr_Woody, cr_Path, cr_Grp", [
    (0, 'Western Forest - Rx', 15, '','','','src\\py_fofem\\data','3')
])
def test_GetUrbanski_EFs_WesternForest(x, Covtype, f_CriInt, cr_Fla, cr_Duff, cr_Woody, cr_Path, cr_Grp):
    expEF = Expanded_EmissionFactor()
    
    # filepath = 'src/py_fofem/data/Emission_Factors.csv'

    cr_Grp_char = ffi.new('char[200]', cr_Grp.encode('utf-8'))
    cr_Path_char = ffi.new('char[200]', cr_Path.encode('utf-8'))
    cr_Fla_char = ffi.new('char[200]', cr_Fla.encode('utf-8'))
    cr_Duff_char = ffi.new('char[200]', cr_Duff.encode('utf-8'))
    cr_Woody_char = ffi.new('char[200]', cr_Woody.encode('utf-8'))
    errmes_cchar = ffi.new('char[256]')
    cons_input_cstruct = ffi.new('d_CI *')
    cons_input_cstruct.f_CriInt = f_CriInt
    cons_input_cstruct.cr_EmiFla = cr_Fla_char
    cons_input_cstruct.cr_EmiDuf = cr_Duff_char
    cons_input_cstruct.cr_EmiSmo = cr_Woody_char

    c_fofem_lib.do_LoadFile(cr_Path_char, errmes_cchar)
    print(f"do_LoadFile Error: {ffi.string(errmes_cchar)}")

    c_fofem_lib.do_SetEF_ShortTerm_FlaSmo(cr_Grp_char, cons_input_cstruct, errmes_cchar)
    print(f"do_SetEF_ShortTerm_FlaSmo Error: {ffi.string(errmes_cchar)}")

    fe.GetUrbanski_EFs(expEF, x, Covtype)

    assert expEF.gf_fPM25 == pytest.approx(cons_input_cstruct.f_fPM25)
    assert expEF.gf_fCO2 == pytest.approx(cons_input_cstruct.f_fCO2)

# Test case for 'Duff RSC'
@pytest.mark.parametrize("x, Covtype, f_CriInt, cr_Fla, cr_Duff, cr_Woody, cr_Path, cr_Grp", [
    (100, 'Duff RSC', 15, '','','','src\\py_fofem\\data','8')
])
def test_GetUrbanski_EFs_DuffRSC(x, Covtype, f_CriInt, cr_Fla, cr_Duff, cr_Woody, cr_Path, cr_Grp):
    expEF = Expanded_EmissionFactor()
    
    # filepath = 'src/py_fofem/data/Emission_Factors.csv'

    cr_Grp_char = ffi.new('char[200]', cr_Grp.encode('utf-8'))
    cr_Path_char = ffi.new('char[200]', cr_Path.encode('utf-8'))
    cr_Fla_char = ffi.new('char[200]', cr_Fla.encode('utf-8'))
    cr_Duff_char = ffi.new('char[200]', cr_Duff.encode('utf-8'))
    cr_Woody_char = ffi.new('char[200]', cr_Woody.encode('utf-8'))
    errmes_cchar = ffi.new('char[256]')
    cons_input_cstruct = ffi.new('d_CI *')
    cons_input_cstruct.f_CriInt = f_CriInt
    cons_input_cstruct.cr_EmiFla = cr_Fla_char
    cons_input_cstruct.cr_EmiDuf = cr_Duff_char
    cons_input_cstruct.cr_EmiSmo = cr_Woody_char

    c_fofem_lib.do_LoadFile(cr_Path_char, errmes_cchar)
    print(f"do_LoadFile Error: {ffi.string(errmes_cchar)}")

    c_fofem_lib.do_SetEF_DuffRSC(cr_Grp_char, cons_input_cstruct, errmes_cchar)
    print(f"do_SetEF_DuffRSC Error: {ffi.string(errmes_cchar)}")

    fe.GetUrbanski_EFs(expEF, x, Covtype)

    assert expEF.gf_dPM25 == pytest.approx(cons_input_cstruct.f_dPM25)
    assert expEF.gf_dCO2 == pytest.approx(cons_input_cstruct.f_dCO2)

# Test case for 'Woody RSC'
@pytest.mark.parametrize("x, Covtype, f_CriInt, cr_Fla, cr_Duff, cr_Woody, cr_Path, cr_Grp", [
    (100, 'Woody RSC', 15, '','','','src\\py_fofem\\data','7')
])
def test_GetUrbanski_EFs_WoodyRSC(x, Covtype, f_CriInt, cr_Fla, cr_Duff, cr_Woody, cr_Path, cr_Grp):
    expEF = Expanded_EmissionFactor()
    
    # filepath = 'src/py_fofem/data/Emission_Factors.csv'

    cr_Grp_char = ffi.new('char[200]', cr_Grp.encode('utf-8'))
    cr_Path_char = ffi.new('char[200]', cr_Path.encode('utf-8'))
    cr_Fla_char = ffi.new('char[200]', cr_Fla.encode('utf-8'))
    cr_Duff_char = ffi.new('char[200]', cr_Duff.encode('utf-8'))
    cr_Woody_char = ffi.new('char[200]', cr_Woody.encode('utf-8'))
    errmes_cchar = ffi.new('char[256]')
    cons_input_cstruct = ffi.new('d_CI *')
    cons_input_cstruct.f_CriInt = f_CriInt
    cons_input_cstruct.cr_EmiFla = cr_Fla_char
    cons_input_cstruct.cr_EmiDuf = cr_Duff_char
    cons_input_cstruct.cr_EmiSmo = cr_Woody_char

    c_fofem_lib.do_LoadFile(cr_Path_char, errmes_cchar)
    print(f"do_LoadFile Error: {ffi.string(errmes_cchar)}")

    c_fofem_lib.do_SetEF_CoarseWoodRSC(cr_Grp_char, cons_input_cstruct, errmes_cchar)
    print(f"do_SetEF_CoarseWoodRSC Error: {ffi.string(errmes_cchar)}")

    fe.GetUrbanski_EFs(expEF, x, Covtype)

    assert expEF.gf_sPM25 == pytest.approx(cons_input_cstruct.f_sPM25)
    assert expEF.gf_sCO2 == pytest.approx(cons_input_cstruct.f_sCO2)

#Test for obtaining user-input EFs
@pytest.mark.parametrize("filepath, filter_by, filter_value, Brntype", [
    ('src/py_fofem/data/Emission_Factors.csv','# Cover Type', 'Duff RSC','D')
])
def test_GetUserinput_EFs_Duff(filepath, filter_by, filter_value, Brntype):
    expEF = Expanded_EmissionFactor()
    fe.GetUserinput_EFs(expEF, filepath, filter_by, filter_value, Brntype, emission_mapping = None, skiprows  = 1)
    assert expEF.gf_dCO2 == 1371

#Test for obtaining user-input EFs
@pytest.mark.parametrize("filepath, filter_by, filter_value, Brntype", [
    ('src/py_fofem/data/Emission_Factors.csv','# Cover Type', 'Western Forest - Rx','F')
])
def test_GetUserinput_EFs_Fla(filepath, filter_by, filter_value, Brntype):
    expEF = Expanded_EmissionFactor()
    fe.GetUserinput_EFs(expEF, filepath, filter_by, filter_value, Brntype, emission_mapping = None, skiprows  = 1)
    assert expEF.gf_fPM25 == 17.57

#Test for obtaining user-input EFs
@pytest.mark.parametrize("filepath, filter_by, filter_value, Brntype", [
    ('src/py_fofem/data/Emission_Factors.csv','# Cover Type', 'Woody RSC','S'),
])
def test_GetUserinput_EFs_Smo(filepath, filter_by, filter_value, Brntype):
    expEF = Expanded_EmissionFactor()
    fe.GetUserinput_EFs(expEF, filepath, filter_by, filter_value, Brntype, emission_mapping = None, skiprows  = 1)
    assert expEF.gf_sPM25 == 33
