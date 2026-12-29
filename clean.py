from pathlib import Path
import pandas as pd

folder = Path("data/raw")
files = sorted(p for p in folder.glob("*.xlsx") if not p.name.startswith("~$"))          # find all Excel files

all_months = []                                 # an empty pile

for f in files:                                 # one file at a time
    sheet = pd.read_excel(f, header=None)       # open it as it is

    # show the total columns' titles, to check every file is the same
    titles = list(sheet.iloc[1].astype(str).str.strip())
    t = titles.index("Total")     # find where "Total" is
    print(f.stem[-8:], titles[1], "|", t, sheet.iloc[2, t], sheet.iloc[2, t + 1])

    df = sheet.iloc[3:, [1, t, t + 1]].copy()   # skip titles, keep 3 columns
    df.columns = ["app", "volume_mn", "value_cr"]

    df["app"] = df["app"].str.replace("#", "").str.strip()      # clean names
    for col in ["volume_mn", "value_cr"]:                       # text to numbers
        df[col] = pd.to_numeric(df[col].astype(str).str.replace(",", ""))

    year, month = f.stem.split("-")[-2:]        # read month from file name
    df["month"] = pd.to_datetime(year + month, format="%Y%b")

    all_months.append(df)                       # add to the pile

final = pd.concat(all_months, ignore_index=True)   # stack all 12
same_name = {
    "GooglePay": "Google Pay",
    "CheQ": "Cheq",
    "Lxme UPI": "LXME",
    "jUMMP": "Jummp",
    "zagg.money": "Zagg money",
}
final["app"] = final["app"].replace(same_name)
final.to_csv("upi_clean.csv", index=False)         # save

print(final["month"].nunique())
print(final.groupby("month")["volume_mn"].sum())


npci = {
    "2025-12-01": 21634.67,
    "2026-01-01": 21703.44,
    "2026-02-01": 20394.18,
    "2026-03-01": 22641.11,
    "2026-04-01": 22346.80,        # <-- add April here
    "2026-05-01": 23201.93,
    "2026-06-01": 22716.07,
    "2026-07-01": 23658.35,
    "2026-08-01": 24508.96,
    "2026-09-01": 24068.38,
    "2026-10-01": 25466.70,
    "2026-11-01": 24715.00,
}

mine = final.groupby("month")["volume_mn"].sum()
official = pd.Series(npci)
official.index = pd.to_datetime(official.index)

gap_pct = (official - mine) / official * 100
print(gap_pct.round(2))

dups = final.groupby(["month", "app"]).size()
print("Repeated:", dups[dups > 1])

for name in sorted(final["app"].unique(), key=str.lower):
    print(name, "->", final.loc[final["app"] == name, "month"].nunique())