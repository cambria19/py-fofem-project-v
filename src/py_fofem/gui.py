import tkinter as tk
from tkinter import Spinbox, messagebox, ttk, Text, END
from tkcalendar import DateEntry
import numpy as np 
from datetime import datetime
from py_fofem import utils
import logging
import csv
from py_fofem.run_fofem import main
import os
import json
from PIL import Image, ImageTk
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
project_root = Path(__file__).resolve().parents[2]

######### Script to generate GUI #############

fccs_data_path =  os.path.join(os.path.dirname(__file__), "data", "fof_fccs.csv")
    
with open(fccs_data_path, newline="") as fccs_csv:
    fuelload_reader = csv.reader(fccs_csv, delimiter=",")
    next(fuelload_reader)  # skip header row
    
    fccs_fuelbeds_list = []
    for row in fuelload_reader: #create list of all fccs fuelbed names
        fccs_fuelbeds_list.append(row[4])
        
# Configure the logger to write to the Text widget
class TextHandler(logging.Handler):    
    def __init__(self, text_widget):
        logging.Handler.__init__(self)
        self.text_widget = text_widget
    def emit(self, record):
        self.text_widget.config(state='normal')  # Enable editing
        self.text_widget.insert(tk.END, self.format(record) + '\n')
        self.text_widget.config(state='disabled')  # Disable editing
        self.text_widget.see(tk.END)  # Scroll to the end
        

def update_config_from_gui(lat_entry, lon_entry, date_entry, hour_entry, minute_entry, fccs_fuelbed_name_var, timestep_entry, fuel_moisture_1000h_entry, fuel_moisture_100h_entry, fuel_moisture_10h_entry, fuel_moisture_1h_entry, fuel_moisture_litter_entry, fuel_moisture_duff_entry, temperature_entry, wind_speed_entry, percent_crown_burned_entry, fuel_category_var, duff_type_var, emission_factors_var, fire_type_var):
    # Update the JSON configuration with the values from the GUI
    config_path = os.path.join(os.path.dirname(__file__), '../..', 'config', 'model_inputs.json')
    config = utils.load_config()
    simulation = config['simulation']
    simulation["lat"] = float(lat_entry.get()) if lat_entry.get() else 37.4422246
    simulation["lon"] = float(lon_entry.get()) if lon_entry.get() else -120.8096457
    date = date_entry.get_date()
    hour = hour_entry.get()
    minute = minute_entry.get()
    simulation["date_time"] = datetime.strftime(date, '%Y-%m-%d') + '_' + hour + ':' + minute  + ":00"  
    simulation["fuelbed_name"] = fccs_fuelbed_name_var.get() 
    simulation['timestep'] = int(timestep_entry.get()) if timestep_entry.get() else 15
    simulation['fmois1kh'] = float(fuel_moisture_1000h_entry.get()) if fuel_moisture_1000h_entry.get() else 0.15
    simulation['fmois100h'] = float(fuel_moisture_100h_entry.get()) if fuel_moisture_100h_entry.get() else 0.12
    simulation['fmois10h'] = float(fuel_moisture_10h_entry.get()) if fuel_moisture_10h_entry.get() else 0.1
    simulation['fmois1h'] = float(fuel_moisture_1h_entry.get()) if fuel_moisture_1h_entry.get() else 0.1
    simulation['fmoislit'] = float(fuel_moisture_litter_entry.get()) if fuel_moisture_litter_entry.get() else 0.1
    simulation['fmoisduff'] = float(fuel_moisture_duff_entry.get()) if fuel_moisture_duff_entry.get() else 0.4
    simulation['percent_crown_burn'] = float(percent_crown_burned_entry.get()) if percent_crown_burned_entry.get() else 0
    simulation['fuelcat'] = fuel_category_var.get()
    simulation['dufftype'] = duff_type_var.get()
    simulation['met_dat_path'] = "false"
    simulation['emission_factors'] = emission_factors_var.get() 
    simulation['fire_type'] = fire_type_var.get() 
    simulation['ambient_temp'] = float(temperature_entry.get()) if temperature_entry.get() else 21
    simulation['windspeed'] = float(wind_speed_entry.get()) if wind_speed_entry.get() else 0

    # Save the updated configuration back to the file
    with open(config_path, 'w') as file:
        json.dump(config, file, indent=4)
    utils.save_config(config)
        
    return config, simulation
            
