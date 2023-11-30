from fofem_datatypes import *
from fofem_globdefines import *
from fofem_utils import *
from fofem_es_calc import *
from fofem_duff import*
from fofem_hsf import*

#Run Burnup

''' 
Name: BRN_Intensity
Desc: Calculate Intensity for Herb, Shrub, Foliage and Branch
A = heat content BTU/lb
B = convert tons to lb
C = convert ft2 to acre
D = convert min to sec
E = convert BTU/ft2/sec to kW/m2
In: f_Con....Consumed amount (herb+shrub+foliage+branch)
Ret: intensity
'''
def BRN_Intensity(f_con):
    a = 8000
    b = 2000
    c = 43560
    d = 60
    e = 11.35
    f = a * b / c / d * e
    f = f * f_con
    return f

'''
Name: Duff_CPTS
Desc: Calc the Duff Consumed per time step.
    This also adjusts the total Duff that is remaining to be consumed
    This function maintains the Total amount of Duff that has not be used yet, so when the Total gets down to or near 0 the function will return 0 or the small remaining amount.
In: d_Duf_CPT.....duff to be consumed per second
    d_timeSec.....number of seconds
In/Out: *ad_Duf_ConTot.....running amount of Total Duff, whatever is
                            calculated and returned is deducted from here
Ret:  d_AmtCon......Amount Consumed.
'''
def Duff_CPTS(ad_Duf_ConTot, d_Duf_CPT, d_timeSec):
    if ad_Duf_ConTot == 0: #no duff left
        return 0
    if d_Duf_CPT == 0: #noting being consumed
        return  0 

    d_AmtCon = d_Duf_CPT*d_timeSec

    if ad_Duf_ConTot  >= d_AmtCon: #check if there is enough left to consumed
        ad_Duf_ConTot = ad_Duf_ConTot - d_AmtCon #reduce total
        return d_AmtCon
    else:                           #not enough left so consumed the rest
        d_AmtCon = ad_Duf_ConTot 
        ad_Duf_ConTot = 0
        return d_AmtCon 
    
'''
wodot , ash , htval , maxno , number , maxkl , area , fint , fi )
Computes fi = site avg fire intensity given the burning rates of all
interacting pairs of fuel components [ wodot ] , the mineral ash content
of each component [ ash ] , the heat of combustion value [ htval ] for
each , and the number of fuel components [ number ] , where max = maxno.
fi is in kW / sq m , while htval is in J / kg.
fint( k ) is the correction to fi to adjust
the intensity level to be the local value where size k is burning.
 Out: ad_pcSmoCon......percent that was consumed in Smoldering
 Ret: Fire Intensity
''' 
    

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

    for k in range(1, number + 1):
        wdotk = wnoduff = 0.0

        for l in range(k + 1):
            kl = loc(k, l)
            wdotk += wodot[kl]

        term = (1.0 - ash[k - 1]) * htval[k - 1] * wdotk * 1e-03
        ark = area[k - 1]

        if ark > e_small:
            fint[k - 1] = term / ark - term
        else:
            fint[k - 1] = 0.0

        k0 = loc(k, 0)
        wnoduff = wdotk - wodot[k0]

        noduffterm = (1.0 - ash[k - 1]) * htval[k - 1] * wnoduff * 1e-03

        if wnoduff > 0.0:
            fracf = wnoduff / wdotk
            test = fracf * fint[k - 1]
        else:
            test = 0.0

        #smoldering or flaming decision
        if test > 15/ark-15: #15 KW m-2 is switch
            d_TotFla = d_TotFla + wnoduff
            phase = "F"
        else:
            d_TotSmo = d_TotSmo + wnoduff
            phase = "S"
            
        #dump file for testing
        x = 15/ark-15
        compdump(test, x, term, phase, wnoduff, sigma[k-1])
        sum = sum + term
        noduffsum = noduffsum + noduffterm
        wnoduffsum = wnoduffsum + wnoduff
        
        d = d_TotFla + d_TotSmo  #total consumed
    return sum

'''
Name: tempf
Desc: Returns a fire environment temperature , TEMPF , given the fire intensity
      q in kW / square meter , the ambient temperature tamb in Kelvins, and the
      dimensionless mixing parameter r.
'''
def TempF(q, r):
    err = 1.0e-04
    aa = 20.0

    #check because this would do a divide by 0,
    if q != 0:
        term = r / (aa * q)
    else:
        term = 0

    rlast = r
    while True:
        den = 1.0 + term * (rlast + 1.0) * (rlast * rlast + 1.0)
        rnext = 0.5 * (rlast + 1.0 + r / den)
        test = abs(rnext - rlast)

        if test < err:
            tempf = rnext * tamb  
            break

        rlast = rnext

    return tempf

