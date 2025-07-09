# Declare these targets as phony to avoid conflicts with files of the same name
.PHONY: test fofem SpatialFOFEM clean_fofem clean_SpatialFOFEM code-formatting update-docs-changelog docs clean_docs

# Run all tests without coverage report (must run unit and func separately)
test:
	pytest tests/unit
	pytest tests/func

# Compile fofem C++
fofem:
	pwd
	cd tests/fofem && \
	mkdir -p build && \
	cd build && \
	pwd && \
	cmake .. && \
	make

# Compile SpatialFOFEM
SpatialFOFEM:
	pwd
	cd tests/SpatialFOFEM && \
	mkdir -p build && \
	cd build && \
	pwd && \
	cmake .. && \
	make

clean_fofem:
	rm -rvf tests/fofem/build

clean_SpatialFOFEM:
	rm -rvf tests/SpatialFOFEM/build

# Run black code formatting
code-formatting:
	black --line-length 108 src/py_fofem
	black --line-length 108 tests
	black --line-length 108 .github/actions
	black --line-length 108 scripts

# Update documentation
update-docs-changelog:
	python .github/actions/update_changelog_in_docs.py

# generate local documentation
docs:
	sphinx-build -b html docs docs/_build/html

# generate local documentation
clean_docs:
	rm -rf docs/_build