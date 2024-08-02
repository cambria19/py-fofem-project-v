import logging
import geopandas as gpd
from enum import Enum
import numpy as np
from shapely.geometry import Point
from py_fofem import utils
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
        return list(map(lambda x: x, e_Covergroup._member_map_))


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
    # duff types
    PeatLow = "PeatLow"
    PeatHigh = "PeatHigh"
    DuffLow = "DuffLow"
    DuffHigh = "DuffHigh"
    none = "none"


class FuelloadInput: 
    def __init__(self):
        # fuel load inputs for burnup from the FCCS fuelbed data
        self.fuelbed_index = 0
        self.fuelbed_id = ""      # Fuelbed num-name
        self.litter = 0           # Litter
        self.dw1 = 0              # 1 Hr, 0->1/4 inch
        self.dw10 = 0             # 10 Hr, 1/4 -> 1 inch
        self.dw100 = 0            # 100 Hr, 1 -> 3 inch
        # Large Wood Sound 1000 Hr divided into further size classes (<= 9", 9-20", >=20") and sound or rotten catagories
        self.dw3_9_sound = 0
        self.dw3_9_rot = 0  
        self.dw9_20_sound = 0
        self.dw9_20_rot = 0
        self.dw20_sound = 0
        self.dw20_rot = 0
        #Non down woody fuel loads
        self.crown_foliage = 0               # Crown Foliage Load
        self.crown_branch = 0                # Crown Branch Load
        self.herb = 0                        # Herb Load
        self.shrub = 0                       # Shrub Load
        self.duff = 0                        # Duff Load
        self.duffdepth = 0                   # Depth
        # Other fuel related descriptors
        self.region = e_Region.No_Region       # region
        self.season = e_Season.No_Season       # season
        self.fuelcat = e_FuelCat.No_Cat        # fuel catagory
        self.covergroup = e_Covergroup.CGNone  # covergroup
        self.dufftype = e_DuffType.none        # duff type

    # class methods
    # check if value is valid and if so set as self.inputname, otherwise log error code
    def set_fuelbed_id(self, value):
        self.fuelbed_id = value

    def set_litter(self, value):
        self.litter = float(value)

    def set_dw1(self, value):
        if value == 0:
            self.dw1 = 0.0000001
        else:
            self.dw1 = float(value)

    def set_dw10(self, value):
        self.dw10 = float(value)
    
    def set_dw100(self, value):
        self.dw100 = float(value)

    def set_dw3_9_sound(self, value):
        self.dw3_9_sound = float(value)

    def set_dw9_20_sound(self, value):
        self.dw9_20_sound = float(value)

    def set_dw20_sound(self, value):
        self.dw20_sound = float(value)

    def set_dw3_9_rot(self, value):
        self.dw3_9_rot = float(value)

    def set_dw9_20_rot(self, value):
        self.dw9_20_rot = float(value)

    def set_dw20_rot(self, value):
        self.dw20_rot = float(value)

    def set_crofol(self, value):
        self.crown_foliage = float(value)

    def set_crobra(self, value):
        self.crown_branch = float(value)

    def set_herb(self, value):
        self.herb = float(value)

    def set_shrub(self, value):
        self.shrub = float(value)

    def set_duff(self, value):
        self.duff = float(value)

    def set_duffdepth(self, value):  # 0-999
        if 0 <= float(value) <= 999:
            self.f_duffdepth = float(value)
        else:
            logging.error("Depth must be between 0 and 999")
        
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

    def set_region(self, lat, lon):
        fofem_regions_shp = 'src/py_fofem/data/FOFEMregions/FOFEM_regions-polygon.shp'
        regions = gpd.read_file(fofem_regions_shp)

        def identify_region(lat,lon, regions):
            point = Point(lon, lat)
            for index, row in regions.iterrows():
                if point.within(row['geometry']):
                    return row['Name']
                
        if utils.validate_coords(lat, lon):
            value = identify_region(lat, lon, regions)
            self.region = e_Region(value)

        
    def set_covergroup(self, value):
        try:
            self.covergroup = e_Covergroup(value)
        except ValueError:
            self.covergroup = e_Covergroup("CGNone")
            logging.warning(
                "Attempted to set an invalid Covergroup Value of " + value + ". Defaulted to CGNone"
            )

    def __str__(self):
        string = "ID: " + self.fuelbed_id + "\n"

        return string
    