'''
Name: HeatExchange
Desc: Given horizontal windspeed u at height d [top of fuelbed], cylindrical
fuel particle diameter dia, fire environment temperature tf, and mean
surface temperature, ts, returns film heat transfer coefficient
hfm and an "effective" film heat transfer coefficient including radiation
heat transfer, hbar.  Using the wood's thermal conductivity, cond, the
modified Nusselt number [ enu ] used to estimate onset of surface drying
is returned as well.
in: u ....horizontal windspeed at top of fuelbed
    d ....height of fuelbed
    dia ..fuel particle diameter
    tf ...fire environment temp
    ts ...mean surface temp
    cond .woods thermal conductivity
out:
ret:hfm ...film heat transfer coefficient
    hbar ..radiation heat transfer coefficient
    enu...Nussult number
    
'''
def HeatExchange(u, d, dia, tf, ts, hfm, hbar, cond):
    g = 9.8
    vis = 7.5e-5
    a = 8.75e-3
    b = 5.75e-5
    rad = 5.76e-8
    fmfac = 0.382
    hradf = 0.5
    hfm = 0

    if dia > b:
        v = math.sqrt(u*u*0.53*g*d)
        re = v*dia/vis
        enuair = 0.344*re**0.56
        conair = a+b*tf
        fac = math.sqrt(abs(tf-ts)/dia)
        hfmin = fmfac*math.sqrt(fac)
        hfm = max((enuair*conair/dia), hfmin)
    hrad = hradf*rad*(tf+ts)*(tf*tf+ts*ts) 
    hbar = hfm + hrad
    enu = hbar * dia / cond
    return enu, hrad, hbar

def DryTime(enu, theta):
    p = 0.47047
    xl = 0
    xh = 1
    for n in range(0, 15):
        xm = 0.5*(xl+xh)
        if func(xm, theta) < 0:
            xl = xm
        else:
            xh = xm
    x = (1/xm -1)/p
    tau = (0.5*x/enu)**2
    return tau

def func(h, theta):
    a = 0.7478556
    b = 0.4653628
    c = 0.1282064
    return h*(b-h*(c-h))-(1.0-theta)/a

def Get_Cons(d_old, d_new):
    return(d_old - d_new)

'''
Name: Start
Desc: Initialize time varying quantities and set up work( k )
      The diameter reduction rate of fuel component k is given
      by the product of the rate of heat transfer to it, per
      unit surface area, and the quantity work( k )
'''
def start(dt, now):
    rindef = 1.0e+30
    gd_Fudge1 = 0
    gd_Fudge2 = 0

    ad_Con = 0

    for k in range(1, number + 1): #do k = 1, number
        fout[k - 1] = 0.0
        flit[k - 1] = 0.0
        alfa[k - 1] = condry[k - 1] / (dendry[k - 1] * cheat[k - 1])

        #effect of moisture on burning rate (scale factor)
        delm = 1.67 * fmois[k - 1]
        #effect of componant mass density (empirical)
        heatk = dendry[k - 1] / 446.0
        #empirical burn rate factor J/cu m -K
        heatk = heatk * 2.01e+06 * (1.0 + delm)
        #normalize out driving temperature difference (Tfire-Tchar) to
        #average value of ab experiments used to find above constants
        work[k - 1] = 1.0 / (255.0 * heatk)

        for l in range(0, k + 1):  #do l = 0, k
            kl = loc(k, l)
            tout[kl] = rindef
            tign[kl] = rindef
            tdry[kl] = rindef
            tcum[kl] = 0.0
            qcum[kl] = 0.0
        #end for k
    
    #make first estimate of drying times for all componants
    #these times are usually brief and make litte or no difference
    r = r0 + 0.25 * dr
    tf = TempF(fi, r)
    ts = tamb

    if tf <= (tpdry + 10.0):
        return 1            #stop, igniting fire canno fry fuel

    thd = (tpdry - ts) / (tf - ts)
    tx = 0.5 * (ts + tpdry)

    for k in range(1, number + 1): #do k=1, number
        factor = dendry[k - 1] * fmois[k - 1]
        conwet = condry[k - 1] + 4.27e-04 * factor
        for l in range(0, k + 1):
            kl = loc(k, l)
            dia = diam[kl]
            hf, hb, c, en = HeatExchange(dia, tf, tx, conwet)
            dryt = DryTime(en, thd)
            cpwet = cheat[k - 1] + fmois[k - 1] * ch2o
            fac = (0.5 * dia) ** 2 / conwet
            fac = fac * dendry[k - 1] * cpwet
            dryt = fac * dryt
            tdry[kl] = dryt
            
    # Next, determine which conponants are alight in spreading fire
    tsd = tpdry                     #
    for k in range(1, number + 1): #do k = 1, number
        c = condry[k - 1]
        tigk = tpig[k - 1]
        for l in range(0, k + 1): #do l = 0, k
            kl = loc(k, l)
            dryt = tdry[kl]
            if dryt >= dt:
                continue
            dia = diam[kl]
            ts = 0.5 * (tsd + tigk)
            hf, hb, c, e = HeatExchange(dia, tf, ts, c)
            dtcum = max((tf - ts) * dt, 0.0)
            tcum[kl] += dtcum
            qcum[kl] += hb * dtcum
            he = qcum[kl] / tcum[kl]
            dtef = tcum[kl] / dt
            thd = (tpdry - tamb) / dtef
            if thd > 0.9:
                continue
            biot = he * dia / conwet
            dryt = DryTime(biot, thd)
            cpwet = cheat[k - 1] + ch2o * fmois[k - 1]
            fac = (0.5 * dia) ** 2 / conwet
            fac = fac * cpwet * dendry[k - 1]
            tdry[kl] = fac * dryt

    nlit = 0
    trt = rindef
    
    #determine minimum ignition time and verify ignition exists
    for k in range(1, number + 1): #do k = 1, number
        if flit[k - 1] > 0.0:
            nlit += 1
        for l in range(0, k + 1): #do l = 0, k
            kl = loc(k, l)
            trt = min(trt, tign[kl])

    if nlit == 0:
        return 2                #stop, START ignites no fuel
    
    #deduct trt from all time estimates, resetting time origin
    for k in range(1, number + 1): #do k = 1, number
        for l in range(0, k + 1): #do l =0, k
            kl = loc(k, l)
            if tdry[kl] < rindef:
                tdry[kl] -= trt
            if tign[kl] < rindef:
                tign[kl] -= trt
                
    #Now go through all omonent pairs and establish burning rates
    #for all componants that are ignited, extrapolate to end time dt
    for k in range(1, number + 1): #do k = 1, number
        if flit[k - 1] == 0.0:      
            for l in range(0, k + 1): #do l = 0, k
                kl = loc(k, l)
                ddot[kl] = 0.0
                tout[kl] = rindef
                wodot[kl] = 0.0
        else:
            ts = tchar[k - 1]
            c = condry[k - 1]
            for l in range(0, k + 1):
                kl = loc(k, l)
                dia = diam[kl]
                hf, hb, c, e = HeatExchange(dia, tf, ts, c)
                qdot[kl][now - 1] = hb * max((tf - ts), 0.0)
                aint = (c / hb) ** 2
                ddt = dt - tign[kl]
                acum[kl] = aint * ddt
                ddot[kl] = qdot[kl][now - 1] * work[k - 1]
                tout[kl] = dia / ddot[kl]
                dnext = max(0.0, (dia - ddt * ddot[kl]))
                wnext = WOO[kl] * (dnext / dia) ** 2
                wodot[kl] = (WOO[kl] - wnext) / ddt
                diam[kl] = dnext
                ad_Con += Get_Cons(WOO[kl], wnext)

                WOO[kl] = wnext

                df = 0.0
                if dnext <= 0.0:
                    df = xmat[kl]
                    if kl == 0:
                        gd_Fudge1 = wodot[kl]
                    else:
                        gd_Fudge2 = wodot[kl]
                    wodot[kl] = 0.0
                    ddot[kl] = 0.0

                flit[k - 1] -= df
                fout[k - 1] += df

    ncalls = 0
    return 0

