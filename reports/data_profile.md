# Data profile

Source: Ministry of Education, Education Counts, tertiary participation tables (CC BY 4.0). See README for full citations.

## Source files

| table | file | sha256 |
| :--- | :--- | :--- |
| headcount | provider-based-enrolments-2025.xlsx | 6ef03ceecf65fe84... |
| efts | Provider-based-equivalent-full-time-students-2025-v2.xlsx | b3d8b60206726f74... |
| participation | Participation-rates-2003-2025.xlsx | f1fd737c28fbc2a7... |

Headcount comes from table ENR.2 and EFTS from table EFT.1. Both give public providers and all providers. Private training establishments (PTEs) are the difference, so the hierarchy starts in 1999, the first year PTEs were collected.

The Ministry rounds every published count to the nearest 5. The largest gap between domestic plus international and the published total is 5 for headcount and 5 for EFTS, which is within rounding. A derived PTE value carries up to 5 of rounding error, which is tiny next to year-to-year change.

## Levels

**Students (headcount)**

| year | total | domestic | international | international_share | pte_share |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1999 | 306,165 | 294,425 | 11,740 | 3.8% | 12.5% |
| 2005 | 499,510 | 451,825 | 47,685 | 9.5% | 13.8% |
| 2010 | 463,675 | 417,675 | 46,000 | 9.9% | 14.4% |
| 2015 | 419,600 | 357,910 | 61,690 | 14.7% | 16.5% |
| 2019 | 389,055 | 328,015 | 61,040 | 15.7% | 13.7% |
| 2022 | 377,680 | 343,770 | 33,910 | 9.0% | 12.7% |
| 2025 | 395,095 | 335,205 | 59,890 | 15.2% | 15.8% |

**EFTS**

| year | total | domestic | international | international_share | pte_share |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1999 | 189,630 | 180,940 | 8,690 | 4.6% | 11.0% |
| 2005 | 280,305 | 242,505 | 37,800 | 13.5% | 14.7% |
| 2010 | 285,160 | 254,245 | 30,915 | 10.8% | 15.0% |
| 2015 | 276,235 | 233,335 | 42,900 | 15.5% | 15.9% |
| 2019 | 258,805 | 215,565 | 43,240 | 16.7% | 13.2% |
| 2022 | 241,735 | 218,330 | 23,405 | 9.7% | 12.2% |
| 2025 | 264,660 | 220,300 | 44,360 | 16.8% | 14.5% |

## What the history shows

- Domestic headcount peaked in 2005 at 451,825 and was 335,205 in 2025, a fall of 26%. Domestic EFTS fell by 13% from its 2010 peak.
- International headcount fell from 61,040 in 2019 to 33,910 in 2022, during the border closure. By 2025 it was back to 98% of the 2019 level (EFTS: 103%).
- Annual change is dominated by breaks, not trends: the rise to 2005, the fall in 2011, the border closure in 2020 to 2022 and a one-year domestic rise in 2021. This matters for forecasting, because a model that extrapolates a recent trend is extrapolating something that has repeatedly reversed.

![Domestic and international enrolments](figures/history.png)

## Study load: EFTS per student

EFTS divided by headcount is the average study load. International students study closer to full time than domestic students, so they matter more for teaching load and fee income than their headcount suggests.

| year | domestic | international | total |
| ---: | ---: | ---: | ---: |
| 1999 | 0.61 | 0.74 | 0.62 |
| 2005 | 0.54 | 0.79 | 0.56 |
| 2010 | 0.61 | 0.67 | 0.61 |
| 2015 | 0.65 | 0.70 | 0.66 |
| 2019 | 0.66 | 0.71 | 0.67 |
| 2022 | 0.64 | 0.69 | 0.64 |
| 2025 | 0.66 | 0.74 | 0.67 |

## Why domestic enrolment fell: participation by age

Participation rate is the share of each age group enrolled at a tertiary provider at any time in the year (domestic students, formal qualifications, tertiary providers only, so the numerator matches the enrolment tables).

| age group | 2003 | 2010 | 2019 | 2025 | change 2010-2025 (pp) | relative change 2010-2025 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Under 18 years | 6.1% | 5.1% | 6.1% | 5.5% | +0.5 | +10% |
| 18-19 years | 36.1% | 40.4% | 34.9% | 34.3% | -6.1 | -15% |
| 20-24 years | 35.4% | 39.3% | 30.9% | 31.3% | -8.1 | -21% |
| 25-39 years | 16.6% | 14.7% | 9.2% | 8.9% | -5.8 | -40% |
| 40 years & over | 6.7% | 5.8% | 3.1% | 2.9% | -2.9 | -50% |
| Total | 13.0% | 12.2% | 8.2% | 7.8% | -4.4 | -36% |

From 2010 to 2025, participation fell in every age group from 18 up. School-leaver ages lost the most percentage points (-8.1 to -6.1), but in relative terms the fall was steepest among adults: 40% at 25 to 39 and 50% at 40 and over, against 15% to 21% at 18 to 24. Adult and returning learners have largely left formal provider-based study, while the school-leaver pipeline has thinned more gently. The two groups respond to different drivers (the labour market and funding rules for adults; school achievement and cohort size for school leavers), so a single trend line for domestic enrolment hides two different processes.

![Participation by age](figures/participation.png)

