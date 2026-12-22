# Method

This note sets out what was done and why. The numbers it refers to are in `reports/`.

## 1. Question

How many students, and how many EFTS, will New Zealand's formal tertiary providers have
over the next five years, by residency and provider type? And how sure can we be?

A planning office needs three things from such a forecast: a central value, an honest
range, and figures that add up (domestic plus international equals the total). The
design below is built around those three needs.

## 2. Data and hierarchy

Annual counts from 1999 to 2025 (27 years), from tables ENR.2 and EFT.1 of the Ministry
of Education's tertiary participation workbooks. Four bottom-level series are formed:
domestic and international students at public providers and at private training
establishments (PTEs). PTE values are all providers minus public providers.

The bottom series add up along two paths: by residency (domestic, international) and by
provider type (public, PTE). With the total, that gives nine series. This is a grouped
structure, written as all nine series = S × the four bottom series, where S is a 9 × 4
summing matrix.

Two data facts shape the analysis:

- Counts are rounded to the nearest 5. The largest additivity gap in the published tables
  is 5, so rounding is negligible next to annual change.
- Finer breakdowns (subsector by qualification level) start only in 2016. Ten annual
  points cannot support an honest five-year backtest, so they are not forecast here.

## 3. Candidate models

All models are fitted to log counts, which keeps forecasts positive and treats change as
proportional. The back-transformed forecast exp(mean of log) is the median, not the mean;
this is stated wherever forecasts are reported.

| Model | Description |
| :--- | :--- |
| Naive | Next year equals this year (random walk). The benchmark. |
| Drift | Random walk with the average historical log change. |
| ETS | Exponential smoothing in state-space form (Hyndman et al., 2002): level only, additive trend or damped trend (Gardner and McKenzie, 1985), chosen by AICc (Hurvich and Tsai, 1989). |
| ARIMA | ARIMA(p,1,q), p and q in {0, 1}, with or without drift, chosen by AICc. |
| ARIMA, 2020-22 missing | As ARIMA, with 2020 to 2022 set to missing so the Kalman filter skips them. |
| Combination | Equal-weight mean of ETS, ARIMA and drift on the log scale (Bates and Granger, 1969); interval bounds averaged likewise (Lichtendahl et al., 2013). |

Models come from statsmodels (Seabold and Perktold, 2010). The candidate set is small on
purpose: with at most 27 points per series, a large search would find a winner by chance.

## 4. Evaluation design

**Rolling origin.** For each origin t from 2008 to 2024, every model is fitted to 1999
to t and forecasts t+1 to t+5 (Tashman, 2000). This gives 17 origins and up to 675
scored forecasts per model and measure.

**Accuracy.** Mean absolute scaled error, MASE (Hyndman and Koehler, 2006): the absolute
error divided by the mean absolute one-year change in that origin's training window. It
is scale-free, so the international PTE series and the national total count equally, and
it has no division-by-zero problem. MAPE is shown alongside because it is easier to
explain to non-specialists.

**Calibration.** For 80% and 95% intervals: coverage, and the interval score of Gneiting
and Raftery (2007), a proper scoring rule that rewards narrow intervals and penalises
misses. Interval scores are divided by the same scale as MASE.

**Selection without look-ahead.** A backtest that picks the best model using all its
own results reports an optimistic error. So selection is itself backtested: at origin t,
the chosen model is the one with the lowest MASE on forecasts whose target year is at or
before t. Two policies are tested: one choice per series, and one choice per measure.

**Formal comparison.** Each method's scaled errors are compared with the naive model's
using the Diebold-Mariano test (Diebold and Mariano, 1995) with the small-sample
correction of Harvey, Leybourne and Newbold (1997), at horizons 1 and 3. The long-run
variance uses autocovariances up to lag h - 1, because h-step errors from consecutive
origins overlap. p-values are adjusted across the nine series with Holm's method (Holm,
1979).

