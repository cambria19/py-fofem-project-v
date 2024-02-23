import logging
import math


from .datatypes import HSFBDCon, FuelloadInput, GlobalStatic, ConOutput, FuelComponent, ComponentInteraction, PointDynamic, SigmaVals, e_DuffType
from .duff import duff_manager
from .es_calc import es_calc
from .utils import loc, tpa_to_kisq


# Run Burnup

def set_fuelcomponent_inputs():
    #set inputs similar to set_brnfuel
    return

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


def FireIntensity(fuel_component:FuelComponent):
    #TODO check how moisture is handled, latent heat?
    sim_params = GlobalStatic()
    fuel_component = FuelComponent()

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
    for k in range(1, sim_params.number + 1):
        wdotk = wnoduff = 0.0

        for l in range(k + 1):
            kl = loc(k, l)
            wdotk += fuel_pair[kl].wodot

        term = (1.0 - fuel_component[k-1].ash) * fuel_component[k-1].htval * wdotk * 1e-03
        ark = fuel_component[k-1].area

        if ark > fuel_pair.e_small:
            fuel_component[k-1].fint = term / ark - term
        else:
            fuel_component[k-1].fint = 0.0

        k0 = loc(k, 0)
        wnoduff = wdotk - fuel_pair.wodot[k0]

        noduffterm = (1.0 - fuel_component[k-1].ash) * fuel_component[k-1].htval * wnoduff * 1e-03

        if wnoduff > 0.0:
            fracf = wnoduff / wdotk
            test = fracf * fuel_component[k-1].fint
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
        sum = sum + term
        noduffsum = noduffsum + noduffterm
        wnoduffsum = wnoduffsum + wnoduff

        d = d_TotFla + d_TotSmo  # total consumed
    return sum


# Name: tempf
# Desc: Returns a fire environment temperature , TEMPF , given the fire intensity
#      q in kW / square meter , the ambient temperature tamb in Kelvins, and the
#      dimensionless mixing parameter r.


def TempF(q, r, env_var:PointDynamic):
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
            tempf = rnext * env_var.tamb
            logging.debug("Tamb = " + str(env_var.tamb))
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


def ff(x, tpfi, tpig, env_var:PointDynamic):
    a03 = -1.3371565
    a13 = 0.4653628
    a23 = -0.1282064

    b03 = a03 * (tpfi - tpig) / (tpfi - env_var.tamb)
    return b03 + x * (a13 + x * (a23 + x))


def TIgnite(tpdr, tpig, tpfi, cond, chtd, fmof, dend, hbar, sim_params:GlobalStatic, env_var:PointDynamic):
    # TODO, C code gets stuck in infinite loop for certain values like high tamb
    pinv = 2.125534
    hvap = 2.177e06
    cpm = 4186.0
    conc = 4.27e-04

    xlo = 0.0
    xhi = 1.0

    for count in range(10000):
        xav = 0.5 * (xlo + xhi)
        fav = ff(xav, tpfi, tpig, env_var)

        if abs(fav) > sim_params.e_small:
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
    dtb = tpdr - env_var.tamb
    dti = tpig - env_var.tamb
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


