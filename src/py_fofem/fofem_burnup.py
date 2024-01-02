import logging
import math

from .fofem_burnup import TIgnite
from .fofem_datatypes import DuffCon, FuelloadInput, SimParams, ConOutput
from .fofem_duff import duff_manager
from .fofem_es_calc import es_calc
from .fofem_globdefines import Global_Vars
from .fofem_utils import loc, tpa_to_kisq

glob_defines = Global_Vars()

# Run Burnup


# Name: BRN_Intensity
# Desc: Calculate Intensity for Herb, Shrub, Foliage and Branch
# A = heat content BTU/lb
# B = convert tons to lb
# C = convert ft2 to acre
# D = convert min to sec
# E = convert BTU/ft2/sec to kW/m2
# In: f_Con....Consumed amount (herb+shrub+foliage+branch)
# Ret: intensity


def BRN_Intensity(f_con, f_sec):
    a = 8000
    b = 2000
    c = 43560
    d = f_sec
    e = 11.35
    f = a * b / c / d * e
    f = f * f_con
    return f


# Name: Duff_CPTS
# Desc: Calc the Duff Consumed per time step.
#    This also adjusts the total Duff that is remaining to be consumed
#    This function maintains the Total amount of Duff that has not be used yet, so when the Total gets down to or near 0 the function will return 0 or the small remaining amount.
# In: d_Duf_CPT.....duff to be consumed per second
#    d_timeSec.....number of seconds
# In/Out: *ad_Duf_ConTot.....running amount of Total Duff, whatever is
#                            calculated and returned is deducted from here
# Ret:  d_AmtCon......Amount Consumed.


def Duff_CPTS(con, d_Duf_CPT, d_timeSec):
    if con.ad_Duf_ConTot == 0:  # no duff left
        return 0
    if d_Duf_CPT == 0:  # nothing being consumed
        return 0

    d_AmtCon = d_Duf_CPT * d_timeSec

    if con.ad_Duf_ConTot >= d_AmtCon:  # check if there is enough left to consumed
        con.ad_Duf_ConTot = con.ad_Duf_ConTot - d_AmtCon  # reduce total
        return d_AmtCon
    else:  # not enough left so consumed the rest
        d_AmtCon = con.ad_Duf_ConTot
        con.ad_Duf_ConTot = 0
        return d_AmtCon


# wodot , ash , htval , maxno , number , maxkl , area , fint , fi )
# Computes fi = site avg fire intensity given the burning rates of all
# interacting pairs of fuel components [ wodot ] , the mineral ash content
# of each component [ ash ] , the heat of combustion value [ htval ] for
# each , and the number of fuel components [ number ] , where max = maxno.
# fi is in kW / sq m , while htval is in J / kg.
# fint( k ) is the correction to fi to adjust
# the intensity level to be the local value where size k is burning.
# Out: ad_pcSmoCon......percent that was consumed in Smoldering
# Ret: Fire Intensity


def FireIntensity():

    d_TotFla = 0
    d_TotSmo = 0

    #    #a kludge to save what the "Start" function was trashing, only happens 1st time step
    #    if gd_Fudge1 != 0:
    #       wodot[0] = gd_Fudge1
    #        gd_Fudge1 = 0
    #
    #   if gd_Fudge2 != 0:
    #        wodot[1] = gd_Fudge2
    #        gd_Fudge2 = 0

    sum = noduffsum = wnoduffsum = 0

    # TODO: index more python style
    for k in range(1, glob_defines.number + 1):
        wdotk = wnoduff = 0.0

        for l in range(k + 1):
            kl = loc(k, l)
            wdotk += glob_defines.wodot[kl]

        term = (1.0 - glob_defines.ash[k - 1]) * glob_defines.htval[k - 1] * wdotk * 1e-03
        ark = glob_defines.area[k - 1]

        if ark > glob_defines.e_small:
            glob_defines.fint[k - 1] = term / ark - term
        else:
            glob_defines.fint[k - 1] = 0.0

        k0 = loc(k, 0)
        wnoduff = wdotk - glob_defines.wodot[k0]

        noduffterm = (1.0 - glob_defines.ash[k - 1]) * glob_defines.htval[k - 1] * wnoduff * 1e-03

        if wnoduff > 0.0:
            fracf = wnoduff / wdotk
            test = fracf * glob_defines.fint[k - 1]
        else:
            test = 0.0

        # smoldering or flaming decision
        if test > 15 / ark - 15:  # 15 KW m-2 is switch
            d_TotFla = d_TotFla + wnoduff
            phase = "F"
        else:
            d_TotSmo = d_TotSmo + wnoduff
            phase = "S"

        # dump file for testing
        x = 15 / ark - 15
        compdump(test, x, term, phase, wnoduff, glob_defines.sigma[k - 1])
        sum = sum + term
        noduffsum = noduffsum + noduffterm
        wnoduffsum = wnoduffsum + wnoduff

        d = d_TotFla + d_TotSmo  # total consumed
    return sum


# Name: tempf
# Desc: Returns a fire environment temperature , TEMPF , given the fire intensity
#      q in kW / square meter , the ambient temperature tamb in Kelvins, and the
#      dimensionless mixing parameter r.


def TempF(q, r):
    err = 1.0e-04
    aa = 20.0

    # check because this would do a divide by 0,
    if q != 0:
        term = r / (aa * q)
    else:
        term = 0
    logging.debug("term = " + str(term))
    rlast = r
    while True:
        den = 1.0 + term * (rlast + 1.0) * (rlast * rlast + 1.0)
        rnext = 0.5 * (rlast + 1.0 + r / den)
        test = math.fabs(rnext - rlast)
        logging.debug("den = " + str(den) + ", rnext = " + str(rnext) + ", test = " + str(test))

        if test < err:
            tempf = rnext * glob_defines.tamb
            logging.debug("Tamb = " + str(glob_defines.tamb))
            break

        rlast = rnext

    return tempf


#  subroutine TIGNIT( tpam , tpdr , tpig , tpfi , cond ,
#   +                   chtd , fmof , dend , hbar , tmig )
#   tpam = ambient temperature , K
#   tpdr = fuel temperature at start of drying , K
#   tpig = fuel surface temperature at ignition , K
#   tpfi = fire environment temperature , K
#   cond = fuel ovendry thermal conductivity , W / m K
#   chtd = fuel ovendry specific heat capacity , J / kg K
#   fmof = fuel moisture content , fraction dry weight
#   dend = fuel ovendry density , kg / cu m
#   hbar = effective film heat transfer coefficient [< HEATX] W / sq m K
#   tmig = predicted time to piloted ignition , s


