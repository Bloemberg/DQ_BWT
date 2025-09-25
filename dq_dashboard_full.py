import pandas as pd
import json
import matplotlib.pyplot as plt

# === 1. JSON inladen ===
with open("dq_results.json", "r", encoding="utf-8") as f:
    dq_results = json.load(f)

stats = dq_results["statistics"]
print("=== DQ Summary ===")
print(f"Totaal checks: {stats['evaluated_expectations']}")
print(f"Geslaagd: {stats['successful_expectations']}")
print(f"Mislukt: {stats['unsuccessful_expectations']}")
print(f"Success rate: {stats['success_percent']:.1f}%")

# Per expectation overzicht
summary_records = []
for r in dq_results["results"]:
    summary_records.append({
        "expectation": r["expectation_config"]["expectation_type"],
        "column": r["expectation_config"]["kwargs"].get("column", ""),
        "success": r["success"],
        "unexpected_percent": r["result"].get("unexpected_percent", 0),
        "unexpected_count": r["result"].get("unexpected_count", 0),
        "element_count": r["result"].get("element_count", 0)
    })
df_summary = pd.DataFrame(summary_records)

# Extra analyse: sorteer op meest falende regels
df_sorted = df_summary.sort_values(by="unexpected_percent", ascending=False)

# === 2. CSV inladen met cel-issues ===
try:
    df_cells = pd.read_csv("dq_cell_issues.csv")
except FileNotFoundError:
    df_cells = pd.DataFrame()
    print("Let op: dq_cell_issues.csv niet gevonden, alleen summary beschikbaar.")

# === 3. Visualisatie ===
plt.figure(figsize=(5,4))
plt.bar(["Geslaagd", "Mislukt"], 
        [stats["successful_expectations"], stats["unsuccessful_expectations"]],
        color=["green", "red"])
plt.title(f"DQ Monitor - {stats['success_percent']:.1f}% success rate")
plt.ylabel("Aantal checks")
plt.tight_layout()
plt.show()

# Toon tabellen in console
print("\n=== Per expectation (unsorted) ===")
print(df_summary)

print("\n=== Top falende expectations ===")
print(df_sorted.head(10))

if not df_cells.empty:
    print("\n=== Voorbeeld foute records (eerste 20) ===")
    print(df_cells.head(20))

# === 4. Export naar Excel-dashboard ===
with pd.ExcelWriter("dq_report.xlsx", engine="xlsxwriter") as writer:
    df_summary.to_excel(writer, sheet_name="Summary", index=False)
    df_sorted.to_excel(writer, sheet_name="TopFailures", index=False)
    if not df_cells.empty:
        df_cells.to_excel(writer, sheet_name="CellIssues", index=False)

print("Excel-dashboard gegenereerd: dq_report.xlsx")
