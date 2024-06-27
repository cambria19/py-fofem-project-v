import pytest
from cffi import FFI

from py_fofem.datatypes import *
from py_fofem.run_fofem import main, set_env_var, build_fuelbed
from py_fofem.herb_shrub_foliage import HSF_Mngr
from py_fofem.burnup import brn_run
from py_fofem.utils import tpa_to_kisq
from py_fofem.es_calc import FIC



#make an FFI object
ffi = FFI()

#FFI-style headers - these files describe functions in ffi c-like format.
headers_directory = "tests/ffi_headers"
header_paths = [f"{headers_directory}/spatial_cffi_structs.cffih", f"{headers_directory}/spatial_cffi_funcs.cffih"]


for path in header_paths:
    with open(path, 'r') as myfile:
        source = myfile.read()
        ffi.cdef(source)
        
#ffi.cdef("int myfunc(int input, int *output);")
#TODO: make sure that dylib filenames are always correct
#path_dylib_fofem = "tests/fofem/build/libfofem_debug_c.dylib"
path_dylib_fofem = "tests/SpatialFOFEM/build/libspatialfofem_debug_c.dylib"
c_fofem_lib = ffi.dlopen('tests/SpatialFOFEM/build/libspatialfofem_debug_c.dylib')

#test burn_run

fuel_moistures1 = [0.15,  0.12,  0.10,  0.08, 0.1, 0.40] #mois_1kh, mois_100h, mois_10h, mois_1h, mois_lit, mois_duff
fuel_moistures2 = [0.1,  0.1,  0.1,  0.05, 0.05, 0.10]
fuel_moistures3 = [0.4,  0.3,  0.2,  0.1, 0.1, 0.80]


@pytest.mark.parametrize("tamb, u, dufftype, region, fuelcat, covergroup, season", [ (21, 0.5, e_DuffType.DuffHigh, e_Region.InteriorWest, e_FuelCat.Natural, e_Covergroup.SageBrush, e_Season.Summer), #tnext >= tdone, larger component will burn out this timestep
                                                                                    (18, 5, e_DuffType.DuffHigh, e_Region.PacificWest, e_FuelCat.Natural, e_Covergroup.ShrubGroupChaparral, e_Season.Spring), #tnow >= tlit, fuel is ignited j=0
                                                                                    (35, 1, e_DuffType.DuffLow, e_Region.NorthEast, e_FuelCat.Piles, e_Covergroup.SageBrush, e_Season.Summer), #tnow >= tlit, fuel is ignited
                                                                                    (40, 4.5, e_DuffType.DuffLow, e_Region.SouthEast, e_FuelCat.Natural, e_Covergroup.Pocosin, e_Season.Fall), #tnow >= tdone, larger component has burned out
                                                                                    (15, 0, e_DuffType.PeatHigh, e_Region.InteriorWest, e_FuelCat.Natural, e_Covergroup.WhiPinHem, e_Season.Summer), #tnow < dryt, still coming up to drying temp
                                                                                    ]) 