def ff(x, tpfi, tpig):
    a03 = -1.3371565
    a13 = 0.4653628
    a23 = -0.1282064

    b03 = a03 * (tpfi - tpig) / (tpfi - glob_defines.tamb)
    return b03 + x * (a13 + x * (a23 + x))


def TIgnite(tpdr, tpig, tpfi, cond, chtd, fmof, dend, hbar):
    # TODO, C code gets stuck in infinite loop for certain values like high tamb
    pinv = 2.125534
    hvap = 2.177e06
    cpm = 4186.0
    conc = 4.27e-04

    xlo = 0.0
    xhi = 1.0

    for count in range(10000):
        xav = 0.5 * (xlo + xhi)
        fav = ff(xav, tpfi, tpig)

        if abs(fav) > glob_defines.e_small:
            if fav < 0.0:
                xlo = xav
            if fav > 0.0:
                xhi = xav
            if count == 9999:
                logging.warning("TIgnite loop forced stop at 10 000 iterations, not on its own")
        else:
            break

    beta = pinv * (1.0 - xav) / xav
    conw = cond + conc * dend * fmof
    dtb = tpdr - glob_defines.tamb
    dti = tpig - glob_defines.tamb
    ratio = (hvap + cpm * dtb) / (chtd * dti)
    rhoc = dend * chtd * (1.0 + fmof * ratio)
    tmig = math.pow(beta / hbar, 2) * conw * rhoc

    return tmig


# Name: HeatExchange
# Desc: Given horizontal windspeed u at height d [top of fuelbed], cylindrical
# fuel particle diameter dia, fire environment temperature tf, and mean
# surface temperature, ts, returns film heat transfer coefficient
# hfm and an "effective" film heat transfer coefficient including radiation
# heat transfer, hbar.  Using the wood's thermal conductivity, cond, the
# modified Nusselt number [ enu ] used to estimate onset of surface drying
# is returned as well.
# in: u ....horizontal windspeed at top of fuelbed
#    d ....height of fuelbed
#    dia ..fuel particle diameter
#    tf ...fire environment temp
#    ts ...mean surface temp
#    cond .woods thermal conductivity
# out:
# ret:hfm ...film heat transfer coefficient
#    hbar ..radiation heat transfer coefficient
#    enu...Nussult number


def HeatExchange(u, d, dia, tf, ts, cond):
    g = 9.8  # gravity
    vis = 7.5e-5
    a = 8.75e-3
    b = 5.75e-5
    rad = 5.76e-8
    fmfac = 0.382
    hradf = 0.5

    if dia > b:
        v = math.sqrt((u * u) + (0.53 * g * d))
        re = (v * dia) / vis
        enuair = 0.344 * math.pow(re, 0.56)
        conair = a + (b * tf)
        fac = math.sqrt(abs(tf - ts) / dia)
        hfmin = fmfac * math.sqrt(fac)
        hfm = max(((enuair * conair) / dia), hfmin)
    else:
        hfm = 0

    hrad = hradf * rad * (tf + ts) * ((tf**2) + (ts**2))
    hbar = hfm + hrad
    enu = (hbar * dia) / cond
    return (hfm, hbar, enu)


def DryTime(enu, theta):
    p = 0.47047
    xl = 0
    xh = 1
    for n in range(0, 15):
        xm = 0.5 * (xl + xh)
        if func(xm, theta) < 0:
            xl = xm
        else:
            xh = xm
    x = (1 / xm - 1) / p
    tau = (0.5 * x / enu) ** 2
    return tau


def func(h, theta):
    a = 0.7478556
    b = 0.4653628
    c = 0.1282064
    return h * (b - h * (c - h)) - (1.0 - theta) / a


def Get_Cons(d_old, d_new):
    return d_old - d_new


# Name: Start
# Desc: Initialize time varying quantities and set up work( k )
#      The diameter reduction rate of fuel component k is given
#      by the product of the rate of heat transfer to it, per
#      unit surface area, and the quantity work( k )


