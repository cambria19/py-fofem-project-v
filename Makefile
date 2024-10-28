build:
	rm -rf dist
	python -m build

upload_test:	
	python -m twine upload --repository testpypi --verbose dist/*

debug:
	python -m pip install --editable .

import:
	python -m pip install -U --index-url https://test.pypi.org/simple/ --no-deps py_fofem

fofem:
	pwd
	cd tests/fofem && \
	mkdir -p build && \
	cd build && \
	pwd && \
	cmake .. && \
	make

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