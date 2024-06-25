from cffi import FFI
import pytest
import logging

import py_fofem.duff as fd
from py_fofem.utils import kgsq_to_tpa
from py_fofem.datatypes import PointDynamic, FuelloadInput, e_Covergroup, e_Region, e_FuelCat, ConOutput


#make an FFI object
ffi = FFI()

#FFI-style headers - these files describe functions in ffi c-like format.
header_paths = ['tests/ffi_headers/spatial_cffi_structs.cffih', 'tests/ffi_headers/spatial_cffi_funcs.cffih']

for path in header_paths:
    with open(path, 'r') as myfile:
        source = myfile.read()
        ffi.cdef(source)
        
#ffi.cdef("int myfunc(int input, int *output);")
fofem_lib = ffi.dlopen('tests/SpatialFOFEM/build/libspatialfofem_debug_c.dylib')

#how to create 'c' variables in python
a_CI = ffi.new('d_CI *')
a_DUF = ffi.new('d_DUF *')

a_CI.f_DW1000 = 10.8


fofem_lib.Equ_2_Per(a_CI, a_DUF)

print(a_CI.f_DW1000)

'''
#TODO create function that converts python classes into a_CI objects
def python2consumption_cstruct(env_var:PointDynamic, fl_input:FuelloadInput, sigma:SigmaVals):
    #convert python calsses into a_CI structs
    cons_cstruct = ffi.new('d_CI *')
    cons_cstruct.s_ID               =  fl_input.s_ID                                     
    cons_cstruct.f_Lit              =  fl_input.f_Lit                                              
    cons_cstruct.f_DW1              =  fl_input.f_DW1                                                                                                
    cons_cstruct.f_DW10             =  fl_input.f_DW10                                                                                   
    cons_cstruct.f_DW100            =  fl_input.f_DW100                                                                                                                    
    cons_cstruct.f_Snd_DW6          =  fl_input.f_Snd_DW6                                          
    cons_cstruct.f_Snd_DW9          =  fl_input.f_Snd_DW9                                        
    cons_cstruct.f_Snd_DW20         =  fl_input.f_Snd_DW20               
    cons_cstruct.f_Rot_DW6          =  fl_input.f_Rot_DW6                                          
    cons_cstruct.f_Rot_DW9          =  fl_input.f_Rot_DW9 
    cons_cstruct.f_Rot_DW20         =  fl_input.f_Rot_DW20 
    cons_cstruct.f_CroFol           =  fl_input.f_CroFol                                                                                         
    cons_cstruct.f_CroBra           =  fl_input.f_CroBra                                                                                                 
    cons_cstruct.f_Pc_CroBrn        =  fl_input.f_Pc_CroBrn                                      
    cons_cstruct.f_Herb             =  fl_input.f_Herb                                                                                                                                                   
    cons_cstruct.f_Shrub            =  fl_input.f_Shrub                                                                 
    cons_cstruct.f_Duff             =  fl_input.f_Duff                                               
    cons_cstruct.f_DuffDepth        =  fl_input.f_DuffDepth                                
    cons_cstruct.f_HSFCon           =  fl_input.f_HSFCon                                     
    cons_cstruct.f_PerDufCon        =  fl_input.f_PerDufCon
    cons_cstruct.cr_CoverGroup      = fl_input.covergroup.value.encode('ascii')
    cons_cstruct.cr_Region          = fl_input.region.value.encode('ascii')
    cons_cstruct.cr_FuelCategory    = fl_input.fuelcat.value.encode('ascii')
    cons_cstruct.cr_DufMoiMet       = b'Entire'  

    cons_cstruct.f_SURat_Lit        = sigma.e_SURat_Lit               
    cons_cstruct.f_SURat_DW1        = sigma.e_SURat_DW1   
    cons_cstruct.f_SURat_DW10       = sigma.e_SURat_DW10  
    cons_cstruct.f_SURat_DW100      = sigma.e_SURat_DW100      
    cons_cstruct.f_SURat_DWk_3_6    = sigma.e_SURat_DWk_3_6    
    cons_cstruct.f_SURat_DWk_6_9    = sigma.e_SURat_DWk_6_9     
    cons_cstruct.f_SURat_DWk_9_20   = sigma.e_SURat_DWk_9_20     
    cons_cstruct.f_SURat_DWk_20     = sigma.e_SURat_DWk_20 
         
    cons_cstruct.l_MAX_TIMES        = params.l_MAX_TIMES                     
    cons_cstruct.f_INTENSITY        = params.f_INTENSITY         
    cons_cstruct.f_IG_TIME          = params.f_IG_TIME                                                                                                           
    cons_cstruct.f_WINDSPEED        = params.f_WINDSPEED                         
    cons_cstruct.f_DEPTH            = params.f_DEPTH                        
    cons_cstruct.f_AMBIENT_TEMP     = params.f_AMBIENT_TEMP                                                                                                                              
    cons_cstruct.f_R0               = params.f_R0                          
    cons_cstruct.f_DR               = params.f_DR                             
    cons_cstruct.f_TIMESTEP         = params.f_TIMESTEP 
    cons_cstruct.f_MoistDuff        = env_var.duff_moisture
    
         
    return cons_cstruct
'''

        
       
    
#test that duff manager runs  
def test_duff_manager():
    env_var = PointDynamic()
    con_out = ConOutput
    fl_input = FuelloadInput()
    fd.duff_manager(con_out, fl_input, env_var)
    
