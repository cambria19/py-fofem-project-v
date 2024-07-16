import argparse
from py_fofem.run_fofem import main
from py_fofem.gui import make_fofem_gui
import numpy as np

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
    else:
        all_consumption, season, region, tot_con_tpa = main(args.lat, args.lon, args.date_time, args.fuelbed_name, args.timestep, args.fmois1kh, args.fmois100h, args.fmois10h, args.fmois1h, args.fmoislit, args.fmoisduff, args.ambient_temp, args.windspeed, args.percent_crown_burn, args.fuelcat, args.dufftype)
        
        # Ask the user if they want to save the data
        save_data = input("Do you want to save the data? (y/n): ")
        if save_data.lower() == 'y':
            # Ask the user for the output file path
            output_file = input("Enter the path for the output CSV file, ex: /Downloads/fofem_out.csv ")

            # Write the data to the CSV file
            with open(output_file, 'w') as f:
                f.write(np.array2string(all_consumption, max_line_width=100000, formatter={'float_kind':lambda x: f'{x:E}'})[1:-1])
            print(f"Data successfully saved to {output_file}")
        