PYTHON ?= python3
RUN := $(PYTHON) devops/run.py

.PHONY: help validate setup quality template-test
help:
	@printf '%s\n' 'make validate      validate the project contract' 'make setup         execute configured setup commands' 'make quality       run all configured gates (not ready until later PRs)' 'make template-test test the reusable orchestrator (offline)'
validate:
	$(RUN) validate
setup:
	$(RUN) setup
quality:
	$(RUN) quality
template-test:
	$(PYTHON) -m unittest discover -s devops/tests -v
