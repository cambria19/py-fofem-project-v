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

Run the python library and provide inputs. Model inputs are located in config/model_inputs.json.

- __Coordinates__ of the fire in decimal degrees, used to determine region.
- __Date and time__, formatted as "YYY-MM-DD_HH:MM:SS", used to determine season.
- __FCCS fuelbed name__, as written in the src/py_fofem/data/fof_fccs.csv Num_Name column.
- __Timestep__, in seconds, default 15 seconds.
- __Fuel Moisture for 1000h__ dead woody fuels (range 0.01 - 3).
- __Fuel Moisture for 100h__ dead woody fuels (range 0.01 - 3).
- __Fuel Moisture for 10h__ dead woody fuels (range 0.01 - 2.98).
- __Fuel Moisture for 1h__ dead woody fuels (range 0.01 - 1).
- __Fuel Moisture for Litter__ (range 0.01 - 1).
- __Fuel Moisture for Duff__ (range 0.01 - 1.96).
- __Percent crown burned__, default 50%.
- __Fuel Catagory__, either Natural, Piles or Slash, default Natural.
- __Duff type__, either “DuffHigh”, “DuffLow”, “PeatHigh”, or “PeatLow”, default “DuffLow”.
- __Path to Wind and Temperature data__, either a path to a custom csv file with wind speeds and temperatures (formatted to match src/py_fofem/data/met_data.csv), or "false". If False, the values inputted for temperature and wind speed in the json will be used for all time steps. 
- __Temperature__, in Celcius, default 21 C. Only used in GUI or if no path to additional data is provided. 
- __Wind speed__ at top of fuelbed, in m/s, default 0. Only used in GUI or if no path to additional data is provided.

Example of wind and temperature data where a csv is used to vary the environment over time:

| time | u   | tamb |
|------|-----|------|
| 0    | 0.3 | 21   |
| 60   | 0.6 | 24   |
| 75   | 0.7 | 25   |



***Example:***
```zsh
python -m py_fofem 
```
Option to run with logging outputs. Logging level can be set to DEBUG, INFO, WARNING, ERROR, or CRITICAL, INFO is recommended.

```zsh
python -m py_fofem --log-level INFO
```
You will be asked whether you want to modify the model inputs. If yes, model_inputs.json will open and allow you to edit. You can also edit inputs before attempting to run py_fofem.
If the run is successful, it will prompt you to save the data.     
If you enter y or press enter it will save the consumption and emissions data as csv files. The default location is out_files/con_out.csv and out_files/emi_out.csv respectively, but you have the option to provide different paths.  

Example consumption output data:

| time | duff_consumed | herb_shrub_canopy_consumed | litter_consumed  | 1hr_consumed  | 10hr_consumed | 100hr_consumed | 1khr_consumed | frac_lit_smoldering | frac_1hr_smoldering | frac_10smo | frac_100hr_smoldering | frac_1khr_smoldering | consumed_flaming | flaming_duration | consumed_smoldering | smoldering_duration | smoldering_fraction |
|------|---------------|----------------------------|------------------|---------------|---------------|----------------|---------------|---------------------|---------------------|------------|-----------------------|----------------------|------------------|------------------|---------------------|---------------------|---------------------|
| 60.0 | 0.03852       | 0.5309417040358744         | 0.2802690582959641 | 0.016788142705073242 | 0.0           | 0.0            | 0.0           | 0.0                 | 1.0                 | 1.0        | 1.0                   | 0.0                  | 0.8112107623318385 | 60.0             | 0.05530814270507324  | 60.0               | 0.05221469148906199  |
| 75.0 | 0.00963       | 0.0                        | 0.0              | 0.004387182075757258 | 0.0           | 0.0033235797000200074 | 0.001433819296622979 | 1.0                 | 1.0                 | 1.0        | 1.0                   | 1.0                  | 0.0              | 60.0             | 0.018774581072400244 | 75.0               | 1.0                  |

