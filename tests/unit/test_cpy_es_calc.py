from cffi import FFI
import logging
import math
import pytest
import numpy as np
import ctypes
import pandas as pd

from py_fofem.datatypes import SigmaVals, FuelComponent, Emission, EmissionFactor, EmiOutput, Consumption, ConOutput, GlobalStatic, FuelloadInput, ComponentInteraction, Expanded_EmissionFactor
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

    con.d_cn_Lit = lit
    con.d_cn_1Hr = onehr
    con.d_cn_10Hr = tenhr
    con.d_cn_100Hr = hunhr
    con.d_cn_1kHr = thouhr
    con.d_cn_LitSmoPerCent = litper
    con.d_cn_1HrSmoPerCent = oneper
    con.d_cn_10HrSmoPerCent = tenper
    con.d_cn_100HrSmoPerCent = hunper
    con.d_cn_1kSmoPerCent = thouper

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
glob_defines = GlobalStatic()
@pytest.mark.parametrize("d_SURat, d_dendry, term, test, wnoduff, cr_FS", [
                (sigma_vals.e_SURat_DW1     , 300,                         1, 5, 2, "F"),
                (-100     , 300,                         1, 5, 2, "F"),
                (sigma_vals.e_SURat_DW10    , 301.5,                       -0.1, -2, 4.5, "F"),
                (sigma_vals.e_SURat_DW100   , 455,                         0.2, 0.1, 10, "S"),
                (sigma_vals.e_SURat_DWk_3_6 , glob_defines.Snd_dendry,   0, 0, 0,  ""),
                (sigma_vals.e_SURat_DWk_6_9 , glob_defines.Snd_dendry,   1, 2, 3,  "F"),
                (sigma_vals.e_SURat_DWk_9_20, glob_defines.Snd_dendry,   2, 5, 6,  "S"),
                (sigma_vals.e_SURat_DWk_20  , glob_defines.Snd_dendry,   1, 100, 40,  "F"),
                (sigma_vals.e_SURat_DWk_3_6 , glob_defines.Rot_dendry,   2, 0.5, 20,  "S"),
                (sigma_vals.e_SURat_DWk_6_9 , glob_defines.Rot_dendry,   3, 0.1, 0.5,  "S"),
                (sigma_vals.e_SURat_DWk_9_20, glob_defines.Rot_dendry,   4, -2, -1,  "S"),
                (sigma_vals.e_SURat_DWk_20  , glob_defines.Rot_dendry,   6, 8.4, 100,  "S"),
])
def test_fic_funcs(d_SURat, d_dendry, term, test, wnoduff, cr_FS):
    fics = fe.FIC()
  
    fics.d_SURat = d_SURat
    print(fics.d_SURat)
    fics.d_dendry = d_dendry
    fics.term = term
    fics.test = test
    fics.wnoduff = wnoduff
    fics.cr_FS = cr_FS

    d_SURat_cdouble = ffi.new('double *')
    d_dendry_cdouble = ffi.new('double *')
    term_cdouble = ffi.new('double *')
    test_cdouble = ffi.new('double *')
    wnoduff_cdouble = ffi.new('double *')
    cr_FS_cchar = ffi.new('char *')

    d_SURat_value = d_SURat_cdouble[0]
    d_dendry_value = d_dendry_cdouble[0]
    term_value = term_cdouble[0]
    test_value = test_cdouble[0]
    wnoduff_value = wnoduff_cdouble[0]
    
    # for fic in fic_cases:    

    cr_FS_cbyte = (cr_FS).encode('ascii')
    cr_FS_value = cr_FS_cbyte
    # logging.debug("sigma: " + str(fic.d_SURat))
    #print(type(fic.d_SIRat))
    fe.FIC_Put(fics, d_SURat, d_dendry, term, test, wnoduff, cr_FS)
    py_out_fic1k = fe.FIC_1kSmoPercent(d_SURat, wnoduff,cr_FS, sigma_vals)
    py_out_ficsmopercent = fe.FIC_SmoPercent(fics, d_SURat)
    py_out_ficpercent = fe.FIC_Percent(d_SURat, wnoduff, cr_FS)
    # logging.debug("FIC row:" + str(fe.FICs[0]))

    c_fofem_lib.do_FIC_Put(d_SURat_value, d_dendry_value, term_value, test_value, wnoduff_value, cr_FS_value)

    c_out_fic1k = c_fofem_lib.do_FIC_1kSmoPercent()

    c_out_ficsmopercent = c_fofem_lib.do_FIC_SmoPercent(d_SURat_value)

    c_out_ficpercent = c_fofem_lib.do_FIC_Percent()

    # assert py_out_ficpercent == c_out_ficpercent
    assert py_out_ficsmopercent == c_out_ficsmopercent
    assert py_out_fic1k == c_out_fic1k

# def test_es_setcomp():
#     con = Consumption()
#     glob_defines = glob.Global_Vars()
    
#     emissions_cstruct = ffi.new("d_ES *")
#     aix_cint = ffi.new('int *')
    
