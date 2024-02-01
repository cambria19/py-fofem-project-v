from cffi import FFI
import logging
import math

from py_fofem.datatypes import *
import py_fofem.es_calc as fe
import py_fofem.glob_vars as glob

#make an FFI object
ffi = FFI()

#FFI-style headers - these files describe functions in ffi c-like format.
header_paths = ['tests/ffi_headers/spatial_cffi_structs.cffih', 'tests/ffi_headers/spatial_cffi_funcs.cffih']

for path in header_paths:
    with open(path, 'r') as myfile:
        source = myfile.read()
        ffi.cdef(source)
        
#ffi.cdef("int myfunc(int input, int *output);")
c_fofem_lib = ffi.dlopen('tests/SpatialFOFEM/build/libspatialfofem_debug_c.dylib')


def test_fic_funcs():
    sigma_vals = SigmaVals()
    glob_defines = glob.Global_Vars()
    fic_cases = [#(d_SURat, d_dendry, term, test, wnoduff, cr_FS),
                 fe.FIC(sigma_vals.e_SURat_DW1     , 300,                         1, 5, 2, "F"),
                 fe.FIC(sigma_vals.e_SURat_DW10    , 301.5,                       -0.1, -2, 4.5, "F"),
                 fe.FIC(sigma_vals.e_SURat_DW100   , 455,                         0.2, 0.1, 10, "S"),
                 fe.FIC(sigma_vals.e_SURat_DWk_3_6 , glob_defines.e_Snd_dendry,   0, 0, 0,  ""),
                 fe.FIC(sigma_vals.e_SURat_DWk_6_9 , glob_defines.e_Snd_dendry,   1, 2, 3,  "F"),
                 fe.FIC(sigma_vals.e_SURat_DWk_9_20, glob_defines.e_Snd_dendry,   2, 5, 6,  "S"),
                 fe.FIC(sigma_vals.e_SURat_DWk_20  , glob_defines.e_Snd_dendry,   1, 100, 40,  "F"),
                 fe.FIC(sigma_vals.e_SURat_DWk_3_6 , glob_defines.e_Rot_dendry,   2, 0.5, 20,  "S"),
                 fe.FIC(sigma_vals.e_SURat_DWk_6_9 , glob_defines.e_Rot_dendry,   3, 0.1, 0.5,  "S"),
                 fe.FIC(sigma_vals.e_SURat_DWk_9_20, glob_defines.e_Rot_dendry,   4, -2, -1,  "S"),
                 fe.FIC(sigma_vals.e_SURat_DWk_20  , glob_defines.e_Rot_dendry,   6, 3.2, 100,  "S"),
                ]
    for fic in fic_cases:    
    # for d_SURat, d_dendry, term, test, wnoduff, cr_FS in fic_cases:
        cr_FS_cbyte = (fic.cr_FS).encode('ascii')
        logging.debug("sigma: " + str(fic.d_SURat))
        
        fe.FIC_Put(fic.d_SURat, fic.d_dendry, fic.term, fic.test, fic.wnoduff, fic.cr_FS, sigma_vals)
        py_out_fic1k = fe.FIC_1kSmoPercent()
        py_out_ficsmopercent = fe.FIC_SmoPercent(fic.d_SURat)
        py_out_ficpercent = fe.FIC_Percent()
        logging.debug("FIC row:" + str(fe.FICs[0]))
        
        fofem_lib.FIC_Put(fic.d_SURat, fic.d_dendry, fic.term, fic.test, fic.wnoduff, cr_FS_cbyte)
        c_out_fic1k = fofem_lib.FIC_1kSmoPercent()
        c_out_ficsmopercent = fofem_lib.FIC_SmoPercent(fic.d_SURat)
        c_out_ficpercent = fofem_lib.FIC_Percent()
        
        assert py_out_ficpercent == c_out_ficpercent
        assert py_out_ficsmopercent == c_out_ficsmopercent
        assert py_out_fic1k == c_out_fic1k
        
def test_es_setcomp():
    con = Consumption()
    glob_defines = glob.Global_Vars()
    
    emissions_cstruct = ffi.new("d_ES *")
    aix_cint = ffi.new('int *')
    
    test_cases = [#(i, d_Rem, d_Con),
                  (0, 0, 0),
                  (0, 1, 2),
                  (4, 0.5, 6),
                  (7, 8.5, 3),
                  (3, 100, -5),
                  (8, 0, 6),
                  (1, 5, 0)
                  ]
    test_fuels = [#(aix, f_sigma),
                  (0, 0),
                  (1,5.91),
                  (2, 12.7),
                  (3, 20),
                  (4, 31),
                  (5, 105.5),
                  (6, 394),
                  (7, 1490),
                  (8, 8300)
                  ]
    for aix, f_sigma in test_fuels:
        aix_cint[0] = aix
        fofem_lib.BRN_SetFuel(aix_cint, b'', 0, 0, f_sigma)
        glob_defines.sigma[aix] = f_sigma
    
    for i, d_Rem, d_Con in test_cases:
        
        fe.ES_SetComp(i, d_Rem, d_Con, con, glob_defines)
        fofem_lib.ES_SetComp(i, d_Rem, d_Con, emissions_cstruct)
        
        assert con.d_cn_1kSmoPerCent == emissions_cstruct.d_cn_1kSmoPerCent
        assert con.d_cn_100HrSmoPerCent == emissions_cstruct.d_cn_100HrSmoPerCent
        assert con.d_cn_10HrSmoPerCent == emissions_cstruct.d_cn_10HrSmoPerCent
        assert con.d_cn_1HrSmoPerCent == emissions_cstruct.d_cn_1HrSmoPerCent
        assert con.d_cn_LitSmoPerCent == emissions_cstruct.d_cn_LitSmoPerCent
        
def test_setcomponants():
    con = Consumption()
    glob_defines = glob.Global_Vars()
    sigma_vals = SigmaVals()
    
    ES_cstruct = ffi.new("d_ES *")
    af_TPA_cfloat = ffi.new("float *")
    
    test_cases = [#(iS_Init, d_Time),
                  (1, 0),
                  (0, 0),
                  (0, 15),
                  (0, 15),
                  (0, 30),
                  (0, 45),
                  (0, 60),
                  ]
    
    for iS_Init, d_Time in test_cases:
        
        py_out = fe.ES_SetComponents(iS_Init, d_Time, con, sigma_vals, glob_defines)
        c_out = fofem_lib.ES_SetComponents (iS_Init, af_TPA_cfloat, d_Time, ES_cstruct)
        
        assert py_out == c_out
        

    
        