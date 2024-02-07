import csv
import pkg_resources
import py_fofem.herb_shrub_foliage as hf
import logging
import py_fofem.duff as fd
from py_fofem.datatypes import FuelloadInput, EmissionFactor, GlobalStatic, ConOutput, HSFBDCon, PointDynamic, e_Region, e_Season
##Consume Manager

# FuelloadInput.f_Herb = 0.3
# FuelloadInput.f_Shrub = 0.50
# FuelloadInput.f_CroFol = 0
# FuelloadInput.f_Duff = 5.0
# FuelloadInput.f_Depth = 0.5
# FuelloadInput.f_CroBra = 0
# FuelloadInput.f_Pc_CroBrn = 75

#def CM_Mngr(flinput: FuelloadInput, Con: ConOutput, hsfbdcon: HSFBDCon, env_var: PointDynamic):
#    env_var.dfm = 10
#    hf.HSF_Mngr(flinput, Con, hsfbdcon, env_var)
#    print(hsfbdcon.f_HerCon, hsfbdcon.f_ShrCon, hsfbdcon.f_BraCon, hsfbdcon.f_FolCon, Con.f_DufCon)
#    return 
#      
#    
#
#def test_CM_manager():
#    env_var = PointDynamic()
#    flinput = FuelloadInput()
#    Con = ConOutput()
#    hsfbdcon = HSFBDCon()
#
#    #flinput.covergroup = cg
#    flinput.region = e_Region.InteriorWest
#    flinput.season = e_Season.Summer
#
#    
#    flinput.f_Herb = 0.3
#    flinput.f_Shrub = 0.50
#    flinput.f_CroFol = 0
#    flinput.f_Duff = 5.0
#    flinput.f_Depth = 0.5
#    flinput.f_CroBra = 0
#    flinput.f_Pc_CroBrn = 75
#    flinput.f_Lit = 0.9
#    env_var.duff_moisture = 40
#    LS = 20
#    Lh = 30
#
#    result = CM_Mngr(flinput, Con, hsfbdcon, LS, Lh, env_var)
#    print(result)
#    return result
#
#
#print(test_CM_manager())
#

