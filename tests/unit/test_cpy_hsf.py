from cffi import FFI
import logging
import math
import pytest


import py_fofem.herb_shrub_foliage as hf
from py_fofem.datatypes import e_Covergroup, e_Region, e_Season, e_FuelCat, FuelloadInput, PointDynamic, SigmaVals, HSFBCon, DuffCon, ConOutput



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



# #how to create 'c' variables in python
a_CI = ffi.new('d_CI *')
a_CO = ffi.new('d_CO *')
a_DUF = ffi.new('d_DUF *')

#test hsf manager with c
@pytest.mark.parametrize("cover_group, region, season, fuelcat, f_Shrub, f_Herb, f_Lit, f_Duff, f_DuffDepth, f_CroBra, f_Pc_CroBrn, f_CroFol, duff_moisture", [
                  (e_Covergroup.SageBrush, e_Region.InteriorWest, e_Season.Fall, e_FuelCat.Piles, 0.50, 1.0, 1.0, 1.0, 4.0, 8.0, 20.0, 6.0, 10.0), 
                  (e_Covergroup.PinFlaWoo, e_Region.InteriorWest, e_Season.Fall, e_FuelCat.Piles, 0.50, 1.0, 1.0, 1.0, 4.0, 8.0, 15.0, 6.0, 10.0),
                  (e_Covergroup.RedJacPin, e_Region.SouthEast, e_Season.Summer, e_FuelCat.Natural, 0.80, 0.80, 0.70, 0.50, 0.5, 10.0, 20.0, 4.0, 172.0), 
                  (e_Covergroup.Pocosin, e_Region.SouthEast, e_Season.Spring, e_FuelCat.Piles, 0.50, 0.70, 0.70, 0.50, 10.0, 25.0, 20.0, 4.0, 50.0), 
                  (e_Covergroup.ShrubGroupChaparral, e_Region.NorthEast, e_Season.Summer, e_FuelCat.Slash, 0.50, 0.80, 0.70, 0.50, 10.0, 10.0, 40.0, 8.0, 50.0),
                  ])
def test_hsf_manager_withc(cover_group, region, season, fuelcat, f_Shrub, f_Herb, f_Lit, f_Duff, f_DuffDepth, f_CroBra, f_Pc_CroBrn, f_CroFol, duff_moisture):
    env_var = PointDynamic()
    duff_input = DuffCon()
    flinput = FuelloadInput()
    Con = ConOutput()
    hsfcon = HSFBCon()
    cons_input_cstruct = ffi.new('d_CI *')
    cons_output_cstruct = ffi.new('d_CO *')
    errmes_cchar = ffi.new('char *')
    
    flinput.covergroup = cover_group
    flinput.region = region
    flinput.season = season
    flinput.fuelcat = fuelcat
    flinput.f_Shrub = f_Shrub
    flinput.f_Herb = f_Herb
    flinput.f_Lit = f_Lit
    flinput.f_Duff = f_Duff
    flinput.f_DuffDepth = f_DuffDepth
    flinput.f_CroBra = f_CroBra
    flinput.f_Pc_CroBrn = f_Pc_CroBrn
    flinput.f_CroFol = f_CroFol
    env_var.duff_moisture = duff_moisture
    
    
    cons_input_cstruct.cr_CoverGroup = str(cover_group)[13:].encode('ascii')
    cons_input_cstruct.cr_Region = str(region)[9:].encode('ascii')
    cons_input_cstruct.cr_Season = str(season)[9:].encode('ascii')
    cons_input_cstruct.cr_FuelCategory = str(fuelcat)[10:].encode('ascii')
    cons_input_cstruct.f_Shrub = f_Shrub
    cons_input_cstruct.f_Herb = f_Herb
    cons_input_cstruct.f_Lit = f_Lit
    cons_input_cstruct.f_Duff = f_Duff
    cons_input_cstruct.f_DufDep = f_DuffDepth  
    cons_input_cstruct.f_CroBra = f_CroBra
    cons_input_cstruct.f_Pc_CroBrn = f_Pc_CroBrn
    cons_input_cstruct.f_CroFol = f_CroFol
    cons_input_cstruct.f_MoistDuff = duff_moisture
    cons_input_cstruct.cr_DufMoiMet = b'Entire'
    logging.debug(str(cover_group)[13:].encode('ascii'))
    
    errmes_c = errmes_cchar[0]
    
    c_fofem_lib.HSF_Mngr (cons_input_cstruct, cons_output_cstruct, errmes_c)
    hf.HSF_Mngr(flinput, duff_input, Con, hsfcon, env_var)
    
    
    #assert Con.f_HerPre == cons_output_cstruct.f_HerPre
    #assert Con.i_HerEqu == cons_output_cstruct.i_HerEqu
    #assert Con.f_ShrPre == cons_output_cstruct.f_ShrPre
    assert Con.i_ShrEqu == cons_output_cstruct.i_ShrEqu
    #assert Con.f_FolPre == cons_output_cstruct.f_FolPre
    #assert Con.i_FolEqu == cons_output_cstruct.i_FolEqu
    #assert Con.f_BraPre == cons_output_cstruct.f_BraPre
    #assert Con.i_BraEqu == cons_output_cstruct.i_BraEqu
    #assert Con.i_DufEqu == cons_output_cstruct.i_DufEqu


