import logging
import geopandas as gpd
from enum import Enum
import numpy as np
from shapely.geometry import Point
from py_fofem import utils
import os

class e_Covergroup(Enum):
    """
    Enumeration of cover groups for vegetation types.

    Each cover group represents a vegetation category. The string values represent shorthand codes.

    Attributes
    ----------
    SageBrush : str
        Represents the Sagebrush cover group ("SB").
    ShrubGroup : str
        Represents the general Shrub Group ("SG").
    ShrubGroupChaparral : str
        Represents Chaparral Shrub Group ("SGC").
    Pocosin : str
        Represents the Pocosin vegetation type ("PC").
    Ponderosa : str
        Represents the Ponderosa pine type ("PN").
    WhiPinHem : str
        Represents White Pine and Hemlock ("WPH").
    RedJacPin : str
        Represents Red Jack Pine ("RJP").
    BalBRWSpr : str
        Represents Balsam Fir, Red Spruce, White Spruce ("BBS").
    PinFlaWoo : str
        Represents Pine Flatwoods ("PFL").
    GrassGroup : str
        Represents the Grass Group ("GG").
    CoastPlain : str
        Represents the Coastal Plain vegetation type ("CP").
    CGNone : str
        No specified cover group ("" - empty string).
    
    Methods
    -------
    list()
        Returns a list of all cover group enumeration values.
    """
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
    """
    Enumeration for seasonal classifications

    Attributes
    ----------
    No_Season : str
        No specified season ("" - empty string).
    Winter : str
        Represents the winter season.
    Spring : str
        Represents the spring season.
    Summer : str
        Represents the summer season.
    Fall : str
        Represents the fall season.
    
    Methods
    -------
    list()
        Returns a list of all season enumeration values.
    """
    No_Season = ""
    Winter = "Winter"
    Spring = "Spring"
    Summer = "Summer"
    Fall = "Fall"
    
    def list():
        return list(map(lambda x: x.value, e_Season._member_map_.values()))


class e_Region(Enum):
    """
    Enumeration for regional classifications, identifying general geographic areas.

    Attributes
    ----------
    No_Region : str
        No specified region ("" - empty string).
    SouthEast : str
        Represents the Southeastern region.
    InteriorWest : str
        Represents the Interior Western region.
    PacificWest : str
        Represents the Pacific Western region.
    NorthEast : str
        Represents the Northeastern region.
    
    Methods
    -------
    list()
        Returns a list of all region enumeration values.
    """
    No_Region = ""
    SouthEast = "South East"
    InteriorWest = "Interior West"
    PacificWest = "Pacific West"
    NorthEast = "North East"
    
    def list():
        return list(map(lambda x: x.value, e_Region._member_map_.values()))


class e_FuelCat(Enum):
    """
    Enumeration for fuel categories.

    Attributes
    ----------
    No_Cat : str
        No specified fuel category ("" - empty string).
    Natural : str
        Represents natural fuel sources.
    Piles : str
        Represents piles of fuel, such as branches or logs.
    Slash : str
        Represents slash or debris from land clearing or logging activities.
    """
    No_Cat = ""
    Natural = "Natural"
    Piles = "Piles"
    Slash = "Slash"
    
        
class e_DuffType(Enum):
    """
    Enumeration for duff types

    Attributes
    ----------
    PeatLow : str
        Low-density peat type.
    PeatHigh : str
        High-density peat type.
    DuffLow : str
        Low-density duff type.
    DuffHigh : str
        High-density duff type.
    none : str
        No specified duff type.
    """
    PeatLow = "PeatLow"
    PeatHigh = "PeatHigh"
    DuffLow = "DuffLow"
    DuffHigh = "DuffHigh"
    none = "none"


