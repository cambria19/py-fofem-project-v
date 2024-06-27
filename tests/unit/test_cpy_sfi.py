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


#Testing x_BRN_Intensity function
@pytest.mark.parametrize("f_Con, f_Seconds", [
                  (200, 50,),
                  (200, 50,),
                  (200, 50,),
                  (200, 50,)
                   ])
def test_x_BRN_Intensity(f_Con, f_Seconds):
      py_out = sfi.calc_hershr_fi(f_Con, f_Seconds)
      c_out = c_fofem_lib.do_xBRN_Intensity(f_Con, f_Seconds)

      assert py_out == pytest.approx(c_out)
      


#Testing HSBI_FirstMinute function
@pytest.mark.parametrize("f_HS, f_LWFI", [
                  (4, 50,), #Tests FireInt, f_HS < x
                  (20, 50,),
                  (3, 50,), #Tests FireInt, f_HS < x
                  (290, 50,)
                   ])
def test_HSBI_FirstMinute(f_HS, f_LWFI):
      Con = Consumption()
      
      af_Con_cdouble = ffi.new('double *')
      af_FI_cdouble = ffi.new('double *')

     
      sfi.consume_hershr_firstmin(f_HS, f_LWFI, Con)

      c_fofem_lib.do_HSBI_FirstMinute(f_HS, f_LWFI, af_Con_cdouble, af_FI_cdouble)

      assert Con.SFI_conFM == af_Con_cdouble[0]
      assert Con.SFI_HSFI == pytest.approx(af_FI_cdouble[0])

#Testing HSBI_Next function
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
     
      sfi.consume_hershr(f_HS,f_LWFI, Con)
      c_fofem_lib.do_HSBI_Next(f_LWFI, af_Con_cdouble, af_FI_cdouble)

      assert Con.SFI_conN == af_Con_cdouble[0]
      assert Con.SFI_HSFI == pytest.approx(af_FI_cdouble[0])

#Testing HSB_Get Function when f_Seconds < 60
@pytest.mark.parametrize("f_ShrCon, f_HerCon, f_seconds", [
                  (0.80, 1.20, 50),
                  (0.80, 5.0, 20),
                  (1.8, 2.2, 30),
                  (3.4, 8.4, 10)
                   ])
def test_HSB_Get(f_ShrCon, f_HerCon, f_seconds):
     Con = ConOutput()
     Cons = Consumption()

     Con.shrub_con = f_ShrCon
     Con.herb_con = f_HerCon
     sfi.HSB_Get(Con, Cons, f_seconds)

     assert Cons.d_HSt == pytest.approx(Con.shrub_con + Con.herb_con-((Con.shrub_con + Con.herb_con)*(1-(f_seconds/60.0))))


#Testing HSB_Get Function when f_Seconds >= 60
@pytest.mark.parametrize("f_ShrCon, f_HerCon, f_seconds", [
                  (0.80, 1.20, 60),
                  (0.80, 5.0, 80),
                  (2.4, 4.0, 120)
                   ])
def test_HSB_Get_allconsumed(f_ShrCon, f_HerCon, f_seconds):
     Con = ConOutput()
     Cons = Consumption()

     Con.shrub_con = f_ShrCon
     Con.herb_con = f_HerCon
     sfi.HSB_Get(Con, Cons, f_seconds)

     assert Cons.hershr_con == 0





                  