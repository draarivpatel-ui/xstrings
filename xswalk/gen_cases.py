#!/usr/bin/env python3
"""Generate comparison cases for the xs-walk job (fixed seed, deterministic).

Usage: gen_cases.py <out.jsonl>

Case line: {"id": N, "fn": name, "args": [...], "expect": optional}
String args are JSON strings (valid UTF-8) or {"b64": ...} for arbitrary bytes.
"""
import base64
import json
import random
import sys

random.seed(31337)

cases = []


def add(fn, args, expect=None):
    c = {"id": len(cases) + 1, "fn": fn, "args": args}
    if expect is not None:
        c["expect"] = expect
    cases.append(c)


def b64(b):
    return {"b64": base64.b64encode(b).decode()}


# ---------------------------------------------------------------- doc samples
# Expected values copied from the doc comments of the project (master).
DOC = [
    ("ExpandTabs", ["a\tbc\tdef\tghij\tk", 4], "a   bc  def ghij    k"),
    ("ExpandTabs", ["abcdefg\thij\nk\tl", 4], "abcdefg hij\nk   l"),
    ("ExpandTabs", ["z中\t文\tw", 4], "z中 文  w"),
    ("LeftJustify", ["hello", 4, " "], "hello"),
    ("LeftJustify", ["hello", 10, " "], "hello     "),
    ("LeftJustify", ["hello", 10, "123"], "hello12312"),
    ("RightJustify", ["hello", 4, " "], "hello"),
    ("RightJustify", ["hello", 10, " "], "     hello"),
    ("RightJustify", ["hello", 10, "123"], "12312hello"),
    ("Center", ["hello", 4, " "], "hello"),
    ("Center", ["hello", 10, " "], "  hello   "),
    ("Center", ["hello", 10, "123"], "12hello123"),
    ("Partition", ["hello", "l"], ["he", "l", "lo"]),
    ("Partition", ["hello", "x"], ["hello", "", ""]),
    ("LastPartition", ["hello", "l"], ["hel", "l", "o"]),
    ("LastPartition", ["hello", "x"], ["", "", "hello"]),
    ("Translate", ["hello", "aeiou", "12345"], "h2ll4"),
    ("Translate", ["hello", "a-z", "A-Z"], "HELLO"),
    ("Translate", ["hello", "z-a", "a-z"], "svool"),
    ("Translate", ["hello", "aeiou", "*"], "h*ll*"),
    ("Translate", ["hello", "^l", "*"], "**ll*"),
    ("Translate", ["hello ^ world", "\\^lo", "*"], "he*** * w*r*d"),
    ("Delete", ["hello", "aeiou"], "hll"),
    ("Delete", ["hello", "a-k"], "llo"),
    ("Delete", ["hello", "^a-k"], "he"),
    ("Count", ["hello", "aeiou"], 3),
    ("Count", ["hello", "a-k"], 3),
    ("Count", ["hello", "^a-k"], 2),
    ("Squeeze", ["hello", ""], "helo"),
    ("Squeeze", ["hello", "m-z"], "hello"),
    ("Squeeze", ["hello   world", " "], "hello world"),
    ("Scrub", ["a\uFFFDb", "?"], "a?b"),
    ("Scrub", ["a\uFFFD\uFFFDb", "?"], "a?b"),
    ("ToCamelCase", ["some_words"], "someWords"),
    ("ToCamelCase", ["http_server"], "httpServer"),
    ("ToCamelCase", ["no_https"], "noHttps"),
    ("ToCamelCase", ["_complex__case_"], "_complex_Case_"),
    ("ToCamelCase", ["some words"], "someWords"),
    ("ToCamelCase", ["GOLANG_IS_GREAT"], "golangIsGreat"),
    ("ToPascalCase", ["some_words"], "SomeWords"),
    ("ToPascalCase", ["http_server"], "HttpServer"),
    ("ToPascalCase", ["no_https"], "NoHttps"),
    ("ToPascalCase", ["_complex__case_"], "_Complex_Case_"),
    ("ToPascalCase", ["some words"], "SomeWords"),
    ("ToPascalCase", ["GOLANG_IS_GREAT"], "GolangIsGreat"),
    ("ToSnakeCase", ["FirstName"], "first_name"),
    ("ToSnakeCase", ["HTTPServer"], "http_server"),
    ("ToSnakeCase", ["NoHTTPS"], "no_https"),
    ("ToSnakeCase", ["GO_PATH"], "go_path"),
    ("ToSnakeCase", ["GO PATH"], "go_path"),
    ("ToSnakeCase", ["GO-PATH"], "go_path"),
    ("ToSnakeCase", ["http2xx"], "http_2xx"),
    ("ToSnakeCase", ["HTTP20xOK"], "http_20x_ok"),
    ("ToSnakeCase", ["Duration2m3s"], "duration_2m3s"),
    ("ToSnakeCase", ["Bld4Floor3rd"], "bld4_floor_3rd"),
    ("ToKebabCase", ["FirstName"], "first-name"),
    ("ToKebabCase", ["HTTPServer"], "http-server"),
    ("ToKebabCase", ["NoHTTPS"], "no-https"),
    ("ToKebabCase", ["GO_PATH"], "go-path"),
    ("ToKebabCase", ["GO PATH"], "go-path"),
    ("ToKebabCase", ["GO-PATH"], "go-path"),
    ("ToKebabCase", ["http2xx"], "http-2xx"),
    ("ToKebabCase", ["HTTP20xOK"], "http-20x-ok"),
    ("ToKebabCase", ["Duration2m3s"], "duration-2m3s"),
    ("ToKebabCase", ["Bld4Floor3rd"], "bld4-floor-3rd"),
    ("Successor", ["abcd"], "abce"),
    ("Successor", ["THX1138"], "THX1139"),
    ("Successor", ["<<koala>>"], "<<koalb>>"),
    ("Successor", ["1999zzz"], "2000aaa"),
    ("Successor", ["ZZZ9999"], "AAAA0000"),
    ("Successor", ["***"], "**+"),
    ("Successor", ["8a_9"], "8a_10"),
    # From grapheme_test.go samples (project's own documented expectations).
    ("WidthGraphemes", ["👩\u200d💻"], 2),
    ("WidthGraphemes", ["🇨🇳"], 2),
    ("WidthGraphemes", ["🇨🇳🇺🇸"], 4),
    ("WidthGraphemes", ["👍🏽"], 2),
    ("WidthGraphemes", ["♀\ufe0f"], 2),
    ("WidthGraphemes", ["♀\ufe0e"], 1),
    ("WidthGraphemes", ["⌚\ufe0e"], 1),
    ("WidthGraphemes", ["1\ufe0f\u20e3"], 2),
]
for fn, args, exp in DOC:
    add(fn, args, exp)