def run_fofem_gui(lat_entry, lon_entry, date_entry, hour_entry, minute_entry, fccs_fuelbed_name_var, timestep_entry, fuel_moisture_1000h_entry, fuel_moisture_100h_entry, fuel_moisture_10h_entry, fuel_moisture_1h_entry, fuel_moisture_litter_entry, fuel_moisture_duff_entry, temperature_entry, wind_speed_entry, percent_crown_burned_entry, fuel_category_var, duff_type_var, emission_factors_var, fire_type_var):
    
    try:
        # Update the JSON configuration from the GUI
        config, simulation = update_config_from_gui(lat_entry, lon_entry, date_entry, hour_entry, minute_entry, fccs_fuelbed_name_var, timestep_entry, fuel_moisture_1000h_entry, fuel_moisture_100h_entry, fuel_moisture_10h_entry, fuel_moisture_1h_entry, fuel_moisture_litter_entry, fuel_moisture_duff_entry, temperature_entry, wind_speed_entry, percent_crown_burned_entry, fuel_category_var, duff_type_var, emission_factors_var, fire_type_var)
        ambient_temp = simulation.get('ambient_temp')
        windspeed = simulation.get('windspeed')
        metdat_array = utils.generate_met_data_array(windspeed, ambient_temp)
        
        print("Running main function")
        all_consumption, all_emissions, season, region, sim_length_seconds = main(
                simulation['lat'], simulation['lon'], simulation['date_time'], simulation['fuelbed_name'], simulation['timestep'],
                simulation['fmois1kh'], simulation['fmois100h'], simulation['fmois10h'], simulation['fmois1h'], simulation['fmoislit'],
                simulation['fmoisduff'], simulation['percent_crown_burn'], simulation['fuelcat'], simulation['dufftype'], metdat_array, simulation['emission_factors'], simulation["fire_type"], False
            )

        # Write the data to the CSV file
        print("Saving Results to CSV")
        project_root = Path(__file__).resolve().parents[2]
        con_out_filepath = os.path.join(project_root, 'out_files', 'con_out.csv')
        emi_out_filepath = os.path.join(project_root, 'out_files', 'emi_out.csv')
        con_headers = ["time", "duff_consumed", "herb_shrub_canopy_consumed", "litter_consumed", "1hr_consumed", "10hr_consumed", "100hr_consumed", "1khr_consumed", "frac_lit_smoldering", "frac_1hr_smoldering", "frac_10smo", "frac_100hr_smoldering", "frac_1khr_smoldering", "consumed_flaming", "flaming_duration", "consumed_smoldering", "smoldering_duration", "smoldering_fraction"]
        with open(con_out_filepath, 'w') as f:
            writer = csv.writer(f)
            writer.writerow(con_headers)  # Write headers
            writer.writerows(all_consumption)
        emi_headers = ["time", "pm25_fla", "ch4_fla", "co_fla", "co2_fla", "pm10_fla", "nox_fla", "so2_fla", "pm25_smo", "ch4_smo", "co_smo", "co2_smo", "pm10_smo", "nox_smo", "so2_smo", "fire_intensity", "duff_fire_intensity", "crown_fire_intensity"]
        with open(emi_out_filepath, 'w') as f:
            writer = csv.writer(f)
            writer.writerow(emi_headers)  # Write headers
            writer.writerows(all_emissions)
                
            messagebox.showinfo("Success", "Results saved to {}".format("out_files/emi_out.csv and out_files/con_out.csv"))
    except Exception as e:
        messagebox.showerror("Error", str(e))
        
def gui_plot_con():
    con_out_filepath = os.path.join(project_root, 'out_files', 'con_out.csv')
    con_df = pd.read_csv(con_out_filepath)
    con_df = con_df[con_df['time'] != 0]
    con_df['time_hour'] = con_df['time']/3600
    # Plot the time series
    plt.figure(figsize=(10, 6))
    plt.plot(con_df["time_hour"], con_df["consumed_smoldering"], label="Amount Consumed in Smoldering")
    plt.plot(con_df["time_hour"], con_df["consumed_flaming"], label="Amount Consumed in Flaming")
    plt.plot(con_df["time_hour"], con_df["duff_consumed"], label="Amount Duff Consumed")
    plt.xlabel("Time (Hours)")
    plt.ylabel("Amount (Kg/m^2)")
    plt.title("Time Series of Consumption")
    plt.legend()
    plt.grid(True)
    plt.show()
    
