import logging
logging.basicConfig(level=logging.DEBUG)
from enum import Enum

#data structure for consumption inputs:
class e_Covergroup(Enum):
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
    GrassGroup          = "GG"
    CGNone             = ""
    
class e_Season(Enum):
    #seasons
    Winter  = "Winter"
    Spring  = "Spring"
    Summer  = "Summer"
    Fall    = "Fall" 
    
class e_Region(Enum):
    #regions
    SouthEast    = "S"
    InteriorWest = "I"
    PacificWest  = "P"
    NorthEast    = "N" 
    
class e_FuelCat(Enum):
    #fuel catagories
    Natural  = "Natural"
    Piles    = "Piles"
    Slash    = "Slash"
    


class FuelloadInput:
    def __init__(self):
        #fuel load inputs for burnup from the FCCS fuelbed data
        self.s_ID = ''                           #Fuelbed num-name
        self.f_Lit   = 0                        # Litter
        self.f_DW1   = 0                        # 1 Hr, 0->1/4 inch                         
        self.f_DW10  = 0                        # 10 Hr, 1/4 -> 1 inch                      
        self.f_DW100 = 0                        # 100 Hr, 1 -> 3 inch  
                                                       
        self.f_Snd_DW6 = 0                      # Large Wood Sound 1000 Hr ,6,9 & 20+ size classes  
        self.f_Snd_DW9 = 0                    
        self.f_Snd_DW20 = 0         
        self.f_Rot_DW6 = 0                      # Large Wood Rotten 1000 Hr 
        self.f_Rot_DW9 = 0
        self.f_Rot_DW20 = 0  
        #fuel load inputs for non burnup calc
        self.f_CroFol      = 0                  # Crown Foliage Load                             
        self.f_CroBra      = 0                  # Crown Branch Load                              
        self.f_Pc_CroBrn   = 0                  # Percent of Crown that burns 0 -> 100 whole num
        self.f_Herb        = 0                  # Herb Load                                      
        self.f_Shrub       = 0                  # Shrub Load
        self.f_Duff        = 0                  # Duff Load 
        self.f_Depth       = 0                  # Duff Depth  
         
        #these fields are populated by HSF_Mng
        self.f_HSFCon     = 0                   #Herb,Shrub,Foliage,Branch consumed
        self.f_PerDufCon  = 0                   #percent duff consumed
        self.region = ''                        #region
        self.covergroup = ''                    #covergroup

        
        
        
    
    #class methods    
    #check if value is valid and if so set as self.inputname, otherwise log error code 
    #TODO add limit checks in class methods 
    def set_s_ID(self, value):
        self.s_ID = value
    def set_f_Lit(self, value):
        self.f_Lit = value
    def set_f_DW1(self, value):
        self.f_DW1 = value               
    def set_f_DW10(self, value):
        self.f_DW10 = value      
    def set_f_DW100(self, value):
        self.f_DW100 = value
    def set_f_Snd_DW6(self, value):
        self.f_Snd_DW6 = value
    def set_f_Snd_DW9(self, value):
        self.f_Snd_DW9 = value        
    def set_f_Snd_DW20(self, value):
        self.f_Snd_DW20 = value  
    def set_f_Rot_DW6(self, value):
        self.f_Rot_DW6 = value 
    def set_f_Rot_DW9(self, value):
        self.f_Rot_DW9 = value 
    def set_f_Rot_DW20(self, value):
        self.f_Rot_DW20 = value 
    def set_f_CroFol(self, value):
        self.f_CroFol = value 
    def set_f_CroBra(self, value):
        self.f_CroBra = value  
    def set_f_Herb(self, value):
        self.f_Herb = value 
    def set_f_Shrub(self, value):
        self.f_Shrub = value 
    def set_f_Duff(self, value):
        self.f_Duff = float(value) 
    def set_f_Depth(self, value): #0-999
        self.f_Depth = value 
    #TODO solve issue with multiple regions 
    def set_region(self, value):
        self.region = e_Region(value)
    def set_covergroup(self, value):
        try:
            self.covergroup = e_Covergroup(value)
        except ValueError:
            self.covergroup = e_Covergroup.CGNone
            logging.warning("Attempted to set an invalid Covergroup Value of " + value + ". Defaulted to CGNone")
    
    def __str__(self):
        string = "ID: " + self.s_ID + '\n'
        string += "Herb: " + self.f_Herb 
        
        return string
                   
                
