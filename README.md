# fofem_python

fofem_python is a python version of the First Order Fire Effects Model (FOFEM) (Reinhardt et al. 1997) intended as a prototype prior to incorporation into WRF-SFIRE (Mandel et al, 2011). FOFEM best fits this need because it is unique in modeling consumption of multiple strata over time, which allows for heat flux modeling, as opposed to just providing the total amounts consumed. fofem_python includes only the code required for calculating fuel consumption and emissions, excluding other first order effects such as mortality and soil heating. Additional information about FOFEM, including download instructions and a user guide can be found here: https://www.firelab.org/project/fofem-fire-effects-model. 

Consumption:
fofem_python models the consumption of herbaceous, shrub, canopy, litter, and dead woody fuels from size class 1h to 1000h. 1000h fuels are further broken down into subclasses by size and whether the wood is rotten or sound. The percent of herb, shrub, canopy, and duff that will be consumed is determined by various relationships from the literature depending on season, region, and covergroup. The same equation numbers used to specify these relationships in FOFEM are used in fofem_python. Whether the fuels are naturally distributed, in piles or slash is also accounted for. FOFEM allows the user to specify fuel moistures for various levels of duff, but currently fofem_python only allows one duff moisture that is applied to all the duff. The Fuel Characteristic  Classification System (FCCS) is used to provide initial fuel loadings and fofem_python uses the save FCCS csv file as FOFEM to store that data. Once the effective fuel loads of herb, shrub, duff, and canopy have been established by the hsf_manager, which only occurs once at the start,  BURNUP begins. 

BURNUP (Albini, 1995) is a semi empirical processes driven model that is used to simulate the consumption of dead woody fuels, including litter. This occurs in a time loop and is the largest and most complex portion of FOFEM. In fofem_python, herb, shrub, and duff consumption per time step has been added to the BURNUP loop. The physical basis of BURNUP is that the interactions, ie. heatflux, between pieces of fuel is key to representing overall fire intensity and accurate consumption. Each size class of dead woody fuel (ie 100h) is considered a fuel component and each fuel component interacts with every fuel component the same size or smaller. The smallest component is “alone”, it does not interact with other components but may interact with duff if it has not burned out yet. There is assumed to be an ignition pulse, and then a drying period before burning begins. This period is generally very short and negligible for all but large moist fuels. Each fuel component has certain properties, including a surface area to volume ratio (sigma), moisture (fmois), oven dry density (dendry), ignition temperature, fraction alight (flit), and fraction out (fout). The components are ordered by increasing size, moisture and density and assembled in a list called all_fuel where each item in the list is of type FuelComponent. BURNUP loops through the list of fuel components, and respective interacting components, and computes heat exchange, diameter reduction and mass consumed for each one. This data is stored in arrays, which are indexed as lower triangle matrices packed into single dimensional arrays with the zeros omitted. The fuel component index is i and the interacting component index is j.  By definition the alone component can not interact with itself, therefore "row length" = i + 2, and interaction_index = (row_length - 1)! + j - 1. 


Emissions:
Once consumed amounts are calculated for all fuel strata, emission factors are applied. FOFEM has basic emission factors for PM 2.5, CH4, CO, CO2, PM10, NOX and SO2, and an option for expanded emissions that use emission factors from Urbanski et al (2014). Emissions from smoldering and flaming combustion are differentiated. It is also an option to provide alternate emission factors. Consumption is considered to be by flaming if fire intensity is greater than 15 Kw m-2. 1000h fuels can simultaneously be partly consumed by smoldering and partly consumed by flaming due to the division into sub size classes and rotten sound categories, but all other fuels are consumed entirely by either flaming or smoldering at a given timestep. All herbaceous, shrub, and canopy fuels are consumed by flaming, all duff is consumed by smoldering. 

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

Units: 
All fuel loads in the FCCS csv file are in Tons per Acre. Herb, Shrub and Canopy loads always remain in ton ac-1 unless clearly specified in a specific consumption equation from the literature. BURNUP works in Kg m-2, therefore all dead woody fuels and litter are converted to Kg m-2. Duff is also converted to Kg m-2 because of its more prominent use in BURNUP, but is converted back to TPA, or other clearly specified units, in certain consumption equations from the literature. Final outputs are in Tons per Acre. 
Use Example:

Mandel, J., J. D. Beezley, and A. K. Kochanski, 2011: Coupled atmosphere-wildland fire modeling with WRF 3.3 and SFIRE 2011. Geoscientific Model Development, 4, 591–610, https://doi.org/10.5194/gmd-4-591-2011.

Reinhardt, E. D., R. E. Keane, and J. K. Brown, 1997: First Order Fire Effects Model: FOFEM 4.0, user’s guide. U.S. Department of Agriculture, Forest Service, Intermountain Research Station,.

Urbanski, R., 2014: Wildland fire emissions, carbon, and climate: Emission factors. Forest Ecology and Management: 317, 51-60, https://doi.org/10.1016/j.foreco.2013.05.045

## How-to install the library
### Install the library

To install the library
```bash
git clone https://github.com/wirc-sjsu/fofem_python
cd fofem_python
pip install .
```

For developers use

```bash
pip install -e .
```

If you want to run the tests, you need to install optional dependancies with

Bash:
```bash
pip install -e .[tests]
```

Zsh:
```zsh
pip install -e ".[tests]"
```

### Compile FOFEM and SpatialFOFEM
The FOFEM and SpatialFOFEM original cpp versions are loaded as submodules for testing.

In order to compile **FOFEM** or **SpatialFOFEM**, you need `cmake` ([how to install cmake on your machine](https://cgold.readthedocs.io/en/latest/first-step/installation.html)).

#### FOFEM
In `fofem_python` directory, you have to first get the sources from the [WIRC FOFEM repository](https://github.com/wirc-sjsu/fofem).

```bash
git submodule init tests/fofem
git submodule update
```

You can now compile FOFEM:

```bash
make fofem.
```

It will create the directory `tests/fofem/build` where the executable will be created. You can remove the build directory by using:

```bash
make clean_fofem
```

#### SpatialFOFEM
In `fofem_python` directory, you have to first get the sources from the [WIRC SpatialFOFEM repository](https://github.com/wirc-sjsu/SpatialFOFEM).

```bash
git submodule init tests/SpatialFOFEM
git submodule update
```

You can now compile FOFEM:

```bash
make SpatialFOFEM
```

It will create the directory `tests/SpatialFOFEM/build` where the executable will be created. You can remove the build directory by using:

```bash
make clean_SpatialFOFEM
```

## Run the test

To run unit test from the root directory:
```bash
pytest tests/unit
```

To run `test_c.py` from the root directory:
```bash
pytest tests/test_c.py
```