Example emissions output data:
| time | pm25_flaming          | ch4_flaming          | co_flaming           | co2_flaming          | pm10_flaming         | nox_flaming         | pm25_smoldering      | ch4_smoldering      | co_smoldering       | co2_smoldering      | pm10_smoldering    | nox_smoldering     | so2_smoldering      |
|------|-----------------------|----------------------|----------------------|----------------------|----------------------|---------------------|----------------------|---------------------|---------------------|---------------------|--------------------|--------------------|---------------------|
| 60.0 | 2.1123928251121185     | 0.645723766816143    | 5.2890941704035725    | 1442.3408475336323    | 2.4926235336322997    | 2.5958744394618836   | 0.8112107623318385    | 1.2523975834136787   | 0.7608188110509875   | 16.687572816974694   | 67.9244831375275    | 1.477829148428141   | 0.0                 |
| 75.0 | 0.0                   | 0.0                  | 0.0                  | 0.0                  | 0.0                  | 0.0                 | 0.0                  | 0.42513161380343123  | 0.2582631372319378   | 5.6646666011646      | 23.057250760825465  | 0.5016553042880488  | 0.0                 |



### 3.2. Run py_fofem in the graphic user interface

Open the GUI from the command line

```zsh
python -m py_fofem --gui
```
Provide inputs in the windows that appears. These are the same as if you were running it in the command line as described above. 
Values initially in the windows will be used as defaults if you do not provide a new input. It is not possible to have variable temperatures and wind speeds when running the program from the GUI. Inputs to the GUI replace values in the configuration json file. 

When you press the "Run" button, the code will execute. If the run was successful, a message box will appear and indicate that the outputs have been saved as csv files in the out_files folder. 

Info, and potentially errors, regarding the run will appear in the text box at the bottom. 


### 3.3 Run multiple py_fofem runs consecutively 

py_fofem can be run consecutively by reading inputs from a csv. Each row in the csv file represents 1 fofem run and must be formatted to match src/py_fofem/data/daily_emissions_fofem_runs.csv. 

Example input file with 2 runs:

| lat       | lon       | date_time | fuelbed_name | timestep | fmois1kh | fmois100h | fmois10h | fmois1h | fmoislit | fmoisduff | percent_crown_burn | fuelcat  | dufftype | met_dat_path | ambient_temp | windspeed | emission_factors | fire_type |
|-----------|-----------|-----------|--------------|----------|----------|-----------|----------|---------|----------|-----------|--------------------|----------|----------|--------------|--------------|-----------|------------------|-----------|
| 47.09453  | -118.60299| 20190802  | 60           | 15       | 0.07     | 0.07      | 0.05     | 0.05    | 0.05     | 0.1       | 0                  | Natural  | DuffLow  | FALSE        | 24.883437    | 1.466458  | urbanski         | wildfire  |
| 47.09453  | -118.60299| 20190802  | 52           | 15       | 0.07     | 0.07      | 0.05     | 0.05    | 0.05     | 0.1       | 0                  | Natural  | DuffLow  | FALSE        | 24.883437    | 1.466458  | urbanski         | wildfire  |


```zsh
python do_bulk_fofem_runs
```
You will be prompted to provide a path to your csv file with input data and a path to the desired output file location. If a valid path is provided the script will run fofem for all cases specified and output the date time, fuelbed name, amount consumed flaming, amount consumed smoldering, pm25 emitted, pm10  emitted, co emitted, co2 emitted, ch4 emitted, nox emitted, so2 emitted, and maximum fire intensity for each case in a single csv file at the location specified. 

example output data:

| date_time           | fuelbed_name                               | consumed_flaming  | consumed_smoldering | pm25             | pm10             | co               | co2              | ch4              | nox              | so2              | fi               |
|---------------------|--------------------------------------------|-------------------|---------------------|------------------|------------------|------------------|------------------|------------------|------------------|------------------|------------------|
| 2019-08-06_00:00:00 | 042 Quaking aspen / Engelmann spruce forest | 0.24708520179372198 | 6.3300964198292355 | 220.63856302028375 | 260.21080454301654 | 1556.1503761050196 | 9211.381140285484 | 74.37718086372001 | 2.245784753363216 | 4.863165919282507 | 121.43429315933282 |
| 2019-08-08_00:00:00 | 056 Sagebrush shrubland                    | 0.6636771300448431 | 0.004484404932735425 | 15.54529477982063 | 18.35919671511211 | 90.62334128565024 | 1068.1974502170403 | 4.920629196690584 | 1.3273542600896862 | 0.7034977578475337 | 206.98946737481702 |

 