start_test1 = start(0, 0) 
start_test1 = start(15, 0) 
start_test1 = start(15, 60) 

print(start_test1)
print(start_test1)
print(start_test1)
'''
// subroutine STEP( dt , MXSTEP , now , maxno , number , wo , alfa ,
//   +                 dendry , fmois , cheat , condry , diam , tpig ,
//   +                 tchar , xmat , tambb , tpdry , fi , flit , fout ,
//   +                 tdry , tign , tout , qcum , tcum , acum , qdot ,
//   +                 ddot , wodot , work , u , d , r0 , dr , ch2o ,
//   +                 ncalls , maxkl , tin , fint , fid )
//
//  Updates status of all fuel component pairs and returns a snapshot
//
//   Input parameters:
//
//        tin =           start of current time step
//        dt =            time step , sec
//        MXSTEP =        max dimension of historical sequences
//        now =           index marks end of time step
//        maxno =         max number of fuel components
//        number =        actual number of fuel components
//        wo =            current ovendry loading for the larger of
//                        each component pair, kg / sq m
//        alfa =          dry thermal diffusivity of component , sq m / s
//        dendry =        ovendry density of component , kg / cu m
//        fmois =         moisture fraction of component
//        cheat =         specific heat capacity of component , J / kg K
//        condry =        ovendry thermal conductivity , w / sq m K
//        diam =          current diameter of the larger of each
//                        fuel component pair , m
//        tpig =          ignition temperature ( K ) , by component
//        tchar =         end - pyrolysis temperature ( K ) , by component
//        xmat =          table of influence fractions between components
//        tambb =         ambient temperature ( K )
//        tpdry =         temperature ( all components ) start drying ( K )
//        fi =            current fire intensity ( site avg ) , kW / sq m
//        work( k ) =     factor of heat transfer rate hbar * (Tfire - Tchar)
//                        that yields ddot( k )
//        fint( k ) =     correction to fi to compute local intensity
//                        that may be different due to k burning
//        fid =           fire intensity due to duff burning ... this is
//                        used to up the fire intensity for fuel pieces
//                        that are burning without interacting with others
//        plus the following constants and bookkeeping parameters
//        u , d , r0 , dr , ch20 , ncalls , maxkl
//
//   Parameters updated [input and output]
//
//        ncalls =        counter of calls to this routine ...
//                                = 0 on first call or reset
//                                cumulates after first call
//        flit =          fraction of each component currently alight
//        fout =          fraction of each component currently gone out
//        tdry =          time of drying start of the larger of each
//                        fuel component pair
//        tign =          ignition time for the larger of each
//                        fuel component pair
//        tout =          burnout time of larger component of pairs
//        qcum =          cumulative heat input to larger of pair , J / sq m
//        tcum =          cumulative temp integral for qcum ( drying )
//        acum =          heat pulse area for historical rate averaging
//        qdot =          history ( post ignite ) of heat transfer rate
//                        to the larger of component pair , W / sq m
//        ddot =          diameter reduction rate , larger of pair , m / s
//        wodot =         dry loading loss rate for larger of pair
//
//   Constant parameters
//
//        u =             mean horizontal windspeed at top of fuelbed
//        d =             fuelbed depth
//        r0 =            minimum value of mixing parameter
//        dr =            max - min value of mixing parameter
//        ch2o =          specific heat capacity of water , J / kg K
//        hvap =          heat of vaporization of water , J / kg
'''
def Step(dt, tin, fid, ncalls, ad_Con):
    nspan = 0
    now = ncalls
    tnow = tin
    tnext = tnow + dt
    tifi = tnow - ((now - 1) * dt) #time when fire ignition phase ended ( at now = 1 )

    rindef = 1.0e+30
    qdavg = 0.0
    qdsum = 0.0
    tspan = 0.0
    deltim = 0.0

    ad_Con = 0
    ncalls += 1

    for k in range(1, number + 1):
        c = condry[k - 1]

        for l in range(k + 1):
            kl = loc(k, l)
            tdun = tout[kl]

            if tnow >= tdun:  #see if k of ( k , l ) pair burned out
                ddot[kl] = 0.0
                wodot[kl] = 0.0
                continue #Go to 10

            if tnext >= tdun:
                tgo = tdun - tnow
                ddot[kl] = diam[kl] / tgo
                wodot[kl] = WOO[kl] / tgo
                ad_Con += Get_Cons(WOO[kl], 0.0)
                WOO[kl] = 0.0
                diam[kl] = 0.0
                continue
            
            # See if k of ( k , l ) pair burned out
            tlit = tign[kl]

            if tnow >= tlit:
                ts = tchar[k - 1]

                if l == 0:
                    r = r0 + 0.5 * dr
                    gi = fi + fid
                elif l == k:
                    r = r0 + 0.5 * (1.0 + flit[k - 1]) * dr
                    gi = fi + flit[k - 1] * fint[k - 1]
                else:                                       #(l!=0 && l!=k)
                    r = r0 + 0.5 * (1.0 + flit[l - 1]) * dr
                    gi = fi + fint[k - 1] + flit[l - 1] * fint[l - 1]

                tf = TempF(gi, r)
                dia = diam[kl]
                HeatExchange(dia, tf, ts, hf, hb, c, e)
                qqq = hb * max(tf - ts, 0.0)
                tst = max(tlit, tifi)
                nspan = max(1, Nint((tnext - tst) / dt)) #nint((tnext-tst)/dt))

                if nspan <= MXSTEP:
                    qdot[kl][nspan - 1] = qqq
                else:                                   #do mu = 2 , MXSTEP
                    for mu in range(2, MXSTEP + 1):
                        qdot[kl][mu - 2] = qdot[kl][mu - 1]
                    qdot[kl][MXSTEP - 1] = qqq

                aint = pow(2, c / hb)
                acum[kl] += (aint * dt)
                tav1 = tnext - tlit
                tav2 = acum[kl] / alfa[k - 1]
                tav3 = pow(2, dia / 4.0) / alfa[k - 1]
                tavg = tav1

                if tav2 < tavg:
                    tavg = tav2

                if tav3 < tavg:
                    tavg = tav3

                index = min(nspan, MXSTEP) #index = 1+min(nspan, MXSTEP)
                qdsum = 0.0
                tspan = 0.0
                deltim = dt

                for index in range(index, 0, -1):
                    index -= 1

                    if index == 0:                  #==1
                        deltim = tnext - tspan - tlit

                    if tspan + deltim >= tavg:
                        deltim = tavg - tspan

                    qdsum += (qdot[kl][index] * deltim)
                    tspan += deltim

                    if tspan >= tavg:
                        break

                qdavg = max(qdsum / tspan, 0.0)
                ddot[kl] = qdavg * work[k - 1]
                dnext = max(0.0, dia - dt * ddot[kl])
                wnext = WOO[kl] * pow(2, dnext / dia)

                if dnext == 0.0 and ddot[kl] > 0.0:
                    tout[kl] = tnow + dia / ddot[kl]
                elif 0.0 < dnext < dia:
                    rate = dia / (dia - dnext)
                    tout[kl] = tnow + rate * dt

                if qdavg <= MXSTEP:                 #<=20.0 in Albini's code
                    tout[kl] = 0.5 * (tnow + tnext)

                ddt = min(dt, (tout[kl] - tnow))
                wodot[kl] = (WOO[kl] - wnext) / ddt
                diam[kl] = dnext
                ad_Con += Get_Cons(WOO[kl], wnext)
                WOO[kl] = wnext
                continue
            
            #See if k of ( k , l ) has reached outer surface drying stage yet
            dryt = tdry[kl]

            if tnow >= dryt and tnow < tlit:
                if l == 0:
                    r = r0
                    gi = fi + fid
                elif l == k:
                    r = r0
                    gi = fi
                else:                   #if(l!=0 && l!=k)
                    r = r0 + 0.5 * flit[l - 1] * dr
                    gi = fi + flit[l - 1] * fint[l - 1]

                tf = TempF(gi, r)
                ts = tamb
                dia = diam[kl]
                HeatExchange(dia, tf, ts, hf, hb, c, e)
                #call heatx( u , d , dia , tf , ts , hf , hb , c , e )
                dtemp = max(0.0, tf - ts)
                dqdt = hb * dtemp
                qcum[kl] += (dqdt * dt)
                tcum[kl] += (dtemp * dt)
                dteff = tcum[kl] / (tnext - dryt)
                heff = qcum[kl] / tcum[kl]
                tfe = ts + dteff
                dtlite = rindef

                if tfe > (tpig[k - 1] + 10.0):
                    dtlite = TIgnite(tpdry, tpig[k - 1], tfe, condry[k - 1], cheat[k - 1], fmois[k - 1], dendry[k - 1], heff)

                tign[kl] = 0.5 * (dryt + dtlite)
                
                #If k will ignite before time step over , must interpolate 
                if tnext > tign[kl]:
                    ts = tchar[k - 1]
                    HeatExchange(dia, tf, ts, hf, hb, c, e)
                    qdot[kl][0] = hb * max(tf - ts, 0.0)

                continue
            #end if
            
            # If k of ( k , l ) still coming up to drying temperature , accumulate 
            #heat input and driving temperature difference , predict drying start
            if tnow < dryt:
                factor = fmois[k- 1] * dendry[k - 1]
                conwet = condry[k - 1] + 4.27e-04 * factor
            if l == 0:
                   r = r0
                   gi = fi + fid
            elif l == k:
                   r = r0
                   gi = fi
            else:
                   r = r0 + 0.5 * flit[l - 1] * dr
                   gi = fi + flit[l - 1] * fint[l - 1]

            tf = TempF(gi, r)

            if tf <= (tpdry + 10.0):
                   continue

            dia = diam[kl]
            ts = 0.5 * (tamb + tpdry)

            HeatExchange(dia, tf, ts, hf, hb, c, e)

            dtcum = max((tf - ts) * dt, 0.0)
            tcum[kl] += dtcum
            qcum[kl] += (hb * dtcum)
            he = qcum[kl] / tcum[kl]
            dtef = tcum[kl] / tnext
            thd = (tpdry - tamb) / dtef

            if thd > 0.9:
                continue

            biot = he * dia / conwet
            dryt = DryTime(biot, thd)
            cpwet = cheat[k - 1] + ch2o * fmois[k - 1]
            fac = pow(2, 0.5 * dia) / conwet
            fac = fac * cpwet * dendry[k - 1]
            tdry[kl] = fac * dryt

            if tdry[kl] < tnext:
                ts = tpdry
                HeatExchange(dia, tf, ts, hf, hb, c, e)
                dqdt = hb * (tf - ts)
                delt = tnext - tdry[kl]
                qcum[kl] = dqdt * delt
                tcum[kl] = (tf - ts) * delt
            
            #tbar not used anywhere  tbar=0.5*(tpdry+tpig[k-1]);
            #See if ignition to occur before time step complete 
            if tf <= (tpig[k - 1] + 10.0):
                   continue

            dtlite = TIgnite(tpdry, tpig[k - 1], tf, condry[k - 1], cheat[k - 1], fmois[k - 1], dendry[k - 1], hb)
            tign[kl] = 0.5 * (tdry[kl] + dtlite)

            if tnext > tign[kl]:
                   ts = tchar[k - 1]
                   qdot[kl][0] = hb * max(tf - ts, 0.0)
            #end for l
            #end for k

