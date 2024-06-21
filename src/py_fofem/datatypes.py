import logging
import geopandas as gpd
from enum import Enum
import numpy as np
from shapely.geometry import Point

# data structure for consumption inputs:
class e_Covergroup(Enum):
    # cover groups
    SageBrush = "SB"
    ShrubGroup = "SG"
    ShrubGroupChaparral = "SGC"
    Pocosin = "PC"
    Ponderosa = "PN"
    WhiPinHem = "WPH"
    RedJacPin = "RJP"
    BalBRWSpr = "BBS"
    PinFlaWoo = "PFL"
    GrassGroup = "GG"
    CoastPlain = "CP"
    CGNone = ""
    
    def list():
        return list(map(lambda x: x.value, e_Covergroup._member_map_.values()))


class e_Season(Enum):
    # seasons
    No_Season = ""
    Winter = "Winter"
    Spring = "Spring"
    Summer = "Summer"
    Fall = "Fall"
    
    def list():
        return list(map(lambda x: x.value, e_Season._member_map_.values()))


class e_Region(Enum):
    # regions
    No_Region = ""
    SouthEast = "South East"
    InteriorWest = "Interior West"
    PacificWest = "Pacific West"
    NorthEast = "North East"
    
    def list():
        return list(map(lambda x: x.value, e_Region._member_map_.values()))


class e_FuelCat(Enum):
    # fuel catagories
    No_Cat = ""
    Natural = "Natural"
    Piles = "Piles"
    Slash = "Slash"
    
        
class e_DuffType(Enum):
    #duff types
    PeatLow = "PeatLow"
    PeatHigh = "PeatHigh"
    DuffLow = "DuffLow"
    DuffHigh = "DuffHigh"
    none = "none"


