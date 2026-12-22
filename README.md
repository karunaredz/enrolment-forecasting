# enrolment-forecasting

Five-year forecasts of New Zealand tertiary enrolments and equivalent full-time students
(EFTS), by residency and provider type. The forecasts add up across the hierarchy, and
their intervals are checked against what actually happened. Every modelling choice is
tested by a rolling-origin backtest rather than assumed.

[![CI](https://github.com/karunaredz/enrolment-forecasting/actions/workflows/ci.yml/badge.svg)](https://github.com/karunaredz/enrolment-forecasting/actions/workflows/ci.yml)

## The question

How many students, and how many EFTS, will formal tertiary providers have from 2026 to
2030, and how wide is the honest range? A planning office needs three things from such a
forecast: a central value, a range it can plan capacity and budgets against, and figures
that add up, so that domestic plus international equals the total.

## Data

Annual counts for 1999 to 2025 from the Ministry of Education's tertiary participation
tables, published on Education Counts under CC BY 4.0. Nine series per measure: the total;
domestic and international; public providers and private training establishments (PTEs);
and the four combinations of residency and provider type. Participation rates by age
(2003 to 2025) explain the domestic trend. Download steps, definitions and citations are
in [data/README.md](data/README.md). Raw files are never committed.

## Findings

**1. Domestic decline is mostly adults leaving provider-based study.** Domestic headcount
peaked in 2005 and was 26% lower in 2025. From 2010 to 2025, participation fell by 40%
among 25 to 39 year olds and by 50% among those 40 and over, against 15% to 21% at ages
18 to 24. Adult and school-leaver enrolment respond to different drivers, so one trend
line for domestic enrolment hides two processes.
([data profile](reports/data_profile.md))

**2. International enrolment has recovered from the border closure.** Headcount fell from
61,040 in 2019 to 33,910 in 2022 and was back to 98% of its 2019 level in 2025 (EFTS:
103%).

**3. No model beats "next year equals this year".** Across 17 forecast origins (2008 to
2024), nine series and five horizons, the naive random walk had the lowest mean absolute
scaled error (MASE) for both measures, with and without the COVID years. Diebold-Mariano
tests with the Harvey-Leybourne-Newbold correction and Holm adjustment found no method
significantly better than naive on any series. The random walk with drift was
significantly worse on several. Annual enrolment moves in breaks (funding rules, the
labour market, the border), and trend models extrapolate the old direction just as it
reverses. ([backtest](reports/backtest.md))

**4. Model selection has to be backtested too.** Choosing the best model separately for
each series, using only results known at the time, did worse than any single sensible
choice. With 17 scored origins, a per-series winner is mostly noise.

**5. Simple reconciliation beats MinT here.** OLS reconciliation improved EFTS forecasts
and left headcount unchanged. MinT needs a 9 × 9 error covariance estimated from 9 to 26
annual residuals, and even with shrinkage that estimate is too noisy.

**6. The models' own intervals are honest; empirical ones are not.** Naive intervals
covered about 90% of outcomes at the nominal 80% level, a cautious error. Intervals built
from past forecast errors covered only about 50%, because early errors come from calmer
years.

## Forecasts for 2030

Median forecasts with 80% intervals. Full tables for all nine series, 2026 to 2030, are in
[reports/forecasts.md](reports/forecasts.md) and [reports/forecasts.csv](reports/forecasts.csv).

| Series | Students | 80% interval | EFTS | 80% interval |
| :--- | ---: | :--- | ---: | :--- |
| Total | 395,095 | 342,772 to 455,405 | 264,660 | 230,635 to 303,705 |
| Domestic | 335,205 | 292,738 to 383,832 | 220,300 | 195,575 to 248,151 |
| International | 59,890 | 36,008 to 99,611 | 44,360 | 25,780 to 76,330 |

![Headcount forecasts](reports/figures/forecast_headcount.png)

The central forecast is flat because the backtest found nothing better. The value is in
the range: total enrolment within about 13% to 15% of today's level by 2030 (80%), while
international enrolment could plausibly fall by 40% or rise by two-thirds. For planning,
that argues for treating international numbers as scenarios rather than as a single line.

## Method

| Step | Choice |
| :--- | :--- |
| Models | Naive, drift, ETS and ARIMA by AICc, ARIMA with 2020 to 2022 as missing, equal-weight combination; all on log counts |
| Backtest | Rolling origin, 17 origins, horizons 1 to 5 (Tashman, 2000) |
| Accuracy | MASE (Hyndman and Koehler, 2006) and MAPE |
| Calibration | Coverage and interval score (Gneiting and Raftery, 2007) |
| Comparison | Diebold-Mariano with HLN correction, Holm-adjusted |
| Selection | Backtested itself, using only outcomes known at each origin |
| Reconciliation | Bottom-up, OLS, WLS and MinT with shrinkage (Wickramasuriya et al., 2019) |
| Intervals | Model-based versus empirical, chosen by interval score |

Details, reasoning and full references: [docs/method.md](docs/method.md).

## Reproduce

Requires [uv](https://docs.astral.sh/uv/) and Python 3.12 or 3.13.

```bash
git clone https://github.com/karunaredz/enrolment-forecasting.git
cd enrolment-forecasting
uv sync
# download the three workbooks into data/raw/ (see data/README.md)
uv run efc all
```

`efc all` runs three steps, which can also be run alone:

| Command | What it does | Time |
| :--- | :--- | ---: |
| `efc ingest` | Checks the workbook layout, writes tidy tables and a manifest with file hashes | seconds |
| `efc backtest` | Fits every model at every origin, in parallel | about a minute |
| `efc report` | Selects, reconciles, forecasts, and writes `reports/` | seconds |

Results are deterministic: the same workbooks give the same reports.

Tests use synthetic workbooks with the Ministry's layout, so they run without the data:

```bash
uv run pytest
uv run ruff check .
```

## Repository layout

```
src/enrolfc/
  ingest.py      read and check the workbooks, derive the PTE series
  hierarchy.py   the nine-series grouped structure and summing matrix
  models.py      naive, drift, ETS, ARIMA (with optional missing years), combination
  backtest.py    rolling origin, sequential selection, reconciled backtest
  reconcile.py   bottom-up, OLS, WLS, MinT with shrinkage
  intervals.py   empirical intervals from past errors, without look-ahead
  metrics.py     MASE, interval score, Diebold-Mariano with HLN, Holm
  forecast.py    final policy, calibration study, final forecasts
  report.py      markdown reports and figures
reports/         generated reports, figures and forecasts.csv
docs/method.md   design, reasoning and references
data/README.md   data sources, definitions and licence
```

## Limitations

- 27 annual points per series. Every conclusion carries wide uncertainty.
- The intervals reflect the shocks seen from 2008 to 2024. A larger shock, such as a new
  border closure, would fall outside them.
- PTE coverage follows funding rules, so PTE series can shift for administrative reasons.
- The Ministry revises its tables, so a new release can change past values and the
  backtest.
- Models with external drivers (population projections by age, school leavers,
  unemployment, student visas) could beat the naive forecast. They need data from other
  agencies and are left for later work.

## Data citation

Ministry of Education. (2026). *Provider-based enrolments*; *Provider-based equivalent
full-time students (EFTS)*; *Participation rates 2003-2025* [Data sets]. Education Counts.
https://www.educationcounts.govt.nz/statistics/tertiary-participation. Licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

## Licence

Code: MIT (see [LICENSE](LICENSE)). Data: CC BY 4.0, Ministry of Education.
