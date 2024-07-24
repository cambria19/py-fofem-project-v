from cffi import FFI
import logging
import pytest
from py_fofem import utils


import py_fofem.herb_shrub_foliage as hf
from py_fofem.datatypes import e_Covergroup, e_Region, e_Season, e_FuelCat, FuelloadInput, PointDynamic, ConOutput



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
    (e_Season.Fall.name, 0.2),
    (e_Season.Summer.name, 5),
    (e_Season.Winter.name, 20),
    (e_Season.Spring.name, 8.8)
])

def test_shrub_eq236(season, f_Shrub):
    flinput = FuelloadInput()
    cons_input_cstruct = ffi.new('d_CI *')
    
    flinput.season = season
    flinput.shrub = f_Shrub
    cons_input_cstruct.cr_Season = str(season).encode('ascii')
    
    py_out = hf.PFW_Shrub_Eq236(flinput)
    c_out = c_fofem_lib.PFW_Shrub_Eq236 (f_Shrub, cons_input_cstruct)
    
    assert py_out == pytest.approx(c_out)
    
    
#test hsf manager with c
@pytest.mark.parametrize("cover_group, region, season, fuelcat, f_Shrub, f_Herb, f_Lit, f_Duff, f_DuffDepth, duff_moisture, lit_moi, f_DW1, f_DW10", [
                  (e_Covergroup.SageBrush.name, e_Region.InteriorWest, e_Season.Fall.name, e_FuelCat.Piles.name, 0.50, 1.0, 1.0, 1.0, 4.0, 0.100, 1.2, 0.20, 0.80),
                  (e_Covergroup.SageBrush.name, e_Region.InteriorWest, e_Season.Summer.name, e_FuelCat.Piles.name, 0.50, 1.0, 1.0, 1.0, 4.0, 0.100, 1.2, 0.20, 0.80),  
                  (e_Covergroup.PinFlaWoo.name, e_Region.InteriorWest, e_Season.Fall.name, e_FuelCat.Piles.name, 0.50, 1.0, 1.0, 1.0, 4.0, 0.100, 0.80, 0.20, 0.80),
                  (e_Covergroup.Pocosin.name, e_Region.SouthEast, e_Season.Spring.name, e_FuelCat.Piles.name, 0.50, 0.70, 0.70, 0.50, 10.0, 0.50, 1.2, 0.20, 0.80),
                  (e_Covergroup.Pocosin.name, e_Region.SouthEast, e_Season.Fall.name, e_FuelCat.Piles.name, 0.50, 0.70, 0.70, 0.50, 10.0, 0.50, 1.2, 0.20, 0.80),
                  (e_Covergroup.RedJacPin.name, e_Region.SouthEast, e_Season.Spring.name, e_FuelCat.Piles.name, 0.50, 0.70, 0.70, 0.50, 10.0, 0.50, 1.2, 0.20, 0.80),
                  (e_Covergroup.CoastPlain.name, e_Region.SouthEast, e_Season.Spring.name, e_FuelCat.Piles.name, 0.50, 0.70, 0.70, 0.50, 10.0, 0.50, 1.2, 0.20, 0.80),
                  (e_Covergroup.ShrubGroup.name, e_Region.NorthEast, e_Season.Spring.name, e_FuelCat.Piles.name, 0.50, 0.70, 0.70, 0.50, 100, 0.50, 1.2, 0.20, 0.80)
                  ])
