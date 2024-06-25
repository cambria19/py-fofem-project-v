from cffi import FFI
import logging
import math
import pytest

import py_fofem.duff as fd
import py_fofem.burnup as fb
from py_fofem.datatypes import *
from py_fofem.run_fofem import build_fuelbed, set_env_var
import py_fofem.herb_shrub_foliage as hs
import py_fofem.utils as utils

def fofem_assert_equal(value_a, value_b, failure_string, abs_diff, nan_equal=1):
    assert ((value_a == pytest.approx(value_b, abs=abs_diff)) or (math.isnan(value_a) and math.isnan(value_b) and nan_equal)), failure_string
                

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

#test heat exchange
@pytest.mark.parametrize("dia, tf, ts, cond, u, d", [
                        ( 10, 502, 302, 0.15, 0, 0),
                        ( 5.75e-5, 502, 302, 0.15, 1, 2),
                        ( 0.2, 301.5, 275.3, 0.02, 10, 25),
                        ( 3.4, 894.1, 778, 0.4, 25, 45),
                        ( 0.0004878, 826.5221559, 327.5, 0.1549, 10, 5)
    ])
def test_heatexchange(u, d, dia, tf, ts, cond):

    #logging.debug("u = " + str(u) + " , d = " + str(d))
    c_fofem_lib.do_BRN_SetFireDat(0, 0, 0, u, d, 0,  0, 0, 0, 0, 0)

    hfm_cdouble = ffi.new('double *')
    hbar_cdouble = ffi.new('double *')
    en_cdouble = ffi.new('double *')
    hfm, hbar, enu = fb.calc_heatflux(dia, tf, ts, cond, u, d) 
    c_fofem_lib.do_HeatExchange(dia, tf, ts, hfm_cdouble, hbar_cdouble, cond, en_cdouble) 

    
    assert hfm == pytest.approx(hfm_cdouble[0])
    assert hbar == pytest.approx(hbar_cdouble[0], abs=1e-8)
    assert enu == pytest.approx(en_cdouble[0], abs=1e-8)
        
#test drytime
@pytest.mark.parametrize("enu, theta", [
                  (1, 0), 
                  (3, 5),
                  (5, 3)
                  ])
def test_dry_time(enu, theta):
        
    py_out = fb.calc_time_till_drying(enu, theta)
    c_out = c_fofem_lib.do_DryTime(enu, theta)
    print(enu)
    assert py_out == c_out
    
#test tempf
@pytest.mark.parametrize("tamb, q, r", [(0, 0, 0),
                                        (-10, 0, 2.60),
                                        (5, 1.9, 1.84),
                                        (25, 15, 0.8),
                                        (50, 25, 3),
                                        ])
def test_tempf(tamb, q, r):

    
    c_fofem_lib.do_BRN_SetFireDat(0, 0, 0, 0, 0, tamb,  0, 0, 0, 0, 0)
    tamb =  tamb+273
    
    py_out = fb.calc_fire_temp(q, r, tamb)
    c_out = c_fofem_lib.do_TempF(q, r)
    logging.debug(f"tf = {py_out}")

    assert py_out == c_out
    
 #test ff
@pytest.mark.parametrize("tamb, x, tpfi, tpig", [(0, 5, 500, 550),
                                  (15, 3, 300, 700),
                                  (50, 2, 450, 900),
                                  ])       
def test_ff(tamb, x, tpfi, tpig):
    c_fofem_lib.do_BRN_SetFireDat(0, 0, 0, 0, 0, tamb,  0, 0, 0, 0, 0)
    tamb = tamb+273
    
    py_out = fb.ff(x, tpfi, tpig, tamb)
    c_out = c_fofem_lib.do_ff(x, tpfi, tpig)

    assert py_out == pytest.approx(c_out)
    
#test tignite
@pytest.mark.parametrize("tamb, tpdr, tpig, tpfi, cond, chtd, fmof, dend, hbar", [(0, 295, 500, 550, 0.133, 1.76, 0.5, 513, 0.4),
                                                                                  (25, 300, 300, 700, 0.133, 1.8, 0.3, 224, 0.3),
                                                                                  (49.5, 330, 450, 900, 0.133, 1.5, 0.2, 513, 0.9)])       
def test_tignite(tamb, tpdr, tpig, tpfi, cond, chtd, fmof, dend, hbar):

    sim_params = GlobalStatic()
    c_fofem_lib.do_BRN_SetFireDat(0, 0, 0, 0, 0, tamb,  0, 0, 0, 0, 0)
    tamb = tamb + 273
    
    py_out = fb.calc_ignition_time(tpdr, tpig, tpfi, cond, chtd, fmof, dend, hbar, tamb)
    c_out = c_fofem_lib.do_TIgnite(tpdr, tpig, tpfi, cond, chtd, fmof, dend, hbar)
    assert py_out == pytest.approx(c_out)
        
#test duffcpts
@pytest.mark.parametrize("ad_Duf_ConTot, d_Duf_CPT, d_timeSec", [
                 (0, 0, 0),
                 (10, 0, 15),
                 (0, 0, 5),
                 (5, 0.5, 15),
                 (100, 2, 60),
                 (40, 3, 15)
                 ])      
