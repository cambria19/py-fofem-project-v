import csv
import pkg_resources
import py_fofem.herb_shrub_foliage as hf
import py_fofem.test_cm as CM
import logging
import py_fofem.duff as fd
from py_fofem.datatypes import FuelloadInput, EmissionFactor, DuffCon, GlobalStatic, ConOutput, HSFBCon, PointDynamic, e_Region, e_Season

def Disp_DHSF(hsf: HSFBCon, duff: DuffCon):
    def _Disp(label, value, new_line):
        print(f"{label}:")
        print(f"  Percent: {value:6.2f}")
        if new_line:
            print()

    _Disp("Herbaceous", hsf.f_HerPer, False)
    _Disp("Shrub", hsf.f_ShrPer, False)
    _Disp("Foliage", hsf.f_FolPer, False)
    _Disp("Branch", hsf.f_BraPer,False)
    _Disp("Duff", duff.f_Per, False)


def Consumed():
    env_var = PointDynamic()
    duff = DuffCon()
    flinput = FuelloadInput()
    Con = ConOutput()
    hsf = HSFBCon()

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

    CM.CM_Mngr(flinput, duff, Con, hsf, LS, Lh, env_var)
    Disp_DHSF(hsf, duff)
    #print(result)
    #return result

print(Consumed())

