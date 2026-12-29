import sqlite3
import pandas as pd

df = pd.read_csv("upi_clean.csv")
con = sqlite3.connect("upi.db")
df.to_sql("upi", con, if_exists="replace", index=False)

# Check: did all rows and months load?
query = """
SELECT COUNT(*) AS total_rows,
       COUNT(DISTINCT month) AS total_months
FROM upi
"""
print(pd.read_sql(query, con))
print(len(df))

# Query 1: market share
share_query = """
SELECT month, app,
       ROUND(volume_mn * 100.0 / SUM(volume_mn) OVER (PARTITION BY month), 2) AS share_pct
FROM upi
ORDER BY month, share_pct DESC
"""
share = pd.read_sql(share_query, con)
print(share.groupby("month").head(5).to_string(index=False))
print(share.groupby("month")["share_pct"].sum())

# Query 2: share change and rank change
change_query = """
WITH s AS (
    SELECT month, app,
           volume_mn * 100.0 / SUM(volume_mn) OVER (PARTITION BY month) AS share_pct
    FROM upi
),
r AS (
    SELECT month, app, share_pct,
           RANK() OVER (PARTITION BY month ORDER BY share_pct DESC) AS rnk
    FROM s
    WHERE app <> 'Others'
)
SELECT new.app,
       ROUND(old.share_pct, 2) AS dec_share,
       ROUND(new.share_pct, 2) AS nov_share,
       ROUND(new.share_pct - old.share_pct, 2) AS change_pts,
       old.rnk - new.rnk AS places_moved_up
FROM r AS new
JOIN r AS old ON new.app = old.app
WHERE old.month = '2025-12-01'
  AND new.month = '2026-11-01'
ORDER BY change_pts DESC
"""
change = pd.read_sql(change_query, con)
print(change.head(5).to_string(index=False))
print(change.tail(5).to_string(index=False))

# Query 3: top-3 concentration
top3_query = """
WITH s AS (
    SELECT month, app,
           volume_mn * 100.0 / SUM(volume_mn) OVER (PARTITION BY month) AS share_pct
    FROM upi
),
r AS (
    SELECT month, share_pct,
           RANK() OVER (PARTITION BY month ORDER BY share_pct DESC) AS rnk
    FROM s
    WHERE app <> 'Others'
)
SELECT month, ROUND(SUM(share_pct), 2) AS top3_pct
FROM r
WHERE rnk <= 3
GROUP BY month
ORDER BY month
"""
print(pd.read_sql(top3_query, con).to_string(index=False))


growth_query = """
SELECT month, app, volume_mn,
       ROUND((volume_mn - LAG(volume_mn) OVER w) * 100.0
             / LAG(volume_mn) OVER w, 2) AS growth_pct
FROM upi
WHERE app IN ('PhonePe', 'Google Pay', 'Paytm', 'Navi')
WINDOW w AS (PARTITION BY app ORDER BY month)
ORDER BY app, month
"""
print(pd.read_sql(growth_query, con).to_string(index=False))