class SimParams:
    #simulation parameters, defaults provided but can be set by user
    #TODO set limits
    def __init__(self, l_MAX_TIME = 3000, f_INTENSITY = 0, f_IG_TIME = 60, f_WINDSPEED = 0, f_DEPTH = 999, f_AMBIENT_TEMP = 21, f_RO = 1.83, f_DR = 0.4, f_TIMESTEP = 15, f_DFM = 50):
        
        self.l_MAX_TIMES = l_MAX_TIME                       # maximum number iterations burnup does, default 3000   
        self.f_INTENSITY = f_INTENSITY                      # intensity of the igniting surface fire, kW/m2 sq m, 40.0 -> 1.0e5, burnup vars
        self.f_IG_TIME =  f_IG_TIME                         # residence time of the ignition surface fire, secon               
                                                            # default = 60.0, fofem's burnup input file uses 30.0                 
                                                            # burnup var = ti,   limits 10.0 -> 200.0            
        self.f_WINDSPEED = f_WINDSPEED                      # windspeed at top of fuelbed meters/second                   
                                                            # burnup var = u, default 0, limits 0.0 -> 5.0
        self.f_DEPTH = f_DEPTH                              # fuel depth, meters,                                        
                                                            # burnup var = d, defualt 0.3, limits 0.1 -> 5
        self.f_AMBIENT_TEMP = f_AMBIENT_TEMP                # ambient air temperature, degrees Celcius                      
                                                            # burnup var = tamb, default 21.0  was --> 27,                
                                                            # if ( tamb-273 < tam1 || tamb-273 > tam2)                   
                                                            # const double tam1 = -40.0,  tam2 = 40.0; 
        self.f_R0 = f_RO                                    # fire environment minumum dimension paramter                  
                                                            # default 1.83                              
        self.f_DR = f_DR                                    # fire environment increment temp parameter                      
                                                            # default 0.40                              
        self.f_TIMESTEP = f_TIMESTEP                        # time step for integration of burning rates.                 
                                                            # TIMESTEP * MAX_TIMES gives max simulation p
        self.f_DFM = f_DFM                                  #Duff moisture, Limits 10 -> 197.2 
                                            
class SigmaVals:
    #surface area to volume ratios for different woody fuel sizes and litter,
    # default values provided but can be modified by user
    def __init__(self, e_SURat_Lit = 8200.0, e_SURat_DW1 = 1480.0, e_SURat_DW10 = 394.0, e_SURat_DW100 = 105.0, e_SURat_DWk_3_6 = 39.4,  e_SURat_DWk_6_9 = 21.9, e_SURat_DWk_9_20 = 12.7, e_SURat_DWk_20 = 5.91):
        self.e_SURat_Lit = e_SURat_Lit              
        self.e_SURat_DW1 = e_SURat_DW1
        self.e_SURat_DW10 = e_SURat_DW10
        self.e_SURat_DW100 = e_SURat_DW100
        self.e_SURat_DWk_3_6 = e_SURat_DWk_3_6
        self.e_SURat_DWk_6_9 = e_SURat_DWk_6_9 
        self.e_SURat_DWk_9_20 = e_SURat_DWk_9_20
        self.e_SURat_DWk_20 = e_SURat_DWk_20
                                            

#data structure for intermidiary/per time step data
#the python version of the cpp ES structure
class consumption_t:
    def __init__(self):
        self.cr_BrnIg = ''                #YES or NO, is the model ignited under current conditions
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
        
#Duff consumption data structure        
class DuffCon:
    def __init__(self):  
        self.f_Per = 0            #Percent Amount Consumed 
        self.i_PerEqu = 0
        self.f_Red = 0            #How many inches of duff get removed 


        
        
#data structure for consumption outputs

