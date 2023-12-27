import logging
import math

from py_fofem.fofem_datatypes import *
import py_fofem.fofem_duff as fd
import py_fofem.fofem_es_calc as fes



#test functions from fofem_duff

#test duff equation 2
def test_duffeq2():
    params = SimParams()
    duff_input = DuffCon()
    
    #min, max, default
    test_dfms = [10.0, 197.2, 50.0] 
    
    for test_dfm in test_dfms:
        params.f_DFM = test_dfm
        fd.duff_eq2(duff_input, params)
        assert duff_input.f_Per == 83.7-(0.426*test_dfm)
    
#test duff equation 15   
def test_duffeq15():
    params = SimParams()
    duff_input = DuffCon()
    fl_input = FuelloadInput()
    
    #min  case
    params.f_DFM = 10
    fl_input.f_DuffDepth = 0
    fl_input.covergroup = e_Covergroup.CGNone 
    fd.duff_eq15(duff_input, fl_input, params)
    assert duff_input.f_Per == 0 
    
    #max case, not pine  
    params.f_DFM = 197.2
    fl_input.f_DuffDepth = 999
    fl_input.covergroup = e_Covergroup.CGNone
    fd.duff_eq15(duff_input, fl_input, params)
    assert duff_input.f_Per == (fl_input.f_DuffDepth - (-0.791 - (0.004*params.f_DFM) + (0.8*fl_input.f_DuffDepth) + (0.56*0)))/fl_input.f_DuffDepth*100 
    
    #max case, pine  
    params.f_DFM = 197.2
    fl_input.f_DuffDepth = 999
    fl_input.covergroup = e_Covergroup.RedJacPin
    fd.duff_eq15(duff_input, fl_input, params)
    assert duff_input.f_Per == (fl_input.f_DuffDepth - (-0.791 - (0.004*params.f_DFM) + (0.8*fl_input.f_DuffDepth) + (0.56*1)))/fl_input.f_DuffDepth*100   
    
#test duff equation 16
def test_duffeq16():
    params = SimParams()
    duff_input = DuffCon()
    fl_input = FuelloadInput()
    
    #trigger all if decisions that result in no consumption
    testcases = [(0, 0, 0, 0, 10), (10, 10, 10, 10, 197.2), (10, 0, 10, 10, 10)] #(lit, duff, dw1, dw10, dfm)
    
    for test_lit, test_duff, test_dw1, test_dw10, test_dfm in testcases:
        fl_input.f_Lit = test_lit
        fl_input.f_Duff = test_duff
        fl_input.f_DW1 = test_dw1
        fl_input.f_DW10 = test_dw10
        params.f_DFM = test_dfm 
        fd.duff_eq16(duff_input, fl_input, params)
        assert duff_input.f_Per == 0
    
    #blackspruce fuelbed testcase, max and min duff fuel moisture
    testcases = [(0.08,207,20,0.84, 10), (0.08,207,20,0.84, 197.2)] #(lit, duff, dw1, dw10, dfm)
    
    for test_lit, test_duff, test_dw1, test_dw10, test_dfm in testcases:
        fl_input.f_Lit = test_lit
        fl_input.f_Duff = test_duff
        fl_input.f_DW1 = test_dw1
        fl_input.f_DW10 = test_dw10
        params.f_DFM = test_dfm 
        fd.duff_eq16(duff_input, fl_input, params)
        assert 100*(((test_lit + test_duff + test_dw1 + test_dw10) - (test_lit + test_dw1 + test_dw10))/(3.4958 * (0.3833*(test_lit + test_duff + test_dw1 + test_dw10)) - (0.237*test_dfm)-(5.6075/(test_lit + test_duff + test_dw1 + test_dw10)))-(test_lit + test_dw1 + test_dw10))

        
#Test duff equation 17
def test_duffeq17():
    duff_input = DuffCon()
    fd.duff_eq17(duff_input)
    assert duff_input.f_Per == 10 #f_Per always = 10
    
#test duff equation 19
def test_duffeq19():
    duff_input = DuffCon()
    fd.duff_eq19(duff_input)
    assert duff_input.f_Per == 100 #f_Per always = 100
    
