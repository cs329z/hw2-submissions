package main

import (
	"io"
	"math/big"
	"os"
	"strconv"
	"strings"
	"unicode/utf8"
)

const ws = " \t"

type fail struct {
	code int
	msg  string
}

type options struct {
	path       string
	jsonOut    bool
	strict     bool
	ignoreCase bool
	minRows    int64
	clipSet    bool
	clip       int
	foldOut    bool
	roll       bool
	ops        []operation
}

type operation struct {
	kind string
	col  string
	val  string
}

type record struct {
	line   int
	fields []string
}

func foldText(value string) string {
	var builder strings.Builder
	for _, char := range value {
		if folded, ok := foldMap[char]; ok {
			builder.WriteString(folded)
		} else {
			builder.WriteRune(char)
		}
	}
	return builder.String()
}

func asciiLower(value string) string {
	bytes := []byte(value)
	for i, char := range bytes {
		if char >= 'A' && char <= 'Z' {
			bytes[i] = char + 32
		}
	}
	return string(bytes)
}

func isColumn(name string) bool {
	if name == "" {
		return false
	}
	for i := 0; i < len(name); i++ {
		char := name[i]
		if i == 0 {
			if !((char >= 'A' && char <= 'Z') || (char >= 'a' && char <= 'z') || char == '_') {
				return false
			}
			continue
		}
		if !((char >= 'A' && char <= 'Z') || (char >= 'a' && char <= 'z') || (char >= '0' && char <= '9') || char == '_') {
			return false
		}
	}
	return true
}

func validMinRows(value string) (int64, bool) {
	if value == "" {
		return 0, false
	}
	for i := 0; i < len(value); i++ {
		if value[i] < '0' || value[i] > '9' {
			return 0, false
		}
	}
	if len(value) > 1 && value[0] == '0' {
		return 0, false
	}
	parsed, err := strconv.ParseInt(value, 10, 64)
	if err != nil {
		return 0, false
	}
	return parsed, true
}

func parseInt(value string) *big.Int {
	if value == "" {
		return nil
	}
	digits := value
	if value[0] == '-' {
		digits = value[1:]
	}
	if digits == "" {
		return nil
	}
	for i := 0; i < len(digits); i++ {
		if digits[i] < '0' || digits[i] > '9' {
			return nil
		}
	}
	parsed := new(big.Int)
	if _, ok := parsed.SetString(value, 10); !ok {
		return nil
	}
	return parsed
}

func pyDivModBig(a, b *big.Int) (*big.Int, *big.Int) {
	quotient := new(big.Int)
	remainder := new(big.Int)
	quotient.QuoRem(a, b, remainder)
	if remainder.Sign() != 0 && a.Sign() < 0 {
		quotient.Sub(quotient, big.NewInt(1))
		remainder.Add(remainder, b)
	}
	return quotient, remainder
}

func halfEvenBig(numer, denom *big.Int) *big.Int {
	quotient, remainder := pyDivModBig(numer, denom)
	twice := new(big.Int).Mul(remainder, big.NewInt(2))
	if twice.Cmp(denom) < 0 || (twice.Cmp(denom) == 0 && quotient.Bit(0) == 0) {
		return quotient
	}
	return quotient.Add(quotient, big.NewInt(1))
}

func decodeAmt(raw string) (string, bool) {
	if isPlainInteger(raw) {
		number := parseInt(raw)
		if number == nil {
			return "", false
		}
		return number.String(), true
	}
	if raw == "" {
		return "", false
	}
	chars := []rune(raw)
	last := chars[len(chars)-1]
	body := string(chars[:len(chars)-1])
	for _, char := range body {
		if char < '0' || char > '9' {
			return "", false
		}
	}
	digit, ok := overpunchDigit(last)
	if !ok {
		return "", false
	}
	number := body + digit.digit
	if digit.negative {
		number = "-" + number
	}
	parsed := parseInt(number)
	if parsed == nil {
		return "", false
	}
	return parsed.String(), true
}