@pytest.mark.parametrize("cover_group, region, season, f_Shrub, f_Herb, f_Lit, f_Duff, f_Pc_CroBrn, f_CroFol, f_CroBra, f_DW1, f_DW10, duff_moisture", [
                  (e_Covergroup.SageBrush, e_Region.NorthEast, e_Season.Fall, 1.0, 1.0, 1.0, 1.0, 0.20, 0.30, 0.50, 0.40, 0.60, 0.80), 
                  (e_Covergroup.SageBrush, e_Region.SouthEast, e_Season.Spring, .80, 0.80, 0.70, 0.50, 0.20, 0.30, 0.50, 0.40, 0.60, 0.80), 
                  (e_Covergroup.PinFlaWoo, e_Region.SouthEast, e_Season.Summer, .80, 0.80, 0.70, 0.50, 0.20, 0.30, 0.50, 0.40, 0.60, 0.80), 
                  (e_Covergroup.ShrubGroup, e_Region.SouthEast, e_Season.Summer, .80, 0.80, 0.70, 0.50, 0.20, 0.30, 0.50, 0.40, 0.60, 0.80),
                  (e_Covergroup.Pocosin, e_Region.SouthEast, e_Season.Fall, .80, 0.80, 0.70, 0.50, 0.20, 0.30, 0.50, 0.40, 0.60, 0.80),
                  (e_Covergroup.RedJacPin, e_Region.SouthEast, e_Season.Summer, .80, 0.80, 0.70, 0.50, 0.20, 0.30, 0.50, 0.40, 0.60, 0.80),
                  (e_Covergroup.ShrubGroupChaparral, e_Region.NorthEast, e_Season.Summer, .80, 0.80, 0.70, 0.50, 0.20, 0.30, 0.50, 0.40, 0.60, 0.80)
                  ])
#Calc_Shrub Test
def test_calcshrub(cover_group, region, season, f_Shrub, f_Herb, f_Lit, f_Duff, f_Pc_CroBrn, f_CroFol, f_CroBra, f_DW1, f_DW10, duff_moisture):
    flinput = FuelloadInput()
    env_var = PointDynamic()
    hsf_input = HSFBCon()
    duff = DuffCon()
    cons_input_cstruct = ffi.new('d_CI *')
    af_Con_cfloat = ffi.new('float *')
    af_Post_cfloat = ffi.new('float *')
    af_Percent_cfloat = ffi.new('float *')

    #python2consumption_cstruct(params, duff_input, fl_input)
    flinput.covergroup = cover_group
    flinput.region = region
    flinput.season = season
    flinput.f_Shrub = f_Shrub
    flinput.f_Herb = f_Herb
    flinput.f_Lit = f_Lit
    flinput.f_Duff = f_Duff
    flinput.f_Pc_CroBrn = f_Pc_CroBrn
    flinput.f_CroFol = f_CroFol
    flinput.f_CroBra = f_CroBra
    flinput.f_DW1 = f_DW1
    flinput.f_DW10 = f_DW10
    env_var.duff_moisture = duff_moisture
    
    cons_input_cstruct.cr_CoverGroup = str(cover_group)[13:].encode('ascii')
    cons_input_cstruct.cr_Region = str(region)[9:].encode('ascii')
    cons_input_cstruct.cr_Season = str(season)[9:].encode('ascii')
    cons_input_cstruct.f_Shrub = f_Shrub
    cons_input_cstruct.f_Herb = f_Herb
    cons_input_cstruct.f_Lit = f_Lit
    cons_input_cstruct.f_Duff = f_Duff
    cons_input_cstruct.f_MoistDuff = duff_moisture
    cons_input_cstruct.f_Pc_CroBrn = f_Pc_CroBrn
    cons_input_cstruct.f_CroFol = f_CroFol
    cons_input_cstruct.f_CroBra = f_CroBra 
    cons_input_cstruct.f_DW1 = f_DW1
    cons_input_cstruct.f_DW10 = f_DW10
    cons_input_cstruct.f_MoistDuff = duff_moisture
      
    #C++
    py_out = hf.Calc_Shrub(flinput, duff, env_var, hsf_input)
    c_out = c_fofem_lib.Calc_Shrub(cons_input_cstruct, af_Con_cfloat, af_Post_cfloat, af_Percent_cfloat)
    assert py_out == c_out

