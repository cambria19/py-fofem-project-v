from cffi import FFI
import logging
import math
import pytest


import py_fofem.herb_shrub_foliage as hf
import py_fofem.duff as duff
from py_fofem.datatypes import e_Covergroup, e_Region, e_Season, FuelloadInput, PointDynamic, HSFBCon, DuffCon, ConOutput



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

#test hsf manager with c
@pytest.mark.parametrize("cover_group, region, season, f_Shrub, LS, f_Herb, f_Lit, Lh, f_Duff, duff_moisture", [
                  (e_Covergroup.PinFlaWoo, e_Region.InteriorWest, e_Season.Fall, 1.0, 1.0, 1.0, 1.0, 0.20, 1.0, 0.80), 
                  (e_Covergroup.PinFlaWoo, e_Region.SouthEast, e_Season.Summer, .80, 0.20, 0.80, 0.70, 0.20, 0.50, 0.80), 
                  (e_Covergroup.Pocosin, e_Region.SouthEast, e_Season.Spring, .80, 0.20, 0.80, 0.70, 0.20, 0.50, 0.80), 
                  ])
def test_hsf_manager_withc(cover_group, region, season, ls, f_Lit, lh, f_Duff, duff_moisture):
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
    flinput.f_Shrub = ls
    flinput.f_Herb = lh
    flinput.f_Lit = f_Lit
    flinput.f_Duff = f_Duff
    env_var.duff_moisture = duff_moisture
    
    cons_input_cstruct.cr_CoverGroup = str(cover_group)[13:].encode('ascii')
    cons_input_cstruct.cr_Region = str(region)[9:].encode('ascii')
    cons_input_cstruct.cr_Season = str(season)[10:].encode('ascii')
    cons_input_cstruct.f_Shrub = ls
    cons_input_cstruct.f_Herb = lh
    cons_input_cstruct.f_Lit = f_Lit
    cons_input_cstruct.f_Duff = f_Duff
    cons_input_cstruct.f_MoistDuff = duff_moisture
    cons_input_cstruct.cr_DufMoiMet = b'Entire'
    logging.debug(str(cover_group)[13:].encode('ascii'))
    
    errmes_c = errmes_cchar[0]
    
    c_fofem_lib.HSF_Mngr (cons_input_cstruct, cons_output_cstruct, errmes_c)
    hf.HSF_Mngr(flinput, duff_input, Con, hsfcon, LS, Lh, env_var)
    
    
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
    #cons_cstruct = ffi.new('d_CI *')
    #duff_cstruct = ffi.new('d_DUF *')

    #Test case to trigger Eq 231: covergroup is ShrubGroup
    flinput.covergroup =e_Covergroup.ShrubGroup
    flinput.f_Shrub = .80
    LS = 0.20
    hf.Calc_Shrub(flinput, duff, env_var, hsf_input, LS)
    assert hsf_input.f_ShrPer == ((flinput.f_Shrub * 0.80/flinput.f_Shrub)*100)

    #Test case to trigger Eq 233: covergroup is SageBrush and season is Fall
    flinput.covergroup =e_Covergroup.SageBrush
    flinput.season = e_Season.Fall
    flinput.f_Shrub = .80
    hf.Calc_Shrub(flinput, duff, env_var, hsf_input, LS)
    assert hsf_input.f_ShrPer == ((flinput.f_Shrub * 0.90/flinput.f_Shrub)*100)

    #Test case to trigger Eq 233: covergroup is Pocosin, seasion is Spring, region is SE
    flinput.covergroup = e_Covergroup.Pocosin
    flinput.region = e_Region.SouthEast
    flinput.season = e_Season.Spring
    flinput.f_Shrub = .80
    hf.Calc_Shrub(flinput, duff, env_var, hsf_input, LS)
    assert hsf_input.f_ShrPer == ((flinput.f_Shrub * 0.90/flinput.f_Shrub)*100)

    #Test case to trigger Eq 235: covergroup is Pocosin and seasion is Spring, region is SE
    flinput.covergroup = e_Covergroup.Pocosin
    flinput.region = e_Region.SouthEast
    flinput.season = e_Season.Fall
    flinput.f_Shrub = .80
    hf.Calc_Shrub(flinput, duff, env_var, hsf_input, LS)
    assert  hsf_input.f_ShrPer == ((flinput.f_Shrub * 0.80/flinput.f_Shrub)*100)

    #Test case to trigger Eq 23:  region is NE, no other conditions true
    flinput.covergroup = e_Covergroup.Ponderosa
    flinput.region = e_Region.NorthEast
    flinput.season = e_Season.Fall
    flinput.f_Shrub = .80
    result = hf.Calc_Shrub(flinput, duff, env_var, hsf_input, LS)
    assert hsf_input.f_ShrPer == ((flinput.f_Shrub * 0.60/flinput.f_Shrub)*100)
    print(result)

    #Test case to trigger Eq 236:  covergroup is Pine Flatwood
    flinput.covergroup = e_Covergroup.PinFlaWoo
    flinput.region = e_Region.NorthEast
    flinput.season = e_Season.Spring
    LS = .20
    flinput.f_Shrub =0.80
    result = hf.Calc_Shrub(flinput, duff, env_var, hsf_input, LS)
    print(result)
    

    #Test case to trigger Eq 234:  region is SE, no other conditions true but region
    flinput.covergroup = e_Covergroup.Ponderosa
    flinput.region = e_Region.SouthEast
    flinput.season = e_Season.Spring
    flinput.f_Shrub = .80
    flinput.f_Lit = 0.95
    flinput.f_Duff = 7.0
    flinput.f_DW10 = 2.0
    flinput.f_DW1 = 1.5
    env_var.duff_moisture = 50
    result = hf.Calc_Shrub(flinput, duff, env_var, hsf_input, LS)
    print(result)


    return result