**COVID.** Two checks. First, accuracy is recomputed without target years 2020 to 2022.
Second, the ARIMA variant with those years treated as missing shows how much forecasts
depend on that choice.

## 5. Reconciliation

Independent forecasts of nine series need not add up. Reconciliation maps base forecasts
ŷ to coherent forecasts ỹ = S G ŷ, with G = (S' W⁻¹ S)⁻¹ S' W⁻¹. Four choices of W are
compared:

| Method | W |
| :--- | :--- |
| Bottom-up | G takes the four bottom forecasts only |
| OLS | identity (Hyndman et al., 2011) |
| WLS | diag(S 1), structural scaling (Athanasopoulos et al., 2017) |
| MinT | shrinkage estimate of the one-step error covariance (Wickramasuriya, Athanasopoulos and Hyndman, 2019; Schäfer and Strimmer, 2005) |

Reconciliation is tested on per-series selections, where base forecasts disagree most.
The method with the lowest MASE averaged over all nine series and both measures is used.
Reconciled forecasts keep their base model's relative interval width: bounds are
multiplied by the ratio of reconciled to base point forecast.

## 6. Prediction intervals

Two kinds of interval are compared on the same forecasts:

- **Model-based**: the model's own interval.
- **Empirical**: the base forecast times exp(quantiles of earlier log errors at the same
  horizon) (Williams and Goodman, 1971). At each origin only errors whose target year is
  already known are used, and at least 8 are required.

The kind with the lower mean interval score is used for the final forecasts.

## 7. Results in brief

See `reports/backtest.md` for every table.

1. The naive forecast has the lowest MASE for both measures, with all target years and
   without the COVID years. At one year ahead its MASE is below 1.
2. No method is significantly better than naive on any series at horizon 1 or 3 after
   Holm adjustment. The random walk with drift is significantly worse on several series.
3. Choosing a model per series is worse than one choice per measure, which is in turn
   close to naive. With at most 17 scored origins per series, per-series winners are
   mostly noise.
4. OLS reconciliation helps EFTS and barely changes headcount. MinT does not help: a 9 × 9
   covariance estimated from 9 to 26 annual residuals is too noisy, even with shrinkage.
5. Model-based intervals are slightly conservative (about 90% coverage at the 80% level).
   Empirical intervals fail badly (about 50% at 80%), because early errors come from
   calmer years and cannot anticipate the next break.

The final forecasts therefore use the naive model for every series, OLS reconciliation
(which leaves the already-coherent naive forecasts unchanged) and model-based intervals.

## 8. Why the naive model wins, and what would beat it

Annual enrolment moves in breaks, not trends: policy and funding changes, the labour
market, and the border closure. A trend model fitted before a break extrapolates the old
direction just as it reverses. The naive model makes no such bet, so its errors are
smaller. This matches a long-standing result in forecasting: on short, noisy annual
series, simple methods are hard to beat.

The participation analysis in `reports/data_profile.md` points to what could beat it.
Domestic enrolment is two processes: school leavers, whose numbers follow cohort size and
school achievement, and adults, who respond to the labour market and funding rules.
Models with those drivers (population projections by age, school-leaver counts,
unemployment, visa approvals for international students) could add real information.
They need data from other agencies and are left for later work.

## 9. Limitations

- 27 annual points per series. Every conclusion here has wide uncertainty.
- PTE coverage depends on funding rules (see `data/README.md`), so PTE series can shift
  for administrative reasons.
- Tables are revised between releases. A new release can change past values, and so the
  backtest.
- The intervals describe the uncertainty seen from 2008 to 2024. A shock larger than any
  in that period, such as a new border closure, would fall outside them.

## References

Athanasopoulos, G., Hyndman, R. J., Kourentzes, N., & Petropoulos, F. (2017). Forecasting
with temporal hierarchies. *European Journal of Operational Research*, 262(1), 60–74.
https://doi.org/10.1016/j.ejor.2017.02.046

Bates, J. M., & Granger, C. W. J. (1969). The combination of forecasts. *Journal of the
Operational Research Society*, 20(4), 451–468. https://doi.org/10.1057/jors.1969.103

Diebold, F. X., & Mariano, R. S. (1995). Comparing predictive accuracy. *Journal of
Business & Economic Statistics*, 13(3), 253–263.
https://doi.org/10.1080/07350015.1995.10524599

Gardner, E. S., Jr., & McKenzie, E. (1985). Forecasting trends in time series.
*Management Science*, 31(10), 1237–1246. https://doi.org/10.1287/mnsc.31.10.1237

Gneiting, T., & Raftery, A. E. (2007). Strictly proper scoring rules, prediction, and
estimation. *Journal of the American Statistical Association*, 102(477), 359–378.
https://doi.org/10.1198/016214506000001437

Harvey, D., Leybourne, S., & Newbold, P. (1997). Testing the equality of prediction mean
squared errors. *International Journal of Forecasting*, 13(2), 281–291.
https://doi.org/10.1016/S0169-2070(96)00719-4

Holm, S. (1979). A simple sequentially rejective multiple test procedure. *Scandinavian
Journal of Statistics*, 6(2), 65–70.

Hurvich, C. M., & Tsai, C.-L. (1989). Regression and time series model selection in small
samples. *Biometrika*, 76(2), 297–307. https://doi.org/10.1093/biomet/76.2.297

Hyndman, R. J., Ahmed, R. A., Athanasopoulos, G., & Shang, H. L. (2011). Optimal
combination forecasts for hierarchical time series. *Computational Statistics & Data
Analysis*, 55(9), 2579–2589. https://doi.org/10.1016/j.csda.2011.03.006

Hyndman, R. J., & Athanasopoulos, G. (2021). *Forecasting: Principles and practice*
(3rd ed.). OTexts. https://otexts.com/fpp3/

Hyndman, R. J., & Koehler, A. B. (2006). Another look at measures of forecast accuracy.
*International Journal of Forecasting*, 22(4), 679–688.
https://doi.org/10.1016/j.ijforecast.2006.03.001

Hyndman, R. J., Koehler, A. B., Snyder, R. D., & Grose, S. (2002). A state space framework
for automatic forecasting using exponential smoothing methods. *International Journal of
Forecasting*, 18(3), 439–454. https://doi.org/10.1016/S0169-2070(01)00110-8

Lichtendahl, K. C., Jr., Grushka-Cockayne, Y., & Winkler, R. L. (2013). Is it better to
average probabilities or quantiles? *Management Science*, 59(7), 1594–1611.
https://doi.org/10.1287/mnsc.1120.1667

Schäfer, J., & Strimmer, K. (2005). A shrinkage approach to large-scale covariance matrix
estimation and implications for functional genomics. *Statistical Applications in
Genetics and Molecular Biology*, 4(1). https://doi.org/10.2202/1544-6115.1175

Seabold, S., & Perktold, J. (2010). Statsmodels: Econometric and statistical modeling
with Python. In *Proceedings of the 9th Python in Science Conference* (pp. 92–96).
https://doi.org/10.25080/Majora-92bf1922-011

Tashman, L. J. (2000). Out-of-sample tests of forecasting accuracy: An analysis and
review. *International Journal of Forecasting*, 16(4), 437–450.
https://doi.org/10.1016/S0169-2070(00)00065-0

Wickramasuriya, S. L., Athanasopoulos, G., & Hyndman, R. J. (2019). Optimal forecast
reconciliation for hierarchical and grouped time series through trace minimization.
*Journal of the American Statistical Association*, 114(526), 804–819.
https://doi.org/10.1080/01621459.2018.1448825

Williams, W. H., & Goodman, M. L. (1971). A simple method for the construction of
empirical confidence limits for economic forecasts. *Journal of the American Statistical
Association*, 66(336), 752–754. https://doi.org/10.1080/01621459.1971.10482340