#update fractions ignited and burned out, to apply to next step start
for k in range(1, number + 1):
    flit[k - 1] = 0.0
    fout[k - 1] = 0.0

    for l in range(k + 1):
        kl = loc(k, l)

        if tnext >= tign[kl]:
            flag = True
        else:
            flag = False

        if flag and tnext <= tout[kl]:
            flit[k - 1] += xmat[kl]

        if tnext > tout[kl]:
            fout[k - 1] += xmat[kl]
            

'''
 Name: DuffBurn
 Desc: Duff burning rate (ergo, intensity) and duration
   In: f_DufConPerCent.....Duff Consumed Percent Fofem calculation
                           as a whole number, we convert it in here
       wdf......Duff Dry Weight
       dfm......Duff Moisture

  Out: *dfi..........Duff Fire Intensity
       *tdf..........Amount of Time Duff will burn out
       *ad_Duf_CPTS..Amount of Duff Consumed Per Time Step
'''
def DuffBurn(wdf, dfm, f_DufConPerCent):
    dfi = 0
    tdf = 0
    ad_Duf_CPTS = 0

    if wdf <= 0 or dfm >= 1.96: #no consumption will occur
        f_DufConPerCent = 0

    dfi = 11.25-4.05*dfm
    ff = f_DufConPerCent/100   
    tdf = 10000*ff*wdf/(7.5-2.7*dfm)

    if tdf == 0: #prevent division by 0
        ad_Duf_CPTS = 0
    else:
        ad_Duf_CPTS = (ff*wdf)/tdf 

    return ad_Duf_CPTS, tdf, dfi #duff consumed per timestep

