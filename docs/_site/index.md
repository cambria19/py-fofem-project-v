# Python FOFEM Project
---

**py_fofem** is a python version of FOFEM (Reinhardt et al. 1997) intended as a prototype prior to incorporation into WRF-SFIRE (Mandel et al, 2011). FOFEM best fits this need because it is unique in modeling consumption of multiple strata over time, which allows for heat flux modeling, as opposed to just providing the total amounts consumed. py_fofem includes only the code required for calculating fuel consumption and emissions, excluding other first order effects such as mortality and soil heating. Additional information about FOFEM, including download instructions and a user guide can be found here: https://www.firelab.org/project/fofem-fire-effects-model. 

- **Consumption**:
py_fofem models the consumption of herbaceous, shrub, canopy, litter, and dead woody fuels from size class 1h to 1000h. 1000h fuels are further broken down into subclasses by size and whether the wood is rotten or sound. The percent of herb, shrub, canopy, and duff that will be consumed is determined by various relationships from the literature depending on season, region, and covergroup. The same equation numbers used to specify these relationships in FOFEM are used in py_fofem. Whether the fuels are naturally distributed, in piles or slash is also accounted for. FOFEM allows the user to specify fuel moistures for various levels of duff, but currently py_fofem only allows one duff moisture that is applied to all the duff. The Fuel Characteristic  Classification System (FCCS) is used to provide initial fuel loadings and py_fofem uses the save FCCS csv file as FOFEM to store that data. Once the effective fuel loads of herb, shrub, duff, and canopy have been established by the hsf_manager, which only occurs once at the start,  BURNUP begins. 

 - **BURNUP** (Albini, 1995) is a semi empirical processes driven model that is used to simulate the consumption of dead woody fuels, including litter. This occurs in a time loop and is the largest and most complex portion of FOFEM. In py_fofem, herb, shrub, and duff consumption per time step has been added to the BURNUP loop. The physical basis of BURNUP is that the interactions, ie. heatflux, between pieces of fuel is key to representing overall fire intensity and accurate consumption. Each size class of dead woody fuel (ie 100h) is considered a fuel component and each fuel component interacts with every fuel component the same size or smaller. The smallest component is “alone”, it does not interact with other components but may interact with duff if it has not burned out yet. There is assumed to be an ignition pulse, and then a drying period before burning begins. This period is generally very short and negligible for all but large moist fuels. Each fuel component has certain properties, including a surface area to volume ratio (sigma), moisture (fmois), oven dry density (dendry), ignition temperature, fraction alight (flit), and fraction out (fout). The components are ordered by increasing size, moisture and density and assembled in a list called all_fuel where each item in the list is of type FuelComponent. BURNUP loops through the list of fuel components, and respective interacting components, and computes heat exchange, diameter reduction and mass consumed for each one. This data is stored in arrays, which are indexed as lower triangle matrices packed into single dimensional arrays with the zeros omitted. The fuel component index is i and the interacting component index is j.  By definition the alone component can not interact with itself, therefore "row length" = i + 2, and interaction_index = (row_length - 1)! + j - 1. 


- **Emissions**:
Once consumed amounts are calculated for all fuel strata, emission factors are applied. FOFEM has basic emission factors for PM 2.5, CH4, CO, CO2, PM10, NOX and SO2, and an option for expanded emissions that use emission factors from Urbanski et al (2014). Emissions from smoldering and flaming combustion are differentiated. It is also an option to provide alternate emission factors. Consumption is considered to be by flaming if fire intensity is greater than 15 Kw m-2. 1000h fuels can simultaneously be partly consumed by smoldering and partly consumed by flaming due to the division into sub size classes and rotten sound categories, but all other fuels are consumed entirely by either flaming or smoldering at a given timestep. All herbaceous, shrub, and canopy fuels are consumed by flaming, all duff is consumed by smoldering. 

