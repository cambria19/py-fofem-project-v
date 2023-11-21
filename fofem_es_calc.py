from fofem_datatypes import *
from fofem_globdefines import *
from fofem_utils import *

'''
In the original version the "ES" part of the code calculates emmisions and consumption, but we just use the part that calculates consumption
'''
e_Snd_dendry = 513.0      # ovendry mass density, kg/cum Sound       
e_Rot_dendry = 224.0      # ovendry mass density, kg/cum Rotten 

#sigma input parameters used by burnup
#sigma is Surface Area to Volume ratio (SAV)
e_SURat_Lit = 8200
e_SURat_DW1 = 1480
e_SURat_DW10 = 394
e_SURat_DW100 = 105
e_SURat_DWk_3_6 = 39.4
e_SURat_DWk_6_9 = 21.9
e_SURat_DWk_9_20 = 12.7
e_SURat_DWk_20 = 5.91 

#fire intensity componant array
#dendry is dry bulk density
#wnoduff is woody fuels no duff
FIC = [
    #[e_SURat, e_dendry, term, test, wnoduff, cr_FS]
    [e_SURat_Lit,     0,   0, 0, 0,  "" ],  
    [e_SURat_DW1,     0,   0, 0, 0,  "" ], 
    [e_SURat_DW10,     0,   0, 0, 0,  "" ],  
    [e_SURat_DW100,    0,   0, 0, 0,  "" ], 
                             
    [e_SURat_DWk_3_6,  e_Snd_dendry,   0, 0, 0,  "F" ], 
    [e_SURat_DWk_6_9,  e_Snd_dendry,   0, 0, 0,  "F" ],
    [e_SURat_DWk_9_20, e_Snd_dendry,   0, 0, 0,  "S" ], 
    [e_SURat_DWk_20,   e_Snd_dendry,   0, 0, 0,  "F" ],  
                                              
    [e_SURat_DWk_3_6,   e_Rot_dendry,   0, 0, 0,  "S"],  
    [e_SURat_DWk_6_9,   e_Rot_dendry,   0, 0, 0,  "S" ], 
    [e_SURat_DWk_9_20,  e_Rot_dendry,   0, 0, 0,  "S" ],
    [e_SURat_DWk_20,    e_Rot_dendry,   0, 0, 0,  "S" ], 

    [-1, 0, 0, 0, 0, ""]
   ]


 

'''
Name: FIC_Put
Desc: for the current time step save each components info
       The emission function can then see if an individual
       component went up in flame or smolder
'''

def FIC_Put(d_SURat, d_dendry, term, test, wnoduff, cr_FS):
    for i in range(12):
        if FIC[i][0] < 0:                   #neg fuel case
            FIC[i][2] = 0
            FIC[i][3] = 0
            FIC[i][4] = 0
            FIC[i][5] = ""
    
    if d_SURat < (e_SURat_DWk_3_6 + 1): #1000 h fuel case
        for i in range(12):
            if FIC[i][0] == d_SURat and FIC[i][1] == d_dendry:
                FIC[i][2] = term
                FIC[i][3] = test
                FIC[i][4] = wnoduff
                FIC[i][5] = cr_FS
                return
    else:                
        for i in range(12):
            if FIC[i][0] == d_SURat:
                FIC[i][2] = term
                FIC[i][3] = test
                FIC[i][4] = wnoduff
                FIC[i][5] = cr_FS
                return
            
FIC_Put(394, 2, 3, 4, 5, "F")
print(FIC)



def FIC_SmoPercent(d_SURat):
    for i in range(0, 100):
        if FIC[i][0] == d_SURat:
            if FIC[i][5] == "S":
                return 1
            else:
                return 0
            

print('fic_smopercent = ' + str(FIC_SmoPercent(394)))

'''
Name: FIC_1kSmoPercent
Desc: Get the percent of 1k hour fuel that goes up in smoldering
'''
def FIC_1kSmoPercent():
    tot = 0
    smo = 0
    f = 0
    for i in range(0, 100):
        if FIC[i][0] < 0:
            break
        elif FIC[i][0]  > (e_SURat_DWk_3_6 + 1): #only want 1k fuels
            continue
        
        tot = tot + FIC[i][4] #total 1000k load
        if FIC[i][5] == "F":
            continue #only want smoldering
        smo = smo + FIC[i][4] #total smoldering load
        
    if smo == 0:
        f = 0
    else:
        f = smo/tot #take percent
    return f

print('fic_1ksmokercent = ' + str(FIC_1kSmoPercent()))

'''
Name: FIC_Percent
Desc: Calculates the percent of consumption that occured as smoldering
'''