def start(dt, now):
    rindef = 1.0e30
    gd_Fudge1 = 0
    gd_Fudge2 = 0

    ad_Con = 0

    for k in range(1, glob_defines.number + 1):  # do k = 1, number
        glob_defines.fout[k - 1] = 0.0
        glob_defines.flit[k - 1] = 0.0
        glob_defines.alfa[k - 1] = glob_defines.condry[k - 1] / (
            glob_defines.dendry[k - 1] * glob_defines.cheat[k - 1]
        )

        # effect of moisture on burning rate (scale factor)
        delm = 1.67 * glob_defines.fmois[k - 1]
        # effect of componant mass density (empirical)
        heatk = glob_defines.dendry[k - 1] / 446.0
        # empirical burn rate factor J/cu m -K
        heatk = heatk * 2.01e06 * (1.0 + delm)
        # normalize out driving temperature difference (Tfire-Tchar) to
        # average value of ab experiments used to find above constants
        glob_defines.work[k - 1] = 1.0 / (255.0 * heatk)

        for l in range(0, k + 1):  #do l = 0, k
            kl = loc(k, l) 
            glob_defines.tout[kl] = rindef #time larger of componants is extinguished (burned out)
            glob_defines.tign[kl] = rindef #time of ignition for larger componant
            glob_defines.tdry[kl] = rindef #time of drying start of larger componant
            glob_defines.tcum[kl] = 0.0 #cumulative temp integral for qcum
            glob_defines.qcum[kl] = 0.0 #cumulative heat input to larger of componant pair
        #end for k
    
    #make first estimate of drying times for all componants
    #these times are usually brief and make litte or no difference
    r = glob_defines.r0 + 0.25 * glob_defines.dr #calc mixing parameter r where r = min r + (max r - min r) = max r
    tf = TempF(glob_defines.fi, r) #calc temp of fire environment, inputs are fire intensity and mixing parameter
    ts = glob_defines.tamb #surface temperature is ambient temperature

    if tf <= (glob_defines.tpdry + 10.0): #check if the fire environment temperature is hotter (by 10 K) than the temp where all fuel componants start drying
        return 1            #stop, igniting fire cannot fry fuel

    thd = (glob_defines.tpdry - ts) / (tf - ts) #calc theta, the dimensionless temperature rise required for the start of surface drying
    tx = 0.5 * (ts + glob_defines.tpdry) #average between surface temp and temp required for all fuel componants to start drying

    for k in range(1, glob_defines.number + 1): #do k=1, number , number is actual number of fuel componants
        factor = glob_defines.dendry[k - 1] * glob_defines.fmois[k - 1] #dry density * fuel moisture of componant k
        conwet = glob_defines.condry[k - 1] + 4.27e-04 * factor #ovendry thermal conductivity of k * factor and constant
        for l in range(0, k + 1):
            kl = loc(k, l)
            dia = glob_defines.diam[kl] #save diameter reduction rate
        
            hf, hb, en = HeatExchange(dia, tf, tx, conwet) #calc hf (film heat transfer coefficient), 
                                                              #hb ("effective" film heat transfer coefficient including radiation heat transfer), 
                                                              #c (wood's thermal conductivity)
                                                              #en (themodified Nusselt number used to estimate onset of surface drying)
            dryt = DryTime(en, thd) #dimentionless time required to acheive dimensionless temperature rise required for the start of drying
            cpwet = glob_defines.cheat[k - 1] + glob_defines.fmois[k - 1] * glob_defines.ch2o #heat capacity of non dry componant
            fac = (0.5 * dia) ** 2 / conwet # specific conductance per unit area of non dry wood
            fac = fac * glob_defines.dendry[k - 1] * cpwet #account for changing fac as drying occurs
            dryt = fac * dryt #acount for change in time required for drying as the heat capacoity and conductivity of the wood change as it dries. 
            glob_defines.tdry[kl] = dryt #save dimentionless time required to acheive dimensionless temperature rise required for the start of drying
            
    # Next, determine which conponants are alight in spreading fire
    tsd = glob_defines.tpdry  #temp where all fuel componants start drying
    for k in range(1, glob_defines.number + 1): #do k = 1, number
        c = glob_defines.condry[k - 1] #oven dry conductivity
        tigk = glob_defines.tpig[k - 1] #temp of ignition in K
        for l in range(0, k + 1): #do l = 0, k
            kl = loc(k, l) 
            dryt = glob_defines.tdry[kl] #dimentionless time required to acheive dimensionless temperature rise required for the start of drying
            if dryt >= dt: #check if the the time rewuied for the start of drying is longer than a timestep
                continue
            dia = glob_defines.diam[kl] #diameter reduction rate
            ts = 0.5 * (tsd + tigk) #surface temperature = average surface drying temp and ignition temp
            hf, hb, en = HeatExchange(dia, tf, ts, c) #calc hf (film heat transfer coefficient), 
                                                      #hb ("effective" film heat transfer coefficient including radiation heat transfer), 
                                                      #c (wood's thermal conductivity)
                                                      #en (themodified Nusselt number used to estimate onset of surface drying)
            dtcum = max((tf - ts) * dt, 0.0)  #cumulative temp change for the timestep = difference between fire env temp and surface temp * timestep          
            glob_defines.tcum[kl] += dtcum 
            glob_defines.qcum[kl] += hb * dtcum #cumulative heat input to larger of pair , J / sq m 
            he = glob_defines.qcum[kl] / glob_defines.tcum[kl] #heat input over time
            dtef = glob_defines.tcum[kl] / dt #heat input per timestep
            thd = (glob_defines.tpdry - glob_defines.tamb) / dtef #new theta, the dimensionless temperature rise required for the start of surface drying
            if thd > 0.9:
                continue
            biot = he * dia / conwet #biot number, dimentionless quantity similar to nussult number
            dryt = DryTime(biot, thd) #dimentionless time required to acheive dimensionless temperature rise required for the start of drying
            cpwet = glob_defines.cheat[k - 1] + glob_defines.ch2o * glob_defines.fmois[k - 1] #heat capacity of non dry componant
            fac = (0.5 * dia) ** 2 / conwet # specific conductance per unit area of non dry wood
            fac = fac * cpwet * glob_defines.dendry[k - 1] #account for changing fac as drying occurs
            glob_defines.tdry[kl] = fac * dryt #account for change in time required for drying as the heat capacoity and conductivity of the wood change as it dries. 

    nlit = 0
    trt = rindef
    
    #determine minimum ignition time and verify ignition exists
    for k in range(1, glob_defines.number + 1): #do k = 1, number
        if glob_defines.flit[k - 1] > 0.0: #check if fraction of each component currently alight is greater than 0
            nlit += 1
        for l in range(0, k + 1):  # do l = 0, k
            kl = loc(k, l)
            trt = min(trt, glob_defines.tign[kl])

    if nlit == 0:
        return 2  # stop, START ignites no fuel

    # deduct trt from all time estimates, resetting time origin
    for k in range(1, glob_defines.number + 1):  # do k = 1, number
        for l in range(0, k + 1):  # do l =0, k
            kl = loc(k, l)
            if glob_defines.tdry[kl] < rindef:
                glob_defines.tdry[kl] -= trt
            if glob_defines.tign[kl] < rindef:
                glob_defines.tign[kl] -= trt
                
    #Now go through all component pairs and establish burning rates
    #for all componants that are ignited, extrapolate to end time dt
    for k in range(1, glob_defines.number + 1): #do k = 1, number
        if glob_defines.flit[k - 1] == 0.0:      #not ignited
            for l in range(0, k + 1): #do l = 0, k
                kl = loc(k, l)
                glob_defines.ddot[kl] = 0.0 #diameter reduction rate , larger of pair , m / s
                glob_defines.tout[kl] = rindef #burnout time of larger component of pairs
                glob_defines.wodot[kl] = 0.0 #dry loading loss rate for larger of pair
        else: #ignited
            ts = glob_defines.tchar[k - 1] #surface temp is char temp
            c = glob_defines.condry[k - 1] #conductivity is oven dry conductivity
            for l in range(0, k + 1):
                kl = loc(k, l)
                dia = glob_defines.diam[kl]
                hf, hb, c, e = HeatExchange(dia, tf, ts, c) #calc hf (film heat transfer coefficient), 
                                                              #hb ("effective" film heat transfer coefficient including radiation heat transfer), 
                                                              #c (wood's thermal conductivity)
                                                              #en (themodified Nusselt number used to estimate onset of surface drying)
                glob_defines.qdot[kl][now - 1] = hb * max((tf - ts), 0.0) #history ( post ignite ) of heat transfer rate 
                aint = (c / hb) ** 2
                ddt = dt - glob_defines.tign[kl] #time since ignition
                glob_defines.acum[kl] = aint * ddt #heat pulse area for historical rate averaging
                glob_defines.ddot[kl] = glob_defines.qdot[kl][now - 1] * glob_defines.work[k - 1] #diameter reduction rate , larger of pair , m / s
                                                                                                    #product of the rate of heat transfer to it, per unit surface area, and the quantity work( k )
                glob_defines.tout[kl] = dia / glob_defines.ddot[kl]       #time burned out is diameter/diameter reduction rate
                dnext = max(0.0, (dia - ddt * glob_defines.ddot[kl])) #new diameter = old diameter - time since ignition * diameter reduction rate
                wnext = glob_defines.WOO[kl] * (dnext / dia) ** 2 #update fuel load
                glob_defines.wodot[kl] = (glob_defines.WOO[kl] - wnext) / ddt #dry loading loss rate for larger of pair
                glob_defines.diam[kl] = dnext #set new diameter
                d_ConWooLit += Get_Cons(glob_defines.WOO[kl], wnext) #consumed woody fuels and litter

                glob_defines.WOO[kl] = wnext #set new dry loading of ignition pairs

                df = 0.0
                if dnext <= 0.0: #no fuel left
                    df = glob_defines.xmat[kl] #consolidated interaction matrix
                    if kl == 0:
                        gd_Fudge1 = glob_defines.wodot[kl]
                    else:
                        gd_Fudge2 = glob_defines.wodot[kl]
                    glob_defines.wodot[kl] = 0.0
                    glob_defines.ddot[kl] = 0.0

                glob_defines.flit[k - 1] -= df #update fraction of each component currently alight
                glob_defines.fout[k - 1] += df #update fraction of each component currently gone out

    ncalls = 0
    return 0


