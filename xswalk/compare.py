#!/usr/bin/env python3
"""Compare xs-walk results across languages.

Usage: compare.py <cases.jsonl> <go.jsonl> <py.jsonl> <rb.jsonl> <php.jsonl>
Missing language files can be given as "-".
Writes a summary to stdout and full diffs to diffs.jsonl in the cwd.
"""
import base64
import json
import sys
from collections import defaultdict

FN_LANGS = {
    "ExpandTabs": ["py"],
    "LeftJustify": ["py", "rb", "php"],
    "RightJustify": ["py", "rb", "php"],
    "Center": ["py", "rb", "php"],
    "Partition": ["py", "rb"],
    "LastPartition": ["py", "rb"],
    "Translate": ["py", "rb"],
    "Delete": ["py", "rb"],
    "Count": ["py", "rb"],
    "Squeeze": ["rb"],
    "Insert": ["rb"],
    "Reverse": ["py", "rb", "php"],
    "SwapCase": ["py", "rb"],
    "FirstRuneToUpper": ["php"],
    "FirstRuneToLower": ["php"],
    "Successor": ["rb"],
    "Scrub": ["rb"],
    "Len": ["py", "rb", "php"],
    "Slice": ["php"],
    "WordCount": ["php"],
    "Width": ["py"],
    "WidthGraphemes": ["py"],
    "RuneWidthBatch": ["py"],
    "Shuffle": ["php"],
    "ShuffleSource": [],
    "ToCamelCase": [],
    "ToPascalCase": [],
    "ToSnakeCase": [],
    "ToKebabCase": [],
    "WordSplit": [],
}
# php is byte-oriented for these: only compare when every string arg is ASCII
PHP_ASCII_ONLY = {"LeftJustify", "RightJustify", "Center", "Reverse", "WordCount"}
PROPERTY_FNS = {"Shuffle", "ShuffleSource"}


def dec_bytes(a):
    if isinstance(a, str):
        return a.encode("utf-8")
    if isinstance(a, dict) and "b64" in a:
        return base64.b64decode(a["b64"])
    return None


def norm(v):
    if v is None:
        return ("null",)
    if isinstance(v, bool):
        return ("int", int(v))
    if isinstance(v, (int, float)):
        return ("int", v)
    if isinstance(v, str):
        return ("bytes", v.encode("utf-8"))
    if isinstance(v, dict) and "b64" in v:
        return ("bytes", base64.b64decode(v["b64"]))
    if isinstance(v, list):
        return ("list", tuple(norm(x) for x in v))
    return ("other", json.dumps(v, sort_keys=True))


def show(v, limit=70):
    if isinstance(v, list):
        inner = ", ".join(show(x, 30) for x in v[:6])
        return "[" + inner + (", ..." if len(v) > 6 else "") + "]"
    n = norm(v)
    if n[0] == "bytes":
        b = n[1]
        try:
            s = b.decode("utf-8")
            if all(ord(c) >= 32 or c in "\t\n\r" for c in s):
                r = repr(s)
                return r[:limit] + ("..." if len(r) > limit else "")
        except UnicodeDecodeError:
            pass
        h = b[:20].hex()
        return "hex:" + h + ("..." if len(b) > 20 else "") + " (len %d)" % len(b)
    if n[0] == "null":
        return "null"
    return repr(n[1])[:limit]


def units(b):
    """Split bytes into utf-8 units like Go's DecodeRuneInString (invalid byte = 1 unit)."""
    out = []
    i = 0
    while i < len(b):
        matched = False
        for l in (1, 2, 3, 4):
            if i + l <= len(b):
                try:
                    b[i:i + l].decode("utf-8")
                    out.append(b[i:i + l])
                    i += l
                    matched = True
                    break
                except UnicodeDecodeError:
                    continue
        if not matched:
            out.append(b[i:i + 1])
            i += 1
    return out


def load(path):
    if path == "-":
        return {}
    d = {}
    with open(path) as f:
        for line in f:
            if line.strip():
                r = json.loads(line)
                d[r["id"]] = r
    return d