def FIC_Percent():
    Fla = 0
    Smo = 0
    for i in range(0, 100):
        if FIC[i][0] < 0:
            break
        if FIC[i][5] == "S":
            Smo = Smo + FIC[i][4] 
        elif FIC[i][5] == "F":
            Fla = Fla + FIC[i][4]
    f = Smo + Fla
    g = Smo/f
    return g

fic_percent_test1 = (FIC_Percent()) 
print('fic_percent = ' + str(fic_percent_test1) )    
            
'''            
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
'''      

con_amount = consumption_t()

    
def SetComponents(iS_Init, af_TPA, d_Time, con_amount:consumption_t):
    if iS_Init == 1:
        gf_TotConTPA = 0
        for i in range(MAXNO):
            dr_Lst[i] = dr_Cur[i] = dr_Dif[i] = dr_Done[i] = dr_DD[i] = 0
    rem = 0
    
    for m in range(1, number + 1): #for each fuel componant
        rem = 0.0
        for n in range(m + 1):
            mn = loc(m, n)  #see note-1
            wd = WOO[mn] #get remaining fuel load
            rem += wd
        dr_Cur[m - 1] = rem #save the amount for each componant

    if iS_Init == 1:
        for i in range(number):
            dr_Lst[i] = dr_Cur[i]
        return 0
    #save the burn out time for each fuel componant, see note-3
    for i in range(number):
        d_Con = dr_Lst[i] - dr_Cur[i]
        if d_Con > 0:
            dr_Done[i] = d_Time

    for i in range(number):
        dr_Dif[i] = dr_Lst[i] - dr_Cur[i] #take the difference since last time step

    #for i in range(number):
    #    ES_SetComp(i, dr_Lst[i], dr_Dif[i], con_amount)  

    con_amount.d_cn_SmoConPC = FIC_Percent()  #total woody litter consumed in smoldering

    for i in range(number):
        dr_Lst[i] = dr_Cur[i]

    d_Coarse = 0
    d_SAV = e_SURat_DWk_3_6 + 1.0  
    for i in range(number):
        s = sigma[i] 
        if s <= d_SAV:
            d_Coarse += dr_Dif[i]

    f = kgsq_to_tpa(float(d_Coarse))  
    af_TPA[0] = f
    
    gf_TotConTPA += f

    return d_Coarse
SetComponents(1, 40, 0, con_amount)




'''
Name: SetComp
Desc: set the individual fuel componant values for consumed, remaining fuel, and percent smolder consumed
'''
def SetComp(i, d_Rem, d_Con, con_amount:consumption_t):
    d_SURat_DW1 = e_SURat_DW1 + 1.0
    d_SURat_DW10 = e_SURat_DW10 + 1.0
    d_SURat_DW100 = e_SURat_DW100 + 1.0
    d_SURat_DWk_3_6 = e_SURat_DWk_3_6 + 1.0

    if i == 0:
        con_amount.d_rm_Lit = 0
        con_amount.d_rm_1Hr = 0
        con_amount.d_rm_10Hr = 0
        con_amount.d_rm_100Hr = 0
        con_amount.d_rm_1kHr = 0

        con_amount.d_cn_Lit = 0
        con_amount.d_cn_1Hr = 0
        con_amount.d_cn_10Hr = 0
        con_amount.d_cn_100Hr = 0
        con_amount.d_cn_1kHr = 0

        con_amount.d_cn_LitSmoPerCent = 0
        con_amount.d_cn_1HrSmoPerCent = 0
        con_amount.d_cn_10HrSmoPerCent = 0
        con_amount.d_cn_100HrSmoPerCent = 0
        con_amount.d_cn_1kSmoPerCent = 0

    if sigma[i] <= d_SURat_DWk_3_6:
        con_amount.d_rm_1kHr += d_Rem
        con_amount.d_cn_1kHr += d_Con
        con_amount.d_cn_1kSmoPerCent = FIC_1kSmoPercent()

    elif sigma[i] <= d_SURat_DW100:
        con_amount.d_rm_100Hr += d_Rem
        con_amount.d_cn_100Hr += d_Con
        con_amount.d_cn_100HrSmoPerCent = FIC_SmoPercent(e_SURat_DW100)

    elif sigma[i] <= d_SURat_DW10:
        con_amount.d_rm_10Hr += d_Rem
        con_amount.d_cn_10Hr += d_Con
        con_amount.d_cn_10HrSmoPerCent = FIC_SmoPercent(e_SURat_DW10)

    elif sigma[i] <= d_SURat_DW1:
        con_amount.d_rm_1Hr += d_Rem
        con_amount.d_cn_1Hr += d_Con
        con_amount.d_cn_1HrSmoPerCent = FIC_SmoPercent(e_SURat_DW1)

    else:
        con_amount.d_rm_Lit += d_Rem
        con_amount.d_cn_Lit += d_Con
        con_amount.d_cn_LitSmoPerCent = FIC_SmoPercent(e_SURat_Lit)

    return 1



