import argparse
from py_fofem.run_fofem import main
from py_fofem.gui import make_fofem_gui
import numpy as np
import json
import os

config_path = os.path.join(os.path.dirname(__file__), 'model_inputs.json')
# Load the JSON configuration file
with open(config_path, 'r') as file:
    config = json.load(file)
    
def update_config_from_args(args):
    # Update the JSON configuration with the values from the command line arguments
    if args.lat is not None:
        config['lat'] = args.lat
    if args.lon is not None:
        config['lon'] = args.lon
    if args.date_time is not None:
        config['date_time'] = args.date_time
    if args.fuelbed_name is not None:
        config['fuelbed_name'] = args.fuelbed_name
    if args.timestep is not None:
        config['timestep'] = args.timestep
    if args.fmois1kh is not None:
        config['fmois1kh'] = args.fmois1kh
    if args.fmois100h is not None:
        config['fmois100h'] = args.fmois100h
    if args.fmois10h is not None:
        config['fmois10h'] = args.fmois10h
    if args.fmois1h is not None:
        config['fmois1h'] = args.fmois1h
    if args.fmoislit is not None:
        config['fmoislit'] = args.fmoislit
    if args.fmoisduff is not None:
        config['fmoisduff'] = args.fmoisduff
    if args.ambient_temp is not None:
        config['ambient_temp'] = args.ambient_temp
    if args.windspeed is not None:
        config['windspeed'] = args.windspeed
    if args.percent_crown_burn is not None:
        config['percent_crown_burn'] = args.percent_crown_burn
    if args.fuelcat is not None:
        config['fuelcat'] = args.fuelcat
    if args.dufftype is not None:
        config['dufftype'] = args.dufftype
        
def update_config_from_gui(args):
    # Update the JSON configuration with the values from the GUI
    config['lat'] = args.lat
    config['lon'] = args.lon
    config['date_time'] = args.date_time
    config['fuelbed_name'] = args.fuelbed_name
    config['timestep'] = args.timestep
    config['fmois1kh'] = args.fmois1kh
    config['fmois100h'] = args.fmois100h
    config['fmois10h'] = args.fmois10h
    config['fmois1h'] = args.fmois1h
    config['fmoislit'] = args.fmoislit
    config['fmoisduff'] = args.fmoisduff
    config['ambient_temp'] = args.ambient_temp
    config['windspeed'] = args.windspeed
    config['percent_crown_burn'] = args.percent_crown_burn
    config['fuelcat'] = args.fuelcat
    config['dufftype'] = args.dufftype

    # Save the updated configuration back to the file
    with open(config_path, 'w') as file:
        json.dump(config, file, indent=4)

    # Save the updated configuration back to the file
    with open(config_path, 'w') as file:
        json.dump(config, file, indent=4)
    
def cli_run():
    # Create the parser
    parser = argparse.ArgumentParser(description='Run FOFEM.')

    # Add arguments
    parser.add_argument('--gui', action='store_true',
                        help='Run the GUI version of FOFEM.')
    parser.add_argument('--lat', type=float, help='Latitude.')
    parser.add_argument('--lon', type=float, help='Longitude.')
    parser.add_argument('--date_time', type=str, help='Date and time.')
    parser.add_argument('--fuelbed_name', type=str, help='Fuelbed name.')
    parser.add_argument('--timestep', type=int, help='Timestep.')
    parser.add_argument('--fmois1kh', type=float, help='Fmois1kh.')
    parser.add_argument('--fmois100h', type=float, help='Fmois100h.')
    parser.add_argument('--fmois10h', type=float, help='Fmois10h.')
    parser.add_argument('--fmois1h', type=float, help='Fmois1h.')
    parser.add_argument('--fmoislit', type=float, help='Fmoislit.')
    parser.add_argument('--fmoisduff', type=float, help='Fmoisduff.')
    parser.add_argument('--ambient_temp', type=float, help='Ambient temperature.')
    parser.add_argument('--windspeed', type=float, help='Wind speed.')
    parser.add_argument('--percent_crown_burn', type=float, help='Percent crown burn.')
    parser.add_argument('--fuelcat', type=str, help='Fuel category.')
    parser.add_argument('--dufftype', type=str, help='Duff type.')
    parser.add_argument('--output', type=str, help='Output CSV file.')

    # Parse the arguments
    args = parser.parse_args()

    # Run the appropriate function
    if args.gui:
        make_fofem_gui()
        update_config_from_gui(args)
    else:
        update_config_from_args(args)
        all_consumption, all_emissions, season, region = main(
            config['lat'], config['lon'], config['date_time'], config['fuelbed_name'], config['timestep'],
            config['fmois1kh'], config['fmois100h'], config['fmois10h'], config['fmois1h'], config['fmoislit'],
            config['fmoisduff'], config['percent_crown_burn'], config['fuelcat'], config['dufftype']
        )
        
        # Ask the user if they want to save the data
        save_data = input("Do you want to save the data? (y/n): ")
        if save_data.lower() == 'y':
            # Ask the user for the output file path
            output_file = input("Enter the path for the output CSV file, ex: /Downloads/fofem_out.csv ")

            # Write the data to the CSV file
            with open(output_file, 'w') as f:
                f.write(np.array2string(all_consumption, max_line_width=100000, formatter={'float_kind':lambda x: f'{x:E}'})[1:-1])
            print(f"Data successfully saved to {output_file}")
        