'''
NAME: OvLaps

wdry , sigma , dendry , ak , number , maxno , maxkl , beta , elam , alone , area )
  Computes the interaction matrix elam( j , k ) which apportions the
  influence of smaller and equal size pieces on each size class for the
  purpose of establishing the rates at which the elements burn out.
  Input quantities are:  wdry , the ovendry mass per unit area of each
  element available for burning after the passage of the igniting surface
  fire;  sigma , the particle's surface / volume ratio , and dendry , the
 ovendry mass density of the particle; ak a dimensionless parameter that
  scales the planform area of a particle to its area of influence. There
  are "number" separate particle classes, of a maximum number = maxno.
  It is assumed that the lists are ordered on size class (nonincreasing
  surface / volume ratio). List "alone" gives the fraction of each loading
  that is not influenced by any other category.
  double wdry[MAXNO] , sigma[MAXNO] , dendry[MAXNO];
  double beta[MAXKL] , elam[MAXNO][MAXNO] , alone[MAXNO];
  double area[MAXNO];
'''

def OverLaps():
    def loc(j, k):
        return j * (j + 1) // 2 + k

    def Min(a, b):
        return a if a < b else b

    alone = [0.0] * number
    pi = math.fabs(math.acos(-1.0))

    frac = 0

    for j in range(1, number + 1):
        alone[j - 1] = 0.0
        for k in range(1, j + 1):
            kj = loc(j, k)
            xmat[kj] = 0.0

        for k in range(1, number + 1):
            elam[j - 1][k - 1] = 0.0

    for k in range(1, number + 1):
        for l in range(1, k + 1):
            ak = 3.25 * math.exp(-20.0 * (fmois[l - 1] ** 2))
            siga = ak * sigma[k - 1] / pi
            kl = loc(k, l)
            a = siga * wdry[l - 1] / dendry[l - 1]

            if k == l:
                bb = 1.0 - math.exp(-a)

                if bb < 1e-30:
                    bb = 1e-30

                area[k - 1] = bb
            else:
                bb = Min(1.0, a)

            xmat[kl] = bb

    if number == 1:
        elam[0][0] = xmat[1]
        alone[0] = 1.0 - elam[0][0]
        return

    for k in range(1, number + 1):
        frac = 0.0
        for l in range(1, k + 1):
            kl = loc(k, l)
            frac += xmat[kl]

        if frac > 1.0:
            for l in range(1, k + 1):
                kl = loc(k, l)
                elam[k - 1][l - 1] = xmat[kl] / frac

            alone[k - 1] = 0.0
        else:
            for l in range(1, k + 1):
                kl = loc(k, l)
                elam[k - 1][l - 1] = xmat[kl]

            alone[k - 1] = 1.0 - frac
            
            