print(test_calcshrub())

#Calc_Herb Test
def test_calcherb():
    flinput = FuelloadInput()
    env_var = PointDynamic()
    hsf_input = HSFBCon()

    #Test case to trigger Eq 223, covergroup is Pine Flatwoods
    flinput.covergroup = e_Covergroup.PinFlaWoo
    flinput.f_Herb = 0.70
    flinput.f_Lit = 0.80
    Lh = 0.60
    hf.Calc_Herb(flinput, hsf_input, Lh)
    assert hsf_input.f_HerPer == (((Lh * 0.9944)/flinput.f_Herb)*100)
    
    #Test case to trigger Eq 222, region is SE
    flinput.covergroup = e_Covergroup.ShrubGroup
    flinput.region = e_Region.SouthEast
    flinput.f_Herb = 0.70
    flinput.f_Lit = 0.80
    hf.Calc_Herb(flinput, hsf_input, Lh)
    assert hsf_input.f_HerPer == (((-0.059 + (0.004 * flinput.f_Lit) + (0.917 * flinput.f_Herb))/flinput.f_Herb)*100)
    
    #Test case to trigger Eq 221, covergroup is Grass Group and season is Spring
    flinput.covergroup = e_Covergroup.GrassGroup
    flinput.season = e_Season.Spring
    flinput.region = e_Region.NorthEast
    flinput.f_Herb = 0.70
    flinput.f_Lit = 0.80
    hf.Calc_Herb(flinput, hsf_input, Lh)
    assert hsf_input.f_HerPer == ((flinput.f_Herb * 0.90)/flinput.f_Herb)*100

    #Test case to trigger Eq 22, no other conditions met
    flinput.covergroup = e_Covergroup.Ponderosa
    flinput.season = e_Season.Fall
    flinput.region = e_Region.NorthEast
    flinput.f_Herb = 0.70
    flinput.f_Lit = 0.80
    hf.Calc_Herb(flinput, hsf_input, Lh)
    assert hsf_input.f_HerPer == (flinput.f_Herb/flinput.f_Herb)*100