# Doc-derived expectations for digits and capital runs (rules stated in the
# ToSnakeCase/ToKebabCase doc comments: a number after letters starts a new
# word when lowercase letters follow, etc.).
DOC_DERIVED = [
    ("ToSnakeCase", ["ABC123def"], "abc_123_def"),
    ("ToSnakeCase", ["ABC123Def"], "abc123_def"),
    ("ToSnakeCase", ["myURL2Path"], "my_url2_path"),
    ("ToSnakeCase", ["HTTP2XX"], "http2_xx"),
    ("ToSnakeCase", ["a1B2c3"], "a1_b2_c3"),
    ("ToSnakeCase", ["JSON2XML"], "json2_xml"),
    ("ToKebabCase", ["ABC123def"], "abc-123-def"),
    ("ToKebabCase", ["myURL2Path"], "my-url2-path"),
    ("ToCamelCase", ["ABC123def"], "abc123Def"),
    ("ToCamelCase", ["hello_world_2_x"], "helloWorld2X"),
]
for fn, args, exp in DOC_DERIVED:
    add(fn, args, exp)

# ------------------------------------------------------------------- borders
BORDER_STRINGS = [
    "",
    "a",
    "ab",
    "hello",
    "a" * 5000,
    "hello world " * 400,
    "你好世界",
    "z中\t文\tw",
    "cafe\u0301",
    "a\u0302\u0301B",
    "e\u0301lan",
    "👩\u200d💻",
    "🏳️\u200d🌈",
    "🇺🇸🇨🇳",
    "1\ufe0f\u20e3",
    "⌚\ufe0e",
    "\t\t\t",
    "a\tb\nc\td",
    "line1\r\nline2\tend",
    "  spaces  ",
    "a-b_c d",
    "ABCDefGHI",
    "http2xx",
    "MixedCASE123text",
    b64(b"a\xffb"),
    b64(b"\xff\xfe\xfd"),
    b64(b"hello\x80world"),
    b64(b"\xc3"),
    b64(b"a\xc3\xa9b\xffc"),
    b64(b"\xed\xa0\x80"),  # surrogate encoding, invalid
    "a\uFFFDb",
    "x\uFFFD\uFFFDy",
]