'''
#TESTING NOT COMPLETE, having a hard time setting the correct asserts
#assert  (total_duff_consumed + (flinput.f_Duff/(flinput.f_Depth*10) * 40 * f_Per)/flinput.f_Duff)*100
#0 case, f_DFM min = 10, f_Depth min = 0, f_Duff = 0, assert 0
#1 layer, f_DFM min = 9, f_Depth min = 3, f_Duff = 10, assert 100
#first mc_layer case, f_DFM min = 10, f_Depth = 3, f_Duff = 16, assert ((((16/(3*10))*40 )) * (1-(1*0.00167)))/16)*100
#second mc_layer case, f_DFM = 29, f_Depth = 8, f_Duff = 100, assert
#third mc_layer case, f_DFM = 100, f_Depth = 40, f_Duff = 8, assert
#fourth mc_layer case, f_DFM = 150, f_Depth = 12.8, f_Duff = 8, assert
#fifth mc_layer case, f_DFM max = 179.2, f_Depth = 20, f_Duff = 8, assert 0   

def test_duffeq20():
    params = SimParams()
    duff_input = DuffCon()
    fl_input = FuelloadInput()
    
    #test cases with no consumption
    testcases = [(10, 0, 0), (170, 3, 8)] #(dfm, depth, duff)
    
    for test_dfm, test_depth, test_duff in testcases:
        params.f_DFM = test_dfm
        fl_input.f_Depth = test_depth
        fl_input.f_Duff = test_duff
        fd.duff_eq20(duff_input, fl_input, params)
        assert duff_input.f_Per == 0
    
    #mc case 1, 1 layer of duff
    params.f_DFM = 9
    fl_input.f_Depth = 3
    fl_input.f_Duff = 10
    fd.duff_eq20(duff_input, fl_input, params)
    fl_input.f_Depth, fl_input.f_Duff, params.f_DFM
    assert duff_input.f_Per == 100
    
    #mc case 2, 1 layer of duff
    params.f_DFM = 10
    fl_input.f_Depth = 3
    fl_input.f_Duff = 10
    fd.duff_eq20(duff_input, fl_input, params)
    fl_input.f_Depth, fl_input.f_Duff, params.f_DFM
    assert duff_input.f_Per == ((fl_input.f_Duff/(fl_input.f_Depth*10) * 40 * (1.0 - (params.f_DFM * 0.00167)))/fl_input.f_Duff)*100
    
    #mc case 3, 1 layer of duff
    params.f_DFM = 30
    fl_input.f_Depth = 3
    fl_input.f_Duff = 10
    fd.duff_eq20(duff_input, fl_input, params)
    fl_input.f_Depth, fl_input.f_Duff, params.f_DFM
    assert duff_input.f_Per == (1.0 /(1.0 + ( exp(-1.0 *(2.033 - (0.043 * 30) + ( 0.44 * 5))))))
    
    #mc case 4, 1 layer of duff
    params.f_DFM = 140
    fl_input.f_Depth = 3
    fl_input.f_Duff = 10
    fd.duff_eq20(duff_input, fl_input, params)
    fl_input.f_Depth, fl_input.f_Duff, params.f_DFM
    assert duff_input.f_Per == (0.143441 - ( (140 - 140.0) * 0.0049))
    '''
 #test duff default function   
def test_duff_default():
    duff_input = DuffCon()
    fd.duff_default(duff_input)
    assert duff_input.i_PerEqu == 2
    
#test duff_south_east() function    
def test_duff_se():
    params = SimParams()
    duff_input = DuffCon()
    fl_input = FuelloadInput()
    
    cg_cases = [(e_Covergroup.Pocosin, 20), (e_Covergroup.CGNone, 16)]
    
    for cg, output in cg_cases:
        fl_input.covergroup = cg
        fd.duff_south_east(duff_input, fl_input, params)
        assert duff_input.i_PerEqu == output 
    
    
#test duff_north_east() function    
def test_duff_ne():
    params = SimParams()
    duff_input = DuffCon()
    fl_input = FuelloadInput()
    
    cg_cases = [(e_Covergroup.WhiPinHem, 2), (e_Covergroup.RedJacPin,15), (e_Covergroup.BalBRWSpr, 15)]
    
    for cg, output in cg_cases:
        fl_input.covergroup = cg
        fd.duff_north_east(duff_input, fl_input, params)
        assert duff_input.i_PerEqu == output 
        
       
    
#test that duff manager runs  
def test_duff_manager():
    params = SimParams()
    duff_input = DuffCon()
    fl_input = FuelloadInput()
    fd.duff_manager(duff_input, fl_input, params)

#test the ES calc code runs
def test_es_con_calc():
    con = Consumption()
    sigma = SigmaVals()
    conout = ConOutput()
    emi = Emission()
    fes.es_calc(con, sigma, emi, conout, 16)
    

            

test_duff_mng0 = fd.duff_manager(duff, flinput, params)                

print("test_duff_mng0 = " + str(test_duff_mng0)) 