# subroutine STEP( dt , MXSTEP , now , maxno , number , wo , alfa ,
#  +                 dendry , fmois , cheat , condry , diam , tpig ,
#  +                 tchar , xmat , tambb , tpdry , fi , flit , fout ,
#  +                 tdry , tign , tout , qcum , tcum , acum , qdot ,
#  +                 ddot , wodot , work , u , d , r0 , dr , ch2o ,
#  +                 ncalls , maxkl , tin , fint , fid )#
# Updates status of all fuel component pairs and returns a snapshot#
#  Input parameters:#
#       tin =           start of current time step
#       dt =            time step , sec
#       MXSTEP =        max dimension of historical sequences
#       now =           index marks end of time step
#       maxno =         max number of fuel components
#       number =        actual number of fuel components
#       wo =            current ovendry loading for the larger of
#                       each component pair, kg / sq m
#       alfa =          dry thermal diffusivity of component , sq m / s
#       dendry =        ovendry density of component , kg / cu m
#       fmois =         moisture fraction of component
#       cheat =         specific heat capacity of component , J / kg K
#       condry =        ovendry thermal conductivity , w / sq m K
#       diam =          current diameter of the larger of each
#                       fuel component pair , m
#       tpig =          ignition temperature ( K ) , by component
#       tchar =         end - pyrolysis temperature ( K ) , by component
#       xmat =          table of influence fractions between components
#       tambb =         ambient temperature ( K )
#       tpdry =         temperature ( all components ) start drying ( K )
#       fi =            current fire intensity ( site avg ) , kW / sq m
#       work( k ) =     factor of heat transfer rate hbar * (Tfire - Tchar)
#                       that yields ddot( k )
#       fint( k ) =     correction to fi to compute local intensity
#                       that may be different due to k burning
#       fid =           fire intensity due to duff burning ... this is
#                       used to up the fire intensity for fuel pieces
#                       that are burning without interacting with others
#       plus the following constants and bookkeeping parameters
#       u , d , r0 , dr , ch20 , ncalls , maxkl#
#  Parameters updated [input and output]#
#       ncalls =        counter of calls to this routine ...
#                               = 0 on first call or reset
#                               cumulates after first call
#       flit =          fraction of each component currently alight
#       fout =          fraction of each component currently gone out
#       tdry =          time of drying start of the larger of each
#                       fuel component pair
#       tign =          ignition time for the larger of each
#                       fuel component pair
#       tout =          burnout time of larger component of pairs
#       qcum =          cumulative heat input to larger of pair , J / sq m
#       tcum =          cumulative temp integral for qcum ( drying )
#       acum =          heat pulse area for historical rate averaging
#       qdot =          history ( post ignite ) of heat transfer rate
#                       to the larger of component pair , W / sq m
#       ddot =          diameter reduction rate , larger of pair , m / s
#       wodot =         dry loading loss rate for larger of pair#
#  Constant parameters#
#       u =             mean horizontal windspeed at top of fuelbed
#       d =             fuelbed depth
#       r0 =            minimum value of mixing parameter
#       dr =            max - min value of mixing parameter
#       ch2o =          specific heat capacity of water , J / kg K
#       hvap =          heat of vaporization of water , J / kg


