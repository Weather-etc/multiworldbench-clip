#!/usr/bin/env python3
"""Portable V4 MCV scoring entry; time-aligned nATE fairness by default."""
import argparse
from pathlib import Path
from controller.multiworldbench_v3.tools.score_navigation90_mcv import main, MODELS
if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--run",type=Path,required=True)
    p.add_argument("--estimates-root",type=Path,required=True)
    p.add_argument("--output-dir",type=Path,required=True)
    p.add_argument("--models",nargs="+",choices=MODELS,default=list(MODELS))
    p.add_argument("--pose-gap-seconds",type=float,help="Override the default two-frame gap limit in seconds. Use 0 to disable interpolation.")
    p.add_argument("--fairness", choices=("nate", "legacy"), default="nate",
                   help="Time-aligned symmetric nATE or original distribution-based fairness")
    a=p.parse_args()
    if a.pose_gap_seconds is not None and a.pose_gap_seconds<0:p.error("--pose-gap-seconds must be nonnegative")
    main(a.run,apply_calibration=False,estimator="mcv",consistency_threshold=.60,
         output_dir=a.output_dir,estimates_root=a.estimates_root,
         selected_models=a.models,fairness=a.fairness,pose_gap_seconds=a.pose_gap_seconds)