def gui_plot_emi():
    emi_out_filepath = os.path.join(project_root, 'out_files', 'emi_out.csv')
    emi_df = pd.read_csv(emi_out_filepath)
    emi_df = emi_df[emi_df['time'] != 0]
    emi_df['time_hour'] = emi_df['time']/3600
    # Plot the time series
    plt.figure(figsize=(10, 6))
    plt.plot(emi_df["time_hour"], emi_df["pm25_fla"] + emi_df["pm25_smo"], label="PM2.5")
    plt.plot(emi_df["time_hour"], emi_df["ch4_fla"] + emi_df["ch4_smo"], label= "CH4")
    plt.plot(emi_df["time_hour"], emi_df["co_fla"] + emi_df["co_smo"], label="CO")
    plt.plot(emi_df["time_hour"], emi_df["co2_fla"] + emi_df["co2_smo"], label="CO2")
    plt.plot(emi_df["time_hour"], emi_df["pm10_fla"] + emi_df["pm10_smo"], label="PM10")
    plt.plot(emi_df["time_hour"], emi_df["nox_fla"] + emi_df["nox_smo"], label="NOx")
    plt.plot(emi_df["time_hour"], emi_df["so2_fla"] + emi_df["so2_smo"], label="SO2")
    plt.xlabel("Time (Hours)")
    plt.ylabel("Amount (g/m^2)")
    plt.title("Time Series of Emissions")
    plt.legend()
    plt.grid(True)
    plt.show()
    
def gui_plot_heatlux():
    emi_out_filepath = os.path.join(project_root, 'out_files', 'emi_out.csv')
    emi_df = pd.read_csv(emi_out_filepath)
    emi_df = emi_df[emi_df['time'] != 0]
    emi_df['time_hour'] = emi_df['time']/3600
    # Plot the time series
    plt.figure(figsize=(10, 6))
    plt.plot(emi_df["time_hour"], emi_df["fire_intensity"] + emi_df["duff_fire_intensity"] + emi_df["crown_fire_intensity"])
    plt.xlabel("Time (Hours)")
    plt.ylabel("Fire Intensity (KW/m^2)")
    plt.title("Time Series of Fire Intensity")
    plt.grid(True)
    plt.show()
        
def execute_on_run(lat_entry, lon_entry, date_entry, hour_entry, minute_entry, fccs_fuelbed_name_var, timestep_entry, fuel_moisture_1000h_entry, fuel_moisture_100h_entry, fuel_moisture_10h_entry, fuel_moisture_1h_entry, fuel_moisture_litter_entry, fuel_moisture_duff_entry, temperature_entry, wind_speed_entry, percent_crown_burned_entry, fuel_category_var, duff_type_var, emission_factors_var, fire_type_var):
    #functions that run when you press "run" in the GUI
    run_fofem_gui(lat_entry, lon_entry, date_entry, hour_entry, minute_entry, fccs_fuelbed_name_var, timestep_entry, fuel_moisture_1000h_entry, fuel_moisture_100h_entry, fuel_moisture_10h_entry, fuel_moisture_1h_entry, fuel_moisture_litter_entry, fuel_moisture_duff_entry, temperature_entry, wind_speed_entry, percent_crown_burned_entry, fuel_category_var, duff_type_var, emission_factors_var, fire_type_var)
    gui_plot_con()
    gui_plot_emi()
    gui_plot_heatlux()
        
