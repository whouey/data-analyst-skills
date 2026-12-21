#!/usr/bin/env sh
# IBM 電信客戶流失範例資料（IBM sample data）。
# 來源：https://github.com/IBM/telco-customer-churn-on-icp4d （repo 為 Apache-2.0，但 README 寫明授權只涵蓋程式碼，資料未另行標示授權）
# 因此本 repo 不附資料檔，請自行下載：
set -e
cd "$(dirname "$0")"
curl -fsSL -o Telco-Customer-Churn.csv \
  https://raw.githubusercontent.com/IBM/telco-customer-churn-on-icp4d/master/data/Telco-Customer-Churn.csv
echo "saved $(pwd)/Telco-Customer-Churn.csv"