def test_hsf_manager(cover_group, region, season, fuelcat, f_Shrub, f_Herb, f_Lit, f_Duff, f_DuffDepth, duff_moisture, lit_moi, f_DW1, f_DW10):
    #add cases that test lines 118, 125, 184, 216, 349
    env_var = PointDynamic()
    flinput = FuelloadInput()
    con_out = ConOutput()
    cons_input_cstruct = ffi.new('d_CI *')
    cons_output_cstruct = ffi.new('d_CO *')
    errmes_cchar = ffi.new('char *')
    
    flinput.covergroup = cover_group
    flinput.region = region.value
    flinput.season = season
    flinput.fuelcat = fuelcat
    flinput.shrub = f_Shrub
    flinput.herb = f_Herb
    flinput.litter = f_Lit
    flinput.duff = f_Duff
    flinput.duffdepth = f_DuffDepth
    env_var.fmois_lit = lit_moi
    flinput.dw1 = f_DW1
    flinput.dw10 = f_DW10
    env_var.fmois_duff = duff_moisture
    
    lit_load_tpa = utils.kgsq_to_tpa(flinput.litter)/0.8 #undue modifications made for burnup
    duff_load_tpa = utils.kgsq_to_tpa(flinput.duff)
    dw10_tpa = utils.kgsq_to_tpa(flinput.dw10)
    dw1_tpa = utils.kgsq_to_tpa(flinput.dw1)
    
    
    cons_input_cstruct.cr_CoverGroup = str(cover_group).encode('ascii')
    cons_input_cstruct.cr_Region = str(region.name).encode('ascii')
    cons_input_cstruct.cr_Season = str(season).encode('ascii')
    cons_input_cstruct.cr_FuelCategory = str(fuelcat).encode('ascii')
    cons_input_cstruct.f_Shrub = f_Shrub
    cons_input_cstruct.f_Herb = f_Herb
    cons_input_cstruct.f_Lit = lit_load_tpa
    cons_input_cstruct.f_Duff = duff_load_tpa
    cons_input_cstruct.f_DufDep = f_DuffDepth  
    cons_input_cstruct.f_LitMoi = lit_moi
    cons_input_cstruct.f_DW1 = dw1_tpa
    cons_input_cstruct.f_DW10 = dw10_tpa
    cons_input_cstruct.f_MoistDuff = duff_moisture*100
    cons_input_cstruct.cr_DufMoiMet = b'Entire'

    
    errmes_c = errmes_cchar[0]
    
    c_fofem_lib.HSF_Mngr(cons_input_cstruct, cons_output_cstruct, errmes_c)
    hf.hsf_manager(flinput, con_out, env_var)
    
    print(con_out.duff_post)
    print(con_out.duff_con)
       
    assert con_out.herb_eq  ==  pytest.approx(cons_output_cstruct.i_HerEqu)
    assert con_out.herb_per  ==  pytest.approx(cons_output_cstruct.f_HerPer)
    assert con_out.herb_post  ==  pytest.approx(cons_output_cstruct.f_HerPos, abs=1e-4)
    assert con_out.herb_con  ==  pytest.approx(cons_output_cstruct.f_HerCon)
    assert con_out.shrub_eq  ==  pytest.approx(cons_output_cstruct.i_ShrEqu)
    assert con_out.shrub_per  ==  pytest.approx(cons_output_cstruct.f_ShrPer)
    assert con_out.shrub_post  ==  pytest.approx(cons_output_cstruct.f_ShrPos, abs=1e-4)
    assert con_out.shrub_con  ==  pytest.approx(cons_output_cstruct.f_ShrCon)
    assert con_out.branch_per  ==  cons_output_cstruct.f_BraPer
    assert con_out.branch_post  ==  cons_output_cstruct.f_BraPos
    assert con_out.branch_con  ==  cons_output_cstruct.f_BraCon
    assert con_out.foliage_per  ==  cons_output_cstruct.f_FolPer
    assert con_out.foliage_post  ==  cons_output_cstruct.f_FolPos
    assert con_out.foliage_con  ==  cons_output_cstruct.f_FolCon
    assert con_out.lit_con  ==  pytest.approx(cons_output_cstruct.f_LitCon)
    assert con_out.lit_per  ==  pytest.approx(cons_output_cstruct.f_LitPer)


#Calc_Shrub and herb Test
@pytest.mark.parametrize("cg, region, season, f_Shrub", [
                  (e_Covergroup.PinFlaWoo.name, e_Region.InteriorWest, e_Season.Fall.name, 1.0), 
                  (e_Covergroup.PinFlaWoo.name, e_Region.SouthEast, e_Season.Summer.name, .80), 
                  (e_Covergroup.Pocosin.name, e_Region.SouthEast, e_Season.Spring.name, 0.8), 
                  (e_Covergroup.SageBrush.name, e_Region.InteriorWest, e_Season.Fall.name, 10),
                  (e_Covergroup.SageBrush.name, e_Region.PacificWest, e_Season.Summer.name, 10),
                  (e_Covergroup.ShrubGroup.name, e_Region.PacificWest, e_Season.Summer.name, 4.4),
                  (e_Covergroup.WhiPinHem.name, e_Region.SouthEast, e_Season.Spring.name, 0.8),
                  (e_Covergroup.WhiPinHem.name, e_Region.No_Region, e_Season.Spring.name, 4.5),
                  (e_Covergroup.WhiPinHem.name, e_Region.No_Region, e_Season.Spring.name, 0)
                  ])

def test_calcshrub_herb(cg, region, season, f_Shrub):
    flinput = FuelloadInput()
    env_var = PointDynamic()
    con_out = ConOutput()
    
    cons_cstruct = ffi.new('d_CI *')
    af_Con_cfloat = ffi.new('float *')
    af_Post_cfloat = ffi.new('float *')
    af_Percent_cfloat = ffi.new('float *')
    hsf_cstruct = ffi.new('d_CO *')

    flinput.covergroup = cg
    flinput.region = region.value
    flinput.season = season
    flinput.shrub = f_Shrub
    cons_cstruct.cr_Season = str(season).encode('ascii')
    cons_cstruct.f_Shrub = f_Shrub
    cons_cstruct.cr_CoverGroup = str(cg).encode('ascii')
    cons_cstruct.cr_Region = str(region.name).encode('ascii')

    hf.calc_shrub_con(flinput, env_var, con_out)
    hf.calc_herb_con(flinput, con_out)
    c_out_shrub = c_fofem_lib.Calc_Shrub(cons_cstruct, af_Con_cfloat, af_Post_cfloat, af_Percent_cfloat)
    c_out_herb = c_fofem_lib.Calc_Herb(cons_cstruct, af_Con_cfloat, af_Post_cfloat, af_Percent_cfloat)
    assert con_out.shrub_eq == c_out_shrub
    assert con_out.herb_eq == c_out_herb

# # PFW_Litter_Eq997 Test (Pine Flatwoods)
# @pytest.mark.parametrize("load, moist", [
#                   (0.80, 1.0), 
#                   ])
# def test_PFW_Litter_Eq997(load, moist):
#     # load_cfloat = ffi.new('float *')
#     # moist_cfloat = ffi.new('float *')
#     # ai_EqNum_cint = ffi.new('int *')

#     py_out = hf.PFW_Litter_Eq997(load, moist)
#     #c_out = c_fofem_lib.PFW_Litter_Eq997(load_cfloat, moist_cfloat, ai_EqNum_cint)

#     assert py_out == 0.8

