#!/bin/bash
set -eu
cd "$(dirname "$0")"
python analysis.py >build.log
pdflatex -interaction=nonstopmode -halt-on-error report.tex >latex.log
grep -E 'Overfull|Warning|Output written' latex.log || true
