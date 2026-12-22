# Backtest

Source: Ministry of Education, Education Counts, tertiary participation tables (CC BY 4.0). See README for full citations.

## Design

Rolling origin: for each year t from 2008 to 2024, every model is fitted to data from 1999 to t and forecasts up to 5 years ahead. That gives 17 origins, nine series and two measures. Accuracy is the mean absolute scaled error (MASE): absolute error divided by the average one-year change in the training window, so values are comparable across series of very different size. Below 1 means better than a typical one-year move.

Selection is evaluated honestly: at each origin, the selected model is the one with the lowest MASE on forecasts whose outcome was already known at that origin.

## Accuracy, all target years

**Students (headcount)**

| model | mase | mape | n | cov80 | is80 | cov95 | is95 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Naive (random walk) | 1.50 | 13.7% | 675 | 92% | 7.68 | 99% | 11.35 |
| Sequential selection, per measure | 1.55 | 14.2% | 675 | 88% | 8.12 | 98% | 11.85 |
| ETS (AICc) | 1.74 | 15.3% | 675 | 86% | 8.55 | 96% | 13.37 |
| Sequential selection, per series | 1.78 | 16.4% | 675 | 86% | 9.05 | 97% | 13.73 |
| Combination (ETS, ARIMA, drift) | 1.78 | 16.1% | 675 | 86% | 9.37 | 97% | 14.08 |
| ARIMA, 2020-22 as missing | 1.85 | 16.2% | 675 | 91% | 10.31 | 97% | 16.61 |
| ARIMA (AICc) | 1.89 | 16.2% | 675 | 86% | 10.13 | 95% | 16.21 |
| Random walk with drift | 2.79 | 26.2% | 675 | 81% | 13.00 | 90% | 18.29 |

**EFTS**

| model | mase | mape | n | cov80 | is80 | cov95 | is95 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Naive (random walk) | 1.47 | 13.4% | 675 | 93% | 7.80 | 98% | 11.75 |
| ETS (AICc) | 1.59 | 14.5% | 675 | 91% | 8.46 | 96% | 13.93 |
| Sequential selection, per measure | 1.71 | 15.2% | 675 | 91% | 8.52 | 98% | 12.92 |
| ARIMA, 2020-22 as missing | 1.77 | 15.8% | 675 | 92% | 11.46 | 97% | 18.52 |
| Combination (ETS, ARIMA, drift) | 1.80 | 15.8% | 675 | 90% | 9.69 | 97% | 15.16 |
| Sequential selection, per series | 1.81 | 16.2% | 675 | 88% | 9.17 | 97% | 13.82 |
| ARIMA (AICc) | 1.89 | 16.1% | 675 | 87% | 11.38 | 95% | 18.74 |
| Random walk with drift | 2.86 | 26.0% | 675 | 77% | 12.27 | 95% | 16.95 |

cov80 and cov95 are the share of outcomes inside the model's own 80% and 95% intervals. is80 and is95 are interval scores (Gneiting and Raftery, 2007), scaled like MASE: width plus a penalty for misses, lower is better.

## Accuracy excluding target years 2020 to 2022

Removing the border-closure years as targets shrinks every error, and some middle-ranked methods swap places, but the naive (random walk) forecast is still the most accurate for both measures. The main result is not an artefact of COVID.

**Students (headcount)**

| model | mase | mape | n |
| :--- | ---: | ---: | ---: |
| Naive (random walk) | 1.38 | 10.9% | 540 |
| Sequential selection, per measure | 1.43 | 11.3% | 540 |
| Sequential selection, per series | 1.59 | 12.9% | 540 |
| Combination (ETS, ARIMA, drift) | 1.59 | 12.7% | 540 |
| ETS (AICc) | 1.61 | 12.5% | 540 |
| ARIMA, 2020-22 as missing | 1.75 | 14.1% | 540 |
| ARIMA (AICc) | 1.87 | 15.0% | 540 |
| Random walk with drift | 2.53 | 20.4% | 540 |

**EFTS**

| model | mase | mape | n |
| :--- | ---: | ---: | ---: |
| Naive (random walk) | 1.32 | 10.3% | 540 |
| ETS (AICc) | 1.41 | 11.1% | 540 |
| Sequential selection, per measure | 1.57 | 12.0% | 540 |
| Combination (ETS, ARIMA, drift) | 1.62 | 12.0% | 540 |
| Sequential selection, per series | 1.66 | 12.5% | 540 |
| ARIMA, 2020-22 as missing | 1.68 | 13.5% | 540 |
| ARIMA (AICc) | 1.87 | 14.7% | 540 |
| Random walk with drift | 2.56 | 19.5% | 540 |

