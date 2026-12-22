"""Command line: efc ingest | backtest | report | all."""

from __future__ import annotations

import argparse
import json
import time

import joblib
import pandas as pd

from . import backtest, forecast, ingest
from .config import SETTINGS


def _ingest(_):
    m = ingest.ingest(SETTINGS)
    for measure, span in m["years"].items():
        gap = m["additivity"][measure]
        print(f"{measure:9s} {span[0]}-{span[1]}  largest rounding gap: {gap}")
    print(f"Wrote tidy tables to {SETTINGS.processed_dir}")


def _backtest(args):
    panel = ingest.load_bottom(SETTINGS)
    t0 = time.time()
    bt = backtest.run(panel, SETTINGS, n_jobs=args.jobs)
    for name, df in bt.items():
        df.to_csv(SETTINGS.processed_dir / f"backtest_{name}.csv.gz", index=False)
    print(f"Backtest: {len(bt['forecasts']):,} scored forecasts in {time.time() - t0:.0f}s")


def _load_backtest():
    out = {}
    for name in ("forecasts", "resid", "final"):
        path = SETTINGS.processed_dir / f"backtest_{name}.csv.gz"
        if not path.exists():
            raise FileNotFoundError("Run `efc backtest` first.")
        out[name] = pd.read_csv(path)
    return out


def _report(_):
    from . import report

    panel = ingest.load_bottom(SETTINGS)
    results = forecast.build(_load_backtest(), SETTINGS)
    joblib.dump(results, SETTINGS.processed_dir / "results.joblib")
    part = pd.read_csv(SETTINGS.processed_dir / "participation.csv")
    manifest = json.loads((SETTINGS.processed_dir / "manifest.json").read_text())
    written = report.write_all(panel, part, manifest, results, SETTINGS)
    for p in written:
        print(f"Wrote {p.relative_to(SETTINGS.reports_dir.parent)}")


def _all(args):
    _ingest(args)
    _backtest(args)
    _report(args)


def main(argv=None):
    p = argparse.ArgumentParser(prog="efc", description="NZ tertiary enrolment forecasting")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("ingest", help="read the workbooks into tidy tables").set_defaults(fn=_ingest)
    b = sub.add_parser("backtest", help="rolling-origin evaluation of every model")
    b.add_argument("--jobs", type=int, default=-1, help="parallel workers (default: all cores)")
    b.set_defaults(fn=_backtest)
    sub.add_parser("report", help="select, reconcile, forecast, write reports").set_defaults(
        fn=_report
    )
    a = sub.add_parser("all", help="ingest, backtest and report")
    a.add_argument("--jobs", type=int, default=-1)
    a.set_defaults(fn=_all)
    args = p.parse_args(argv)
    args.fn(args)


if __name__ == "__main__":
    main()