type overpunch struct {
	digit    string
	negative bool
}

func overpunchDigit(last rune) (overpunch, bool) {
	switch last {
	case '{':
		return overpunch{"0", false}, true
	case 'A':
		return overpunch{"1", false}, true
	case 'B':
		return overpunch{"2", false}, true
	case 'C':
		return overpunch{"3", false}, true
	case 'D':
		return overpunch{"4", false}, true
	case 'E':
		return overpunch{"5", false}, true
	case 'F':
		return overpunch{"6", false}, true
	case 'G':
		return overpunch{"7", false}, true
	case 'H':
		return overpunch{"8", false}, true
	case 'I':
		return overpunch{"9", false}, true
	case '}':
		return overpunch{"0", true}, true
	case 'J':
		return overpunch{"1", true}, true
	case 'K':
		return overpunch{"2", true}, true
	case 'L':
		return overpunch{"3", true}, true
	case 'M':
		return overpunch{"4", true}, true
	case 'N':
		return overpunch{"5", true}, true
	case 'O':
		return overpunch{"6", true}, true
	case 'P':
		return overpunch{"7", true}, true
	case 'Q':
		return overpunch{"8", true}, true
	case 'R':
		return overpunch{"9", true}, true
	default:
		return overpunch{}, false
	}
}

func isPlainInteger(raw string) bool {
	if raw == "" {
		return false
	}
	digits := raw
	if raw[0] == '-' {
		digits = raw[1:]
	}
	if digits == "" {
		return false
	}
	for i := 0; i < len(digits); i++ {
		if digits[i] < '0' || digits[i] > '9' {
			return false
		}
	}
	return true
}

func clipText(value string, limit int) string {
	chars := []rune(value)
	if len(chars) <= limit {
		return value
	}
	return string(chars[:limit])
}

func parseArgs(argv []string) (options, *fail) {
	opts := options{}
	seenSums := map[string]bool{}
	pathSet := false
	for index := 0; index < len(argv); index++ {
		arg := argv[index]
		switch arg {
		case "--json":
			opts.jsonOut = true
		case "--fold":
			opts.foldOut = true
		case "--roll":
			opts.roll = true
		case "--strict":
			opts.strict = true
		case "--ignore-case":
			opts.ignoreCase = true
		case "--min-rows", "--sum", "--where", "--clip", "--match", "--fee-bps", "--split":
			if index+1 >= len(argv) {
				return opts, &fail{2, "foldq: missing value: " + arg}
			}
			value := argv[index+1]
			index++
			switch arg {
			case "--min-rows":
				parsed, ok := validMinRows(value)
				if !ok {
					return opts, &fail{2, "foldq: bad min-rows: " + value}
				}
				opts.minRows = parsed
			case "--sum":
				if seenSums[value] {
					return opts, &fail{2, "foldq: duplicate sum: " + value}
				}
				seenSums[value] = true
				opts.ops = append(opts.ops, operation{kind: "sum", col: value})
			case "--where":
				column, expected, ok := strings.Cut(value, "=")
				if !ok || column == "" {
					return opts, &fail{2, "foldq: bad where: " + value}
				}
				opts.ops = append(opts.ops, operation{kind: "where", col: column, val: expected})
			case "--clip":
				parsed, ok := validMinRows(value)
				if !ok || parsed > int64(int(^uint(0)>>1)) {
					return opts, &fail{2, "foldq: bad clip: " + value}
				}
				opts.clipSet = true
				opts.clip = int(parsed)
			case "--match":
				opts.ops = append(opts.ops, operation{kind: "match", col: "note", val: value})
			case "--fee-bps":
				parsed, ok := validMinRows(value)
				if !ok {
					return opts, &fail{2, "foldq: bad fee-bps: " + value}
				}
				opts.ops = append(opts.ops, operation{kind: "fee", col: "amt", val: strconv.FormatInt(parsed, 10)})
			default:
				parsed, ok := validMinRows(value)
				if !ok || parsed < 1 {
					return opts, &fail{2, "foldq: bad split: " + value}
				}
				opts.ops = append(opts.ops, operation{kind: "split", col: "amt", val: strconv.FormatInt(parsed, 10)})
			}
		default:
			if strings.HasPrefix(arg, "-") && arg != "-" {
				return opts, &fail{2, "foldq: unknown flag: " + arg}
			}
			if pathSet {
				return opts, &fail{2, "foldq: unexpected argument: " + arg}
			}
			opts.path = arg
			pathSet = true
		}
	}
	if !pathSet {
		return opts, &fail{2, "foldq: missing file"}
	}
	return opts, nil
}

