"""w208_author2.py -- call AuthorClothAsset correctly and read what it actually returns.

w207 proved the call shape was wrong, not the author: `author_cloth_asset(SKM, CLOTH)` returned a
`tuple`, my dumper expected the struct, and the uasset on disk was untouched afterwards
(1 395 749 B, mtime 10.11.2026 05:59:39, identical before and after). So the MUTATING half never
ran -- this is still a read-only conclusion, which is why it is safe to correct and retry.

`Failures` is a `FString&` out-param (GNClothCollectionAuthor.h:276). Python cannot pass a reference,
so UHT's generated binding returns it alongside the struct, i.e. the call yields `(Result, Failures)`
or `(Failures, Result)` -- the ORDER is not something to assume either. Dump the tuple by type.

This run: author, then re-census, and report the uasset's size+mtime before and after so "did it
actually write" is a fact and not an inference from a log line.

Writes _staging/w208_author2.json.
"""

import unreal
import json
import os

REPORT = r"E:/GNight/_staging/w208_author2.json"
UASSET = r"E:/GNight/Content/GN_Character/CA_GN_Cloak.uasset"
CLOTH = "/Game/GN_Character/CA_GN_Cloak"
SKM = "/Game/GN_Character/GN_Grandpa_v43"

S = {"errors": [], "notes": []}


def L(m):
    unreal.log("[w208] " + str(m))


def save():
    S["phase"] = "done"
    with open(REPORT, "w") as fh:
        fh.write(json.dumps(S, indent=1, default=str))


def stamp():
    try:
        st = os.stat(UASSET)
        return {"size": st.st_size, "mtime": st.st_mtime}
    except Exception as e:
        return {"err": str(e)[:120]}


def describe(obj, label):
    rec = {"python_type": type(obj).__name__}
    try:
        rec["class"] = obj.get_class().get_name()
    except Exception:
        pass
    rec["attrs"] = sorted(n for n in dir(obj) if not n.startswith("_"))[:60]
    for attr in ("passed", "failures", "asset_path"):
        try:
            rec[attr] = str(getattr(obj, attr))
        except Exception:
            pass
    stages = []
    try:
        for st in obj.stages or []:
            s = {}
            for attr in ("stage", "passed", "notes"):
                try:
                    s[attr] = str(getattr(st, attr))
                except Exception:
                    pass
            try:
                s["numbers"] = {str(k): round(float(v), 4) for k, v in st.numbers.items()}
            except Exception as e:
                s["numbers"] = {"_err": str(e)[:90]}
            stages.append(s)
    except Exception as e:
        rec["stages_err"] = str(e)[:150]
    rec["stages"] = stages
    S[label] = rec
    L("%s type=%s passed=%s failures=%s stages=%d"
      % (label, rec["python_type"], rec.get("passed"), (rec.get("failures") or "")[:400],
         len(stages)))
    for s in stages:
        L("   [%s] pass=%s %s %s" % (s.get("stage"), s.get("passed"), s.get("numbers"),
                                     (s.get("notes") or "")[:200]))
    return rec


lib = unreal.GNClothAuthorLibrary
S["stamp_before"] = stamp()
describe(lib.census_cloth_asset(CLOTH), "census_before")

try:
    out = lib.author_cloth_asset(SKM, CLOTH)
    S["return_type"] = type(out).__name__
    if isinstance(out, (tuple, list)):
        S["return_len"] = len(out)
        S["return_types"] = [type(x).__name__ for x in out]
        S["return_repr"] = [str(x)[:300] for x in out]
        for i, x in enumerate(out):
            describe(x, "author_ret%d" % i)
    else:
        describe(out, "author_ret")
except Exception:
    import traceback
    S["errors"].append("author: " + traceback.format_exc()[-800:])

S["stamp_after"] = stamp()
try:
    S["wrote"] = (S["stamp_before"].get("size") != S["stamp_after"].get("size")
                  or abs((S["stamp_before"].get("mtime") or 0)
                         - (S["stamp_after"].get("mtime") or 0)) > 0.5)
except Exception:
    S["wrote"] = None

describe(lib.census_cloth_asset(CLOTH), "census_after")
save()
L("DONE wrote=%s errors=%d" % (S.get("wrote"), len(S["errors"])))