def make_fofem_gui():
    # Create the main window
    root = tk.Tk()
    root.title("FOFEM Python GUI")
    root.geometry("700x1000")  # Width x Height

    #Configure the grid to expand with the window
    for i in range(6):
        root.columnconfigure(i, weight=1)
    for i in range(8):
        root.rowconfigure(i, weight=1)

    # Create a Text widget for the logging output
    log_output = Text(root)
    log_output.grid(row=21, column=0, columnspan=6, sticky='nsew')
    
    # Load and resize the logos
    wirc_logo_path = os.path.join(project_root, 'wirc_logo.png')
    sjsu_logo_path = os.path.join(project_root, 'sjsu_logo.png')

    wirc_logo_img = Image.open(wirc_logo_path).resize((300, 120), Image.LANCZOS)
    sjsu_logo_img = Image.open(sjsu_logo_path).resize((300, 120), Image.LANCZOS)

    wirc_logo_tk = ImageTk.PhotoImage(wirc_logo_img)
    sjsu_logo_tk = ImageTk.PhotoImage(sjsu_logo_img)

    # Create a frame for the logos
    logo_frame = tk.Frame(root)
    logo_frame.grid(row=0, column=0, columnspan=6, pady=10)

    # Add the logos to the frame
    wirc_logo_label = tk.Label(logo_frame, image=wirc_logo_tk)
    wirc_logo_label.grid(row=0, column=0, padx=5)

    sjsu_logo_label = tk.Label(logo_frame, image=sjsu_logo_tk)
    sjsu_logo_label.grid(row=0, column=1, padx=5)

    # Create and place labels and entry widgets for each parameter
    tk.Label(root, text="lat (decimal degrees)").grid(row=2, column=0, sticky='e')
    lat_entry = tk.Entry(root)
    lat_entry.insert(0, "37.4422246")
    lat_entry.grid(row=2, column=1, sticky='nsew')

    tk.Label(root, text="lon (decimal degrees)").grid(row=3, column=0, sticky='e')
    lon_entry = tk.Entry(root)
    lon_entry.insert(0, "-120.8096457")
    lon_entry.grid(row=3, column=1, sticky='nsew')

    tk.Label(root, text="Date and Time:").grid(row=4, column=0, sticky='e')
    date_entry = DateEntry(root, format='y-mm-dd', date_pattern='y-mm-dd')
    date_entry.grid(row=4, column=1, sticky='nsew')

    tk.Label(root, text= "Hour:").grid(row=4, column=2, sticky='e')
    hour_entry = Spinbox(root, from_=0, to=23, format="%02.0f", width=2)
    hour_entry.grid(row=4, column=3, sticky='nsew')

    tk.Label(root, text="Minute:").grid(row=4, column=4, sticky='e')
    minute_entry = Spinbox(root, from_=0, to=59, format="%02.0f", width=2)
    minute_entry.grid(row=4, column=5, sticky='nsew')

    tk.Label(root, text="FCCS Fuelbed Name:").grid(row=5, column=0, sticky='e')
    fccs_fuelbed_name_var = tk.StringVar(value="000 Bare Ground")
    fccs_fuelbed_name = ttk.Combobox(root, textvariable=fccs_fuelbed_name_var, values=fccs_fuelbeds_list)
    fccs_fuelbed_name.grid(row=5, column=1, sticky='nsew')

    tk.Label(root, text="Timestep (seconds):").grid(row=6, column=0, sticky='e')
    timestep_entry = tk.Entry(root)
    timestep_entry.insert(0, "15")
    timestep_entry.grid(row=6, column=1, sticky='nsew')

    tk.Label(root, text="Fuel Moisture 1000h (range 0.01 - 3):").grid(row=7, column=0, sticky='e')
    fuel_moisture_1000h_entry = tk.Entry(root)
    fuel_moisture_1000h_entry.insert(0, "0.15")
    fuel_moisture_1000h_entry.grid(row=7, column=1, sticky='nsew')

    tk.Label(root, text="Fuel Moisture 100h (range 0.01 - 3:").grid(row=8, column=0, sticky='e')
    fuel_moisture_100h_entry = tk.Entry(root)
    fuel_moisture_100h_entry.insert(0, "0.12")
    fuel_moisture_100h_entry.grid(row=8, column=1, sticky='nsew')

    tk.Label(root, text="Fuel Moisture 10h (range 0.01 - 2.98):").grid(row=9, column=0, sticky='e')
    fuel_moisture_10h_entry = tk.Entry(root)
    fuel_moisture_10h_entry.insert(0, "0.1")
    fuel_moisture_10h_entry.grid(row=9, column=1, sticky='nsew')

    tk.Label(root, text="Fuel Moisture 1h (range 0.01 - 1):").grid(row=10, column=0, sticky='e')
    fuel_moisture_1h_entry = tk.Entry(root)
    fuel_moisture_1h_entry.insert(0, "0.1")
    fuel_moisture_1h_entry.grid(row=10, column=1, sticky='nsew')

    tk.Label(root, text="Fuel Moisture Litter (range 0.01 - 1):").grid(row=11, column=0, sticky='e')
    fuel_moisture_litter_entry = tk.Entry(root)
    fuel_moisture_litter_entry.insert(0, "0.1")
    fuel_moisture_litter_entry.grid(row=11, column=1, sticky='nsew')

    tk.Label(root, text="Fuel Moisture Duff (range 0.01 - 1.96):").grid(row=12, column=0, sticky='e')
    fuel_moisture_duff_entry = tk.Entry(root)
    fuel_moisture_duff_entry.insert(0, "0.4")
    fuel_moisture_duff_entry.grid(row=12, column=1, sticky='nsew')

    tk.Label(root, text="Temperature (Celsius):").grid(row=13, column=0, sticky='e')
    temperature_entry = tk.Entry(root)
    temperature_entry.insert(0, "21")
    temperature_entry.grid(row=13, column=1, sticky='nsew')

    tk.Label(root, text="Wind Speed (m/s):").grid(row=14, column=0, sticky='e')
    wind_speed_entry = tk.Entry(root)
    wind_speed_entry.insert(0, "0")
    wind_speed_entry.grid(row=14, column=1, sticky='nsew')

    tk.Label(root, text="Percent Crown Burned (0-100):").grid(row=15, column=0, sticky='e')
    percent_crown_burned_entry = tk.Entry(root)
    percent_crown_burned_entry.insert(0, "50")
    percent_crown_burned_entry.grid(row=15, column=1, sticky='nsew')

    tk.Label(root, text="Fuel Category:").grid(row=16, column=0, sticky='e')
    fuel_category_var = tk.StringVar(value="Natural")
    fuel_category_menu = ttk.Combobox(root, textvariable=fuel_category_var, values=["Natural", "Piles", "Slash"])
    fuel_category_menu.grid(row=16, column=1, sticky='nsew')

    tk.Label(root, text="Duff Type:").grid(row=17, column=0, sticky='e')
    duff_type_var = tk.StringVar(value="DuffLow")
    duff_type_menu = ttk.Combobox(root, textvariable=duff_type_var, values=["DuffHigh", "DuffLow", "PeatHigh", "PeatLow"])
    duff_type_menu.grid(row=17, column=1, sticky='nsew')
    
    tk.Label(root, text="Emission Factors:").grid(row=18, column=0, sticky='e')
    emission_factors_var = tk.StringVar(value="default")
    emission_factors_menu = ttk.Combobox(root, textvariable=emission_factors_var, values=["default", "urbanski"])
    emission_factors_menu.grid(row=18, column=1, sticky='nsew')
    
    tk.Label(root, text="Fire Type:").grid(row=19, column=0, sticky='e')
    fire_type_var = tk.StringVar(value="wildfire")
    fire_type_menu = ttk.Combobox(root, textvariable=fire_type_var, values=["wildfire", "prescribed"])
    fire_type_menu.grid(row=19, column=1, sticky='nsew')

    # Create and place the run button
    run_button = tk.Button(root, text="Run", command = lambda: execute_on_run(lat_entry, lon_entry, date_entry, hour_entry, minute_entry, fccs_fuelbed_name_var, timestep_entry, fuel_moisture_1000h_entry, fuel_moisture_100h_entry, fuel_moisture_10h_entry, fuel_moisture_1h_entry, fuel_moisture_litter_entry, fuel_moisture_duff_entry, temperature_entry, wind_speed_entry, percent_crown_burned_entry, fuel_category_var, duff_type_var, emission_factors_var, fire_type_var))
    run_button.grid(row=20, column=0, columnspan=2)
    
    text_handler = TextHandler(log_output)
    text_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
    logging.getLogger().addHandler(text_handler)
    logging.getLogger().setLevel(logging.INFO)

    # Start the Tkinter event loop
    root.mainloop()
    
    
