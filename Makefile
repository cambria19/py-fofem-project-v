build:
	rm -rf dist
	python -m build
upload_test:	
	python -m twine upload --repository testpypi --verbose dist/*
debug:
	python -m pip install --editable .
import:
	python -m pip install -U --index-url https://test.pypi.org/simple/ --no-deps py_fofem