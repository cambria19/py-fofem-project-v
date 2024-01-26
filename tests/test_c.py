from cffi import FFI
import logging
logging.basicConfig(level=logging.DEBUG)

from py_fofem.datatypes import SigmaVals, PointDynamic, FuelloadInput, DuffCon, e_Covergroup, e_Region, e_FuelCat, e_Season
import py_fofem.es_calc as fe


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

test_cases = [("cover_group, region, season, LS, f_Lit, Lh, f_Duff, duff_moisture"),
              (e_Covergroup.PinFlaWoo, e_Region.InteriorWest, e_Season.Fall, 1.0, 1.0, 0.20, 1.0, 0.80), 
              (e_Covergroup.PinFlaWoo, e_Region.SouthEast, e_Season.Summer, 0.20, 0.70, 0.20, 0.50, 0.80), 
              (e_Covergroup.Pocosin, e_Region.SouthEast, e_Season.Spring, 0.20, 0.70, 0.20, 0.50, 0.80),
                  ]
input("Press enter to continue")

#for cover_group, region, season, ls, f_Lit, lh, f_Duff, duff_moisture in test_cases:
for cover_group in test_cases:

    cons_input_cstruct = ffi.new('d_CI *')
    cons_output_cstruct = ffi.new('d_CO *')
    errmes_cchar = ffi.new('char *')
      
    cons_input_cstruct.cr_CoverGroup = str(cover_group)[13:].encode('ascii')
    cons_input_cstruct.cr_Region = str(region)[9:].encode('ascii')
    cons_input_cstruct.cr_Season = str(season)[10:].encode('ascii')
    cons_input_cstruct.f_Shrub = ls
    cons_input_cstruct.f_Herb = lh
    cons_input_cstruct.f_Lit = f_Lit
    cons_input_cstruct.f_Duff = f_Duff
    cons_input_cstruct.f_MoistDuff = duff_moisture
    cons_input_cstruct.cr_DufMoiMet = b'Entire'
    
    errmes_c = errmes_cchar[0]
    
    fofem_lib.HSF_Mngr(cons_input_cstruct, cons_output_cstruct, errmes_c)



    
#test_cases =  [#(10, 0, e_Covergroup.CGNone),
#              #(197.2, 999, e_Covergroup.CGNone),
#              (197.2, 0.4, e_Covergroup.RedJacPin),
#              #(50, 10, e_Covergroup.PinFlaWoo),
#              ]
#input("Press enter to continue")
#
#for duff_moisture, duff_depth, covergroup in test_cases:
#    env_var = PointDynamic()
#    duff_input = DuffCon()
#    fl_input = FuelloadInput()
#    cons_cstruct = ffi.new('d_CI *')
#    duff_cstruct = ffi.new('d_DUF *')
#    cr_pine = ffi.new('const char *')
#    #cr_pine = b'JACK'
#    cons_cstruct.f_MoistDuff = duff_moisture
#    cons_cstruct.f_DufDep = duff_depth
#    cons_cstruct.cr_CoverGroup = str(covergroup)[13:].encode('ascii')
#    fofem_lib.Equ_15_RedPer(cons_cstruct, duff_cstruct, cr_pine)
