from cffi import FFI
import logging
import math
import pytest

import py_fofem.sfi as sfi
from py_fofem.datatypes import e_Covergroup, e_Region, e_Season, e_FuelCat, FuelloadInput, PointDynamic, SigmaVals, HSFBDCon, ConOutput, Consumption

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



@pytest.mark.parametrize("f_Con, f_Seconds", [
                  (200, 50,),
                  (200, 50,),
                  (200, 50,),
                  (200, 50,)
                   ])
def test_x_BRN_Intensity(f_Con, f_Seconds):
      py_out = sfi.xBRN_Intensity(f_Con, f_Seconds)
      c_out = c_fofem_lib.do_xBRN_Intensity(f_Con, f_Seconds)

      assert py_out == pytest.approx(c_out)
      


@pytest.mark.parametrize("f_HS, f_LWFI", [
                  (4, 50,), #Tests FireInt, f_HS < x
                  (20, 50,),
                  (3, 50,), #Tests FireInt, f_HS < x
                  (20, 50,)
                   ])
def test_HSBI_FirstMinute(f_HS, f_LWFI):
      Con = Consumption()
      
      af_Con_cdouble = ffi.new('double *')
      af_FI_cdouble = ffi.new('double *')

     
      sfi.HSBI_FirstMinute(f_HS, f_LWFI, Con)

      c_fofem_lib.do_HSBI_FirstMinute(f_HS, f_LWFI, af_Con_cdouble, af_FI_cdouble)

      assert Con.SFI_conFM == af_Con_cdouble[0]


@pytest.mark.parametrize("lwfireint, f_HS", [
                  (1.2, 50),
                  (0.80, 50),
                  (5, 30),
                  (6, 8),
                  (5, 20)
                   ])
def test_HSBI_Next(lwfireint, f_HS):
      Con = Consumption()
      # f_HS_cfloat = ffi.new('float *')
      # f_LWFI_cfloat = ffi.new('float *')
      af_Con_cdouble = ffi.new('double *')
      af_FI_cdouble = ffi.new('double *')

      f_LWFI = lwfireint
     
      sfi.HSBI_Next(f_HS,f_LWFI, Con)
      c_fofem_lib.do_HSBI_Next(f_LWFI, af_Con_cdouble, af_FI_cdouble)

      assert Con.SFI_conN == af_Con_cdouble[0]


