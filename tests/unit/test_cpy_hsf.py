from cffi import FFI
import logging
import math
import pytest


import py_fofem.herb_shrub_foliage as hf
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



# #how to create 'c' variables in python
a_CI = ffi.new('d_CI *')
a_CO = ffi.new('d_CO *')
a_DUF = ffi.new('d_DUF *')

#test PFW_Shrub_Eq236

@pytest.mark.parametrize("season, f_Shrub",[
    (e_Season.Fall, 0.2),
    (e_Season.Summer, 5),
    (e_Season.Winter, 20),
    (e_Season.Spring, 8.8)
])

def test_shrub_eq236(season, f_Shrub):
    flinput = FuelloadInput()
    cons_input_cstruct = ffi.new('d_CI *')
    
    flinput.season = season
    flinput.f_Shrub = f_Shrub
    cons_input_cstruct.cr_Season = str(season)[9:].encode('ascii')
    
    py_out = hf.PFW_Shrub_Eq236(flinput)
    c_out = c_fofem_lib.PFW_Shrub_Eq236 (f_Shrub, cons_input_cstruct)
    
    assert py_out == pytest.approx(c_out)
    
    
#test hsf manager with c
@pytest.mark.parametrize("cover_group, region, season, fuelcat, f_Shrub, f_Herb, f_Lit, f_Duff, f_DuffDepth, duff_moisture, lit_moi", [
                  (e_Covergroup.SageBrush, e_Region.InteriorWest, e_Season.Fall, e_FuelCat.Piles, 0.50, 1.0, 1.0, 1.0, 4.0, 10.0, 1.2), 
                  (e_Covergroup.PinFlaWoo, e_Region.InteriorWest, e_Season.Fall, e_FuelCat.Piles, 0.50, 1.0, 1.0, 1.0, 4.0, 10.0, 0.80),
                  (e_Covergroup.Pocosin, e_Region.SouthEast, e_Season.Spring, e_FuelCat.Piles, 0.50, 0.70, 0.70, 0.50, 10.0, 50., 1.2),
                  (e_Covergroup.CoastPlain, e_Region.SouthEast, e_Season.Spring, e_FuelCat.Piles, 0.50, 0.70, 0.70, 0.50, 10.0, 50., 1.2),
                  ])
def test_hsf_manager_withc(cover_group, region, season, fuelcat, f_Shrub, f_Herb, f_Lit, f_Duff, f_DuffDepth, duff_moisture, lit_moi):
    #add cases that test lines 118, 125, 184, 216, 349
    env_var = PointDynamic()
    flinput = FuelloadInput()
    Con = ConOutput()
    hsfbdcon = HSFBDCon()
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
    flinput.f_LitMoi = lit_moi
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

    
    errmes_c = errmes_cchar[0]
    
    c_fofem_lib.HSF_Mngr (cons_input_cstruct, cons_output_cstruct, errmes_c)
    hf.HSF_Mngr(flinput, Con, hsfbdcon, env_var)
    
    print(Con.f_DufPos)
    print(Con.f_DufCon)
       
    assert Con.f_HerPer    ==  pytest.approx(cons_output_cstruct.f_HerPer)
    assert Con.f_HerPos    ==  pytest.approx(cons_output_cstruct.f_HerPos, abs=1e-4)
    assert Con.f_HerCon    ==  pytest.approx(cons_output_cstruct.f_HerCon)
    assert Con.f_ShrPer    ==  pytest.approx(cons_output_cstruct.f_ShrPer)
    assert Con.f_ShrPos    ==  pytest.approx(cons_output_cstruct.f_ShrPos)
    assert Con.f_ShrCon    ==  pytest.approx(cons_output_cstruct.f_ShrCon)
    assert Con.f_BraPer    ==  cons_output_cstruct.f_BraPer
    assert Con.f_BraPos    ==  cons_output_cstruct.f_BraPos
    assert Con.f_BraCon    ==  cons_output_cstruct.f_BraCon
    assert Con.f_FolPer    ==  cons_output_cstruct.f_FolPer
    assert Con.f_FolPos    ==  cons_output_cstruct.f_FolPos
    assert Con.f_FolCon    ==  cons_output_cstruct.f_FolCon
    assert Con.f_DufPer    ==  cons_output_cstruct.f_DufPer
    assert Con.f_DufPos    ==  pytest.approx(cons_output_cstruct.f_DufPos)
    assert Con.f_DufCon    ==  pytest.approx(cons_output_cstruct.f_DufCon)
    assert Con.f_LitCon    ==  pytest.approx(cons_output_cstruct.f_LitCon)


#Calc_Shrub and herb Test
@pytest.mark.parametrize("cg, region, season, f_Shrub", [
                  (e_Covergroup.PinFlaWoo, e_Region.InteriorWest, e_Season.Fall, 1.0), 
                  (e_Covergroup.PinFlaWoo, e_Region.SouthEast, e_Season.Summer, .80), 
                  (e_Covergroup.Pocosin, e_Region.SouthEast, e_Season.Spring, 0.8), 
                  (e_Covergroup.SageBrush, e_Region.InteriorWest, e_Season.Fall, 10),
                  (e_Covergroup.SageBrush, e_Region.PacificWest, e_Season.Summer, 10),
                  (e_Covergroup.ShrubGroup, e_Region.PacificWest, e_Season.Summer, 4.4),
                  (e_Covergroup.WhiPinHem, e_Region.SouthEast, e_Season.Spring, 0.8),
                  (e_Covergroup.WhiPinHem, e_Region.No_Region, e_Season.Spring, 4.5),
                  (e_Covergroup.WhiPinHem, e_Region.No_Region, e_Season.Spring, 0)
                  ])

def test_calcshrub_herb(cg, region, season, f_Shrub):
    flinput = FuelloadInput()
    env_var = PointDynamic()
    hsfbdcon = HSFBDCon()
    
    cons_cstruct = ffi.new('d_CI *')
    af_Con_cfloat = ffi.new('float *')
    af_Post_cfloat = ffi.new('float *')
    af_Percent_cfloat = ffi.new('float *')
    hsf_cstruct = ffi.new('d_CO *')

    flinput.covergroup = cg
    flinput.region = region
    flinput.season = season
    flinput.f_Shrub = f_Shrub
    cons_cstruct.cr_Season = str(season)[9:].encode('ascii')
    cons_cstruct.f_Shrub = f_Shrub
    cons_cstruct.cr_CoverGroup = str(cg)[13:].encode('ascii')
    cons_cstruct.cr_Region = str(region)[9:].encode('ascii')

    hf.Calc_Shrub(flinput, env_var, hsfbdcon)
    hf.Calc_Herb(flinput, hsfbdcon)
    c_out_shrub = c_fofem_lib.Calc_Shrub(cons_cstruct, af_Con_cfloat, af_Post_cfloat, af_Percent_cfloat)
    c_out_herb = c_fofem_lib.Calc_Herb(cons_cstruct, af_Con_cfloat, af_Post_cfloat, af_Percent_cfloat)
    assert hsfbdcon.i_ShrPerEqu == c_out_shrub
    assert hsfbdcon.i_HerPerEqu == c_out_herb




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