def start(dt, now, fuel_component:FuelComponent, env_var:PointDynamic, sim_params:GlobalStatic):
    rindef = 1.0e30
    gd_Fudge1 = 0
    gd_Fudge2 = 0

    ad_Con = 0

    for k in range(1, sim_params.number + 1):  # do k = 1, number
        fuel_component[k-1].fout = 0.0
        fuel_component[k-1].flit = 0.0
        fuel_component[k-1].alfa = fuel_component[k-1].condry / (
            fuel_component[k-1].dendry * fuel_component[k-1].cheat
        )

        # effect of moisture on burning rate (scale factor)
        delm = 1.67 * fuel_component[k-1].fmois
        # effect of componant mass density (empirical)
        heatk = fuel_component[k-1].dendry / 446.0
        # empirical burn rate factor J/cu m -K
        heatk = heatk * 2.01e06 * (1.0 + delm)
        # normalize out driving temperature difference (Tfire-Tchar) to
        # average value of ab experiments used to find above constants
        fuel_component[k-1].work = 1.0 / (255.0 * heatk)

        for l in range(0, k + 1):  #do l = 0, k
            kl = loc(k, l) 
            fuel_pair.tout[kl] = rindef #time larger of componants is extinguished (burned out)
            fuel_pair.tign[kl] = rindef #time of ignition for larger componant
            fuel_pair.tdry[kl] = rindef #time of drying start of larger componant
            fuel_pair.tcum[kl] = 0.0 #cumulative temp integral for qcum
            fuel_pair.qcum[kl] = 0.0 #cumulative heat input to larger of componant pair
        #end for k
    
    #make first estimate of drying times for all componants
    #these times are usually brief and make litte or no difference
    r = env_var.r0 + 0.25 * env_var.dr #calc mixing parameter r where r = min r + (max r - min r) = max r
    tf = TempF(env_var.fi, r, env_var) #calc temp of fire environment, inputs are fire intensity and mixing parameter
    ts = env_var.tamb #surface temperature is ambient temperature

    if tf <= (sim_params.tpdry + 10.0): #check if the fire environment temperature is hotter (by 10 K) than the temp where all fuel componants start drying
        return 1            #stop, igniting fire cannot fry fuel

    thd = (sim_params.tpdry - ts) / (tf - ts) #calc theta, the dimensionless temperature rise required for the start of surface drying
    tx = 0.5 * (ts + sim_params.tpdry) #average between surface temp and temp required for all fuel componants to start drying

    for k in range(1, sim_params.number + 1): #do k=1, number , number is actual number of fuel componants
        factor = fuel_component[k-1].dendry * fuel_component[k-1].fmois #dry density * fuel moisture of componant k
        conwet = fuel_component[k-1].condry + 4.27e-04 * factor #ovendry thermal conductivity of k * factor and constant
        for l in range(0, k + 1):
            kl = loc(k, l)
            dia = fuel_pair.diam[kl] #save diameter reduction rate
        
            hf, hb, en = HeatExchange(dia, tf, tx, conwet) #calc hf (film heat transfer coefficient), 
                                                              #hb ("effective" film heat transfer coefficient including radiation heat transfer), 
                                                              #c (wood's thermal conductivity)
                                                              #en (themodified Nusselt number used to estimate onset of surface drying)
            dryt = DryTime(en, thd) #dimentionless time required to acheive dimensionless temperature rise required for the start of drying
            cpwet = fuel_component[k-1].cheat + fuel_component[k-1].fmois * fuel_component.ch2o #heat capacity of non dry componant
            fac = (0.5 * dia) ** 2 / conwet # specific conductance per unit area of non dry wood
            fac = fac * fuel_component[k-1].dendry * cpwet #account for changing fac as drying occurs
            dryt = fac * dryt #acount for change in time required for drying as the heat capacoity and conductivity of the wood change as it dries. 
            fuel_pair.tdry[kl] = dryt #save dimentionless time required to acheive dimensionless temperature rise required for the start of drying
            
    # Next, determine which conponants are alight in spreading fire
    tsd = sim_params.tpdry  #temp where all fuel componants start drying
    for k in range(1, sim_params.number + 1): #do k = 1, number
        c = fuel_component[k-1].condry #oven dry conductivity
        tigk = fuel_component[k-1].tpig #temp of ignition in K
        for l in range(0, k + 1): #do l = 0, k
            kl = loc(k, l) 
            dryt = fuel_pair.tdry[kl] #dimentionless time required to acheive dimensionless temperature rise required for the start of drying
            if dryt >= dt: #check if the the time rewuied for the start of drying is longer than a timestep
                continue
            dia = fuel_pair.diam[kl] #diameter reduction rate
            ts = 0.5 * (tsd + tigk) #surface temperature = average surface drying temp and ignition temp
            hf, hb, en = HeatExchange(dia, tf, ts, c) #calc hf (film heat transfer coefficient), 
                                                      #hb ("effective" film heat transfer coefficient including radiation heat transfer), 
                                                      #c (wood's thermal conductivity)
                                                      #en (themodified Nusselt number used to estimate onset of surface drying)
            dtcum = max((tf - ts) * dt, 0.0)  #cumulative temp change for the timestep = difference between fire env temp and surface temp * timestep          
            fuel_pair.tcum[kl] += dtcum 
            fuel_pair.qcum[kl] += hb * dtcum #cumulative heat input to larger of pair , J / sq m 
            he = fuel_pair.qcum[kl] / fuel_pair.tcum[kl] #heat input over time
            dtef = fuel_pair.tcum[kl] / dt #heat input per timestep
            thd = (sim_params.tpdry - env_var.tamb) / dtef #new theta, the dimensionless temperature rise required for the start of surface drying
            if thd > 0.9:
                continue
            biot = he * dia / conwet #biot number, dimentionless quantity similar to nussult number
            dryt = DryTime(biot, thd) #dimentionless time required to acheive dimensionless temperature rise required for the start of drying
            cpwet = fuel_component[k-1].cheat + fuel_component[0].ch2o * fuel_component[k-1].fmois #heat capacity of non dry componant
            fac = (0.5 * dia) ** 2 / conwet # specific conductance per unit area of non dry wood
            fac = fac * cpwet * fuel_component[k-1].dendry #account for changing fac as drying occurs
            fuel_pair.tdry[kl] = fac * dryt #account for change in time required for drying as the heat capacoity and conductivity of the wood change as it dries. 

    nlit = 0
    trt = rindef
    
    #determine minimum ignition time and verify ignition exists
    for k in range(1, sim_params.number + 1): #do k = 1, number
        if fuel_component[k-1].flit > 0.0: #check if fraction of each component currently alight is greater than 0
            nlit += 1
        for l in range(0, k + 1):  # do l = 0, k
            kl = loc(k, l)
            trt = min(trt, fuel_pair.tign[kl])

    if nlit == 0:
        return 2  # stop, START ignites no fuel

    # deduct trt from all time estimates, resetting time origin
    for k in range(1, sim_params.number + 1):  # do k = 1, number
        for l in range(0, k + 1):  # do l =0, k
            kl = loc(k, l)
            if fuel_pair.tdry[kl] < rindef:
                fuel_pair.tdry[kl] -= trt
            if fuel_pair.tign[kl] < rindef:
                fuel_pair.tign[kl] -= trt
                
    #Now go through all component pairs and establish burning rates
    #for all componants that are ignited, extrapolate to end time dt
    for k in range(1, sim_params.number + 1): #do k = 1, number
        if fuel_component[k-1].flit == 0.0:      #not ignited
            for l in range(0, k + 1): #do l = 0, k
                kl = loc(k, l)
                fuel_pair.ddot[kl] = 0.0 #diameter reduction rate , larger of pair , m / s
                fuel_pair.tout[kl] = rindef #burnout time of larger component of pairs
                fuel_pair.wodot[kl] = 0.0 #dry loading loss rate for larger of pair
        else: #ignited
            ts = fuel_component[k-1].tchar #surface temp is char temp
            c = fuel_component[k-1].condry #conductivity is oven dry conductivity
            for l in range(0, k + 1):
                kl = loc(k, l)
                dia = fuel_pair.diam[kl]
                hf, hb, c, e = HeatExchange(dia, tf, ts, c) #calc hf (film heat transfer coefficient), 
                                                              #hb ("effective" film heat transfer coefficient including radiation heat transfer), 
                                                              #c (wood's thermal conductivity)
                                                              #en (themodified Nusselt number used to estimate onset of surface drying)
                fuel_pair.qdot[kl][now - 1] = hb * max((tf - ts), 0.0) #history ( post ignite ) of heat transfer rate 
                aint = (c / hb) ** 2
                ddt = dt - fuel_pair.tign[kl] #time since ignition
                fuel_pair.acum[kl] = aint * ddt #heat pulse area for historical rate averaging
                fuel_pair.ddot[kl] = fuel_pair.qdot[kl][now - 1] * fuel_component[k-1].work #diameter reduction rate , larger of pair , m / s
                                                                                                    #product of the rate of heat transfer to it, per unit surface area, and the quantity work( k )
                fuel_pair.tout[kl] = dia / fuel_pair.ddot[kl]       #time burned out is diameter/diameter reduction rate
                dnext = max(0.0, (dia - ddt * fuel_pair.ddot[kl])) #new diameter = old diameter - time since ignition * diameter reduction rate
                wnext = fuel_pair.WOO[kl] * (dnext / dia) ** 2 #update fuel load
                fuel_pair.wodot[kl] = (fuel_pair.WOO[kl] - wnext) / ddt #dry loading loss rate for larger of pair
                fuel_pair.diam[kl] = dnext #set new diameter
                d_ConWooLit += Get_Cons(fuel_pair.WOO[kl], wnext) #consumed woody fuels and litter

                fuel_pair.WOO[kl] = wnext #set new dry loading of ignition pairs

                df = 0.0
                if dnext <= 0.0: #no fuel left
                    df = fuel_pair.xmat[kl] #consolidated interaction matrix
                    if kl == 0:
                        gd_Fudge1 = fuel_pair.wodot[kl]
                    else:
                        gd_Fudge2 = fuel_pair.wodot[kl]
                    fuel_pair.wodot[kl] = 0.0
                    fuel_pair.ddot[kl] = 0.0

                fuel_component[k-1].flit -= df #update fraction of each component currently alight
                fuel_component[k-1].fout += df #update fraction of each component currently gone out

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


