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


class e_Season(Enum):
    # seasons
    No_Season = ""
    Winter = "Winter"
    Spring = "Spring"
    Summer = "Summer"
    Fall = "Fall"


class e_Region(Enum):
    # regions
    No_Region = ""
    SouthEast = "South East"
    InteriorWest = "Interior West"
    PacificWest = "Pacific West"
    NorthEast = "North East"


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


class FuelloadInput: #PointStatic
    def __init__(self):
        # fuel load inputs for burnup from the FCCS fuelbed data
        self.fuelbed_index = 0
        self.s_ID = ""  # Fuelbed num-name
        self.f_Lit = 0  # Litter
        self.f_DW1 = 0  # 1 Hr, 0->1/4 inch
        self.f_DW10 = 0  # 10 Hr, 1/4 -> 1 inch
        self.f_DW100 = 0  # 100 Hr, 1 -> 3 inch

        self.f_LitMoi = 0  # Lit Moist, only use for Cov Typ Grp CoastPln

        self.f_Snd_DW6 = 0  # Large Wood Sound 1000 Hr ,6,9 & 20+ size classes
        self.f_Snd_DW9 = 0
        self.f_Snd_DW20 = 0
        self.f_Rot_DW6 = 0  # Large Wood Rotten 1000 Hr
        self.f_Rot_DW9 = 0
        self.f_Rot_DW20 = 0
        # fuel load inputs for non burnup calc
        self.f_CroFol = 0  # Crown Foliage Load
        self.f_CroBra = 0  # Crown Branch Load
        self.f_Herb = 0  # Herb Load
        self.f_Shrub = 0  # Shrub Load
        self.f_Duff = 0  # Duff Load
        self.f_DuffDepth = 0  # Depth

        # these fields are populated by HSF_Mng
        self.region = e_Region.No_Region  # region
        self.season = e_Season.No_Season  # season
        self.fuelcat = e_FuelCat.No_Cat
        self.covergroup = e_Covergroup.CGNone  # covergroup

    # class methods
    # check if value is valid and if so set as self.inputname, otherwise log error code
    # TODO add limit checks in class methods
    def set_s_ID(self, value):
        self.s_ID = value

    def set_f_Lit(self, value):
        self.f_Lit = float(value)

    def set_f_DW1(self, value):
        if 0 <= float(value) <= 0.25:
            self.f_DW1 = float(value)
        else:
            logging.warning("f_DW1 must be between 0 and 0.25")

    def set_f_DW10(self, value):
        if 0.25 <= float(value) <= 1.0:
            self.f_DW10 = float(value)
        else:
            logging.warning("f_DW10 must be between 0.25 and 1")
    
    def set_f_DW100(self, value):
        if 1 <= float(value) <= 3.0:
            self.f_DW100 = float(value)
        else:
            logging.warning("f_DW100 must be between 1 and 3")

    def set_f_LitMoi(self, value):
        if 1.0 <= float(value) <= 100.0:
            self.f_LitMoi = float(value)
        else:
            logging.warning("f_LitMoi must be between 1.0 and 100.0")

    def set_f_Snd_DW6(self, value):
        self.f_Snd_DW6 = float(value)

    def set_f_Snd_DW9(self, value):
        self.f_Snd_DW9 = float(value)

    def set_f_Snd_DW20(self, value):
        self.f_Snd_DW20 = float(value)

    def set_f_Rot_DW6(self, value):
        self.f_Rot_DW6 = float(value)

    def set_f_Rot_DW9(self, value):
        self.f_Rot_DW9 = float(value)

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
        if 0.446 <= float(value) <= 356.78:
            self.f_Duff = float(value)
        else:
            logging.warning("f_Duff must be between 0.446 and 356.78")

    def set_f_Depth(self, value):  # 0-999
        if 0 <= float(value) <= 999:
            self.f_Depth = float(value)
        else:
            logging.warning("f_Depth must be between 0 and 999")

    def set_region(self, lat, lon):
        fofem_regions_shp = 'tests/SpatialFOFEM/FOFEMregions/FOFEM_regions-polygon.shp'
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
        self.fuel_moisture = 0
        self.duff_moisture = 0                                          # Duff moisture, Limits 10 -> 197.2 
        self.f_MoistDW1000 = 0                                          # moisture of 1000h down woody fuel
        self.f_MoistDW100 = 0                                           # moisture of 100h down woody fuel
        self.f_MoistDW10 = 0                                            # mositure of 10h down woody fuel
        self.f_MoistDW1 = 0                                             # moisture of 1h down woody fuel
        self.fi = 50                                                    # fire intensity
        self.ti = 0.0                                                   # time of ignition
        self.u = 0.0                                                    # mean horizontal windspeed
        self.d = 0.0                                                    # fuelbed depth
        self.tamb = 0.0                                                 # ambient temperature
        self.wdf = 0.0                                                  # Duff Dry Weight kilograms per cubic meter
        self.dfm = 0.0                                                  # Duff Moisture - decial percent, 0 -> 1.96 
        self.r0 = 1.83                                                  # minimum value of mixing parameter
        self.dr = 0.40                                                  # max - min value of mixing parameter
        self.f_Pc_CroBrn = 0  
        
    def set_fuel_moisture(self, value):
        self.fuel_moisture = value
    
    def set_u(self, value):
        self.u = value
        
    def set_tamb(self, value):
        self.tamb = value
        
    def set_f_Pc_CroBrn(self, value):
        self.f_Pc_CroBrn = value


    
