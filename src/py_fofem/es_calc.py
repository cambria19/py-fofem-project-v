import logging

from .datatypes import SigmaVals, FuelComponent, GlobalStatic, Consumption, Emission, ConOutput
from .utils import *



# sigma input parameters used by burnup
# sigma is Surface Area to Volume ratio (SAV)
# e_SURat_Lit = 8200
# e_SURat_DW1 = 1480
# e_SURat_DW10 = 394
# e_SURat_DW100 = 105
# e_SURat_DWk_3_6 = 39.4
# e_SURat_DWk_6_9 = 21.9
# e_SURat_DWk_9_20 = 12.7
# e_SURat_DWk_20 = 5.91

# fire intensity componant array
# dendry is dry bulk density
# wnoduff is woody fuels no duff
sigma_vals = SigmaVals()
fuel_component = FuelComponent()

# fire intensity componant class
class FIC:
    #self.componants contains [e_SURat, e_dendry, term, test, wnoduff]
    #self.cr_FS contains cr_FS char describing smoldering or flaming behaviour?
    def __init__(self, e_SURat, e_dendry, term, test, wnoduff,cr_FS ):
        # self.componants = [e_SURat, e_dendry, term, test, wnoduff]
        self.e_SURat = e_SURat
        self.e_dendry = e_dendry
        self.term = term
        self.test = test
        self.wnoduff = wnoduff
        self.cr_FS = cr_FS
    def __str__(self):
        return(str(self.e_SURat )+" "+str(self.e_dendry)+" "+str(self.term)+" "+str(self.test)+" "+str(self.wnoduff)+" "+str(self.cr_FS))
        
FICs = [
    #TODO change so that there is not a mixed type array
    
    FIC(sigma_vals.e_SURat_Lit,     0,   0, 0, 0,  "" ),  
    FIC(sigma_vals.e_SURat_DW1,     0,   0, 0, 0,  "" ), 
    FIC(sigma_vals.e_SURat_DW10,     0,   0, 0, 0,  "" ),  
    FIC(sigma_vals.e_SURat_DW100,    0,   0, 0, 0,  "" ), 
                       
    FIC(sigma_vals.e_SURat_DWk_3_6,  fuel_component.Snd_dendry,   0, 0, 0,  "F" ), 
    FIC(sigma_vals.e_SURat_DWk_6_9,  fuel_component.Snd_dendry,   0, 0, 0,  "F" ),
    FIC(sigma_vals.e_SURat_DWk_9_20, fuel_component.Snd_dendry,   0, 0, 0,  "S" ), 
    FIC(sigma_vals.e_SURat_DWk_20,   fuel_component.Snd_dendry,   0, 0, 0,  "F" ),  
                                           
    FIC(sigma_vals.e_SURat_DWk_3_6,   fuel_component.Rot_dendry,   0, 0, 0,  "S"),  
    FIC(sigma_vals.e_SURat_DWk_6_9,   fuel_component.Rot_dendry,   0, 0, 0,  "S" ), 
    FIC(sigma_vals.e_SURat_DWk_9_20,  fuel_component.Rot_dendry,   0, 0, 0,  "S" ),
    FIC(sigma_vals.e_SURat_DWk_20,    fuel_component.Rot_dendry,   0, 0, 0,  "S" ), 

    FIC(-1, 0, 0, 0, 0, "")
]


"""
Name: FIC_Put
Desc: for the current time step save each components info
       The emission function can then see if an individual
       component went up in flame or smolder
"""


def FIC_Put(d_SURat, d_dendry, term, test, wnoduff, cr_FS, sigma: SigmaVals):
    for fic in FICs:
        if fic.e_SURat < 0:  # neg fuel case
            fic.term = 0
            fic.test = 0
            fic.wnoduff = 0
            fic.cr_FS = ""

    if d_SURat < (sigma_vals.e_SURat_DWk_3_6 + 1):  # 1000 h fuel case
        for fic in FICs:
            if fic.e_SURat == d_SURat and fic.e_dendry == d_dendry:
                fic.term = term
                fic.test = test
                fic.wnoduff = wnoduff
                fic.cr_FS = cr_FS
                return
    else:
        for fic in FICs:
            if fic.e_SURat == d_SURat:
                fic.term = term
                fic.test = test
                fic.wnoduff = wnoduff
                fic.cr_FS = cr_FS
                return