- **Note on Units**: 
All fuel loads in the FCCS csv file are in Tons per Acre. Herb, Shrub and Canopy loads always remain in ton ac-1 unless clearly specified in a specific consumption equation from the literature. BURNUP works in Kg m-2, therefore all dead woody fuels and litter are converted to Kg m-2. Duff is also converted to Kg m-2 because of its more prominent use in BURNUP, but is converted back to TPA, or other clearly specified units, in certain consumption equations from the literature. Final outputs are in Tons per Acre. 

Mandel, J., J. D. Beezley, and A. K. Kochanski, 2011: Coupled atmosphere-wildland fire modeling with WRF 3.3 and SFIRE 2011. Geoscientific Model Development, 4, 591–610, https://doi.org/10.5194/gmd-4-591-2011.

Reinhardt, E. D., R. E. Keane, and J. K. Brown, 1997: First Order Fire Effects Model: FOFEM 4.0, user’s guide. U.S. Department of Agriculture, Forest Service, Intermountain Research Station,.

Urbanski, R., 2014: Wildland fire emissions, carbon, and climate: Emission factors. Forest Ecology and Management: 317, 51-60, https://doi.org/10.1016/j.foreco.2013.05.045 :


## Installation

### Prerequisites

To install the py_fofem library, follow these steps:

### 1. Clone the Repository

You can clone the repository using either HTTPS or SSH. Choose one of the following methods:

#### Using HTTPS:
```bash
git clone https://github.com/wirc-sjsu/fofem_python.git
```

#### Using SSH:
```bash
git clone git@github.com/wirc-sjsu/fofem_python.git
```

### 2. Install py_fofem and its Dependencies

Navigate to the cloned repository and install the py_fofem library along with its dependencies using `pip`:

```bash
cd py_fofem
pip install .
```

### 3.1. Run py_fofem in command line

Run the python library and provide inputs.

- __Coordinates__ of the fire in decimal degrees, used to determine region.
- __Date and time__, formatted as "YYY-MM-DD_HH:MM:SS", used to determine season.
- __FCCS fuelbed name__, as written in the fccs fuelbed csv file (see appendix).
- __Timestep__, in seconds, default 15 seconds.
- __Fuel Moisture for 1000h__ dead woody fuels (range 0.01 - 3).
- __Fuel Moisture for 100h__ dead woody fuels (range 0.01 - 3).
- __Fuel Moisture for 10h__ dead woody fuels (range 0.01 - 2.98).
- __Fuel Moisture for 1h__ dead woody fuels (range 0.01 - 1).
- __Fuel Moisture for Litter__ (range 0.01 - 1).
- __Fuel Moisture for Duff__ (range 0.01 - 1.96).
- __Temperature__, in Celcius, default 21 C.
- __Wind speed__ at top of fuelbed, in m/s, default 0.
- __Percent crown burned__, default 50%.
- __Fuel Catagory__, either Natural, Piles or Slash, default Natural.
- __Duff type__, either “DuffHigh”, “DuffLow”, “PeatHigh”, or “PeatLow”, default “DuffLow”.

***Example with sample values:***
```zsh
python -m py_fofem --lat 45.5 --lon -122.5 --date_time "2022-01-01 12:00:00" \
--fuelbed_name "432 Florida poisontree -- West Indian mahogany forest" --timestep 15 \
--fmois1kh 0.1 --fmois100h 0.1 --fmois10h 0.1 --fmois1h 0.1 --fmoislit 0.1 --fmoisduff 0.1 \
--ambient_temp 20 --windspeed 5 --percent_crown_burn 50 --fuelcat "Natural" --dufftype "DuffLow"
```
If the run is successful, it will prompt you to save the data   
"Do you want to save the data? (y/n): "  
Enter y or n.    
If you enter y it will ask where you want to save the csv file.  
If a valid path is provided, it will show the message "Data successfully saved"  

### 3.2. Run py_fofem in the graphic user interface

Open the GUI from the command line

```zsh
python -m py_fofem --gui
```
Provide inputs in the windows that appears. These are the same as if you were running it in the command line as described above. 
Values initially in the windows will be used as defaults if you do not provide a new input. 

When you press the "Run" button, the code will execute. If the run was successful, a message box will appear and prompt you for a path to save the csv file too. 

Info, and potentially errors, regarding the run will appear in the text box at the bottom. 