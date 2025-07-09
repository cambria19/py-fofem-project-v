# 10. Changelog

All notable changes to this project will be documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/).

## [0.1.0.dev0] 2024 / -- / --
### Added
- Package dependency for numpy
- Optional package depencies for cffi, pytest, coverage

### Changed
- Refactoring of the package

## [0.0.2] 2023 / 12 / 26

### Changed

- Fix a few bugs, it works now

## [0.0.1] 2023 / 12 / 26

### Changed

- Fixed __init__.py file

## [0.0.0] 2023 / 12 / 26

### Added

- Refactored into the python package structure
- python scripts for herb, shrub, foliage, duff, woody and litter consumption and emmisions
- unit tests for duff, herb, shrub, and foliage routines
- original cpp fofem as a dylib for testing
- tests using the cpp lib for duff consumption and some burnup subroutines