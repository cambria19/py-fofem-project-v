from cffi import FFI
import fofem_es_calc as fe
from fofem_datatypes import *
import fofem_globdefines as glob
import pytest
import logging
logging.basicConfig(level=logging.DEBUG)
import math

#make an FFI object
ffi = FFI()

#FFI-style headers - these files describe functions in ffi c-like format.
header_paths = ['cffi_structs.cffih', 'cffi_func.cffih']

for path in header_paths:
    with open(path, 'r') as myfile:
        source = myfile.read()
        ffi.cdef(source)
        
#ffi.cdef("int myfunc(int input, int *output);")
fofem_lib = ffi.dlopen('libfofem_c.dylib')


def test_fic():
    sigma_vals = SigmaVals()
    con_cstruct = 
    fic_cases = [#(d_SURat, d_dendry, term, test, wnoduff, cr_FS),
                 (0, 0, 0, 0, 0, 0, "")
                 ]

    for d_SURat, d_dendry, term, test, wnoduff, cr_FS in fic_cases:
        fe.FIC_Put(d_SURat, d_dendry, term, test, wnoduff, cr_FS, sigma_vals)
        fe.FIC_1kSmoPercent()
        fe.FIC_SmoPercent(d_SURat)
        fe.FIC_Percent()
        
        fofem_lib.FIC_Put(d_SURat, d_dendry, term, test, wnoduff, cr_FS, sigma_vals)
        fofem_lib.FIC_1kSmoPercent()
        fofem_lib.FIC_SmoPercent(d_SURat)
        fofem_lib.FIC_Percent()