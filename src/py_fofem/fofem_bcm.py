from .fofem_datatypes import FuelloadInput, Emission, Consumption
from .fofem_burnup import brn_run
# Name: Fue_CalcPP
# Desc: Calc the Post Load and Percent Consumed using Pre-load and Consumed
#       this is a utility used by various Fuel catagories


def Fue_calcPP():
    # TODO: Add Fue_calcPP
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