def test_duffcpts(ad_Duf_ConTot, d_Duf_CPT, d_timeSec):
    flinput = FuelloadInput()

    ad_Duf_ConTot_cdouble = ffi.new('double *')
    ad_Duf_ConTot_cdouble[0] = ad_Duf_ConTot
    flinput.duff = ad_Duf_ConTot
    
    consumed, new_load = fb.consume_duff(ad_Duf_ConTot, d_Duf_CPT, d_timeSec)
    c_out = c_fofem_lib.do_Duff_CPTS(ad_Duf_ConTot_cdouble, d_Duf_CPT, d_timeSec) 
    assert consumed == c_out
    assert new_load == ad_Duf_ConTot_cdouble[0]

#test burn intensity
@pytest.mark.parametrize("f_Con, f_Seconds", [
                  (0, 0.1),
                  (0, 60),
                  (12, 0.1),
                  (25, 15)
                  ])
def test_burnintensity(f_Con, f_Seconds):
    py_out = fb.fi_bymass(f_Con, f_Seconds)
    c_out = c_fofem_lib.do_BRN_Intensity(f_Con, f_Seconds)
    assert py_out == pytest.approx(c_out)
    
    
#test duff burn
@pytest.mark.parametrize("wdf, dfm, f_DufConPerCent, dufftype",[
    (0, 1, 50, e_DuffType.PeatHigh),
    (1, 2.0, 50, e_DuffType.PeatHigh),
    (12.1, 0.81, 101, e_DuffType.PeatLow),
    (5.4, 0.81, 80, e_DuffType.PeatLow),
    ])

def test_duffburn(wdf, dfm, f_DufConPerCent, dufftype):
    
    dufftype_cchar= ffi.new('char *')  
    dfi_cdouble= ffi.new('double *')
    tdf_cdouble= ffi.new('double *')
    ad_Duf_CPTS_cdouble= ffi.new('double *')
    dufftype_cchar = str(dufftype)[11:].encode('ascii')
    
    ad_Duf_CPTS_py, tdf_py, dfi_py = fb.duff_burn(wdf, dfm, f_DufConPerCent, dufftype)
    c_fofem_lib.DuffBurn (wdf, dfm, dfi_cdouble, tdf_cdouble, f_DufConPerCent, ad_Duf_CPTS_cdouble, dufftype_cchar)
    
    #assert ad_Duf_CPTS_py == ad_Duf_CPTS_cdouble
    #assert tdf_py == tdf_cdouble
    #assert dfi_py == dfi_cdouble

#test fireint_dufftype
@pytest.mark.parametrize("rm, dufftype", [
    (1.3, e_DuffType.PeatLow),
    (0.4, e_DuffType.PeatHigh),
    (0.1, e_DuffType.DuffLow),
    (2.0, e_DuffType.DuffHigh), 
])
def test_fireint_dufftype(rm, dufftype):    
    
    dufftype_cchar= ffi.new('char *')  
    dufftype_cchar = str(dufftype)[11:].encode('ascii')
    print(dufftype_cchar)
     
    py_out = fb.get_duff_fi(rm, dufftype)
    c_out = pytest.approx(c_fofem_lib._FireInt_DuffType(rm, dufftype_cchar), abs = 1e-5)
    
    assert py_out == c_out
    
 
#test Arrays
sigmavals = SigmaVals()

def test_arrays():
    interactions = ComponentInteraction()
    fuel_component = FuelComponent()

    fuelbed_def = [
        #(wdry, dendry, fmois, sigma,)
        (10.0, 513, 0.10, sigmavals.sigma_lit),
        (0, 513, 1.50, sigmavals.sigma_dw1),
        (15.8, 513, 1.00, sigmavals.sigma_dw10), 
        (35.1, 224, 0.20, sigmavals.sigma_dw3_6), 
        (40.5, 513, 0.20, sigmavals.sigma_dw3_6),
        (100, 513, 0.144, sigmavals.sigma_dw9_20)]
    
    all_fuels = []
    
    index = 0
    wdry_cdouble = ffi.new('double [20]')
    sigma_cdouble= ffi.new('double [20]')
    moisture_cdouble= ffi.new('double [20]')
    dendry_cdouble= ffi.new('double [20]')
    
    
    for (wdry, dendry, fuelmoisture, sigma) in fuelbed_def: #make a list of instances of the FuelComponent stuct for each fuel component
        fuel_component = FuelComponent()
        fuel_component.wdry = wdry
        fuel_component.sigma = sigma
        fuel_component.fmois = fuelmoisture
        fuel_component.dendry = dendry
        all_fuels.append(fuel_component)
                
    for fuel_component in all_fuels:
        wdry_cdouble[index] = fuel_component.wdry
        sigma_cdouble[index] = fuel_component.sigma
        moisture_cdouble[index] = fuel_component.fmois
        dendry_cdouble[index] = fuel_component.dendry
        index = index + 1

    
    c_fofem_lib.set_wdry(wdry_cdouble)    
    c_fofem_lib.set_sigma(sigma_cdouble)
    c_fofem_lib.set_fmois(moisture_cdouble)
    c_fofem_lib.set_dendry(dendry_cdouble)
    c_fofem_lib.set_number(index)
        
   
    c_fofem_lib.do_Arrays()
    fb.init_burnup_arrays(all_fuels, interactions)
    
    index = 0
    for i, fuel_component in enumerate(all_fuels): #loop through fuel components
        for j in range(index+2):
            assert fuel_component.wdry == c_fofem_lib.get_wdry()[i], f'wdry compare failed on index {i:d}, python value: {fuel_component.wdry:f}, c value: {c_fofem_lib.get_wdry()[i]:f}'
            if(index): # skip alone self-interaction which does not exist
                assert interactions.xmat[index] == pytest.approx(c_fofem_lib.get_xmat()[index], abs=1e-3), f'xmat compare failed on index ({i:d}, {j-1:d}). C index ({i + 1:d}, {j:d}) python value: {interactions.xmat[index]:e}, c value: {c_fofem_lib.get_xmat()[index]:e}'
                assert interactions.diam[index] == pytest.approx(c_fofem_lib.get_diam()[index], abs=1e-3), f'diam compare failed on index ({i:d}, {j-1:d}). C index ({i + 1:d}, {j:d}) python value: {interactions.diam[index]:e}, c value: {c_fofem_lib.get_diam()[index]:e}'
                assert interactions.WOO[index] == pytest.approx(c_fofem_lib.get_WOO()[index], abs=1e-3), f'WOO compare failed on index ({i:d}, {j-1:d}). C index ({i+1:d}, {j:d}) python value: {interactions.WOO[index]:e}, c value: {c_fofem_lib.get_WOO()[index]:e}'
            index = index + 1