class PointDynamic:
    def __init__(self):
        self.fmois_dw1k = 0                                             # moisture of 1000h down woody fuel
        self.fmois_dw100 = 0                                            # moisture of 100h down woody fuel
        self.fmois_dw10 = 0                                             # mositure of 10h down woody fuel
        self.fmois_dw1 = 0                                              # moisture of 1h down woody fuel
        self.fmois_lit = 0                                              # Lit Moist, only use for Cov Typ Grp CoastPln
        self.fmois_duff = 0.0                                           # Duff Moisture - decial percent, 0.1 -> 1.96 
        self.fire_intensity = 50                                        # fire intensity
        self.ti = 60                                                    # time of ignition
        self.u = 0.0                                                    # mean horizontal windspeed
        self.d = 0.3                                                    # fuelbed height
        self.tamb = 21                                                  # ambient temperature
        self.r0 = 1.8300000429153442                                    # minimum value of mixing parameter
        self.dr = 0.40000000596046448                                   # max - min value of mixing parameter
        self.percent_crownburn = 0 

        
        
    def set_fmois_dw1k(self, value):
        if 0.01 <= float(value) <= 3:
            self.fmois_dw1k = float(value)
        else:
            logging.error("1000h fuel moisture must be between 0.01 and 3")
            
            
        
    def set_fmois_dw100(self, value):
        if 0.01 <= float(value) <= 3:
            self.fmois_dw100 = float(value)
        else:
            logging.error("100h fuel moisture must be between 0.01 and 3")
        
    def set_fmois_dw10(self, value):
        if 0.01 <= float(value) <= 2.98:
            self.fmois_dw10 = float(value)
        else:
            logging.error("10h fuel moisture must be between 0.01 and 2.98")
        
    def set_fmois_dw1(self, value):
        if 0.01 <= float(value) <= 1:
            self.fmois_dw1 = value
        else:
            logging.error("1h fuel moisture must be between 0.01 and 1")
        
    def set_fmois_lit(self, value):
        if 0.01 <= float(value) <= 1:
            self.fmois_lit = value
        else:
            logging.error("litter moisture must be between 0.01 and 1")
    
    def set_fmois_duff(self, value):
        if 0.01 <= float(value) <= 1.96:
            self.fmois_duff = float(value)
        else:
            logging.error("duff moisture must be between 0.01 and 1.96")
        
    def set_d(self, value):
        self.d = value
        
    def set_u(self, value):
        self.u = value
        
    def set_tamb(self, value):
        self.tamb = value
        
    def set_percent_crownburn(self, value):
        if 0 <= float(value) <= 100:
            self.percent_crownburn = float(value)
        else:
            logging.error("percent crown burn must be between 0 and 100")


    
