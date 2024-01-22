from cffi import FFI
import logging
import math
import pytest

import py_fofem.duff as fd
import py_fofem.burnup as fb
from py_fofem.datatypes import *


#make an FFI object
ffi = FFI()

#FFI-style headers - these files describe functions in ffi c-like format.
headers_directory = "test/ffi_headers"
header_paths = [f"{headers_directory}/cffi_structs.cffih", f"{headers_directory}/cffi_func.cffih"]

for path in header_paths:
    with open(path, 'r') as myfile:
        source = myfile.read()
        ffi.cdef(source)
        
#ffi.cdef("int myfunc(int input, int *output);")
#TODO: make sure that dylib filenames are always correct
path_dylib_fofem = "tests/fofem/build/libfofem_debug_c.dylib"
path_dylib_fofem = "tests/SpatialFOFEM/build/libspatialfofem_debug_c.dylib"
c_fofem_lib = ffi.dlopen('tests/cpp_libs/libfofem_c.dylib')


def test_heatexchange():
    
    test_cases = [#(dia, tf, ts, cond),
                  #(0, 0, 0, 0), #0 case
                  (10, 50, 25, 5 ), #Reasonable values
                  (5e-9, 50, 25, 5),  #dia < b
                  (20, 60, 35, 6) #High values
    ]
    test_firedat = [#(u, d),
                    (0, 0),
                    (10, 25),
                    (25, 45)
    ]
    
    for u, d in test_firedat:
        
        c_fofem_lib.BRN_SetFireDat(0, 0, 0, u, d, 0, 0, 0, 0, 0, 0) 
            
        logging.debug("u = " + str(u) + " , d = " + str(d))
        for dia, tf, ts, cond in test_cases:
            env_var = PointDynamic()

            c_fofem_lib.BRN_SetFireDat(0, 0, 0, u, d, 0,  0, 0, 0, 0, 0)
            hfm_cdouble = ffi.new('double *')
            hbar_cdouble = ffi.new('double *')
            en_cdouble = ffi.new('double *')

            hfm, hbar, enu = fb.HeatExchange(u, d, dia, tf, ts, cond)
            c_fofem_lib.HeatExchange(dia, tf, ts, hfm_cdouble, hbar_cdouble, cond, en_cdouble)
            env_var.u = u
            env_var.d = d
            assert hfm == pytest.approx(hfm_cdouble[0])
            assert hbar == pytest.approx(hbar_cdouble[0], abs=1e-3)
            assert enu == pytest.approx(en_cdouble[0], abs=1e-3)
        

def test_dry_time():
    
    test_cases = [#(enu, theta),
                  (1, 0), 
                  (3, 5),
                  (5, 3)]
        
    for enu, theta in test_cases:
        py_out = fb.DryTime(enu, theta)
        c_out = c_fofem_lib.DryTime(enu, theta)
        print(enu)
        assert py_out == c_out
    

def test_tempf():

    test_cases = [#(q, r),
                  (0, 0),
                  (15, 5),
                  (30, 6),
                  (10, 4)
                  ]
    tamb_cases = [0, 15, 25, 35, 50]
    for tamb in tamb_cases:
        env_var = PointDynamic()
        c_fofem_lib.BRN_SetFireDat(0, 0, 0, 0, 0, tamb,  0, 0, 0, 0, 0)
        env_var.tamb = tamb+273

        for q, r in test_cases:
            py_out = fb.TempF(q, r, env_var)
            c_out = c_fofem_lib.TempF(q, r)
            #logging.debug("tamb = " + str(env_var.tamb))
            assert py_out == c_out
        
def test_ff():
    test_cases = [#(x, tpfi, tpig),
                  (5, 500, 550),
                  (3, 300, 700),
                  (2, 450, 900)]
    tamb_cases = [0, 15, 25, 35, 50]
    for tamb in tamb_cases:
        env_var = PointDynamic()
        c_fofem_lib.BRN_SetFireDat(0, 0, 0, 0, 0, tamb,  0, 0, 0, 0, 0)
        env_var.tamb = tamb+273
        
        for x, tpfi, tpig in test_cases:
            py_out = fb.ff(x, tpfi, tpig, env_var)
            c_out = c_fofem_lib.ff(x, tpfi, tpig)
            logging.debug("tamb is" + str(tamb))
            assert py_out == pytest.approx(c_out)
       
def test_tignite():
    test_cases = [#(tpdr, tpig, tpfi, cond, chtd, fmof, dend, hbar),
                  (295, 500, 550, 0.133, 1.76, 0.5, 513, 0.4),
                  (300, 300, 700, 0.133, 1.8, 0.3, 224, 0.3),
                  (330, 450, 900, 0.133, 1.5, 0.2, 513, 0.9)
                  ]
    tamb_cases = [0, 15, 25]
    for tamb in tamb_cases:  
        env_var = PointDynamic()
        sim_params = GlobalStatic()
        c_fofem_lib.BRN_SetFireDat(0, 0, 0, 0, 0, tamb,  0, 0, 0, 0, 0)
        env_var.tamb = tamb+273
        for tpdr, tpig, tpfi, cond, chtd, fmof, dend, hbar in test_cases:

            py_out = fb.TIgnite(tpdr, tpig, tpfi, cond, chtd, fmof, dend, hbar, sim_params, env_var)
            c_out = c_fofem_lib.TIgnite(tpdr, tpig, tpfi, cond, chtd, fmof, dend, hbar)
            assert py_out == pytest.approx(c_out)
       
def test_duffcpts():
    con = Consumption()
    test_cases = [#(d_Duf_CPT, d_timeSec),
                 (0, 0, 0),
                 (0, 0, 5),
                 (1, 5, 0),
                 (5, 0.5, 15),
                 (0, 2, 60)
                 ]
    ad_Duf_ConTot_cdouble = ffi.new('double *')
    
    for ad_Duf_ConTot, d_Duf_CPT, d_timeSec in test_cases:
        ad_Duf_ConTot_cdouble[0] = ad_Duf_ConTot
        con.ad_Duf_ConTot = ad_Duf_ConTot
        
        py_out = fb.Duff_CPTS(con, d_Duf_CPT, d_timeSec)
        c_out = c_fofem_lib.Duff_CPTS(ad_Duf_ConTot_cdouble, d_Duf_CPT, d_timeSec) 
        assert py_out == c_out
        assert con.ad_Duf_ConTot == ad_Duf_ConTot_cdouble[0]


def test_burnintensity():
    test_cases = [#f_Con, f_Seconds
                  (0, 0.1),
                  (0, 60),
                  (12, 0.1),
                  (25, 15)]
    for f_Con, f_Seconds in test_cases:
        py_out = fb.BRN_Intensity(f_Con, f_Seconds)
        c_out = c_fofem_lib.BRN_Intensity(f_Con, f_Seconds)
        assert py_out == pytest.approx(c_out)
        

def test_start():
    test_cases = [#(dt, now),
                  (0, 0),
                  (15, 0),
                  (60, 0),
                  (15, 15),
                  (15, 30),
                  (15, 45),
                  (15, 60),
                  ]
    ncalls_clong = ffi.new('long *')
    ad_Con_cdouble = ffi.new('double *')
    
    for dt, now in test_cases:
        fuel_component = FuelComponent()
        fuel_pair = FuelPair
        env_var = PointDynamic
        sim_params = GlobalStatic
        
        py_out = fb.start(dt, now, fuel_component, fuel_pair, env_var, sim_params)
        c_out = c_fofem_lib.Start(dt, now, ncalls_clong, ad_Con_cdouble)
        assert py_out == c_out
    
        
            

        

        




