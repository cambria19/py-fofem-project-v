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
