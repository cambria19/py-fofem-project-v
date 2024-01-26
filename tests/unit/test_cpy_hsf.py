from cffi import FFI
import logging
import math
import pytest


import py_fofem.herb_shrub_foliage as hf
from py_fofem.datatypes import e_Covergroup, e_Region, e_Season, FuelloadInput, PointDynamic, SigmaVals, HSFBCon, DuffCon, ConOutput



#make an FFI object
ffi = FFI()

#FFI-style headers - these files describe functions in ffi c-like format.
header_paths = ['tests/ffi_headers/spatial_cffi_structs.cffih', 'tests/ffi_headers/spatial_cffi_funcs.cffih']

for path in header_paths:
    with open(path, 'r') as myfile:
        source = myfile.read()
        ffi.cdef(source)
        
#ffi.cdef("int myfunc(int input, int *output);")
fofem_lib = ffi.dlopen('/Users/newuser/Desktop/WildfireRP/fofem_to_pylocal/fofem_python/tests/cpp_libs/libspatialfofem_debug_c_arm64.dylib')



# #how to create 'c' variables in python
a_CI = ffi.new('d_CI *')
a_DUF = ffi.new('d_DUF *')


def python2consumption_cstruct(env_var:PointDynamic, flinput:FuelloadInput, sigma:SigmaVals):
    #convert python calsses into a_CI structs
    cons_cstruct = ffi.new('d_CI *')
    cons_cstruct.s_ID               =  flinput.s_ID                                     
    cons_cstruct.f_Lit              =  flinput.f_Lit                                              
    cons_cstruct.f_DW1              =  flinput.f_DW1                                                                                                
    cons_cstruct.f_DW10             =  flinput.f_DW10                                                                                   
    cons_cstruct.f_DW100            =  flinput.f_DW100                                                                                                                    
    cons_cstruct.f_Snd_DW6          =  flinput.f_Snd_DW6                                          
    cons_cstruct.f_Snd_DW9          =  flinput.f_Snd_DW9                                        
    cons_cstruct.f_Snd_DW20         =  flinput.f_Snd_DW20               
    cons_cstruct.f_Rot_DW6          =  flinput.f_Rot_DW6                                          
    cons_cstruct.f_Rot_DW9          =  flinput.f_Rot_DW9 
    cons_cstruct.f_Rot_DW20         =  flinput.f_Rot_DW20 
    cons_cstruct.f_CroFol           =  flinput.f_CroFol                                                                                         
    cons_cstruct.f_CroBra           =  flinput.f_CroBra                                                                                                 
    cons_cstruct.f_Pc_CroBrn        =  flinput.f_Pc_CroBrn                                      
    cons_cstruct.f_Herb             =  flinput.f_Herb                                                                                                                                                   
    cons_cstruct.f_Shrub            =  flinput.f_Shrub                                                                 
    cons_cstruct.f_Duff             =  flinput.f_Duff                                               
    cons_cstruct.f_DuffDepth        =  flinput.f_DuffDepth                                
    cons_cstruct.f_HSFCon           =  flinput.f_HSFCon                                     
    cons_cstruct.f_PerDufCon        =  flinput.f_PerDufCon
    cons_cstruct.cr_CoverGroup      = flinput.covergroup.value.encode('ascii')
    cons_cstruct.cr_Region          = flinput.region.value.encode('ascii')
    cons_cstruct.cr_FuelCategory    = flinput.fuelcat.value.encode('ascii')
    cons_cstruct.cr_DufMoiMet       = b'Entire'  

    cons_cstruct.f_SURat_Lit        = sigma.e_SURat_Lit               
    cons_cstruct.f_SURat_DW1        = sigma.e_SURat_DW1   
    cons_cstruct.f_SURat_DW10       = sigma.e_SURat_DW10  
    cons_cstruct.f_SURat_DW100      = sigma.e_SURat_DW100      
    cons_cstruct.f_SURat_DWk_3_6    = sigma.e_SURat_DWk_3_6    
    cons_cstruct.f_SURat_DWk_6_9    = sigma.e_SURat_DWk_6_9     
    cons_cstruct.f_SURat_DWk_9_20   = sigma.e_SURat_DWk_9_20     
    cons_cstruct.f_SURat_DWk_20     = sigma.e_SURat_DWk_20 
         
    cons_cstruct.l_MAX_TIMES        = env_var.l_MAX_TIMES                     
    cons_cstruct.f_INTENSITY        = env_var.f_INTENSITY         
    cons_cstruct.f_IG_TIME          = env_var.f_IG_TIME                                                                                                           
    cons_cstruct.f_WINDSPEED        = env_var.f_WINDSPEED                         
    cons_cstruct.f_DEPTH            = env_var.f_DEPTH                        
    cons_cstruct.f_AMBIENT_TEMP     = env_var.f_AMBIENT_TEMP                                                                                                                              
    cons_cstruct.f_R0               = env_var.f_R0                          
    cons_cstruct.f_DR               = env_var.f_DR                             
    cons_cstruct.f_TIMESTEP         = env_var.f_TIMESTEP 
    cons_cstruct.f_MoistDuff        = env_var.duff_moisture
    
         
    return cons_cstruct

