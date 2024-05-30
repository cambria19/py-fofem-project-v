    fccs_data_path = pkg_resources.resource_stream("py_fofem", "/".join(("data", "fof_fccs.csv"))).name
    
    errmess_cchar= ffi.new('char [100]')  
    cons_cstruct = ffi.new('d_CI *')
    conout_cstruct = ffi.new("d_CO *")
    
    with open(fccs_data_path, newline="") as fccs_csv:
        fuelload_reader = csv.reader(fccs_csv, delimiter=",")
        next(fuelload_reader)  # skip header row
        
        all_fuelbednames = []
        for row in fuelload_reader:
            all_fuelbednames.append(row[4])
        #all_fuelbednames = ["030 Turbinella oak -- alderleaf mountain mahogany shrubland"]
                
    timestep = 15
    for fuelbed_name in all_fuelbednames:
        logging.info(f"fuelbed = {fuelbed_name}")
        allcon_py, final_dict_py, season, region, gf_TotConTPA = main(lat, lon, date, fuelbed_name, timestep, fuel_moistures, tamb, u, per_cro_brn, fuelcat, dufftype)