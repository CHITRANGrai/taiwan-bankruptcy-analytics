"""Clean Taiwanese company ratios and write the portfolio artifacts."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table, TableStyleInfo
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "taiwan_bankruptcy.csv"
INK = "3F2A1D"


def load() -> pd.DataFrame:
    df = pd.read_csv(RAW)
    df.columns = [col.strip() for col in df.columns]
    df.insert(0, "company_id", range(1, len(df) + 1))
    df["bankrupt"] = df["Bankrupt?"].astype(int)
    df["debt_ratio"] = df["Debt ratio %"]
    df["roa"] = df["ROA(C) before interest and depreciation before interest"]
    df["net_income_assets"] = df["Net Income to Total Assets"]
    df["current_ratio"] = df["Current Ratio"]
    median = float(df["debt_ratio"].median())
    df["debt_band"] = df["debt_ratio"].gt(median).map({True: "above median debt", False: "at or below median debt"})
    return df


def insights(df: pd.DataFrame) -> dict:
    features = [col for col in df.columns if col not in {"company_id", "bankrupt", "Bankrupt?", "debt_ratio", "roa", "net_income_assets", "current_ratio", "debt_band"}][:12]
    x_train, x_test, y_train, y_test = train_test_split(df[features], df["bankrupt"], test_size=0.25, random_state=42, stratify=df["bankrupt"])
    pipe = Pipeline([("scale", StandardScaler()), ("model", LogisticRegression(max_iter=500, class_weight="balanced"))])
    pipe.fit(x_train, y_train)
    high = df[df["debt_band"] == "above median debt"]
    low = df[df["debt_band"] == "at or below median debt"]
    return {
        "rows": int(len(df)),
        "bankrupt": int(df["bankrupt"].sum()),
        "rate": float(df["bankrupt"].mean()),
        "debt_median": float(df["debt_ratio"].median()),
        "debt_bankrupt": float(df.loc[df["bankrupt"] == 1, "debt_ratio"].median()),
        "debt_ok": float(df.loc[df["bankrupt"] == 0, "debt_ratio"].median()),
        "roa_bankrupt": float(df.loc[df["bankrupt"] == 1, "roa"].median()),
        "roa_ok": float(df.loc[df["bankrupt"] == 0, "roa"].median()),
        "high_rows": int(len(high)),
        "high_rate": float(high["bankrupt"].mean()),
        "low_rows": int(len(low)),
        "low_rate": float(low["bankrupt"].mean()),
        "current_max": float(df["current_ratio"].max()),
        "model_auc": float(roc_auc_score(y_test, pipe.predict_proba(x_test)[:, 1])),
        "model_holdout_rows": int(len(y_test)),
        "model_features": features,
    }


def write_dictionary(df: pd.DataFrame) -> None:
    text = f"""# Data dictionary

Rows: {len(df):,}
The published file covers Taiwan Economic Journal companies from 1999 to 2009. The file itself has no company date.
Several ratios, including Debt ratio %, are stored on a 0 to 1 scale in this file. Current Ratio is not on that scale and has a maximum of {df['current_ratio'].max():,.0f}.

