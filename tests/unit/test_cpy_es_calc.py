from cffi import FFI
import logging
import pytest
import numpy as np
import pandas as pd


from py_fofem.datatypes import SigmaVals, FuelComponent, Consumption, GlobalStatic, EmissionFactor, FuelloadInput, e_Covergroup, e_Region
import py_fofem.es_calc as fe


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
    (0.50, .12, .35, 1.0, 4.0, 0.20, 0.35, 0.15,  0.40, 0.20),
    (0.75, .18, .55, 2.0, 6.0, 0.20, 0.45, 0.25, 0.20, 0.25), 
    ])
def test_ES_FlaSmo(lit, onehr , tenhr, hunhr, thouhr, litper, oneper, tenper, hunper, thouper):
    con_per_dt = Consumption()
    f_SmoWL_cfloat = ffi.new('float *')
    f_FlaWL_cfloat = ffi.new('float *')
    f_Smo1k_cfloat = ffi.new('float *')
    f_Fla1k_cfloat = ffi.new('float *')
    es_cstruct = c_fofem_lib.get_ES_struct()

    con_per_dt.lit_con = lit
    con_per_dt.dw1_con = onehr
    con_per_dt.dw10_con = tenhr
    con_per_dt.dw100_con = hunhr
    con_per_dt.dw1k_con = thouhr
    con_per_dt.percent_litsmo = litper
    con_per_dt.percent_dw1smo = oneper
    con_per_dt.percent_dw10smo = tenper
    con_per_dt.percent_dw100smo = hunper
    con_per_dt.percent_dw1ksmo = thouper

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
  
    fe.calc_fla_smo_dt(con_per_dt)
    c_fofem_lib.do_ES_FlaSmo(es_cstruct, f_SmoWL_cfloat, f_FlaWL_cfloat, f_Smo1k_cfloat, f_Fla1k_cfloat )
    assert con_per_dt.con_fla_dw == pytest.approx(f_FlaWL_cfloat[0] + f_Fla1k_cfloat[0])
    assert con_per_dt.con_smo_dw == pytest.approx(f_SmoWL_cfloat[0] + f_Smo1k_cfloat[0])


