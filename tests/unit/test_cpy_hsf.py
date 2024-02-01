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
a_DUF = ffi.new('d_DUF *')

#test hsf manager with c
@pytest.mark.parametrize("cover_group, region, season, fuelcat, f_Shrub, f_Herb, f_Lit, f_Duff, f_DuffDepth, duff_moisture", [
                  (e_Covergroup.PinFlaWoo, e_Region.InteriorWest, e_Season.Fall, e_FuelCat.Piles, 1.0, 1.0, 1.0, 1.0, 4, 10), 
                  (e_Covergroup.PinFlaWoo, e_Region.SouthEast, e_Season.Summer, e_FuelCat.Slash, .80, 0.80, 0.70, 0.50, 0.5, 172), 
                  (e_Covergroup.Pocosin, e_Region.SouthEast, e_Season.Spring, e_FuelCat.Piles, .80, 0.80, 0.70, 0.50, 10, 50), 
                  ])
def test_hsf_manager_withc(cover_group, region, season, fuelcat, f_Shrub, f_Herb, f_Lit, f_Duff, f_DuffDepth, duff_moisture):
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
    cons_input_cstruct.f_MoistDuff = duff_moisture
    cons_input_cstruct.cr_DufMoiMet = b'Entire'
    logging.debug(str(cover_group)[13:].encode('ascii'))
    
    errmes_c = errmes_cchar[0]
    
    c_fofem_lib.HSF_Mngr (cons_input_cstruct, cons_output_cstruct, errmes_c)
    hf.HSF_Mngr(flinput, duff_input, Con, hsfcon, env_var)
    
    
    assert Con.f_HerPre == cons_output_cstruct.f_HerPre
    #assert Con.i_HerEqu == cons_output_cstruct.i_HerEqu
    #assert Con.f_ShrPre == cons_output_cstruct.f_ShrPre
    #assert Con.i_ShrEqu == cons_output_cstruct.i_ShrEqu
    #assert Con.f_FolPre == cons_output_cstruct.f_FolPre
    #assert Con.i_FolEqu == cons_output_cstruct.i_FolEqu
    #assert Con.f_BraPre == cons_output_cstruct.f_BraPre
    #assert Con.i_BraEqu == cons_output_cstruct.i_BraEqu
    #assert Con.i_DufEqu == cons_output_cstruct.i_DufEqu


#Calc_Shrub Test
def test_calcshrub():
    flinput = FuelloadInput()
    env_var = PointDynamic()
    hsf_input = HSFBCon()
    duff = DuffCon()
    cons_cstruct = ffi.new('d_CI *')
    af_Con_cfloat = ffi.new('float *')
    af_Post_cfloat = ffi.new('float *')
    af_Percent_cfloat = ffi.new('float *')
    hsf_cstruct = ffi.new('d_CO *')

    test_cases = [ #(cover_group, region, season, f_Shrub, LS)
                  (e_Covergroup.PinFlaWoo, e_Region.InteriorWest, e_Season.Fall, 1.0, .20, 10), 
                  (e_Covergroup.PinFlaWoo, e_Region.SouthEast, e_Season.Summer, .80, .20, 10), 
                  #(e_Covergroup.Pocosin, e_Region.SouthEast, e_Season.Spring, .80, .20), 
                  ]
    for cg, region, season, f_Shrub, LS in test_cases:
        #python2consumption_cstruct(params, duff_input, fl_input)
        flinput.covergroup = cg
        flinput.region = region
        flinput.season = season
        flinput.f_Shrub = f_Shrub
        LS = LS

        cons_cstruct.cr_Season = str(season)[9:].encode('ascii')
        cons_cstruct.f_Shrub = f_Shrub
        cons_cstruct.cr_CoverGroup = str(cg)[13:].encode('ascii')
        cons_cstruct.cr_Region = str(region)[9:].encode('ascii')
      
    #C++
    hf.Calc_Shrub(flinput, duff, env_var, hsf_input, LS)
    c_fofem_lib.Calc_Shrub(a_CI, af_Con_cfloat, af_Post_cfloat, af_Percent_cfloat)
    assert hsf_input.f_ShrPer == pytest.approx(hsf_cstruct.i_ShrEqu)



# #HSF Mngr Test
# def test_HSF_manager():
#     env_var = PointDynamic()
#     duff_input = DuffCon()
#     flinput = FuelloadInput()
#     Con = ConOutput()
#     hsf = HSFBCon()

#     #C++
#     cons_cstruct = ffi.new('d_CI *')
#     hsf_cstruct = ffi.new('d_CO *')

#     test_cases = [ #(cover_group, region, season, f_Shrub, LS, f_Herb, f_Lit, Lh, f_Duff, f_MoistDuff)
#                   (e_Covergroup.PinFlaWoo, e_Region.InteriorWest, e_Season.Fall, 1.0, 1.0, 1.0, 1.0, 0.20, 1.0, 0.80), 
#                   (e_Covergroup.PinFlaWoo, e_Region.SouthEast, e_Season.Summer, .80, 0.20, 0.80, 0.70, 0.20, 0.50, 0.80), 
#                   (e_Covergroup.Pocosin, e_Region.SouthEast, e_Season.Spring, .80, 0.20, 0.80, 0.70, 0.20, 0.50, 0.80), 
#                   ]
#     results = []
#     for cg, region, season, f_Shrub, LS, f_Herb, f_Lit, Lh, f_Duff, f_MoistDuff in test_cases:
#         flinput.covergroup = cg
#         flinput.region = region
#         flinput.season = season
#         flinput.f_Shrub = f_Shrub
#         #LS = LS
#         #Lh = Lh
#         flinput.f_Herb = f_Herb
#         flinput.f_Lit = f_Lit
#         #Lh = Lh
#         flinput.f_Duff = f_Duff
#         env_var.duff_moisture = f_MoistDuff

#         #C++
#         cons_cstruct.cr_CoverGroup = str(cg)[13:].encode('ascii')
#         cons_cstruct.cr_Region = str(region)[9:].encode('ascii')
#         cons_cstruct.cr_Season = str(season)[9:].encode('ascii')
#         cons_cstruct.f_Shrub = f_Shrub
#         cons_cstruct.f_Herb = f_Herb
#         cons_cstruct.f_Lit = f_Lit
#         cons_cstruct.f_Duff = f_Duff
#         cons_cstruct.f_MoistDuff = f_MoistDuff


        

#         hf.HSF_Mngr(flinput, duff_input, Con, hsf, LS, Lh, env_var)
#         #C++
#         fofem_lib.HSF_Mngr(cons_cstruct, hsf_cstruct)

#         assert hsf.f_ShrPer == pytest.approx(hsf_cstruct.f_ShrPer)
#         #print(Con.i_ShrEqu)
#         #results.append(Con.i_ShrEqu)
#     return results



# print(test_HSF_manager())