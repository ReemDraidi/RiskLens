"""Common structure returned by every domain module."""
from dataclasses import dataclass, field

import pandas as pd


@dataclass
class Level:
    """One analysis level (e.g. 'transaction', 'employee_day').

    frame    - one row per analysed record. Must contain: record_id, timestamp,
               location, label (0/1, may be all 0), label_type.
    features - numeric columns the detectors use.
    display  - columns shown to the user in the app.
    """
    name: str
    title: str
    frame: pd.DataFrame
    features: list
    display: list = field(default_factory=list)