def test_save_consumed_amounts(tamb, u, dufftype, region, fuelcat, covergroup, season):  
    interactions = ComponentInteraction()
    env_var = PointDynamic()
    sim_params = GlobalStatic()
    hsfbdcon = HSFBDCon()
    flinput = FuelloadInput()
    con_out = ConOutput()
    con = Consumption()
    fuel_component = FuelComponent()
    sigma_vals = SigmaVals()
    emi = Emission()
    ef = EmissionFactor()
        
    
    errmess_cchar= ffi.new('char [100]')  
    cons_cstruct = ffi.new('d_CI *')
    conout_cstruct = ffi.new("d_CO *")
    es_cstruct = c_fofem_lib.get_ES_struct()
    # FS_cchar = ffi.new('char[]', cr_FS.encode('ascii'))
    
    # d_FIC_cstruct.cr_FS = cr_FS.encode('ascii')
    # print(d_FIC_cstruct.cr_FS)
    
    #set fuelbed data 
    c_fofem_lib.CI_Init(cons_cstruct)
    cons_cstruct.f_Duff = 5.0           #TPA,  
    cons_cstruct.f_DufDep = 0.5         #TPA,    
    cons_cstruct.f_Lit = 0.9            #TPA,
    cons_cstruct.f_DW1 = 0.2            #TPA,
    cons_cstruct.f_DW10 = 0.8           #TPA,
    cons_cstruct.f_DW100 = 1.0          #TPA,
    cons_cstruct.f_Snd_DW3 = 0.375      #TPA,
    cons_cstruct.f_Snd_DW6 = 0      
    cons_cstruct.f_Snd_DW9 = 0.375
    cons_cstruct.f_Snd_DW20 = 0.375
    cons_cstruct.f_Rot_DW3 = 0.375
    cons_cstruct.f_Rot_DW6 = 0
    cons_cstruct.f_Rot_DW9 = 0.375
    cons_cstruct.f_Rot_DW20 = 0.375
    cons_cstruct.f_Herb = 0
    cons_cstruct.f_Shrub = 0
    cons_cstruct.cr_Region =  str(region)[9:].encode('ascii')
    cons_cstruct.cr_Season =  str(season)[9:].encode('ascii')
    cons_cstruct.cr_FuelCategory =  str(fuelcat)[10:].encode('ascii')
    cons_cstruct.cr_DufMoiMet =  b'Entire'
    cons_cstruct.cr_CoverGroup = str(covergroup)[13:].encode('ascii')
    
    flinput.f_Lit = tpa_to_kisq(cons_cstruct.f_Lit)  # Litter
    # flinput.f_DW1 = tpa_to_kisq(cons_cstruct.f_DW1)   # 1 Hr, 0->1/4 inch
    # flinput.f_DW10 = tpa_to_kisq(cons_cstruct.f_DW10)   # 10 Hr, 1/4 -> 1 inch
    # flinput.f_DW100 = tpa_to_kisq(cons_cstruct.f_DW100)   # 100 Hr, 1 -> 3 inch
    # flinput.f_Snd_DW3_9 = tpa_to_kisq(cons_cstruct.f_Snd_DW3)
    # flinput.f_Snd_DW9_20 = tpa_to_kisq(cons_cstruct.f_Snd_DW6 + cons_cstruct.f_Snd_DW9)
    # flinput.f_Snd_DW20 = tpa_to_kisq(cons_cstruct.f_Snd_DW20)
    # flinput.f_Rot_DW3_9 = tpa_to_kisq(cons_cstruct.f_Rot_DW3)
    # flinput.f_Rot_DW9_20 = tpa_to_kisq(cons_cstruct.f_Rot_DW6 + cons_cstruct.f_Rot_DW9)
    # flinput.f_Rot_DW20 = tpa_to_kisq(cons_cstruct.f_Rot_DW20)
    flinput.f_Duff = tpa_to_kisq(cons_cstruct.f_Duff)  # Duff Load
    flinput.f_DuffDepth = cons_cstruct.f_DufDep  # Depth
    flinput.region = region  # region
    flinput.season = season  # season
    flinput.fuelcat = fuelcat
    flinput.covergroup = covergroup  # covergroup
    cons_cstruct.cr_DuffType = str(dufftype)[11:].encode('ascii')
    
    #set environmental variables
    cons_cstruct.f_MoistDW10 = 10
    cons_cstruct.f_MoistDW1000 = 15
    cons_cstruct.f_MoistDuff = 40
    cons_cstruct.cr_LoadFN =  b""
    cons_cstruct.cr_EmiFN =  b""
    cons_cstruct.cr_FirIntFil =  b""
    cons_cstruct.cr_BatchEqu =  b"No"

    fuel_moistures = [0.15000000596046448,  0.12000000476837158,  0.10000000149011612,  0.079999998211860657, 0.1, 0.40] #(1k, 100, 10, 1, lit, duff)
    set_env_var(env_var, fuel_moistures, tamb, u, 0)
    
    cons_cstruct.l_MAX_TIMES =        3000 
    cons_cstruct.f_INTENSITY =        env_var.fi
    cons_cstruct.f_IG_TIME =          60.00
    cons_cstruct.f_WINDSPEED =        u
    cons_cstruct.f_DEPTH =            env_var.d
    cons_cstruct.f_AMBIENT_TEMP =     tamb
    cons_cstruct.f_R0 =               env_var.r0
    cons_cstruct.f_DR =               env_var.dr
    cons_cstruct.f_TIMESTEP =         15
    cons_cstruct.f_CriInt =           15.0
    
    all_fuels = build_fuelbed(flinput, fuel_moistures, sigma_vals, sim_params)
    fic = FIC(all_fuels)
    HSF_Mngr(flinput, con_out, hsfbdcon, env_var)
    brn_run(all_fuels, 15, hsfbdcon, flinput, con_out, con, env_var, interactions, sim_params, dufftype, emi, ef, fic)
    
    c_fofem_lib.do_BRN_Init()
    c_fofem_lib.do_BCM_SetInputs(cons_cstruct, conout_cstruct)
    c_fofem_lib.do_CM_Mngr(cons_cstruct, conout_cstruct, errmess_cchar)
    
    
    # assert con.d_cn_1kSmoPerCent == es_cstruct.d_cn_1kSmoPerCent

    # assert con.d_cn_100HrSmoPerCent == es_cstruct.d_cn_100HrSmoPerCent


    # assert con.d_cn_10HrSmoPerCent== es_cstruct.d_cn_10HrSmoPerCent     

    # assert con.d_cn_1HrSmoPerCent == es_cstruct.d_cn_1HrSmoPerCent

    assert con.d_cn_LitSmoPerCent == es_cstruct.d_cn_LitSmoPerCent    
        




                
        

    

          