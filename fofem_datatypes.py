#define NamedTuple to hold consumption per time step data 
#my version of cpp Emmision Structure (ES_)
from enum import Enum

class e_CoverGroup(Enum):
    #cover groups
    SageBrush           = "SB"
    ShrubGroup          = "SG"
    ShrubGroupChaparral = "SGC"  
    Pocosin             = "PC"
    Ponderosa           = "PN"
    WhiPinHem           = "WPH"
    RedJacPin           = "RJP"
    BalBRWSpr           = "BBS"
    PinFlaWoo           = "PFL"
    
class e_Season(Enum):
    #seasons
    e_Winter  = "Winter"
    e_Spring  = "Spring"
    e_Summer  = "Summer"
    e_Fall    = "Fall" 
    
class e_Regions(Enum):
    #regions
    e_SouthEast    = "SouthEast"
    e_InteriorWest = "InteriorWest"
    e_PacificWest  = "PacificWest"
    e_NorthEast    = "NorthEast" 
    
class e_FuelCats(Enum):
    #fuel catagories
    e_Natural  = "Natural"
    e_Piles    = "Piles"
    e_Slash    = "Slash"
    


class FuelloadInput:
    def __init__(self):
        #fuel load inputs for burnup from the FCCS fuelbed
        self.f_Lit = 0                          # Litter                                    
        self.f_DW1                          # 1 Hr, 0->1/4 inch                         
        self.f_DW10                         # 10 Hr, 1/4 -> 1 inch                      
        self.f_DW100                        # 100 Hr, 1 -> 3 inch  
                             
        self.f_Snd_DW3                      # Large Wood Sound 1000 Hr        
        self.f_Snd_DW6                      # 3,6,9 & 20+ size classes  
        self.f_Snd_DW3                     
        self.f_Snd_DW6        
        self.f_Rot_DW3                      # Large Wood Rotten 1000 Hr       
        self.f_Rot_DW6
        self.f_Rot_DW9
        self.f_Rot_DW20   
        #fuel load inputs for non burnup calc
        self.f_CroFol                       # Crown Foliage Load                             
        self.f_CroBra                       # Crown Branch Load                              
        self.f_Pc_CroBrn                    # Percent of Crown that burns 0 -> 100 whole num 
        self.f_Herb                         # Herb Load                                      
        self.f_Shrub                        # Shrub Load    
        #these fields are populated by HSF_Mng
        self.f_HSFCon                       #Herb,Shrub,Foliage,Branch consumed
        self.f_PerDufCon
        
    def set_f_Lit(self, value):
        #check of value is valid and if so set as self.f_Lit, otherwise print error code
        
        #do this for all
        
class SimParams:
    def __init__(self):
        
        self.l_MAX_TIMES;                   # maximum number iterations burnup does, default 3000   
        self.f_INTENSITY;                   # intensity of the igniting surface fire, kW/m2 sq m, 40.0 -> 1.0e5, burnup vars
        self.f_IG_TIME;                     # residence time of the ignition surface fire, secon               
                                            # default = 60.0, fofem's burnup input file uses 30.0                 
                                            # burnup var = ti,   limits 10.0 -> 200.0            
        self.f_WINDSPEED;                   # windspeed at top of fuelbed meters/second                   
                                            # burnup var = u, default 0, limits 0.0 -> 5.0
        self.f_DEPTH;                       # fuel depth, meters,                                        
                                            # burnup var = d, defualt 0.3, limits 0.1 -> 5
        self.f_AMBIENT_TEMP;                # ambient air temperature, degrees Celcus                      
                                            # burnup var = tamb, default 21.0  was --> 27,                
                                            # if ( tamb-273 < tam1 || tamb-273 > tam2)                   
                                            # const double tam1 = -40.0,  tam2 = 40.0; 
        self.f_R0;                          # fire environment minumum dimension paramter                  
                                            # default 1.83                              
        self.f_DR;                          # fire environment increment temp parameter                      
                                            # default 0.40                              
        self.f_TIMESTEP;                    # time step for integration of burning rates.                 
                                            # TIMESTEP * MAX_TIMES gives max simulation p
                                            

class Consumption:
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
        