for s in BORDER_STRINGS:
    add("Reverse", [s])
    add("SwapCase", [s])
    add("Len", [s])
    add("WordCount", [s])
    add("WordSplit", [s])
    add("Width", [s])
    add("WidthGraphemes", [s])
    add("ToSnakeCase", [s])
    add("ToKebabCase", [s])
    add("ToCamelCase", [s])
    add("ToPascalCase", [s])
    add("FirstRuneToUpper", [s])
    add("FirstRuneToLower", [s])
    add("Successor", [s])
    add("Shuffle", [s])
    add("ShuffleSource", [s, 42])
    add("Scrub", [s, "?"])
    add("Squeeze", [s, ""])
    add("Squeeze", [s, "a-z"])
    add("Count", [s, "a-z"])
    add("Delete", [s, "a-z"])
    add("Translate", [s, "a-z", "A-Z"])
    add("Partition", [s, "l"])
    add("LastPartition", [s, "l"])
    add("Partition", [s, ""])
    add("LastPartition", [s, ""])
    add("ExpandTabs", [s, 4])
    add("ExpandTabs", [s, 8])
    add("LeftJustify", [s, 20, " "])
    add("RightJustify", [s, 20, " "])
    add("Center", [s, 20, " "])
    add("LeftJustify", [s, 20, "ab"])
    add("Center", [s, 21, "xyz"])
    add("Insert", [s, "YY", 0])
    add("Insert", [s, "YY", 1])
    add("Slice", [s, 0, -1])
    add("Slice", [s, 0, 1])
    add("Slice", [s, 1, 3])

# justify/center borders: lengths and pads
for fn in ("LeftJustify", "RightJustify", "Center"):
    for length in (0, 1, 2, 5, 5, 6, 30, 1000, 100000):
        for pad in (" ", "", "ab", "xyz", "中", "e\u0301", "🙂"):
            add(fn, ["hello", length, pad])
            add(fn, ["", length, pad])
            add(fn, ["你好", length, pad])
    add(fn, ["hello", -3, " "])
    add(fn, ["hello", 10, b64(b"\xff")])
# very long padding
add("LeftJustify", ["x", 100000, "abc"])
add("RightJustify", ["x", 100000, "abc"])
add("Center", ["x", 99999, "abc"])
add("Center", ["ab", 100001, "中xy"])
# ExpandTabs borders
for ts in (1, 2, 3, 8, 16):
    add("ExpandTabs", ["a\tb\tc", ts])
    add("ExpandTabs", ["\t", ts])
    add("ExpandTabs", ["你好\tx", ts])
    add("ExpandTabs", ["e\u0301\tx", ts])
add("ExpandTabs", ["a\tb", 0])   # documented panic
add("ExpandTabs", ["a\tb", -1])  # documented panic
# Insert borders
for idx in (-2, -1, 0, 1, 5, 6, 100):
    add("Insert", ["hello", "X", idx])
    add("Insert", ["", "X", idx])
    add("Insert", ["你好世界", "X", idx])
