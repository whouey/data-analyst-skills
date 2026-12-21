import sys, pandas as pd
src, dst = sys.argv[1], sys.argv[2]
sheets = pd.read_excel(src, sheet_name=None, dtype={"Invoice": str, "StockCode": str})
df = pd.concat(sheets.values(), ignore_index=True)
df.to_csv(dst, index=False)
print(len(df), df["InvoiceDate"].min(), df["InvoiceDate"].max())