def Step(dt, tin, fid, ncalls, ad_Con):
    nspan = 0
    now = ncalls
    tnow = tin
    tnext = tnow + dt
    tifi = tnow - ((now - 1) * dt)  # time when fire ignition phase ended ( at now = 1 )

    rindef = 1.0e30
    qdavg = 0.0
    qdsum = 0.0
    tspan = 0.0
    deltim = 0.0

    ad_Con = 0
    ncalls += 1

    for k in range(1, glob_defines.number + 1):
        c = glob_defines.condry[k - 1]

        for l in range(k + 1):
            kl = loc(k, l)
            tdun = glob_defines.tout[kl]

            if tnow >= tdun:  # see if k of ( k , l ) pair burned out
                glob_defines.ddot[kl] = 0.0
                glob_defines.wodot[kl] = 0.0
                continue  # Go to 10

            if tnext >= tdun:
                tgo = tdun - tnow
                glob_defines.ddot[kl] = glob_defines.diam[kl] / tgo
                glob_defines.wodot[kl] = glob_defines.WOO[kl] / tgo
                ad_Con += Get_Cons(glob_defines.WOO[kl], 0.0)
                glob_defines.WOO[kl] = 0.0
                glob_defines.diam[kl] = 0.0
                continue

            # See if k of ( k , l ) pair burned out
            tlit = glob_defines.tign[kl]

            if tnow >= tlit:
                ts = glob_defines.tchar[k - 1]

                if l == 0:
                    r = glob_defines.r0 + 0.5 * glob_defines.dr
                    gi = glob_defines.fi + fid
                elif l == k:
                    r = glob_defines.r0 + 0.5 * (1.0 + glob_defines.flit[k - 1]) * glob_defines.dr
                    gi = glob_defines.fi + glob_defines.flit[k - 1] * glob_defines.fint[k - 1]
                else:                                       #(l!=0 && l!=k)
                    r = glob_defines.r0 + 0.5 * (1.0 + glob_defines.flit[l - 1]) * glob_defines.dr
                    gi = glob_defines.fi + glob_defines.fint[k - 1] + glob_defines.flit[l - 1] * glob_defines.fint[l - 1]

                tf = TempF(gi, r)
                dia = glob_defines.diam[kl]
                HeatExchange(dia, tf, ts, glob_defines.hf, glob_defines.hb, c)
                qqq = glob_defines.hb * max(tf - ts, 0.0)
                tst = max(tlit, tifi)
                nspan = max(1, round((tnext - tst) / dt))  # nint((tnext-tst)/dt))

                if nspan <= glob_defines.MXSTEP:
                    glob_defines.qdot[kl][nspan - 1] = qqq
                else:  # do mu = 2 , MXSTEP
                    for mu in range(2, glob_defines.MXSTEP + 1):
                        glob_defines.qdot[kl][mu - 2] = glob_defines.qdot[kl][mu - 1]
                    glob_defines.qdot[kl][glob_defines.MXSTEP - 1] = qqq

                aint = math.pow(2, c / glob_defines.hb)
                glob_defines.acum[kl] += aint * dt
                tav1 = tnext - tlit
                tav2 = glob_defines.acum[kl] / glob_defines.alfa[k - 1]
                tav3 = pow(2, dia / 4.0) / glob_defines.alfa[k - 1]
                tavg = tav1

                if tav2 < tavg:
                    tavg = tav2

                if tav3 < tavg:
                    tavg = tav3

                index = min(nspan, glob_defines.MXSTEP)  # index = 1+min(nspan, MXSTEP)
                qdsum = 0.0
                tspan = 0.0
                deltim = dt

                for index in range(index, 0, -1):
                    index -= 1

                    if index == 0:  # ==1
                        deltim = tnext - tspan - tlit

                    if tspan + deltim >= tavg:
                        deltim = tavg - tspan

                    qdsum += glob_defines.qdot[kl][index] * deltim
                    tspan += deltim

                    if tspan >= tavg:
                        break

                qdavg = max(qdsum / tspan, 0.0)
                glob_defines.ddot[kl] = qdavg * glob_defines.work[k - 1]
                dnext = max(0.0, dia - dt * glob_defines.ddot[kl])
                wnext = glob_defines.WOO[kl] * pow(2, dnext / dia)

                if dnext == 0.0 and glob_defines.ddot[kl] > 0.0:
                    glob_defines.tout[kl] = tnow + dia / glob_defines.ddot[kl]
                elif 0.0 < dnext < dia:
                    rate = dia / (dia - dnext)
                    glob_defines.tout[kl] = tnow + rate * dt

                if qdavg <= glob_defines.MXSTEP:  # <=20.0 in Albini's code
                    glob_defines.tout[kl] = 0.5 * (tnow + tnext)

                ddt = min(dt, (glob_defines.tout[kl] - tnow))
                glob_defines.wodot[kl] = (glob_defines.WOO[kl] - wnext) / ddt
                glob_defines.diam[kl] = dnext
                ad_Con += Get_Cons(glob_defines.WOO[kl], wnext)
                glob_defines.WOO[kl] = wnext
                continue

            # See if k of ( k , l ) has reached outer surface drying stage yet
            dryt = glob_defines.tdry[kl]

            if tnow >= dryt and tnow < tlit:
                if l == 0:
                    r = glob_defines.r0
                    gi = glob_defines.fi + fid
                elif l == k:
                    r = glob_defines.r0
                    gi = glob_defines.fi
                else:  # if(l!=0 && l!=k)
                    r = glob_defines.r0 + 0.5 * glob_defines.flit[l - 1] * glob_defines.dr
                    gi = glob_defines.fi + glob_defines.flit[l - 1] * glob_defines.fint[l - 1]

                tf = TempF(gi, r)
                ts = glob_defines.tamb
                dia = glob_defines.diam[kl]
                # TODO: what are hf, hb, e?
                HeatExchange(dia, tf, ts, hf, hb, c, e)
                # call heatx( u , d , dia , tf , ts , hf , hb , c , e )
                dtemp = max(0.0, tf - ts)
                dqdt = glob_defines.hb * dtemp
                glob_defines.qcum[kl] += dqdt * dt
                glob_defines.tcum[kl] += dtemp * dt
                dteff = glob_defines.tcum[kl] / (tnext - dryt)
                heff = glob_defines.qcum[kl] / glob_defines.tcum[kl]
                tfe = ts + dteff
                dtlite = rindef

                if tfe > (glob_defines.tpig[k - 1] + 10.0):
                    dtlite = TIgnite(
                        glob_defines.tpdry,
                        glob_defines.tpig[k - 1],
                        tfe,
                        glob_defines.condry[k - 1],
                        glob_defines.cheat[k - 1],
                        glob_defines.fmois[k - 1],
                        glob_defines.dendry[k - 1],
                        heff,
                    )

                glob_defines.tign[kl] = 0.5 * (dryt + dtlite)

                # If k will ignite before time step over , must interpolate
                if tnext > glob_defines.tign[kl]:
                    ts = glob_defines.tchar[k - 1]
                    HeatExchange(dia, tf, ts, hf, hb, c, e)
                    glob_defines.qdot[kl][0] = hb * max(tf - ts, 0.0)

                continue
            # end if

            # If k of ( k , l ) still coming up to drying temperature , accumulate
            # heat input and driving temperature difference , predict drying start
            if tnow < dryt:
                factor = glob_defines.fmois[k - 1] * glob_defines.dendry[k - 1]
                conwet = glob_defines.condry[k - 1] + 4.27e-04 * factor
            if l == 0:
                r = glob_defines.r0
                gi = glob_defines.fi + fid
            elif l == k:
                r = glob_defines.r0
                gi = glob_defines.fi
            else:
                r = glob_defines.r0 + 0.5 * glob_defines.flit[l - 1] * glob_defines.dr
                gi = glob_defines.fi + glob_defines.flit[l - 1] * glob_defines.fint[l - 1]

            tf = TempF(gi, r)

            if tf <= (glob_defines.tpdry + 10.0):
                continue

            dia = diam[kl]
            ts = 0.5 * (glob_defines.tamb + glob_defines.tpdry)

            HeatExchange(dia, tf, ts, hf, hb, c, e)

            dtcum = max((tf - ts) * dt, 0.0)
            glob_defines.tcum[kl] += dtcum
            glob_defines.qcum[kl] += hb * dtcum
            he = glob_defines.qcum[kl] / glob_defines.tcum[kl]
            dtef = glob_defines.tcum[kl] / tnext
            thd = (glob_defines.tpdry - glob_defines.tamb) / dtef

            if thd > 0.9:
                continue

            biot = he * dia / conwet
            dryt = DryTime(biot, thd)
            cpwet = glob_defines.cheat[k - 1] + glob_defines.ch2o * glob_defines.fmois[k - 1]
            fac = pow(2, 0.5 * dia) / conwet
            fac = fac * cpwet * glob_defines.dendry[k - 1]
            glob_defines.tdry[kl] = fac * dryt

            if glob_defines.tdry[kl] < tnext:
                ts = glob_defines.tpdry
                HeatExchange(dia, tf, ts, hf, hb, c, e)
                dqdt = hb * (tf - ts)
                delt = tnext - glob_defines.tdry[kl]
                glob_defines.qcum[kl] = dqdt * delt
                glob_defines.tcum[kl] = (tf - ts) * delt

            
            #tbar not used anywhere  tbar=0.5*(tpdry+tpig[k-1]);
            #See if ignition to occur before time step complete 
            if tf <= (glob_defines.tpig[k - 1] + 10.0):
                continue

            dtlite = TIgnite(
                glob_defines.tpdry,
                glob_defines.tpig[k - 1],
                tf,
                glob_defines.condry[k - 1],
                glob_defines.cheat[k - 1],
                glob_defines.fmois[k - 1],
                glob_defines.dendry[k - 1],
                glob_defines.hb,
            )
            glob_defines.tign[kl] = 0.5 * (glob_defines.tdry[kl] + dtlite)

            if tnext > glob_defines.tign[kl]:
                ts = glob_defines.tchar[k - 1]
                glob_defines.qdot[kl][0] = hb * max(tf - ts, 0.0)
            # end for l
            # end for k


