# Data dictionary

Rows: 6,819
The published file covers Taiwan Economic Journal companies from 1999 to 2009. The file itself has no company date.
Several ratios, including Debt ratio %, are stored on a 0 to 1 scale in this file. Current Ratio is not on that scale and has a maximum of 2,750,000,000.

| Column | Type | Meaning | Blank cells |
|---|---|---|---:|
| company_id | integer | Row number in the published file. | 0 |
| Bankrupt? | integer | 1 if the company is labelled bankrupt. | 0 |
| Debt ratio % | number | Published debt ratio. | 0 |
| ROA(C) before interest and depreciation before interest | number | Published return on assets. | 0 |
| Net Income to Total Assets | number | Published net income to assets. | 0 |
| Current Ratio | number | Published current ratio. | 0 |
| debt_band | text | Above the file median debt ratio, or at or below it. | 0 |
