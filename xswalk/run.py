#!/usr/bin/env python3
"""Python runner for xs-walk cases. Usage: run.py <cases.jsonl> <out.jsonl>"""
import base64
import json
import sys

import wcwidth

print("python wcwidth version: %s" % getattr(wcwidth, "__version__", "?"), file=sys.stderr)


def dec_str(a):
    if isinstance(a, str):
        return a
    if isinstance(a, dict):
        if "b64" in a:
            return base64.b64decode(a["b64"]).decode("utf-8", "surrogateescape")
        if "rune" in a:
            return chr(a["rune"])
    return ""


def enc_str(s):
    return {"b64": base64.b64encode(s.encode("utf-8", "surrogateescape")).decode()}


def enc_strs(ss):
    return [enc_str(s) for s in ss]


def is_literal_from(p):
    return not any(c in p for c in "-\\") and not p.startswith("^")


def is_literal_to(p):
    return not any(c in p for c in "-\\")


def nw(ch):
    """wcwidth normalized: xstrings documents 0 where wcwidth returns -1."""
    w = wcwidth.wcwidth(ch)
    return 0 if w < 0 else w


def run(c):
    fn = c["fn"]
    a = c["args"]
    try:
        if fn == "ExpandTabs":
            return {"result": enc_str(dec_str(a[0]).expandtabs(a[1]))}
        if fn == "LeftJustify":
            s, n, pad = dec_str(a[0]), a[1], dec_str(a[2])
            if len(pad) != 1:
                return {"skip": "python fillchar must be 1 char"}
            return {"result": enc_str(s.ljust(n, pad))}
        if fn == "RightJustify":
            s, n, pad = dec_str(a[0]), a[1], dec_str(a[2])
            if len(pad) != 1:
                return {"skip": "python fillchar must be 1 char"}
            return {"result": enc_str(s.rjust(n, pad))}
        if fn == "Center":
            s, n, pad = dec_str(a[0]), a[1], dec_str(a[2])
            if len(pad) != 1:
                return {"skip": "python fillchar must be 1 char"}
            return {"result": enc_str(s.center(n, pad))}
        if fn == "Partition":
            return {"result": enc_strs(list(dec_str(a[0]).partition(dec_str(a[1]))))}
        if fn == "LastPartition":
            return {"result": enc_strs(list(dec_str(a[0]).rpartition(dec_str(a[1]))))}
        if fn == "Translate":
            s, frm, to = dec_str(a[0]), dec_str(a[1]), dec_str(a[2])
            if not is_literal_from(frm) or not is_literal_to(to):
                return {"skip": "non-literal pattern (ranges/escapes/complement)"}
            mapping = {}
            for i, f in enumerate(frm):
                if to:
                    t = to[i] if i < len(to) else to[-1]
                    mapping[ord(f)] = ord(t)
                else:
                    mapping[ord(f)] = None
            return {"result": enc_str(s.translate(mapping))}
        if fn == "Delete":
            s, p = dec_str(a[0]), dec_str(a[1])
            if not is_literal_from(p):
                return {"skip": "non-literal pattern"}
            return {"result": enc_str(s.translate({ord(ch): None for ch in p}))}
        if fn == "Count":
            s, p = dec_str(a[0]), dec_str(a[1])
            if not is_literal_from(p):
                return {"skip": "non-literal pattern"}
            return {"result": sum(1 for ch in s if ch in set(p))}
        if fn == "Reverse":
            return {"result": enc_str(dec_str(a[0])[::-1])}
        if fn == "SwapCase":
            return {"result": enc_str(dec_str(a[0]).swapcase())}
        if fn == "Len":
            return {"result": len(dec_str(a[0]))}
        if fn == "Width":
            return {"result": sum(nw(ch) for ch in dec_str(a[0]))}
        if fn == "WidthGraphemes":
            s = dec_str(a[0])
            if any(wcwidth.wcwidth(ch) < 0 for ch in s):
                return {"skip": "control char present (wcswidth returns -1)"}
            return {"result": wcwidth.wcswidth(s)}
        if fn == "RuneWidthBatch":
            start, end = a[0]
            out = []
            for r in range(start, end):
                if 0xD800 <= r <= 0xDFFF:
                    out.append(None)  # lone surrogate: not a scalar value
                else:
                    out.append(nw(chr(r)))
            return {"result": out}
        return {"skip": "no python mapping for %s" % fn}
    except Exception as e:  # real python failure (ValueError etc.)
        return {"error": "%s: %s" % (type(e).__name__, e)}


def main():
    with open(sys.argv[1]) as f:
        cases = [json.loads(line) for line in f if line.strip()]
    with open(sys.argv[2], "w") as out:
        for c in cases:
            r = run(c)
            r["id"] = c["id"]
            out.write(json.dumps(r) + "\n")
    print("py runner done: %d cases" % len(cases), file=sys.stderr)


main()