#test duff equation 15 

@pytest.mark.parametrize("duff_moisture, duff_depth, covergroup", [
                  (0.10, 0, e_Covergroup.CGNone),
                  (0.1972, 40, e_Covergroup.CGNone),
                  (0.50, 10, e_Covergroup.PinFlaWoo),
                  ]) 

def test_duffeq15(duff_moisture, duff_depth, covergroup):
    #TODO not catching pine case
    env_var = PointDynamic()
    con_out = ConOutput
    fl_input = FuelloadInput()
    cons_cstruct = ffi.new('d_CI *')
    duff_cstruct = ffi.new('d_DUF *')
    cr_pine = ffi.new('const char *')

    logging.debug("eq15 case run")

    env_var.fmois_duff = duff_moisture
    fl_input.duffdepth = duff_depth
    fl_input.covergroup = covergroup 
    cons_cstruct.f_MoistDuff = duff_moisture*100
    cons_cstruct.f_DufDep = duff_depth
    cons_cstruct.cr_CoverGroup = str(covergroup)[13:].encode('ascii')
    #cr_pine = b'JACK'
    logging.debug("moist duff = " + str(cons_cstruct.f_MoistDuff))
    logging.debug(cons_cstruct.f_DufDep)
    logging.debug(cons_cstruct.cr_CoverGroup)
    
    fd.duff_eq15(con_out, fl_input, env_var)
    fofem_lib.Equ_15_RedPer(cons_cstruct, duff_cstruct, cr_pine)
    
    assert con_out.duff_per == pytest.approx(duff_cstruct.f_Per)
    
  
#test duff equation 16

@pytest.mark.parametrize("test_lit, test_duff, test_dfm", [ 
                 (10, 10, 1.972), 
                 (10, 0, 0.10), 
                 (0.08, 207, 0.10), 
                 (0.08, 207, 1.972)
])
def test_duffeq16(test_lit, test_duff, test_dfm):
    env_var = PointDynamic()
    con_out = ConOutput
    fl_input = FuelloadInput()
    cons_cstruct = ffi.new('d_CI *')
    duff_cstruct = ffi.new('d_DUF *')
    
    fl_input.litter = test_lit
    fl_input.duff = test_duff
    env_var.fmois_duff = test_dfm 

    cons_cstruct.f_MoistDuff = test_dfm*100
    cons_cstruct.f_Lit = kgsq_to_tpa(test_lit)
    cons_cstruct.f_Duff = kgsq_to_tpa(test_duff)

    fd.duff_eq16(con_out, fl_input, env_var)
    fofem_lib.Equ_16_Per (cons_cstruct, duff_cstruct)
    
    assert con_out.duff_per == pytest.approx(duff_cstruct.f_Per)



#test duff equation 2
@pytest.mark.parametrize("test_dfm", [0.100, 1.972, 0.500] )
def test_duffeq2(test_dfm):
    env_var = PointDynamic()
    con_out = ConOutput
    cons_cstruct = ffi.new('d_CI *')
    duff_cstruct = ffi.new('d_DUF *')
    
    
    env_var.fmois_duff = test_dfm
    cons_cstruct.f_MoistDuff = test_dfm*100
    
    fd.duff_eq2(con_out, env_var)
    fofem_lib.Equ_2_Per(cons_cstruct, duff_cstruct)
    assert con_out.duff_per == pytest.approx(duff_cstruct.f_Per)
 
#test eq 20
   
