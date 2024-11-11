import argparse
from py_fofem.run_fofem import main
from py_fofem.gui import make_fofem_gui
import os
import csv
from py_fofem import utils
import logging
from pathlib import Path

    
def update_config_from_args(args, config):
    """
    Update the simulation configuration based on command-line arguments.

    This function takes the values from command-line arguments and updates the 
    corresponding fields in the JSON configuration used for the simulation.

    Parameters
    ----------
    args : argparse.Namespace
        Parsed command-line arguments containing user-specified options for 
        simulation settings such as location, timestep, moisture levels, temperature, 
        and other environmental factors.
    config : dict
        The configuration dictionary to update. Should contain a 'simulation' key with 
        subfields for each configurable simulation parameter.

    Returns
    -------
    None
    """
    simulation = config['simulation']
    if args.lat is not None:
        simulation['lat'] = args.lat
    if args.lon is not None:
        simulation['lon'] = args.lon
    if args.date_time is not None:
        simulation['date_time'] = args.date_time
    if args.fuelbed_name is not None:
        simulation['fuelbed_name'] = args.fuelbed_name
    if args.timestep is not None:
        simulation['timestep'] = args.timestep
    if args.fmois1kh is not None:
        simulation['fmois1kh'] = args.fmois1kh
    if args.fmois100h is not None:
        simulation['fmois100h'] = args.fmois100h
    if args.fmois10h is not None:
        simulation['fmois10h'] = args.fmois10h
    if args.fmois1h is not None:
        simulation['fmois1h'] = args.fmois1h
    if args.fmoislit is not None:
        simulation['fmoislit'] = args.fmoislit
    if args.fmoisduff is not None:
        simulation['fmoisduff'] = args.fmoisduff
    if args.ambient_temp is not None:
        simulation['ambient_temp'] = args.ambient_temp
    if args.windspeed is not None:
        simulation['windspeed'] = args.windspeed
    if args.percent_crown_burn is not None:
        simulation['percent_crown_burn'] = args.percent_crown_burn
    if args.fuelcat is not None:
        simulation['fuelcat'] = args.fuelcat
    if args.dufftype is not None:
        simulation['dufftype'] = args.dufftype
    if args.met_dat_path is not None:
        simulation['met_dat_path'] = args.met_dat_path
    if args.emission_factors is not None:
        simulation['emission_factors'] = args.emission_factors
    if args.fire_type is not None:
        simulation['fire_type'] = args.fire_type
    
def cli_run():
    """
    Execute the CLI version of the FOFEM simulation.

    This function sets up command-line argument parsing for various simulation 
    parameters, configures logging, and either launches the GUI or updates and runs 
    the simulation based on user-specified options. Outputs can be saved to specified
    CSV files for further analysis.

    Parameters
    ----------
    None

    Returns
    -------
    None
    """

    # Create the parser
    parser = argparse.ArgumentParser(description='Run FOFEM.')
    # Add arguments
    parser.add_argument('--log-level', default='INFO', help='Set the logging level (e.g., DEBUG, INFO, WARNING, ERROR, CRITICAL)')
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
    parser.add_argument('--met_dat_path', type=str, help='Path to csv with wind and temp data')
    parser.add_argument('--emission_factors', type=str, help='Which emission factors to use.')
    parser.add_argument('--fire_type', type=str, help='Prescribed ("rx") or wildfire ("wf").')
    parser.add_argument('--output', type=str, help='Output CSV file.')
    # Parse the arguments
    args = parser.parse_args()
    project_root = Path(__file__).resolve().parents[2]
    config_path = os.path.join(project_root, 'config', 'model_inputs.json')
        
    logging.basicConfig(level=getattr(logging, args.log_level.upper(), logging.INFO),
                        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    logger = logging.getLogger(__name__)
    
    # Run the appropriate function
    if args.gui:
        make_fofem_gui()
    else:
        if utils.get_user_confirmation("Do you want to edit the configuration file? (enter y, n, or press enter for y): "):
            os.system(f'open {config_path}')
            input("Press Enter after you have finished editing the configuration file...")
        # Save the updated configuration back to the file
        config = utils.load_config()
        update_config_from_args(args, config)
        utils.save_config(config)

        # Determine whether to use met_dat_path (variable winds and temps) or ambient_temp and windspeed (constant wind and temp)
        simulation = config['simulation']
        met_dat_path = simulation.get('met_dat_path', '').lower()
        if met_dat_path == "false" or met_dat_path == "FALSE" or met_dat_path == "False":
            ambient_temp = simulation.get('ambient_temp')
            windspeed = simulation.get('windspeed')
            metdat_array = utils.generate_met_data_array(windspeed, ambient_temp)
        else:
            metdat_array =  utils.csv_to_array(met_dat_path)

        simulation = config['simulation']
        all_consumption, all_emissions, season, region, sim_length_seconds = main(
                simulation['lat'], simulation['lon'], simulation['date_time'], simulation['fuelbed_name'], simulation['timestep'],
                simulation['fmois1kh'], simulation['fmois100h'], simulation['fmois10h'], simulation['fmois1h'], simulation['fmoislit'],
                simulation['fmoisduff'], simulation['percent_crown_burn'], simulation['fuelcat'], simulation['dufftype'], metdat_array, simulation['emission_factors'], simulation["fire_type"], False
            )

        # Ask the user if they want to save the data
        if utils.get_user_confirmation("Do you want to save the consumption data? (enter y, n, or press enter for y)"):
            # Ask the user for the output file path
            output_file = input("Enter the path for the output CSV file or press enter for default path: out_files/con_out.csv" )
            # Set default path if no input is provided
            if not output_file:
                output_file = os.path.join(project_root, 'out_files', 'con_out.csv')

            # Write the data to the CSV file
            con_headers = ["time", "duff_consumed", "herb_shrub_canopy_consumed", "litter_consumed", "1hr_consumed", "10hr_consumed", "100hr_consumed", "1khr_consumed", "frac_lit_smoldering", "frac_1hr_smoldering", "frac_10smo", "frac_100hr_smoldering", "frac_1khr_smoldering", "consumed_flaming", "flaming_duration", "consumed_smoldering", "smoldering_duration", "smoldering_fraction"]
            with open(output_file, 'w') as f:
                writer = csv.writer(f)
                writer.writerow(con_headers)  # Write headers
                writer.writerows(all_consumption)
            print(f"Data successfully saved to {output_file}")
            
        if utils.get_user_confirmation("Do you want to save the emissions data? (enter y, n, or press enter for y)"):
            # Ask the user for the output file path
            output_file = input("Enter the path for the output CSV file or press enter for default path: out_files/emi_out.csv" )
            # Set default path if no input is provided
            if not output_file:
                output_file = os.path.join(project_root, 'out_files', 'emi_out.csv')
            # Write the data to the CSV file
            emi_headers = ["time", "pm25_fla", "ch4_fla", "co_fla", "co2_fla", "pm10_fla", "nox_fla", "so2_fla", "pm25_smo", "ch4_smo", "co_smo", "co2_smo", "pm10_smo", "nox_smo", "so2_smo", "fire_intensity", "duff_fire_intensity", "crown_fire_intensity"]
            with open(output_file, 'w') as f:
                writer = csv.writer(f)
                writer.writerow(emi_headers)  # Write headers
                writer.writerows(all_emissions)
            print(f"Data successfully saved to {output_file}")
        