#     test_cases = [#(i, d_Rem, d_Con),
#                   (0, 0, 0),
#                   (0, 1, 2),
#                   (4, 0.5, 6),
#                   (7, 8.5, 3),
#                   (3, 100, -5),
#                   (8, 0, 6),
#                   (1, 5, 0)
#                   ]
#     test_fuels = [#(aix, f_sigma),
#                   (0, 0),
#                   (1,5.91),
#                   (2, 12.7),
#                   (3, 20),
#                   (4, 31),
#                   (5, 105.5),
#                   (6, 394),
#                   (7, 1490),
#                   (8, 8300)
#                   ]
#     for aix, f_sigma in test_fuels:
#         aix_cint[0] = aix
#         fofem_lib.BRN_SetFuel(aix_cint, b'', 0, 0, f_sigma)
#         glob_defines.sigma[aix] = f_sigma
    
#     for i, d_Rem, d_Con in test_cases:
        
#         fe.ES_SetComp(i, d_Rem, d_Con, con, glob_defines)
#         fofem_lib.ES_SetComp(i, d_Rem, d_Con, emissions_cstruct)
        
#         assert con.d_cn_1kSmoPerCent == emissions_cstruct.d_cn_1kSmoPerCent
#         assert con.d_cn_100HrSmoPerCent == emissions_cstruct.d_cn_100HrSmoPerCent
#         assert con.d_cn_10HrSmoPerCent == emissions_cstruct.d_cn_10HrSmoPerCent
#         assert con.d_cn_1HrSmoPerCent == emissions_cstruct.d_cn_1HrSmoPerCent
#         assert con.d_cn_LitSmoPerCent == emissions_cstruct.d_cn_LitSmoPerCent
        
# def test_setcomponants():
#     con = Consumption()
#     glob_defines = glob.Global_Vars()
#     sigma_vals = SigmaVals()
    
#     ES_cstruct = ffi.new("d_ES *")
#     af_TPA_cfloat = ffi.new("float *")
    
#     test_cases = [#(iS_Init, d_Time),
#                   (1, 0),
#                   (0, 0),
#                   (0, 15),
#                   (0, 15),
#                   (0, 30),
#                   (0, 45),
#                   (0, 60),
#                   ]
    
#     for iS_Init, d_Time in test_cases:
        
#         py_out = fe.ES_SetComponents(iS_Init, d_Time, con, sigma_vals, glob_defines)
#         c_out = fofem_lib.ES_SetComponents (iS_Init, af_TPA_cfloat, d_Time, ES_cstruct)
        
#         assert py_out == c_out


@pytest.mark.parametrize("sigma", [
        (sigma_vals.e_SURat_DWk_6_9),
        (sigma_vals.e_SURat_DW10), 
        (sigma_vals.e_SURat_DWk_20), 
        ])
def test_save_consumed_amounts(sigma):  
    flinput = FuelloadInput()
    interactions = ComponentInteraction()
    con = Consumption()
    fuel_component = FuelComponent()
    
    index = 0
    i_cdouble = ffi.new('int *')
    d_Rem_cdouble = ffi.new('double *')
    d_Con_cdouble = ffi.new('double *')
    sigma_cdouble = ffi.new('double [20]')
    es_cstruct = c_fofem_lib.get_ES_struct()

    i_cdoublevalue = i_cdouble[0]
    d_Remvalue = d_Rem_cdouble[0]
    d_Convalue = d_Con_cdouble[0]

    fuelbed_def = [
        #(sigma)
        (sigma_vals.e_SURat_DWk_6_9),
        (sigma_vals.e_SURat_DW10),
        (sigma_vals.e_SURat_DWk_20)]
    all_fuels = [ ]

    for (sigma) in fuelbed_def:
        fuel_component.sigma = sigma

    for fuel_component in all_fuels:
        sigma_cdouble[index] = fuel_component.sigma
        index = index + 1


    c_fofem_lib.set_sigma(sigma_cdouble)

    fe.save_consumed_amounts(all_fuels, interactions, con, sigma_vals, flinput, fuel_component)
    c_fofem_lib.do_ES_SetComp(i_cdoublevalue, d_Remvalue, d_Convalue, es_cstruct)
    c_fofem_lib.do_ES_SetComponents
    assert con.d_cn_1kHr == es_cstruct.d_cn_1kHr
    assert con.d_cn_100HrSmoPerCent == es_cstruct.d_cn_100HrSmoPerCent
    assert flinput.f_DW100 == es_cstruct.d_rm_100Hr


@pytest.mark.parametrize("d_DuffCon, d_HSFB, lit, onehr , tenhr, hunhr, thouhr, litper, oneper, tenper, hunper, thouper", [
        (6800, 2300, 0.50, .12, .35, 1.0, 4.0, 20, 35, 15,  40, 20),
        (3693, 2000, 0.75, .18, .55, 2.0, 6.0, 20, 45, 25, 20, 25), 
        (1800, 2000, 0.95, .28, .55, 2.0, 7.0, 20, 25, 85, 10, 19), 
        ])
