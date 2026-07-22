# **First Order Fire Effects Model (FOFEM) Overview**
FOFEM was developed by the United States Forest Service (USFS) and is used to assess fuel consumption, fire behavior, smoke and soil heating, and smoke emissions. FOFEM does not assume that 100% of the fuel is consumed during combustion and uniquely distinguishes between the flaming and smoldering stages of burning: the flaming stage of fire is associated with the high-intensity (>15 kW m-2) active head of a fire, while smoldering represents longer-duration residual burning at a lower intensity (<15 kW m-2).

## Inputs to FOFEM include:
- Temperature
- Wind Speed
- Fuel Moisture (1hr-1000hr)
  - Note: Dead fuels are classified by their diameter and the time it takes for them to gain or lose moisture
- Wildfire Location (lat/lon)
- Vegetation/fuel types

## Outputs include:
- Heat fluxes (kW m-2)
- Emissions of key species (e.g. PM2.5, PM10, CO2)
- Fuel Consumption (tons/acre)
  
## Installation Instructions
```
git clone -b v0.2.0-release https://github.com/cambria19/py-fofem-project-v.git
cd py-fofem-project-v
pip install .
```
## FOFEM Inputs & Outputs

Table 1. Description of FOFEM inputs

| **Field**              | **Default**                | **Units**       | **Range** | **Description**                                                                                                      |
|------------------------|----------------------------|-----------------|-----------|----------------------------------------------------------------------------------------------------------------------|
| lat                    | 37.4422246                 | decimal degrees | —         | Latitude of the fire, used to determine region.                                                                     |
| lon                    | -120.8096457               | decimal degrees | —         | Longitude of the fire, used to determine region.                                                                    |
| date_time              | —                          | —               | —         | Formatted as `"YYY-MM-DD_HH:MM:SS"`, used to determine season.                                                      |
| fuelbed_name           | —                          | —               | —         | Name from `src/py_fofem/data/fof_fccs.csv` under the `Num_Name` column.                                             |
| timestep               | 15                         | seconds         | —         | Simulation timestep.                                                                                                |
| fmois1kh               | 0.15                       | —               | 0–3       | Fuel moisture of 1000-hour dead woody fuels.                                                                        |
| fmois100h              | 0.12                       | —               | 0–3       | Fuel moisture of 100-hour dead woody fuels.                                                                         |
| fmois10h               | 0.10                       | —               | 0–2.98    | Fuel moisture of 10-hour dead woody fuels.                                                                          |
| fmois1h                | 0.10                       | —               | 0–1       | Fuel moisture of 1-hour dead woody fuels.                                                                           |
| fmoislit               | 0.10                       | —               | 0–1       | Fuel moisture of litter.                                                                                            |
| fmoisduff              | 0.40                       | —               | 0–1.96    | Fuel moisture of duff.                                                                                              |
| percent_crown_burn     | 0                          | -               | 0–100     | percentage of crown effected by fire.                                                                               |
| fuelcat                | Natural                    | —               | —         | One of: *Natural*, *Piles*, or *Slash*.                                                                             |
| dufftype               | DuffLow                    | —               | —         | One of: `"DuffHigh"`, `"DuffLow"`, `"PeatHigh"`, or `"PeatLow"`.                                                    |
| met_dat_path           | false                      | —               | —         | Path to CSV file with meteorological data, or `"false"` to use static inputs.                                       |
| ambient_temp           | 21                         | °C              | —         | Ambient temperature, used only if `met_dat_path` is `"false"`.                                                      |
| windspeed              | 0                          | m/s             | —         | Wind speed at top of fuelbed, used only if `met_dat_path` is `"false"`.                                             |
| fire_type              | wildfire                   | —               | —         | `"wildfire"` or `"prescribed"`; relevant only if using Urbanski emission factors.                                   |
| emission_factors       | default                    | —               | —         | `"default"` (FOFEM) or `"urbanski"` (Urbanski 2014).                                                                |


Table 2. Description of FOFEM outputs

| **Field**             | **Units**      | **Description**                                           |
|-----------------------|----------------|-----------------------------------------------------------|
| consumed_flaming      | kg m-2         | Fuel consumed during the flaming combustion.              |
| consumed_smoldering   | kg m-2         | Fuel consumed during the smoldering combustion.           |
| fi                    | kW m-2          | Total fire intensity.                                     |
| crown_fi              | kW m-2          | Fire intensity from crown fuel consumption.               |
| pm25_fla              | g m-2          | Emissions of particulate matter <2.5 μm. in flaming       | 
| pm10_fla              | g m-2          | Emissions of particulate matter <10 μm. in flaming        |
| co_fla                | g m-2          | Emissions of carbon monoxide (CO) in flaming              |   
| co2_fla               | g m-2          | Emissions of carbon dioxide (CO₂) in flaming              |       
| ch4_fla               | g m-2          | Emissions of methane (CH₄) in flaming                     |            
| nox_fla               | g m-2          | Emissions of nitrogen oxides (NOₓ) in flaming             |    
| so2_fla               | g m-2          | Emissions of sulfur dioxide (SO₂) in flaming              |    
| pm25_smo              | g m-2          | Emissions of particulate matter <2.5 μm. in smoldering    | 
| pm10_smo              | g m-2          | Emissions of particulate matter <10 μm. in smoldering     |
| co_smo                | g m-2          | Emissions of carbon monoxide (CO) in smoldering           |     
| co2_smo               | g m-2          | Emissions of carbon dioxide (CO₂) in smoldering           |     
| ch4_smo               | g m-2          | Emissions of methane (CH₄) in smoldering                  |         
| nox_smo               | g m-2          | Emissions of nitrogen oxides (NOₓ) in smoldering          |     
| so2_smo               | g m-2          | Emissions of sulfur dioxide (SO₂) in smoldering           |   


### File Descriptions**
### Core FOFEM model:
- **`run_fofem.py`** – Entry point for running FOFEM; contains methods for initializing the run and calling the main program body.  
- **`datatypes.py`** – Defines data structures used in `py_fofem` and related class methods; also defines global program variables.  
- **`duff.py`** – Contains the main logic for modeling duff consumption.  
- **`herb_shrub_foliage.py`** – Methods for calculating the percent of herbaceous, shrub, and canopy fuel consumed.  
- **`burnup.py`** – Core **BURNUP** implementation; contains the main time loop and consumption rate calculations for most fuel strata.  
- **`sfi.py`** – Calculates fire intensity and consumption rate for herbaceous and shrub fuels (related to **BURNUP**).  
- **`use_known_fuelbeds.py`** – Provides functionality to use user-provided canopy and understory fuel loads instead of FCCS fuelbeds.  
- **`utils.py`** – Utility functions used across the program.  
- **`es_calc.py`** – Formats and totals raw fuel consumption data, calculates smoldering consumption, and applies emission factors.

### Complementary scripts:
- **`custom_fofem_runs.py`** - Creates individual FOFEM runs for single or few row entries. Good for quick FOFEM simulations, doesn't require formatting a CSV.
- **`mp_new_bulk_fofem_runs.py`** - Initializes FOFEM runs for large input CSV files. I.E. Bulk mode, runs in parellel.

  
