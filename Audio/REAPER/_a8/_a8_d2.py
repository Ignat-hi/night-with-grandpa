import json
p=json.load(open(r"E:\GNight\Audio\REAPER\_a8\_a8_render_matrix.json"))
for r in p:
    if r["Group"]=="SFX_B1" and r["Ch"]==12:
        print(r["Group"], r["Variant"], r["Bits"], "ch",r["Ch"], "proj",r["ProjLen"], "tail",r["Tail"], "frames",r["PredFrames"], "MB", round(r["PredBytes"]/1e6,1))