## Accuracy by horizon

![MASE by horizon](figures/mase_by_h.png)

## Is anything better than naive? Diebold-Mariano tests

For each series, each method's scaled errors are compared with the naive forecast's on the same targets, using the Diebold-Mariano test with the Harvey, Leybourne and Newbold small-sample correction. p-values are Holm-adjusted across the nine series. The table counts series where a method is significantly better or worse than naive at the 5% level.

| measure | model | horizon | series | better | worse |
| :--- | :--- | ---: | ---: | ---: | ---: |
| efts | ARIMA (AICc) | 1 | 9 | 0 | 0 |
| efts | ARIMA (AICc) | 3 | 9 | 0 | 1 |
| efts | ARIMA, 2020-22 as missing | 1 | 9 | 0 | 0 |
| efts | ARIMA, 2020-22 as missing | 3 | 9 | 0 | 0 |
| efts | Combination (ETS, ARIMA, drift) | 1 | 9 | 0 | 0 |
| efts | Combination (ETS, ARIMA, drift) | 3 | 9 | 0 | 1 |
| efts | Random walk with drift | 1 | 9 | 0 | 0 |
| efts | Random walk with drift | 3 | 9 | 0 | 2 |
| efts | ETS (AICc) | 1 | 9 | 0 | 0 |
| efts | ETS (AICc) | 3 | 9 | 0 | 0 |
| efts | Sequential selection, per series | 1 | 9 | 0 | 0 |
| efts | Sequential selection, per series | 3 | 9 | 0 | 0 |
| efts | Sequential selection, per measure | 1 | 9 | 0 | 0 |
| efts | Sequential selection, per measure | 3 | 9 | 0 | 0 |
| headcount | ARIMA (AICc) | 1 | 9 | 0 | 0 |
| headcount | ARIMA (AICc) | 3 | 9 | 0 | 1 |
| headcount | ARIMA, 2020-22 as missing | 1 | 9 | 0 | 0 |
| headcount | ARIMA, 2020-22 as missing | 3 | 9 | 0 | 0 |
| headcount | Combination (ETS, ARIMA, drift) | 1 | 9 | 0 | 0 |
| headcount | Combination (ETS, ARIMA, drift) | 3 | 9 | 0 | 1 |
| headcount | Random walk with drift | 1 | 9 | 0 | 4 |
| headcount | Random walk with drift | 3 | 9 | 0 | 0 |
| headcount | ETS (AICc) | 1 | 9 | 0 | 0 |
| headcount | ETS (AICc) | 3 | 9 | 0 | 0 |
| headcount | Sequential selection, per series | 1 | 9 | 0 | 0 |
| headcount | Sequential selection, per series | 3 | 9 | 0 | 0 |
| headcount | Sequential selection, per measure | 1 | 9 | 0 | 0 |
| headcount | Sequential selection, per measure | 3 | 9 | 0 | 0 |

No method is significantly better than naive on any series. Several are significantly worse, most often the random walk with drift, which carries recent growth or decline forward just before it reverses.

## Model choices made by sequential selection

How often each model was chosen, counted over series and origins.

Per measure (one choice for all nine series):

| measure | chosen | series_origins |
| :--- | :--- | ---: |
| efts | combo | 18 |
| efts | drift | 9 |
| efts | ets | 45 |
| efts | naive | 81 |
| headcount | combo | 36 |
| headcount | ets | 27 |
| headcount | naive | 90 |

Per series:

| measure | chosen | series_origins |
| :--- | :--- | ---: |
| efts | combo | 35 |
| efts | drift | 12 |
| efts | ets | 68 |
| efts | naive | 38 |
| headcount | arima | 17 |
| headcount | arima_covid | 2 |
| headcount | combo | 35 |
| headcount | drift | 3 |
| headcount | ets | 35 |
| headcount | naive | 61 |

Choosing a model separately for each series costs accuracy (see the tables above): with at most 17 scored origins per series, the per-series winner is mostly noise. One choice per measure is more stable and is the policy used for the final forecasts.

## Reconciliation

Per-series selections disagree most, so reconciliation is tested on them. MASE of the reconciled forecasts, averaged over all nine series:

| measure | method | mase | mape | n |
| :--- | :--- | ---: | ---: | ---: |
| efts | base | 1.814 | 16.2% | 675 |
| efts | bottom_up | 1.918 | 16.7% | 675 |
| efts | mint | 1.879 | 16.0% | 675 |
| efts | ols | 1.743 | 14.5% | 675 |
| efts | wls | 1.770 | 15.0% | 675 |
| headcount | base | 1.776 | 16.4% | 675 |
| headcount | bottom_up | 1.916 | 17.4% | 675 |
| headcount | mint | 1.811 | 16.4% | 675 |
| headcount | ols | 1.782 | 16.7% | 675 |
| headcount | wls | 1.775 | 16.5% | 675 |