'''
Name: Sorter
Desc: Sorts fuel element list in order of increasing size (decreasing sigma)
        For elements with same size, order determined on increasing moisture
        content (fmois).  If items have same size and moisture content, order
        on the basis of increasing mass density (dendry).  "number" elements are
        included in the list, which has a maximum length of "maxno".  The integer
        list:  key( j ) , j = 1 , number holds the indices in order, so other
        fuel parameters can be ordered and associated as necessary. 
in:     maxno , number , sigma , fmois , dendry , key )
'''

def Sorter():
    key = [i for i in range(MAXNO)]  # do j = 1, maxno

    for j in range(1, number):       #do j = 2, number
        s = 1.0 / sigma[j - 1]
        fm = fmois[j - 1]
        de = dendry[j - 1]
        keep = key[j - 1]

        i = j - 2
        while i >= 0:               # do i = ( j - 1 ) , 1 , -1         
            usi = 1.0 / sigma[i]

            if usi < s:
                diam = True
            else:
                diam = False

            if diam:
                break             #go to 10

            if usi == s:
                tied = True
            else:
                tied = False

            if tied:             #go to 5
                if fmois[i] < fm:
                    mois = True
                else:
                    mois = False

                if mois:
                    break       #go to 10

                if fmois[i] == fm:
                    tied = True
                else:
                    tied = False

                if tied:
                    if dendry[i] <= de:
                        dens = True
                    else:
                        dens = False

                    if dens:
                        break   #go to 10

            sigma[i + 1] = sigma[i]
            fmois[i + 1] = fmois[i]
            dendry[i + 1] = dendry[i]
            key[i + 1] = key[i]
            i -= 1

        sigma[i + 1] = 1.0 / s
        fmois[i + 1] = fm
        dendry[i + 1] = de
        key[i + 1] = keep
        

