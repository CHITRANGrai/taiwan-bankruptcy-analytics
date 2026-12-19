# Taiwan balance sheet review | Power BI

Author: Chitrang

Open [Taiwan.pbix](Taiwan.pbix) in Power BI Desktop. The data snapshot is embedded. No refresh or sign-in is required to explore it locally.

1999–2009   /   Published scores in source units, not percentages. Quartiles and median splits use the full sample.

- **Executive Summary**: filter the four cards and two charts using the three dropdowns. Select a chart mark to cross-filter.
- **Deep Dive**: compare the distributions and use the segment table to inspect the underlying groups.
- **Details**: filter and sort individual records. Filters are local to each page.

## Validation

Saved with Power BI Desktop and reopened as a PBIX. Checked all three page views, the embedded model, and 12 DAX measures against independent aggregations of the analysis records, overall and in each of 3 dimension filters. Filter definitions, DAX queries and expected results are in [checks.json](checks.json). Displayed values can be rounded.

SHA-256: `77bab2f8168189d3cb8ef5f60b908ac8442299a036ce623582a4f9e750f89b4e`

## Measures and full-sample values

- **Bankruptcy rate**: `AVERAGE(Activity[Bankruptcy flag])` — 0.032263
- **Companies**: `COUNTROWS(Activity)` — 6,819
- **Bankruptcies**: `SUM(Activity[Bankruptcy flag])` — 220
- **Median debt**: `MEDIAN(Activity[Debt score])` — 0.111407
- **Median ROA**: `MEDIAN(Activity[ROA score])` — 0.502706
- **Median income score**: `MEDIAN(Activity[Income score])` — 0.810619
- **Above median debt**: `SUM(Activity[High debt flag])` — 3,409
- **High debt share**: `AVERAGE(Activity[High debt flag])` — 0.499927
- **Average debt**: `AVERAGE(Activity[Debt score])` — 0.113177
- **Average income score**: `AVERAGE(Activity[Income score])` — 0.80776
- **Minimum ROA**: `MIN(Activity[ROA score])` — 0
- **Maximum ROA**: `MAX(Activity[ROA score])` — 1

## Editable project

The [Taiwan.pbip](Taiwan.pbip) here is the source for this report. The original scaffold one directory up is separate. The csv folder is a snapshot. To refresh on another computer, update the local File.Contents paths in Power Query or the source TMDL tables to that folder, then use Home → Refresh. Rebuilding the repository's original analysis does not overwrite this release.