# update fractions ignited and burned out, to apply to next step start
for k in range(1, glob_defines.number + 1):
    glob_defines.flit[k - 1] = 0.0
    glob_defines.fout[k - 1] = 0.0

    for l in range(k + 1):
        kl = loc(k, l)

        if glob_defines.tnext >= glob_defines.tign[kl]:
            flag = True
        else:
            flag = False

        if flag and glob_defines.tnext <= glob_defines.tout[kl]:
            glob_defines.flit[k - 1] += glob_defines.xmat[kl]

        if glob_defines.tnext > glob_defines.tout[kl]:
            glob_defines.fout[k - 1] += glob_defines.xmat[kl]


# Name: DuffBurn
# Desc: Duff burning rate (ergo, intensity) and duration
#  In: f_DufConPerCent.....Duff Consumed Percent Fofem calculation
#                          as a whole number, we convert it in here
#      wdf......Duff Dry Weight
#      dfm......Duff Moisture
#
# Out: *dfi..........Duff Fire Intensity
#      *tdf..........Amount of Time Duff will burn out
#      *ad_Duf_CPTS..Amount of Duff Consumed Per Time Step


def DuffBurn(wdf, dfm, f_DufConPerCent):
    dfi = 0
    tdf = 0
    ad_Duf_CPTS = 0

    if wdf <= 0 or dfm >= 1.96:  # no consumption will occur
        f_DufConPerCent = 0

    dfi = 11.25 - 4.05 * dfm
    ff = f_DufConPerCent / 100
    tdf = 10000 * ff * wdf / (7.5 - 2.7 * dfm)

    if tdf == 0:  # prevent division by 0
        ad_Duf_CPTS = 0
    else:
        ad_Duf_CPTS = (ff * wdf) / tdf

    return ad_Duf_CPTS, tdf, dfi  # duff consumed per timestep


# NAME: OvLaps
#
# wdry , sigma , dendry , ak , number , maxno , maxkl , beta , elam , alone , area )
#  Computes the interaction matrix elam( j , k ) which apportions the
#  influence of smaller and equal size pieces on each size class for the
#  purpose of establishing the rates at which the elements burn out.
#  Input quantities are:  wdry , the ovendry mass per unit area of each
#  element available for burning after the passage of the igniting surface
#  fire;  sigma , the particle's surface / volume ratio , and dendry , the
# ovendry mass density of the particle; ak a dimensionless parameter that
#  scales the planform area of a particle to its area of influence. There
#  are "number" separate particle classes, of a maximum number = maxno.
#  It is assumed that the lists are ordered on size class (nonincreasing
#  surface / volume ratio). List "alone" gives the fraction of each loading
#  that is not influenced by any other category.
#  double wdry[MAXNO] , sigma[MAXNO] , dendry[MAXNO];
#  double beta[MAXKL] , elam[MAXNO][MAXNO] , alone[MAXNO];
#  double area[MAXNO];


def OverLaps():
    global glob_defines
    pi = math.fabs(math.acos(-1.0))
    frac = 0

    for j in range(1, glob_defines.number + 1):
        glob_defines.alone[j - 1] = 0.0
        for k in range(1, j + 1):
            kj = loc(j, k)
            glob_defines.xmat[kj] = 0.0

        for k in range(1, glob_defines.number + 1):
            glob_defines.elam[j - 1][k - 1] = 0.0

    for k in range(1, glob_defines.number + 1):
        for l in range(1, k + 1):
            ak = 3.25 * math.exp(-20.0 * (glob_defines.fmois[l - 1] ** 2))
            siga = ak * glob_defines.sigma[k - 1] / pi
            kl = loc(k, l)
            a = siga * glob_defines.wdry[l - 1] / glob_defines.dendry[l - 1]

            if k == l:
                bb = 1.0 - math.exp(-a)

                if bb < 1e-30:
                    bb = 1e-30

                glob_defines.area[k - 1] = bb
            else:
                bb = min(1.0, a)

            glob_defines.xmat[kl] = bb

    if glob_defines.number == 1:
        glob_defines.elam[0][0] = glob_defines.xmat[1]
        glob_defines.alone[0] = 1.0 - glob_defines.elam[0][0]
        return

    for k in range(1, glob_defines.number + 1):
        frac = 0.0
        for l in range(1, k + 1):
            kl = loc(k, l)
            frac += glob_defines.xmat[kl]

        if frac > 1.0:
            for l in range(1, k + 1):
                kl = loc(k, l)
                glob_defines.elam[k - 1][l - 1] = glob_defines.xmat[kl] / frac

            glob_defines.alone[k - 1] = 0.0
        else:
            for l in range(1, k + 1):
                kl = loc(k, l)
                glob_defines.elam[k - 1][l - 1] = glob_defines.xmat[kl]

            glob_defines.alone[k - 1] = 1.0 - frac


# Name: Sorter
# Desc: Sorts fuel element list in order of increasing size (decreasing sigma)
#        For elements with same size, order determined on increasing moisture
#        content (fmois).  If items have same size and moisture content, order
#        on the basis of increasing mass density (dendry).  "number" elements are
#        included in the list, which has a maximum length of "maxno".  The integer
#        list:  key( j ) , j = 1 , number holds the indices in order, so other
#        fuel parameters can be ordered and associated as necessary.
# in:     maxno , number , sigma , fmois , dendry , key )


