# pyFOFEM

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

In order to compile **FOFEM** or **SpatialFOFEM**, you need `cmake` ([how to install cmake on your machine](https://cgold.readthedocs.io/en/latest/first-step/installation.html)).

#### FOFEM
In `fofem_python` directory, you have to first get the sources from the [WIRC FOFEM repository](https://github.com/wirc-sjsu/fofem).

```bash
git submodule init tests/fofem
git submodule update
```

You can now compile FOFEM:

```bash
make fofem
```

It will create the directory `tests/fofem/build` where the executable will be created. You can remove the build directory by using:

```bash
make clean_fofem
```

#### StatialFOFEM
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

## Run the test

To run unit test from the root directory:
```bash
pytest tests/unit
```

To run `test_c.py` from the root directory:
```bash
pytest tests/test_c.py
```

## Other ressource
see this [Overleaf](https://www.overleaf.com/read/fwfvfgqrjmsd#b7be9a)