def Step(dt, tin, fid, ncalls, ad_Con, fuel_component:FuelComponent, env_var:PointDynamic, sim_params:GlobalStatic):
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

    for k in range(1, sim_params.number + 1):
        c = fuel_component[k-1].condry

        for l in range(k + 1):
            kl = loc(k, l)
            tdun = fuel_pair.tout[kl]

            if tnow >= tdun:  # see if k of ( k , l ) pair burned out
                fuel_pair.ddot[kl] = 0.0
                fuel_pair.wodot[kl] = 0.0
                continue  # Go to 10

            if tnext >= tdun:
                tgo = tdun - tnow
                fuel_pair.ddot[kl] = fuel_pair.diam[kl] / tgo
                fuel_pair.wodot[kl] = fuel_pair.WOO[kl] / tgo
                ad_Con += Get_Cons(fuel_pair.WOO[kl], 0.0)
                fuel_pair.WOO[kl] = 0.0
                fuel_pair.diam[kl] = 0.0
                continue

            # See if k of ( k , l ) pair burned out
            tlit = fuel_pair.tign[kl]

            if tnow >= tlit:
                ts = fuel_component[k-1].tchar

                if l == 0:
                    r = env_var.r0 + 0.5 * env_var.dr
                    gi = env_var.fi + fid
                elif l == k:
                    r = env_var.r0 + 0.5 * (1.0 + fuel_component[k-1].flit) * env_var.dr
                    gi = env_var.fi + fuel_component[k-1].flit * fuel_component[k-1].fint
                else:                                       #(l!=0 && l!=k)
                    r = env_var.r0 + 0.5 * (1.0 + fuel_component[k-1].flit) * env_var.dr
                    gi = env_var.fi + fuel_component[k-1].fint + fuel_component[l-1].flit * fuel_component[l-1].fint

                tf = TempF(gi, r, env_var)
                dia = fuel_pair.diam[kl]
                hf, hb, en = HeatExchange(env_var.u, env_var.d, dia, tf, ts, c)
                qqq = hb * max(tf - ts, 0.0)
                tst = max(tlit, tifi)
                nspan = max(1, round((tnext - tst) / dt))  # nint((tnext-tst)/dt))

                if nspan <= sim_params.MXSTEP:
                    fuel_pair.qdot[kl][nspan - 1] = qqq
                else:  # do mu = 2 , MXSTEP
                    for mu in range(2, sim_params.MXSTEP + 1):
                        fuel_pair.qdot[kl][mu - 2] = fuel_pair.qdot[kl][mu - 1]
                    fuel_pair.qdot[kl][sim_params.MXSTEP - 1] = qqq

                aint = math.pow(2, c / hb)
                fuel_pair.acum[kl] += aint * dt
                tav1 = tnext - tlit
                tav2 = fuel_pair.acum[kl] / fuel_component[k-1].alfa
                tav3 = pow(2, dia / 4.0) / fuel_component[k-1].alfa
                tavg = tav1

                if tav2 < tavg:
                    tavg = tav2

                if tav3 < tavg:
                    tavg = tav3

                index = min(nspan, sim_params.MXSTEP)  # index = 1+min(nspan, MXSTEP)
                qdsum = 0.0
                tspan = 0.0
                deltim = dt

                for index in range(index, 0, -1):
                    index -= 1

                    if index == 0:  # ==1
                        deltim = tnext - tspan - tlit

                    if tspan + deltim >= tavg:
                        deltim = tavg - tspan

                    qdsum += fuel_pair.qdot[kl][index] * deltim
                    tspan += deltim

                    if tspan >= tavg:
                        break

                qdavg = max(qdsum / tspan, 0.0)
                fuel_pair.ddot[kl] = qdavg * fuel_component[k-1].work
                dnext = max(0.0, dia - dt * fuel_pair.ddot[kl])
                wnext = fuel_pair.WOO[kl] * pow(2, dnext / dia)

                if dnext == 0.0 and fuel_pair.ddot[kl] > 0.0:
                    fuel_pair.tout[kl] = tnow + dia / fuel_pair.ddot[kl]
                elif 0.0 < dnext < dia:
                    rate = dia / (dia - dnext)
                    fuel_pair.tout[kl] = tnow + rate * dt

                if qdavg <= sim_params.MXSTEP:  # <=20.0 in Albini's code
                    fuel_pair.tout[kl] = 0.5 * (tnow + tnext)

                ddt = min(dt, (fuel_pair.tout[kl] - tnow))
                fuel_pair.wodot[kl] = (fuel_pair.WOO[kl] - wnext) / ddt
                fuel_pair.diam[kl] = dnext
                ad_Con += Get_Cons(fuel_pair.WOO[kl], wnext)
                fuel_pair.WOO[kl] = wnext
                continue

            # See if k of ( k , l ) has reached outer surface drying stage yet
            dryt = fuel_pair.tdry[kl]

            if tnow >= dryt and tnow < tlit:
                if l == 0:
                    r = env_var.r0
                    gi = env_var.fi + fid
                elif l == k:
                    r = env_var.r0
                    gi = env_var.fi
                else:  # if(l!=0 && l!=k)
                    r = env_var.r0 + 0.5 * fuel_component[l-1].flit * env_var.dr
                    gi = env_var.fi + fuel_component[l-1].flit * fuel_component[l-1].fint

                tf = TempF(gi, r, env_var)
                ts = env_var.tamb
                dia = fuel_pair.diam[kl]

                hf, hb, en = HeatExchange(env_var.u, env_var.d, dia, tf, ts, c)
                # call heatx( u , d , dia , tf , ts , hf , hb , c , e )
                dtemp = max(0.0, tf - ts)
                dqdt = hb * dtemp
                fuel_pair.qcum[kl] += dqdt * dt
                fuel_pair.tcum[kl] += dtemp * dt
                dteff = fuel_pair.tcum[kl] / (tnext - dryt)
                heff = fuel_pair.qcum[kl] / fuel_pair.tcum[kl]
                tfe = ts + dteff
                dtlite = rindef

                if tfe > (fuel_component[k-1].tpig + 10.0):
                    dtlite = TIgnite(
                        sim_params.tpdry,
                        fuel_component[k-1].tpig,
                        tfe,
                        fuel_component[k-1].condry,
                        fuel_component[k-1].cheat ,
                        fuel_component[k-1].fmois ,
                        fuel_component[k-1].dendry,
                        heff,
                    )

                fuel_pair.tign[kl] = 0.5 * (dryt + dtlite)

                # If k will ignite before time step over , must interpolate
                if tnext > fuel_pair.tign[kl]:
                    ts = fuel_component[k-1].tchar
                    hf, hb, en = HeatExchange(env_var.u, env_var.d, dia, tf, ts, c)
                    fuel_pair.qdot[kl][0] = hb * max(tf - ts, 0.0)

                continue
            # end if

            # If k of ( k , l ) still coming up to drying temperature , accumulate
            # heat input and driving temperature difference , predict drying start
            if tnow < dryt:
                factor = fuel_component[k-1].fmois * fuel_component[k-1].dendry
                conwet = fuel_component[k-1].condry + 4.27e-04 * factor
            if l == 0:
                r = env_var.r0
                gi = env_var.fi + fid
            elif l == k:
                r = env_var.r0
                gi = env_var.fi
            else:
                r = env_var.r0 + 0.5 * fuel_component[l-1].flit * env_var.dr
                gi = env_var.fi + fuel_component[l-1].flit * fuel_component[l-1].fint

            tf = TempF(gi, r, env_var)

            if tf <= (sim_params.tpdry + 10.0):
                continue

            dia = fuel_pair.diam[kl]
            ts = 0.5 * (env_var.tamb + sim_params.tpdry)

            hf, hb, en = HeatExchange(env_var.u, env_var.d, dia, tf, ts, c)

            dtcum = max((tf - ts) * dt, 0.0)
            fuel_pair.tcum[kl] += dtcum
            fuel_pair.qcum[kl] += hb * dtcum
            he = fuel_pair.qcum[kl] / fuel_pair.tcum[kl]
            dtef = fuel_pair.tcum[kl] / tnext
            thd = (sim_params.tpdry - env_var.tamb) / dtef

            if thd > 0.9:
                continue

            biot = he * dia / conwet
            dryt = DryTime(biot, thd)
            cpwet = fuel_component[k-1].cheat + fuel_component[0].ch2o * fuel_component[k-1].fmois
            fac = pow(2, 0.5 * dia) / conwet
            fac = fac * cpwet * fuel_component[k-1].dendry
            fuel_pair.tdry[kl] = fac * dryt

            if fuel_pair.tdry[kl] < tnext:
                ts = sim_params.tpdry
                hf, hb, en = HeatExchange(env_var.u, env_var.d, dia, tf, ts, c)
                dqdt = hb * (tf - ts)
                delt = tnext - fuel_pair.tdry[kl]
                fuel_pair.qcum[kl] = dqdt * delt
                fuel_pair.tcum[kl] = (tf - ts) * delt

            
            #tbar not used anywhere  tbar=0.5*(tpdry+tpig[k-1]);
            #See if ignition to occur before time step complete 
            if tf <= (fuel_component[k-1].tpig + 10.0):
                continue

            dtlite = TIgnite(
                sim_params.tpdry,
                fuel_component[k-1].tpig,
                tf,
                fuel_component[k-1].condry,
                fuel_component[k-1].cheat ,
                fuel_component[k-1].fmois ,
                fuel_component[k-1].dendry,
                hb,
            )
            fuel_pair.tign[kl] = 0.5 * (fuel_pair.tdry[kl] + dtlite)

            if tnext > fuel_pair.tign[kl]:
                ts = fuel_component[k-1].tchar
                fuel_pair.qdot[kl][0] = hb * max(tf - ts, 0.0)
            # end for l
            # end for k


    # update fractions ignited and burned out, to apply to next step start
    for k in range(1, sim_params.number + 1):
        fuel_component[k-1].flit = 0.0
        fuel_pair.fout[k - 1] = 0.0

        for l in range(k + 1):
            kl = loc(k, l)

            if tnext >= fuel_pair.tign[kl]:
                flag = True
            else:
                flag = False

            if flag and tnext <= fuel_pair.tout[kl]:
                fuel_component[k-1].flit += fuel_pair.xmat[kl]

            if tnext > fuel_pair.tout[kl]:
                fuel_component[k-1].fout += fuel_pair.xmat[kl]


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

    dfi = FireInt_DuffType(dfm, e_DuffType)
    
    if f_DufConPerCent >= 0 and f_DufConPerCent <= 100:
        ff = f_DufConPerCent/100
    else:
        ff=0.837-0.426*dfm #this is the older version, now default
    tdf = 10000 * ff * wdf / (7.5 - 2.7 * dfm)

    if tdf == 0:  # prevent division by 0
        ad_Duf_CPTS = 0
    else:
        ad_Duf_CPTS = (ff * wdf) / tdf

    return ad_Duf_CPTS, tdf, dfi  # duff consumed per timestep