#0 case, f_DFM min = 10, f_Depth min = 0, f_Duff = 0, assert 0
#1 layer, f_DFM min = 9, f_Depth min = 3, f_Duff = 10, assert 100
#first mc_layer case, f_DFM min = 10, f_Depth = 3, f_Duff = 16, assert ((((16/(3*10))*40 )) * (1-(1*0.00167)))/16)*100
#second mc_layer case, f_DFM = 29, f_Depth = 8, f_Duff = 100, assert
#third mc_layer case, f_DFM = 100, f_Depth = 40, f_Duff = 8, assert
#fourth mc_layer case, f_DFM = 150, f_Depth = 12.8, f_Duff = 8, assert
#fifth mc_layer case, f_DFM max = 179.2, f_Depth = 20, f_Duff = 8, assert 0   

@pytest.mark.parametrize("dfm, duff_depth, duff_load", [
    #(10, 0, 0), C gives nan +- ?, python gives 0
    (1.70, 3, 8),
    (0.9, 3, 10),
    (0.10, 3, 10),
    (0.30, 3, 10),
    (1.40, 3, 24.5)
    
])

def test_duffeq20(dfm, duff_depth, duff_load):
    env_var = PointDynamic()
    con_out = ConOutput
    fl_input = FuelloadInput()
    
    cons_cstruct = ffi.new('d_CI *')
    duff_cstruct = ffi.new('d_DUF *')
    
    env_var.fmois_duff = dfm
    fl_input.duffdepth = duff_depth
    fl_input.duff = duff_load

    cons_cstruct.f_MoistDuff = dfm*100
    cons_cstruct.f_DufDep = duff_depth
    cons_cstruct.f_Duff = duff_load
    
    py_out = fd.duff_eq20(con_out, fl_input, env_var)
    c_out = fofem_lib.Equ_20_PerRed_Pocosin (cons_cstruct, duff_cstruct)
    assert con_out.duff_per == pytest.approx(duff_cstruct.f_Per)
    
    #test coastal plain (CP) reduction
@pytest.mark.parametrize("duff_depth, lit", [
    (0.3, 0.8),
    (0.4,1.2)
])

def test_Equ_CP_Red(duff_depth, lit):
    fl_input = FuelloadInput()
    con_out = ConOutput
    
    cons_cstruct = ffi.new('d_CI *')
    duff_cstruct = ffi.new('d_DUF *')

    fl_input.duffdepth = duff_depth
    fl_input.litter = lit

    cons_cstruct.f_DufDep = duff_depth
    cons_cstruct.f_Lit = kgsq_to_tpa(lit)

    py_out = fd.duff_eq30red(fl_input, con_out)
    c_out = fofem_lib.Equ_CP_Red (cons_cstruct, duff_cstruct)
    assert con_out.duff_red == pytest.approx(duff_cstruct.f_Red)

#test coastal plain (CP) percent reduction
@pytest.mark.parametrize("duff_depth, lit, litmoi, test_duff", [
    (0.3, 0.8,0.75, 2),
    (0.4,1.2,0.60, 0.75)
])

def test_Equ_CP_Per(duff_depth, lit, litmoi, test_duff):
    fl_input = FuelloadInput()
    con_out = ConOutput()
    env_var = PointDynamic()
    
    cons_cstruct = ffi.new('d_CI *')
    duff_cstruct = ffi.new('d_DUF *')

    fl_input.duffdepth = duff_depth
    fl_input.duff = test_duff
    fl_input.litter = lit
    env_var.fmois_lit = litmoi

    cons_cstruct.f_DufDep = duff_depth
    cons_cstruct.f_Duff = kgsq_to_tpa(test_duff)
    cons_cstruct.f_Lit = kgsq_to_tpa(lit)
    cons_cstruct.f_LitMoi = litmoi

    py_out = fd.duff_eq30per(fl_input, con_out, env_var)
    c_out = fofem_lib.Equ_CP_Per (cons_cstruct, duff_cstruct)
    assert con_out.duff_per == pytest.approx(duff_cstruct.f_Per)