| Column | Type | Meaning | Blank cells |
|---|---|---|---:|
| company_id | integer | Row number in the published file. | 0 |
| Bankrupt? | integer | 1 if the company is labelled bankrupt. | {int(df['Bankrupt?'].isna().sum())} |
| Debt ratio % | number | Published debt ratio. | {int(df['Debt ratio %'].isna().sum())} |
| ROA(C) before interest and depreciation before interest | number | Published return on assets. | 0 |
| Net Income to Total Assets | number | Published net income to assets. | 0 |
| Current Ratio | number | Published current ratio. | 0 |
| debt_band | text | Above the file median debt ratio, or at or below it. | 0 |
"""
    (ROOT / "docs" / "data_dictionary.md").write_text(text, encoding="utf-8")


def style_header(ws, cols):
    for col in range(1, cols + 1):
        cell = ws.cell(1, col)
        cell.font = Font(name="Calibri", bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor=INK)
        cell.alignment = Alignment(vertical="center")


def write_excel(view: pd.DataFrame) -> None:
    wb = Workbook()
    wb.properties.creator = "Chitrang"
    wb.properties.lastModifiedBy = "Chitrang"
    wb.properties.title = "Taiwan bankruptcy analytics"
    cover = wb.active
    cover.title = "Cover"
    cover["A1"] = "Taiwanese company bankruptcy"
    cover["A1"].font = Font(name="Calibri", size=22, bold=True, color=INK)
    cover["A3"] = "Author: Chitrang"
    cover["A4"] = "Each row is one company. The file has no company date."
    cover["A5"] = "Pivot tables and slicers are not created by this workbook. Add them in Excel if you want them."
    cover.column_dimensions["A"].width = 96
    raw_ws = wb.create_sheet("Raw Data")
    for row in dataframe_to_rows(view, index=False, header=True):
        raw_ws.append(row)
    style_header(raw_ws, view.shape[1])
    raw_ws.add_table(Table(displayName="RawCompanies", ref=f"A1:G{len(view)+1}", tableStyleInfo=TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)))
    clean = wb.create_sheet("Cleaned Data")
    for row in dataframe_to_rows(view.drop(columns=["high_debt"]), index=False, header=True):
        clean.append(row)
    clean.cell(1, 7, "high_debt")
    style_header(clean, 7)
    median = float(view["debt_ratio"].median())
    for i in range(2, len(view) + 2):
        clean.cell(i, 7, f'=IF(C{i}>{median:.10f},1,0)')
    clean.add_table(Table(displayName="CleanCompanies", ref=f"A1:G{len(view)+1}", tableStyleInfo=TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)))
    dictionary = wb.create_sheet("Data Dictionary")
    dictionary.append(["Column", "Meaning"])
    style_header(dictionary, 2)
    for col, meaning in (("company_id", "Company row"), ("debt_ratio", "Published debt ratio"), ("bankrupt", "1 if bankrupt"), ("high_debt", "Formula: 1 when debt ratio is above the file median")):
        dictionary.append([col, meaning])
    lists = wb.create_sheet("Lists")
    bands = ["All", "above median debt", "at or below median debt"]
    for i, value in enumerate(bands, start=2):
        lists.cell(i, 1, value)
    lists.sheet_state = "hidden"
    calc = wb.create_sheet("Calculations")
    band = 'IF(Dashboard!$B$2="All",CleanCompanies[debt_band],Dashboard!$B$2)'
    match = f"(CleanCompanies[debt_band]={band})"
    calc["A5"] = "Companies"
    calc["B5"] = f"=SUMPRODUCT({match})"
    calc["A6"] = "Bankrupt"
    calc["B6"] = f"=SUMPRODUCT((CleanCompanies[bankrupt])*{match})"
    calc["A7"] = "Bankruptcy rate"
    calc["B7"] = "=IF(B5=0,NA(),B6/B5)"
    calc["B7"].number_format = "0.0%"
    dash = wb.create_sheet("Dashboard", 1)
    dash["A1"] = "Taiwan bankruptcy"
    dash["A1"].font = Font(name="Calibri", size=20, bold=True, color=INK)
    dash["A2"] = "Debt band"
    dash["B2"] = "All"
    dash["A5"] = "Companies"
    dash["B5"] = "=Calculations!B5"
    dash["A6"] = "Bankruptcy rate"
    dash["B6"] = "=Calculations!B7"
    dash["B6"].number_format = "0.0%"
    dv = DataValidation(type="list", formula1="=Lists!$A$2:$A$4", allow_blank=False)
    dash.add_data_validation(dv)
    dv.add(dash["B2"])
    dash["A9"] = "Debt band"
    dash["B9"] = "Companies"
    dash["A10"] = "above median debt"
    dash["B10"] = '=COUNTIF(CleanCompanies[debt_band],A10)'
    dash["A11"] = "at or below median debt"
    dash["B11"] = '=COUNTIF(CleanCompanies[debt_band],A11)'
    chart = BarChart()
    chart.title = "Companies by debt band"
    data = Reference(dash, min_col=2, min_row=9, max_row=11)
    cats = Reference(dash, min_col=1, min_row=10, max_row=11)
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    dash.add_chart(chart, "D9")
    dash.conditional_formatting.add("B10:B11", ColorScaleRule(start_type="min", start_color="F6EFE8", end_type="max", end_color="3F2A1D"))
    dash["A16"] = "Built by Chitrang"
    dash.column_dimensions["A"].width = 28
    dash.sheet_view.showGridLines = False
    wb.save(ROOT / "excel" / "taiwan-bankruptcy-analytics.xlsx")


def write_powerbi(view: pd.DataFrame) -> None:
    csv_dir = ROOT / "powerbi" / "csv"
    csv_dir.mkdir(parents=True, exist_ok=True)
    view.to_csv(csv_dir / "fact_companies.csv", index=False)
    bands = pd.DataFrame({"debt_band": sorted(view["debt_band"].unique())})
    bands.insert(0, "band_key", range(1, len(bands) + 1))
    bands.to_csv(csv_dir / "dim_debt.csv", index=False)
    outcome = pd.DataFrame({"bankrupt": [0, 1], "outcome": ["operating", "bankrupt"]})
    outcome.to_csv(csv_dir / "dim_outcome.csv", index=False)
    (ROOT / "powerbi" / "measures.dax").write_text("""# Taiwan bankruptcy measures