class ConOutput:
    def __init__(self):
        #All fuel loads are in Tons Per Acre                                       
        self.i_LitEqu = 0                      #Litter   -   Equation used to perform calc     
        self.f_LitPre = 0                      #Preburn loading                   
        self.f_LitCon = 0                      #Consumed amount                   
        self.f_LitPos = 0                      #Post burn loading (remaining load)
        self.f_LitPer = 0                      #percent of load consumed          
        self.i_DW1Equ = 0                      #1 Hour  0->1/4 inch               
        self.f_DW1P = 0
        self.f_DW1C = 0
        self.f_DW1P = 0
        self.f_DW1P = 0
        self.i_DW10Equ = 0                     #0 Hour  1/4 -> 1 inch            
        self.f_DW10P = 0
        self.f_DW10C = 0
        self.f_DW10P = 0
        self.f_DW10P = 0
        self.i_DW100Equ  = 0                   #100 Hour 1 -> 3 inch              
        self.f_DW100Pre = 0
        self.f_DW100Con = 0
        self.f_DW100Pos = 0
        #3+ Down wood combined totals                                            
        self.i_Snd_DW1kEqu = 0                 #Equation number                   
        self.f_Snd_DW1kPre = 0                 #Pre fire load                     
        self.f_Snd_DW1kCon = 0                 #Consumed amount                   
        self.f_Snd_DW1kPos = 0                 #Post Fire Remaining load          
        self._Snd_DW1kPer  = 0                 #Percent Pre Load was reduced by
        self._Rot_DW1kEqu = 0
        self._Rot_DW1kPre = 0
        self._Rot_DW1kCon = 0
        self._Rot_DW1kPos = 0
        self._Rot_DW1kPer = 0
        #Duff 
        self.i_DufEqu = 0                 
        self.f_DufPre = 0
        self.f_DufCon = 0
        self.f_DufPos = 0
        self.f_D = 0
        self.i_DufDepEqu = 0                   #Duff Depth Reduction      
        self.f_DufDepPre = 0                   #Prefire depth in inches   
        self.f_DufDepCon = 0                   #inches of depth consumed  
        self.f_DufDepPos = 0                   #Postfire depth            
        self.f_DufDepPer = 0                   #what percent was consumed 
        self.f_MSEPer    = 0                   #Mineral Soil Exposer percent       
        self.i_MSEEqu    = 0                   #Equation                           
        self.i_HerEqu    = 0                   #Herbaceous                        
        self.f_HerPre = 0
        self.f_HerCon = 0
        self.f_HerPos = 0
        self.f_HerPer = 0
        #Shrub
        self.i_ShrEqu = 0                    
        self.f_ShrPre = 0
        self.f_ShrCon = 0
        self.f_ShrPos = 0
        self.f_ShrPer = 0
        #Foliage
        self.i_FolEqu = 0                  
        self.f_FolPre = 0
        self.f_FolCon = 0
        self.f_FolPos = 0
        self.f_FolPer = 0
        #Branch
        self.i_BraEqu  = 0                    
        self.f_BraPre = 0
        self.f_BraCon = 0
        self.f_BraPos = 0
        self.f_BraPer = 0
        #totals
        self.f_TotPre = 0                     
        self.f_TotCon = 0
        self.f_TotPos = 0
        self.f_TotPer = 0
        #3+ inch wood idividual size clasees,                                     
        #for equation nmber see above combined totals                                                   
        self.f_S6Pos = 0                        # Post burn load
        self.f_S6Con = 0                        # Amount Consumed                   
        self.f_S6Pre = 0                        # Pre burn load
        self.f_S6Per = 0                        # Percent consumed                  
        self.f_S9Pos = 0 
        self.f_S9Con = 0 
        self.f_S9Pre = 0 
        self.f_S9Per = 0 
        self.f_S20Pos = 0
        self.f_S20Con = 0
        self.f_S20Pre = 0
        self.f_S20Per = 0 
        self.f_R6Pos = 0 
        self.f_R6Con = 0 
        self.f_R6Pre = 0 
        self.f_R6Per = 0 
        self.f_R9Pos = 0 
        self.f_R9Con = 0 
        self.f_R9Pre = 0 
        self.f_R9Per = 0 
        self.f_R20Pos = 0
        self.f_R20Con = 0
        self.f_R20Pre = 0
        self.f_R20Per = 0
        #Flame & Smoldering Duration, which is the time step in which the emission finally stop (last one).                                        
        #These are reported back in total seconds                                  
        self.f_FlaDur = 0
        self.f_SmoDur = 0
        #Total loads consumed in Flaming and Smoldering                            
        #Tons Per Acre                                     
        self.f_FlaCon = 0                        # Total Flame Consumed                   
        self.f_SmoCon = 0                        # Total Smold Consumed                   
        

        