class FuelloadInput: #PointStatic
    def __init__(self):
        # fuel load inputs for burnup from the FCCS fuelbed data
        self.fuelbed_index = 0
        self.s_ID = ""  # Fuelbed num-name
        self.f_Lit = 0  # Litter
        self.f_DW1 = 0  # 1 Hr, 0->1/4 inch
        self.f_DW10 = 0  # 10 Hr, 1/4 -> 1 inch
        self.f_DW100 = 0  # 100 Hr, 1 -> 3 inch
        # Large Wood Sound 1000 Hr ,6,9 & 20+ size classes
        self.f_Snd_DW3_9 = 0
        self.f_Rot_DW3_9 = 0  # Large Wood Rotten 1000 Hr
        self.f_Snd_DW9_20 = 0
        self.f_Rot_DW9_20 = 0
        self.f_Snd_DW20 = 0
        self.f_Rot_DW20 = 0
        
        # fuel load inputs for non burnup calc
        self.f_CroFol = 0  # Crown Foliage Load
        self.f_CroBra = 0  # Crown Branch Load
        self.f_Herb = 0  # Herb Load
        self.f_Shrub = 0  # Shrub Load
        self.f_Duff = 0  # Duff Load
        self.f_DuffDepth = 0  # Depth


        self.region = e_Region.No_Region  # region
        self.season = e_Season.No_Season  # season
        self.fuelcat = e_FuelCat.No_Cat
        self.covergroup = e_Covergroup.CGNone  # covergroup
        self.dufftype = e_DuffType.none

    # class methods
    # check if value is valid and if so set as self.inputname, otherwise log error code
    # TODO add limit checks in class methods
    def set_s_ID(self, value):
        self.s_ID = value

    def set_f_Lit(self, value):
        self.f_Lit = float(value)

    def set_f_DW1(self, value):
        if value == 0:
            self.f_DW1 = 0.0000001
        else:
            self.f_DW1 = float(value)

    def set_f_DW10(self, value):
        self.f_DW10 = float(value)

    
    def set_f_DW100(self, value):
        self.f_DW100 = float(value)


    def set_f_LitMoi(self, value):
        if 1.0 <= float(value) <= 100.0:
            self.f_LitMoi = float(value)
        else:
            logging.warning("f_LitMoi must be between 1.0 and 100.0")

    def set_f_Snd_DW3_9(self, value):
        self.f_Snd_DW3_9 = float(value)

    def set_f_Snd_DW9_20(self, value):
        self.f_Snd_DW9_20 = float(value)

    def set_f_Snd_DW20(self, value):
        self.f_Snd_DW20 = float(value)

    def set_f_Rot_DW3_9(self, value):
        self.f_Rot_DW3_9 = float(value)

    def set_f_Rot_DW9_20(self, value):
        self.f_Rot_DW9_20 = float(value)

    def set_f_Rot_DW20(self, value):
        self.f_Rot_DW20 = float(value)

    def set_f_CroFol(self, value):
        self.f_CroFol = float(value)

    def set_f_CroBra(self, value):
        self.f_CroBra = float(value)

    def set_f_Herb(self, value):
        self.f_Herb = float(value)

    def set_f_Shrub(self, value):
        self.f_Shrub = float(value)

    def set_f_Duff(self, value):
        self.f_Duff = float(value)



    def set_f_Depth(self, value):  # 0-999
        if 0 <= float(value) <= 999:
            self.f_Depth = float(value)
        else:
            logging.warning("f_Depth must be between 0 and 999")
        
    def set_season(self, date:str): #date format YYYY-MM-DD_HH:MM:SS
        if int(str(date)[5:7]) < 6 and int(str(date)[5:7]) >= 3:
            value = "Spring"
        elif int(str(date)[5:7]) < 9:
            value = "Summer"
        elif int(str(date)[5:7]) < 12:
            value = "Fall"
        else:
            value = "Winter"
        self.season = e_Season(value)

        
    def set_fuelcat(self, value):
        self.fuelcat = e_FuelCat(value)

    def set_region(self, lat, lon): #TODO fix path
        fofem_regions_shp = 'src/py_fofem/data/region_data/FOFEM_regions-polygon.shp'
    def set_region(self, lat, lon):
        fofem_regions_shp = 'src/py_fofem/data/FOFEMregions/FOFEM_regions-polygon.shp'
        regions = gpd.read_file(fofem_regions_shp)

        def identify_region(lat,lon, regions):
            point = Point(lon, lat)
            for index, row in regions.iterrows():
                if point.within(row['geometry']):
                    return row['Name']
    
        value = identify_region(lat, lon, regions)
        self.region = e_Region(value)

        
    def set_covergroup(self, value):
        try:
            self.covergroup = e_Covergroup(value)
        except ValueError:
            self.covergroup = e_Covergroup.CGNone
            logging.warning(
                "Attempted to set an invalid Covergroup Value of " + value + ". Defaulted to CGNone"
            )

    def __str__(self):
        string = "ID: " + self.s_ID + "\n"

        return string
    
class PointDynamic:
    def __init__(self):
         #TODO what fuel moisture do we want

        self.f_MoistDW1000 = 0                                          # moisture of 1000h down woody fuel
        self.f_MoistDW100 = 0                                           # moisture of 100h down woody fuel
        self.f_MoistDW10 = 0                                            # mositure of 10h down woody fuel
        self.f_MoistDW1 = 0                                             # moisture of 1h down woody fuel
        self.f_LitMoi = 0                                               # Lit Moist, only use for Cov Typ Grp CoastPln
        self.dfm = 0.0                                                  # Duff Moisture - decial percent, 0.1 -> 1.96 
        self.fi = 50                                                    # fire intensity
        self.ti = 60                                                    # time of ignition
        self.u = 0.0                                                    # mean horizontal windspeed
        self.d = 0.3                                                    # fuelbed height
        self.tamb = 21                                                  # ambient temperature
        self.r0 = 1.8300000429153442                                                  # minimum value of mixing parameter
        self.dr = 0.40000000596046448                                                 # max - min value of mixing parameter
        self.f_Pc_CroBrn = 0  

        
        
    def set_f_MoisDW1000(self, value):
        if 0.01 <= float(value) <= 3:
            self.f_MoistDW1000 = float(value)
        else:
            logging.warning("f_MoistDW1000 must be between 1 and 300")
        
    def set_f_MoisDW100(self, value):
        if 0.01 <= float(value) <= 3:
            self.f_MoistDW100 = float(value)
        else:
            logging.warning("f_MoistDW1000 must be between 1 and 300")
        
    def set_f_MoisDW10(self, value):
        if 0.01 <= float(value) <= 2.98:
            self.f_MoistDW10 = float(value)
        else:
            logging.warning("f_MoistDW10 must be between 3 and 298")
        
    def set_f_MoisDW1(self, value):
        self.f_MoistDW1 = value
        
    def set_f_LitMoi(self, value):
        self.f_LitMoi = value
    
    def set_dfm(self, value):
        if 0 <= float(value) <= 1.96:
            self.dfm = float(value)
        else:
            logging.warning("dfm must be between 0 and 1.96")
        
    def set_d(self, value):
        self.d = value
        
    def set_u(self, value):
        self.u = value
        
    def set_tamb(self, value):
        self.tamb = value
        
    def set_f_Pc_CroBrn(self, value):
        if 0 <= float(value) <= 100:
            self.f_Pc_CroBrn = float(value)
        else:
            logging.warning("f_Pc_CroBrn must be between 0 and 100")


    