func parseDocument(text string) ([]record, *fail) {
	text = strings.ReplaceAll(text, "\r\n", "\n")
	text = strings.ReplaceAll(text, "\r", "\n")
	length := len(text)
	index := 0
	line := 1
	var records []record

	failAt := func(msgLine int, message string) *fail {
		return &fail{3, "foldq: line " + strconv.Itoa(msgLine) + ": " + message}
	}

	for index < length {
		scan := index
		for scan < length && (text[scan] == ' ' || text[scan] == '\t') {
			scan++
		}
		if scan >= length {
			break
		}
		if text[scan] == '\n' {
			line++
			index = scan + 1
			continue
		}
		if text[scan] == '#' {
			index = scan
			for index < length && text[index] != '\n' {
				index++
			}
			if index < length {
				line++
				index++
			}
			continue
		}

		startLine := line
		var fields []string
		var buf []byte
		inQuote := false
		quoted := false
		quoteLine := startLine
		closed := false

		flush := func() {
			if quoted {
				fields = append(fields, string(buf))
			} else {
				fields = append(fields, strings.Trim(string(buf), ws))
			}
			buf = buf[:0]
			quoted = false
		}

		for index < length {
			char := text[index]
			if inQuote {
				if char == '"' {
					if index+1 < length && text[index+1] == '"' {
						buf = append(buf, '"')
						index += 2
						continue
					}
					inQuote = false
					index++
					continue
				}
				if char == '\n' {
					line++
				}
				buf = append(buf, char)
				index++
				continue
			}
			if char == '"' {
				if quoted || strings.Trim(string(buf), ws) != "" {
					message := "unexpected quote"
					if quoted {
						message = "trailing junk"
					}
					return nil, failAt(line, message)
				}
				buf = buf[:0]
				inQuote = true
				quoted = true
				quoteLine = line
				index++
				continue
			}
			if (char == ' ' || char == '\t') && quoted {
				index++
				continue
			}
			if char == ';' {
				flush()
				index++
				continue
			}
			if char == '\n' {
				flush()
				index++
				line++
				closed = true
				break
			}
			if quoted {
				return nil, failAt(line, "trailing junk")
			}
			if char == '\\' && index+1 < length && text[index+1] == '\n' {
				index += 2
				line++
				continue
			}
			buf = append(buf, char)
			index++
		}
		if !closed {
			if inQuote {
				return nil, failAt(quoteLine, "unclosed quote")
			}
			flush()
		}
		records = append(records, record{line: startLine, fields: fields})
	}
	return records, nil
}

func jsonEscape(value string) string {
	var builder strings.Builder
	for i := 0; i < len(value); i++ {
		char := value[i]
		switch char {
		case '"':
			builder.WriteString(`\"`)
		case '\\':
			builder.WriteString(`\\`)
		case '\b':
			builder.WriteString(`\b`)
		case '\f':
			builder.WriteString(`\f`)
		case '\n':
			builder.WriteString(`\n`)
		case '\r':
			builder.WriteString(`\r`)
		case '\t':
			builder.WriteString(`\t`)
		default:
			if char < 32 {
				builder.WriteString(`\u00`)
				const hex = "0123456789abcdef"
				builder.WriteByte(hex[char>>4])
				builder.WriteByte(hex[char&15])
			} else {
				builder.WriteByte(char)
			}
		}
	}
	return builder.String()
}

