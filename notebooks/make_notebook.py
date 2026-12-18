"""Write and execute the Taiwan bankruptcy notebook."""
from pathlib import Path

import nbformat
from nbclient import NotebookClient
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

ROOT = Path(__file__).resolve().parents[1]
nb = new_notebook()
nb.metadata["authors"] = [{"name": "Chitrang"}]
nb.cells = [
    new_markdown_cell("""# Taiwanese company bankruptcy

Author: Chitrang

## Business problem

A credit team needs to see which published company ratios sit with a bankruptcy label. The file has no company date. Several ratios are stored on a 0 to 1 scale.

## Cleaning

Column names are stripped. Debt band is above the file median debt ratio, or at or below it."""),
    new_code_cell("""import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

raw = pd.read_csv("data/raw/taiwan_bankruptcy.csv")
raw.columns = [col.strip() for col in raw.columns]
df = pd.read_csv("data/clean/taiwan_companies_clean.csv")
print(len(df), int(df["bankrupt"].sum()), round(df["bankrupt"].mean(), 4), int(raw.isna().sum().sum()))
print(df.groupby("debt_band")["bankrupt"].agg(["count", "mean"]).round(4))
print("debt", round(df.loc[df["bankrupt"] == 1, "debt_ratio"].median(), 3), round(df.loc[df["bankrupt"] == 0, "debt_ratio"].median(), 3))
print("roa", round(df.loc[df["bankrupt"] == 1, "roa"].median(), 3), round(df.loc[df["bankrupt"] == 0, "roa"].median(), 3))
print("current max", raw["Current Ratio"].max())"""),
    new_markdown_cell("## Model\n\nThe model uses the first 12 published ratio columns. The bankruptcy label is not an input."),
    new_code_cell("""features = [col for col in raw.columns if col != "Bankrupt?"][:12]
print(features)
x_train, x_test, y_train, y_test = train_test_split(raw[features], raw["Bankrupt?"], test_size=0.25, random_state=42, stratify=raw["Bankrupt?"])
pipe = Pipeline([("scale", StandardScaler()), ("model", LogisticRegression(max_iter=500, class_weight="balanced"))])
pipe.fit(x_train, y_train)
print(len(y_test), round(roc_auc_score(y_test, pipe.predict_proba(x_test)[:, 1]), 4))"""),
    new_markdown_cell("""## Business impact

Start the review with companies above the median published debt ratio. That group has the higher bankruptcy rate. The model can rank companies. It is not a substitute for a credit review."""),
]
path = ROOT / "notebooks" / "analysis.ipynb"
nbformat.write(nb, path)
client = NotebookClient(nb, timeout=180, kernel_name="python3")
client.execute()
nbformat.write(nb, path)
print("notebook written")
