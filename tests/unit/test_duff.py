import logging
import math

from py_fofem.datatypes import DuffCon, PointDynamic, FuelloadInput, e_Covergroup
import py_fofem.duff as fd
import py_fofem.es_calc as fes



#test functions from fofem_duff

        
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
 #test duff default function   
def test_duff_default():
    duff_input = DuffCon()
    fd.duff_default(duff_input)
    assert duff_input.i_PerEqu == 2
    
#test duff_south_east() function    
def test_duff_se():
    env_var = PointDynamic()
    duff_input = DuffCon()
    fl_input = FuelloadInput()
    
    cg_cases = [(e_Covergroup.Pocosin, 20), (e_Covergroup.CGNone, 16)]
    
    for cg, output in cg_cases:
        fl_input.covergroup = cg
        fd.duff_south_east(duff_input, fl_input, env_var)
        assert duff_input.i_PerEqu == output 
    
    
#test duff_north_east() function    
def test_duff_ne():
    env_var = PointDynamic()
    duff_input = DuffCon()
    fl_input = FuelloadInput()
    
    cg_cases = [(e_Covergroup.WhiPinHem, 2), (e_Covergroup.RedJacPin,15), (e_Covergroup.BalBRWSpr, 15)]
    
    for cg, output in cg_cases:
        fl_input.covergroup = cg
        fd.duff_north_east(duff_input, fl_input, env_var)
        assert duff_input.i_PerEqu == output 
        
       
    
#test that duff manager runs  
def test_duff_manager():
    env_var = PointDynamic()
    duff_input = DuffCon()
    fl_input = FuelloadInput()
    fd.duff_manager(duff_input, fl_input, env_var)


    

            

            


