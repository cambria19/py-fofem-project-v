from cffi import FFI
import logging
logging.basicConfig(level=logging.DEBUG)

from py_fofem.fofem_datatypes import *
import py_fofem.fofem_es_calc as fe
import py_fofem.fofem_globdefines as glob

#make an FFI object
ffi = FFI()

#FFI-style headers - these files describe functions in ffi c-like format.
header_paths = ['tests/cpp_libs/cffi_structs.cffih', 'tests/cpp_libs/cffi_func.cffih']

for path in header_paths:
    with open(path, 'r') as myfile:
        source = myfile.read()
        ffi.cdef(source)
        
#ffi.cdef("int myfunc(int input, int *output);")
fofem_lib = ffi.dlopen('tests/cpp_libs/libfofem_debug_c.dylib')


def test_fic_funcs():
    sigma_vals = SigmaVals()
    glob_defines = glob.Global_Vars()
    fic_cases = [#(d_SURat, d_dendry, term, test, wnoduff, cr_FS),
                 #(-1                         , 0,                           0, 0, 0, ""),
                 #(sigma_vals.e_SURat_Lit     , 0,                           0, 0, 0, ""),
                 #(sigma_vals.e_SURat_DW1     , 300,                         1, 5, 2, "F"),
                 (sigma_vals.e_SURat_DW10    , 301.5,                       -0.1, -2, 4.5, "F"),
                 (sigma_vals.e_SURat_DW100   , 455,                         0.2, 0.1, 10, "S"),
                 #(sigma_vals.e_SURat_DWk_3_6 , glob_defines.e_Snd_dendry,   0, 0, 0,  ""),
                 #(sigma_vals.e_SURat_DWk_6_9 , glob_defines.e_Snd_dendry,   1, 2, 3,  "F"),
                 #(sigma_vals.e_SURat_DWk_9_20, glob_defines.e_Snd_dendry,   2, 5, 6,  "S"),
                 #(sigma_vals.e_SURat_DWk_20  , glob_defines.e_Snd_dendry,   1, 100, 40,  "F"),
                 #(sigma_vals.e_SURat_DWk_3_6 , glob_defines.e_Rot_dendry,   2, 0.5, 20,  "S"),
                 #(sigma_vals.e_SURat_DWk_6_9 , glob_defines.e_Rot_dendry,   3, 0.1, 0.5,  "S"),
                 #(sigma_vals.e_SURat_DWk_9_20, glob_defines.e_Rot_dendry,   4, -2, -1,  "S"),
                 #(sigma_vals.e_SURat_DWk_20  , glob_defines.e_Rot_dendry,   6, 3.2, 100,  "S"),
                 ]
input("Press enter to continue")

for d_SURat, d_dendry, term, test, wnoduff, cr_FS in fic_cases:
        cr_FS_cbyte = (cr_FS).encode('ascii')
        
        fofem_lib.FIC_Put(d_SURat, d_dendry, term, test, wnoduff, cr_FS_cbyte)
        fofem_lib.FIC_1kSmoPercent()
        fofem_lib.FIC_SmoPercent(d_SURat)
        fofem_lib.FIC_Percent()
        


test_cases = [#(dia, tf, ts, cond),
                #(0, 0, 0, 0), #0 case
                (10, 50, 25, 5 ), #Reasonable values
                (5e-9, 50, 25, 5),  #dia < b
                (20, 60, 35, 6) #High values
                ]
test_du = [(10, 25)]


input("Press enter to continue")

for u, d in test_du:
    for dia, tf, ts, cond in test_cases:

        hfm_cdouble = ffi.new('double *')
        hbar_cdouble = ffi.new('double *')
        en_cdouble = ffi.new('double *')

        fofem_lib.HeatExchange(dia, tf, ts, hfm_cdouble, hbar_cdouble, cond, en_cdouble)