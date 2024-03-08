from cffi import FFI
import pytest
import logging

import py_fofem.utils as ut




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


# def test_loc():
#     k = 20
#     l = 12
#     py_out = ut.loc(k,l)
#     c_out = fofem_lib.loc(k,l)
#     assert py_out == c_out

def test_tpa_to_kisq():
    tpa = 20
    py_out = ut.tpa_to_kisq(tpa)
    c_out = fofem_lib.TPA_To_KiSq(tpa)
    assert py_out == pytest.approx(c_out)

def test_kgsq_to_tpa():
    kgsq = 40
    py_out = ut.kgsq_to_tpa(kgsq)
    c_out = fofem_lib.KgSq_To_TPA(kgsq)
    assert py_out == pytest.approx(c_out)
    
def test_kgsq_to_pnd():
    kgsq = 40
    py_out = ut.kgsq_to_pnd(kgsq)
    c_out = fofem_lib.KgSq_To_Pnd(kgsq)
    assert py_out == c_out

def test_tpa_to_mtph():
    tpa = 4
    py_out = ut.tpa_to_mtph(tpa)
    c_out = fofem_lib.TPA_To_MTPH(tpa)
    assert py_out == pytest.approx(c_out)

def test_mtph_to_tpa():
    mtph = 4
    py_out = ut.mtph_to_tpa(mtph)
    c_out = fofem_lib.MTPH_To_TPA(mtph)
    assert py_out == pytest.approx(c_out)

# def test_stristr():
#     a = "Saw Palmetto"
#     b = "PALMETTO"
#     py_out = ut.stristr(a,b)
#     c_out = fofem_lib._stristr(a.encode('ascii'), b.encode('ascii')).decode('ascii')
#     assert py_out == c_out
    
# def test_GramSqMt_To_Pounds():
#     f_Gram = 2
#     py_out = ut.GramSqMt_To_Pounds(f_Gram)
#     c_out = fofem_lib.GramSqMt_To_Pounds(f_Gram)
#     assert py_out == c_out

def test_calc_scorch():
    f_flame = 2
    py_out = ut.calc_scorch(f_flame)
    c_out = fofem_lib.Calc_Scorch(f_flame)
    assert py_out == pytest.approx(c_out)

def test_calc_flame():
    f_XFI = 2
    py_out = ut.calc_flame(f_XFI)
    c_out = fofem_lib.Calc_Flame(f_XFI)
    assert py_out == pytest.approx(c_out)

def test_trim_lt():
    cr = "     Saw Palmetto   "
    # cr_bytes = str(cr)[2:].encode('ascii')
    py_out = ut.trim_lt(cr)
    #c_out = fofem_lib.Trim_LT(cr_bytes)   c function doesn't return anything
    assert py_out == "Saw Palmetto"

def test_left_just():
    cr = "     Interiorwest"
    py_out = ut.left_just(cr)
    assert py_out == "Interiorwest"

def test_str_rep_chr():
    cr = "CoastalPlain"
    c_This = "al"
    c_That = ""
    py_out = ut.str_rep_chr(cr, c_This, c_That)
    assert py_out == "CoastPlain"

# @pytest.mark.parametrize("cr_data", [
#     ("This is a test string"),
#     (""),
#     ("123ABC"),
#     ("+.5"),
#     ])
# def test_get_num_type():
#     # cr_data = "This is a test string"
#     # cr_data2 = ""
#     #cr_data3 = 287f
#     cr = str(cr_data)[7:].encode('ascii')
#     # cr2 = str(cr_data)[8:].encode('ascii')
#     py_out = ut.get_num_type(cr_data)
#     c_out = fofem_lib.Get_NumTyp(cr).decode('ascii')
#     py_out2 = ut.get_num_type(cr_data2)
#     c_out2 = fofem_lib.Get_NumTyp(cr2).decode('ascii')  
#     assert py_out == c_out
#     assert py_out2 == c_out2