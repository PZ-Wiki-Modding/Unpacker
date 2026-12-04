.PHONY: help release setup clean build_package upload
SHELL := /bin/bash

help:
	@echo "PZ Unpacker"
	@echo "Usage: make [target]"
	@echo "Available targets:"
	@echo "    test: Run the test suite"
	@echo "    release_package: Build and upload the package to PyPi"

test:
	uv run -m pytest

# PyPi release chain
release_package:
	rm -rf dist
	rm -rf build

	uv sync
	uv build
	uv publish
	VERSION=$(shell uv version --short)
	git tag -a "v$$VERSION" -m "Release version $$VERSION"
	git push --tags