#Calc_Shrub Test
def test_calcshrub():
    flinput = FuelloadInput()
    env_var = PointDynamic()
    hsf_input = HSFBCon()
    duff = DuffCon()
    cons_cstruct = ffi.new('d_CI *')
    af_Con_cfloat = ffi.new('float *')
    af_Post_cfloat = ffi.new('float *')
    af_Percent_cfloat = ffi.new('float *')
    hsf_cstruct = ffi.new('d_CO *')

    test_cases = [ #(cover_group, region, season, f_Shrub, LS)
                  (e_Covergroup.PinFlaWoo, e_Region.InteriorWest, e_Season.Fall, 1.0, .20), 
                  (e_Covergroup.PinFlaWoo, e_Region.SouthEast, e_Season.Summer, .80, .20), 
                  #(e_Covergroup.Pocosin, e_Region.SouthEast, e_Season.Spring, .80, .20), 
                  ]
    for cg, region, season, f_Shrub, LS in test_cases:
        #python2consumption_cstruct(params, duff_input, fl_input)
        flinput.covergroup = cg
        flinput.region = region
        flinput.season = season
        flinput.f_Shrub = f_Shrub
        LS = LS

        cons_cstruct.cr_Season = str(season)[9:].encode('ascii')
        cons_cstruct.f_Shrub = f_Shrub
        cons_cstruct.cr_CoverGroup = str(cg)[13:].encode('ascii')
        cons_cstruct.cr_Region = str(region)[9:].encode('ascii')
      
    #C++
    hf.Calc_Shrub(flinput, duff, env_var, hsf_input, LS)
    fofem_lib.Calc_Shrub(a_CI, af_Con_cfloat, af_Post_cfloat, af_Percent_cfloat)
    assert hsf_input.f_ShrPer == pytest.approx(hsf_cstruct.i_ShrEqu)

print(test_calcshrub())

# #HSF Mngr Test
# def test_HSF_manager():
#     env_var = PointDynamic()
#     duff_input = DuffCon()
#     flinput = FuelloadInput()
#     Con = ConOutput()
#     hsf = HSFBCon()

#     #C++
#     cons_cstruct = ffi.new('d_CI *')
#     hsf_cstruct = ffi.new('d_CO *')

#     test_cases = [ #(cover_group, region, season, f_Shrub, LS, f_Herb, f_Lit, Lh, f_Duff, f_MoistDuff)
#                   (e_Covergroup.PinFlaWoo, e_Region.InteriorWest, e_Season.Fall, 1.0, 1.0, 1.0, 1.0, 0.20, 1.0, 0.80), 
#                   (e_Covergroup.PinFlaWoo, e_Region.SouthEast, e_Season.Summer, .80, 0.20, 0.80, 0.70, 0.20, 0.50, 0.80), 
#                   (e_Covergroup.Pocosin, e_Region.SouthEast, e_Season.Spring, .80, 0.20, 0.80, 0.70, 0.20, 0.50, 0.80), 
#                   ]
#     results = []
#     for cg, region, season, f_Shrub, LS, f_Herb, f_Lit, Lh, f_Duff, f_MoistDuff in test_cases:
#         flinput.covergroup = cg
#         flinput.region = region
#         flinput.season = season
#         flinput.f_Shrub = f_Shrub
#         #LS = LS
#         #Lh = Lh
#         flinput.f_Herb = f_Herb
#         flinput.f_Lit = f_Lit
#         #Lh = Lh
#         flinput.f_Duff = f_Duff
#         env_var.duff_moisture = f_MoistDuff

#         #C++
#         cons_cstruct.cr_CoverGroup = str(cg)[13:].encode('ascii')
#         cons_cstruct.cr_Region = str(region)[9:].encode('ascii')
#         cons_cstruct.cr_Season = str(season)[9:].encode('ascii')
#         cons_cstruct.f_Shrub = f_Shrub
#         cons_cstruct.f_Herb = f_Herb
#         cons_cstruct.f_Lit = f_Lit
#         cons_cstruct.f_Duff = f_Duff
#         cons_cstruct.f_MoistDuff = f_MoistDuff


        

#         hf.HSF_Mngr(flinput, duff_input, Con, hsf, LS, Lh, env_var)
#         #C++
#         fofem_lib.HSF_Mngr(cons_cstruct, hsf_cstruct)

#         assert hsf.f_ShrPer == pytest.approx(hsf_cstruct.f_ShrPer)
#         #print(Con.i_ShrEqu)
#         #results.append(Con.i_ShrEqu)
#     return results



# print(test_HSF_manager())