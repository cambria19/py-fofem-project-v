from .datatypes import FuelloadInput, Emission, Consumption, ConOutput
from .burnup import brn_run

# Name: Fue_CalcPP (Lit)
# Desc: Calc the Post Load and Percent Consumed using Pre-load and Consumed
#       this is a utility used by various Fuel catagories


def Fue_calcPPLit(flinput: FuelloadInput, Con: ConOutput):
    # TODO: Add Fue_calcPP
    if flinput.f_Lit !=0 :
        Con.f_LitPos = flinput.f_Lit - Con.f_LitCon
        Con.f_LitPer = (Con.f_LitCon/flinput.f_Lit) * 100
    else:
        Con.f_LitPos = Con.f_LitPer = 0
    if Con.f_LitPos > flinput.f_Lit:
        Con.f_LitPos = flinput.f_Lit
    return


# Name: Fue_CalcPP (dw1)
# Desc: Calc the Post Load and Percent Consumed using Pre-load and Consumed
#       this is a utility used by various Fuel catagories

def Fue_calcPPdw1(flinput: FuelloadInput, Con: ConOutput):
    # TODO: Add Fue_calcPP
    if flinput.f_DW1 !=0 :
        Con.f_DW1Pos = Con.f_DW1Pre - Con.f_DW1Con
        Con.f_DW1Per = (Con.f_DW1Con/flinput.f_DW1) * 100
    else:
        Con.f_DW1Pos = Con.f_DW1Per = 0
    if Con.f_DW1Pos > flinput.f_DW1:
        Con.f_DW1Pos = flinput.f_DW1
    return

# Name: Fue_CalcPP (dw10)
# Desc: Calc the Post Load and Percent Consumed using Pre-load and Consumed
#       this is a utility used by various Fuel catagories

def Fue_calcPPdw10(flinput: FuelloadInput, Con: ConOutput):
    # TODO: Add Fue_calcPP
    if flinput.f_DW10 !=0 :
        Con.f_DW10Pos = Con.f_DW10Pre - Con.f_DW10Con
        Con.f_DW10Per = (Con.f_DW10Con/flinput.f_DW10) * 100
    else:
        Con.f_DW10Pos = Con.f_DW10Per = 0
    if Con.f_DW10Pos > flinput.f_DW10:
        Con.f_DW10Pos = flinput.f_DW10
    return

# Name: Fue_CalcPP (dw100)
# Desc: Calc the Post Load and Percent Consumed using Pre-load and Consumed
#       this is a utility used by various Fuel catagories

def Fue_calcPPdw100(flinput: FuelloadInput, Con: ConOutput):
    # TODO: Add Fue_calcPP
    if flinput.f_DW100 !=0 :
        Con.f_DW100Pos = Con.f_DW100Pre - Con.f_DW100Con
        Con.f_DW100Per = (Con.f_DW100Con/flinput.f_DW100) * 100
    else:
        Con.f_DW100Pos = Con.f_DW100Per = 0
    if Con.f_DW100Pos > flinput.f_DW100:
        Con.f_DW100Pos = flinput.f_DW100
    return




# Name: BCM_Get3
# Desc: Get an individual 3+ inch wood Consumed load that burnup calculated
# NOTE: Burnup calculates the remaining load so we need to calc the
#        consumed amount using original load.
# Note-1: Make sure that we don't go below 0, I think burnup might send
#          back a remaining load that could be a very small and
#          insignificant fraction great than the load sent in, so this
#          will just round it to 0
#  Ret: consumed amount
def BCM_Get3():
    # TODO: Add BCM_Get3
    return


# Name: PerCon
# Desc: Calculate a percent of consumed from pre burn load.
#   In: preburn load and consumed amount
#  Ret: percent as a whole number
def PerCon():
    # TODO: Add PerCon
    return


# Name: BCM_Mngr
# Desc: Run Burnup, set & check inputs, run burnup and get the outputs.
# Note-1: This checks inputs before settting them into Burnup, Burnup
#          also has a function for checking inputs, some of the inputs
#          are checked in each case.
# Note-2: change 1-7-2015, now have a new litter eq for the Southeast that
#         will do litter consumption instead of letting burnup do it,
#         but we still need to let burnup do its thing with the litter
#         because of fire intensity and emissions.
#         See other notes in  BCM_SetInputs() function heading.
# Note-3:  change 9-15-16
#         Pine Flatwoods (southeast) has it's litter equation, so we do
#         the same thing as in Note-2 above


def BCM_Mngr(con: Consumption, flinput: FuelloadInput, emi: Emission):
    brn_run()  # run burnup
    # update Consumption struct with consumed amounts
    Fue_calcPP()
    BCM_Get3()

    # calc pre and post loads and update Consumption struct
    # pre is input loads, post is input-consumed

    # calc percent consumed and update consumption struct
    PerCon()

    # calc totals for 1k sound and rotten (pre, con, post)
    # sum up the different size classes within 1k fuels

    # get emmisions from emissions output structure
    # unit conversions if necessary