def test_sorter():
    fuelbed_def = [
        (513, 10, sigmavals.sigma_lit),
        (513, 20, sigmavals.sigma_dw3_6),
        (224, 20, sigmavals.sigma_dw3_6), 
        (513, 100, sigmavals.sigma_dw1), 
        (513, 150, sigmavals.sigma_dw1),
        (513, 14.4, sigmavals.sigma_dw9_20)]
    
    fuelcomponents = []
    
    index = 0
    sigma_cdouble= ffi.new('double [20]')
    moisture_cdouble= ffi.new('double [20]')
    dendry_cdouble= ffi.new('double [20]')
    
    for (dendry, fuelmoisture, sigma) in fuelbed_def: #make a list of instances of the FuelComponent stuct for each fuel component
        fuel_component = FuelComponent()
        fuel_component.sigma = sigma
        fuel_component.fmois = fuelmoisture
        fuel_component.dendry = dendry
        fuelcomponents.append(fuel_component)
        
        sigma_cdouble[index] = sigma
        moisture_cdouble[index] = fuelmoisture
        dendry_cdouble[index] = dendry
        index = index + 1
        
    for component in fuelcomponents:
        logging.info(f'sigma: {component.sigma:f}')
        
    c_fofem_lib.set_sigma(sigma_cdouble)
    c_fofem_lib.set_fmois(moisture_cdouble)
    c_fofem_lib.set_dendry(dendry_cdouble)
    c_fofem_lib.set_number(index)
        
    c_fofem_lib.do_Sorter()
    fb.c_sorter(fuelcomponents)
    

    
    for (i, component) in enumerate(fuelcomponents):
        assert component.sigma   ==  c_fofem_lib.get_sigma()[i], f'sigma compare failed on index {i:d}, python value: {component.sigma:f}, c value: {c_fofem_lib.get_sigma()[i]:f}'
        assert component.fmois   ==  c_fofem_lib.get_fmois()[i], f'Fmois compare failed on index {i:d}, python value: {component.fmois:f}, c value: {c_fofem_lib.get_fmois()[i]:f}'
        assert component.dendry   ==  c_fofem_lib.get_dendry()[i], f'dendry compare failed on index {i:d}, python value: {component.dendry:f}, c value: {c_fofem_lib.get_dendry()[i]:f}'  
    

#test fireintensity
wodot1 = [0.1, 0.4,
          2, 0.45, 1,
          0, 0.9, 1.8, 0.2,
          0.1, 2, 0.45, 1.3, 1,
          2, 0.45, 1.5, 0.9, 0.0, 1.2,
          0.1, 0, 0.45, 1.3, 0.0, 0.1, 2
          ]

wodot2 = [0, 0,
          0, 0, 0,
          0, 0, 0, 0,
          0, 0, 0, 0, 0,
          0, 0, 0, 0, 0, 0,
          0, 0, 0, 0, 0, 0, 0
          ]
@pytest.mark.parametrize("wodot", (wodot1, wodot2))
def test_fireintensity(wodot):
    interactions = ComponentInteraction()
    con = Consumption()
    sim_params = GlobalStatic()
    fuel_component = FuelComponent()

    fuelbed_def = [3, 15.3, 20,  9, 1e-50, 50.1] #area
    
    interactions.wodot = wodot

    all_fuels = []
    
    index = 0
    area_cdouble= ffi.new('double [20]')
    htval_cdouble= ffi.new('double [20]')
    ash_cdouble= ffi.new('double [20]')
    wodot_cdouble= ffi.new('double [50]')
    pcSmoCon_cdouble = ffi.new('double *')
    
    
    for (area) in fuelbed_def: #make a list of instances of the FuelComponent stuct for each fuel component
        fuel_component.area = area
        all_fuels.append(fuel_component)
                
    for fuel_component in all_fuels:
        area_cdouble[index] = fuel_component.area
        htval_cdouble[index] = sim_params.combustion_heat
        ash_cdouble[index] = sim_params.ash
        index = index + 1

    wodot_cdouble = interactions.wodot
    
    c_fofem_lib.set_area(area_cdouble)
    c_fofem_lib.set_ash(ash_cdouble)
    c_fofem_lib.set_htval(htval_cdouble)
    c_fofem_lib.set_wodot(wodot_cdouble, 50)
    c_fofem_lib.set_number(index)

        
    c_output = c_fofem_lib.do_FireIntensity(pcSmoCon_cdouble)
    py_output = fb.calc_fire_intensity(all_fuels, interactions, con, sim_params)
   
    assert py_output == c_output
    
