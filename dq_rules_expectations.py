import pandas as pd
from great_expectations.dataset import PandasDataset
import csv
import json

# === Stap 1. Dataset inlezen ===
df = pd.read_csv("dataset.csv", encoding="latin1", sep=";")

# Zet datumkolommen naar string (voor format-checks)
for col in ["Einddatum", "Einddatum gepland", "Startdatum", "Uiterlijke einddatum"]:
    if col in df.columns:
        df[col] = df[col].astype(str)

# Maak hulpkolommen met datetime (voor vergelijkingen)
df["Startdatum_dt"] = pd.to_datetime(df["Startdatum"], format="%d-%m-%Y", errors="coerce")
df["Einddatum_dt"] = pd.to_datetime(df["Einddatum"], format="%d-%m-%Y", errors="coerce")
df["Einddatum_gepland_dt"] = pd.to_datetime(df["Einddatum gepland"], format="%d-%m-%Y", errors="coerce")
df["Uiterlijke_einddatum_dt"] = pd.to_datetime(df["Uiterlijke einddatum"], format="%d-%m-%Y", errors="coerce")

# Hulpkolommen voor pair checks
df["Check_Einddatum_gt_Startdatum"] = df["Einddatum_dt"] > df["Startdatum_dt"]
df["Check_Start_lt_Einddatum"] = df["Startdatum_dt"] < df["Einddatum_dt"]
df["Check_Start_lt_EinddatumGepland"] = df["Startdatum_dt"] < df["Einddatum_gepland_dt"]
df["Check_Start_lt_Uiterlijk"] = df["Startdatum_dt"] < df["Uiterlijke_einddatum_dt"]
df["Check_Uiterlijk_gt_Startdatum"] = df["Uiterlijke_einddatum_dt"] > df["Startdatum_dt"]

# === Stap 2. Wrap in Great Expectations ===
dataset = PandasDataset(df)

# === Stap 3. Expectations ===
dataset.expect_table_row_count_to_be_between(min_value=1, result_format="COMPLETE")

# Einddatum
dataset.expect_column_values_to_not_be_null("Einddatum", result_format="COMPLETE")
dataset.expect_column_values_to_be_in_set("Check_Einddatum_gt_Startdatum", [True], result_format="COMPLETE")
dataset.expect_column_values_to_match_strftime_format("Einddatum", "%d-%m-%Y", result_format="COMPLETE")

# Einddatum gepland
dataset.expect_column_values_to_not_be_null("Einddatum gepland", result_format="COMPLETE")
dataset.expect_column_values_to_match_strftime_format("Einddatum gepland", "%d-%m-%Y", result_format="COMPLETE")

# Startdatum
dataset.expect_column_values_to_not_be_null("Startdatum", result_format="COMPLETE")
dataset.expect_column_values_to_be_in_set("Check_Start_lt_Einddatum", [True], result_format="COMPLETE")
dataset.expect_column_values_to_be_in_set("Check_Start_lt_EinddatumGepland", [True], result_format="COMPLETE")
dataset.expect_column_values_to_be_in_set("Check_Start_lt_Uiterlijk", [True], result_format="COMPLETE")
dataset.expect_column_values_to_match_strftime_format("Startdatum", "%d-%m-%Y", result_format="COMPLETE")

# Uiterlijke einddatum
dataset.expect_column_values_to_not_be_null("Uiterlijke einddatum", result_format="COMPLETE")
dataset.expect_column_values_to_be_in_set("Check_Uiterlijk_gt_Startdatum", [True], result_format="COMPLETE")
dataset.expect_column_values_to_match_strftime_format("Uiterlijke einddatum", "%d-%m-%Y", result_format="COMPLETE")

# Zaaknummer
dataset.expect_column_values_to_not_be_null("Zaaknummer", result_format="COMPLETE")
dataset.expect_column_values_to_be_unique("Zaaknummer", result_format="COMPLETE")
dataset.expect_column_values_to_match_regex("Zaaknummer", r"^Z\\d{4}-\\d{6}$", result_format="COMPLETE")

# Zaakomschrijving
dataset.expect_column_values_to_not_be_null("Zaakomschrijving", result_format="COMPLETE")

# Zaakstatus
dataset.expect_column_values_to_not_be_null("Zaakstatus", result_format="COMPLETE")
dataset.expect_column_values_to_be_in_set(
    "Zaakstatus",
    ["Aanvaard", "Zaak afgerond", "In behandeling", "Afgewezen"],
    result_format="COMPLETE"
)

# Zaaktype
dataset.expect_column_values_to_not_be_null("Zaaktype", result_format="COMPLETE")
dataset.expect_column_values_to_be_in_set(
    "Zaaktype",
    ["Aanvraag beschikking behandelen", "Bezwaar", "Beroep"],
    result_format="COMPLETE"
)

# === Stap 4. Validatie uitvoeren ===
results = dataset.validate()

# === Stap 5. Output opslaan ===
with open("dq_results.json", "w", encoding="utf-8") as f:
    json.dump(results.to_json_dict(), f, ensure_ascii=False, indent=2)

summary = []
cell_issues = []

for res in results["results"]:
    expectation = res["expectation_config"]["expectation_type"]
    column = res["expectation_config"]["kwargs"].get("column", "")
    success = res["success"]
    unexpected_percent = res["result"].get("unexpected_percent", "")
    summary.append({
        "expectation": expectation,
        "column": column,
        "success": success,
        "unexpected_percent": unexpected_percent
    })

    # Celproblemen verzamelen
    unexpected_indices = res["result"].get("unexpected_index_list", [])
    unexpected_values = res["result"].get("unexpected_list", [])
    for idx, value in zip(unexpected_indices, unexpected_values):
        cell_issues.append({
            "row_index": idx,
            "column": column,
            "expectation": expectation,
            "unexpected_value": value
        })

with open("dq_results_summary.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=["expectation", "column", "success", "unexpected_percent"])
    writer.writeheader()
    writer.writerows(summary)

with open("dq_cell_issues.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=["row_index", "column", "expectation", "unexpected_value"])
    writer.writeheader()
    writer.writerows(cell_issues)

print("DQ resultaten opgeslagen als dq_results.json")
print("DQ samenvatting opgeslagen als dq_results_summary.csv")
print("DQ celproblemen opgeslagen als dq_cell_issues.csv")

#