from cffi import FFI
import logging
import os
import pytest
from pathlib import Path
from py_fofem.sfi import calc_hershr_fi, consume_hershr, consume_hershr_firstmin
from py_fofem.datatypes import ConOutput, Consumption, GlobalStatic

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


#Testing x_BRN_Intensity function
@pytest.mark.parametrize("f_Con, f_Seconds", [
                  (200, 50,),
                  (200, 50,),
                  (200, 50,),
                  (200, 50,)
                   ])
def test_x_BRN_Intensity(f_Con, f_Seconds):
      py_out = calc_hershr_fi(f_Con, f_Seconds)
      c_out = c_fofem_lib.do_xBRN_Intensity(f_Con, f_Seconds)

      assert py_out == pytest.approx(c_out)
      


#Testing HSBI_FirstMinute function
@pytest.mark.parametrize("f_HS, f_LWFI", [
                  (4, 50,), #Tests FireInt, f_HS < x
                  (20, 50,),
                  (3, 20,), #Tests FireInt, f_HS < x
                  (290, 75,)
                   ])
def test_HSBI_FirstMinute(f_HS, f_LWFI):
      Con = Consumption()
      sim_params = GlobalStatic()
      
      af_Con_cdouble = ffi.new('double *')
      af_FI_cdouble = ffi.new('double *')

     
      first_sfi, f_hs, totcon = consume_hershr_firstmin(f_HS, sim_params)

      c_fofem_lib.do_HSBI_FirstMinute(f_HS, f_LWFI, af_Con_cdouble, af_FI_cdouble)

      assert first_sfi == pytest.approx(af_FI_cdouble[0])
      
      load_rem = f_HS - totcon
      next_sfi, f_hs, con = consume_hershr(load_rem, sim_params)
      c_fofem_lib.do_HSBI_Next(f_LWFI, af_Con_cdouble, af_FI_cdouble)

      assert next_sfi == pytest.approx(af_FI_cdouble[0])


#Testing HSB_Get Function when f_Seconds < 60
#@pytest.mark.parametrize("f_ShrCon, f_HerCon, f_seconds", [
#                  (0.80, 1.20, 50),
#                  (0.80, 5.0, 20),
#                  (1.8, 2.2, 30),
#                  (3.4, 8.4, 10)
#                   ])
#def test_HSB_Get(f_ShrCon, f_HerCon, f_seconds):
#     Con = ConOutput()
#     Cons = Consumption()
#
#     Con.shrub_con = f_ShrCon
#     Con.herb_con = f_HerCon
#     sfi.HSB_Get(Con, Cons, f_seconds)
#
#     assert Cons.d_HSt == pytest.approx(Con.shrub_con + Con.herb_con-((Con.shrub_con + Con.herb_con)*(1-(f_seconds/60.0))))
#
#
##Testing HSB_Get Function when f_Seconds >= 60
#@pytest.mark.parametrize("f_ShrCon, f_HerCon, f_seconds", [
#                  (0.80, 1.20, 60),
#                  (0.80, 5.0, 80),
#                  (2.4, 4.0, 120)
#                   ])
#def test_HSB_Get_allconsumed(f_ShrCon, f_HerCon, f_seconds):
#     Con = ConOutput()
#     Cons = Consumption()
#
#     Con.shrub_con = f_ShrCon
#     Con.herb_con = f_HerCon
#     sfi.HSB_Get(Con, Cons, f_seconds)
#
#     assert Cons.hershr_con == 0
