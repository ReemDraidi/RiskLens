"""
Step 8 - Prepare the PaySim bank dataset (module 4: Bank Payments & Transfers).

PaySim (Lopez-Rojas, Elmir & Axelsson, 2016) is a public mobile-money
simulator. Its fraud labels come from the simulator, NOT from this project,
so it tests RiskLens on fraud we did not create ourselves.

Input : data/raw/PS_20174392719_1491204439457_log.csv  (Kaggle "paysim1", 6.36M rows)
Output: data/processed/paysim_sample.csv.gz            (original column names kept,
                                                        so the automatic column
                                                        matching is tested too)

Two honest choices, both printed in the summary:
 1. A RANDOM sample (default 5%) of all rows: every row has the same chance,
    so the fraud rate stays the same as in the full data (about 0.13%).
 2. Hours with almost no normal activity are dropped. In the last part of
    PaySim the simulator keeps generating fraud while normal customers have
    stopped, so some hours are mostly fraud. No real bank looks like that, and
    it would make the evaluation look better than it is.

Run:  python 08_prepare_paysim.py            (5% sample)
      python 08_prepare_paysim.py 0.10       (10% sample)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent
RAW = PROJECT_DIR / "data" / "raw"
OUT = PROJECT_DIR / "data" / "processed" / "paysim_sample.csv.gz"
FRACTION = float(sys.argv[1]) if len(sys.argv) > 1 else 0.05
MIN_ROWS_PER_HOUR = 1000      # an hour with fewer rows in the FULL data is "no normal activity"
CHUNK = 500_000
SEED = 42

candidates = sorted(RAW.glob("PS_*log*.csv")) + sorted(RAW.glob("*paysim*.csv"))
if not candidates:
    raise SystemExit(f"PaySim file not found in {RAW}. Download it from Kaggle (ealaxi/paysim1), "
                     "unzip it and put the .csv file in data/raw.")
SOURCE = candidates[0]
print(f"Reading {SOURCE.name} ...")

# ---- pass 1: how busy is each hour (step)? --------------------------------
per_step = pd.Series(dtype="int64")
fraud_step = pd.Series(dtype="int64")
for chunk in pd.read_csv(SOURCE, usecols=["step", "isFraud"], chunksize=CHUNK):
    per_step = per_step.add(chunk["step"].value_counts(), fill_value=0)
    fraud_step = fraud_step.add(chunk.loc[chunk["isFraud"] == 1, "step"].value_counts(), fill_value=0)
busy = set(per_step.index[per_step >= MIN_ROWS_PER_HOUR])
quiet = per_step.index.difference(list(busy))
print(f"Full data: {int(per_step.sum()):,} rows, {int(fraud_step.sum()):,} frauds, {len(per_step)} hours")
print(f"Hours kept (>= {MIN_ROWS_PER_HOUR:,} rows): {len(busy)} | dropped quiet hours: {len(quiet)} "
      f"({int(per_step.reindex(quiet).sum()):,} rows, {int(fraud_step.reindex(quiet).fillna(0).sum()):,} of them fraud)")

# ---- pass 2: random sample of the busy hours -------------------------------
rng = np.random.default_rng(SEED)
parts = []
for chunk in pd.read_csv(SOURCE, chunksize=CHUNK):
    chunk = chunk[chunk["step"].isin(busy)]
    parts.append(chunk[rng.random(len(chunk)) < FRACTION])
sample = pd.concat(parts, ignore_index=True)

OUT.parent.mkdir(parents=True, exist_ok=True)
sample.to_csv(OUT, index=False, compression="gzip")
print(f"\nSample ({FRACTION:.0%}): {len(sample):,} rows | {int(sample['isFraud'].sum()):,} frauds "
      f"({sample['isFraud'].mean():.3%}) | hours {sample['step'].min()}-{sample['step'].max()}")
print(sample.groupby("type")["isFraud"].agg(rows="size", frauds="sum").to_string())
print(f"Saved: {OUT.relative_to(PROJECT_DIR)}")
