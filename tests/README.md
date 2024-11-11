Info on testing py_fofem:

py_fofem was tested against the cpp version of SpatialFOFEM, the latest version of FOFEM available at this time. The cffi python package was used to facilitate the comparison of the python and cpp. SpatialFOFEM and FOFEM (cpp versions) are loaded as submodules and located in the tests folder. CFFI generates python libraries from the cpp and uses the cffi header files (same format as cpp header files) to access and run the desired parts of the code. 
For unit testing, the py_fofem and cpp fofem functions and subroutines were run with the same inputs and the results compared with asserts. These tests are found in tests/unit and the file name format tests_cpp_* indicates it involved testing against the cpp. 
For functional testing, there was issues with the cffi object saving information from run to run and preventing consecutive runs from passing. Due to this issue and also for improved speed, functional testing required a slightly different approach. The cpp runs for the defined test cases (tests/func/test_fofem_fccs_inputs.csv) were run separately and the outputs saved in csv files. The cpp results for all fccs fuelbeds and all defined test cases are saved in tests/func/cpp_outfiles where there is a file for each test case that contains the results for all the fuelbeds. There is a set for emissions resutls and consmuption results. The python is then tested against the results in the csv files. To tests all 454 FCCS fuelbeds in 10 different conditions  would be 4540 py_fofem runs and take several hours, so for regular testing 15 random fuelbeds with at least one from each covergroup are selected and just those are tested. Regular and automatic testing simply involves running tests/func/test_fofem_fccs.py, but further directions are included below on how to regenerate the cpp csv files. If you want to change how many fuelbeds are being tested adjust the value in test_fofem_fccs.py. 
 
Info on debugging py_fofem:

I left the original versions of the functional tests that ran the cpp and python from the same place for debugging use, they are denoted by having "old" in the file name. Modify the conditions/inputs to match the test that is failing and then debug from there. 
For more intense debugging, and especially if for debugging burnup, additional tools are in place. In the run_burnup subroutine in src/burnup.py all the burnup arrays and other additional data is saved for each fofem run, but this is generally commented out to improve run time. Uncomment lines pertaining to interactions.csv, components.csv, brn_comp_py.csv and brn_out_py.csv. Use scripts/debug_script.py to parse these files and compare to the cpp equivalent of these files. 

## How-to install the library
### Install the library

To install the library
```bash
git clone https://github.com/wirc-sjsu/fofem_python
cd fofem_python
pip install .
```

For developers use

```bash
pip install -e .
```

If you want to run the tests, you need to install optional dependancies with

Bash:
```bash
pip install -e .[tests]
```

Zsh:
```zsh
pip install -e ".[tests]"
```

### Compile FOFEM and SpatialFOFEM
The FOFEM and SpatialFOFEM original cpp versions are loaded as submodules for testing.

In order to compile **FOFEM** or **SpatialFOFEM**, you need `cmake` ([how to install cmake on your machine](https://cgold.readthedocs.io/en/latest/first-step/installation.html)).

#### FOFEM
In `fofem_python` directory, you have to first get the sources from the [WIRC FOFEM repository](https://github.com/wirc-sjsu/fofem).

```bash
git submodule init tests/fofem
git submodule update
```

You can now compile FOFEM:

```bash
make fofem.
```

It will create the directory `tests/fofem/build` where the executable will be created. You can remove the build directory by using:

```bash
make clean_fofem
```

#### SpatialFOFEM
In `fofem_python` directory, you have to first get the sources from the [WIRC SpatialFOFEM repository](https://github.com/wirc-sjsu/SpatialFOFEM).

```bash
git submodule init tests/SpatialFOFEM
git submodule update
```

You can now compile FOFEM:

```bash
make SpatialFOFEM
```

It will create the directory `tests/SpatialFOFEM/build` where the executable will be created. You can remove the build directory by using:

```bash
make clean_SpatialFOFEM
```

## Run the tests

To run unit test from the root directory:
```bash
pytest tests/unit
```

To run functional testing with fccs fuelbeds from the root directory:
```zsh
cd tests/func #enter test directory
./run_tests.sh # this excexutes fofem_fccs_runcpp.py for each testcase in a way that forces the cffi object to be completely reset between runs and saves the results in tests/func/cpp_outfiles
pytest test_fofem_fccs.py # test py_fofem against the results in cpp_outfiles
```