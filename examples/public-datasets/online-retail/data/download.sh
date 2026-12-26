#!/usr/bin/env sh
# Online Retail II（UCI, CC BY 4.0）。檔案大，repo 不附，執行本腳本下載並轉成 CSV。
set -e
cd "$(dirname "$0")"
curl -fsSL -o online_retail_ii.zip https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip
mkdir -p raw && unzip -oq online_retail_ii.zip -d raw
python3 convert_to_csv.py raw/online_retail_II.xlsx online_retail_II.csv