The chosen method, averaged over both measures, is **ols**. Against the unreconciled base forecasts it barely changes headcount (1.78 to 1.78) and improves EFTS (1.81 to 1.74). Bottom-up is worst for both measures: the small PTE series are the noisiest, and bottom-up builds the totals entirely from them.

MinT needs the covariance of nine series' errors estimated from 9 to 26 annual residuals, and even with shrinkage that estimate is too noisy to beat simpler weights here. Reconciliation is still applied so that published forecasts add up. With one model for every series, naive forecasts are already coherent, and reconciliation changes them by at most 8.2e-15 in relative terms.

## Prediction intervals

Two kinds of interval are compared on the forecasts where both exist: the model's own interval, and an empirical interval built from earlier forecast errors only (Williams and Goodman, 1971).

| level | intervals | n | coverage | interval_score |
| ---: | :--- | ---: | ---: | ---: |
| 80 | model-based | 450 | 83% | 7.07 |
| 80 | empirical | 450 | 50% | 10.50 |
| 80 | model-based, all forecasts | 1,350 | 90% | 8.24 |
| 95 | model-based | 450 | 96% | 9.41 |
| 95 | empirical | 450 | 63% | 24.92 |
| 95 | model-based, all forecasts | 1,350 | 98% | 12.24 |

| level | h | model_based_all | n_all | empirical | model_based | n |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 80 | 1 | 90% | 306 | 57% | 85% | 162 |
| 80 | 2 | 86% | 288 | 54% | 77% | 126 |
| 80 | 3 | 89% | 270 | 41% | 77% | 90 |
| 80 | 4 | 91% | 252 | 41% | 94% | 54 |
| 80 | 5 | 92% | 234 | 33% | 100% | 18 |
| 95 | 1 | 98% | 306 | 75% | 97% | 162 |
| 95 | 2 | 98% | 288 | 63% | 96% | 126 |
| 95 | 3 | 97% | 270 | 50% | 92% | 90 |
| 95 | 4 | 99% | 252 | 54% | 100% | 54 |
| 95 | 5 | 99% | 234 | 44% | 100% | 18 |

Intervals used: **model-based**, chosen by the lower interval score. Empirical intervals fail badly: early errors come from calmer years, and with 8 to 16 past errors per horizon the quantiles cannot anticipate the next break. The naive model's intervals are slightly conservative (about 90% coverage at 80%), which is the safer side to err on for capacity planning.

![Interval coverage by horizon](figures/coverage_by_h.png)

## Sensitivity to the COVID years

Five-year-ahead ARIMA forecasts from 2025, fitted with 2020 to 2022 as ordinary data versus treated as missing:

| measure | series | arima | arima_covid | difference_pct |
| :--- | :--- | ---: | ---: | ---: |
| efts | Domestic | 220,300 | 223,166 | +1.3% |
| efts | Domestic, PTE | 28,710 | 28,518 | -0.7% |
| efts | Domestic, public | 190,330 | 192,950 | +1.4% |
| efts | International | 65,407 | 63,836 | -2.4% |
| efts | International, PTE | 16,314 | 23,788 | +45.8% |
| efts | International, public | 51,730 | 47,650 | -7.9% |
| efts | Private training establishments | 39,614 | 40,034 | +1.1% |
| efts | Public providers | 233,206 | 237,450 | +1.8% |
| efts | Total | 275,468 | 283,394 | +2.9% |
| headcount | Domestic | 322,078 | 313,000 | -2.8% |
| headcount | Domestic, PTE | 50,610 | 47,563 | -6.0% |
| headcount | Domestic, public | 280,980 | 279,512 | -0.5% |
| headcount | International | 82,390 | 72,241 | -12.3% |
| headcount | International, PTE | 16,315 | 14,114 | -13.5% |
| headcount | International, public | 63,606 | 55,844 | -12.2% |
| headcount | Private training establishments | 60,765 | 59,466 | -2.1% |
| headcount | Public providers | 334,305 | 334,687 | +0.1% |
| headcount | Total | 388,076 | 384,492 | -0.9% |

Treating 2020 to 2022 as missing changes the five-year forecast of total international headcount by -12%, and of EFTS for the series 'International, PTE' by +46%. How to treat the border-closure years is a modelling choice, not a fact in the data. It is one more reason the final forecasts rest on the naive model, which needs no such choice.

