from cffi import FFI
import pytest
import logging

import py_fofem.utils as ut
import py_fofem.duff as fd
import py_fofem.es_calc as fes
from py_fofem.datatypes import PointDynamic, DuffCon, FuelloadInput, e_Covergroup, e_Region, e_FuelCat


#make an FFI object
ffi = FFI()

#FFI-style headers - these files describe functions in ffi c-like format.
header_paths = ['tests/ffi_headers/cffi_structs.cffih', 'tests/ffi_headers/cffi_func.cffih']

for path in header_paths:
    with open(path, 'r') as myfile:
        source = myfile.read()
        ffi.cdef(source)
        
#ffi.cdef("int myfunc(int input, int *output);")
fofem_lib = ffi.dlopen('tests/SpatialFOFEM/build/libspatialfofem_debug_c.dylib')


def test_loc():
    k = 20
    l = 12
    py_out = ut.loc(k,l)
    c_out = fofem_lib.loc(k,l)
    assert py_out == c_out

def test_tpa_to_kisq():
    tpa = 20
    py_out = ut.tpa_to_kisq(tpa)
    c_out = fofem_lib.TPA_To_KiSq(tpa)
    assert py_out == c_out

def test_kgsq_to_tpa():
    kgsq = 40
    py_out = ut.kgsq_to_tpa(kgsq)
    c_out = fofem_lib.KgSq_To_TPA(kgsq)
    assert py_out == c_out
    
def test_kgsq_to_pnd():
    kgsq = 40
    py_out = ut.kgsq_to_pnd(kgsq)
    c_out = fofem_lib.KgSq_To_Pnd(kgsq)
    assert py_out == c_out

def test_tpa_to_mtph():
    tpa = 4
    py_out = ut.tpa_to_mtph(tpa)
    c_out = fofem_lib.TPA_To_MTPH(tpa)
    assert py_out == c_out

def test_stristr():
    a = "Saw Palmetto"
    b = "PALMETTO"
    py_out = ut.stristr(a,b)
    c_out = fofem_lib._stristr(a,b)
    assert py_out == c_out
    

