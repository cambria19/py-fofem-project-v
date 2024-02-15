from cffi import FFI
import logging
logging.basicConfig(level=logging.DEBUG)

from py_fofem.datatypes import *
import py_fofem.es_calc as fe
import py_fofem.glob_vars as glob
import py_fofem.burnup as fb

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
c_fofem_lib = ffi.dlopen('tests/SpatialFOFEM/build/libspatialfofem_debug_c.dylib')

sigmavals = SigmaVals()

sim_params = GlobalStatic()
fuel_pair = FuelPair(FuelComponent())
fuelbed_def = [
    #(wdry, dendry, fmois, sigma,)
    (10.0, 513, 10, sigmavals.e_SURat_Lit),
    (40.5, 513, 20, sigmavals.e_SURat_DWk_3_6),
    (35.1, 224, 20, sigmavals.e_SURat_DWk_3_6), 
    (15.8, 513, 100, sigmavals.e_SURat_DW1), 
    (0, 513, 150, sigmavals.e_SURat_DW1),
    (100, 513, 14.4, sigmavals.e_SURat_DWk_9_20)]

fuelcomponents = []

input("press enter to continue")

c_index = 0
wdry_cdouble = ffi.new('double [20]')
sigma_cdouble= ffi.new('double [20]')
moisture_cdouble= ffi.new('double [20]')
dendry_cdouble= ffi.new('double [20]')
    
    
for (wdry, dendry, fuelmoisture, sigma) in fuelbed_def: #make a list of instances of the FuelComponent stuct for each fuel component
  
    wdry_cdouble[c_index] = wdry
    sigma_cdouble[c_index] = sigma
    moisture_cdouble[c_index] = fuelmoisture
    dendry_cdouble[c_index] = dendry
    c_index = c_index + 1

    
c_fofem_lib.set_wdry(wdry_cdouble)    
c_fofem_lib.set_sigma(sigma_cdouble)
c_fofem_lib.set_fmois(moisture_cdouble)
c_fofem_lib.set_dendry(dendry_cdouble)
c_fofem_lib.set_number(c_index)
    
c_fofem_lib.do_Sorter()
c_fofem_lib.do_OverLaps()


    
    
   



