import logging
import math
import fofem_hsf as hf
from fofem_datatypes import FuelloadInput, e_Covergroup, e_Season, e_Region, DuffCon , ConOutput, SimParams, HSFBCon

#Calc_Shrub Test
def test_calcshrub():
    flinput = FuelloadInput()
    params = SimParams()
    hsf_input = HSFBCon()

    #Test case to trigger Eq 231: covergroup is ShrubGroup
    flinput.covergroup =e_Covergroup.ShrubGroup
    flinput.f_Shrub = .80
    LS = 0.20
    hf.Calc_Shrub(flinput, params, hsf_input, LS)
    assert hsf_input.f_ShrPer == ((flinput.f_Shrub * 0.80/flinput.f_Shrub)*100)

    #Test case to trigger Eq 233: covergroup is SageBrush and season is Fall
    flinput.covergroup =e_Covergroup.SageBrush
    flinput.season = e_Season.Fall
    flinput.f_Shrub = .80
    hf.Calc_Shrub(flinput, params, hsf_input, LS)
    assert hsf_input.f_ShrPer == ((flinput.f_Shrub * 0.90/flinput.f_Shrub)*100)

    #Test case to trigger Eq 233: covergroup is Pocosin, seasion is Spring, region is SE
    flinput.covergroup = e_Covergroup.Pocosin
    flinput.region = e_Region.SouthEast
    flinput.season = e_Season.Spring
    flinput.f_Shrub = .80
    hf.Calc_Shrub(flinput, params, hsf_input, LS)
    assert hsf_input.f_ShrPer == ((flinput.f_Shrub * 0.90/flinput.f_Shrub)*100)

    #Test case to trigger Eq 235: covergroup is Pocosin and seasion is Spring, region is SE
    flinput.covergroup = e_Covergroup.Pocosin
    flinput.region = e_Region.SouthEast
    flinput.season = e_Season.Fall
    flinput.f_Shrub = .80
    hf.Calc_Shrub(flinput, params, hsf_input, LS)
    assert  hsf_input.f_ShrPer == ((flinput.f_Shrub * 0.80/flinput.f_Shrub)*100)

    #Test case to trigger Eq 23:  region is NE, no other conditions true
    flinput.covergroup = e_Covergroup.Ponderosa
    flinput.region = e_Region.NorthEast
    flinput.season = e_Season.Fall
    flinput.f_Shrub = .80
    hf.Calc_Shrub(flinput, params, hsf_input, LS)
    assert hsf_input.f_ShrPer == ((flinput.f_Shrub * 0.60/flinput.f_Shrub)*100)

    #Test case to trigger Eq 236:  covergroup is Pine Flatwood
    flinput.covergroup = e_Covergroup.PinFlaWoo
    flinput.region = e_Region.NorthEast
    flinput.season = e_Season.Spring
    LS = .20
    flinput.f_Shrub =0.80
    result = hf.Calc_Shrub(flinput, params, hsf_input, LS)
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
    params.f_DFM = 50
    result = hf.Calc_Shrub(flinput, params, hsf_input, LS)
    print(result)


    return result

print(test_calcshrub())

#Calc_Herb Test
def test_calcherb():
    flinput = FuelloadInput()
    params = SimParams()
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
    