def FireInt_DuffType(Rm, DuffType):
    if DuffType == e_DuffType.PeatLow:
        f = 11.25 - (4.05 * Rm)   
    elif DuffType == e_DuffType.PeatHigh:
        f = 15.00 - (5.40 * Rm)
    elif DuffType == e_DuffType.DuffLow:
        f = 18.75 - (6.75 * Rm)
    elif DuffType == e_DuffType.DuffHigh:
        f = 22.50 - ( 8.10 * Rm )
    else:    
        f = 11.25 - (4.05 * Rm) #default
    return f
    
    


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



def get_area_of_influence(all_fuels, fuel_component:FuelComponent, component_index):
    ak = 3.25 * math.exp(-20.0 * (all_fuels[component_index].fmois ** 2)) #ak is a dimensionless parameter that scales the platform area of a particle to its area of influence.
    siga = ak * fuel_component.sigma / math.pi #scaled surface area to volume ratio
    a = siga * all_fuels[component_index].wdry / all_fuels[component_index].dendry #multiply sigma (A/V) by volume (mass/density) to get area
    return a

def get_fuel_component_index(fuel_component_index:int):
    return int(0.5 * fuel_component_index * (fuel_component_index+1)) 
      
def Overlaps(all_fuels:list):
     for i, fuel_component in enumerate(all_fuels): #loop through fuel components
         component_index = get_fuel_component_index(i)
                
         for j, interacting_component in enumerate(all_fuels[:i]): #loop through interacting fuel components
             interaction_index = component_index + j
             area_ofinfluence = get_area_of_influence(all_fuels, fuel_component, interaction_index)
             interacting_component.xmat[interaction_index] = min(1.0, area_ofinfluence) #store cross coupling factor
          
         if i == 0:
             continue    
         for j, interacting_component in enumerate(all_fuels[:i-1]):
             area_ofinfluence_self = get_area_of_influence(all_fuels, fuel_component, interaction_index) #special case where the component is interacting with itself
             fuel_component.area = min(1.0 - math.exp(-area_ofinfluence_self), 1e-30) #area decreases exponentially
        
         frac = sum(interacting_component.xmat[component_index, component_index + i + 1]) #fraction of each loading influenced by interacting components
         fuel_component.alone = max((1.0-frac), 0) #the fraction of each loading that is not influenced by interacting components
         
         if frac > 1.0:
             for j, interacting_component in enumerate(all_fuels[:i-1]):
                 interacting_component.xmat[interaction_index] = interacting_component.xmat[interaction_index] / frac
    
            

