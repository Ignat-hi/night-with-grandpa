import re, json, os
groups = {}
for g in ("music","sfx_b1","sfx_b2"):
    p = rf"E:\GNight\Audio\REAPER\gn_mix_{g}_2026-09-28.rpp"
    txt = open(p, encoding="utf-8", errors="replace").read()
    srcs = re.findall(r'^\s*FILE "(.*?)"', txt, re.M)
    groups[g] = srcs
    print(f"=== {g}: {len(srcs)} items, {len(set(srcs))} unique ===")
    for s in sorted(set(srcs)):
        print("   ", s)
json.dump(groups, open(r"E:\GNight\Audio\REAPER\_a8\_a8_source_items.json","w"), indent=1)
