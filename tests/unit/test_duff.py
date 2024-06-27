import pytest

from py_fofem.datatypes import PointDynamic, FuelloadInput, e_Covergroup, ConOutput
import py_fofem.duff as fd
import py_fofem.es_calc as fes



#test functions from fofem_duff    
#test duff_south_east() function 
@pytest.mark.parametrize('covergroup, output', [
    (e_Covergroup.Pocosin, 20),
    (e_Covergroup.CGNone, 16)
    ])   
def test_duff_se(covergroup, output):
    env_var = PointDynamic()
    con_out = ConOutput()
    fl_input = FuelloadInput()

    fl_input.covergroup = covergroup
    fd.duff_south_east(con_out, fl_input)
    assert con_out.duff_eq == output 
    
    
#test duff_north_east() function 
@pytest.mark.parametrize("covergroup, output", [(e_Covergroup.WhiPinHem, 2), (e_Covergroup.RedJacPin,15), (e_Covergroup.BalBRWSpr, 15)])
   
def test_duff_ne(covergroup, output):
    env_var = PointDynamic()
    con_out = ConOutput()
    fl_input = FuelloadInput()

    fl_input.covergroup = covergroup
    fd.duff_north_east(con_out, fl_input)
    assert con_out.duff_eq == output 
        
       
    
#test that duff manager runs  
def test_duff_manager():
    env_var = PointDynamic()
    con_out = ConOutput()
    fl_input = FuelloadInput()
    fd.duff_manager(con_out, fl_input, env_var)


    

            

            