'''
Name: Arrays
Desc: subroutine ARRAYS( maxno , number , wdry , ash , dendry , fmois ,
    +                   sigma , htval , cheat , condry , tpig , tchar ,
    +                   diam , key , work , ak , elam , alone , xmat ,
    +                   wo , maxkl )
  Orders the fuel description arrays according to the paradigm described in
  subroutine SORTER and computes the interaction matrix xmat from the array
  elam and the list alone returned from subroutine OVLAPS.  Parameters in
  arrays are defined in terms of initial values as:
       wdry            ovendry mass loading , kg / sq m
       ash             mineral content , fraction dry mass
       dendry          ovendry mass density , kg / cu m
       fmois           moisture content , fraction dry mass
       sigma           surface to volume ratio , 1 / m
       htval           low heat of combustion , J / kg
       cheat           specific heat capacity , ( J / K ) / kg dry mass
       condry          thermal conductivity , W / m  K , ovendry
       tpig            ignition temperature , K
       tchar           char temperature , K
       diam            initial diameter , m [ by interaction pairs ]
       key             ordered index list
       work            workspace array
       elam            interaction matrix from OVLAPS
       alone           noninteraction fraction list from OVLAPS
       xmat            consolidated interaction matrix
       wo              initial dry loading by interaction pairs 
'''
def Arrays():

    Sorter() #call SORTER( maxno , number , sigma , fmois , dendry , key )

    work = [0.0] * number

    for j in range(number):
        k = key[j]
        work[j] = wdry[k]

    wdry = work[:]

    for j in range(number):
        k = key[j]
        work[j] = ash[k]

    ash = work[:]

    for j in range(number):
        k = key[j]
        work[j] = htval[k]

    htval = work[:]

    for j in range(number):
        k = key[j]
        work[j] = cheat[k]

    cheat = work[:]

    for j in range(number):
        k = key[j]
        work[j] = condry[k]

    condry = work[:]

    for j in range(number):
        k = key[j]
        work[j] = tpig[k]

    tpig = work[:]

    for j in range(number):
        k = key[j]
        work[j] = tchar[k]

    tchar = work[:]

    OverLaps() #call OVLAPS( wdry , sigma , dendry , ak , number , maxno , maxkl , xmat , elam , alone )

    for k in range(1, number + 1): #do k=1, number
        diak = 4.0 / sigma[k - 1]
        wtk = wdry[k - 1]
        kl = loc(k, 0)
        diam[kl - 1] = diak
        xmat[kl - 1] = alone[k - 1]
        WOO[kl - 1] = wtk * xmat[kl - 1]

        for j in range(1, k + 1): #for j = 1, k
            kj = loc(k, j)
            diam[kj - 1] = diak
            xmat[kj - 1] = elam[k - 1][j - 1]
            WOO[kj - 1] = wtk * xmat[kj - 1]
            
#define dataframe to hold compdump output
cd_headers = ['timestep', 'F20In', 'S20In', 'T20In', 'M20In', 'A20In', 'F9In', 'S9In', 'T9In', 'M9In', 'A9In', 'F6In', 'S6In', 'T6In', 'M6In', 'A6In', 'F3In', 'S3In', 'T3In', 'M3In', 'A3In', 'F10h', 'S10h', 'T10h', 'M10h', 'A10h', 'F100h', 'S100h', 'T100h', 'M100h', 'A100h', 'F1h', 'S1h', 'T1h', 'M1h', 'A1h', 'Flit', 'Slit','Tlit', 'Mlit', 'Alit']
cd_output = pd.DataFrame(columns = cd_headers)           

            
'''
 Name: _CompDump
 Desc: Test Code, to dump out FireIntensity() variables into burned up dataframe
'''
def compdump(test, cmpark, term, phase, wnoduff, sigma):
    if timestep == 0:
        timestep = 60
    else:
        timestep = timestep + 15
    cd_output['timestep'] = timestep
    
    
    #store data for each fuel componant
    #adding 0.001 helps comparison
        
    d_SURat_Lit      = e_SURat_Lit     + 0.001
    d_SURat_DW1      = e_SURat_DW1     + 0.001 
    d_SURat_DW10     = e_SURat_DW10    + 0.001
    d_SURat_DW100    = e_SURat_DW100   + 0.001
    d_SURat_DWk_3_6  = e_SURat_DWk_3_6 + 0.001
    d_SURat_DWk_6_9  = e_SURat_DWk_6_9   + 0.001 
    d_SURat_DWk_9_20 = e_SURat_DWk_9_20  + 0.001 
    d_SURat_DWk_20   = e_SURat_DWk_20    + 0.001 

    if sigma <= d_SURat_DWk_20:
        if phase == "F":
            cd_output['F20In'] = wnoduff
        else:
            cd_output['S20In'] = wnoduff
        cd_output['T20In'] = test
        cd_output['M20In'] = term
        cd_output['A20In'] = cmpark
        
    elif sigma <= d_SURat_DWk_9_20:
        if phase == "F":
            cd_output['F9In'] = wnoduff
        else:
            cd_output['S9In'] = wnoduff
        cd_output['T9In'] = test
        cd_output['M9In'] = term
        cd_output['A9In'] = cmpark
        
    elif sigma <= d_SURat_DWk_6_9:
        if phase == "F":
            cd_output['F6In'] = wnoduff
        else:
            cd_output['S6In'] = wnoduff
        cd_output['T6In'] = test
        cd_output['M6In'] = term
        cd_output['A6In'] = cmpark
    
    elif sigma <= d_SURat_DWk_3_6:
        if phase == "F":
            cd_output['F3In'] = wnoduff
        else:
            cd_output['S3In'] = wnoduff
        cd_output['T3In'] = test
        cd_output['M3In'] = term
        cd_output['A3In'] = cmpark
        
    #10 h        
    elif sigma <= d_SURat_DW10:
        if phase == "F":
            cd_output['F10h'] = wnoduff
        else:
            cd_output['S10h'] = wnoduff
        cd_output['T10h'] = test
        cd_output['M10h'] = term
        cd_output['A10h'] = cmpark
    #100h
        if phase == "F":
            cd_output['F100h'] = wnoduff
        else:
            cd_output['S100h'] = wnoduff
        cd_output['T100h'] = test
        cd_output['M100h'] = term
        cd_output['A100h'] = cmpark       
    #1h
    elif sigma <= d_SURat_DW1:
        if phase == "F":
            cd_output['F1h'] = wnoduff
        else:
            cd_output['S1h'] = wnoduff
        cd_output['T1h'] = test
        cd_output['M1h'] = term
        cd_output['A1h'] = cmpark
    #litter
    elif sigma <= d_SURat_Lit:
        if phase == "F":
            cd_output['Flit'] = wnoduff
        else:
            cd_output['Slit'] = wnoduff
        cd_output['Tlit'] = test
        cd_output['Mlit'] = term
        cd_output['Alit'] = cmpark
    
    return