#test start

@pytest.mark.parametrize("dt, tamb, u, d, fi", [(15, 21, 10, 5, 15),
                                                (15, -10, 10, 5, 0.1),  
                                                (5e-5, 21, 10, 5, 50), 
                                                (15, 50, 3, 8.8, 300),
                                                (15, 15, 5, 20, 1),
                                                (60, -20, 6, 6, 0)  
                                           ]) 

   
def test_start(dt, tamb, u, d, fi):
    interactions = ComponentInteraction()
    env_var = PointDynamic()
    sim_params = GlobalStatic()
    sigmavals = SigmaVals()
    con = Consumption()
    
    fuelbed_def = [
        #(tpig, wdry, dendry, fmois, sigma,)
        (302, 10.0, 513, 0.2, sigmavals.sigma_lit),
        (302, 0, 513, 1.50, sigmavals.sigma_dw1),
        (302, 15.8, 513, 1.00, sigmavals.sigma_dw10), 
        (327, 35.1, 224, 0.20, sigmavals.sigma_dw3_6), 
        (302, 40.5, 513, 0.20, sigmavals.sigma_dw3_6),
        (302, 100, 513, 0.144, sigmavals.sigma_dw9_20)
        ]
    
    all_fuels = []
    
    index = 0
    wdry_cdouble = ffi.new('double [20]')
    sigma_cdouble = ffi.new('double [20]')
    moisture_cdouble = ffi.new('double [20]')
    dendry_cdouble = ffi.new('double [20]')
    tpig_cdouble = ffi.new('double [20]')
    tchar_cdouble = ffi.new('double [20]')
    condry_cdouble = ffi.new('double [20]')
    ash_cdouble = ffi.new('double [20]')
    cheat_cdouble = ffi.new('double [20]')
    ncalls_clong = ffi.new('long *')
    ad_Con_cdouble = ffi.new('double *')
    
    
    for (tpig, wdry, dendry, fuelmoisture, sigma) in fuelbed_def: #make a list of instances of the FuelComponent stuct for each fuel component
        fuel_component = FuelComponent()
        fuel_component.wdry = wdry
        fuel_component.sigma = sigma
        fuel_component.fmois = fuelmoisture
        fuel_component.dendry = dendry
        fuel_component.tpig = tpig
        all_fuels.append(fuel_component)
                
    for fuel_component in all_fuels:
        wdry_cdouble[index] = fuel_component.wdry
        sigma_cdouble[index] = fuel_component.sigma
        moisture_cdouble[index] = fuel_component.fmois
        dendry_cdouble[index] = fuel_component.dendry
        tpig_cdouble[index] = fuel_component.tpig
        tchar_cdouble[index] = sim_params.char_temp
        condry_cdouble[index] = sim_params.dry_cond
        ash_cdouble[index] = sim_params.ash
        cheat_cdouble[index] = sim_params.dry_htcapacity
        index = index + 1

    
    c_fofem_lib.set_wdry(wdry_cdouble)    
    c_fofem_lib.set_sigma(sigma_cdouble)
    c_fofem_lib.set_fmois(moisture_cdouble)
    c_fofem_lib.set_dendry(dendry_cdouble)
    c_fofem_lib.set_tpig(tpig_cdouble)
    c_fofem_lib.set_tchar(tchar_cdouble)
    c_fofem_lib.set_condry(condry_cdouble)
    c_fofem_lib.set_ash(ash_cdouble)
    c_fofem_lib.set_cheat(cheat_cdouble)
    c_fofem_lib.set_number(index)
    
    c_fofem_lib.do_BRN_SetFireDat(3000, fi, 0, u, d, tamb, 1.83, 0.4, dt, 0, 0) #(NumIter, Fi, Ti, U,  D, Tamb, R0, Dr, Dt, Wdf, Dfm)
    env_var.tamb = tamb+273
    env_var.fi = fi
    env_var.u = u
    env_var.d = d
        

    c_fofem_lib.do_Arrays()
    fb.init_burnup_arrays(all_fuels, interactions)
    c_out = c_fofem_lib.do_Start(env_var.ti, 1, ncalls_clong, ad_Con_cdouble)
    py_out = fb.start(all_fuels, env_var.ti, interactions, env_var, sim_params, con)
    
    #logging.debug(interactions)
    index = 0
    
    assert py_out == c_out
    
    if py_out == 0 and c_out == 0:
        for i, fuel_component in enumerate(all_fuels): #loop through fuel components
            assert fuel_component.work == pytest.approx(c_fofem_lib.get_work()[i], abs = 1e-6), f'work compare failed on index {i:d}, python value: {fuel_component.work:f}, c value: {c_fofem_lib.get_work()[i]:f}'
            assert fuel_component.flit == pytest.approx(c_fofem_lib.get_flit()[i], abs = 1e-6), f'flit compare failed on index {i:d}, python value: {fuel_component.flit:f}, c value: {c_fofem_lib.get_flit()[i]:f}'
            assert fuel_component.fout == c_fofem_lib.get_fout()[i], f'fout compare failed on index {i:d}, python value: {fuel_component.fout:f}, c value: {c_fofem_lib.get_fout()[i]:f}'
            for j in range(i+2):
                assert interactions.diam[index] == pytest.approx(c_fofem_lib.get_diam()[index], abs=1e-5), f'diam compare failed on index ({index}).  python value: {interactions.diam[index]:e}, c value: {c_fofem_lib.get_diam()[index]:e}'
                assert interactions.WOO[index] == pytest.approx(c_fofem_lib.get_WOO()[index], abs=1e-5), f'WOO compare failed on index ({index}). python value: {interactions.WOO[index]:e}, c value: {c_fofem_lib.get_WOO()[index]:e}'
                assert interactions.ddot[index] == pytest.approx(c_fofem_lib.get_ddot()[index], abs=1e-5), f'ddot compare failed on index ({index}).  python value: {interactions.ddot[index]:e}, c value: {c_fofem_lib.get_ddot()[index]:e}'
                assert interactions.tign[index] == pytest.approx(c_fofem_lib.get_tign()[index], abs=1e-5), f'tign compare failed on index ({index}).  python value: {interactions.tign[index]:e}, c value: {c_fofem_lib.get_tign()[index]:e}'
                assert interactions.tout[index] == pytest.approx(c_fofem_lib.get_tout()[index]),              f'tout compare failed on index ({index}).  python value: {interactions.tout[index]:e}, c value: {c_fofem_lib.get_tout()[index]:e}'
                assert interactions.wodot[index] == pytest.approx(c_fofem_lib.get_wodot()[index], abs=1e-5), f'wodot compare failed on index ({index}).  python value: {interactions.wodot[index]:e}, c value: {c_fofem_lib.get_wodot()[index]:e}'
                assert interactions.acum[index] == pytest.approx(c_fofem_lib.get_acum()[index], abs=1e-5), f'acum compare failed on index ({index}).  python value: {interactions.acum[index]:e}, c value: {c_fofem_lib.get_acum()[index]:e}'
                assert interactions.tdry[index] ==  pytest.approx(c_fofem_lib.get_tdry()[index],  abs=1e-5), f'tdry compare failed on index ({index}). python value: {interactions.tdry[index]:e}, c value: {c_fofem_lib.get_tdry()[index]:e}'
                index = index + 1

            
           