# Author: Chitrang

Companies = COUNTROWS ( fact_companies )
Bankrupt Companies = CALCULATE ( [Companies], fact_companies[bankrupt] = 1 )
Bankruptcy Rate = DIVIDE ( [Bankrupt Companies], [Companies] )
High Debt Rate = CALCULATE ( [Bankruptcy Rate], fact_companies[debt_band] = "above median debt" )
Low Debt Rate = CALCULATE ( [Bankruptcy Rate], fact_companies[debt_band] = "at or below median debt" )
Debt Gap = [High Debt Rate] - [Low Debt Rate]
Median Debt Ratio = MEDIAN ( fact_companies[debt_ratio] )
Median ROA = MEDIAN ( fact_companies[roa] )
Median Net Income to Assets = MEDIAN ( fact_companies[net_income_assets] )
Operating Companies = [Companies] - [Bankrupt Companies]
Share of Companies = DIVIDE ( [Companies], CALCULATE ( [Companies], ALLSELECTED ( fact_companies ) ) )
Debt Rank = RANKX ( ALLSELECTED ( dim_debt ), [Bankruptcy Rate], , DESC, DENSE )
High Debt Companies = CALCULATE ( [Companies], fact_companies[high_debt] = 1 )
""", encoding="utf-8")
    (ROOT / "powerbi" / "theme.json").write_text(json.dumps({"name": "Chitrang Taiwan", "dataColors": ["#3F2A1D", "#B45309", "#0F6E56", "#1D4E89", "#9B2226", "#5C4D3C"], "background": "#F7F4F1", "foreground": "#241910", "tableAccent": "#3F2A1D"}, indent=2), encoding="utf-8")
    (ROOT / "powerbi" / "TaiwanBankruptcy.pbip").write_text(json.dumps({"version": "1.0", "artifacts": [{"report": {"path": "TaiwanBankruptcy.Report"}}], "settings": {}}, indent=2), encoding="utf-8")
    report = ROOT / "powerbi" / "TaiwanBankruptcy.Report"
    model = ROOT / "powerbi" / "TaiwanBankruptcy.SemanticModel"
    (report / "definition" / "pages").mkdir(parents=True, exist_ok=True)
    (model / "definition" / "tables").mkdir(parents=True, exist_ok=True)
    (report / "definition.pbir").write_text(json.dumps({"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json", "version": "4.0", "datasetReference": {"byPath": {"path": "../TaiwanBankruptcy.SemanticModel"}}}, indent=2), encoding="utf-8")
    (model / "definition.pbism").write_text(json.dumps({"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json", "version": "4.0", "settings": {}}, indent=2), encoding="utf-8")
    (model / "definition" / "database.tmdl").write_text("database\n\tcompatibilityLevel: 1567\n\n\tmodel Model\n\t\tculture: en-US\n\t\tdefaultPowerBIDataSourceVersion: powerBI_V3\n", encoding="utf-8")
    (model / "definition" / "model.tmdl").write_text("model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\nref table fact_companies\nref table dim_debt\nref table dim_outcome\n", encoding="utf-8")

    def table_tmdl(name, columns, csv_name):
        lines = [f"table {name}", ""]
        for col, dtype in columns:
            lines += [f"\tcolumn {col}", f"\t\tdataType: {dtype}", f"\t\tsourceColumn: {col}", ""]
        path = str(csv_dir / csv_name).replace("\\", "\\\\")
        lines += [f"\tpartition {name} = m", "\t\tmode: import", "\t\tsource =", "\t\t\tlet", f'\t\t\t\tSource = Csv.Document(File.Contents("{path}"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),', "\t\t\t\tPromoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true])", "\t\t\tin", "\t\t\t\tPromoted", ""]
        return "\n".join(lines)

    (model / "definition" / "tables" / "fact_companies.tmdl").write_text(table_tmdl("fact_companies", [("company_id", "int64"), ("debt_band", "string"), ("debt_ratio", "double"), ("roa", "double"), ("net_income_assets", "double"), ("bankrupt", "int64"), ("high_debt", "int64")], "fact_companies.csv") + "\n\tmeasure Companies = COUNTROWS(fact_companies)\n\tmeasure Bankruptcy Rate = DIVIDE(CALCULATE(COUNTROWS(fact_companies), fact_companies[bankrupt] = 1), COUNTROWS(fact_companies))\n", encoding="utf-8")
    (model / "definition" / "tables" / "dim_debt.tmdl").write_text(table_tmdl("dim_debt", [("band_key", "int64"), ("debt_band", "string")], "dim_debt.csv"), encoding="utf-8")
    (model / "definition" / "tables" / "dim_outcome.tmdl").write_text(table_tmdl("dim_outcome", [("bankrupt", "int64"), ("outcome", "string")], "dim_outcome.csv"), encoding="utf-8")
    (model / "definition" / "relationships.tmdl").write_text("relationship debt\n\tfromColumn: fact_companies.debt_band\n\ttoColumn: dim_debt.debt_band\n\nrelationship outcome\n\tfromColumn: fact_companies.bankrupt\n\ttoColumn: dim_outcome.bankrupt\n", encoding="utf-8")
    pages = report / "definition" / "pages"
    (pages / "pages.json").write_text(json.dumps({"pageOrder": ["executive", "deepdive", "details"], "activePageName": "executive"}, indent=2), encoding="utf-8")
    for name, display in (("executive", "Executive Summary"), ("deepdive", "Deep Dive"), ("details", "Details")):
        page_dir = pages / name
        page_dir.mkdir(exist_ok=True)
        (page_dir / "page.json").write_text(json.dumps({"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/1.0.0/schema.json", "name": name, "displayName": display, "displayOption": "FitToPage", "height": 720, "width": 1280}, indent=2), encoding="utf-8")
    (report / "definition" / "version.json").write_text(json.dumps({"version": "2.0.0"}, indent=2), encoding="utf-8")
    (report / "definition" / "report.json").write_text(json.dumps({"themeCollection": {"baseTheme": {"name": "CY24SU10"}}}, indent=2), encoding="utf-8")
    (ROOT / "powerbi" / "BUILD_GUIDE.md").write_text("""# Power BI build guide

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
""", encoding="utf-8")


def main() -> None:
    df = load()
    info = insights(df)
    view = df[["company_id", "debt_band", "debt_ratio", "roa", "net_income_assets", "bankrupt"]].copy()
    view["high_debt"] = (view["debt_ratio"] > view["debt_ratio"].median()).astype(int)
    clean = df[["company_id", "bankrupt", "debt_ratio", "roa", "net_income_assets", "current_ratio", "debt_band"]].copy()
    clean.to_csv(ROOT / "data" / "clean" / "taiwan_companies_clean.csv", index=False)
    (ROOT / "docs" / "insights.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    write_dictionary(df)
    write_excel(view)
    write_powerbi(view)
    payload = {
        "rows": json.loads(view.to_json(orient="records")),
        "insights": {key: info[key] for key in ["rows", "bankrupt", "rate", "debt_bankrupt", "debt_ok", "roa_bankrupt", "roa_ok", "high_rate", "low_rate", "high_rows", "low_rows", "model_auc"]},
    }
    (ROOT / "dashboard" / "data" / "companies.json").write_text(json.dumps(payload), encoding="utf-8")
    print(json.dumps({k: info[k] for k in ["rows", "rate", "high_rate", "low_rate", "model_auc", "debt_bankrupt", "debt_ok"]}, indent=2))


if __name__ == "__main__":
    main()