print(test_calcherb())

#Calc_CrownBranch Test
def test_calccrownbranch():
    flinput= FuelloadInput()
    hsf_input = HSFBCon()

    flinput.f_Pc_CroBrn = 20
    flinput.f_CroBra = 70
    hf.Calc_CrownBranch(flinput, hsf_input)
    assert hsf_input.f_BraPer == (((flinput.f_Pc_CroBrn / 100) * flinput.f_CroBra * 0.50)/flinput.f_CroBra)*100

print(test_calccrownbranch())

#Calc_CrownFoliage Test
def test_calccrownfoliage():
    flinput= FuelloadInput()
    hsf_input = HSFBCon()

    flinput.f_Pc_CroBrn = 20
    flinput.f_CroFol = 70
    flinput.f_Pc_CroBrn = 20
    hf.Calc_CrownFoliage(flinput, hsf_input)
    assert hsf_input.f_FolPer == 20
    
print(test_calccrownfoliage())


#HSF Mngr Test
def test_HSF_manager():
    env_var = PointDynamic()
    duff_input = DuffCon()
    flinput = FuelloadInput()
    Con = ConOutput()
    hsf = HSFBCon()

    #C++
    # cons_cstruct = ffi.new('d_CI *')
    # hsf_cstruct = ffi.new('d_CO *')

    test_cases = [ #(cover_group, region, season, f_Shrub, LS, f_Herb, f_Lit, Lh, f_Duff, duff_moisture)
                  (e_Covergroup.PinFlaWoo, e_Region.InteriorWest, e_Season.Fall, 1.0, 1.0, 1.0, 1.0, 0.20, 1.0, 0.80), 
                  (e_Covergroup.PinFlaWoo, e_Region.SouthEast, e_Season.Summer, .80, 0.20, 0.80, 0.70, 0.20, 0.50, 0.80), 
                  (e_Covergroup.Pocosin, e_Region.SouthEast, e_Season.Spring, .80, 0.20, 0.80, 0.70, 0.20, 0.50, 0.80), 
                  ]
    results = []
    for cg, region, season, f_Shrub, LS, f_Herb, f_Lit, Lh, f_Duff, duff_moisture in test_cases:
        #TODO f_Shrub and LS are the same thing?
        flinput.covergroup = cg
        flinput.region = region
        flinput.season = season
        flinput.f_Shrub = f_Shrub
        #LS = LS
        #Lh = Lh
        flinput.f_Herb = f_Herb
        flinput.f_Lit = f_Lit
        #Lh = Lh
        flinput.f_Duff = f_Duff
        env_var.duff_moisture = duff_moisture
        

        #C++
        # cons_cstruct.cr_CoverGroup = str(cg)[13:].encode('ascii')
        # cons_cstruct.cr_Region = str(region)[9:].encode('ascii')
        # cons_cstruct.cr_Season = str(season)[9:].encode('ascii')
        # cons_cstruct.f_Shrub = f_Shrub
        # cons_cstruct.f_Herb = f_Herb
        # cons_cstruct.f_Lit = f_Lit
        # cons_cstruct.f_Duff = f_Duff


        

        hf.HSF_Mngr(flinput, duff_input, Con, hsf, LS, Lh, env_var)
        #C++
        # fofem_lib.HSF_Mngr(cons_cstruct, hsf_cstruct)

        #assert hsf.f_ShrPer == pytest.approx(hsf_cstruct.f_ShrPer)
        print(Con.i_ShrEqu)
        results.append(Con.i_ShrEqu)
    return results


print(test_HSF_manager())


Ls = hf.Ton_To_Mega(1.0)
load = math.log(Ls)
Cs = math.exp(-0.1889 + (0.9049 * load) + (0.0676 * 1))

f = hf.Mega_To_Ton(Cs) 
print(f)