from . import datatypes as fdata

        
        
        
        
class Global_Vars:
    def __init__(self):

        self.MAXNO = 20  # Max number of fuel loadings allowed
        self.MAXTYPES = 3
        self.MAXKL = self.MAXNO * (self.MAXNO + 1) / 2 + self.MAXNO # initial dry loading by interaction pairs
        self.MXSTEP = 20 #max dimension of historical sequences
        self.number = 0  #number of fuel componants
        self.e_htval = 18600.0  # low heat of combustion , J / kg
        self.e_Snd_dendry = 513.0  # ovendry mass density, kg/cum Sound
        self.e_Rot_dendry = 224.0  # ovendry mass density, kg/cum Rotten
        self.e_cheat = 2750.0  # specific heat capacity (J / K) / kg dry mass
        self.e_condry = 0.133  # thermal conductivity W / m  K , ovendry
        self.e_Snd_tpig = 327.0  # ignition temperature , K   Sound
        self.e_Rot_tpig = 302.0  # ignition temperature , K   Rotten
        self.e_tchar = 377.0  # char temperature , K
        self.e_ash = 0.05  # mineral content , fraction dry mass
        self.e_small = 1e-8  # lower fuel load limit
        self.e_big = 1e6  # upper fuel load limit
        self.e_dfm1 = 0.1  # duff moisture limits
        self.e_dfm2 = 1.972
        self.e_fms1 = 0.01  # moisture limits
        self.e_fms2 = 3
        self.w_wdf1 = 0.022  # (kg/m2) lower fuel load limit
        self.e_wdf2 = 80  # (kg/m2) upper fuel load limit, 80 kg/m2 ~ 357 ton/ac
        self.e_ComEffFla = 0.97  # combustion efficiency, flaming
        self.e_ComEffSmo = 0.67  # combustion efficiency, smoldering
        self.e_tpig_adj = 273  # adjustment factor for tpig
        self.e_tchar_adj = 273  # adjustment factor for tchar
        self.ch2o = 4186.0
        self.tpdry = 253.0
        self.gf_CriInt = 15  # fire intensity that decides smoldering vs flaming
        self.fimin = 0.1
        # duff load limits
        self.e_DufMin = 0.1  # min duff load limit (tons per acre)
        self.e_DufMax = 356.79  # max duff load limit (tons per acre)
        self.e_DufDepMin = 0.0
        self.e_DufDepMax = 999.0
        self.e_MoiDW10Min = 3.0
        self.e_MoiDW10Max = 298.0
        # DEFAULT SETTINGS FOR BURNUP INPUT PARAMETERS
        self.e_MAX_TIMES = 3000
        self.e_INTENSITY = 50.00
        self.e_IG_TIME = 60.00
        self.e_WINDSPEED = 0.00
        self.e_DEPTH = 0.3
        self.e_AMBIENT_TEMP = 21.0
        self.e_R0 = 1.83
        self.e_DR = 0.40
        self.e_TIMESTEP = 5.00

        # Emmision factors
        self.d_pm25f = 67.4 - self.e_ComEffFla * 66.8  # Emission Factors
        self.d_pm25s = 67.4 - self.e_ComEffSmo * 66.8  # NOTE, This gets them to
        self.d_ch4f = 42.7 - self.e_ComEffFla * 43.2  # Grams Per Square Meter
        self.d_ch4s = 42.7 - self.e_ComEffSmo * 43.2
        self.d_cof = 961 - self.e_ComEffFla * 984.0
        self.d_cos = 961 - self.e_ComEffSmo * 984.0
        self.d_co2f = self.e_ComEffFla * 1833.0
        self.d_co2s = self.e_ComEffSmo * 1833.0
        self.d_pm10f = self.d_pm25f * 1.18
        self.d_pm10s = self.d_pm25s * 1.18
        self.d_noxf = 3.2  # NOX & SO2 emission factors
        self.d_noxs = 0
        self.d_so2f = 1.0
        self.d_so2s = 1.0
        self.ntimes = 0
        self.fi = 0.0
        self.ti = 0.0
        self.u = 0.0
        self.d = 0.0
        self.tamb = 0.0
        self.ak = 0.0 #dimensionless parameter that scales the platform area of a particle to its area of influence
        self.r0 = 0.0                           #minimum value of mixing parameter
        self.dr = 0.0                           #max - min value of mixing parameter
        self.dt = 0.0                           #change in time
        self.wdf = 0.0                          #wdf......Duff Dry Weight kilograms per cubic meter
        self.dfm = 0.0                          #dfm......Duff Moisture - decial percent, 0 -> 1.96 
        self.wdry = [0] * self.MAXNO  # ovendry mass loading , kg / sq m
        self.ash = [0] * self.MAXNO  # mineral content , fraction dry mass
        self.htval = [0] * self.MAXNO  # heat of combustion , J / kg
        self.fmois = [0] * self.MAXNO  # moisture content , fraction dry mass
        self.dendry = [0] * self.MAXNO  # ovendry mass density , kg / cu m
        self.sigma = [0] * self.MAXNO  # surface to volume ratio , 1 / m
        self.cheat = [0] * self.MAXNO  # specific heat capacity , ( J / K ) / kg dry mass
        self.condry = [0] * self.MAXNO  # thermal conductivity , W / m  K , ovendry
        self.alfa = [0] * self.MAXNO
        self.tpig = [0] * self.MAXNO  # ignition temperature , K
        self.tchar = [0] * self.MAXNO  # char temperature , K
        self.flit = [0] * self.MAXNO
        self.fout = [0] * self.MAXNO
        self.work = [0] * self.MAXNO  # workspace array
        self.key = [0] * self.MAXNO  # ordered index list
        self.elam = [0] * self.MAXNO * self.MAXNO  # interaction matrix from OVLAPS
        self.alone = [0] * self.MAXNO  # noninteraction fraction list from OVLAPS
        self.area = [0] * self.MAXNO
        self.fint = [0] * self.MAXNO
        self.xmat = [0] * int(self.MAXKL)  # consolidated interaction matrix
        self.tdry = [0] * int(self.MAXKL)
        self.tign = [0] * int(self.MAXKL)
        self.tout = [0] * int(self.MAXKL)
        self.WOO = [0] * int(self.MAXKL)  # initial dry loading by interaction pairs
        self.wodot = [0] * int(self.MAXKL)
        self.diam = [0] * int(self.MAXKL)  # initial diameter , m [ by interaction pairs ]
        self.ddot = [0] * int(self.MAXKL)
        self.qcum = [0] * int(self.MAXKL)
        self.tcum = [0] * int(self.MAXKL)
        self.acum = [0] * int(self.MAXKL)
        self.qdot = [0] * int(self.MAXKL) * self.MXSTEP
        self.dr_Lst = [0] * self.MAXNO
        self.dr_Cur = [0] * self.MAXNO
        self.dr_Dif = [0] * self.MAXNO
        self.dr_Done = [0] * self.MAXNO
        self.dr_DD = [0] * self.MAXNO
        
        
        
class SimParams:
    
    def __init__(self, l_MAX_TIME = 3000, f_INTENSITY = 0, f_IG_TIME = 60, f_WINDSPEED = 0, f_DEPTH = 999, f_AMBIENT_TEMP = 27, f_RO = 1.83, f_DR = 0.4, f_TIMESTEP = 15, f_DFM = 50):
        
        self.f_MAX_TIMES = l_MAX_TIME                       # maximum number iterations burnup does, default 3000   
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
        