# Name: Sorter
# Desc: Sorts fuel element list in order of increasing size (decreasing sigma)
#        For elements with same size, order determined on increasing moisture
#        content (fmois).  If items have same size and moisture content, order
#        on the basis of increasing mass density (dendry).  "number" elements are
#        included in the list, which has a maximum length of "maxno".  The integer
#        list:  key( j ) , j = 1 , number holds the indices in order, so other
#        fuel parameters can be ordered and associated as necessary.
# in:     maxno , number , sigma , fmois , dendry , key )


def Sorter(fuel_components:list):
    fuel_components.sort(key = lambda component: (-component.sigma, component.fmois, component.dendry))
 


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


def Arrays(all_fuels):

    Sorter(all_fuels)  # call SORTER( maxno , number , sigma , fmois , dendry , key )

    #initialize fuel interactions for all fuels
    for i, fuel_component in enumerate(all_fuels):
        for interaction_component in all_fuels[:i]: #iterate through list of all fuel components smaller than the current component (those are ones the current fuel component interacts with)
            fuel_component.interactions.append(ComponentInteraction(interaction_component)) #populate componant interaction list for this FuelComponent with interactions
        fuel_component.sort_interactions() #sort interactions by the size of the interacting component, smallest to largest
        
    OverLaps(all_fuels)  # call OVLAPS( wdry , sigma , dendry , ak , number , maxno , maxkl , xmat , elam , alone )

    for fuel_component in all_fuels:  
        componant_diam = 4.0 / fuel_component.sigma #diameter of fuel component
        wtk = fuel_component.wdry #oven dry mass of fuel component
        
        #interacting with self
        fuel_pair.xmat[kl - 1] = fuel_component.alone
        fuel_pair.WOO[kl - 1] = wtk * fuel_pair.xmat[kl - 1]

        for interaction in fuel_component.interactions:  #interacting with interaction components
            interaction.diam = componant_diam
            interaction.xmat = elam[k - 1][j - 1]
            interaction.WOO  = wtk * interaction.xmat
            
            