class GlobalStatic:
    def __init__(self):
        #simulation parameters
        self.ntimes = 3000                                                      # total number of timesteps to perform - default to max of 3000
        self.maxno = 20                                                         # Max number of fuel loadings allowed           
        self.max_interactions = (self.maxno*(self.maxno +1)//2) + self.maxno    # max size of interaction arrays
        self.maxstep = 20                                                       # max dimension of historical sequences
        self.dry_temp = 353.0                                                   # temperature ( all components ) start drying ( K )
        self.fi_crit = 15                                                       # fire intensity that decides smoldering vs flaming
        self.combustion_heat = 1.86e7                                           # low heat of combustion , J / kg
        self.sound_density = 513.0                                              # ovendry mass density, kg/cum Sound
        self.rot_density = 224.0                                                # ovendry mass density, kg/cum Rotten
        self.dry_htcapacity = 2750.0                                            # specific heat capacity (J / K) / kg dry mass
        self.dry_cond = 0.133                                                   # thermal conductivity W / m  K , ovendry
        self.snd_ignition_temp = 600.0                                          # ignition temperature , K   Sound
        self.rot_ignition_temp = 575.0                                          # ignition temperature , K   Rotten
        self.char_temp = 650.0                                                  # pyrolysis temperature ( K )
        self.ash = 0.05                                                         # mineral content , fraction dry mass
        self.comb_effi_fla = 0.97                                               # combustion efficiency, flaming
        self.comb_effi_smo = 0.67                                               # combustion efficiency, smoldering
        self.h2o_htcapacity = 4186.0                                            # specific heat capacity of water , J / kg K 
        self.vap_heat = 2.177e06                                                # heat of vaporization of water , J / kg
        self.hs_maxload60 = 10                                                  # max herb and shrub consumed in 60 seconds
        self.hs_maxload15 = self.hs_maxload60/4                                 # max herb and shrub consumed in 15 seconds
        self.fi_min = 0.1                                                       # minimum fire intensity required for burning
        self.rindef = 1e30    
        self.cri_int = -1                                                       # negative value indicates emissions calculated by es_calc, positive es_calc_new                                          
        
        
        
class FuelComponent: 
    #fuel component properties
    def __init__(self):
        self.ak =     0.0                  # dimensionless parameter that scales the planform area of a particle to its area of influence
        self.wdry =   0.0                  # ovendry mass loading , kg / sq m
        self.fmois =  0.0                  # moisture content , fraction dry mass
        self.dendry = 0.0                  # ovendry mass density , kg / cu m
        self.sigma =  0.0                  # surface to volume ratio , 1 / m                                            
        self.alfa =   0.0                  # dry thermal diffusivity of component , sq m / s
        self.tpig =   0.0                  # ignition temperature , K
        self.flit =   0.0                  # fraction of component currently alight
        self.fout =   0.0                  # fraction of component currently alight
        self.fint =   0.0                  # correction to fi to compute local intensity that may be different due to component burning
        self.area =   0.0                  # surface area of larger component
        self.work =   0.0                  # factor of heat transfer rate hbar * (Tfire - Tchar) that yields ddot( component )                               

               
sim_params = GlobalStatic()
#data associated with a fuel pairing
class ComponentInteraction:
    def __init__(self):
        
        self.xmat   = np.zeros(sim_params.max_interactions)                                 # Interaction matrix
        self.tdry   = np.full(sim_params.max_interactions, 1.0e30)                          # time of drying start of the larger of each fuel component pair
        self.tign   = np.full(sim_params.max_interactions, 1.0e30)                          # ignition time for the larger of each fuel component pair
        self.tout   = np.full(sim_params.max_interactions, 1.0e30)                          # burnout time of larger component of pairs
        self.WOO    = np.zeros(sim_params.max_interactions)                                 # initial dry loading by interaction pairs
        self.wodot  = np.zeros(sim_params.max_interactions)                                 # dry loading loss rate for larger of pair
        self.diam   = np.zeros(sim_params.max_interactions)                                 # initial diameter , m [ by interaction pairs ]
        self.ddot   = np.zeros(sim_params.max_interactions)                                 # diameter reduction rate , larger of pair , m / s
        self.qcum   = np.zeros(sim_params.max_interactions)                                 # cumulative heat input to larger of pair , J / sq m
        self.tcum   = np.zeros(sim_params.max_interactions)                                 # cumulative temp integral for qcum ( drying )
        self.acum   = np.zeros(sim_params.max_interactions)                                 # heat pulse area for historical rate averaging
        self.qdot   = np.zeros((sim_params.max_interactions, sim_params.maxstep))           # history ( post ignite ) of heat transfer rate to the larger of component pair , W / sq m

    def __str__(self):
        return f'xmat:{str(self.xmat):s}\ntdry:{str(self.tdry):s}tign{str(self.tign):s}\ntout:{str(self.tout):s}\nWOO:{str(self.WOO):s}:\nwodot:{str(self.con_rate):s}\ndiam:{str(self.diam):s}\nddot:{str(self.ddot):s}\nqcum:{str(self.qcum):s}\ntcum:{str(self.tcum):s}\nacum:{str(self.acum):s}\nqdot:{str(self.qdot):s}'
    
                                            
class SigmaVals:
    # surface area to volume ratios for different woody fuel sizes and litter,
    # default values provided
    def __init__(self):
        self.sigma_lit      = 8200
        self.sigma_dw1      = 1480.0
        self.sigma_dw10     = 394.00000000000006
        self.sigma_dw100    = 104.99999999999999
        self.sigma_dw3_6    = 39.400001525878906
        self.sigma_dw6_9    = 21.9
        self.sigma_dw9_20   = 12.699999809265137
        self.sigma_dw20     = 5.9099998474121094
                                                 
                                                                                             
class Consumption:
    # data structure for intermidiary/per time step data
    def __init__(self):
        self.fi_fudgefac2 = 0  # fudge factors that save wodot that start trashes
        self.fi_fudgefac1 = 0  # fudge factors that save wodot that start trashes
        
        self.duff_con = 0              # duff consumed this timestep  
        self.canopy_con = 0            # canopy fuels consumed each timestep,
        self.hershr_con = 0            # herb, shrub consumed each timestep
        self.hsfb_con = 0              # herb,shrub,foliage, branch consumed this time step
        self.lit_con = 0               # litter consumed each timestep
        self.dw1_con = 0               # 1h woody fuels consumed each timestep
        self.dw10_con = 0              # 10h woody fuels consumed each timestep
        self.dw100_con = 0             # 100h woody fueld consumed each timestep
        self.dw1k_con = 0              # 1000h woody fuels consumed each timestep, smolder and flame
        
        self.percent_litsmo =  0       # percent of litter that was smoldering this timestep, 0 or 1)
        self.percent_dw1smo = 0        # percent of 1h that was smoldering this timestep, 0 or 1)
        self.percent_dw10smo = 0       # percent of 10h that was smoldering this timestep, 0 or 1)
        self.percent_dw100smo = 0      # percent of 100h that was smoldering this timestep, 0 or 1)
        self.percent_dw1ksmo = 0       # percent of 1000h that was smoldering this timestep, 0 to 100)
        self.percent_dwsmo = 0         # percent of all woody and litter consumed by smoldering this timestep
        self.con_fla = 0               # flaming consumed this timestep
        self.con_smo_small = 0         # dw fuels smaller than 1k consumed by smoldering this timestep
        self.con_smo_1k = 0            # 1k dw fuels  consumed by smoldering this timestep
        self.con_smo = 0               # all fuel consumed by smoldering this timestep
        self.con_fla_small = 0         # dw fuels smaller than 1k consumed by flaming this timestep
        self.con_fla_1k = 0            # 1k dw fuels  consumed by flaming this timestep
        self.con_fla = 0               # all fuel consumed by flaming this timestep
        self.smo_per = 0               # smoldering percent
        self.tot_con_tpa = 0           # all consumption this timestep in Tons ac-1
        
        self.last_loads = np.zeros(sim_params.maxno)                    
        self.current_loads = np.zeros(sim_params.maxno)
        self.current_cons = np.zeros(sim_params.maxno)
        self.time_out = np.zeros(sim_params.maxno)
        
        self.all_consumption = np.zeros((3001,sim_params.maxno))
        self.all_con_components = np.zeros((3001,21))
        self.all_emissions = np.zeros((3001, 2))
        
        self.reset_con_per_dt()
        
    def reset_con_per_dt(self):
        self.duff_con = 0              # duff consumed this timestep  
        self.canopy_con = 0            # canopy fuels consumed each timestep,
        self.hershr_con = 0            # herb, shrub consumed each timestep
        self.hsfb_con = 0              # herb,shrub,foliage, branch consumed this time step
        self.lit_con = 0               # litter consumed each timestep
        self.dw1_con = 0               # 1h woody fuels consumed each timestep
        self.dw10_con = 0              # 10h woody fuels consumed each timestep
        self.dw100_con = 0             # 100h woody fueld consumed each timestep
        self.dw1k_con = 0              # 1000h woody fuels consumed each timestep, smolder and flame
        self.percent_litsmo =  0       # percent of litter that was smoldering this timestep, 0 or 1)
        self.percent_dw1smo = 0        # percent of 1h that was smoldering this timestep, 0 or 1)
        self.percent_dw10smo = 0       # percent of 10h that was smoldering this timestep, 0 or 1)
        self.percent_dw100smo = 0      # percent of 100h that was smoldering this timestep, 0 or 1)
        self.percent_dw1ksmo = 0       # percent of 1000h that was smoldering this timestep, 0 to 100)
        self.percent_dwsmo = 0         # percent of all woody and litter consumed by smoldering this timestep
        self.con_fla = 0               # flaming consumed this timestep
        self.con_smo_small = 0         # dw fuels smaller than 1k consumed by smoldering this timestep
        self.con_smo_1k = 0            # 1k dw fuels  consumed by smoldering this timestep
        self.con_smo = 0               # all fuel consumed by smoldering this timestep
        self.con_fla_small = 0         # dw fuels smaller than 1k consumed by flaming this timestep
        self.con_fla_1k = 0            # 1k dw fuels  consumed by flaming this timestep
        self.con_fla = 0               # all fuel consumed by flaming this timestep
        self.smo_per = 0               # smoldering percent
            
            



# data structure for Emissions that gets updated every timestep
# Emission are in g/sq m, Gram per Square meter
# Kilowatts per square meter
class Emission:
    # data structure for Emissions that gets updated every timestep
    # Emission are in g/sq m, Gram per Square meter Kilowatts per square meter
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


class ConOutput:
    def __init__(self):
        #consumption totals and overview
        #TODO check units
        self.final_dict = {}
        # litter
        self.lit_pre = 0  # Preburn loading
        self.lit_con = 0  # Consumed amount
        self.lit_post = 0 # Post burn loading (remaining load)
        self.lit_per = 0  # percent of load consumed
        self.lit_eq = 0   # equation number
        # down woody 1h
        self.dw1_pre = 0
        self.dw1_con = 0
        self.dw1_post = 0
        self.dw1_per = 0
        # down woody 10h
        self.dw10_pre = 0
        self.dw10_con = 0
        self.dw10_post = 0
        self.dw10_per = 0
        # down woody 100h
        self.dw100_pre = 0
        self.dw100_con = 0
        self.dw100_pos = 0
        self.dw100_per = 0
        # down woody 1000h
        self.dw1k_pre = 0  
        self.dw1k_con = 0  
        self.dw1k_pos = 0 
        self.dw1k_per = 0  
        # Duff
        self.duff_pre = 0
        self.duff_con = 0
        self.duff_post = 0
        self.duff_per = 0
        self.duff_eq = 0
        self.duff_red = 0
        # herb
        self.herb_pre = 0
        self.herb_con = 0
        self.herb_post = 0
        self.herb_per = 0
        self.herb_eq = 0
        # Shrub
        self.shrub_pre = 0
        self.shrub_con = 0
        self.shrub_post = 0
        self.shrub_per = 0
        self.shrub_eq = 0
        # Foliage
        self.foliage_pre = 0
        self.foliage_con = 0
        self.foliage_post = 0
        self.foliage_per = 0
        # Branch
        self.branch_pre = 0
        self.branch_con = 0
        self.branch_post = 0
        self.branch_per = 0
        #Canopy
        self.canopy_pre = 0
        self.canopy_con = 0
        self.canopy_post = 0 
        #all hsfb 
        self.hsfb_pre = 0
        self.hsfb_con = 0
        self.hsfb_post = 0
        # Flame & Smoldering Duration, which is the time step in which the emissions stop (last one) (s).
        self.fla_duration = 0
        self.smo_duration = 0
        # amount and percent consumed in Flaming and Smoldering (Ton/acre)
        self.fla_con = 0  # Total Flame Consumed
        self.smo_con = 0  # Total Smold Consumed
        
        self.hershr_first = 0 # Herb Shr consumed in first 60 seconds
    
        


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
        self.d_pm25f = 67.4 - fuel_component.comb_effi_fla * 66.8
        self.d_pm25s = 67.4 - fuel_component.comb_effi_smo * 66.8  
        self.d_ch4f = 42.7 - fuel_component.comb_effi_fla * 43.2  
        self.d_ch4s = 42.7 - fuel_component.comb_effi_smo * 43.2
        self.d_cof = 961 - fuel_component.comb_effi_fla * 984.0
        self.d_cos = 961 - fuel_component.comb_effi_smo * 984.0
        self.d_co2f = fuel_component.comb_effi_fla * 1833.0
        self.d_co2s = fuel_component.comb_effi_smo * 1833.0
        self.d_pm10f = (67.4 - fuel_component.comb_effi_fla * 66.8 )  * 1.18
        self.d_pm10s = (67.4 - fuel_component.comb_effi_smo * 66.8 ) * 1.18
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