func rollBytes(acc uint32, data []byte) uint32 {
	for _, b := range data {
		acc += uint32(b)
		acc = (acc << 5) | (acc >> 27)
	}
	return acc
}

func rollRows(columns []string, rows []map[string]string) uint32 {
	acc := uint32(0)
	for index, row := range rows {
		if index > 0 {
			acc = rollBytes(acc, []byte{byte(acc)})
		}
		for _, name := range columns {
			acc = rollBytes(acc, []byte(row[name]))
		}
	}
	return acc
}

func render(columns []string, rows []map[string]string, sums []sumValue, haveSums bool, jsonOut bool, fee *big.Int, splitBase *big.Int, splitRem *big.Int, rollSet bool, roll uint32) string {
	if jsonOut {
		var builder strings.Builder
		builder.WriteString(`{"columns":[`)
		for i, name := range columns {
			if i > 0 {
				builder.WriteByte(',')
			}
			builder.WriteByte('"')
			builder.WriteString(jsonEscape(name))
			builder.WriteByte('"')
		}
		builder.WriteString(`],"rows":[`)
		for i, row := range rows {
			if i > 0 {
				builder.WriteByte(',')
			}
			builder.WriteByte('{')
			for colIndex, name := range columns {
				if colIndex > 0 {
					builder.WriteByte(',')
				}
				builder.WriteByte('"')
				builder.WriteString(jsonEscape(name))
				builder.WriteString(`":"`)
				builder.WriteString(jsonEscape(row[name]))
				builder.WriteByte('"')
			}
			builder.WriteByte('}')
		}
		builder.WriteByte(']')
		if haveSums {
			builder.WriteString(`,"sums":{`)
			for i, item := range sums {
				if i > 0 {
					builder.WriteByte(',')
				}
				builder.WriteByte('"')
				builder.WriteString(jsonEscape(item.name))
				builder.WriteString(`":`)
				builder.WriteString(item.total.String())
			}
			builder.WriteByte('}')
		}
		if fee != nil {
			builder.WriteString(`,"fee":`)
			builder.WriteString(fee.String())
		}
		if splitBase != nil {
			builder.WriteString(`,"split":{"base":`)
			builder.WriteString(splitBase.String())
			builder.WriteString(`,"rem":`)
			builder.WriteString(splitRem.String())
			builder.WriteByte('}')
		}
		if rollSet {
			builder.WriteString(`,"roll":`)
			builder.WriteString(strconv.FormatUint(uint64(roll), 10))
		}
		builder.WriteString("}\n")
		return builder.String()
	}

	var builder strings.Builder
	if len(columns) == 0 {
		builder.WriteString("columns:\n")
	} else {
		builder.WriteString("columns: ")
		for i, name := range columns {
			if i > 0 {
				builder.WriteString(", ")
			}
			builder.WriteString(name)
		}
		builder.WriteByte('\n')
	}
	builder.WriteString("rows: ")
	builder.WriteString(strconv.Itoa(len(rows)))
	builder.WriteByte('\n')
	if haveSums {
		for _, item := range sums {
			builder.WriteString("sum:")
			builder.WriteString(item.name)
			builder.WriteString(": ")
			builder.WriteString(item.total.String())
			builder.WriteByte('\n')
		}
	}
	if fee != nil {
		builder.WriteString("fee: ")
		builder.WriteString(fee.String())
		builder.WriteByte('\n')
	}
	if splitBase != nil {
		builder.WriteString("split: ")
		builder.WriteString(splitBase.String())
		builder.WriteByte(' ')
		builder.WriteString(splitRem.String())
		builder.WriteByte('\n')
	}
	if rollSet {
		builder.WriteString("roll: ")
		builder.WriteString(strconv.FormatUint(uint64(roll), 10))
		builder.WriteByte('\n')
	}
	return builder.String()
}

