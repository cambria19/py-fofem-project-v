import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
from tkinter import filedialog
import py_fofem  

def run_fofem():
    try:
        coordinates = lCoordinates_entry.get()
        date = date_entry.get()
        fccs_fuelbed_name = fccs_fuelbed_name_var.get()
        timestep = int(timestep_entry.get()) if timestep_entry.get() else 15
        fmois1kh = fuel_moisture_1000h_entry.get(),
        fmois100h = fuel_moisture_100h_entry.get(),
        fmois10h = fuel_moisture_10h_entry.get(),
        fmois1h = fuel_moisture_1h_entry.get(),
        fmoislit = fuel_moisture_litter_entry.get(),
        fmoisduff = fuel_moisture_duff_entry.get()
        
        temperature = float(temperature_entry.get()) if temperature_entry.get() else 21
        wind_speed = float(wind_speed_entry.get()) if wind_speed_entry.get() else 0
        percent_crown_burned = float(percent_crown_burned_entry.get()) if percent_crown_burned_entry.get() else 50
        fuel_category = fuel_category_var.get()
        duff_type = duff_type_var.get()

        # Run the py_fofem main function
        all_consumption, season, region, tot_con_tpa = py_fofem.main(coordinates, date, fccs_fuelbed_name, timestep, fmois1kh,  fmois100h,  fmois10h,  fmois1h, fmoislit,  fmoisduff, temperature, wind_speed, percent_crown_burned, fuel_category, duff_type
        )

        # Save results to a CSV file
        output_file = filedialog.asksaveasfilename(defaultextension=".csv",
                                                   filetypes=[("CSV files", "*.csv")])
        if output_file:
            with open(output_file, 'w') as f:
                f.write(all_consumption)
            messagebox.showinfo("Success", "Results saved to {}".format(output_file))
    except Exception as e:
        messagebox.showerror("Error", str(e))

# Create the main window
root = tk.Tk()
root.title("FOFEM Python GUI")

# Create and place labels and entry widgets for each parameter
tk.Label(root, text="Coordinates:").grid(row=0, column=0, sticky='e')
lCoordinates_entry = tk.Entry(root)
lCoordinates_entry.grid(row=0, column=1)

tk.Label(root, text="Date (YYYY-MM-DD_HH:MM:SS):").grid(row=1, column=0, sticky='e')
date_entry = tk.Entry(root)
date_entry.grid(row=1, column=1)

tk.Label(root, text="FCCS Fuelbed Name:").grid(row=2, column=0, sticky='e')
fccs_fuelbed_name_var = tk.StringVar(value="000 Bare Ground")
fccs_fuelbed_name = ttk.Combobox(root, textvariable=fccs_fuelbed_name_var, values=["Natural", "Piles", "Slash"])
fccs_fuelbed_name.grid(row=2, column=1)

tk.Label(root, text="Timestep (seconds):").grid(row=3, column=0, sticky='e')
timestep_entry = tk.Entry(root)
timestep_entry.grid(row=3, column=1)

tk.Label(root, text="Fuel Moisture 1000h:").grid(row=4, column=0, sticky='e')
fuel_moisture_1000h_entry = tk.Entry(root)
fuel_moisture_1000h_entry.grid(row=4, column=1)

tk.Label(root, text="Fuel Moisture 100h:").grid(row=5, column=0, sticky='e')
fuel_moisture_100h_entry = tk.Entry(root)
fuel_moisture_100h_entry.grid(row=5, column=1)

tk.Label(root, text="Fuel Moisture 10h:").grid(row=6, column=0, sticky='e')
fuel_moisture_10h_entry = tk.Entry(root)
fuel_moisture_10h_entry.grid(row=6, column=1)

tk.Label(root, text="Fuel Moisture 1h:").grid(row=7, column=0, sticky='e')
fuel_moisture_1h_entry = tk.Entry(root)
fuel_moisture_1h_entry.grid(row=7, column=1)

tk.Label(root, text="Fuel Moisture Litter:").grid(row=8, column=0, sticky='e')
fuel_moisture_litter_entry = tk.Entry(root)
fuel_moisture_litter_entry.grid(row=8, column=1)

tk.Label(root, text="Fuel Moisture Duff:").grid(row=9, column=0, sticky='e')
fuel_moisture_duff_entry = tk.Entry(root)
fuel_moisture_duff_entry.grid(row=9, column=1)

tk.Label(root, text="Temperature (Celsius):").grid(row=10, column=0, sticky='e')
temperature_entry = tk.Entry(root)
temperature_entry.grid(row=10, column=1)

tk.Label(root, text="Wind Speed (m/s):").grid(row=11, column=0, sticky='e')
wind_speed_entry = tk.Entry(root)
wind_speed_entry.grid(row=11, column=1)

tk.Label(root, text="Percent Crown Burned:").grid(row=12, column=0, sticky='e')
percent_crown_burned_entry = tk.Entry(root)
percent_crown_burned_entry.grid(row=12, column=1)

tk.Label(root, text="Fuel Category:").grid(row=13, column=0, sticky='e')
fuel_category_var = tk.StringVar(value="Natural")
fuel_category_menu = ttk.Combobox(root, textvariable=fuel_category_var, values=["Natural", "Piles", "Slash"])
fuel_category_menu.grid(row=13, column=1)

tk.Label(root, text="Duff Type:").grid(row=14, column=0, sticky='e')
duff_type_var = tk.StringVar(value="DuffLow")
duff_type_menu = ttk.Combobox(root, textvariable=duff_type_var, values=["DuffHigh", "DuffLow", "PeatHigh", "PeatLow"])
duff_type_menu.grid(row=14, column=1)

# Create and place the run button
run_button = tk.Button(root, text="Run", command=run_fofem)
run_button.grid(row=15, column=0, columnspan=2)

# Start the Tkinter event loop
root.mainloop()
