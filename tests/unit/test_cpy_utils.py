from cffi import FFI
import pytest
import logging
import os
from pathlib import Path

import py_fofem.utils as ut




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


def test_tpa_to_kisq():
    tpa = 20
    py_out = ut.tpa_to_kisq(tpa)
    c_out = c_fofem_lib.TPA_To_KiSq(tpa)
    assert py_out == pytest.approx(c_out)

def test_kgsq_to_tpa():
    kgsq = 40
    py_out = ut.kgsq_to_tpa(kgsq)
    c_out = c_fofem_lib.KgSq_To_TPA(kgsq)
    assert py_out == pytest.approx(c_out)
    
def test_kgsq_to_pnd():
    kgsq = 40
    py_out = ut.kgsq_to_pnd(kgsq)
    c_out = c_fofem_lib.KgSq_To_Pnd(kgsq)
    assert py_out == c_out

def test_tpa_to_mtph():
    tpa = 4
    py_out = ut.tpa_to_mtph(tpa)
    c_out = c_fofem_lib.TPA_To_MTPH(tpa)
    assert py_out == pytest.approx(c_out)

#def test_stristr():
#    a = "Saw Palmetto"
#    b = "PALMETTO"
#    py_out = ut.stristr(a,b)
#    c_out = c_fofem_lib._stristr(a,b)
#    assert py_out == c_out
    
# def test_GramSqMt_To_Pounds():
#     f_Gram = 2
#     py_out = ut.GramSqMt_To_Pounds(f_Gram)
#     c_out = c_fofem_lib.GramSqMt_To_Pounds(f_Gram)
#     assert py_out == c_out
    
def test_mtph_to_tpa():
    mtph = 4
    py_out = ut.mtph_to_tpa(mtph)
    c_out = c_fofem_lib.MTPH_To_TPA(mtph)
    assert py_out == pytest.approx(c_out)

def test_calc_scorch():
    f_flame = 2
    py_out = ut.calc_scorch(f_flame)
    c_out = c_fofem_lib.Calc_Scorch(f_flame)
    assert py_out == pytest.approx(c_out)

def test_calc_flame():
    f_XFI = 2
    py_out = ut.calc_flame(f_XFI)
    c_out = c_fofem_lib.Calc_Flame(f_XFI)
    assert py_out == pytest.approx(c_out)

