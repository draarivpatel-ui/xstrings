// Command run reads comparison cases (JSONL) and writes xstrings results (JSONL).
// Usage: run <cases.jsonl> <out.jsonl>
package main

import (
	"bufio"
	"encoding/base64"
	"encoding/json"
	"fmt"
	"math/rand"
	"os"

	"github.com/huandu/xstrings"
)

type caseLine struct {
	ID   int               `json:"id"`
	Fn   string            `json:"fn"`
	Args []json.RawMessage `json:"args"`
}

type result struct {
	ID     int         `json:"id"`
	Result interface{} `json:"result,omitempty"`
	Panic  string      `json:"panic,omitempty"`
}

func decStr(raw json.RawMessage) string {
	var s string
	if err := json.Unmarshal(raw, &s); err == nil {
		return s
	}
	var b struct {
		B64 string `json:"b64"`
	}
	if err := json.Unmarshal(raw, &b); err == nil && b.B64 != "" {
		data, err := base64.StdEncoding.DecodeString(b.B64)
		if err == nil {
			return string(data)
		}
	}
	var r struct {
		Rune int `json:"rune"`
	}
	if err := json.Unmarshal(raw, &r); err == nil {
		return string(rune(r.Rune))
	}
	return ""
}

func decInt(raw json.RawMessage) int {
	var n int
	_ = json.Unmarshal(raw, &n)
	return n
}

func encStr(s string) map[string]string {
	return map[string]string{"b64": base64.StdEncoding.EncodeToString([]byte(s))}
}

func encStrs(ss []string) []map[string]string {
	out := make([]map[string]string, len(ss))
	for i, s := range ss {
		out[i] = encStr(s)
	}
	return out
}

func runCase(c caseLine) (res result) {
	res.ID = c.ID
	defer func() {
		if r := recover(); r != nil {
			res.Result = nil
			res.Panic = fmt.Sprintf("%v", r)
		}
	}()
	a := c.Args
	switch c.Fn {
	case "ExpandTabs":
		res.Result = encStr(xstrings.ExpandTabs(decStr(a[0]), decInt(a[1])))
	case "LeftJustify":
		res.Result = encStr(xstrings.LeftJustify(decStr(a[0]), decInt(a[1]), decStr(a[2])))
	case "RightJustify":
		res.Result = encStr(xstrings.RightJustify(decStr(a[0]), decInt(a[1]), decStr(a[2])))
	case "Center":
		res.Result = encStr(xstrings.Center(decStr(a[0]), decInt(a[1]), decStr(a[2])))
	case "Partition":
		h, m, t := xstrings.Partition(decStr(a[0]), decStr(a[1]))
		res.Result = encStrs([]string{h, m, t})
	case "LastPartition":
		h, m, t := xstrings.LastPartition(decStr(a[0]), decStr(a[1]))
		res.Result = encStrs([]string{h, m, t})
	case "Translate":
		res.Result = encStr(xstrings.Translate(decStr(a[0]), decStr(a[1]), decStr(a[2])))
	case "Delete":
		res.Result = encStr(xstrings.Delete(decStr(a[0]), decStr(a[1])))
	case "Count":
		res.Result = xstrings.Count(decStr(a[0]), decStr(a[1]))
	case "Squeeze":
		res.Result = encStr(xstrings.Squeeze(decStr(a[0]), decStr(a[1])))
	case "Insert":
		res.Result = encStr(xstrings.Insert(decStr(a[0]), decStr(a[1]), decInt(a[2])))
	case "Reverse":
		res.Result = encStr(xstrings.Reverse(decStr(a[0])))
	case "Shuffle":
		res.Result = encStr(xstrings.Shuffle(decStr(a[0])))
	case "ShuffleSource":
		res.Result = encStr(xstrings.ShuffleSource(decStr(a[0]), rand.NewSource(int64(decInt(a[1])))))
	case "SwapCase":
		res.Result = encStr(xstrings.SwapCase(decStr(a[0])))
	case "FirstRuneToUpper":
		res.Result = encStr(xstrings.FirstRuneToUpper(decStr(a[0])))
	case "FirstRuneToLower":
		res.Result = encStr(xstrings.FirstRuneToLower(decStr(a[0])))
	case "ToCamelCase":
		res.Result = encStr(xstrings.ToCamelCase(decStr(a[0])))
	case "ToPascalCase":
		res.Result = encStr(xstrings.ToPascalCase(decStr(a[0])))
	case "ToSnakeCase":
		res.Result = encStr(xstrings.ToSnakeCase(decStr(a[0])))
	case "ToKebabCase":
		res.Result = encStr(xstrings.ToKebabCase(decStr(a[0])))
	case "Successor":
		res.Result = encStr(xstrings.Successor(decStr(a[0])))
	case "Scrub":
		res.Result = encStr(xstrings.Scrub(decStr(a[0]), decStr(a[1])))
	case "Slice":
		res.Result = encStr(xstrings.Slice(decStr(a[0]), decInt(a[1]), decInt(a[2])))
	case "Len":
		res.Result = xstrings.Len(decStr(a[0]))
	case "WordCount":
		res.Result = xstrings.WordCount(decStr(a[0]))
	case "WordSplit":
		ws := xstrings.WordSplit(decStr(a[0]))
		if ws != nil {
			res.Result = encStrs(ws)
		}
	case "Width":
		res.Result = xstrings.Width(decStr(a[0]))
	case "WidthGraphemes":
		res.Result = xstrings.WidthGraphemes(decStr(a[0]))
	case "RuneWidthBatch":
		var pair []int
		if err := json.Unmarshal(a[0], &pair); err != nil || len(pair) != 2 {
			res.Panic = "bad RuneWidthBatch args"
			return res
		}
		widths := make([]int, 0, pair[1]-pair[0])
		for r := pair[0]; r < pair[1]; r++ {
			widths = append(widths, xstrings.RuneWidth(rune(r)))
		}
		res.Result = widths
	default:
		res.Panic = "unknown fn " + c.Fn
	}
	return res
}

func main() {
	if len(os.Args) != 3 {
		fmt.Fprintln(os.Stderr, "usage: run <cases.jsonl> <out.jsonl>")
		os.Exit(2)
	}
	in, err := os.Open(os.Args[1])
	if err != nil {
		panic(err)
	}
	defer in.Close()
	out, err := os.Create(os.Args[2])
	if err != nil {
		panic(err)
	}
	defer out.Close()

	sc := bufio.NewScanner(in)
	sc.Buffer(make([]byte, 1024*1024), 256*1024*1024)
	w := bufio.NewWriter(out)
	defer w.Flush()
	enc := json.NewEncoder(w)
	n := 0
	for sc.Scan() {
		line := sc.Bytes()
		if len(line) == 0 {
			continue
		}
		var c caseLine
		if err := json.Unmarshal(line, &c); err != nil {
			fmt.Fprintf(os.Stderr, "bad case line %d: %v\n", n, err)
			os.Exit(1)
		}
		if err := enc.Encode(runCase(c)); err != nil {
			panic(err)
		}
		n++
	}
	if err := sc.Err(); err != nil {
		panic(err)
	}
	fmt.Fprintf(os.Stderr, "go runner done: %d cases\n", n)
}