#test duff manager
@pytest.mark.parametrize("cg, region, fuelcat, duff_load, dfm, duff_depth, test_lit, lit_moi", [
    (e_Covergroup.CGNone, e_Region.PacificWest, e_FuelCat.Piles, 40, 0.50, 3, 1.2, 1.4), #pile case
    (e_Covergroup.ShrubGroupChaparral, e_Region.PacificWest, e_FuelCat.Natural, 40, 0.50, 4, 2.2, 1.2), #chapparal case
    (e_Covergroup.CGNone, e_Region.PacificWest, e_FuelCat.Natural, 0, 0.10, 0, 1.2, 0.80), #0 duff case,
    (e_Covergroup.WhiPinHem, e_Region.PacificWest, e_FuelCat.Slash, 10, 0.10, 10, 1.2, 2.1), #slash
    (e_Covergroup.RedJacPin, e_Region.NorthEast, e_FuelCat.Natural, 20, 0.15, 4, 0.80, 1.1), # northeast red jack pine
    (e_Covergroup.BalBRWSpr, e_Region.NorthEast, e_FuelCat.Natural, 40, 0.50, 4, 1.2, 0.90), #northeast balsom, black, red, white spruce
    (e_Covergroup.WhiPinHem, e_Region.NorthEast, e_FuelCat.Natural, 40, 1.97, 4, 0.80, 1.2), #northeast white pine hemlock
    (e_Covergroup.Pocosin, e_Region.SouthEast, e_FuelCat.Natural, 80, 0.20, 20, 1.1, 0.70), #southeast pocosin
    (e_Covergroup.PinFlaWoo, e_Region.SouthEast, e_FuelCat.Natural, 50, 1.90, 5, 0.80, 1.2), #southeast other
    (e_Covergroup.Ponderosa, e_Region.PacificWest, e_FuelCat.Natural, 5, 0.20, 5, .75, 1.0), #pacific west, ponderosa, low dfm
    (e_Covergroup.GrassGroup, e_Region.InteriorWest, e_FuelCat.Natural, 2, 1.972, 1, 0.90, 1.1), #interior west, grass, high dfm
    (e_Covergroup.SageBrush, e_Region.PacificWest, e_FuelCat.Natural, 10, 0.20, 1, 0.80, 1.2), #pacificwest, sage, low dfm
    (e_Covergroup.ShrubGroup, e_Region.InteriorWest, e_FuelCat.Natural, 20, 1.972, 1, 1.1, 1.4), #interior west, shrub, high dfm
    (e_Covergroup.CoastPlain, e_Region.SouthEast, e_FuelCat.Natural, 80, 0.20, 20, 1.2, 2.1), #southeast coastal plain
    (e_Covergroup.CoastPlain, e_Region.SouthEast, e_FuelCat.Natural, 1.2, 20, 2.142, 1.2, 2.1), #southeast coastal plain
    (e_Covergroup.CoastPlain, e_Region.SouthEast, e_FuelCat.Natural, .2, 0.20, 2.142, .2, .3) #southeast coastal plain
    ]) 

        
def test_duff_manager(cg, region, fuelcat, duff_load, dfm, duff_depth, test_lit, lit_moi):
    env_var = PointDynamic()
    con_out = ConOutput
    fl_input = FuelloadInput()
    cons_cstruct = ffi.new('d_CI *')
    duff_cstruct = ffi.new('d_DUF *')
    
    fl_input.covergroup = cg
    fl_input.region = region
    fl_input.fuelcat = fuelcat
    fl_input.duff = duff_load
    fl_input.duffdepth = duff_depth
    env_var.fmois_lit = lit_moi
    fl_input.litter = test_lit
    env_var.fmois_duff = dfm
    
    cons_cstruct.cr_CoverGroup = str(cg)[13:].encode('ascii')
    cons_cstruct.cr_Region = str(region)[9:].encode('ascii')
    cons_cstruct.cr_FuelCategory = str(fuelcat)[10:].encode('ascii')
    cons_cstruct.f_Duff = kgsq_to_tpa(duff_load)
    cons_cstruct.f_DufDep = duff_depth
    cons_cstruct.f_MoistDuff = dfm*100
    cons_cstruct.f_Lit = kgsq_to_tpa(test_lit)
    cons_cstruct.f_LitMoi = lit_moi
    cons_cstruct.cr_DufMoiMet = b'Entire'
    
    logging.debug("fuel cat original = " + str(fuelcat))
    logging.debug("fuel cat = " + str(str(fuelcat)[10:].encode('ascii')))
    
    fd.duff_manager(con_out, fl_input, env_var)
    fofem_lib.DUF_Mngr(cons_cstruct, duff_cstruct)
    
    assert con_out.duff_eq == duff_cstruct.i_PerEqu
    print(con_out.duff_eq)
    assert con_out.duff_per == pytest.approx(duff_cstruct.f_Per)

    