#for ( k = 1; k <= number; k++) {             /* do k = 1 , number */
#      diak = 4.0 / sigma[k-1];
#      wtk = wdry[k-1];
#      kl = loc(k, 0);
#      diam[kl] = diak;
#      xmat[kl] = alone[k-1];
#      WOO[kl] = wtk * xmat[kl];
#      for ( j = 1; j <= k; j++) {               /* do j = 1 , k */
#        kj = loc(k, j);
#        diam[kj] = diak;
#        xmat[kj] = elam[k-1][j-1];
#        WOO[kj] = wtk * xmat[kj]; } }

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

#all fuel is a list of all fuel components


def brn_run(hsfbdcon: HSFBDCon, flinput: FuelloadInput, con_out: ConOutput, env_var:PointDynamic, all_fuel:FuelComponent, sim_params:GlobalStatic):

    sim_params = GlobalStatic()  
    nruns = 0

    d_HerShr = con_out.f_HerCon + con_out.f_ShrCon  # total herb shrub load

    if sim_params.ntimes == 0 or sim_params.number == 0:
        print("sim_params.ntimes = 0 or sim_params.number = 0")
        ret = 0
        
    Arrays(all_fuel)
    now = 1
    d_Time = env_var.ti

    # Consume duff
    f_DufConPerCent = duff_manager(hsfbdcon, flinput, sim_params)  # percent duff consumed

    d_tdf, ad_Duf_CPTS = DuffBurn(env_var.wdf, env_var.dfm, f_DufConPerCent)
    d_Duf_Tot = ad_Duf_CPTS * d_tdf

    # do the first time step (60 seconds)
    i, d_ConWooLit = start(d_Time, now)
    if i != 0:
        i_ret = 2

    fi = FireIntensity()
    d_DuffCon = Duff_CPTS(d_Duf_Tot, ad_Duf_CPTS, 60)

    # TODO: what is d_ConBraFol
    f_ConBraFol = con_out.f_BraCon + con_out.f_FolCon
    d_FBfi = BRN_Intensity(f_ConBraFol, 60)

    d = tpa_to_kisq(d_HSt)
    d = d + tpa_to_kisq(f_ConBraFol)

    d_1FI = fi + d_HSfi

    # calculate consumption
    # TODO: what are con and d_HerShr? where are they defined?
    es_calc(con, d_ConWooLit, d_DuffCon, d_HerShr, d_Time, fi)

    fi = fi + d_HSfi + d_FBfi  # fire intensity for all fuels

    if d_Time > d_tdf:  # after this time duff will burn out
        d_DFI = 0

    # do timesteps (15s default)
    while now < -sim_params.number:  # max time steps to do
        Step(sim_params.dt, d_Time, d_DFI, nruns, d_ConWooLit)
        now = now + 1
        d_Time = d_Time + sim_params.dt

        if d_Time > d_tdf:  # past this time duff will burn out
            d_DFI = 0

        fi = FireIntensity()  # fire intensity wood litter
        # TODO: Add HSB_Get
        d_HSt = HSB_Get(sim_params.dt)  # herb shr consumed this time step
        d_HSfi = BRN_Intensity(d_HSt, sim_params.dt)
        d_HSkg = tpa_to_kisq(d_HSt)  # herb shrub to kilograms
        fi = fi + d_HSfi  # fire intensity wood litter herb shrub

        d_DuffCon = Duff_CPTS(d_Duf_Tot, ad_Duf_CPTS, 15)  # duff that burns this time step

        # calculate consumption
        es_calc(Con, d_ConWooLit, d_DuffCon, d_HerShr, d_Time, fi)

        # save outputs

        if fi <= sim_params.fimin:  # minimum fire intensity needed to maintain burning
            if d_Duf_Tot != 0:
                break

    return

all_components = []
#moisture = current moisture - sum over layers below(moisture times distance times moisture cross-couple factor(component, other layer))
def calc_moisture(component):
    layer_moist = 0
    layers_below = component.layers_below #list of layers in order by distance from component
    for i, layer in enumerate(layers_below):
        moistxdist = layer.subcomoponent.moisture * (i+1) * layer.factor
        #moistxdist = all_components[layer.subcomponent].moisture * (i+1) * layer.factor
        layers_moist = layer_moist + moistxdist
    
    component.moisture  = component.moisture - (layers_moist)
    
