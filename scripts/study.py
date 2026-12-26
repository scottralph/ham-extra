#!/usr/bin/env python3
"""Run the study CLI without installing the package: python3 scripts/study.py --help"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from ham_extra.cli import main  # noqa: E402

main()
