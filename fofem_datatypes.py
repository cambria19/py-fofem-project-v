#define NamedTuple to hold consumption per time step data 
#my version of cpp Emmision Structure (ES_)
from collections import namedtuple

class consumption_t:
    def __init__(self):
        self.timestep = 0 
        self.dN_count = 0
        self.d_DuffCon = 0                #duff consumed per timestep
        self.d_HSFBCon = 0                #herb, shrub, foliage consumed per timestep
        self.d_cn_Lit = 0                 #litter consumed per timestep
        self.d_cn_1Hr = 0                 #1h woody fuels consumed per timestep
        self.d_cn_10Hr = 0                #10h woody fuels consumed per timestep
        self.d_cn_100Hr = 0               #100h woody fueld consumed per timestep
        self.d_cn_1kHr = 0                #1000h woody fuels consumed per timestep, smolder and flame
        self.d_cn_LitSmoPerCent = 0       #percent of above consumed fuel that was smoldering this timestep, 0 or 1
        self.d_cn_1HrSmoPerCent = 0       #percent of above consumed fuel that was smoldering this timestep, 0 or 1
        self.d_cn_10HrSmoPerCent = 0      #percent of above consumed fuel that was smoldering this timestep, 0 or 1
        self.d_cn_100HrSmoPerCent = 0     #percent of above consumed fuel that was smoldering this timestep, 0 or 1
        self.d_cn_1kSmoPerCent = 0        #percent of above consumed fuel that was smoldering this timestep, 0 to 100
        self.d_cn_SmoConPC = 0            #percent of all woody and litter consumed by smoldering this timestep
        self.d_cn_1kHrFla = 0             #percent of 1k h fuels consumed by flaming this timestep
        self.d_cn_1kHrSmo = 0             #percent of 1k h fuels consumed by smoldering this timestep
        self.d_rm_Lit = 0                 #remaining litter fuel load at this time step
        self.d_rm_1Hr = 0                 #remaining 1 h fuel load at this time step
        self.d_rm_10Hr = 0                #remaining 10h fuel load at this time step
        self.d_rm_100Hr = 0               #remaining 100h fuel load at this time step
        self.d_rm_1kHr = 0                #remaining 1000h fuel load at this time step
        self.dN_FlaCon = 0                #flaming consumed total
        self.dN_SmoCon = 0                #smoldering consumed total
        self.dN_DuffCon = 0               #duff consumption total
        self.dN_HSFBCon = 0               #herb shr fol bra consumption total
        self.d_FlaCon = 0                 #flaming total for timestep
        self.d_SmoCon = 0                 #smoldering total for timestep
        self.d_FlaDur = 0                 #how long flaming has occured
        self.d_SmoDur = 0                 #how long smoldering has occured
        
'''
class duff_t:
    def __init__(self):
        self.f_Per = 0                     #percent duff consumed
        self.f_Red = 0                     #duff depth reduction
        self.i_PerEqu = 0                  #equation num
'''       
        