def main():
    cases_path, go_path, py_path, rb_path, php_path = sys.argv[1:6]
    cases = {}
    with open(cases_path) as f:
        for line in f:
            if line.strip():
                c = json.loads(line)
                cases[c["id"]] = c
    langs = {"go": load(go_path), "py": load(py_path), "rb": load(rb_path), "php": load(php_path)}

    stats = defaultdict(lambda: defaultdict(int))  # fn -> lang -> count
    diffs = []
    expect_fails = []
    prop_fails = []
    pair_checks = {"ok": 0, "bad": []}

    # pair WordSplit/WordCount cases with identical args
    by_args = defaultdict(dict)
    for cid, c in cases.items():
        if c["fn"] in ("WordSplit", "WordCount"):
            key = json.dumps(c["args"], sort_keys=True)
            by_args[key][c["fn"]] = cid

    for cid in sorted(cases):
        c = cases[cid]
        fn = c["fn"]
        go = langs["go"].get(cid)
        stats[fn]["cases"] += 1
        if go is None:
            stats[fn]["go-missing"] += 1
            continue

        # expect check (doc comments as independent source)
        if "expect" in c:
            if "panic" in go:
                expect_fails.append((cid, fn, c, "go panic: " + go["panic"], c["expect"]))
                stats[fn]["expect-fail"] += 1
            elif norm(go.get("result")) != norm(c["expect"]):
                expect_fails.append((cid, fn, c, go.get("result"), c["expect"]))
                stats[fn]["expect-fail"] += 1
            else:
                stats[fn]["expect-ok"] += 1

        # shuffle property check: output bytes must be a permutation of input
        # bytes (units are byte substrings, so any unit order preserves the
        # byte multiset; reordered bytes may form new valid runes, which the
        # project documents, so unit multisets are NOT invariant)
        if fn in PROPERTY_FNS and "panic" not in go and "result" in go:
            inb = dec_bytes(c["args"][0])
            outb = dec_bytes(go["result"])
            if inb is not None and outb is not None:
                if sorted(inb) != sorted(outb):
                    prop_fails.append((cid, fn, c, go.get("result"), "not a byte permutation of input"))
                    stats[fn]["prop-fail"] += 1
                else:
                    stats[fn]["prop-ok"] += 1

        if "panic" in go and not FN_LANGS.get(fn):
            stats[fn]["go-panic-noref"] += 1
            diffs.append({"id": cid, "fn": fn, "kind": "go-panic-noref", "args": c["args"],
                          "panic": go["panic"]})

        for lang in FN_LANGS.get(fn, []):
            lr = langs[lang].get(cid)
            if lr is None:
                continue
            if "skip" in lr:
                stats[fn][lang + "-skip"] += 1
                continue
            # php byte-oriented functions: ASCII args only
            if lang == "php" and fn in PHP_ASCII_ONLY:
                strs = [dec_bytes(a) for a in c["args"] if isinstance(a, (str, dict))]
                if any(b is not None and any(x > 0x7F for x in b) for b in strs):
                    stats[fn][lang + "-skip"] += 1
                    continue
            if "error" in lr:
                if "panic" in go:
                    stats[fn][lang + "-both-err"] += 1
                else:
                    stats[fn][lang + "-err"] += 1
                    diffs.append({"id": cid, "fn": fn, "kind": lang + "-error", "lang": lang,
                                  "args": c["args"], "go": go.get("result"), "error": lr["error"]})
                continue
            if "panic" in go:
                stats[fn][lang + "-gopanic"] += 1
                diffs.append({"id": cid, "fn": fn, "kind": "go-panic", "lang": lang, "args": c["args"],
                              "panic": go["panic"], "lang_result": lr.get("result")})
                continue
            stats[fn][lang + "-compared"] += 1
            if fn == "RuneWidthBatch":
                g, l = go.get("result"), lr.get("result")
                if not isinstance(g, list) or not isinstance(l, list) or len(g) != len(l):
                    stats[fn][lang + "-mismatch"] += 1
                    diffs.append({"id": cid, "fn": fn, "kind": "runebatch-len", "lang": lang,
                                  "range": c["args"][0], "go_len": len(g) if isinstance(g, list) else None,
                                  "lang_len": len(l) if isinstance(l, list) else None})
                    continue
                bad = [(i + c["args"][0][0], gv, lv) for i, (gv, lv) in enumerate(zip(g, l))
                       if lv is not None and gv != lv]
                if bad:
                    stats[fn][lang + "-mismatch"] += 1
                    diffs.append({"id": cid, "fn": fn, "kind": "runebatch", "lang": lang,
                                  "range": c["args"][0], "count": len(bad), "samples": bad[:12]})
                continue
            if fn == "Shuffle" and lang == "php":
                inb = dec_bytes(c["args"][0])
                outb = dec_bytes(lr.get("result"))
                if inb is not None and outb is not None and sorted(inb) == sorted(outb):
                    stats[fn][lang + "-prop-ok"] += 1
                else:
                    stats[fn][lang + "-prop-fail"] += 1
                    diffs.append({"id": cid, "fn": fn, "kind": "php-shuffle-prop", "args": c["args"],
                                  "go": go.get("result"), "php": lr.get("result")})
                continue
            if norm(go.get("result")) != norm(lr.get("result")):
                stats[fn][lang + "-mismatch"] += 1
                diffs.append({"id": cid, "fn": fn, "kind": "mismatch", "lang": lang, "args": c["args"],
                              "go": go.get("result"), "lang_result": lr.get("result")})

    # WordSplit vs WordCount consistency
    for key, pair in by_args.items():
        if "WordSplit" in pair and "WordCount" in pair:
            ws = langs["go"].get(pair["WordSplit"])
            wc = langs["go"].get(pair["WordCount"])
            if ws and wc and "panic" not in ws and "panic" not in wc:
                words = ws.get("result")
                n = len(words) if isinstance(words, list) else 0
                if n != wc.get("result"):
                    pair_checks["bad"].append((pair["WordSplit"], key, n, wc.get("result")))
                else:
                    pair_checks["ok"] += 1

    # ------------------------------------------------------------- summary
    print("=== xs-walk comparison summary ===")
    print("total cases: %d" % len(cases))
    fns = sorted(set(list(stats.keys()) + [c["fn"] for c in cases.values()]))
    for fn in fns:
        st = stats[fn]
        parts = ["%s=%d" % (k, v) for k, v in sorted(st.items())]
        print("%-16s %s" % (fn, " ".join(parts)))
    print("WordSplit/WordCount pairs: ok=%d bad=%d" % (pair_checks["ok"], len(pair_checks["bad"])))
    print("expect (doc) fails: %d" % len(expect_fails))
    print("shuffle property fails: %d" % len(prop_fails))
    print("total diff records: %d" % len(diffs))

    print("\n=== expect (doc comment) failures, up to 20 ===")
    for cid, fn, c, got, exp in expect_fails[:20]:
        print("id=%d %s args=%s" % (cid, fn, show(c["args"], 100)))
        print("   go:   %s" % show(got, 100))
        print("   want: %s" % show(exp, 100))

    print("\n=== shuffle property failures, up to 10 ===")
    for cid, fn, c, got, why in prop_fails[:10]:
        print("id=%d %s args=%s why=%s go=%s" % (cid, fn, show(c["args"], 80), why, show(got, 80)))

    print("\n=== WordSplit/WordCount inconsistencies, up to 10 ===")
    for cid, key, n, cnt in pair_checks["bad"][:10]:
        print("id=%d args=%s wordsplit=%d wordcount=%d" % (cid, key[:80], n, cnt))

    print("\n=== diff samples (up to 8 per fn+lang+kind) ===")
    seen = defaultdict(int)
    for d in diffs:
        key = (d["fn"], d.get("lang", ""), d["kind"])
        if seen[key] >= 8:
            continue
        seen[key] += 1
        print("--- id=%d fn=%s lang=%s kind=%s" % (d["id"], d["fn"], d.get("lang", ""), d["kind"]))
        print("    args: %s" % show(d.get("args"), 110))
        if "panic" in d:
            print("    go panic: %s" % d["panic"])
        if "go" in d:
            print("    go:   %s" % show(d["go"], 110))
        if "lang_result" in d:
            print("    lang: %s" % show(d["lang_result"], 110))
        if "error" in d:
            print("    lang error: %s" % d["error"])
        if d["kind"] == "runebatch":
            print("    range=%s count=%d samples=%s" % (d["range"], d["count"], d["samples"]))

    with open("diffs.jsonl", "w") as f:
        for d in diffs:
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
        for cid, fn, c, got, exp in expect_fails:
            f.write(json.dumps({"id": cid, "fn": fn, "kind": "expect-fail", "args": c["args"],
                                "go": got, "expect": exp}, ensure_ascii=False) + "\n")
        for cid, fn, c, got, why in prop_fails:
            f.write(json.dumps({"id": cid, "fn": fn, "kind": "prop-fail", "args": c["args"],
                                "go": got, "why": why}, ensure_ascii=False) + "\n")
    print("\nfull diffs written to diffs.jsonl")


main()