class GlobalStatic:
    def __init__(self):
        #simulation parameters
        self.MAXNO = 20  # Max number of fuel loadings allowed
        self.l_MAX_TIMES = 3000                                         # maximum number iterations burnup does, default 3000  
        self.f_TIMESTEP = 15                                            # time step for integration of burning rates.                 
        self.MAXKL = round(self.MAXNO * (self.MAXNO + 1) / 2 + self.MAXNO)
        self.MXSTEP = 20                                                # max dimension of historical sequences
        self.number = 0                                                 # number of fuel componants
        self.ntimes = 0                                                 # number of iterations
        self.dt = 0.0                                                   # change in time
        self.tpdry = 353.0                                              # temperature ( all components ) start drying ( K )
        self.gf_CriInt = 15                                             # fire intensity that decides smoldering vs flaming
        
        self.e_small = 1e-8                                             # lower fuel load limit
        self.e_big = 1e6
        self.fimin = 0.1 
        
        self.htval = 18600.0                                            # low heat of combustion , J / kg
        self.Snd_dendry = 513.0                                         # ovendry mass density, kg/cum Sound
        self.Rot_dendry = 224.0                                         # ovendry mass density, kg/cum Rotten
        self.cheat = 2750.0                                             # specific heat capacity (J / K) / kg dry mass
        self.condry = 0.133                                             # thermal conductivity W / m  K , ovendry
        self.Snd_tpig = 327.0                                           # ignition temperature , K   Sound
        self.Rot_tpig = 302.0                                           # ignition temperature , K   Rotten
        self.tchar = 377.0                                              # char temperature , K
        self.ash = 0.05                                                 # mineral content , fraction dry mass
        self.ComEffFla = 0.97                                           # combustion efficiency, flaming
        self.ComEffSmo = 0.67                                           # combustion efficiency, smoldering
        self.tpig_adj = 273                                             # adjustment factor for tpig
        self.tchar_adj = 273                                            # adjustment factor for tchar
        self.ch2o = 4186.0                                              # specific heat capacity of water , J / kg K 
        
    def set_number(self, value):
        self.number = value
    
    def set_f_TIMESTEP(self, value):
        self.f_TIMESTEP = value
        
    def set_ntimes(self, value):
        self.ntimes = value
        
        
        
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
        self.htval =  0.0                                               # heat of combustion J/kg
        self.condry = 0.133                                             # thermal conductivity W / m  K , ovendry 
          
                                  
