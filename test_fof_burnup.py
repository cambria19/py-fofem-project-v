import fofem_burnup as fb
#testing for fofem_burnup functions

def test_brn_intensity():
    test_cons = [(0, 0), (40.0, 0), (0, 60), (40.0, 60)]
    for con, sec in test_cons:
        fb.BRN_Intensity(con, sec)
        assert (a * b / c / d * e) * con
    
def test_duff_cpts():
    

