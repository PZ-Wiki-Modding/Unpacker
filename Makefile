.PHONY: help release setup clean build_package upload
SHELL := /bin/bash

help:
	@echo "PZ Unpacker"
	@echo "Usage: make [target]"
	@echo "Available targets:"
	@echo "    test: Run the test suite"
	@echo "    release: Build and upload the package to PyPi"
	@echo "    clean: Remove build artifacts"
	@echo "    setup: Set up the development environment"
	@echo "    build_package: Build the package"
	@echo "    upload: Upload the package to PyPi"

# PyPi release chain
release: test clean setup build_package upload

test:
	uv run -m pytest

clean:
	rm -rf dist

setup:
	uv sync

build_package:
	uv run -m build

upload:
	uv run -m twine upload --repository pypi dist/*