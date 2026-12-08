"""Emit the per-bone scale table (shipped vs candidate) from the probe JSONs."""
import json

a = json.load(open("probe_orig.json"))
b = json.load(open("probe_my_candidate.json"))


def f(v):
    return "(%.3f, %.3f, %.3f)" % (v[0], v[1], v[2])


rows = []
rows.append("| Bone | shipped local | candidate local | shipped composed | candidate composed |")
rows.append("|---|---|---|---|---|")
for n in sorted(a["ue_bones"]):
    x = a["ue_bones"][n]
    y = b["ue_bones"][n]
    tag = " (**root**)" if x["parent"] is None else ""
    rows.append("| `%s`%s | %s | %s | %s | %s |"
                % (n, tag, f(x["local_scale_rowlen"]), f(y["local_scale_rowlen"]),
                   f(x["composed_scale_rowlen"]), f(y["composed_scale_rowlen"])))

rows.append("")
rows.append("shipped composed worst deviation from 100: %.6f"
            % max(abs(v - 100.0) for x in a["ue_bones"].values()
                  for v in x["composed_scale_rowlen"]))
rows.append("candidate composed worst deviation from 1: %.9f"
            % max(abs(v - 1.0) for x in b["ue_bones"].values()
                  for v in x["composed_scale_rowlen"]))
rows.append("shipped child-bone local worst deviation from 1: %.6f (root is the only local 100)"
            % max(abs(v - 1.0) for x in a["ue_bones"].values()
                  if x["parent"] is not None for v in x["local_scale_rowlen"]))
rows.append("candidate all-bone local worst deviation from 1: %.9f"
            % max(abs(v - 1.0) for x in b["ue_bones"].values()
                  for v in x["local_scale_rowlen"]))

text = "\n".join(rows)
print(text)
open("bone_scale_table.txt", "w", encoding="utf-8").write(text + "\n")