def FIC_SmoPercent(d_SURat):
    for fic in FICs:
        if fic.e_SURat == d_SURat:
            if fic.cr_FS == "S":
                return 1
            else:
                return 0


"""
Name: FIC_1kSmoPercent
Desc: Get the percent of 1k hour fuel that goes up in smoldering
"""


def FIC_1kSmoPercent(sigma: SigmaVals):
    tot = 0
    smo = 0
    f = 0
    for fic in FICs:
        if fic.e_SURat < 0:
            break
        elif fic.e_SURat > (sigma_vals.e_SURat_DWk_3_6 + 1):  # only want 1k fuels
            continue

        tot = tot + fic.wnoduff  # total 1000k load
        if fic.cr_FS == "F":
            continue  # only want smoldering
        smo = smo + fic.wnoduff  # total smoldering load

    if smo == 0:
        f = 0
    else:
        f = smo / tot  # take percent
    return f


"""
Name: FIC_Percent
Desc: Calculates the percent of consumption that occured as smoldering
"""


def FIC_Percent():
    Fla = 0
    Smo = 0
    for fic in FICs:
        #TODO change range to 12 and get rid of -1 sigma value row in FIC array
        if fic.e_SURat < 0:
            break
        if fic.cr_FS == "S":
            Smo = Smo + fic.wnoduff
        elif fic.cr_FS == "F":
            Fla = Fla + fic.wnoduff
    f = Smo + Fla
    g = Smo / f
    return g


"""            
Name: SetComponents
 Desc: Return the amount of 1000k ( 3+ inch) that is consumed
        for each time step.
       This is done by getting and saving the remaining fuel
        loads at everytime step and take the difference from
        the current remaining fuel loads.
 Note-1: fuel compenent stuff is kept in a big arrary for
         the simulation, there seems to be more than one
         entry for a component, and the loc(x,x) functions 
         determines where they are.
 Note-2: We determine what is 3+ wood by looking at the the sigma
         array which is the SAV Surface Area to Volume ratio, 
         the entries correspond to the fuel load array
         I need to add a slight amount to the 3+ SAV to get it
         to do the compare right, probaby due to it being a 
         double to float compare or something like that
 Note-3: Figure out the burn out time by taking diff of last remaining 
         load and current that gives us a consumed amount, then we keep 
         saving the current time as long as there is a consumed amount, 
         so the time represents the last time we had something consumed, 

 Things to keep in mind:
       burnup simimulation itself only does lit,1,10,100 and 1000k fuels
        so we don't deal with duff, herb, shrb, foli branch here
       the only fuel components we'll see here are the ones loaded
        into burnup, so if there was no 100 Hr fuels inputed than
        we won't see any here.
   In: iS_Init.....1 to init, this must be done before any
                   burnup time step is done
  Out: af_TPA......consumed amount in tons per acre 
                   This is done for test
  Ret: the consumed amount in burnup units, Kg Sq m
"""

    
def ES_SetComponents(iS_Init, con:Consumption, sigma_vals:SigmaVals, sim_params:GlobalStatic):
    dr_Lst =   [0]                               # last fuel load
    dr_Cur =   [0]                               # current fuel load
    dr_Dif =   [0]                               # change in fuel load (difference between last and current)
    dr_Done = [0]
    dr_DD =   [0]

    if iS_Init == 1:
        gf_TotConTPA = 0
        for i in range(sim_params.MAXNO):
            dr_Lst[i] = 0
            dr_Cur[i] = 0
            dr_Dif[i] = 0
            dr_Done[i] = 0
            dr_DD[i] = 0

    rem = 0

    for m in range(1, sim_params.number + 1):
        rem = 0.0
        for n in range(m + 1): #get each entry for each componant
            mn = loc(m, n)     
            wd = fuel_component.WOO[mn] #get remaining fuel load
            rem = rem + wd
        dr_Cur[m - 1] = rem #save the amount for each componant

    if iS_Init == 1:
        for i in range(sim_params.number):
            dr_Lst[i] = dr_Cur[i] #set last to current
            return 0

    #save burnout time for each fuel componant
    for i in range(sim_params.number):
        d_Con = dr_Lst[i] - dr_Cur[i]
        if d_Con > 0:
            d_Time = dr_Done[i]

    for i in range(sim_params.number):
        dr_Dif[i] = dr_Lst[i] - dr_Cur[i] #take difference sine last timestep to get acount consumed this timestep

    #set individual componant consumed fuel amounts and percent smolder
    for i in range(sim_params.number):
        ES_SetComp(i, dr_Lst[i], dr_Dif[i], con)

    #calc total wood lit consumed in smoldering
    con.d_cn_SmoConPC = FIC_Percent()

    for i in range(sim_params.number):            #save to Last
        dr_Lst[i] = dr_Cur[i]

    d_Coarse = 0
    d_SAV = sigma_vals.e_SURat_DWk_3_6 + 1.0

    for i in range(sim_params.number):
        s = fuel_component.sigma[i]
        if s <= d_SAV:
            d_Coarse += dr_Dif[i]

    return d_Coarse, d_Time





