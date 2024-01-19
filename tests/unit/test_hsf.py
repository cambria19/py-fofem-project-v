from cffi import FFI
import logging
import math
import pytest


import py_fofem.herb_shrub_foliage as hf
import py_fofem.duff as duff
from py_fofem.datatypes import e_Covergroup, e_Region, e_Season, FuelloadInput, PointDynamic, HSFBCon, DuffCon, ConOutput



# #make an FFI object
# ffi = FFI()

# #FFI-style headers - these files describe functions in ffi c-like format.
# header_paths = ['tests/cpp_libs/cffi_structs.cffih', 'tests/cpp_libs/cffi_func.cffih']

# for path in header_paths:
#     with open(path, 'r') as myfile:
#         source = myfile.read()
#         ffi.cdef(source)
        
# #ffi.cdef("int myfunc(int input, int *output);")
# fofem_lib = ffi.dlopen('tests/cpp_libs/libfofem_debug_c_arm64.dylib')



# # #how to create 'c' variables in python
# a_CI = ffi.new('d_CI *')
# a_DUF = ffi.new('d_DUF *')


# def python2consumption_cstruct(env_var: PointDynamic, flinput:FuelloadInput, sigma:SigmaVals):
#     #convert python calsses into a_CI structs
#     cons_cstruct = ffi.new('d_CI *')
#     cons_cstruct.s_ID               =  flinput.s_ID                                     
#     cons_cstruct.f_Lit              =  flinput.f_Lit                                              
#     cons_cstruct.f_DW1              =  flinput.f_DW1                                                                                                
#     cons_cstruct.f_DW10             =  flinput.f_DW10                                                                                   
#     cons_cstruct.f_DW100            =  flinput.f_DW100                                                                                                                    
#     cons_cstruct.f_Snd_DW6          =  flinput.f_Snd_DW6                                          
#     cons_cstruct.f_Snd_DW9          =  flinput.f_Snd_DW9                                        
#     cons_cstruct.f_Snd_DW20         =  flinput.f_Snd_DW20               
#     cons_cstruct.f_Rot_DW6          =  flinput.f_Rot_DW6                                          
#     cons_cstruct.f_Rot_DW9          =  flinput.f_Rot_DW9 
#     cons_cstruct.f_Rot_DW20         =  flinput.f_Rot_DW20 
#     cons_cstruct.f_CroFol           =  flinput.f_CroFol                                                                                         
#     cons_cstruct.f_CroBra           =  flinput.f_CroBra                                                                                                 
#     cons_cstruct.f_Pc_CroBrn        =  flinput.f_Pc_CroBrn                                      
#     cons_cstruct.f_Herb             =  flinput.f_Herb                                                                                                                                                   
#     cons_cstruct.f_Shrub            =  flinput.f_Shrub                                                                 
#     cons_cstruct.f_Duff             =  flinput.f_Duff                                               
#     cons_cstruct.f_DuffDepth        =  flinput.f_DuffDepth                                
#     cons_cstruct.f_HSFCon           =  flinput.f_HSFCon                                     
#     cons_cstruct.f_PerDufCon        =  flinput.f_PerDufCon
#     cons_cstruct.cr_CoverGroup      = flinput.covergroup.value.encode('ascii')
#     cons_cstruct.cr_Region          = flinput.region.value.encode('ascii')
#     cons_cstruct.cr_FuelCategory    = flinput.fuelcat.value.encode('ascii')
#     cons_cstruct.cr_DufMoiMet       = b'Entire'  

#     cons_cstruct.f_SURat_Lit        = sigma.e_SURat_Lit              
#     cons_cstruct.f_SURat_DW1        = sigma.e_SURat_DW1   
#     cons_cstruct.f_SURat_DW10       = sigma.e_SURat_DW10  
#     cons_cstruct.f_SURat_DW100      = sigma.e_SURat_DW100      
#     cons_cstruct.f_SURat_DWk_3_6    = sigma.e_SURat_DWk_3_6    
#     cons_cstruct.f_SURat_DWk_6_9    = sigma.e_SURat_DWk_6_9     
#     cons_cstruct.f_SURat_DWk_9_20   = sigma.e_SURat_DWk_9_20     
#     cons_cstruct.f_SURat_DWk_20     = sigma.e_SURat_DWk_20 
         
#     cons_cstruct.l_MAX_TIMES        = env_var.l_MAX_TIMES                     
#     cons_cstruct.f_INTENSITY        = env_var.f_INTENSITY         
#     cons_cstruct.f_IG_TIME          = env_var.f_IG_TIME                                                                                                           
#     cons_cstruct.f_WINDSPEED        = env_var.f_WINDSPEED                         
#     cons_cstruct.f_DEPTH            = env_var.f_DEPTH                        
#     cons_cstruct.f_AMBIENT_TEMP     = env_var.f_AMBIENT_TEMP                                                                                                                              
#     cons_cstruct.f_R0               = env_var.f_R0                          
#     cons_cstruct.f_DR               = env_var.f_DR                             
#     cons_cstruct.f_TIMESTEP         = env_var.f_TIMESTEP 
#     cons_cstruct.f_MoistDuff        = env_var.f_DFM
    
         
#     return cons_cstruct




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