# Power BI build guide

Author: Chitrang

This package is generated and NOT verified. Open `TaiwanBankruptcy.pbip` in Power BI Desktop and save a `.pbix` yourself. No `.pbix` file is included.

The file has no company date. Debt ratio % is stored on a 0 to 1 scale in the published file.

## Relationships

- fact_companies[debt_band] to dim_debt[debt_band]
- fact_companies[bankrupt] to dim_outcome[bankrupt]

## Executive Summary

Cards: Companies, Bankruptcy Rate, Bankrupt Companies, Debt Gap. Bar chart of debt band and bankruptcy rate. Slicer: debt_band.

## Deep Dive

Matrix of debt_band and outcome with companies and median debt ratio.

## Details

Table of company_id, debt_band, debt_ratio, roa, bankrupt.