'''
sigma_vals = SigmaVals()
fic_cases = [#(d_SURat, d_dendry, term, test, wnoduff, cr_FS),
             #(-1                         , 0,                           0, 0, 0, ""),
             #(sigma_vals.e_SURat_Lit     , 0,                           0, 0, 0, ""),
             #(sigma_vals.e_SURat_DW1     , 300,                         1, 5, 2, "F"),
             (sigma_vals.e_SURat_DW10    , 301.5,                       -0.1, -2, 4.5, "F"),
             (sigma_vals.e_SURat_DW100   , 455,                         0.2, 0.1, 10, "S"),
             #(sigma_vals.e_SURat_DWk_3_6 , e_Snd_dendry,   0, 0, 0,  ""),
             #(sigma_vals.e_SURat_DWk_6_9 , e_Snd_dendry,   1, 2, 3,  "F"),
             #(sigma_vals.e_SURat_DWk_9_20, e_Snd_dendry,   2, 5, 6,  "S"),
             #(sigma_vals.e_SURat_DWk_20  , e_Snd_dendry,   1, 100, 40,  "F"),
             #(sigma_vals.e_SURat_DWk_3_6 , e_Rot_dendry,   2, 0.5, 20,  "S"),
             #(sigma_vals.e_SURat_DWk_6_9 , e_Rot_dendry,   3, 0.1, 0.5,  "S"),
             #(sigma_vals.e_SURat_DWk_9_20, e_Rot_dendry,   4, -2, -1,  "S"),
             #(sigma_vals.e_SURat_DWk_20  , e_Rot_dendry,   6, 3.2, 100,  "S"),
             ]
input("Press enter to continue")

for d_SURat, d_dendry, term, test, wnoduff, cr_FS in fic_cases:
        cr_FS_cbyte = (cr_FS).encode('ascii')
        
        c_fofem_lib.FIC_Put(d_SURat, d_dendry, term, test, wnoduff, cr_FS_cbyte)
        c_fofem_lib.FIC_1kSmoPercent()
        c_fofem_lib.FIC_SmoPercent(d_SURat)
        c_fofem_lib.FIC_Percent()
        


test_cases = [#(dia, tf, ts, cond),
                #(0, 0, 0, 0), #0 case
                (10, 50, 25, 5 ), #Reasonable values
                (5e-9, 50, 25, 5),  #dia < b
                (20, 60, 35, 6) #High values
                ]
test_du = [(10, 25)]


input("Press enter to continue")

for u, d in test_du:
    for dia, tf, ts, cond in test_cases:

        hfm_cdouble = ffi.new('double *')
        hbar_cdouble = ffi.new('double *')
        en_cdouble = ffi.new('double *')

        c_fofem_lib.HeatExchange(dia, tf, ts, hfm_cdouble, hbar_cdouble, cond, en_cdouble)
        
 
test_cases = [(e_Covergroup.PinFlaWoo, e_Region.InteriorWest, e_Season.Fall, 1.0), 
              (e_Covergroup.PinFlaWoo, e_Region.SouthEast, e_Season.Summer, .80), 
              (e_Covergroup.Pocosin, e_Region.SouthEast, e_Season.Spring, 0.8), 
              ]
input("Press enter to continue")

cons_cstruct = ffi.new('d_CI *')
af_Con_cfloat = ffi.new('float *')
af_Post_cfloat = ffi.new('float *')
af_Percent_cfloat = ffi.new('float *')

for cg, region, season, f_Shrub in test_cases:
    cons_cstruct.cr_Season = ('e_' + str(season)[9:]).encode('ascii')
    cons_cstruct.f_Shrub = f_Shrub
    cons_cstruct.cr_CoverGroup = ('e_' + str(cg)[13:]).encode('ascii')
    cons_cstruct.cr_Region = ('e_' + str(region)[9:]).encode('ascii')
    c_fofem_lib.Calc_Shrub(cons_cstruct, af_Con_cfloat, af_Post_cfloat, af_Percent_cfloat)
'''       
##test hsf manager with c
#test_cases = [#(cover_group, region, season, f_Shrub, f_Herb, f_Lit, f_Duff, f_DuffDepth, duff_moisture), 
#               (e_Covergroup.PinFlaWoo, e_Region.InteriorWest, e_Season.Fall, e_FuelCat.Piles, 1.0, 1.0, 1.0, 1.0, 4, 10), 
#               (e_Covergroup.PinFlaWoo, e_Region.SouthEast, e_Season.Summer, e_FuelCat.Slash, .80, 0.80, 0.70, 0.50, 0.5, 172), 
#               (e_Covergroup.Pocosin, e_Region.SouthEast, e_Season.Spring, e_FuelCat.Piles, .80, 0.80, 0.70, 0.50, 10, 50), 
#               ]
#input("Press enter to continue")
#
#
#cons_input_cstruct = ffi.new('d_CI *')
#cons_output_cstruct = ffi.new('d_CO *')
#errmes_cchar = ffi.new('char *')
#
#for cover_group, region, season, fuelcat, f_Shrub, f_Herb, f_Lit, f_Duff, f_DuffDepth, duff_moisture in test_cases:
#    cons_input_cstruct.cr_CoverGroup = str(cover_group)[13:].encode('ascii')
#    cons_input_cstruct.cr_Region = str(region)[9:].encode('ascii')
#    cons_input_cstruct.cr_Season = str(season)[9:].encode('ascii')
#    cons_input_cstruct.cr_FuelCategory = str(fuelcat)[10:].encode('ascii')
#    cons_input_cstruct.f_Shrub = f_Shrub
#    cons_input_cstruct.f_Herb = f_Herb
#    cons_input_cstruct.f_Lit = f_Lit
#    cons_input_cstruct.f_Duff = f_Duff
#    cons_input_cstruct.f_DufDep = f_DuffDepth 
#    cons_input_cstruct.f_MoistDuff = duff_moisture
#    cons_input_cstruct.cr_DufMoiMet = b'Entire'
#    errmes_c = errmes_cchar[0]
#    c_fofem_lib.HSF_Mngr(cons_input_cstruct, cons_output_cstruct, errmes_c)
#