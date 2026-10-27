"""Packaged, relocatable test inputs; no callbacks into an author's workspace."""
from pathlib import Path

TASKPACK = Path(__file__).resolve().parent / 'fixtures' / 'taskpack'
