from cffi import FFI
import logging
logging.basicConfig(level=logging.DEBUG)

#make an FFI object
ffi = FFI()

#FFI-style headers - these files describe functions in ffi c-like format.
header_paths = ['tests/cpp_libs/cffi_structs.cffih', 'tests/cpp_libs/cffi_func.cffih']

for path in header_paths:
    with open(path, 'r') as myfile:
        source = myfile.read()
        ffi.cdef(source)
        
#ffi.cdef("int myfunc(int input, int *output);")
fofem_lib = ffi.dlopen('tests/cpp_libs/libfofem_c_debug.dylib')



test_cases = [#(tpdr, tpig, tpfi, cond, chtd, fmof, dend, hbar),
              (295, 500, 550, 0.133, 1.76, 0.5, 513, 0.4),
              (300, 300, 700, 0.133, 1.8, 0.3, 224, 0.3),
              (330, 450, 900, 0.133, 1.5, 0.2, 513, 0.9)
              ]

input("Press enter to continue")
                
for tpdr, tpig, tpfi, cond, chtd, fmof, dend, hbar in test_cases:
    a = fofem_lib.TIgnite(tpdr, tpig, tpfi, cond, chtd, fmof, dend, hbar)
    print(a)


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

        fofem_lib.HeatExchange(dia, tf, ts, hfm_cdouble, hbar_cdouble, cond, en_cdouble)