setcomp_test1 = SetComp(0, 30, 10, con_amount)
print(setcomp_test1)

  
'''
 Name: ES_FlaSmo
 Desc: Total up consumed amounts of smolder and flame, save to 
  out: af_Smo...1,10,100, lit
       af_Fla...1,10,100, lit
       af_1kSmo...1000 hr smolder
       af_1kFla...1000 hr flaming 
'''
def FlaSmo(a):
    
    f, s = 0, 0

    s += a.d_cn_Lit * a.d_cn_LitSmoPerCent
    f += a.d_cn_Lit * (1.0 - a.d_cn_LitSmoPerCent)

    s += a.d_cn_1Hr * a.d_cn_1HrSmoPerCent
    f += a.d_cn_1Hr * (1.0 - a.d_cn_1HrSmoPerCent)

    s += a.d_cn_10Hr * a.d_cn_10HrSmoPerCent
    f += a.d_cn_10Hr * (1.0 - a.d_cn_10HrSmoPerCent)

    s += a.d_cn_100Hr * a.d_cn_100HrSmoPerCent
    f += a.d_cn_100Hr * (1.0 - a.d_cn_100HrSmoPerCent)

    af_1kSmo = a.d_cn_1kHr * a.d_cn_1kSmoPerCent
    af_1kFla = a.d_cn_1kHr * (1.0 - a.d_cn_1kSmoPerCent)

    af_Smo = s
    af_Fla = f

    return af_1kFla, af_1kSmo, af_Fla, af_Smo
#flasmo_test1 = FlaSmo()

'''
 Name: ES_Calc_New
 -----> Revised 8-25-18
        Stopped using d_pcSmo (from FireIntensity()) and started using the
        individual fuel component flame/smolder info acquired in 
        FireIntensity
 Desc: Calculate the Emissions and save totals (keeps running totals)
       This function gets called for each time step.
       The amounts and totals are put in the ES (Emission Struct)
 NOTE: The ES struct has to be initialized 'ES_Init' function before
        using so final total variables in the struct get zero'd
 

 Note-2: 8-20-18 start using the percent smoldering calculated from the
          individual consumed amounts - insted of values passed into 
          this function
 Note-3: Looking at the indivual component loads and the Wood Liter amount
         coming into this function (both from FireIntensity) seem to be 
         the same, but using the indivual amounts is a better reflection
         or whats in flaming or smolder, verse the overall percent
         smoldering that gets passed in here
 NOTE: input consumed amounts are ---> Kilograms per square meter
       emissions are calculated ----> Grams per square meter

   In: d_WooLit.....Wood and Litter consumed for current time step

       d_Duff.......Duff consumed for current time step
       d_HSFB.......Herb,Shrub,Foliage,Branch, comsumed amounts
 
 NOTE: Not Used with new revised procedure 
       d_pcSmo......percent of Wood/Litter load that was consumed by
                     smoldering

       d_time.......time in seconds of time step, 60,75,90, etc..
 In/Out: a_ES........The emission amounts for the time step are placed
                      in here, also they are added to the running totals
                      that are alss in this struct
  Ret: 1 OK - 0 Error
'''

def consumption_calc(con_amount:consumption_t, d_WooLit, d_DuffCon, d_HSFBCon, d_time, f_FireInt):
    
    #get wood lit consumed in smolder and flame
    f_Fla1k, f_Smo1k, f_FlaWL, f_SmoWL  = FlaSmo(con_amount)

    
    f_Fla1k = con_amount.d_cn_1kHrFla 
    f_Smo1k = con_amount.d_cn_1kHrSmo 
    d_DuffCon = con_amount.d_DuffCon
    d_HSFBCon = con_amount.d_HSFBCon
    d_Flame = f_FlaWL + f_Fla1k + d_HSFBCon #flaming wood lit 1k herb shr fol bra
    d_Smolder = f_SmoWL + f_Smo1k + d_DuffCon #smolder wood lit 1k duff
   
    #consumed running totals
    con_amount.dN_FlaCon += d_Flame
    con_amount.dN_SmoCon += d_Smolder
    
    con_amount.dN_count = con_amount.dN_count + 1
    

    #save last timestep with consumed amount
    if f_FireInt > gf_CriInt:
        if con_amount.d_FlaCon > 0.00001:
            con_amount.d_FlaDur = d_time
    if con_amount.d_SmoDur > 0.0001:
        con_amount.d_SmoDur = d_time
        

        
       
    
 

    
    
    