type sumValue struct {
	name  string
	total *big.Int
}

func execute(opts options, text string) (int, string, string, *fail) {
	records, parseErr := parseDocument(text)
	if parseErr != nil {
		return 0, "", "", parseErr
	}
	if len(records) == 0 {
		for _, op := range opts.ops {
			return 0, "", "", &fail{2, "foldq: unknown column: " + op.col}
		}
		report := render(nil, nil, nil, false, opts.jsonOut, nil, nil, nil, opts.roll, 0)
		if opts.minRows > 0 {
			return 4, report, "foldq: min-rows not met: 0 < " + strconv.FormatInt(opts.minRows, 10) + "\n", nil
		}
		return 0, report, "", nil
	}

	headerLine := records[0].line
	header := records[0].fields
	for _, name := range header {
		if !isColumn(name) {
			return 0, "", "", &fail{3, "foldq: line " + strconv.Itoa(headerLine) + ": bad column name: " + name}
		}
	}
	seen := map[string]bool{}
	for _, name := range header {
		if seen[name] {
			return 0, "", "", &fail{3, "foldq: line " + strconv.Itoa(headerLine) + ": duplicate column: " + name}
		}
		seen[name] = true
	}

	type rowRecord struct {
		line int
		row  map[string]string
	}
	var data []rowRecord
	width := len(header)
	for _, item := range records[1:] {
		if len(item.fields) != width {
			return 0, "", "", &fail{3, "foldq: line " + strconv.Itoa(item.line) + ": expected " + strconv.Itoa(width) + " fields, got " + strconv.Itoa(len(item.fields))}
		}
		row := map[string]string{}
		for i, name := range header {
			row[name] = item.fields[i]
		}
		data = append(data, rowRecord{line: item.line, row: row})
	}

	for _, op := range opts.ops {
		if !seen[op.col] {
			return 0, "", "", &fail{2, "foldq: unknown column: " + op.col}
		}
	}

	if opts.strict {
		for _, item := range data {
			for _, name := range header {
				if item.row[name] == "" {
					return 0, "", "", &fail{3, "foldq: line " + strconv.Itoa(item.line) + ": empty field " + name}
				}
			}
		}
	}

	if seen["amt"] {
		for i := range data {
			decoded, ok := decodeAmt(data[i].row["amt"])
			if !ok {
				return 0, "", "", &fail{3, "foldq: line " + strconv.Itoa(data[i].line) + ": column amt: not an integer"}
			}
			data[i].row["amt"] = decoded
		}
	}

	if opts.clipSet {
		for i := range data {
			for _, name := range header {
				if name == "amt" {
					continue
				}
				data[i].row[name] = clipText(data[i].row[name], opts.clip)
			}
		}
	}

	body := data
	var trailer *rowRecord
	if seen["acct"] && seen["amt"] {
		body = nil
		for i := range data {
			if data[i].row["acct"] == "TOTAL" {
				if trailer != nil {
					return 0, "", "", &fail{3, "foldq: line " + strconv.Itoa(data[i].line) + ": duplicate trailer"}
				}
				copyRow := data[i]
				trailer = &copyRow
			} else {
				body = append(body, data[i])
			}
		}
	}

	trailerError := ""
	if trailer != nil {
		need := new(big.Int)
		for _, item := range body {
			need.Add(need, parseInt(item.row["amt"]))
		}
		have := parseInt(trailer.row["amt"])
		if have.Cmp(need) != 0 {
			trailerError = "foldq: trailer mismatch: " + have.String() + " != " + need.String() + "\n"
		}
	}

	var filtered []rowRecord
	for _, item := range body {
		keep := true
		for _, op := range opts.ops {
			if op.kind != "where" {
				continue
			}
			actual := item.row[op.col]
			matched := actual == op.val
			if opts.ignoreCase {
				matched = foldText(actual) == foldText(op.val)
			}
			if !matched {
				keep = false
				break
			}
		}
		if keep {
			filtered = append(filtered, item)
		}
	}

	var needle string
	haveMatch := false
	for _, op := range opts.ops {
		if op.kind == "match" {
			needle = foldText(op.val)
			haveMatch = true
		}
	}
	if haveMatch {
		kept := make([]rowRecord, 0, len(filtered))
		for _, item := range filtered {
			if strings.Contains(foldText(item.row["note"]), needle) {
				kept = append(kept, item)
			}
		}
		filtered = kept
	}

	var sums []sumValue
	haveSums := false
	for _, op := range opts.ops {
		if op.kind != "sum" {
			continue
		}
		haveSums = true
		total := new(big.Int)
		for _, item := range filtered {
			raw := item.row[op.col]
			if raw == "" {
				continue
			}
			value := parseInt(raw)
			if value == nil {
				return 0, "", "", &fail{3, "foldq: line " + strconv.Itoa(item.line) + ": column " + op.col + ": not an integer"}
			}
			total.Add(total, value)
		}
		sums = append(sums, sumValue{name: op.col, total: total})
	}

	var fee *big.Int
	for _, op := range opts.ops {
		if op.kind != "fee" {
			continue
		}
		amountTotal := new(big.Int)
		for _, item := range filtered {
			amountTotal.Add(amountTotal, parseInt(item.row["amt"]))
		}
		bps := parseInt(op.val)
		product := new(big.Int).Mul(amountTotal, bps)
		fee = halfEvenBig(product, big.NewInt(10000))
	}

	var splitBase *big.Int
	var splitRem *big.Int
	for _, op := range opts.ops {
		if op.kind != "split" {
			continue
		}
		splitBase = new(big.Int)
		splitRem = new(big.Int)
		divisor := parseInt(op.val)
		for _, item := range filtered {
			base, rem := pyDivModBig(parseInt(item.row["amt"]), divisor)
			splitBase.Add(splitBase, base)
			splitRem.Add(splitRem, rem)
		}
	}

	rows := make([]map[string]string, 0, len(filtered))
	for _, item := range filtered {
		row := item.row
		if opts.foldOut {
			row = make(map[string]string, len(item.row))
			for _, name := range header {
				value := item.row[name]
				if name != "amt" {
					value = foldText(value)
				}
				row[name] = value
			}
		}
		rows = append(rows, row)
	}
	rollValue := uint32(0)
	if opts.roll {
		rollValue = rollRows(header, rows)
	}
	report := render(header, rows, sums, haveSums, opts.jsonOut, fee, splitBase, splitRem, opts.roll, rollValue)
	if trailerError != "" {
		return 4, report, trailerError, nil
	}
	if int64(len(filtered)) < opts.minRows {
		return 4, report, "foldq: min-rows not met: " + strconv.Itoa(len(filtered)) + " < " + strconv.FormatInt(opts.minRows, 10) + "\n", nil
	}
	return 0, report, "", nil
}

func run(argv []string) (int, []byte, []byte) {
	opts, argErr := parseArgs(argv)
	if argErr != nil {
		return argErr.code, nil, []byte(argErr.msg + "\n")
	}
	var data []byte
	var readErr error
	if opts.path == "-" {
		data, readErr = io.ReadAll(os.Stdin)
	} else {
		data, readErr = os.ReadFile(opts.path)
	}
	if readErr != nil || !utf8.Valid(data) {
		return 1, nil, []byte("foldq: cannot read: " + opts.path + "\n")
	}
	code, out, errText, execErr := execute(opts, string(data))
	if execErr != nil {
		return execErr.code, nil, []byte(execErr.msg + "\n")
	}
	return code, []byte(out), []byte(errText)
}

func main() {
	code, stdout, stderr := run(os.Args[1:])
	_, _ = os.Stdout.Write(stdout)
	_, _ = os.Stderr.Write(stderr)
	os.Exit(code)
}