# Slice borders
for start, end in ((0, -1), (0, 0), (0, 5), (1, -1), (2, 4), (5, -1), (6, -1),
                   (-1, 2), (3, 2), (0, 100), (4, 4), (5, 5)):
    add("Slice", ["hello", start, end])
    add("Slice", ["你好世界", start, end])
    add("Slice", ["", start, end])
# pattern borders for Translate/Delete/Count/Squeeze
PATTERNS = [
    "", "a", "aeiou", "a-z", "^a-z", "z-a", "a\\-z", "\\-", "---", "^",
    "0-9", "A-Z", "^0-9", "a-c", "x-z", "\\^", "\\\\", "a-z0-9", "^a-z0-9",
    "中-文", "🙂-🙄", "a-a", "-", "^-", "a-", "-a", "\\", "a\\",
]
TO_PATTERNS = ["", "*", "A-Z", "a-z", "12345", "x", "α-ω", "0-9", "^", "-"]
PAT_STRINGS = [
    "hello", "hello ^ world", "a-b-c", "Hello, World! 123", "abcdef",
    "xyz XYZ 019", "你好世界", "a\\b", "^^^", "---", "a\\-z", "",
    "🙂🙃🙄", b64(b"a\xffz"), b64(b"\xff-\xfe"),
]
for p in PATTERNS:
    for s in PAT_STRINGS:
        add("Delete", [s, p])
        add("Count", [s, p])
        add("Squeeze", [s, p])
        for t in ("*", "A-Z", ""):
            add("Translate", [s, p, t])
for t in TO_PATTERNS:
    add("Translate", ["hello world 123", "a-z", t])
    add("Translate", ["hello", "aeiou", t])
    add("Translate", ["abcdef", "a-c", t])
# Scrub borders
for s in (b64(b"a\xffb"), b64(b"\xff\xfe"), b64(b"a\xff\xfec"), b64(b"\xc3\xa9\xff"),
          "a\uFFFDb", "a\uFFFD\uFFFDb", b64(b"a\xff" + "\uFFFD".encode("utf-8")),
          b64(b"\xffa\xff"), "plain", ""):
    add("Scrub", [s, "?"])
    add("Scrub", [s, ""])
    add("Scrub", [s, "XX"])
# Successor borders
for s in ("", "a", "z", "Z", "9", "zz", "zzz", "999", "Z9", "a_z9", "8a_9",
          "1999zzz", "ZZZ9999", "***", "<<koala>>", "THX1138", "a1", "1a",
          "z9", "9z", "Az9", "x_y_z9", b64(b"a\xff"), b64(b"\xff")):
    add("Successor", [s])

# targeted case-mapping edges: digraphs, dotted I, Georgian, ligatures
for s in ("ǆuro", "ǳungla", "ǅuro", "Ǆuro", "İ", "Iİx", "ı", "ა", "აბგ", "ﬀoo", "ﬁle",
          "ß", "ẞ", "Σ", "σ", "ς", "ǆǳǅ", "aǆb", "İSTANBUL", "i̇"):
    add("SwapCase", [s])
    add("FirstRuneToUpper", [s])
    add("FirstRuneToLower", [s])
    add("ToSnakeCase", [s])
    add("ToCamelCase", [s])
# more pattern edges
for p, t in (("a-c", "x-z"), ("a-c", "x"), ("^a-c", "x-z"), ("a-c", ""), ("\\-", "_"),
             ("---", "_"), ("^", "_"), ("a-a", "b"), ("z-a", "A-Z"), ("0-9", "A-J")):
    for s in ("abcdef", "hello world", "a-b-c", "xyz 019", "^^^", "---"):
        add("Translate", [s, p, t])
        add("Delete", [s, p])
        add("Count", [s, p])
        add("Squeeze", [s, p])
# successor carry edges
for s in ("9", "99", "999", "z", "zz", "Z", "ZZ", "a9", "9a", "z9z", "9z9", "a-z9", "A_Z_9"):
    add("Successor", [s])