@pytest.mark.parametrize("cover_group, region, season, f_Shrub, f_Herb, f_Lit", [
                  (e_Covergroup.PinFlaWoo, e_Region.NorthEast, e_Season.Fall, 1.0, 1.0, 1.0), 
                  (e_Covergroup.SageBrush, e_Region.SouthEast, e_Season.Spring, .80, 0.80, 0.70), 
                  (e_Covergroup.GrassGroup, e_Region.NorthEast, e_Season.Spring, .80, 0.80, 0.70), 
                  (e_Covergroup.Ponderosa, e_Region.NorthEast, e_Season.Fall, .80, 0.80, 0.70),
                  ])
#Calc_Herb Test
def test_calcherb(cover_group, region, season, f_Shrub, f_Herb, f_Lit):
    flinput = FuelloadInput()
    hsf_input = HSFBCon()
    cons_input_cstruct = ffi.new('d_CI *')
    af_Con_cfloat = ffi.new('float *')
    af_Post_cfloat = ffi.new('float *')
    af_Percent_cfloat = ffi.new('float *')

    #python2consumption_cstruct(params, duff_input, fl_input)
    flinput.covergroup = cover_group
    flinput.region = region
    flinput.season = season
    flinput.f_Shrub = f_Shrub
    flinput.f_Herb = f_Herb
    flinput.f_Lit = f_Lit
   
    cons_input_cstruct.cr_CoverGroup = str(cover_group)[13:].encode('ascii')
    cons_input_cstruct.cr_Region = str(region)[9:].encode('ascii')
    cons_input_cstruct.cr_Season = str(season)[9:].encode('ascii')
    cons_input_cstruct.f_Shrub = f_Shrub
    cons_input_cstruct.f_Herb = f_Herb
    cons_input_cstruct.f_Lit = f_Lit

    py_out = hf.Calc_Herb(flinput, hsf_input)
    c_out = c_fofem_lib.Calc_Herb(cons_input_cstruct, af_Con_cfloat, af_Post_cfloat, af_Percent_cfloat)
    assert py_out == c_out

@pytest.mark.parametrize("f_Pc_CroBrn, f_CroBra, f_CroFol", [
                  (1.0, 1.0, 1.0), 
                  (.80, 0.80, 0.70), 
                  (.80, 0.80, 0.70), 
                  (.80, 0.80, 0.70),
                  ])
#Calc_CrownBranch Test
def test_calccrownbranch(f_Pc_CroBrn, f_CroBra, f_CroFol):
    flinput = FuelloadInput()
    hsf_input = HSFBCon()
    cons_input_cstruct = ffi.new('d_CI *')
    af_Con_cfloat = ffi.new('float *')
    af_Post_cfloat = ffi.new('float *')
    af_Percent_cfloat = ffi.new('float *')

    #python2consumption_cstruct(params, duff_input, fl_input)
    flinput.f_Pc_CroBrn = f_Pc_CroBrn
    flinput.f_CroBra = f_CroBra
    flinput.f_CroFol = f_CroFol

    cons_input_cstruct.f_Pc_CroBrn = f_Pc_CroBrn
    cons_input_cstruct.f_CroBra = f_CroBra
    cons_input_cstruct.f_CroFol = f_CroFol

    py_out = hf.Calc_CrownBranch(flinput, hsf_input)
    c_out = c_fofem_lib.Calc_CrownBranch(cons_input_cstruct, af_Con_cfloat, af_Post_cfloat, af_Percent_cfloat)
    assert py_out == c_out

@pytest.mark.parametrize("f_Pc_CroBrn, f_CroBra, f_CroFol", [
                  (1.0, 1.0, 1.0), 
                  (.80, 0.80, 0.70), 
                  (.80, 0.80, 0.70), 
                  (.80, 0.80, 0.70),
                  ])
#Calc_CrownFoliage Test
def test_calccrownfoliage(f_Pc_CroBrn, f_CroBra, f_CroFol):
    flinput = FuelloadInput()
    hsf_input = HSFBCon()
    cons_input_cstruct = ffi.new('d_CI *')
    af_Con_cfloat = ffi.new('float *')
    af_Post_cfloat = ffi.new('float *')
    af_Percent_cfloat = ffi.new('float *')

    #python2consumption_cstruct(params, duff_input, fl_input)
    flinput.f_Pc_CroBrn = f_Pc_CroBrn
    flinput.f_CroBra = f_CroBra
    flinput.f_CroFol = f_CroFol

    cons_input_cstruct.f_Pc_CroBrn = f_Pc_CroBrn
    cons_input_cstruct.f_CroBra = f_CroBra
    cons_input_cstruct.f_CroFol = f_CroFol

    py_out = hf.Calc_CrownFoliage(flinput, hsf_input)
    c_out = c_fofem_lib.Calc_CrownFoliage(cons_input_cstruct, af_Con_cfloat, af_Post_cfloat, af_Percent_cfloat)
    assert py_out == c_out