"""
Name: SetComp
Desc: set the individual fuel componant values for consumed, remaining fuel, and percent smolder consumed
"""
def ES_SetComp(i, d_Rem, d_Con, con:Consumption):
    d_SURat_DW1 = sigma_vals.e_SURat_DW1 + 1.0
    d_SURat_DW10 = sigma_vals.e_SURat_DW10 + 1.0
    d_SURat_DW100 = sigma_vals.e_SURat_DW100 + 1.0
    d_SURat_DWk_3_6 = sigma_vals.e_SURat_DWk_3_6 + 1.0

    if i == 0:
        con.d_rm_Lit = 0
        con.d_rm_1Hr = 0
        con.d_rm_10Hr = 0
        con.d_rm_100Hr = 0
        con.d_rm_1kHr = 0

        con.d_cn_Lit = 0
        con.d_cn_1Hr = 0
        con.d_cn_10Hr = 0
        con.d_cn_100Hr = 0
        con.d_cn_1kHr = 0

        con.d_cn_LitSmoPerCent = 0
        con.d_cn_1HrSmoPerCent = 0
        con.d_cn_10HrSmoPerCent = 0
        con.d_cn_100HrSmoPerCent = 0
        con.d_cn_1kSmoPerCent = 0

    if fuel_component[i].sigma <= d_SURat_DWk_3_6:
        con.d_rm_1kHr += d_Rem
        con.d_cn_1kHr += d_Con
        con.d_cn_1kSmoPerCent = FIC_1kSmoPercent()

    elif fuel_component[i].sigma <= d_SURat_DW100:
        con.d_rm_100Hr += d_Rem
        con.d_cn_100Hr += d_Con
        con.d_cn_100HrSmoPerCent = FIC_SmoPercent(sigma_vals.e_SURat_DW100)

    elif fuel_component[i].sigma <= d_SURat_DW10:
        con.d_rm_10Hr += d_Rem
        con.d_cn_10Hr += d_Con
        con.d_cn_10HrSmoPerCent = FIC_SmoPercent(sigma_vals.e_SURat_DW10)

    elif fuel_component[i].sigma <= d_SURat_DW1:
        con.d_rm_1Hr += d_Rem
        con.d_cn_1Hr += d_Con
        con.d_cn_1HrSmoPerCent = FIC_SmoPercent(sigma_vals.e_SURat_DW1)

    else:
        con.d_rm_Lit += d_Rem
        con.d_cn_Lit += d_Con
        con.d_cn_LitSmoPerCent = FIC_SmoPercent(sigma_vals.e_SURat_Lit)

 


#
# Name: ES_FlaSmo
# Desc: Total up consumed amounts of smolder and flame, save to
#  out: af_Smo...1,10,100, lit
#       af_Fla...1,10,100, lit
#       af_1kSmo...1000 hr smolder
#       af_1kFla...1000 hr flaming


def FlaSmo():
    con = Consumption()

    f, s = 0, 0

    s += con.d_cn_Lit * con.d_cn_LitSmoPerCent
    f += con.d_cn_Lit * (1.0 - con.d_cn_LitSmoPerCent)

    s += con.d_cn_1Hr * con.d_cn_1HrSmoPerCent
    f += con.d_cn_1Hr * (1.0 - con.d_cn_1HrSmoPerCent)

    s += con.d_cn_10Hr * con.d_cn_10HrSmoPerCent
    f += con.d_cn_10Hr * (1.0 - con.d_cn_10HrSmoPerCent)

    s += con.d_cn_100Hr * con.d_cn_100HrSmoPerCent
    f += con.d_cn_100Hr * (1.0 - con.d_cn_100HrSmoPerCent)

    af_1kSmo = con.d_cn_1kHr * con.d_cn_1kSmoPerCent
    af_1kFla = con.d_cn_1kHr * (1.0 - con.d_cn_1kSmoPerCent)

    af_Smo = s
    af_Fla = f

    return af_1kFla, af_1kSmo, af_Fla, af_Smo


