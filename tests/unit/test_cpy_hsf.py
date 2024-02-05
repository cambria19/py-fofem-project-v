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
@pytest.mark.parametrize("cover_group, region, season, fuelcat, f_Shrub, f_Herb, f_Lit, f_Duff, f_DuffDepth, f_CroBra, f_Pc_CroBrn, f_CroFol, duff_moisture", [
                  (e_Covergroup.SageBrush, e_Region.InteriorWest, e_Season.Fall, e_FuelCat.Piles, 0.50, 1.0, 1.0, 1.0, 4.0, 8.0, 20.0, 6.0, 10.0), 
                  (e_Covergroup.PinFlaWoo, e_Region.InteriorWest, e_Season.Fall, e_FuelCat.Piles, 0.50, 1.0, 1.0, 1.0, 4.0, 8.0, 15.0, 6.0, 10.0),
                  (e_Covergroup.RedJacPin, e_Region.SouthEast, e_Season.Summer, e_FuelCat.Natural, 0.80, 0.80, 0.70, 0.50, 0.5, 10.0, 20.0, 4.0, 172.0), 
                  (e_Covergroup.Pocosin, e_Region.SouthEast, e_Season.Spring, e_FuelCat.Piles, 0.50, 0.70, 0.70, 0.50, 10.0, 25.0, 20.0, 4.0, 50.0), 
                  (e_Covergroup.ShrubGroupChaparral, e_Region.NorthEast, e_Season.Summer, e_FuelCat.Slash, 0.50, 0.80, 0.70, 0.50, 10.0, 10.0, 40.0, 8.0, 50.0),
                  ])
def test_hsf_manager_withc(cover_group, region, season, fuelcat, f_Shrub, f_Herb, f_Lit, f_Duff, f_DuffDepth, duff_moisture):
    #add cases that test lines 118, 125, 184, 216, 349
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

    
    errmes_c = errmes_cchar[0]
    
    c_fofem_lib.HSF_Mngr (cons_input_cstruct, cons_output_cstruct, errmes_c)
    hf.HSF_Mngr(flinput, duff_input, Con, hsfcon, env_var)
       
    assert hsfcon.f_HerPer    ==  pytest.approx(cons_output_cstruct.f_HerPer)
    assert hsfcon.f_HerPost   ==  pytest.approx(cons_output_cstruct.f_HerPos, abs=1e-4)
    assert hsfcon.f_HerCon    ==  pytest.approx(cons_output_cstruct.f_HerCon)
    assert hsfcon.f_ShrPer    ==  pytest.approx(cons_output_cstruct.f_ShrPer)
    assert hsfcon.f_ShrPost   ==  pytest.approx(cons_output_cstruct.f_ShrPos)
    assert hsfcon.f_ShrCon    ==  pytest.approx(cons_output_cstruct.f_ShrCon)
    assert hsfcon.f_BraPer    ==  cons_output_cstruct.f_BraPer
    assert hsfcon.f_BraPost   ==  cons_output_cstruct.f_BraPos
    assert hsfcon.f_BraCon    ==  cons_output_cstruct.f_BraCon
    assert hsfcon.f_FolPer    ==  cons_output_cstruct.f_FolPer
    assert hsfcon.f_FolPost   ==  cons_output_cstruct.f_FolPos
    assert hsfcon.f_FolCon    ==  cons_output_cstruct.f_FolCon 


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
    hsf_input = HSFBCon()
    duff = DuffCon()
    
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

    hf.Calc_Shrub(flinput, duff, env_var, hsf_input)
    hf.Calc_Herb(flinput, hsf_input)
    c_out_shrub = c_fofem_lib.Calc_Shrub(cons_cstruct, af_Con_cfloat, af_Post_cfloat, af_Percent_cfloat)
    c_out_herb = c_fofem_lib.Calc_Herb(cons_cstruct, af_Con_cfloat, af_Post_cfloat, af_Percent_cfloat)
    assert hsf_input.i_ShrPerEqu == c_out_shrub
    assert hsf_input.i_HerPerEqu == c_out_herb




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