# The checks, by the words every Beamish Society repository uses. CI runs `make setup`, then
# `make lint` and `make test`. Nothing here changes a file or reaches the network.

.DEFAULT_GOAL := help
.PHONY: help setup lint test check

help: ## What you can run here
	@awk -F ':.*## ' '/^[a-z-]+:.*## / { printf "make %-6s %s\n", $$1, $$2 }' Makefile

setup: ## Nothing to install: the checks use Python's standard library
	@echo "setup: nothing to install"

lint: ## The page is well formed: every element closed, in order, and no id used twice
	python3 -I tools/check_site.py lint

test: ## The checks' own tests, then the permanent anchors, links and security headers
	python3 -m unittest discover -s tests
	python3 -I tools/check_site.py test

check: lint test ## Everything CI runs through make
	@echo "check: all passed"
