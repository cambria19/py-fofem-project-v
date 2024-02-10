import pytest

from py_fofem.datatypes import HSFBDCon, PointDynamic, FuelloadInput, e_Covergroup
import py_fofem.duff as fd
import py_fofem.es_calc as fes



#test functions from fofem_duff

        
#Test duff equation 17
def test_duffeq17():
    hsfbdcon = HSFBDCon()
    fd.duff_eq17(hsfbdcon)
    assert hsfbdcon.f_DufPer == 10 #f_Per always = 10
    
#test duff equation 19
def test_duffeq19():
    hsfbdcon = HSFBDCon()
    fd.duff_eq19(hsfbdcon)
    assert hsfbdcon.f_DufPer == 100 #f_Per always = 100
    



 #test duff default function   
def test_duff_default():
    hsfbdcon = HSFBDCon()
    fd.duff_default(hsfbdcon)
    assert hsfbdcon.i_DufPerEqu == 2
    
#test duff_south_east() function 

@pytest.mark.parametrize('covergroup, output', [
    (e_Covergroup.Pocosin, 20),
    (e_Covergroup.CGNone, 16)
    ])   
def test_duff_se(covergroup, output):
    env_var = PointDynamic()
    hsfbdcon = HSFBDCon()
    fl_input = FuelloadInput()

    fl_input.covergroup = covergroup
    fd.duff_south_east(hsfbdcon, fl_input, env_var)
    assert hsfbdcon.i_DufPerEqu == output 
    
    
#test duff_north_east() function 
@pytest.mark.parametrize("covergroup, output", [(e_Covergroup.WhiPinHem, 2), (e_Covergroup.RedJacPin,15), (e_Covergroup.BalBRWSpr, 15)])
   
def test_duff_ne(covergroup, output):
    env_var = PointDynamic()
    hsfbdcon = HSFBDCon()
    fl_input = FuelloadInput()

    fl_input.covergroup = covergroup
    fd.duff_north_east(hsfbdcon, fl_input, env_var)
    assert hsfbdcon.i_DufPerEqu == output 
        
       
    
#test that duff manager runs  
def test_duff_manager():
    env_var = PointDynamic()
    hsfbdcon = HSFBDCon()
    fl_input = FuelloadInput()
    fd.duff_manager(hsfbdcon, fl_input, env_var)


    

            

            