# Name: ES_Calc_New
# -----> Revised 8-25-18
#        Stopped using d_pcSmo (from FireIntensity()) and started using the
#        individual fuel component flame/smolder info acquired in
#        FireIntensity
# Desc: Calculate the Emissions and save totals (keeps running totals)
#       This function gets called for each time step.
#       The amounts and totals are put in the ES (Emission Struct)
# NOTE: The ES struct has to be initialized 'ES_Init' function before
#        using so final total variables in the struct get zero'd
#
#
# Note-2: 8-20-18 start using the percent smoldering calculated from the
#          individual consumed amounts - insted of values passed into
#          this function
# Note-3: Looking at the indivual component loads and the Wood Liter amount
#         coming into this function (both from FireIntensity) seem to be
#         the same, but using the indivual amounts is a better reflection
#         or whats in flaming or smolder, verse the overall percent
#         smoldering that gets passed in here
# NOTE: input consumed amounts are ---> Kilograms per square meter
#       emissions are calculated ----> Grams per square meter
#
#   In: d_WooLit.....Wood and Litter consumed for current time step
#
#       d_Duff.......Duff consumed for current time step
#       d_HSFB.......Herb,Shrub,Foliage,Branch, comsumed amounts
#
# NOTE: Not Used with new revised procedure
#       d_pcSmo......percent of Wood/Litter load that was consumed by
#                     smoldering
#
#       d_time.......time in seconds of time step, 60,75,90, etc..
# In/Out: a_ES........The emission amounts for the time step are placed
#                      in here, also they are added to the running totals
#                      that are alss in this struct
#  Ret: 1 OK - 0 Error


def es_calc(con:Consumption, sigma:SigmaVals, emi:Emission, conout:ConOutput, sim_params:GlobalStatic, f_FireInt):
    #set individual wood and lit fuel loads and percent smolder
    d_Coarse, d_Time = ES_SetComponents (con, sigma)

    # get wood lit consumed in smolder and flame
    f_Fla1k, f_Smo1k, f_FlaWL, f_SmoWL = FlaSmo(con)

    f_Fla1k = con.d_cn_1kHrFla
    f_Smo1k = con.d_cn_1kHrSmo
    d_DuffCon = con.d_DuffCon
    d_HSFBCon = con.d_HSFBCon
    d_Flame = f_FlaWL + f_Fla1k + d_HSFBCon  # flaming wood lit 1k herb shr fol bra
    d_Smolder = f_SmoWL + f_Smo1k + d_DuffCon  # smolder wood lit 1k duff

    logging.debug("d_Flame is" + str(d_Flame) + "d_Smolder is" + str(d_Smolder))
    logging.debug("count is " + str(con.dN_count))

    # calc emissions

    #emi.f_PM25 += glob_defines.d_pm25f * d_Flame  # flaming
    #emi.f_CH4 += glob_defines.d_ch4f * d_Flame
    #emi.f_CO += glob_defines.d_cof * d_Flame
    #emi.f_CO2 += glob_defines.d_co2f * d_Flame
    #emi.f_PM10 += glob_defines.d_pm10f * d_Flame
    #emi.f_NOX += glob_defines.d_noxf * d_Flame
    #emi.f_SO2 += glob_defines.d_so2f * d_Flame
#
    #emi.f_PM25F = glob_defines.d_pm25f * d_Flame
    #emi.f_CH4F = glob_defines.d_ch4f * d_Flame
    #emi.f_COF = glob_defines.d_cof * d_Flame
    #emi.f_CO2F = glob_defines.d_co2f * d_Flame
    #emi.f_PM10F = glob_defines.d_pm10f * d_Flame
    #emi.f_NOXF = glob_defines.d_noxf * d_Flame
    #emi.f_SO2F = glob_defines.d_so2f * d_Flame