def Sorter():
    key = [i for i in range(glob_defines.MAXNO)]  # do j = 1, maxno

    for j in range(1, glob_defines.number):  # do j = 2, glob_defines.number
        s = 1.0 / glob_defines.sigma[j - 1]
        fm = glob_defines.fmois[j - 1]
        de = glob_defines.dendry[j - 1]
        keep = key[j - 1]

        i = j - 2
        while i >= 0:  # do i = ( j - 1 ) , 1 , -1
            usi = 1.0 / glob_defines.sigma[i]

            if usi < s:
                diam = True
            else:
                diam = False

            if diam:
                break  # go to 10

            if usi == s:
                tied = True
            else:
                tied = False

            if tied:  # go to 5
                if glob_defines.fmois[i] < fm:
                    mois = True
                else:
                    mois = False

                if mois:
                    break  # go to 10

                if glob_defines.fmois[i] == fm:
                    tied = True
                else:
                    tied = False

                if tied:
                    if glob_defines.dendry[i] <= de:
                        dens = True
                    else:
                        dens = False

                    if dens:
                        break  # go to 10

            glob_defines.sigma[i + 1] = glob_defines.sigma[i]
            glob_defines.fmois[i + 1] = glob_defines.fmois[i]
            glob_defines.dendry[i + 1] = glob_defines.dendry[i]
            key[i + 1] = key[i]
            i -= 1

        glob_defines.sigma[i + 1] = 1.0 / s
        glob_defines.fmois[i + 1] = fm
        glob_defines.dendry[i + 1] = de
        key[i + 1] = keep


# Name: Arrays
# Desc: subroutine ARRAYS( maxno , number , wdry , ash , dendry , fmois ,
#    +                   sigma , htval , cheat , condry , tpig , tchar ,
#    +                   diam , key , work , ak , elam , alone , xmat ,
#    +                   wo , maxkl )
#  Orders the fuel description arrays according to the paradigm described in
#  subroutine SORTER and computes the interaction matrix xmat from the array
#  elam and the list alone returned from subroutine OVLAPS.  Parameters in
#  arrays are defined in terms of initial values as:
#       wdry            ovendry mass loading , kg / sq m
#       ash             mineral content , fraction dry mass
#       dendry          ovendry mass density , kg / cu m
#       fmois           moisture content , fraction dry mass
#       sigma           surface to volume ratio , 1 / m
#       htval           low heat of combustion , J / kg
#       cheat           specific heat capacity , ( J / K ) / kg dry mass
#       condry          thermal conductivity , W / m  K , ovendry
#       tpig            ignition temperature , K
#       tchar           char temperature , K
#       diam            initial diameter , m [ by interaction pairs ]
#       key             ordered index list
#       work            workspace array
#       elam            interaction matrix from OVLAPS
#       alone           noninteraction fraction list from OVLAPS
#       xmat            consolidated interaction matrix
#       wo              initial dry loading by interaction pairs


def Arrays():

    Sorter()  # call SORTER( maxno , number , sigma , fmois , dendry , key )

    work = [0.0] * glob_defines.number

    for j in range(glob_defines.number):
        k = glob_defines.key[j]
        work[j] = wdry[k]

    wdry = work[:]

    for j in range(glob_defines.number):
        k = glob_defines.key[j]
        work[j] = ash[k]

    ash = work[:]

    for j in range(glob_defines.number):
        k = glob_defines.key[j]
        work[j] = htval[k]

    htval = work[:]

    for j in range(glob_defines.number):
        k = glob_defines.key[j]
        work[j] = cheat[k]

    cheat = work[:]

    for j in range(glob_defines.number):
        k = glob_defines.key[j]
        work[j] = condry[k]

    condry = work[:]

    for j in range(glob_defines.number):
        k = glob_defines.key[j]
        work[j] = tpig[k]

    tpig = work[:]

    for j in range(glob_defines.number):
        k = glob_defines.key[j]
        work[j] = tchar[k]

    tchar = work[:]

    OverLaps()  # call OVLAPS( wdry , sigma , dendry , ak , number , maxno , maxkl , xmat , elam , alone )

    for k in range(1, glob_defines.number + 1):  # do k=1, number
        diak = 4.0 / glob_defines.sigma[k - 1]
        wtk = wdry[k - 1]
        kl = loc(k, 0)
        glob_defines.diam[kl - 1] = diak
        glob_defines.xmat[kl - 1] = glob_defines.alone[k - 1]
        glob_defines.WOO[kl - 1] = wtk * glob_defines.xmat[kl - 1]

        for j in range(1, k + 1):  # for j = 1, k
            kj = loc(k, j)
            glob_defines.diam[kj - 1] = diak
            glob_defines.xmat[kj - 1] = glob_defines.elam[k - 1][j - 1]
            glob_defines.WOO[kj - 1] = wtk * glob_defines.xmat[kj - 1]


# define dataframe to hold compdump output
cd_headers = [
    "timestep",
    "F20In",
    "S20In",
    "T20In",
    "M20In",
    "A20In",
    "F9In",
    "S9In",
    "T9In",
    "M9In",
    "A9In",
    "F6In",
    "S6In",
    "T6In",
    "M6In",
    "A6In",
    "F3In",
    "S3In",
    "T3In",
    "M3In",
    "A3In",
    "F10h",
    "S10h",
    "T10h",
    "M10h",
    "A10h",
    "F100h",
    "S100h",
    "T100h",
    "M100h",
    "A100h",
    "F1h",
    "S1h",
    "T1h",
    "M1h",
    "A1h",
    "Flit",
    "Slit",
    "Tlit",
    "Mlit",
    "Alit",
]
cd_output = {}
for key in cd_headers:
    cd_output[key] = None


# Name: _CompDump
# Desc: Test Code, to dump out FireIntensity() variables into burned up dataframe


