import json,sys,os
base=sys.argv[1]
# 只看規範標記的檢查，加上題目沒要求、只有規範要求的雙語與深色（B、D）
MARK={"M3","M5","M6","L1","G2","B1","B2","B3","D1","D2"}
sc=[("telco-churn","電信客戶流失","decision-memo","manager"),("online-retail","線上零售年度摘要","one-pager","exec"),("bike-sharing","共享單車保養排程","decision-memo","manager"),("tw-tourism","觀光遊憩據點遊客","one-pager","manager")]
out=[]
for d,name,doc,rd in sc:
  row={"id":d,"name":name,"doc":doc,"reader":rd,"arms":{}}
  for arm in ("bare","spec"):
    runs=[]
    for i in (1,2):
      v=list(json.load(open(f"{base}/{d}/reports/check-{arm}-{i}.json")).values())[0]
      app=[c for c in v if c["status"] in("pass","fail","warn")]
      p=sum(c["status"]=="pass" for c in app); f=[c["id"] for c in app if c["status"]=="fail"]
      vis=[c for c in app if c["id"] not in MARK]
      runs.append({"pass":p,"applicable":len(app),"fails":f,"visible_pass":sum(c["status"]=="pass" for c in vis),"visible_applicable":len(vis)})
    c=json.load(open(f"{base}/{d}/reports/compare-{arm}.json"))
    row["arms"][arm]={"runs":runs,"differ":c["differ"],"total":c["total"]}
  out.append(row)
json.dump(out,open(f"{base}/summary.json","w"),ensure_ascii=False,indent=1)
for r in out:
  for arm,a in r["arms"].items():
    print(r["id"],arm,[f'{x["pass"]}/{x["applicable"]} vis {x["visible_pass"]}/{x["visible_applicable"]}' for x in a["runs"]],"differ",a["differ"],[x["fails"] for x in a["runs"]] if arm=="spec" else "")
