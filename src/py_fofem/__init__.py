"""
py_fofem
========

Calculate the consumption and emissions from a fire burning in a FCCS fuelbed.

User inputs required: 
Coordinates of the fire in decimal degrees, used to determine region, no default
Date, formatted as "YYY-MM-DD_HH:MM:SS", used to determine season, no default
 FCCS fuelbed name, as written in the fccs fuelbed csv file (see appendix), no default
 Timestep, in seconds, default 15 seconds
 Fuel_moistures for dead woody fuels size 1000h, 100h, 10h, 1h, litter, and duff. Minimum requirement is 10h and duff, and the rest can be determined with adjusted factors. No default. 
Temperature, in Celcius, default 21 C
Wind speed at top of fuelbed, in m/s, default 0
Percent crown burned, default 50%
Fuelcatagory, either Natural, Piles or Slash, default Natural
 Dufftype, either “DuffHigh”, “DuffLow”, “PeatHigh”, or “PeatLow”, default “DuffLow”

Outputs:
Consumption of litter, duff, herbaceous, canopy, shrub, down woody (dw) 1hour, dw 10h, dw 100, and dw 1000h fuels in tons per acre each timestep. 
Fire intensity intensity in KW m-2 each timestep
Emissions of PM 2.5, CH4, CO, CO2, pm10, NOX and SO2 from flaming and smoldering in tons per acre each timestep. Other chemical species can be provided if you use the Urbanski emission factors or custom emission factors. 
The time when the fire went out (last timestep with consumption). 

Further Documentation in README
-------------

How to access the documentation
"""

#from .cli_run import cli_run
from pint import UnitRegistry
ureg = UnitRegistry()
Q_ = ureg.Quantity