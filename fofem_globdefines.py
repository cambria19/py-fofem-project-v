from fofem_datatypes import*
#TODO put in dictionary

#!!!!!!!USER INPUTS!!!!!!!!!!!
#these will come from the geospatial, fuel moisture and weather data source for WRF-SFIRE

fuel_cat = e_FuelCat.Natural #default
season = e_Season.Summer     #default

MAXNO = 20 #Max number of fuel loadings allowed
MAXTYPES = 3
MAXKL = (MAXNO * ( MAXNO + 1 ) / 2 + MAXNO )
MXSTEP = 20

number = 0 #fuel componants


e_htval = 18600.0          # low heat of combustion , J / kg          
e_Snd_dendry = 513.0      # ovendry mass density, kg/cum Sound       
e_Rot_dendry = 224.0      # ovendry mass density, kg/cum Rotten      
e_cheat = 2750.0     # specific heat capacity (J / K) / kg dry mass                   
e_condry = 0.133      # thermal conductivity W / m  K , ovendry  
e_Snd_tpig = 327.0      # ignition temperature , K   Sound         
e_Rot_tpig = 302.0      # ignition temperature , K   Rotten        
e_tchar = 377.0      # char temperature , K                     
e_ash =  0.05       # mineral content , fraction dry mass 

e_small = 1e-8 #lower fuel load limit
e_big = 1e6 #upper fuel load limit

e_dfm1 = 0.1 #duff moisture limits
e_dfm2 = 1.972

e_fms1 = 0.01 #moisture limits
e_fms2 = 3

w_wdf1 = 0.022 #(kg/m2) lower fuel load limit
e_wdf2 = 80 #(kg/m2) upper fuel load limit, 80 kg/m2 ~ 357 ton/ac


e_ComEffFla = 0.97 #combustion efficiency, flaming
e_ComEffSmo = 0.67 #combustion efficiency, smoldering

e_tpig_adj = 273 #adjustment factor for tpig
e_tchar_adj = 273 #adjustment factor for tchar

ch2o = 4186.0
tpdry = 253.0

gf_CriInt = 15 #fire intensity that decides smoldering vs flaming 
fimin = 0.1

#duff load limits
e_DufMin = 0.1                 #min duff load limit (tons per acre)
e_DufMax = 356.79              #max duff load limit (tons per acre)
e_DufDepMin = 0.0                                           
e_DufDepMax = 999.0
e_MoiDW10Min  = 3.0
e_MoiDW10Max  = 298.0


#DEFAULT SETTINGS FOR BURNUP INPUT PARAMETERS

e_MAX_TIMES = 3000
e_INTENSITY = 50.00
e_IG_TIME = 60.00
e_WINDSPEED = 0.00
e_DEPTH = 0.3
e_AMBIENT_TEMP = 21.0 
e_R0 = 1.83
e_DR = 0.40
e_TIMESTEP = 5.00

#Combustion efficiencies, flaming and smoldering
e_ComEffFla = 0.97
e_ComEffSmo = 0.67

#Emmision factors
d_pm25f  = 67.4 - e_ComEffFla *  66.8   #Emission Factors            
d_pm25s  = 67.4 - e_ComEffSmo *  66.8   #NOTE, This gets them to     
d_ch4f  = 42.7 - e_ComEffFla *  43.2    #Grams Per Square Meter      
d_ch4s   = 42.7 - e_ComEffSmo *  43.2
d_cof    = 961  - e_ComEffFla * 984.0
d_cos    = 961  - e_ComEffSmo * 984.0
d_co2f   = e_ComEffFla * 1833.0
d_co2s   = e_ComEffSmo * 1833.0
d_pm10f  = d_pm25f * 1.18
d_pm10s  = d_pm25s * 1.18
d_noxf =  3.2                           #NOX & SO2 emission factors             
d_noxs =  0
d_so2f =  1.0
d_so2s =  1.0

#define Fire Intensity Componant array
sigma = SigmaVals()
s_FIC = [
    #[e_SURat, e_dendry, term, test, wnoduff, cr_FS]
    [sigma.e_SURat_Lit,     0,   0, 0, 0,  "" ],  
    [sigma.e_SURat_DW1,     0,   0, 0, 0,  "" ], 
    [sigma.e_SURat_DW10,     0,   0, 0, 0,  "" ],  
    [sigma.e_SURat_DW100,    0,   0, 0, 0,  "" ], 
                            
    [sigma.e_SURat_DWk_3_6,  e_Snd_dendry,   0, 0, 0,  "" ], 
    [sigma.e_SURat_DWk_6_9,  e_Snd_dendry,   0, 0, 0,  "" ],
    [sigma.e_SURat_DWk_9_20, e_Snd_dendry,   0, 0, 0,  "" ], 
    [sigma.e_SURat_DWk_20,   e_Snd_dendry,   0, 0, 0,  "" ],  
                                             
    [sigma.e_SURat_DWk_3_6,   e_Rot_dendry,   0, 0, 0,  ""],  
    [sigma.e_SURat_DWk_6_9,   e_Rot_dendry,   0, 0, 0,  "" ], 
    [sigma.e_SURat_DWk_9_20,  e_Rot_dendry,   0, 0, 0,  "" ],
    [sigma.e_SURat_DWk_20,    e_Rot_dendry,   0, 0, 0,  "" ], 

    [-1, 0, 0, 0, 0, ""]
   ]

ntimes = 0
number = 0
fi = 0.0
ti = 0.0
u = 0.0
d = 0.0
tamb = 0.0
ak = 0.0
r0 = 0.0
dr = 0.0
dt = 0.0
wdf = 0.0
dfm = 2.0

wdry = [0] * MAXNO          #ovendry mass loading , kg / sq m
ash = [0]* MAXNO            #mineral content , fraction dry mass
htval =[0]* MAXNO           #low heat of combustion , J / kg
fmois = [0]* MAXNO          #moisture content , fraction dry mass
dendry = [0]* MAXNO         #ovendry mass density , kg / cu m
sigma = [0]* MAXNO          #surface to volume ratio , 1 / m
cheat  = [0]* MAXNO         #specific heat capacity , ( J / K ) / kg dry mass
condry = [0]* MAXNO         #thermal conductivity , W / m  K , ovendry
alfa  = [0]* MAXNO
tpig = [0]* MAXNO           #ignition temperature , K
tchar = [0]* MAXNO          #char temperature , K
flit = [0] * MAXNO
fout = [0]* MAXNO
work = [0]* MAXNO           #workspace array
key = [0]* MAXNO            #ordered index list

elam = [0] * MAXNO * MAXNO  #interaction matrix from OVLAPS
alone = [0]* MAXNO          #noninteraction fraction list from OVLAPS
area = [0]* MAXNO
fint = [0] * MAXNO

xmat = [0] * int(MAXKL)     #consolidated interaction matrix
tdry = [0] * int(MAXKL)
tign = [0] * int(MAXKL)
tout = [0] * int(MAXKL)
WOO = [0] * int(MAXKL)      #initial dry loading by interaction pairs 
wodot = [0] * int(MAXKL)
diam = [0] * int(MAXKL)     #initial diameter , m [ by interaction pairs ]
ddot = [0] * int(MAXKL)
qcum = [0] * int(MAXKL)
tcum = [0] * int(MAXKL)
acum = [0] * int(MAXKL)
qdot = [0] * int(MAXKL) * MXSTEP


dr_Lst = [0] * MAXNO
dr_Cur = [0] * MAXNO
dr_Dif = [0] * MAXNO
dr_Done = [0] * MAXNO
dr_DD = [0] * MAXNO