# ------------------------------------------------------- RuneWidth full sweep
for start in range(0, 0x110000, 0x10000):
    add("RuneWidthBatch", [[start, min(start + 0x10000, 0x110000)]])

# ------------------------------------------------------------------- random
LETTERS = "abcdefghijklmnopqrstuvwxyz"
UPPER = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
DIGITS = "0123456789"
CJK = "你好世界中文测试字符串"
COMBINING = ["\u0301", "\u0302", "\u0303", "\u0327", "\u0488", "\u0903", "\u094d"]
EMOJI = ["😀", "👍", "🏽", "👩", "💻", "🇨", "🇳", "🇺", "🇸", "\u200d", "\ufe0f",
         "\ufe0e", "⌚", "♀", "1", "\u20e3", "🙂", "🙃", "🙄", "🏳", "🌈"]
PUNCT = ".,;:!?-_'\"()[]<>/*+="
SPACES = " \t\n\r"


def rand_string(maxlen=24, allow_invalid=False, emoji=False):
    n = random.choice([0, 1, 1, 2, 3, 5, 8, 12, 20, maxlen])
    n = min(n, maxlen)
    out = []
    for _ in range(n):
        r = random.random()
        if emoji and r < 0.35:
            out.append(random.choice(EMOJI))
        elif r < 0.45:
            out.append(random.choice(LETTERS))
        elif r < 0.55:
            out.append(random.choice(UPPER))
        elif r < 0.65:
            out.append(random.choice(DIGITS))
        elif r < 0.75:
            out.append(random.choice(CJK))
        elif r < 0.85:
            out.append(random.choice(PUNCT))
        elif r < 0.95:
            out.append(random.choice(SPACES))
        else:
            out.append(random.choice(COMBINING))
    s = "".join(out)
    if allow_invalid and random.random() < 0.15:
        raw = bytearray(s.encode("utf-8"))
        for _ in range(random.randint(1, 3)):
            raw.insert(random.randint(0, len(raw)), random.randint(0x80, 0xFF))
        return b64(bytes(raw))
    return s


def rand_pattern():
    kind = random.random()
    if kind < 0.25:
        a, b = sorted(random.sample(LETTERS, 2))
        p = a + "-" + b
    elif kind < 0.35:
        a, b = random.sample(LETTERS, 2)
        p = a + "-" + b  # possibly descending
    elif kind < 0.45:
        p = "^" + random.choice(["a-z", "0-9", "aeiou", "a-c"])
    elif kind < 0.55:
        p = random.choice(["\\-", "\\^", "\\\\", "a\\-z", "---", "^"])
    elif kind < 0.75:
        p = "".join(random.choice(LETTERS + DIGITS) for _ in range(random.randint(1, 6)))
    else:
        p = random.choice(PATTERNS)
    return p


# justify / center / expandtabs random
for _ in range(400):
    s = rand_string(30)
    length = random.choice([0, 1, 2, 5, 10, 25, 60, 200, 5000])
    pad = random.choice([" ", "", "ab", "xyz", "0", "中", "e\u0301", "🙂", "_-"])
    fn = random.choice(["LeftJustify", "RightJustify", "Center"])
    add(fn, [s, length, pad])
for _ in range(250):
    s = rand_string(40)
    if random.random() < 0.5:
        s = s + "\t" + rand_string(10)
    add("ExpandTabs", [s, random.choice([1, 2, 4, 8, 12])])

# partition random
for _ in range(200):
    s = rand_string(30)
    sep = random.choice(["", "l", "o", " ", "ll", "中", "e\u0301", "🙂", "-", rand_string(3)])
    add("Partition", [s, sep])
    add("LastPartition", [s, sep])

# translate / delete / count / squeeze random
for _ in range(700):
    s = rand_string(30, allow_invalid=True)
    p = rand_pattern()
    add("Delete", [s, p])
    add("Count", [s, p])
    add("Squeeze", [s, p])
    t = random.choice(TO_PATTERNS + [rand_pattern()])
    add("Translate", [s, p, t])

