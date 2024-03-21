from cffi import FFI
import logging
import math
import pytest

import py_fofem.sfi as sfi
from py_fofem.datatypes import e_Covergroup, e_Region, e_Season, e_FuelCat, FuelloadInput, PointDynamic, SigmaVals, HSFBDCon, ConOutput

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



@pytest.mark.parametrize("consumed, seconds", [
                  (200, 50,),
                  (200, 50,),
                  (200, 50,),
                  (200, 50,)
                   ])
def test_x_BRN_Intensity(consumed, seconds):
      f_Con_cfloat = ffi.new('float *')
      f_Seconds_cfloat = ffi.new('float *')

      f_Con = consumed
      f_Seconds = seconds

      py_out = sfi.xBRN_Intensity(f_Con, f_Seconds)
      c_out = c_fofem_lib.xBRN_Intensity(f_Con_cfloat, f_Seconds_cfloat)

      assert py_out == c_out

@pytest.mark.parametrize("hsload, lwfireint, consumed, fireint", [
                  (200, 50,),
                  (200, 50,),
                  (200, 50,),
                  (200, 50,)
                   ])
def test_HSBI_FirstMinute(hsload, lwfireint, consumed, fireint):
      f_HS_cfloat = ffi.new('float *')
      f_LWFI_cfloat = ffi.new('float *')
      af_Con_cdouble = ffi.new('double *')
      af_FI_cdouble = ffi.new('double *')

      f_HS = hsload
      f_LWFI = lwfireint
      af_Con = consumed
      af_FI = fireint

      py_out = sfi.HSBI_FirstMinute(f_HS, f_LWFI, af_Con, af_FI)
      c_out = c_fofem_lib.HSBI_FirstMinute(f_HS_cfloat, f_LWFI_cfloat, af_Con_cdouble, af_FI_cdouble)

      assert py_out == c_out




