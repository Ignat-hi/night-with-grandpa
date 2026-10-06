import json, os
d=json.load(open(r"_staging\audio\w6_tree_content.json",encoding="utf-8"))
a={r["asset"]:r for r in d["714"]}; b={r["asset"]:r for r in d["dcfix"]}
names=list(a.keys())
print("| # | asset | kind | 714 ch | dcfix ch | 714 tp dBTP | dcfix tp dBTP | 714 rms | dcfix rms | worst |")
print("|---|---|---|---|---|---|---|---|---|---|")
disc=[]
for i,n in enumerate(names,1):
    x,y=a[n],b[n]
    worst="714" if x["tp_dbtp"]>y["tp_dbtp"] else "dcfix"
    if abs(x["tp_dbtp"]-y["tp_dbtp"])>3.0: disc.append((n,x["tp_dbtp"],y["tp_dbtp"]))
    print("| %d | %s | %s | %s | %s | %7.2f | %7.2f | %7.2f | %7.2f | %s |"%(i,n,x["kind"],x["ch"],y["ch"],x["tp_dbtp"],y["tp_dbtp"],x["rms_dbfs"],y["rms_dbfs"],worst))
print()
print("mean tp  714=%.2f  dcfix=%.2f"%(sum(a[n]["tp_dbtp"] for n in names)/len(names), sum(b[n]["tp_dbtp"] for n in names)/len(names)))
print("max  tp  714=%.2f  dcfix=%.2f"%(max(a[n]["tp_dbtp"] for n in names), max(b[n]["tp_dbtp"] for n in names)))
print("min  tp  714=%.2f  dcfix=%.2f"%(min(a[n]["tp_dbtp"] for n in names), min(b[n]["tp_dbtp"] for n in names)))
mono714=[n for n in names if a[n]["ch"]==1 and b[n]["ch"]==2]
print("\n714 folded to mono, dcfix kept stereo: %d files"%len(mono714))
for n in mono714: print("   ",n)
print("\nTP differences >3 dB between trees: %d"%len(disc))
for n,p,q in disc: print("   %-22s 714=%.2f dcfix=%.2f"%(n,p,q))