# insert / reverse / swapcase / first-rune random
for _ in range(150):
    s = rand_string(20, allow_invalid=True)
    add("Insert", [s, rand_string(4), random.randint(-1, 25)])
for _ in range(200):
    add("Reverse", [rand_string(30, allow_invalid=True)])
for _ in range(200):
    add("SwapCase", [rand_string(30)])
for _ in range(100):
    s = rand_string(20)
    add("FirstRuneToUpper", [s])
    add("FirstRuneToLower", [s])

# case conversion random (digits, capital runs, connectors, combining)
for _ in range(300):
    words = []
    for _ in range(random.randint(1, 4)):
        w = ""
        for _ in range(random.randint(1, 8)):
            r = random.random()
            if r < 0.4:
                w += random.choice(LETTERS)
            elif r < 0.6:
                w += random.choice(UPPER)
            elif r < 0.8:
                w += random.choice(DIGITS)
            else:
                w += random.choice(CJK) + random.choice(["", "\u0301"])
        words.append(w)
    sep = random.choice(["_", "-", " ", "__", "_-"])
    s = sep.join(words)
    if random.random() < 0.3:
        s = random.choice(["_", "-", " "]) + s
    if random.random() < 0.3:
        s = s + random.choice(["_", "-", " "])
    for fn in ("ToCamelCase", "ToPascalCase", "ToSnakeCase", "ToKebabCase"):
        add(fn, [s])

# successor random
for _ in range(250):
    n = random.randint(0, 12)
    s = "".join(random.choice(LETTERS + UPPER + DIGITS + "_-.<>* ") for _ in range(n))
    add("Successor", [s])

# scrub random
for _ in range(150):
    raw = bytearray(rand_string(12).encode("utf-8"))
    for _ in range(random.randint(0, 4)):
        raw.insert(random.randint(0, len(raw)), random.randint(0x80, 0xFF))
    if random.random() < 0.3:
        raw.extend("�".encode("utf-8"))
    add("Scrub", [b64(bytes(raw)), random.choice(["?", "", "XX", "�"])])

# len / slice / wordcount / wordsplit random
for _ in range(150):
    s = rand_string(30, allow_invalid=True)
    add("Len", [s])
    add("WordCount", [s])
    add("WordSplit", [s])
    n = len(s.encode("utf-8", "surrogateescape")) if isinstance(s, str) else 8
    add("Slice", [s, random.randint(0, 8), random.choice([-1, 0, 1, 3, 8, 20])])
for _ in range(100):
    s = " ".join("".join(random.choice(LETTERS + "'-") for _ in range(random.randint(1, 8)))
                 for _ in range(random.randint(0, 6)))
    add("WordCount", [s])
    add("WordSplit", [s])

# width random
for _ in range(200):
    add("Width", [rand_string(20, emoji=True)])
for _ in range(200):
    add("WidthGraphemes", [rand_string(16, emoji=True)])
# curated grapheme sequences
for s in ("👩\u200d💻", "👨\u200d👩\u200d👧\u200d👦", "🏳️\u200d🌈", "🇺🇸", "🇺🇸🇨🇳🇫🇷",
          "👍🏽", "👍🏽👍", "1\ufe0f\u20e3", "*#\u20e3", "⌚\ufe0e", "⌚\ufe0f",
          "♀\ufe0f", "♀\ufe0e", "❤️", "❤", "क\u094dष", "कु\u093c", "e\u0301",
          " 🇺 🇸 ", "a👩\u200d💻b", "\u0000\u0001abc", "tab\there"):
    add("WidthGraphemes", [s])
    add("Width", [s])

# shuffle random (property checked in compare)
for _ in range(120):
    add("Shuffle", [rand_string(24, allow_invalid=True)])
    add("ShuffleSource", [rand_string(24, allow_invalid=True), random.randint(0, 9999)])

with open(sys.argv[1], "w") as f:
    for c in cases:
        f.write(json.dumps(c, ensure_ascii=False) + "\n")
print("generated %d cases" % len(cases), file=sys.stderr)