def compdump(test, cmpark, term, phase, wnoduff, sigma):
    if timestep == 0:
        timestep = 60
    else:
        timestep = timestep + 15
    cd_output["timestep"] = timestep

    # store data for each fuel componant
    # adding 0.001 helps comparison

    d_SURat_Lit = glob_defines.e_SURat_Lit + 0.001
    d_SURat_DW1 = glob_defines.e_SURat_DW1 + 0.001
    d_SURat_DW10 = glob_defines.e_SURat_DW10 + 0.001
    d_SURat_DW100 = glob_defines.e_SURat_DW100 + 0.001
    d_SURat_DWk_3_6 = glob_defines.e_SURat_DWk_3_6 + 0.001
    d_SURat_DWk_6_9 = glob_defines.e_SURat_DWk_6_9 + 0.001
    d_SURat_DWk_9_20 = glob_defines.e_SURat_DWk_9_20 + 0.001
    d_SURat_DWk_20 = glob_defines.e_SURat_DWk_20 + 0.001

    if sigma <= d_SURat_DWk_20:
        if phase == "F":
            cd_output["F20In"] = wnoduff
        else:
            cd_output["S20In"] = wnoduff
        cd_output["T20In"] = test
        cd_output["M20In"] = term
        cd_output["A20In"] = cmpark

    elif sigma <= d_SURat_DWk_9_20:
        if phase == "F":
            cd_output["F9In"] = wnoduff
        else:
            cd_output["S9In"] = wnoduff
        cd_output["T9In"] = test
        cd_output["M9In"] = term
        cd_output["A9In"] = cmpark

    elif sigma <= d_SURat_DWk_6_9:
        if phase == "F":
            cd_output["F6In"] = wnoduff
        else:
            cd_output["S6In"] = wnoduff
        cd_output["T6In"] = test
        cd_output["M6In"] = term
        cd_output["A6In"] = cmpark

    elif sigma <= d_SURat_DWk_3_6:
        if phase == "F":
            cd_output["F3In"] = wnoduff
        else:
            cd_output["S3In"] = wnoduff
        cd_output["T3In"] = test
        cd_output["M3In"] = term
        cd_output["A3In"] = cmpark

    # 10 h
    elif sigma <= d_SURat_DW10:
        if phase == "F":
            cd_output["F10h"] = wnoduff
        else:
            cd_output["S10h"] = wnoduff
        cd_output["T10h"] = test
        cd_output["M10h"] = term
        cd_output["A10h"] = cmpark
        # 100h
        if phase == "F":
            cd_output["F100h"] = wnoduff
        else:
            cd_output["S100h"] = wnoduff
        cd_output["T100h"] = test
        cd_output["M100h"] = term
        cd_output["A100h"] = cmpark
    # 1h
    elif sigma <= d_SURat_DW1:
        if phase == "F":
            cd_output["F1h"] = wnoduff
        else:
            cd_output["S1h"] = wnoduff
        cd_output["T1h"] = test
        cd_output["M1h"] = term
        cd_output["A1h"] = cmpark
    # litter
    elif sigma <= d_SURat_Lit:
        if phase == "F":
            cd_output["Flit"] = wnoduff
        else:
            cd_output["Slit"] = wnoduff
        cd_output["Tlit"] = test
        cd_output["Mlit"] = term
        cd_output["Alit"] = cmpark

    return


# Name: BRN_Run
# Desc: Run burnup.
# Note-1: a negative value in gf_CriInt set by the caller indicates that
#         the user wants to do the emissions the old(original) way, otherwise
#         a positve value will cause the emissions to be done the new way with
#         the new factors.
#         When doing the old way the emission factors are already set here,
#         but when doing the new way the caller needs to supply them, see
#         the BRN_SetEmis() function
#
#   In: cr_LoadFN.........name of output Post Load (remaining load)
#                         if empty string then no file will be created
#       cr_EmisFN........name of output Emissions File, if the is an empty
#                         string then no file will be created.
#       f_DufConPerCent..Percent of Duff Consumed
#                         Send in as a whole number 0 -> 100
#                         NOTE: send in a -1 and this will calc duff the
#                         old way with a defualt
#
#  Ret: 1 - OK
#       2 - burnup can't ignite
#       0 - Error, the message is in the object


def brn_run(duff: DuffCon, flinput: FuelloadInput, params: SimParams, con_out: ConOutput):
    nruns = 0

    f_HerShr = con_out.f_HerCon + con_out.f_ShrCon  # total herb shrub load

    if glob_defines.ntimes == 0 or glob_defines.number == 0:
        print("ntimes = 0 or glob_defines.number = 0")
        ret = 0
    Arrays()
    now = 1
    d_Time = glob_defines.ti

    # Consume duff
    f_DufConPerCent = duff_manager(duff, flinput, params)  # percent duff consumed

    d_tdf, ad_Duf_CPTS = DuffBurn(glob_defines.wdf, glob_defines.dfm, f_DufConPerCent)
    d_Duf_Tot = ad_Duf_CPTS * d_tdf

    # do the first time step (60 seconds)
    i, d_ConWooLit = start(d_Time, now)
    if i != 0:
        i_ret = 2

    fi = FireIntensity()
    d_DuffCon = Duff_CPTS(d_Duf_Tot, ad_Duf_CPTS, 60)

    # TODO: what is d_ConBraFol
    d_FBfi = BRN_Intensity(d_ConBraFol, 60)

    d = tpa_to_kisq(d_HSt)
    d = d + tpa_to_kisq(d_ConBraFol)

    d_1FI = fi + d_HSfi

    # calculate consumption
    # TODO: what are con and d_HerShr? where are they defined?
    es_calc(con, d_ConWooLit, d_DuffCon, d_HerShr, d_Time, fi)

    fi = fi + d_HSfi + d_FBfi  # fire intensity for all fuels

    if d_Time > d_tdf:  # after this time duff will burn out
        d_DFI = 0

    # do timesteps (15s default)
    while now < -glob_defines.ntimes:  # max time steps to do
        Step(glob_defines.dt, d_Time, d_DFI, nruns, d_ConWooLit)
        now = now + 1
        d_Time = d_Time + glob_defines.dt

        if d_Time > d_tdf:  # past this time duff will burn out
            d_DFI = 0

        fi = FireIntensity()  # fire intensity wood litter
        # TODO: Add HSB_Get
        d_HSt = HSB_Get(glob_defines.dt)  # herb shr consumed this time step
        d_HSfi = BRN_Intensity(d_HSt, glob_defines.dt)
        d_HSkg = tpa_to_kisq(d_HSt)  # herb shrub to kilograms
        fi = fi + d_HSfi  # fire intensity wood litter herb shrub

        d_DuffCon = Duff_CPTS(d_Duf_Tot, ad_Duf_CPTS, 15)  # duff that burns this time step

        # calculate consumption
        es_calc(con, d_ConWooLit, d_DuffCon, d_HerShr, d_Time, fi)

        # save outputs

        if fi <= glob_defines.fimin:  # minimum fire intensity needed to maintain burning
            if d_Duf_Tot != 0:
                break

    compdump()
    return


print(FireIntensity())