sigma_vals = SigmaVals()
sim_params = GlobalStatic()
@pytest.mark.parametrize("d_SURat, d_dendry, term, test, wnoduff, cr_FS", [
                (sigma_vals.sigma_lit,     1,              2, 0.5, 1,  "F" ),
                (sigma_vals.sigma_dw1,     2,              5, 0.4, 10,  "F" ),
                (sigma_vals.sigma_dw10,     3,              6, 0.3, 20,  "S" ),
                (sigma_vals.sigma_dw100,    4,              8, 0.2, 100,  "S" ),  
                (sigma_vals.sigma_dw3_6 , sim_params.sound_density, 1, 5, 2, "F"),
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
    #all_fuels = [FuelComponent() for _ in fuelbed_def]
    all_fuels = []
    for (sigma, dendry) in fuelbed_def: #make a list of instances of the FuelComponent stuct for each fuel component
        fuel_component = FuelComponent()
        fuel_component.sigma = sigma
        fuel_component.dendry = dendry
        all_fuels.append(fuel_component)
        
    s_FIC = fe.FireIntensityClass(all_fuels)

    for i, fuel_component in enumerate(all_fuels):
        sigma_cdouble[i] = fuel_component.sigma
        d_dendry_cdouble[i] = fuel_component.dendry

    fe.populate_fic(d_SURat, d_dendry, term, test, wnoduff, cr_FS, s_FIC)
    
    c_fofem_lib.do_FIC_Init()
    c_fofem_lib.do_FIC_Put(d_SURat, d_dendry, term, test, wnoduff, FS_cchar)
    
    # print("FS_cchar:", ffi.string(FS_cchar).decode('ascii'))
    
    py_out_ficpercent, total_dw_con = fe.get_tot_con(s_FIC)
    c_out_ficpercent = c_fofem_lib.do_FIC_Percent()
    

    if d_SURat >= sigma_vals.sigma_dw100:
        py_out_ficsmopercent = fe.get_percent_smoldering(d_SURat, s_FIC)
        c_out_ficsmopercent = c_fofem_lib.do_FIC_SmoPercent(d_SURat)
    else: 
        py_out_ficsmopercent = fe.get_percent_smoldering(d_SURat, s_FIC)
        c_out_ficsmopercent =c_fofem_lib.do_FIC_1kSmoPercent()
        
    assert py_out_ficsmopercent == c_out_ficsmopercent
    assert py_out_ficpercent == c_out_ficpercent

    
# Test case for 'Western Forest - Rx'
@pytest.mark.parametrize("f_CriInt, cr_Fla, cr_Duff, cr_Woody, cr_Grp, fire_type, key, region, covergroup", [
    (15, '','','','3', "rx", "f", e_Region.InteriorWest, e_Covergroup.CGNone), # western rx
    (15, '','','','8', "wf", "d", e_Region.NorthEast, e_Covergroup.BalBRWSpr), # duff
    (15, '','','','7', "rx", "s", e_Region.PacificWest, e_Covergroup.Ponderosa),  # woody smolder
    (15, '','','','1', "wf", "f", e_Region.SouthEast, e_Covergroup.CoastPlain),  # southeast
    (15, '','','','4', "wf", "f", e_Region.PacificWest, e_Covergroup.Ponderosa),  # western wf
    (15, '','','','5', "wf", "f", e_Region.PacificWest, e_Covergroup.ShrubGroup),  # shrub
    (15, '','','','6', "wf", "f", e_Region.InteriorWest, e_Covergroup.GrassGroup)  # grass
])
def test_GetUrbanski_EFs(f_CriInt, cr_Fla, cr_Duff, cr_Woody, cr_Grp, fire_type, key, region, covergroup):
    ef = EmissionFactor()
    flinput = FuelloadInput()
    path = 'src\\py_fofem\\data'
    cr_Grp_char = ffi.new('char[200]', cr_Grp.encode('utf-8'))
    cr_Path_char = ffi.new('char[300]', path.encode('utf-8'))
    cr_Fla_char = ffi.new('char[200]', cr_Fla.encode('utf-8'))
    cr_Duff_char = ffi.new('char[200]', cr_Duff.encode('utf-8'))
    cr_Woody_char = ffi.new('char[200]', cr_Woody.encode('utf-8'))
    errmes_cchar = ffi.new('char[256]')
    cons_input_cstruct = ffi.new('d_CI *')
    cons_input_cstruct.f_CriInt = f_CriInt
    cons_input_cstruct.cr_EmiFla = cr_Fla_char
    cons_input_cstruct.cr_EmiDuf = cr_Duff_char
    cons_input_cstruct.cr_EmiSmo = cr_Woody_char
    flinput.region = region
    flinput.covergroup = covergroup

    c_fofem_lib.do_LoadFile(cr_Path_char, errmes_cchar)
    error_mess = ffi.string(errmes_cchar)
    print(f"do_LoadFile Error: {error_mess}")

    #c_fofem_lib.do_SetEF_ShortTerm_FlaSmo(cr_Grp_char, cons_input_cstruct, errmes_cchar)
    #c_fofem_lib.do_SetEF_DuffRSC(cr_Grp_char, cons_input_cstruct, errmes_cchar)
    #c_fofem_lib.do_SetEF_CoarseWoodRSC(cr_Grp_char, cons_input_cstruct, errmes_cchar)
    #print(f"do_SetEF_ShortTerm_FlaSmo Error: {ffi.string(errmes_cchar)}")

    fe.set_emission_factors(ef, flinput, fire_type, 1)
    
    pm25_py = getattr(ef, f"pm25{key}")
    pm10_py = getattr(ef, f"pm10{key}")
    co2_py = getattr(ef, f"co2{key}")
    co_py = getattr(ef, f"co{key}")
    ch4_py = getattr(ef, f"ch4{key}")
    nox_py = getattr(ef, f"nox{key}")
    so2_py = getattr(ef, f"so2{key}")

    if key == "f":
        c_fofem_lib.do_SetEF_ShortTerm_FlaSmo(cr_Grp_char, cons_input_cstruct, errmes_cchar)
        assert pm25_py == pytest.approx(cons_input_cstruct.f_fPM25, 1e-1)
        assert pm10_py == pytest.approx(cons_input_cstruct.f_fPM10, 1e-1)
        assert co2_py == pytest.approx(cons_input_cstruct.f_fCO2, 1e-1)
        assert co_py == pytest.approx(cons_input_cstruct.f_fCO, 1e-1)
        assert ch4_py == pytest.approx(cons_input_cstruct.f_fCH4, 1e-1)
        assert nox_py == pytest.approx(cons_input_cstruct.f_fNOX, 1e-1)
        assert so2_py == pytest.approx(cons_input_cstruct.f_fSO2, 1e-1)
    elif key == "s":
        c_fofem_lib.do_SetEF_CoarseWoodRSC(cr_Grp_char, cons_input_cstruct, errmes_cchar)
        assert pm25_py == pytest.approx(cons_input_cstruct.f_sPM25, 1e-1)
        assert pm10_py == pytest.approx(cons_input_cstruct.f_sPM10, 1e-1)
        assert co2_py == pytest.approx(cons_input_cstruct.f_sCO2, 1e-1)
        assert co_py == pytest.approx(cons_input_cstruct.f_sCO, 1e-1)
        assert ch4_py == pytest.approx(cons_input_cstruct.f_sCH4, 1e-1)
        assert nox_py == pytest.approx(cons_input_cstruct.f_sNOX, 1e-1)
        assert so2_py == pytest.approx(cons_input_cstruct.f_sSO2, 1e-1)
    elif key == "d":
        c_fofem_lib.do_SetEF_DuffRSC(cr_Grp_char, cons_input_cstruct, errmes_cchar)
        assert pm25_py == pytest.approx(cons_input_cstruct.f_dPM25, 1e-1)
        assert pm10_py == pytest.approx(cons_input_cstruct.f_dPM10, 1e-1)
        assert co2_py == pytest.approx(cons_input_cstruct.f_dCO2, 1e-1)
        assert co_py == pytest.approx(cons_input_cstruct.f_dCO, 1e-1)
        assert ch4_py == pytest.approx(cons_input_cstruct.f_dCH4, 1e-1)
        assert nox_py == pytest.approx(cons_input_cstruct.f_dNOX, 1e-1)
        assert so2_py == pytest.approx(cons_input_cstruct.f_dSO2, 1e-1)