def test_es_calc(d_DuffCon, d_HSFB, lit, onehr , tenhr, hunhr, thouhr, litper, oneper, tenper, hunper, thouper):
    con = Consumption()
    emi = Emission()
    ef = EmissionFactor()
    flinput = FuelloadInput()
    interactions = ComponentInteraction()
    fuel_component = FuelComponent()

    all_fuels = []
    d_WooLit_cdouble = ffi.new('double *')
    d_Duff_cdouble = ffi.new('double *')
    d_HSFB_cdouble = ffi.new('double *')
    d_pcSmo_cdouble = ffi.new('double *')
    d_time_cdouble = ffi.new('double *')
    es_cstruct = c_fofem_lib.get_ES_struct()

    d_WooLit_value = d_WooLit_cdouble[0]
    d_Duff_value = d_Duff_cdouble[0]
    d_HSFB_value = d_HSFB_cdouble[0]
    d_pcSmo_value = d_pcSmo_cdouble[0]
    d_time_value = d_time_cdouble[0]

    con.d_cn_Lit = lit
    con.d_cn_1Hr = onehr
    con.d_cn_10Hr = tenhr
    con.d_cn_100Hr = hunhr
    con.d_cn_1kHr = thouhr
    con.d_cn_LitSmoPerCent = litper
    con.d_cn_1HrSmoPerCent = oneper
    con.d_cn_10HrSmoPerCent = tenper
    con.d_cn_100HrSmoPerCent = hunper
    con.d_cn_1kSmoPerCent = thouper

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

    c_fofem_lib.do_ES_Calc(es_cstruct, d_WooLit_value, d_DuffCon, d_HSFB, d_pcSmo_value, d_time_value)
    fe.es_calc(con, emi, ef, interactions, flinput, fuel_component, all_fuels, d_DuffCon, d_HSFB)
    # assert con.d_DuffCon == es_cstruct.d_DuffCon
    # assert con.d_SmoCon == pytest.approx(es_cstruct.d_SmoCon)
    # assert con.d_FlaCon == pytest.approx(es_cstruct.d_FlaCon)
    # assert emi.d_PM25F == pytest.approx(es_cstruct.d_PM25F)
    assert con.dN_SmoCon == pytest.approx(es_cstruct.dN_SmoCon)
    assert con.dN_FlaCon == pytest.approx(es_cstruct.dN_FlaCon)
    assert emi.d_CO2S == pytest.approx(es_cstruct.d_CO2S)
    assert emi.dN_CO2S == pytest.approx(es_cstruct.dN_CO2S)
    assert emi.dN_PM10F == pytest.approx(es_cstruct.dN_PM10F)

@pytest.mark.parametrize("d_DuffCon, d_HSFB, lit, onehr , tenhr, hunhr, thouhr, litper, oneper, tenper, hunper, thouper", [
        (6800, 2300, 0.50, .12, .35, 1.0, 4.0, 20, 35, 15,  40, 20),
        (3693, 2000, 0.75, .18, .55, 2.0, 6.0, 20, 45, 25, 20, 25), 
        (1800, 2000, 0.95, .28, .55, 2.0, 7.0, 20, 25, 85, 10, 19), 
        ])
def test_es_calcnew(d_DuffCon, d_HSFB, lit, onehr , tenhr, hunhr, thouhr, litper, oneper, tenper, hunper, thouper):
    con = Consumption()
    conout = ConOutput()
    emi = Emission()
    ef = EmissionFactor()
    flinput = FuelloadInput()
    interactions = ComponentInteraction()
    expef = Expanded_EmissionFactor()
    fuel_component = FuelComponent()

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

    con.d_cn_Lit = lit
    con.d_cn_1Hr = onehr
    con.d_cn_10Hr = tenhr
    con.d_cn_100Hr = hunhr
    con.d_cn_1kHr = thouhr
    con.d_cn_LitSmoPerCent = litper
    con.d_cn_1HrSmoPerCent = oneper
    con.d_cn_10HrSmoPerCent = tenper
    con.d_cn_100HrSmoPerCent = hunper
    con.d_cn_1kSmoPerCent = thouper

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


    c_fofem_lib.do_ES_Calc_NEW(es_cstruct, d_WooLit_value, d_DuffCon, d_HSFB, d_time_value, f_FirInt_value)
    fe.ES_Calc_New(con, sigma_vals, emi, conout, expef, flinput, interactions, fuel_component, all_fuels, d_DuffCon, d_HSFB)
    #Testing only consumption
    assert con.dN_SmoCon == pytest.approx(es_cstruct.dN_SmoCon)
    assert con.dN_FlaCon == pytest.approx(es_cstruct.dN_FlaCon)

@pytest.mark.parametrize("x, Covtype", [
        (0, 'Western Forest - Rx'),
        (1, 'Western Forest - WF'), 
        (2, 'Grassland'), 
        (100, 'Woody RSC'), 
        ])
def test_GetUrbanski_EFs(x, Covtype):
    expEF = Expanded_EmissionFactor()
    filepath = 'src/py_fofem/data/Emission_Factors.csv'
    cr_path_char = ffi.new('char *')
    errmes_cchar = ffi.new('char *')

    # fe.GetUrbanski_EFs(expEF, x, Covtype, filepath)


