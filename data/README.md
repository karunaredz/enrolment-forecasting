# Data

The source workbooks are not committed. Download them from the Ministry of Education's
Education Counts site and save them in `data/raw/` with their original names.

Page: [Tertiary participation](https://www.educationcounts.govt.nz/statistics/tertiary-participation)

| Link name on the page | Saved as | Size |
| :--- | :--- | ---: |
| Provider-based enrolments | `provider-based-enrolments-2025.xlsx` | about 1.5 MB |
| Provider-based equivalent full-time students (EFTS) | `Provider-based-equivalent-full-time-students-2025-v2.xlsx` | about 1.3 MB |
| Participation rates | `Participation-rates-2003-2025.xlsx` | about 8.4 MB |

Download through a web browser. The site blocks scripted downloads, so `curl` and
`wget` save a small web page instead of the workbook. If a file is only a few kilobytes,
it is that page, not the data.

The reader matches file names by pattern and ignores case, so a later release (for
example `...-2026.xlsx` or a `-v3` reissue) works without code changes. `efc ingest`
records each file's SHA-256 in `data/processed/manifest.json`, and the data profile
report prints the start of each hash, so any result can be traced to the exact
workbook it came from.

## Tables used

| Workbook | Sheet | Content |
| :--- | :--- | :--- |
| Provider-based enrolments | ENR.2 | Students in formal tertiary education, 1965 to 2025, domestic and international, public providers and all providers |
| Provider-based EFTS | EFT.1 | EFTS in formal tertiary education, 1994 to 2025, same breakdown |
| Participation rates | ppn rate 1 | Domestic participation rates by subsector, level, ethnic group, age group and gender, 2003 to 2025 |

## Definitions that matter

These come from the notes in the workbooks.

- **Enrolled student**: enrolled at any time in the year in a formal qualification of more
  than 0.03 EFTS (more than one week full time). Before 1994 the count was taken at
  31 July, so earlier years are not comparable; this project starts in 1999.
- **EFTS**: one equivalent full-time student is the study load of one student enrolled
  full time for a year.
- **International**: without New Zealand or Australian citizenship or permanent
  residence. Students studying offshore at a New Zealand provider count as international.
- **Private training establishments**: collected from 1999. Only those with Student
  Achievement Component funding, student loans or allowances, or Youth Guarantee
  programmes are included.
- **Rounding**: every count is rounded to the nearest 5, so parts may not add exactly to
  totals.
- **Revisions**: tables are revised and may differ from earlier releases.

## Licence and citation

Ministry of Education material on Education Counts is Crown copyright, licensed for
re-use under the Creative Commons Attribution 4.0 International licence unless stated
otherwise ([Copyright, Legal and Privacy](https://www.educationcounts.govt.nz/help/privacy)).
Cite as:

> Ministry of Education. (2026). *Provider-based enrolments* [Data set]. Education Counts.
> https://www.educationcounts.govt.nz/statistics/tertiary-participation

> Ministry of Education. (2026). *Provider-based equivalent full-time students (EFTS)*
> [Data set]. Education Counts.
> https://www.educationcounts.govt.nz/statistics/tertiary-participation

> Ministry of Education. (2026). *Participation rates 2003-2025* [Data set]. Education
> Counts. https://www.educationcounts.govt.nz/statistics/tertiary-participation

This repository changes the data only by reshaping it and by deriving PTE values as all
providers minus public providers. It does not imply endorsement by the Ministry.
