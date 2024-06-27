from cffi import FFI
import py_fofem.herb_shrub_foliage as hf
from py_fofem.datatypes import e_Covergroup, e_Region, e_Season, FuelloadInput, PointDynamic, ConOutput


#Calc_Herb Test
def test_calcherb():
    flinput = FuelloadInput()
    con_out = ConOutput()

    #Test case to trigger Eq 223, covergroup is Pine Flatwoods
    flinput.covergroup = e_Covergroup.PinFlaWoo
    flinput.herb = 0.70
    flinput.litter = 0.80
    hf.calc_herb_con(flinput, con_out)
    assert con_out.herb_per == (((flinput.herb * 0.9944)/flinput.herb)*100)
    
    #Test case to trigger Eq 222, region is SE
    flinput.covergroup = e_Covergroup.ShrubGroup
    flinput.region = e_Region.SouthEast
    flinput.herb = 0.70
    flinput.litter = 0.80
    hf.calc_herb_con(flinput, con_out)
    assert con_out.herb_per == (((-0.059 + (0.004 * flinput.litter) + (0.917 * flinput.herb))/flinput.herb)*100)
    
    #Test case to trigger Eq 221, covergroup is Grass Group and season is Spring
    flinput.covergroup = e_Covergroup.GrassGroup
    flinput.season = e_Season.Spring
    flinput.region = e_Region.NorthEast
    flinput.herb = 0.70
    flinput.litter = 0.80
    hf.calc_herb_con(flinput, con_out)
    assert con_out.herb_per == ((flinput.herb * 0.90)/flinput.herb)*100

    #Test case to trigger Eq 22, no other conditions met
    flinput.covergroup = e_Covergroup.Ponderosa
    flinput.season = e_Season.Fall
    flinput.region = e_Region.NorthEast
    flinput.herb = 0.70
    flinput.litter = 0.80
    hf.calc_herb_con(flinput, con_out)
    assert con_out.herb_per == (flinput.herb/flinput.herb)*100