#test step

@pytest.mark.parametrize("dt, tamb, u, d, fi, tin, fid", [(15, 21, 10, 5, 15, 60, 14.2), #tnext >= tdone, larger component will burn out this timestep
                                                          (15, 21, 10, 5, 15, 0, 14.2),
                                                          (5, 2, 5, 5, 2, 0, 1), #tnow >= tlit, fuel is ignited j=0
                                                          (15, 3, 1, 20, 2, 0, 1), #tnow >= tlit, fuel is ignited
                                                          (2, 0, 30, 0.2, 7, 5, 0.1), #tnow >= tdone, larger component has burned out
                                                          (1, -20, 0, 1, 0, 0, 0), #tnow < dryt, still coming up to drying temp
                                                          (15, 15, 5, 20, 1, 2, 0), #tnow >= dryt, drying not burning
                                                          (60, -20, 6, 6, 0, 30, 0)
                                                          ]) 

def test_step(dt, tamb, u, d, fi, tin, fid):
    interactions = ComponentInteraction()
    env_var = PointDynamic()
    sim_params = GlobalStatic()
    sigmavals = SigmaVals()
    con = Consumption()
    
    fuelbed_def = [
        #(tpig, wdry, dendry, fmois, sigma,)
        (302, 10.0, 513, 0.2, sigmavals.sigma_lit),
        (302, 0, 513, 1.50, sigmavals.sigma_dw1),
        (302, 15.8, 513, 1.00, sigmavals.sigma_dw10), 
        (327, 35.1, 224, 0.20, sigmavals.sigma_dw3_6),
        (302, 40.5, 513, 0.20, sigmavals.sigma_dw3_6),
        (302, 100, 513, 0.144, sigmavals.sigma_dw9_20)
        ]

    
    all_fuels = []
    
    index = 0
    wdry_cdouble = ffi.new('double [20]')
    sigma_cdouble = ffi.new('double [20]')
    moisture_cdouble = ffi.new('double [20]')
    dendry_cdouble = ffi.new('double [20]')
    tpig_cdouble = ffi.new('double [20]')
    tchar_cdouble = ffi.new('double [20]')
    condry_cdouble = ffi.new('double [20]')
    ash_cdouble = ffi.new('double [20]')
    cheat_cdouble = ffi.new('double [20]')
    ncalls_clong = ffi.new('long *')
    ad_Con_cdouble = ffi.new('double *')
    
    
    
    for (tpig, wdry, dendry, fuelmoisture, sigma) in fuelbed_def: #make a list of instances of the FuelComponent stuct for each fuel component
        fuel_component = FuelComponent()
        fuel_component.wdry = wdry
        fuel_component.sigma = sigma
        fuel_component.fmois = fuelmoisture
        fuel_component.dendry = dendry
        fuel_component.tpig = tpig
        all_fuels.append(fuel_component)
                
    for fuel_component in all_fuels:
        wdry_cdouble[index] = fuel_component.wdry
        sigma_cdouble[index] = fuel_component.sigma
        moisture_cdouble[index] = fuel_component.fmois
        dendry_cdouble[index] = fuel_component.dendry
        tpig_cdouble[index] = fuel_component.tpig
        tchar_cdouble[index] = sim_params.char_temp
        condry_cdouble[index] = sim_params.dry_cond
        ash_cdouble[index] = sim_params.ash
        cheat_cdouble[index] = sim_params.dry_htcapacity
        index = index + 1

    
    c_fofem_lib.set_wdry(wdry_cdouble)    
    c_fofem_lib.set_sigma(sigma_cdouble)
    c_fofem_lib.set_fmois(moisture_cdouble)
    c_fofem_lib.set_dendry(dendry_cdouble)
    c_fofem_lib.set_tpig(tpig_cdouble)
    c_fofem_lib.set_tchar(tchar_cdouble)
    c_fofem_lib.set_condry(condry_cdouble)
    c_fofem_lib.set_ash(ash_cdouble)
    c_fofem_lib.set_cheat(cheat_cdouble)
    c_fofem_lib.set_number(index)
    
    c_fofem_lib.do_BRN_SetFireDat(3000, fi, 0, u, d, tamb, 1.83, 0.4, dt, 0, 0) #(NumIter, Fi, Ti, U,  D, Tamb, R0, Dr, Dt, Wdf, Dfm)
    env_var.tamb = tamb+273
    env_var.fi = fi
    env_var.u = u
    env_var.d = d



    c_fofem_lib.do_Arrays()
    fb.init_burnup_arrays(all_fuels, interactions)
    c_fofem_lib.do_Start(env_var.ti, 1, ncalls_clong, ad_Con_cdouble)
    ad_Con = fb.start(all_fuels, env_var.ti, interactions, env_var, sim_params, con)
    ad_Con_cdouble = [ad_Con]
    
    c_fofem_lib.do_Step(dt, tin, fid, ncalls_clong, ad_Con_cdouble)
    fb.step(all_fuels, dt, 1, tin, fid, interactions, env_var, sim_params)
    
    max_index = (len(fuelbed_def)**2)/2 + len(fuelbed_def)#math.factorial(len(fuelbed_def)) + len(fuelbed_def)
    print(max_index)
    index = 0
    
    
    

    for i, fuel_component in enumerate(all_fuels): #loop through fuel components
        assert fuel_component.work == c_fofem_lib.get_work()[i], f'work compare failed on index {i:d}, python value: {fuel_component.work:f}, c value: {c_fofem_lib.get_work()[i]:f}'
        assert fuel_component.flit == pytest.approx(c_fofem_lib.get_flit()[i],abs=1e-5), f'flit compare failed on index {i:d}, python value: {fuel_component.flit:f}, c value: {c_fofem_lib.get_flit()[i]:f}'
        assert fuel_component.fout == pytest.approx(c_fofem_lib.get_fout()[i], abs=1e-5), f'fout compare failed on index {i:d}, python value: {fuel_component.fout:f}, c value: {c_fofem_lib.get_fout()[i]:f}'
        for j in range(index+2):
            if index >= max_index:
                break
            if index != -1: # skip alone self-interaction which does not exist
                assert interactions.xmat[index] == pytest.approx(c_fofem_lib.get_xmat()[index],   abs=1e-5), f'xmat compare failed on index ({index}). python value: {interactions.xmat[index]:e}, c value: {c_fofem_lib.get_xmat()[index]:e}'
                assert interactions.tign[index] == pytest.approx(c_fofem_lib.get_tign()[index],   abs=1e-5), f'tign compare failed on index ({index}). python value: {interactions.tign[index]:e}, c value: {c_fofem_lib.get_tign()[index]:e}'
                assert interactions.tdry[index] ==  pytest.approx(c_fofem_lib.get_tdry()[index],  abs=1e-5), f'tdry compare failed on index ({index}). python value: {interactions.tdry[index]:e}, c value: {c_fofem_lib.get_tdry()[index]:e}'
                assert interactions.qcum[index] ==  pytest.approx(c_fofem_lib.get_qcum()[index]),            f'qcum compare failed on index ({index}). python value: {interactions.qcum[index]:e}, c value: {c_fofem_lib.get_qcum()[index]:e}' 
                assert interactions.tcum[index] ==  pytest.approx(c_fofem_lib.get_tcum()[index]),             f'tcum compare failed on index ({index}). python value: {interactions.tcum[index]:e}, c value: {c_fofem_lib.get_tcum()[index]:e}'
                assert interactions.acum[index] ==  pytest.approx(c_fofem_lib.get_acum()[index]),             f'acum compare failed on index ({index}). python value: {interactions.acum[index]:e}, c value: {c_fofem_lib.get_acum()[index]:e}'
                assert interactions.ddot[index] == pytest.approx(c_fofem_lib.get_ddot()[index]),              f'ddot compare failed on index ({index}). python value: {interactions.ddot[index]:e}, c value: {c_fofem_lib.get_ddot()[index]:e}'
                assert interactions.diam[index] == pytest.approx(c_fofem_lib.get_diam()[index],   abs=1e-5), f'diam compare failed on index ({index}). python value: {interactions.diam[index]:e}, c value: {c_fofem_lib.get_diam()[index]:e}'
                assert interactions.wodot[index] == pytest.approx(c_fofem_lib.get_wodot()[index], abs=1e-5) or (math.isnan(interactions.wodot[index]) and math.isnan(c_fofem_lib.get_wodot()[index])), f'wodot compare failed on index ({index}). python value: {interactions.wodot[index]:e}, c value: {c_fofem_lib.get_wodot()[index]:e}'
                assert interactions.tout[index] == pytest.approx(c_fofem_lib.get_tout()[index]),              f'tout compare failed on index ({index}). python value: {interactions.tout[index]:e}, c value: {c_fofem_lib.get_tout()[index]:e}'
                assert interactions.WOO[index] == pytest.approx(c_fofem_lib.get_WOO()[index],abs=1e-5) or (math.isnan(interactions.WOO[index]) and math.isnan(c_fofem_lib.get_WOO()[index])), f'WOO compare failed on index  ({index}). python value: {interactions.WOO[index]:e}, c value: {c_fofem_lib.get_WOO()[index]:e}'   
            index = index + 1
      
                