#define panda to hold burnup outputs
bup_headers =  ['timestep', 
                'fi',         #fire intensity
                'FlaDur',     #last time step fuel was consumed by flaming
                'SmoDur',     #last timestep fuel was consumed by smoldering
                'FlameCon',   #total fuel consumed by flaming
                'SmolderCon'] #total fuel consumed by smoldering
burnedup = pd.DataFrame(columns=bup_headers)

'''
 Name: BRN_Run
Desc: Run burnup.
 Note-1: a negative value in gf_CriInt set by the caller indicates that 
         the user wants to do the emissions the old(original) way, otherwise
         a positve value will cause the emissions to be done the new way with 
         the new factors. 
         When doing the old way the emission factors are already set here, 
         but when doing the new way the caller needs to supply them, see
         the BRN_SetEmis() function

   In: cr_LoadFN.........name of output Post Load (remaining load)
                         if empty string then no file will be created
       cr_EmisFN........name of output Emissions File, if the is an empty
                         string then no file will be created.
       f_DufConPerCent..Percent of Duff Consumed
                         Send in as a whole number 0 -> 100
                         NOTE: send in a -1 and this will calc duff the
                         old way with a defualt

  Ret: 1 - OK
       2 - burnup can't ignite
       0 - Error, the message is in the object
'''
def brn_run(f_DufConPerCent, d_ConHerb, d_ConShrb, d_ConBraFol, d_ConWooLit):
    nruns = 0
    
    d_HerShr = d_ConHerb + d_ConShrb #total herb shrub load
    
    if ntimes == 0 or number == 0:
        print('ntimes = 0 or number = 0')
        ret = 0
    Arrays()
    now = 1
    d_Time = ti
    
    #Consume duff
    f_DufConPerCent = duff_manager(duff_load, depth, dfm, cover_group, region) #percent duff consumed
    
    d_tdf, ad_Duf_CPTS = DuffBurn(wdf, dfm, f_DufConPerCent)
    d_Duf_Tot = ad_Duf_CPTS * d_tdf

    
    #do the first time step (60 seconds)
    i = start(d_Time, now, nruns, d_ConWooLit)
    if i != 0:
        ret = 2
    
    fi = FireIntensity()
    d_DuffCon = Duff_CPTS(d_Duf_Tot, ad_Duf_CPTS, 60)
    
    HSBI_FirstMinute(d_HerShr, fi, d_HSt, d_HSfi)
    
    d_FBfi = BRN_Intensity(d_ConBraFol, 60)
    
    d = tpa_to_kisq(d_HSt)
    d = d + tpa_to_kisq(d_ConBraFol) 
    
    d_1FI = fi + d_HSfi
    
    #calculate consumption 
    consumption_calc(con_amount, d_ConWooLit, d_DuffCon, d_HerShr, d_Time, fi) 

    fi = fi + d_HSfi + d_FBfi #fire intensity for all fuels
        
    if d_Time > d_tdf: #after this time duff will burn out
        d_DFI = 0
   
    #save outputs    
    burnedup['fi'] = fi    
    burnedup['timestep'] = d_Time    
    burnedup['FlameCon'] = con_amount.dN_FlaCon
    burnedup['SmolderCon'] = con_amount.dN_SmoCon
    
    
    #do timesteps (15s default)
    while now < - ntimes: #max time steps to do
        Step(dt, d_Time, d_DFI, nruns, d_ConWooLit)
        now = now + 1
        d_Time = d_Time + dt
        
        if d_Time > d_tdf: #past this time duff will burn out
            d_DFI = 0 
        
        fi = FireIntensity() #fire intensity wood litter
        d_HSt = HSB_Get(dt) #herb shr consumed this time step
        d_HSfi = BRN_Intensity(d_HSt, dt)
        HSBI_Next(fi, d_HSt, d_HSfi)
        
        d_HSkg = tpa_to_kisq(d_HSt) #herb shrub to kilograms
        fi  = fi + d_HSfi #fire intensity wood litter herb shrub
        
        d_DuffCon = Duff_CPTS(d_Duf_Tot, ad_Duf_CPTS, 15) #duff that burns this time step
        
        #calculate consumption
        consumption_calc(con_amount, d_ConWooLit, d_DuffCon, d_HerShr, d_Time, fi) 

        #save outputs
        burnedup['fi'] = fi    
        burnedup['timestep'] = d_Time    
        burnedup['FlameCon'] = con_amount.dN_FlaCon
        burnedup['SmolderCon'] = con_amount.dN_SmoCon
            
        if fi <= fimin: #minimum fire intensity needed to maintain burning
            if d_Duf_Tot != 0:
                break
    
        
    compdump()
    return
        
                  

print(FireIntensity())
print(burnedup)
    
