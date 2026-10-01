# -*- coding: utf-8 -*-
"""
phaseB_fmt_audit.py -- offline instrument.  Finds `'...' % (...)` expressions
whose placeholder count cannot match the argument count.

WHY IT EXISTS, MEASURED THIS SESSION
    art_pass_factory_v2.py exited 1 with these two recorded failures:
        FAIL: stage stage_place RAISED TypeError: not all arguments converted
              during string formatting
        FAIL: stage stage_lights RAISED TypeExror: (same)
    and `placed: 0`.  The script's own `_guarded()` records only the stage name
    and the exception TYPE, so the offending line is not in the log, the JSON
    report or the captured stdout -- the run is unrecoverable without the source.
    A `%`-format mismatch is a pure function of the literal, so it can be found
    offline with no engine, which is the only place it can be found cheaply.

    This is a READ-ONLY audit.  It writes nothing into another lane's file; it
    prints file:line so a human can decide.

METHOD
    ast-walk every BinOp(Mod) whose left side is a constant str/bytes.  Count
    the real conversion specifiers (skipping `%%` and ignoring the width/prec
    sub-fields).  Compare against the right side: a Tuple/List is positional, a
    Dict is keyed, anything else is a single value.  Report only MISMATCHES, and
    report the plain string too so the reason is auditable.
"""

import ast
import sys
import re

SPEC = re.compile(r"%[-+ #0]*[0-9*]*(?:\.[0-9*]+)?[hlL]?([a-zA-Z%])")


def count_specs(s):
    n = 0
    for _m in SPEC.finditer(s):
        if _m.group(1) != "%":
            n += 1
    return n


def key_names(s):
    keys = []
    for m in re.finditer(r"\(([^()]*)\)", s):
        pass
    return keys


def audit(path):
    src = open(path, encoding="utf-8").read()
    try:
        tree = ast.parse(src, path)
    except SyntaxError as exc:
        return [("<parse>", str(exc), -1)], 0
    bad, n_mod = [], 0
    for node in ast.walk(tree):
        if not (isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mod)):
            continue
        left = node.left
        if not (isinstance(left, ast.Constant) and isinstance(left.value, str)):
            continue
        n_mod += 1
        fmt = left.value
        n_spec = count_specs(fmt)
        right = node.right
        if isinstance(right, (ast.Tuple, ast.List)):
            n_arg = len(right.elts)
        elif isinstance(right, ast.Dict):
            n_arg = None
        else:
            n_arg = 1
        if n_arg is None:
            keys = set()
            for k in right.keys:
                if isinstance(k, ast.Constant) and isinstance(k.value, str):
                    keys.add(k.value)
            used = set(re.findall(r"%\(([^)]*)\)", fmt))
            missing = sorted(used - keys)
            extra = sorted(keys - used)
            if missing:
                bad.append((fmt[:90], "dict form, keys absent from the mapping: %s"
                            % missing, node.lineno))
        elif n_spec != n_arg:
            bad.append((fmt[:90], "%d placeholder(s) vs %d argument(s)"
                        % (n_spec, n_arg), node.lineno))
    return bad, n_mod


def main(argv):
    total = 0
    for p in argv:
        bad, n_mod = audit(p)
        print("=" * 78)
        print("%s   (%d %% format expressions)" % (p, n_mod))
        print("=" * 78)
        if not bad:
            print("  no mismatch found")
        for fmt, why, ln in sorted(bad, key=lambda r: r[2]):
            print("  MISMATCH line %d  %s" % (ln, why))
            print("      %r" % fmt)
            total += 1
    print("")
    print("TOTAL MISMATCHES: %d" % total)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))