##test burn_run
#@pytest.mark.parametrize("tamb, u, dufftype, region, fuelcat, covergroup, season", [(21, 0.5, e_DuffType.DuffHigh, e_Region.InteriorWest, e_FuelCat.Natural, e_Covergroup.SageBrush, e_Season.Summer), #tnext >= tdone, larger component will burn out this timestep
#                                                                                    (18, 5, e_DuffType.DuffHigh, e_Region.PacificWest, e_FuelCat.Natural, e_Covergroup.ShrubGroupChaparral, e_Season.Spring), #tnow >= tlit, fuel is ignited j=0
#                                                                                    (35, 1, e_DuffType.DuffLow, e_Region.NorthEast, e_FuelCat.Piles, e_Covergroup.SageBrush, e_Season.Summer), #tnow >= tlit, fuel is ignited
#                                                                                    (40, 4.5, e_DuffType.DuffLow, e_Region.SouthEast, e_FuelCat.Natural, e_Covergroup.Pocosin, e_Season.Fall), #tnow >= tdone, larger component has burned out
#                                                                                    (15, 0, e_DuffType.PeatHigh, e_Region.InteriorWest, e_FuelCat.Natural, e_Covergroup.WhiPinHem, e_Season.Summer), #tnow < dryt, still coming up to drying temp
#                                                                                    ]) 
#   
#def test_brn_run(tamb, u, dufftype, region, fuelcat, covergroup, season):
#    interactions = ComponentInteraction()
#    env_var = PointDynamic()
#    sim_params = GlobalStatic()
#    flinput = FuelloadInput()
#    con_out = ConOutput()
#    con = Consumption()
#    fuel_component = FuelComponent()
#    sigma_vals = SigmaVals()
#        
#    
#    errmess_cchar= ffi.new('char [100]')  
#    filename_cchar= ffi.new('char [100]') 
#    cons_cstruct = ffi.new('d_CI *')
#    conout_cstruct = ffi.new("d_CO *")
#    c_gf_TotConTPA = ffi.new('double [20]')
#    
#    #set fuelbed data 
#    c_fofem_lib.CI_Init(cons_cstruct)
#    cons_cstruct.f_Duff = 5.0           #TPA,  
#    cons_cstruct.f_DufDep = 0.5         #TPA,    
#    cons_cstruct.f_Lit = 0.9            #TPA,
#    cons_cstruct.f_DW1 = 0.2            #TPA,
#    cons_cstruct.f_DW10 = 0.8           #TPA,
#    cons_cstruct.f_DW100 = 1.0          #TPA,
#    cons_cstruct.f_Snd_DW3 = 0.375      #TPA,
#    cons_cstruct.f_Snd_DW6 = 0      
#    cons_cstruct.f_Snd_DW9 = 0.375
#    cons_cstruct.f_Snd_DW20 = 0.375
#    cons_cstruct.f_Rot_DW3 = 0.375
#    cons_cstruct.f_Rot_DW6 = 0
#    cons_cstruct.f_Rot_DW9 = 0.375
#    cons_cstruct.f_Rot_DW20 = 0.375
#    cons_cstruct.f_Herb = 0
#    cons_cstruct.f_Shrub = 0
#    cons_cstruct.cr_Region =  str(region)[9:].encode('ascii')
#    cons_cstruct.cr_Season =  str(season)[9:].encode('ascii')
#    cons_cstruct.cr_FuelCategory =  str(fuelcat)[10:].encode('ascii')
#    cons_cstruct.cr_DufMoiMet =  b'Entire'
#    cons_cstruct.cr_CoverGroup = str(covergroup)[13:].encode('ascii')
#    
#    flinput.f_Lit = utils.tpa_to_kisq(cons_cstruct.f_Lit)  # Litter
#    flinput.f_DW1 = utils.tpa_to_kisq(cons_cstruct.f_DW1)   # 1 Hr, 0->1/4 inch
#    flinput.f_DW10 = utils.tpa_to_kisq(cons_cstruct.f_DW10)   # 10 Hr, 1/4 -> 1 inch
#    flinput.f_DW100 = utils.tpa_to_kisq(cons_cstruct.f_DW100)   # 100 Hr, 1 -> 3 inch
#    flinput.f_Snd_DW3_9 = utils.tpa_to_kisq(cons_cstruct.f_Snd_DW3)
#    flinput.f_Snd_DW9_20 = utils.tpa_to_kisq(cons_cstruct.f_Snd_DW6 + cons_cstruct.f_Snd_DW9)
#    flinput.f_Snd_DW20 = utils.tpa_to_kisq(cons_cstruct.f_Snd_DW20)
#    flinput.f_Rot_DW3_9 = utils.tpa_to_kisq(cons_cstruct.f_Rot_DW3)
#    flinput.f_Rot_DW9_20 = utils.tpa_to_kisq(cons_cstruct.f_Rot_DW6 + cons_cstruct.f_Rot_DW9)
#    flinput.f_Rot_DW20 = utils.tpa_to_kisq(cons_cstruct.f_Rot_DW20)
#    flinput.f_Duff = utils.tpa_to_kisq(cons_cstruct.f_Duff)  # Duff Load
#    flinput.f_DuffDepth = cons_cstruct.f_DufDep  # Depth
#    flinput.region = region  # region
#    flinput.season = season  # season
#    flinput.fuelcat = fuelcat
#    flinput.covergroup = covergroup  # covergroup
#    cons_cstruct.cr_DuffType = str(dufftype)[11:].encode('ascii')
#    
#    #set environmental variables
#    cons_cstruct.f_MoistDW10 = 10
#    cons_cstruct.f_MoistDW1000 = 15
#    cons_cstruct.f_MoistDuff = 40
#    cons_cstruct.cr_LoadFN =  b""
#    cons_cstruct.cr_EmiFN =  b""
#    cons_cstruct.cr_FirIntFil =  b""
#    cons_cstruct.cr_BatchEqu =  b"No"
#    
#    fuel_moistures = [0.15000000596046448,  0.12000000476837158,  0.10000000149011612,  0.079999998211860657, 0.1, 0.40] #(1k, 100, 10, 1, lit, duff)
#    set_env_var(env_var, fuel_moistures, tamb, u, 0)
#    
#    cons_cstruct.l_MAX_TIMES =        3000 
#    cons_cstruct.f_INTENSITY =        env_var.fi
#    cons_cstruct.f_IG_TIME =          60.00
#    cons_cstruct.f_WINDSPEED =        u
#    cons_cstruct.f_DEPTH =            env_var.d
#    cons_cstruct.f_AMBIENT_TEMP =     tamb   
#    cons_cstruct.f_R0 =               env_var.r0
#    cons_cstruct.f_DR =               env_var.dr
#    cons_cstruct.f_TIMESTEP =         15
#    cons_cstruct.f_CriInt =           15.0
#    
#    c_fofem_lib.do_BRN_Init()
#    c_fofem_lib.do_BCM_SetInputs(cons_cstruct, conout_cstruct)
#    
#    all_fuels = build_fuelbed(flinput, fuel_moistures, sigma_vals, sim_params)
#    
#    c_fofem_lib.do_CM_Mngr(cons_cstruct, conout_cstruct, errmess_cchar) 
#    hs.HSF_Mngr(flinput, con_out, env_var)
#    fb.brn_run(all_fuels, 15, flinput, con_out, con, env_var, interactions, sim_params, dufftype)
#    
#    logging.debug(f"c errror message {b''.join([errmess_cchar[x] for x in range(100)]).decode()}")
#    
#    
#    
#    c_gf_TotConTPA = c_fofem_lib.get_gf_TotConTPA()
#    
#    allcon_c = c_fofem_lib.get_allcon()
#                 
#    for timestep in range(0,100):
#        
#        #assert con.all_consumption[timestep][4] + con.all_consumption[timestep][5] == pytest.approx(allcon_c[(timestep*20)+4] + allcon_c[(timestep*20)+ 5], abs = 1e-2), f"failed at index ({timestep},{45}), python = {con.all_consumption[timestep][4] + con.all_consumption[timestep][5]}, c = {allcon_c[(timestep*20)+4] + allcon_c[(timestep*20)+ 5]}"
#        #assert con.all_consumption[timestep][6] + con.all_consumption[timestep][7] == pytest.approx(allcon_c[(timestep*20)+6] + allcon_c[(timestep*20)+ 7], abs = 1e-2), f"failed at index ({timestep},{67}), python = {con.all_consumption[timestep][6] + con.all_consumption[timestep][7]}, c = {allcon_c[(timestep*20)+6] + allcon_c[(timestep*20)+ 7]}"
#        #assert con.all_consumption[timestep][8] + con.all_consumption[timestep][9] == pytest.approx(allcon_c[(timestep*20)+8] + allcon_c[(timestep*20)+ 9], abs = 1e-2), f"failed at index ({timestep},{89}), python = {con.all_consumption[timestep][8] + con.all_consumption[timestep][9]}, c = {allcon_c[(timestep*20)+8] + allcon_c[(timestep*20)+ 9]}"
#        
#        for fuelbed_index in range(len(all_fuels)):
#            assert con.all_consumption[timestep][fuelbed_index] == pytest.approx(allcon_c[(timestep*20)+fuelbed_index], abs = 1e-2), f"failed at index ({timestep},{fuelbed_index}), python = {con.all_consumption[timestep][fuelbed_index]}, c = {allcon_c[(timestep*20)+fuelbed_index]}"
#    assert con.gf_TotConTPA == c_gf_TotConTPA
#    
#
    
    


    
