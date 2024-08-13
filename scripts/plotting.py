import pandas as pd
import matplotlib.pyplot as plt
from py_fofem import utils

# Read the CSV data into a pandas DataFrame
con_df = pd.read_csv('out_files/con_out.csv')
emi_df = pd.read_csv('out_files/emi_out.csv')
print(emi_df.head())

inital_load = 91.43
flaming_fraction = 1 - con_df["smoldering_fraction"]
con_df["total_dw"] = con_df["1hr_consumed"] + con_df["10hr_consumed"] + con_df["100hr_consumed"] + con_df["1khr_consumed"] + con_df["litter_consumed"]
con_df["smo_con"] = (con_df["total_dw"] * con_df["smoldering_fraction"]) + con_df["duff_consumed"]
con_df["fla_con"] = (con_df["total_dw"] * flaming_fraction) + con_df["herb_shrub_canopy_consumed"]
con_df["amount_rm"] = inital_load - con_df["smo_con"] - con_df["fla_con"]
con_df["time"] = con_df["time"] / 3600

# Plot the time series
plt.figure(figsize=(10, 6))
plt.plot(con_df["time"], utils.kgsq_to_tpa(con_df["smo_con"]), label="Amount Consumed in Smoldering")
plt.plot(con_df["time"], utils.kgsq_to_tpa(con_df["fla_con"]), label="Amount Consumed in Flaming")
plt.xlabel("Time (Hours)")
plt.ylabel("Amount (tons per acre)")
plt.title("Time Series of Consumption")
plt.legend()
plt.grid(True)
plt.show()


# Plot the time series
plt.figure(figsize=(10, 6))
plt.plot(emi_df["time"]/3600, 0.00446089561*(emi_df["co_flaming"]), label = "CO emmited from flaming combustion")
plt.plot(emi_df["time"]/3600, 0.00446089561*(emi_df["co2_flaming"]), label = "CO2 emmited from flaming combustion")
plt.plot(emi_df["time"]/3600, 0.00446089561*(emi_df["co_smoldering"]), label = "CO emmited from smoldering combustion")
plt.plot(emi_df["time"]/3600, 0.00446089561*(emi_df["co2_smoldering"]), label = "CO2 emmited from smoldering combustion")

plt.xlabel("Time (Hours)")
plt.ylabel("Emissions (tons per acre)")
plt.title("Time Series of Primary Emissions")
plt.legend()
plt.grid(True)
plt.show()

# Plot the time series
plt.figure(figsize=(10, 6))
plt.plot(emi_df["time"]/3600, 0.00446089561*(emi_df["pm25_flaming"]), label = "PM2.5 emmited from flaming combustion")
plt.plot(emi_df["time"]/3600, 0.00446089561*(emi_df["ch4_flaming"]), label = "CH4 emmited from flaming combustion")
plt.plot(emi_df["time"]/3600, 0.00446089561*(emi_df["pm10_flaming"]), label = "PM10 emmited from flaming combustion")
plt.plot(emi_df["time"]/3600, 0.00446089561*(emi_df["nox_flaming"]), label = "NOx emmited from flaming combustion")
plt.plot(emi_df["time"]/3600, 0.00446089561*(emi_df["pm25_smoldering"]), label = "PM2.5 emmited from smoldering combustion")
plt.plot(emi_df["time"]/3600, 0.00446089561*(emi_df["ch4_smoldering"]), label = "CH4 emmited from smoldering combustion")
plt.plot(emi_df["time"]/3600, 0.00446089561*(emi_df["pm10_smoldering"]), label = "PM10 emmited from smoldering combustion")
plt.plot(emi_df["time"]/3600, 0.00446089561*(emi_df["nox_smoldering"]), label = "NOx emmited from smoldering combustion")
plt.xlabel("Time (Hours)")
plt.ylabel("Emissions (tons per acre)")
plt.title("Time Series of Lesser Emissions")
plt.legend()
plt.grid(True)
plt.show()

emi_df['time'] = pd.to_datetime(emi_df['time'], unit='s')
# Set 'time' as the index
emi_df.set_index('time', inplace=True)
# Resample by hour and sum the emissions
emi_df_hourly = emi_df.resample('H').sum()


plt.figure(figsize=(12, 8))

for column in emi_df_hourly.columns:
    plt.plot(emi_df_hourly.index, emi_df_hourly[column], marker='o', label=column)

plt.title('Emissions Per Hour')
plt.xlabel('Time')
plt.ylabel('Emissions')
plt.legend()
plt.grid(True)
plt.show()