sim_params = GlobalStatic()
#data associated with a fuel pairing
class ComponentInteraction:
    def __init__(self):
        self.xmat   = np.zeros(sim_params.MAXNO*(sim_params.MAXNO +1)//2)
        self.tdry   = [1.0e30]*(sim_params.MAXNO*(sim_params.MAXNO +1)//2)          # time of drying start of the larger of each fuel component pair
        self.tign   = [1.0e30]*(sim_params.MAXNO*(sim_params.MAXNO +1)//2)           # ignition time for the larger of each fuel component pair
        self.tout   = [1.0e30]*(sim_params.MAXNO*(sim_params.MAXNO +1)//2)          # burnout time of larger component of pairs
        self.WOO    = np.zeros(sim_params.MAXNO*(sim_params.MAXNO +1)//2)           # initial dry loading by interaction pairs
        self.wodot  = np.zeros(sim_params.MAXNO*(sim_params.MAXNO +1)//2)           # dry loading loss rate for larger of pair
        self.diam   = np.zeros(sim_params.MAXNO*(sim_params.MAXNO +1)//2)           # initial diameter , m [ by interaction pairs ]
        self.ddot   = np.zeros(sim_params.MAXNO*(sim_params.MAXNO +1)//2)           # diameter reduction rate , larger of pair , m / s
        self.qcum   = np.zeros(sim_params.MAXNO*(sim_params.MAXNO +1)//2)           # cumulative heat input to larger of pair , J / sq m
        self.tcum   = np.zeros(sim_params.MAXNO*(sim_params.MAXNO +1)//2)           # cumulative temp integral for qcum ( drying )
        self.acum   = np.zeros(sim_params.MAXNO*(sim_params.MAXNO +1)//2)           # heat pulse area for historical rate averaging
        self.qdot   = np.zeros((sim_params.MAXNO*(sim_params.MAXNO +1)//2, sim_params.MXSTEP))           # history ( post ignite ) of heat transfer rate to the larger of component pair , W / sq m

    def __str__(self):
        return f'xmat:{str(self.xmat):s}\ntdry:{str(self.tdry):s}tign{str(self.tign):s}\ntout:{str(self.tout):s}\nWOO:{str(self.WOO):s}:\nwodot:{str(self.wodot):s}\ndiam:{str(self.diam):s}\nddot:{str(self.ddot):s}\nqcum:{str(self.qcum):s}\ntcum:{str(self.tcum):s}\nacum:{str(self.acum):s}\nqdot:{str(self.qdot):s}'
    
                                            
class SigmaVals:
    # surface area to volume ratios for different woody fuel sizes and litter,
    # default values provided
    def __init__(self):
        self.e_SURat_Lit      = 8200
        self.e_SURat_DW1      = 1480.0
        self.e_SURat_DW10     = 394.0
        self.e_SURat_DW100    = 105.0
        self.e_SURat_DWk_3_6  = 39.4
        self.e_SURat_DWk_6_9  = 21.9
        self.e_SURat_DWk_9_20 = 12.7
        self.e_SURat_DWk_20   = 5.91


class EmissionFactor:
    # emission factors
    def __init__(self):
        self.d_duff_ef = 0
        self.d_flame_ef = 0
        self.d_smolder1k_ef = 0
        self.d_pm25f = 0
        self.d_pm25s = 0
        self.d_ch4f = 0
        self.d_ch4s = 0
        self.d_cof = 0
        self.d_cos = 0
        self.d_co2f = 0
        self.d_co2s = 0
        self.d_pm10f = 0
        self.d_pm10s = 0
        self.d_noxf = 0
        self.d_noxs = 0
        self.d_so2f = 0
        self.d_so2s = 0

    def set_d_duff_ef(self, value):
        self.d_duff_es = float(value)

    def set_d_flame_ef(self, value):
        self.d_flame_es = float(value)

    def set_d_smolder1k_ef(self, value):
        self.d_smolder1k_es = float(value)

    def set_d_pm25f(self, value):
        fuel_component = FuelComponent()
        self.d_pm25f = 67.4 - fuel_component.e_ComEffFla * 66.8  # Emission Factors

    def set_d_pm25s(self, value):
        fuel_component = FuelComponent()
        self.d_pm25s = 67.4 - fuel_component.e_ComEffSmo * 66.8  

    def set_d_ch4f(self, value):
        fuel_component = FuelComponent()
        self.d_ch4f = 42.7 - fuel_component.e_ComEffFla * 43.2  

    def set_d_ch4s(self, value):
        fuel_component = FuelComponent()
        self.d_ch4s = 42.7 - fuel_component.e_ComEffSmo * 43.2

    def set_d_cof(self, value):
        fuel_component = FuelComponent()
        self.d_cof = 961 - fuel_component.e_ComEffFla * 984.0

    def set_d_cos(self, value):
        fuel_component = FuelComponent()
        self.d_cos = 961 - fuel_component.e_ComEffSmo * 984.0

    def set_d_co2f(self, value):
        fuel_component = FuelComponent()
        self.d_co2f = fuel_component.e_ComEffFla * 1833.0

    def set_d_co2s(self, value):
        fuel_component = FuelComponent()
        self.d_co2s = fuel_component.e_ComEffSmo * 1833.0

    def set_d_pm10f(self, value):
        fuel_component = FuelComponent()
        self.d_pm10f = (67.4 - fuel_component.e_ComEffFla) * 66.8  * 1.18

    def set_d_pm10s(self, value):
        fuel_component = FuelComponent()
        self.d_pm10s = (67.4 - fuel_component.e_ComEffSmo * 66.8 ) * 1.18

    def set_d_noxf(self, value):
        self.d_noxf = 3.2  # NOX & SO2 emission factors

    def set_d_noxs(self, value):
        self.d_noxs = 0

    def set_d_so2f(self, value):
        self.d_so2f = 1.0

    def set_d_so2s(self, value):
        self.d_so2s = 1.0
                                                 
                                                                                              # Percent of Crown that burns 0 -> 100 whole num

    def set_duff_moisture(self, value):
        if 10 <= float(value) <= 197.2:
            self.duff_moisture = float(value)
        else:
            logging.warning("duff_moisture must be between 10 and 197.2")

    def set_f_MoistDW10(self, value):
        if 3 <= float(value) <= 298:
            self.f_MoistDW10 = float(value)
        else:
            logging.warning("f_MoistDW10 must be between 3 and 298")

    def set_f_MoistDW1000(self, value):
        if 1 <= float(value) <= 300:
            self.f_MoistDW1000 = float(value)
        else:
            logging.warning("f_MoistDW1000 must be between 1 and 300")

    def set_f_Pc_CroBrn(self, value):
        if 0 <= float(value) <= 100:
            self.f_Pc_CroBrn = float(value)
        else:
            logging.warning("f_Pc_CroBrn must be between 0 and 100")
 
    def set_dfm(self, value):
        if 0 <= float(value) <= 1.96:
            self.dfm = float(value)
        else:
            logging.warning("dfm must be between 0 and 1.96")
  
# data structure for intermidiary/per time step consumption data
# the python version of the cpp ES structure
class Consumption:
    def __init__(self):
        self.cr_BrnIg = ""  # YES or NO, is the model ignited under current conditions
        self.timestep = 0
        self.dN_count = 0
        self.d_DuffCon = 0  # duff consumed per timestep
        self.d_HSt = 0  #  before being converted: herb, shrub, foliage consumed per timestep 
        self.SFI_conFM = 0 # for SFI, amount herb/shrub comsumed in first minute (HSBI_FirstMinute)
        self.SFI_conN = 0  # for SFI, amount herb/shrub consumed next (HSBI_Next)
        self.SFI_HSFI = 0  #FI for herb/shrub in SFI (HSBI_Next)
        self.SFI_gfbox = 0  #gf_box in SFI
        self.d_HSFBCon = 0  # herb, shrub, foliage consumed per timestep
        self.d_cn_Lit = 0  # litter consumed per timestep
        self.d_cn_1Hr = 0  # 1h woody fuels consumed per timestep
        self.d_cn_10Hr = 0  # 10h woody fuels consumed per timestep
        self.d_cn_100Hr = 0  # 100h woody fueld consumed per timestep
        self.d_cn_1kHr = 0  # 1000h woody fuels consumed per timestep, smolder and flame
        self.d_cn_LitSmoPerCent = (
            0  # percent of above consumed fuel that was smoldering this timestep, 0 or 1
        )
        self.d_cn_1HrSmoPerCent = (
            0  # percent of above consumed fuel that was smoldering this timestep, 0 or 1
        )
        self.d_cn_10HrSmoPerCent = (
            0  # percent of above consumed fuel that was smoldering this timestep, 0 or 1
        )
        self.d_cn_100HrSmoPerCent = (
            0  # percent of above consumed fuel that was smoldering this timestep, 0 or 1
        )
        self.d_cn_1kSmoPerCent = (
            0  # percent of above consumed fuel that was smoldering this timestep, 0 to 100
        )
        self.d_cn_SmoConPC = 0  # percent of all woody and litter consumed by smoldering this timestep
        self.d_cn_1kHrFla = 0  # percent of 1k h fuels consumed by flaming this timestep
        self.d_cn_1kHrSmo = 0  # percent of 1k h fuels consumed by smoldering this timestep
        self.d_rm_Lit = 0  # remaining litter fuel load at this time step
        self.d_rm_1Hr = 0  # remaining 1 h fuel load at this time step
        self.d_rm_10Hr = 0  # remaining 10h fuel load at this time step
        self.d_rm_100Hr = 0  # remaining 100h fuel load at this time step
        self.d_rm_1kHr = 0  # remaining 1000h fuel load at this time step
        self.dN_FlaCon = 0  # flaming consumed total
        self.dN_SmoCon = 0  # smoldering consumed total
        self.dN_DuffCon = 0  # duff consumption total
        self.dN_HSFBCon = 0  # herb shr fol bra consumption total
        self.d_FlaCon = 0  # flaming total for timestep
        self.d_SmoCon = 0  # smoldering total for timestep
        self.f_pcSmo = 0  # percent smoldering
        self.ad_Duf_ConTot = 0  # running total of duff availible for consumption
        self.dr_Lst = 0
        self.dr_Cur = 0
        self.dr_Dif = 0
        self.dr_Done = 0
        self.dr_DD = 0

class HSFBDCon:
    def __init__(self):
        self.f_HerPer = 0  # Percent Amount Herb Consumed
        self.i_HerPerEqu = 0
        self.f_HerPost = 0
        self.f_HerCon = 0
        self.f_ShrPer = 0  # Percent Amount Shrub Consumed
        self.i_ShrPerEqu = 0
        self.f_ShrPost = 0
        self.f_ShrCon = 0
        self.f_BraPer = 0  # Percent Amount Branch Consumed
        self.f_BraPost = 0
        self.f_BraCon = 0
        self.f_FolPer = 0  # Percent Amount Foliage Consumed
        self.f_FolPost = 0
        self.f_FolCon = 0
        self.f_DufPer = 0  # Percent Amount Consumed
        self.i_DufPerEqu = 0
        self.f_DufRed = 0  # How many inches of duff get removed
        self.f_DufPost = 0
        self.f_DufCon = 0
        self.i_RedEqu = 0 
        self.i_LitEqu = 0
        self.f_PerLit = 0 #Percent Litter Consumed
        self.f_MSEPer = 0
        self.i_MSEEqu = 0


# data structure for Emissions that gets updated every timestep
# Emission are in g/sq m, Gram per Square meter
# Kilowatts per square meter
class Emission:
    def __init__(self):
        self.dN_Cnt = 0  # count

        # amounts at each timestep
        self.f_PM25 = 0
        self.f_PM10 = 0
        self.f_CH4 = 0
        self.f_CO2 = 0
        self.f_CO = 0
        self.f_NOX = 0
        self.f_SO2 = 0

        self.f_PM25F = 0  # Flame Totals
        self.f_CH4F = 0
        self.f_COF = 0
        self.f_CO2F = 0
        self.f_PM10F = 0
        self.f_NOXF = 0
        self.f_SO2F = 0

        self.f_PM25S = 0  # Smoldering Totals
        self.f_CH4S = 0  # THIS INCLUDES DUFF
        self.f_COS = 0
        self.f_CO2S = 0
        self.f_PM10S = 0
        self.f_NOXS = 0
        self.f_SO2S = 0

        self.f_PM25S_Duff = 0  # Smoldering Duff - Only
        self.f_CH4S_Duff = 0
        self.f_COS_Duff = 0
        self.f_CO2S_Duff = 0
        self.f_PM10S_Duff = 0
        self.f_NOXS_Duff = 0
        self.f_SO2S_Duff = 0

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


# data structure for consumption outputs
class ConOutput:
    def __init__(self):
        # All fuel loads are in Tons Per Acre
        self.i_LitEqu = 0  # Litter   -   Equation used to perform calc
        self.f_LitPre = 0  # Preburn loading
        self.f_LitCon = 0  # Consumed amount
        self.f_LitPos = 0  # Post burn loading (remaining load)
        self.f_LitPer = 0  # percent of load consumed
        self.i_DW1Equ = 0  # 1 Hour  0->1/4 inch
        self.f_DW1Pre = 0
        self.f_DW1Con = 0
        self.f_DW1Pos = 0
        self.f_DW1Per = 0
        self.i_DW10Equ = 0  # 0 Hour  1/4 -> 1 inch
        self.f_DW10Pre = 0
        self.f_DW10Con = 0
        self.f_DW10Pos = 0
        self.f_DW10Per = 0
        self.i_DW100Equ = 0  # 100 Hour 1 -> 3 inch
        self.f_DW100Pre = 0
        self.f_DW100Con = 0
        self.f_DW100Pos = 0
        self.f_DW100Per = 0
        # 3+ Down wood combined totals
        self.i_Snd_DW1kEqu = 0  # Equation number
        self.f_Snd_DW1kPre = 0  # Pre fire load
        self.f_Snd_DW1kCon = 0  # Consumed amount
        self.f_Snd_DW1kPos = 0  # Post Fire Remaining load
        self._Snd_DW1kPer = 0  # Percent Pre Load was reduced by
        self._Rot_DW1kEqu = 0
        self._Rot_DW1kPre = 0
        self._Rot_DW1kCon = 0
        self._Rot_DW1kPos = 0
        self._Rot_DW1kPer = 0
        # Duff
        self.i_DufEqu = 0
        self.f_DufPre = 0
        self.f_DufCon = 0
        self.f_DufPos = 0
        self.f_DufPer = 0
        self.i_DufDepEqu = 0  # Duff Depth Reduction
        self.f_DufDepPre = 0  # Prefire depth in inches
        self.f_DufDepCon = 0  # inches of depth consumed
        self.f_DufDepPos = 0  # Postfire depth
        self.f_DufDepPer = 0  # what percent was consumed
        self.f_MSEPer = 0  # Mineral Soil Exposer percent
        self.i_MSEEqu = 0  # Equation
        self.i_HerEqu = 0  # Herbaceous
        self.f_HerPre = 0
        self.f_HerCon = 0
        self.f_HerPos = 0
        self.f_HerPer = 0
        # Shrub
        self.i_ShrEqu = 0
        self.f_ShrPre = 0
        self.f_ShrCon = 0
        self.f_ShrPos = 0
        self.f_ShrPer = 0
        # Foliage
        self.i_FolEqu = 0
        self.f_FolPre = 0
        self.f_FolCon = 0
        self.f_FolPos = 0
        self.f_FolPer = 0
        # Branch
        self.i_BraEqu = 0
        self.f_BraPre = 0
        self.f_BraCon = 0
        self.f_BraPos = 0
        self.f_BraPer = 0
        #Canopy
        self.f_CanPre = 0
        self.f_CanCon = 0
        self.f_CanPos = 0
        # totals
        self.f_TotPre = 0
        self.f_TotCon = 0
        self.f_TotPos = 0
        self.f_TotPer = 0
        # 3+ inch wood individual size clasees,
        # for equation nmber see above combined totals
        self.f_S6Pos = 0  # Post burn load
        self.f_S6Con = 0  # Amount Consumed
        self.f_S6Pre = 0  # Pre burn load
        self.f_S6Per = 0  # Percent consumed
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
        # Flame & Smoldering Duration, which is the time step in which the emission finally stop (last one).
        # These are reported back in total seconds
        self.f_FlaDur = 0
        self.f_SmoDur = 0
        # Total loads consumed in Flaming and Smoldering
        # Tons Per Acre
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
        self.f_SO2
        self.f_PM10S = 0  # Smoldering
        self.f_PM25S = 0
        self.f_CH4S = 0
        self.f_COS = 0
        self.f_CO2S = 0
        self.f_NOXS = 0
        self.f_SO2S
        self.f_PM10S_Duff = 0  # Smoldering
        self.f_PM25S_Duff = 0
        self.f_CH4S_Duff = 0
        self.f_COS_Duff = 0
        self.f_CO2S_Duff = 0
        self.f_NOXS_Duff = 0
        self.f_SO2S_Duff = 0
        
        

