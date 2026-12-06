.DEFAULT_GOAL := help
.PHONY: help install update transcribe web test lint typecheck check clean info

# Read raw make variable values once; user input is passed as environment data.
export TRANSCRIBER_MAKE_INPUT := $(value INPUT)
export TRANSCRIBER_MAKE_MODEL := $(value MODEL)
export TRANSCRIBER_MAKE_DEVICE := $(value DEVICE)
export TRANSCRIBER_MAKE_LANGUAGE := $(value LANGUAGE)
export TRANSCRIBER_MAKE_OUTPUT := $(value OUTPUT)
export TRANSCRIBER_MAKE_FORMAT := $(value FORMAT)
export TRANSCRIBER_MAKE_FORCE := $(value FORCE)
export TRANSCRIBER_MAKE_ARGS := $(value ARGS)

# Prevent Make from auto-exporting raw user values into the recipe shell.
unexport INPUT MODEL DEVICE LANGUAGE OUTPUT FORMAT FORCE ARGS

MODEL ?= small
DEVICE ?= auto
LANGUAGE ?= auto
OUTPUT ?= ./transcriptions
FORMAT ?= txt
FORCE ?= false

help: ## Show available commands
	@echo Audio Transcriber commands:
	@echo   make install       Install project dependencies with Poetry
	@echo   make update        Update dependencies with Poetry
	@echo   make transcribe    Transcribe INPUT=URL-or-audio-file
	@echo   make web           Start the local web interface
	@echo   make test          Run pytest
	@echo   make lint          Run Flake8
	@echo   make typecheck     Run mypy
	@echo   make check         Run lint, typecheck and tests
	@echo   make clean         Remove regenerable caches/build output
	@echo   make info          Show Python, Poetry and FFmpeg versions

install: ## Install dependencies
	poetry install

update: ## Update dependencies
	poetry update

transcribe: ## Transcribe a URL or local audio file
	poetry run python -m audio_transcriber.make_transcribe

web: ## Start the local web interface
	poetry run transcriber web

test: ## Run unit tests
	poetry run pytest

lint: ## Lint source and tests with Flake8
	poetry run flake8 src tests

typecheck: ## Check package types with mypy
	poetry run mypy src/audio_transcriber

check: lint typecheck test ## Run all quality checks

clean: ## Remove generated caches, coverage and build directories
	poetry run python -m audio_transcriber.make_clean

info: ## Show tool availability
	poetry run python -m audio_transcriber.make_info