class GlobalStatic:
    def __init__(self):
        #simulation parameters
        self.ntimes = 3000              # total number of timesteps to perform - default to max of 3000
        self.MAXNO = 20   # Max number of fuel loadings allowed           
        self.MAXKL = (self.MAXNO*(self.MAXNO +1)//2) + self.MAXNO
        self.MXSTEP = 20  # max dimension of historical sequences
        self.tpdry = 353.0                                              # temperature ( all components ) start drying ( K )
        self.gf_CriInt = 15                                             # fire intensity that decides smoldering vs flaming
        self.htval = 1.86e7                                             # low heat of combustion , J / kg
        self.Snd_dendry = 513.0                                         # ovendry mass density, kg/cum Sound
        self.Rot_dendry = 224.0                                         # ovendry mass density, kg/cum Rotten
        self.cheat = 2750.0                                             # specific heat capacity (J / K) / kg dry mass
        self.condry = 0.133                                             # thermal conductivity W / m  K , ovendry
        self.Snd_tpig = 600.0                                           # ignition temperature , K   Sound
        self.Rot_tpig = 575.0                                           # ignition temperature , K   Rotten
        self.tchar = 650.0                                              # char temperature , K
        self.ash = 0.050000000000000003                                 # mineral content , fraction dry mass
        self.ComEffFla = 0.97                                           # combustion efficiency, flaming
        self.ComEffSmo = 0.67                                           # combustion efficiency, smoldering
        self.ch2o = 4186.0                                              # specific heat capacity of water , J / kg K 
        self.hs_maxload60 = 10                                          # max herb and shrub consumed in 60 seconds
        self.hs_maxload15 = self.hs_maxload60/4                         # max herb and shrub consumed in 15 seconds
        
        
        
class FuelComponent: 
    def __init__(self):
        self.ak =     0.0                                               # dimensionless parameter that scales the planform area of a particle to its area of influence
        self.wdry =   0.0                                               # ovendry mass loading , kg / sq m
        self.fmois =  0.0                                               # moisture content , fraction dry mass
        self.dendry = 0.0                                               # ovendry mass density , kg / cu m
        self.sigma =  0.0                                               # surface to volume ratio , 1 / m                                            
        self.alfa =   0.0                                               # dry thermal diffusivity of component , sq m / s
        self.tpig =   0.0                                               # ignition temperature , K
        self.flit =   0.0                                               # fraction of each component currently alight
        self.fout =   0.0                                               # fraction of each component currently alight
        self.fint =   0.0                                               # correction to fi to compute local intensity that may be different due to k burning
        self.area =   0.0                                               # surface area of larger component
        self.work =   0.0                                               # workspace array
        self.key = 0
                                             

                               
        self.htval =  0.0                                               # heat of combustion J/kg
        self.condry = 0.133                                             # thermal conductivity W / m  K , ovendry 
               
sim_params = GlobalStatic()
#data associated with a fuel pairing
class ComponentInteraction:
    def __init__(self):
        
        self.xmat   = np.zeros(sim_params.MAXKL)
        self.tdry   = np.full(sim_params.MAXKL, 1.0e30)          # time of drying start of the larger of each fuel component pair
        self.tign   = np.full(sim_params.MAXKL, 1.0e30)           # ignition time for the larger of each fuel component pair
        self.tout   = np.full(sim_params.MAXKL, 1.0e30)          # burnout time of larger component of pairs
        self.WOO    = np.zeros(sim_params.MAXKL)           # initial dry loading by interaction pairs
        self.wodot  = np.zeros(sim_params.MAXKL)           # dry loading loss rate for larger of pair
        self.diam   = np.zeros(sim_params.MAXKL)           # initial diameter , m [ by interaction pairs ]
        self.ddot   = np.zeros(sim_params.MAXKL)           # diameter reduction rate , larger of pair , m / s
        self.qcum   = np.zeros(sim_params.MAXKL)           # cumulative heat input to larger of pair , J / sq m
        self.tcum   = np.zeros(sim_params.MAXKL)           # cumulative temp integral for qcum ( drying )
        self.acum   = np.zeros(sim_params.MAXKL)           # heat pulse area for historical rate averaging
        self.qdot   = np.zeros((sim_params.MAXKL, sim_params.MXSTEP))           # history ( post ignite ) of heat transfer rate to the larger of component pair , W / sq m

    def __str__(self):
        return f'xmat:{str(self.xmat):s}\ntdry:{str(self.tdry):s}tign{str(self.tign):s}\ntout:{str(self.tout):s}\nWOO:{str(self.WOO):s}:\nwodot:{str(self.con_rate):s}\ndiam:{str(self.diam):s}\nddot:{str(self.ddot):s}\nqcum:{str(self.qcum):s}\ntcum:{str(self.tcum):s}\nacum:{str(self.acum):s}\nqdot:{str(self.qdot):s}'
    
                                            
class SigmaVals:
    # surface area to volume ratios for different woody fuel sizes and litter,
    # default values provided
    def __init__(self):
        self.e_SURat_Lit      = 8200
        self.e_SURat_DW1      = 1480.0
        self.e_SURat_DW10     = 394.00000000000006
        self.e_SURat_DW100    = 104.99999999999999
        self.e_SURat_DWk_3_6  = 39.400001525878906
        self.e_SURat_DWk_6_9  = 21.9
        self.e_SURat_DWk_9_20 = 12.699999809265137
        self.e_SURat_DWk_20   = 5.9099998474121094
                                                 
                                                                                             
  
# data structure for intermidiary/per time step consumption data
# the python version of the cpp ES structure
class Consumption:
    def __init__(self):
        self.fi_fudgefac1 = 0  #fudge factors that save wodot that start trashes
        self.fi_fudgefac2 = 0  #fudge factors that save wodot that start trashes
        
        self.cr_BrnIg = ""              # YES or NO, is the model ignited under current conditions
        
        self.d_cn_duff = 0              # duff consumed each timestep
        self.d_cn_canopy = 0            # canopy fuels consumed each timestep,
        self.d_cn_HS = 0                # herb, shrub consumed each timestep
        self.d_cn_Lit = 0               # litter consumed each timestep
        self.d_cn_1Hr = 0               # 1h woody fuels consumed each timestep
        self.d_cn_10Hr = 0              # 10h woody fuels consumed each timestep
        self.d_cn_100Hr = 0             # 100h woody fueld consumed each timestep
        self.d_cn_1kHr = 0              # 1000h woody fuels consumed each timestep, smolder and flame
        
        self.d_cn_LitSmoPerCent =  0    # percent of litter that was smoldering this timestep, 0 or 1)
        self.d_cn_1HrSmoPerCent = 0     # percent of 1h that was smoldering this timestep, 0 or 1)
        self.d_cn_10HrSmoPerCent = 0    # percent of 10h that was smoldering this timestep, 0 or 1)
        self.d_cn_100HrSmoPerCent = 0   # percent of 100h that was smoldering this timestep, 0 or 1)
        self.d_cn_1kSmoPerCent = 0      # percent of 1000h that was smoldering this timestep, 0 to 100)
        self.d_cn_SmoConPC = 0          # percent of all woody and litter consumed by smoldering this timestep
        self.d_cn_1kHrFla = 0           # percent of 1k h fuels consumed by flaming this timestep
        self.af_TPA = 0
        self.d_FlaCon = 0               # flaming consumed this timestep
        self.d_FlaDur = 0               # flaming duration
        self.d_SmoCon = 0               # smoldering consumed this timestep
        self.d_SmoDur = 0               # smoldering duration
        self.dN_FlaCon = 0              # flaming consumed total
        self.dN_SmoCon = 0              # smoldering consumed total
        self.gf_TotConTPA = 0
        self.d_DuffCon = 0              # duff consumed this timestep  
        self.d_HSFBCon = 0              # herb,shrub,foliage, branch consumed this time step
        self.dN_DuffCon = 0             # duff consumed total
        self.dN_HSFBCon = 0             # herb,shrub,foliage, branch consumed total
        self.d_pcSmo = 0                # percent of Wood/Litter load that was consumed by smoldering
        self.f_Fla1k = 0
        self.f_FlaWL = 0
        self.f_Smo1k = 0
        self.f_SmoWL = 0

        
        self.SFI_conFM = 0 # for SFI, amount herb/shrub comsumed in first minute (HSBI_FirstMinute)
        self.SFI_conN = 0  # for SFI, amount herb/shrub consumed next (HSBI_Next)
        self.SFI_HSFI = 0  #FI for herb/shrub in SFI (HSBI_Next)
        self.SFI_gfbox = 0  #gf_box in SFI
        
        self.dr_Lst = np.zeros(sim_params.MAXNO)
        self.dr_Cur = np.zeros(sim_params.MAXNO)
        self.dr_Dif = np.zeros(sim_params.MAXNO)
        self.dr_Done = np.zeros(sim_params.MAXNO)
        self.dr_DD = np.zeros(sim_params.MAXNO)
        self.all_consumption = np.zeros((3001,sim_params.MAXNO))




#class HSFBDCon:
#    def __init__(self):
#        self.f_HerPer = 0  # Percent Amount Herb Consumed
#        self.i_HerPerEqu = 0
#        self.f_HerPost = 0
#        self.f_HerCon = 0
#        self.f_ShrPer = 0  # Percent Amount Shrub Consumed
#        self.i_ShrPerEqu = 0
#        self.f_ShrPost = 0
#        self.f_ShrCon = 0
#        self.f_BraPer = 0  # Percent Amount Branch Consumed
#        self.f_BraPost = 0
#        self.f_BraCon = 0
#        self.f_FolPer = 0  # Percent Amount Foliage Consumed
#        self.f_FolPost = 0
#        self.f_FolCon = 0
#        self.f_DufPer = 0  # Percent Amount Consumed
#        self.i_DufPerEqu = 0
#        self.f_DufRed = 0  # How many inches of duff get removed
#        self.f_DufPost = 0
#        self.f_DufCon = 0
#        self.i_RedEqu = 0 
#        self.i_LitEqu = 0
#        self.f_PerLit = 0 #Percent Litter Consumed
#        self.f_MSEPer = 0
#        self.i_MSEEqu = 0
#

# data structure for Emissions that gets updated every timestep
# Emission are in g/sq m, Gram per Square meter
# Kilowatts per square meter
class Emission:
    def __init__(self):


        # Emissions at each timestep combined flaming + smoldering
        self.d_PM25 = 0
        self.d_PM10 = 0
        self.d_CH4 = 0
        self.d_CO2 = 0
        self.d_CO = 0
        self.d_NOX = 0
        self.d_SO2 = 0

        self.d_PM25F = 0  # Flaming Emissions at each time step
        self.d_CH4F = 0
        self.d_COF = 0
        self.d_CO2F = 0
        self.d_PM10F = 0
        self.d_NOXF = 0
        self.d_SO2F = 0

        self.d_PM25S = 0  # Smoldering Emissions at each time step
        self.d_CH4S = 0  # THIS INCLUDES DUFF
        self.d_COS = 0
        self.d_CO2S = 0
        self.d_PM10S = 0
        self.d_NOXS = 0
        self.d_SO2S = 0

        self.d_PM25S_Duff = 0  # Smoldering Duff - Only
        self.d_CH4S_Duff = 0
        self.d_COS_Duff = 0
        self.d_CO2S_Duff = 0
        self.d_PM10S_Duff = 0
        self.d_NOXS_Duff = 0
        self.d_SO2S_Duff = 0

        # running totals
        self.dN_PM25F = 0  # Flame Totals
        self.dN_CH4F = 0
        self.dN_COF = 0
        self.dN_CO2F = 0
        self.dN_PM10F = 0
        self.dN_NOXF = 0
        self.dN_SO2F = 0

        self.dN_PM25S = 0  # Smoldering Totals
        self.dN_CH4S = 0
        self.dN_COS = 0
        self.dN_CO2S = 0
        self.dN_PM10S = 0
        self.dN_NOXS = 0
        self.dN_SO2S = 0

        self.dN_PM25S_Duff = 0  # Smoldering Duff - Only
        self.dN_CH4S_Duff = 0
        self.dN_COS_Duff = 0
        self.dN_CO2S_Duff = 0
        self.dN_PM10S_Duff = 0
        self.dN_NOXS_Duff = 0
        self.dN_SO2S_Duff = 0

        self.dN_Cnt = 0


# data structure for consumption outputs
class ConOutput:
    def __init__(self):
        
        self.final_dict = {}
        # All fuel loads are in Tons Per Acre

        self.f_LitPre = 0  # Preburn loading
        self.f_LitCon = 0  # Consumed amount
        self.f_LitPos = 0  # Post burn loading (remaining load)
        self.f_LitPer = 0  # percent of load consumed
        self.f_LitEq = 0

        self.f_DW1Pre = 0
        self.f_DW1Con = 0
        self.f_DW1Pos = 0
        self.f_DW1Per = 0

        self.f_DW10Pre = 0
        self.f_DW10Con = 0
        self.f_DW10Pos = 0
        self.f_DW10Per = 0

        self.f_DW100Pre = 0
        self.f_DW100Con = 0
        self.f_DW100Pos = 0
        self.f_DW100Per = 0

        self.f_DW1kPre = 0  # Pre fire load
        self.f_DW1kCon = 0  # Consumed amount
        self.f_DW1kPos = 0  # Post Fire Remaining load
        self.f_DW1kPer = 0  # Percent Pre Load was reduced by

        # Duff
        self.f_DufPre = 0
        self.f_DufCon = 0
        self.f_DufPos = 0
        self.f_DufPer = 0
        self.f_DufEq = 0
        self.f_DufRed = 0
        #herb
        self.f_HerPre = 0
        self.f_HerCon = 0
        self.f_HerPos = 0
        self.f_HerPer = 0
        self.f_HerEq = 0
        # Shrub
        self.f_ShrPre = 0
        self.f_ShrCon = 0
        self.f_ShrPos = 0
        self.f_ShrPer = 0
        self.f_ShrEq = 0
        # Foliage
        self.f_FolPre = 0
        self.f_FolCon = 0
        self.f_FolPos = 0
        self.f_FolPer = 0

        # Branch
        self.f_BraPre = 0
        self.f_BraCon = 0
        self.f_BraPos = 0
        self.f_BraPer = 0

        #Canopy
        self.f_CanPre = 0
        self.f_CanCon = 0
        self.f_CanPos = 0 

        # Flame & Smoldering Duration, which is the time step in which the emissions stop (last one) (s).
        self.f_FlaDur = 0
        self.f_SmoDur = 0
        # Total loads consumed in Flaming and Smoldering (Ton/acre)
        self.f_FlaCon = 0  # Total Flame Consumed
        self.f_SmoCon = 0  # Total Smold Consumed


# data struct for emmission outputs
class EmiOutput:
    def __init__(self):
        self.f_PM10F = 0  # Flaming
        self.f_PM25F = 0
        self.f_CH4F = 0
        self.f_COF = 0
        self.f_CO2F = 0
        self.f_NOXF = 0
        self.f_SO2 = 0
        self.f_PM10S = 0  # Smoldering
        self.f_PM25S = 0
        self.f_CH4S = 0
        self.f_COS = 0
        self.f_CO2S = 0
        self.f_NOXS = 0
        self.f_SO2S =0
        self.f_PM10S_Duff = 0  # Smoldering
        self.f_PM25S_Duff = 0
        self.f_CH4S_Duff = 0
        self.f_COS_Duff = 0
        self.f_CO2S_Duff = 0
        self.f_NOXS_Duff = 0
        self.f_SO2S_Duff = 0
        
class EmissionFactor:
    # emission factors
    def __init__(self):
        fuel_component = GlobalStatic()
        self.d_duff_ef = 0
        self.d_flame_ef = 0
        self.d_smolder1k_ef = 0
        self.d_pm25f = 67.4 - fuel_component.ComEffFla * 66.8
        self.d_pm25s = 67.4 - fuel_component.ComEffSmo * 66.8  
        self.d_ch4f = 42.7 - fuel_component.ComEffFla * 43.2  
        self.d_ch4s = 42.7 - fuel_component.ComEffSmo * 43.2
        self.d_cof = 961 - fuel_component.ComEffFla * 984.0
        self.d_cos = 961 - fuel_component.ComEffSmo * 984.0
        self.d_co2f = fuel_component.ComEffFla * 1833.0
        self.d_co2s = fuel_component.ComEffSmo * 1833.0
        self.d_pm10f = (67.4 - fuel_component.ComEffFla * 66.8 )  * 1.18
        self.d_pm10s = (67.4 - fuel_component.ComEffSmo * 66.8 ) * 1.18
        self.d_noxf = 3.2
        self.d_noxs = 0
        self.d_so2f = 1.0
        self.d_so2s = 1.0

class Expanded_EmissionFactor:
    # emission factors
    def __init__(self):
        self.gf_fPM25 = 0
        self.gf_sPM25 = 0
        self.gf_fCH4 = 0
        self.gf_sCH4 = 0
        self.gf_fCO = 0
        self.gf_sCO = 0
        self.gf_fCO2 = 0
        self.gf_sCO2 = 0
        self.gf_fPM10 = 0
        self.gf_sPM10 = 0
        self.gf_fNOX = 0
        self.gf_sNOX = 0
        self.gf_fSO2 = 0
        self.gf_sSO2 = 0

        self.gf_dPM25 = 0
        self.gf_dCH4 = 0
        self.gf_dCO = 0
        self.gf_dCO2 = 0
        self.gf_dPM10 = 0
        self.gf_dNOX = 0
        self.gf_dSO2 = 0

        self.PM25 = 0
        self.CH4 = 0
        self.CO = 0
        self.CO2 = 0
        self.PM10 = 0
        self.NOX = 0
        self.SO2 = 0

        self.ex_CO2 = 0
        self.ex_CO = 1
        self.ex_CH4 = 2
        self.ex_NOX = 3
        self.ex_SO2 = 4
        self.ex_PM25 = 5
        self.ex_PM10 = 6

        self.cr_GrpNum = 0
        self.cr_CovTyp = 0
        self.cr_Type = 0
        self.aiS_Def = 0
        self.cr_Name = 0
        self.ef_Factor = 0
        self.cr_Code = 0

class e_expEF(Enum):
    RSC = "RSC"  #residual smoldering
    Woody = "Woody"
    STFS = "STFS" #Short-term flaming and smoldering emissions
    DuffRSC = "DuffRSC"  # duff residual smoldering component emissions
    CWDRSC = "CWDRSC"   #coarse woody debris residual smoldering component emissions 
    DefFlaGrp = "3"
    DefDufGrp = "8"
    DefSmoGrp = "7"