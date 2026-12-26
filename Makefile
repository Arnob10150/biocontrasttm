PYTHON ?= python
.PHONY: all smoke test release paper
all: test
	$(PYTHON) run.py --ctm
smoke: test
	$(PYTHON) run.py --smoke-test
test:
	$(PYTHON) -m pytest -q -p no:cacheprovider
	$(PYTHON) -m ruff check .
release:
	$(PYTHON) scripts/07_build_release.py
paper:
	cd paper && pdflatex -interaction=nonstopmode -halt-on-error main.tex && bibtex main && pdflatex -interaction=nonstopmode -halt-on-error main.tex && pdflatex -interaction=nonstopmode -halt-on-error main.tex && pdflatex -interaction=nonstopmode -halt-on-error main.tex
	$(PYTHON) scripts/check_pdf.py
