"""Shared constants. 64x64 grid, 100 m cells, 10-min steps (per problem statement)."""
import os
N = 64; CELL_M = 100; STEP_MIN = 10; T_MAX = 144          # 144 steps = 24 h
ROOT = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(ROOT, "data", "raw"); CLEAN = os.path.join(ROOT, "data", "clean")
OUT = os.path.join(ROOT, "outputs")
