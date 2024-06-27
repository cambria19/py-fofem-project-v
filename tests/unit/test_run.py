import csv
import pkg_resources
import py_fofem.herb_shrub_foliage as hf
#import py_fofem.test_cm as CM
import logging
import py_fofem.duff as fd
from py_fofem.datatypes import FuelloadInput, EmissionFactor, GlobalStatic, ConOutput, HSFBDCon, PointDynamic, e_Region, e_Season

def Disp_DHSF(hsfbdcon: HSFBDCon):
    def _Disp(label, value, new_line):
        print(f"{label}:")
        print(f"  Percent: {value:6.2f}")
        if new_line:
            print()

    _Disp("Herbaceous", hsfbdcon.f_HerPer, False)
    _Disp("Shrub", hsfbdcon.f_ShrPer, False)
    _Disp("Foliage", hsfbdcon.f_FolPer, False)
    _Disp("Branch", hsfbdcon.f_BraPer,False)
    _Disp("Duff", hsfbdcon.f_DufPer, False)


def Consumed():
    env_var = PointDynamic()
    flinput = FuelloadInput()
    Con = ConOutput()
    hsfbdcon = HSFBDCon()

    flinput.region = e_Region.InteriorWest
    flinput.season = e_Season.Summer

        
    flinput.herb = 0.3
    flinput.shrub = 0.50
    flinput.crown_foliage = 0
    flinput.duff = 5.0
    flinput.f_Depth = 0.5
    flinput.crown_branch = 0
    flinput.f_Pc_CroBrn = 75
    flinput.litter = 0.9
    env_var.duff_moisture = 40
    LS = 20
    Lh = 30

    #CM.CM_Mngr(flinput, Con, hsfbdcon, LS, Lh, env_var)
    Disp_DHSF(hsfbdcon)
    #print(result)
    #return result

print(Consumed())