class FuelloadInput: 
    """
    A class to handle fuel load input parameters for burnup modeling from FCCS fuelbed data.

    Methods
    -------
    set_fuelbed_id(value)
        Sets the fuelbed identifier.
    set_litter(value)
        Sets the litter load.
    set_dw1(value)
        Sets the 1-hour fuel load.
    set_dw10(value)
        Sets the 10-hour fuel load.
    set_dw100(value)
        Sets the 100-hour fuel load.
    set_dw3_9_sound(value)
        Sets the sound wood fuel load (3 to 9 inches).
    set_dw9_20_sound(value)
        Sets the sound wood fuel load (9 to 20 inches).
    set_dw20_sound(value)
        Sets the sound wood fuel load (20+ inches).
    set_dw3_9_rot(value)
        Sets the rotten wood fuel load (3 to 9 inches).
    set_dw9_20_rot(value)
        Sets the rotten wood fuel load (9 to 20 inches).
    set_dw20_rot(value)
        Sets the rotten wood fuel load (20+ inches).
    set_crofol(value)
        Sets the crown foliage load.
    set_crobra(value)
        Sets the crown branch load.
    set_herb(value)
        Sets the herbaceous vegetation load.
    set_shrub(value)
        Sets the shrub load.
    set_duff(value)
        Sets the duff load.
    set_duffdepth(value)
        Sets the depth of the duff layer, logging an error if the depth is outside 0-999 inches.
    set_season(date)
        Sets the season based on the input date string in format YYYY-MM-DD_HH:MM:SS.
    set_fuelcat(value)
        Sets the fuel category.
    set_region(lat, lon)
        Sets the region based on latitude and longitude, using a geographic region shapefile.
    set_covergroup(value)
        Sets the cover group, defaulting to CGNone if the input is invalid.
    __str__()
        Returns a string representation of the fuelbed's ID and attributes.
    """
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
            self.duffdepth = float(value)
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
        fofem_regions_shp = os.path.join(os.path.dirname(__file__), 'data', 'region_data', 'FOFEM_regions-polygon.shp')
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
        if 0.01 <= float(value) <= 2.98:
            self.fmois_dw1 = value
        else:
            logging.error("1h fuel moisture must be between 0.01 and 2.98")
        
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
    """
    A static class for global simulation parameters
    """
    ntimes = 3000                                                      # total number of timesteps to perform - default to max of 3000
    maxno = 20                                                         # Max number of fuel loadings allowed           
    max_interactions = (maxno*(maxno +1)//2) + maxno                   # max size of interaction arrays
    maxstep = 20                                                       # max dimension of historical sequences
    dry_temp = 353.0                                                   # temperature ( all components ) start drying ( K )
    fi_crit = 15                                                       # fire intensity that decides smoldering vs flaming
    combustion_heat = 1.86e7                                           # low heat of combustion , J / kg
    sound_density = 513.0                                              # ovendry mass density, kg/cum Sound
    rot_density = 224.0                                                # ovendry mass density, kg/cum Rotten
    dry_htcapacity = 2750.0                                            # specific heat capacity (J / K) / kg dry mass
    dry_cond = 0.133                                                   # thermal conductivity W / m  K , ovendry
    snd_ignition_temp = 600.0                                          # ignition temperature , K   Sound
    rot_ignition_temp = 575.0                                          # ignition temperature , K   Rotten
    char_temp = 650.0                                                  # pyrolysis temperature ( K )
    ash = 0.05                                                         # mineral content , fraction dry mass
    flaming_efficiency = 0.97                                          # combustion efficiency, flaming
    smoldering_efficiency = 0.67                                       # combustion efficiency, smoldering
    h2o_htcapacity = 4186.0                                            # specific heat capacity of water , J / kg K 
    vap_heat = 2.177e06                                                # heat of vaporization of water , J / kg
    hs_maxload60 = 10                                                  # max herb and shrub consumed in 60 seconds
    hs_maxload15 = hs_maxload60/4                                      # max herb and shrub consumed in 15 seconds
    fi_min = 0.1                                                       # minimum fire intensity required for burning
    rindef = 1e30    
    cri_int = -1                                                       # negative value indicates emissions calculated by es_calc, positive es_calc_new                                          
        
        
        
class FuelComponent: 
    """
    Represents a fuel component, holding properties related to its physical 
    and combustion characteristics.
    """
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

               

class ComponentInteraction:
    """
    Represents the interactions between pairs of fuel components, tracking 
    drying, ignition, and burning parameters for each interaction pair.
    """
    def __init__(self):
        self.xmat   = np.zeros(GlobalStatic.max_interactions)                                 # Interaction matrix
        self.tdry   = np.full(GlobalStatic.max_interactions, 1.0e30)                          # time of drying start of the larger of each fuel component pair
        self.tign   = np.full(GlobalStatic.max_interactions, 1.0e30)                          # ignition time for the larger of each fuel component pair
        self.tout   = np.full(GlobalStatic.max_interactions, 1.0e30)                          # burnout time of larger component of pairs
        self.WOO    = np.zeros(GlobalStatic.max_interactions)                                 # initial dry loading by interaction pairs
        self.wodot  = np.zeros(GlobalStatic.max_interactions)                                 # dry loading loss rate for larger of pair
        self.diam   = np.zeros(GlobalStatic.max_interactions)                                 # initial diameter , m [ by interaction pairs ]
        self.ddot   = np.zeros(GlobalStatic.max_interactions)                                 # diameter reduction rate , larger of pair , m / s
        self.qcum   = np.zeros(GlobalStatic.max_interactions)                                 # cumulative heat input to larger of pair , J / sq m
        self.tcum   = np.zeros(GlobalStatic.max_interactions)                                 # cumulative temp integral for qcum ( drying )
        self.acum   = np.zeros(GlobalStatic.max_interactions)                                 # heat pulse area for historical rate averaging
        self.qdot   = np.zeros((GlobalStatic.max_interactions, GlobalStatic.maxstep))           # history ( post ignite ) of heat transfer rate to the larger of component pair , W / sq m

    def __str__(self):
        return f'xmat:{str(self.xmat):s}\ntdry:{str(self.tdry):s}tign{str(self.tign):s}\ntout:{str(self.tout):s}\nWOO:{str(self.WOO):s}:\nwodot:{str(self.con_rate):s}\ndiam:{str(self.diam):s}\nddot:{str(self.ddot):s}\nqcum:{str(self.qcum):s}\ntcum:{str(self.tcum):s}\nacum:{str(self.acum):s}\nqdot:{str(self.qdot):s}'
    
                                            
class SigmaVals:
    """
    Surface area to volume ratios for different woody fuel sizes and litter
    """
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
    """
    Represents fuel consumption data over each timestep, including 
    values for different types of fuel loads consumed and smoldering/flaming activity.
    
    Methods
    -------
    reset_con_per_dt():
        Resets consumption values for each timestep to zero, preparing for the next timestep.
    """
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
        self.dw_con = 0                # down woody consumed each timestep
        
        self.percent_litsmo =  0       # percent of litter that was smoldering this timestep, 0 or 1)
        self.percent_dw1smo = 0        # percent of 1h that was smoldering this timestep, 0 or 1)
        self.percent_dw10smo = 0       # percent of 10h that was smoldering this timestep, 0 or 1)
        self.percent_dw100smo = 0      # percent of 100h that was smoldering this timestep, 0 or 1)
        self.percent_dw1ksmo = 0       # percent of 1000h that was smoldering this timestep, 0 to 100)
        
        self.con_fla = 0               # flaming consumed this timestep
        self.con_smo = 0               # all fuel consumed by smoldering this timestep
        self.con_smo_dw = 0            # dw fuels consumed by smoldering this timestep
        self.con_fla_dw = 0            # dw fuels consumed by flaming this timestep
        self.smo_per = 0               # smoldering percent
        self.tot_con_tpa = 0           # all consumption this timestep in Tons ac-1
        
        self.last_loads = np.zeros(GlobalStatic.maxno)                    
        self.current_loads = np.zeros(GlobalStatic.maxno)
        self.current_cons = np.zeros(GlobalStatic.maxno)
        self.time_out = np.zeros(GlobalStatic.maxno)
        
        self.all_consumption = np.zeros((3001,GlobalStatic.maxno)) 
        self.all_con_components = np.zeros((3001,18))
        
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
        self.con_fla = 0               # flaming consumed this timestep
        self.con_smo = 0               # all fuel consumed by smoldering this timestep
        self.con_smo_dw = 0            # dw fuels consumed by smoldering this timestep
        self.con_fla_dw = 0            # dw fuels consumed by flaming this timestep
        self.smo_per = 0               # smoldering percent
        self.tot_con_tpa = 0           # all consumption this timestep in Tons ac-1
            


class Emission:
    """
    Represents the emissions produced by combustion processes, updated at each timestep. 
    Emission values are measured in grams per square meter (g/m²).
    
    Methods
    -------
    reset_emi_per_dt():
        Resets all emission values for the current timestep to zero, preparing for the next timestep.
    """
    def __init__(self):
        self.pm25_fla = 0  # Flaming Emissions at each time step
        self.ch4_fla = 0
        self.co_fla = 0
        self.co2_fla = 0
        self.pm10_fla = 0
        self.nox_fla = 0
        self.so2_fla = 0

        self.pm25_smo = 0  # Smoldering Emissions at each time step
        self.ch4_smo = 0  # THIS INCLUDES DUFF
        self.co_smo = 0
        self.co2_smo = 0
        self.pm10_smo = 0
        self.nox_smo = 0
        self.so2_smo = 0
        
        self.pm25_duff = 0  # Duff Emissions at each time step
        self.ch4_duff = 0  
        self.co_duff = 0
        self.co2_duff = 0
        self.pm10_duff = 0
        self.nox_duff = 0
        self.so2_duff = 0

        self.all_emissions = np.zeros((3001, 18))
        self.reset_emi_per_dt()
                                      
    def reset_emi_per_dt(self):
        self.pm25_fla = 0  # Flaming Emissions at each time step
        self.ch4_fla = 0
        self.co_fla = 0
        self.co2_fla = 0
        self.pm10_fla = 0
        self.nox_fla = 0
        self.so2_fla = 0

        self.pm25_smo = 0  # Smoldering Emissions at each time step
        self.ch4_smo = 0  
        self.co_smo = 0
        self.co2_smo = 0
        self.pm10_smo = 0
        self.nox_smo = 0
        self.so2_smo = 0
        
        self.pm25_duff = 0  # Duff Emissions at each time step
        self.ch4_duff = 0  
        self.co_duff = 0
        self.co2_duff = 0
        self.pm10_duff = 0
        self.nox_duff = 0
        self.so2_duff = 0
        


class ConOutput:
    """
    Represents the consumption running totals. 
    """
    def __init__(self):
        #consumption totals and overview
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
        
        self.dw_con = 0 # total down woody consumed
         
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
        self.hershr_per = 0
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
        self.percent_dw_con = 0  # Fraction of down woody consumed


# data struct for emmission outputs
class EmiOutput:
    """
    Represents the emissions running totals
    """
    def __init__(self):
        self.total_pm10_fla = 0  # Flaming
        self.total_pm25_fla = 0
        self.total_ch4_fla = 0
        self.total_co_fla = 0
        self.total_co2_fla = 0
        self.total_nox_fla = 0
        self.total_so2_fla = 0
        self.total_pm10_smo = 0  # Smoldering
        self.total_pm25_smo = 0
        self.total_ch4_smo = 0
        self.total_co_smo = 0
        self.total_co2_smo = 0
        self.total_nox_smo = 0
        self.total_so2_smo =0
        self.f_PM10S_Duff = 0  # Smoldering
        
class EmissionFactor:
    """
    Default Emission factors
    """
    def __init__(self):
        self.pm25f = 67.4 - GlobalStatic.flaming_efficiency * 66.8
        self.ch4f = 42.7 - GlobalStatic.flaming_efficiency * 43.2
        self.cof = 961 - GlobalStatic.flaming_efficiency * 984.0 
        self.co2f = GlobalStatic.flaming_efficiency * 1833.0
        self.pm10f = (67.4 - GlobalStatic.flaming_efficiency * 66.8 )  * 1.18
        self.noxf = 3.2
        self.so2f = 1.0
        
        self.pm25s = 67.4 - GlobalStatic.smoldering_efficiency * 66.8  
        self.ch4s = 42.7 - GlobalStatic.smoldering_efficiency * 43.2
        self.cos = 961 - GlobalStatic.smoldering_efficiency * 984.0
        self.co2s = GlobalStatic.smoldering_efficiency * 1833.0
        self.pm10s = (67.4 - GlobalStatic.smoldering_efficiency * 66.8 ) * 1.18
        self.noxs = 0
        self.so2s = 1.0
        
        self.pm25d = 0
        self.ch4d = 0
        self.cod = 0
        self.co2d = 0
        self.pm10d = 0
        self.noxd = 0
        self.so2d = 0

class Expanded_EmissionFactor:
    """
    Represents Emissions factors loaded from a csv (ie urbanski 2014)
    """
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
    STFS = "STFS"        # Short-term flaming and smoldering emissions
    DuffRSC = "DuffRSC"  # duff residual smoldering component emissions
    CWDRSC = "CWDRSC"    # coarse woody debris residual smoldering component emissions 
    DefFlaGrp = "3"
    DefDufGrp = "8"
    DefSmoGrp = "7"