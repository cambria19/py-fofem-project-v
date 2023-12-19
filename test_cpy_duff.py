from cffi import FFI
import fofem_duff as fd
import fofem_es_calc as fes
from fofem_datatypes import *
import pytest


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

#how to create 'c' variables in python
a_CI = ffi.new('d_CI *')
a_DUF = ffi.new('d_DUF *')

a_CI.f_DW1000 = 10.8


fofem_lib.Equ_2_Per(a_CI, a_DUF)

print(a_CI.f_DW1000)

#TODO create function that converts python classes into a_CI objects
def python2consumption_cstruct(params:SimParams, duff_input:DuffCon, fl_input:FuelloadInput):
    cons_cstruct = ffi.new('d_CI *')
    cons_cstruct.cr_CoverGroup = fl_input.covergroup.value.encode('ascii')
    
    return cons_cstruct

#test duff equation 2
def test_duffeq2():
    params = SimParams()
    duff_input = DuffCon()
    cons_cstruct = ffi.new('d_CI *')
    duff_cstruct = ffi.new('d_DUF *')
    
    #min, max, default
    test_dfms = [10.0, 197.2, 50.0] 
    
    for test_dfm in test_dfms:
        params.f_DFM = test_dfm
        cons_cstruct.f_MoistDuff = test_dfm
        
        fd.duff_eq2(duff_input, params)
        fofem_lib.Equ_2_Per(cons_cstruct, duff_cstruct)
        assert duff_input.f_Per == pytest.approx(duff_cstruct.f_Per)
        
#test that duff manager runs  
def test_duff_manager():
    params = SimParams()
    duff_input = DuffCon()
    fl_input = FuelloadInput()
    cons_cstruct = ffi.new('d_CI *')
    duff_cstruct = ffi.new('d_DUF *')
    
    test_cases = [ #(cover_group, region, fuel_cat, duff_load, dfm, duff_depth)
                  (e_Covergroup.CGNone, e_Region.PacificWest, e_FuelCat.Piles, 40, 50, 3), #pile case
                  (e_Covergroup.ShrubGroupChaparral, e_Region.PacificWest, e_FuelCat.Natural, 40, 50, 4), #chapparal case
                  (e_Covergroup.CGNone, e_Region.PacificWest, e_FuelCat.Natural, 0, 10, 0), #0 duff case,
                  #(e_Covergroup.CGNone, e_Region.PacificWest, e_FuelCat.Slash, 10, 10, 10), #slash
                  #(e_Covergroup.RedJacPin, e_Region.NorthEast, e_FuelCat.Natural, 20, 10, 4), # northeast red jack pine
                  #(e_Covergroup.BalBRWSpr, e_Region.NorthEast, e_FuelCat.Natural, 40, 50, 4), #northeast balsom, black, red, white spruce
                  #(e_Covergroup.WhiPinHem, e_Region.NorthEast, e_FuelCat.Natural, 40, 197.2, 4), #northeast white pine hemlock
                  #(e_Covergroup.Pocosin, e_Region.SouthEast, e_FuelCat.Natural, 80, 20, 20), #southeast pocosin
                  #(e_Covergroup.PinFlaWoo, e_Region.SouthEast, e_FuelCat.Natural, 40, 10, 3), #southeast other
                  #(e_Covergroup.Ponderosa, e_Region.PacificWest, e_FuelCat.Natural, 5, 10, 5), #pacific west, ponderosa, low dfm
                  #(e_Covergroup.GrassGroup, e_Region.InteriorWest, e_FuelCat.Natural, 2, 197.2, 1), #interior west, grass, high dfm
                  #(e_Covergroup.SageBrush, e_Region.PacificWest, e_FuelCat.Natural, 10, 10, 1), #pacificwest, sage, low dfm
                  #(e_Covergroup.ShrubGroup, e_Region.InteriorWest, e_FuelCat.Natural, 20, 197.2, 1) #interior west, shrub, high dfm
                  ] 

    for cg, region, fuelcat, duff_load, dfm, duff_depth in test_cases:
        fl_input.covergroup = cg
        fl_input.region = region
        fl_input.fuelcat = fuelcat
        fl_input.f_Duff = duff_load
        fl_input.f_DuffDepth = duff_depth
        params.f_DFM = dfm
        
        cons_cstruct.cr_CoverGroup = cg.value.encode('ascii')
        cons_cstruct.cr_Region = region.value.encode('ascii')
        cons_cstruct.cr_FuelCategory = fuelcat.value.encode('ascii')
        cons_cstruct.f_Duff = duff_load
        cons_cstruct.f_DufDep = duff_depth
        cons_cstruct.f_MoistDuff = dfm
        cons_cstruct.cr_DufMoiMet = b'Entire'
        
        fd.duff_manager(duff_input, fl_input, params)
        fofem_lib.DUF_Mngr(cons_cstruct, duff_cstruct)
        
        print(cons_cstruct)
        assert duff_input.i_PerEqu == duff_cstruct.i_PerEqu
        assert duff_input.f_Per == pytest.approx(duff_cstruct.f_Per)
        
    