#
    #emi.dN_PM25F += glob_defines.d_pm25f * d_Flame
    #emi.dN_CH4F += glob_defines.d_ch4f * d_Flame
    #emi.dN_COF += glob_defines.d_cof * d_Flame
    #emi.dN_CO2F += glob_defines.d_co2f * d_Flame
    #emi.dN_PM10F += glob_defines.d_pm10f * d_Flame
    #emi.dN_NOXF += glob_defines.d_noxf * d_Flame
    #emi.dN_SO2F += glob_defines.d_so2f * d_Flame
#
    ## Do  Sm1000 Hr - small wood liter smoldering emiss factors - consumed
    #emi.f_PM25 += glob_defines.d_pm25s * d_Smolder
    #emi.f_CH4 += glob_defines.d_ch4s * d_Smolder
    #emi.f_CO += glob_defines.d_cos * d_Smolder
    #emi.f_CO2 += glob_defines.d_co2s * d_Smolder
    #emi.f_PM10 += glob_defines.d_pm10s * d_Smolder
    #emi.f_NOX += glob_defines.d_noxs * d_Smolder
    #emi.f_SO2 += glob_defines.d_so2s * d_Smolder
#
    #emi.f_PM25S += glob_defines.d_pm25s * d_Smolder
    #emi.f_CH4S += glob_defines.d_ch4s * d_Smolder
    #emi.f_COS += glob_defines.d_cos * d_Smolder
    #emi.f_CO2S += glob_defines.d_co2s * d_Smolder
    #emi.f_PM10S += glob_defines.d_pm10s * d_Smolder
    #emi.f_NOXS += glob_defines.d_noxs * d_Smolder
    #emi.f_SO2S += glob_defines.d_so2s * d_Smolder
#
    #emi.dN_PM25S += glob_defines.d_pm25s * d_Smolder
    #emi.dN_CH4S += glob_defines.d_ch4s * d_Smolder
    #emi.dN_COS += glob_defines.d_cos * d_Smolder
    #emi.dN_CO2S += glob_defines.d_co2s * d_Smolder
    #emi.dN_PM10S += glob_defines.d_pm10s * d_Smolder
    #emi.dN_NOXS += glob_defines.d_noxs * d_Smolder
    #emi.dN_SO2S += glob_defines.d_so2s * d_Smolder

    # TODO add/find duff emission factors
    """
    #Duff - uses its own duff emssion factors, Duff always go to smolder  */
    emi.f_PM25  += gf_dPM25 * d_Duff    # add to combined total emis (fla smo duff)
    emi.f_CH4   += gf_dCH4  * d_Duff
    emi.f_CO    += gf_dCO   * d_Duff
    emi.f_CO2   += gf_dCO2  * d_Duff
    emi.f_PM10  += gf_dPM10 * d_Duff
    emi.f_NOX   += gf_dNOX  * d_Duff
    emi.f_SO2   += gf_dSO2  * d_Duff
    
    emi.f_PM25S += gf_dPM25 * d_Duff   #add it to the smolder amount 
    emi.f_CH4S  += gf_dCH4  * d_Duff
    emi.f_COS   += gf_dCO   * d_Duff
    emi.f_CO2S  += gf_dCO2  * d_Duff
    emi.f_PM10S += gf_dPM10 * d_Duff
    emi.f_NOXS  += gf_dNOX  * d_Duff
    emi.f_SO2S  += gf_dSO2  * d_Duff

    emi.dN_PM25S += gf_dPM25 * d_Duff    #add to final totals  
    emi.dN_CH4S  += gf_dCH4  * d_Duff
    emi.dN_COS   += gf_dCO   * d_Duff
    emi.dN_CO2S  += gf_dCO2  * d_Duff
    emi.dN_PM10S += gf_dPM10 * d_Duff
    emi.dN_NOXS  += gf_dNOX  * d_Duff
    emi.dN_SO2S  += gf_dSO2  * d_Duff
   """
    emi.dN_Cnt = emi.dN_Cnt + 1

    # consumed running totals
    con.dN_FlaCon += d_Flame
    con.dN_SmoCon += d_Smolder
    con.dN_count = con.dN_count + 1

    # save last timestep with consumed amount
    if f_FireInt > sim_params.gf_CriInt:
        if con.d_FlaCon > 0.00001:
            conout.f_FlaDur = d_Time
    if conout.f_SmoDur > 0.0001:
        conout.f_SmoDur = d_Time
    logging.debug("last time step with consumed amount " + str(d_Time))
