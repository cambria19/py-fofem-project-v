import csv
import pkg_resources
import py_fofem.herb_shrub_foliage as hf
import logging
import py_fofem.duff as fd
from py_fofem.datatypes import FuelloadInput, EmissionFactor, DuffCon, GlobalStatic, ConOutput, HSFBCon, PointDynamic, e_Region, e_Season
##Consume Manager

# FuelloadInput.f_Herb = 0.3
# FuelloadInput.f_Shrub = 0.50
# FuelloadInput.f_CroFol = 0
# FuelloadInput.f_Duff = 5.0
# FuelloadInput.f_Depth = 0.5
# FuelloadInput.f_CroBra = 0
# FuelloadInput.f_Pc_CroBrn = 75

def CM_Mngr(flinput: FuelloadInput, duff: DuffCon, Con: ConOutput, hsf: HSFBCon, LS, Lh , env_var: PointDynamic):
   hf.HSF_Mngr(flinput, duff, Con, hsf, LS, Lh, env_var)
   return Con.i_HerEqu
      
    

def test_CM_manager():
    env_var = PointDynamic()
    duff_input = DuffCon()
    flinput = FuelloadInput()
    Con = ConOutput()
    hsf = HSFBCon()

    #flinput.covergroup = cg
    flinput.region = e_Region.InteriorWest
    flinput.season = e_Season.Summer

    
    flinput.f_Herb = 0.3
    flinput.f_Shrub = 0.50
    flinput.f_CroFol = 0
    flinput.f_Duff = 5.0
    flinput.f_Depth = 0.5
    flinput.f_CroBra = 0
    flinput.f_Pc_CroBrn = 75
    flinput.f_Lit = 0.9
    env_var.duff_moisture = 40
    LS = 20
    Lh = 30

    result = CM_Mngr(flinput, duff_input, Con, hsf, LS, Lh, env_var)
    print(result)
    return result


print(test_CM_manager())


