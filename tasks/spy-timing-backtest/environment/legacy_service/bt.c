/*
 * bt - the "legacy" backtester for two-state timing rules.
 *
 * This source is compiled into the "legacy" service container only (see the
 * Dockerfile in this folder). Neither the source nor the binary is ever present
 * in the container the agent works in: the agent can only send requests to the
 * service.
 *
 * It must behave exactly like tests/reference_engine.py. Keep the arithmetic
 * in the same order as that file, and compile without fast-math or FMA
 * contraction, so both produce the same IEEE-754 doubles.
 */
#include <ctype.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { T_DD, T_RL, T_SMA, T_TR, T_RV, T_XL };

typedef struct {
    int type, lookback, above, confirm;
    double threshold;
} Cond;

static int n_rows;
static char (*g_date)[11];
static double *g_open, *g_close;

static void die(const char *msg) {
    fprintf(stderr, "bt: %s\n", msg);
    exit(2);
}

/* ---- price file ------------------------------------------------------ */
static int split(char *line, char **out, int max) {
    int n = 0;
    char *q = line;
    while (n < max) {
        out[n++] = q;
        q = strchr(q, ',');
        if (!q) break;
        *q++ = 0;
    }
    return n;
}

static void load_prices(const char *path) {
    FILE *f = fopen(path, "r");
    char line[1024], *cols[32];
    int cap = 0, i_date = -1, i_open = -1, i_close = -1, n, i;
    if (!f) die("cannot open price file");
    if (!fgets(line, sizeof line, f)) die("empty price file");
    line[strcspn(line, "\r\n")] = 0;
    n = split(line, cols, 32);
    for (i = 0; i < n; i++) {
        if (!strcmp(cols[i], "date")) i_date = i;
        if (!strcmp(cols[i], "open")) i_open = i;
        if (!strcmp(cols[i], "close")) i_close = i;
    }
    if (i_date < 0 || i_open < 0 || i_close < 0) die("price file needs date, open and close columns");
    while (fgets(line, sizeof line, f)) {
        line[strcspn(line, "\r\n")] = 0;
        if (!line[0]) continue;
        n = split(line, cols, 32);
        if (n <= i_date || n <= i_open || n <= i_close) die("short row in price file");
        if (n_rows == cap) {
            cap = cap ? cap * 2 : 4096;
            g_date = realloc(g_date, cap * sizeof *g_date);
            g_open = realloc(g_open, cap * sizeof *g_open);
            g_close = realloc(g_close, cap * sizeof *g_close);
            if (!g_date || !g_open || !g_close) die("out of memory");
        }
        strncpy(g_date[n_rows], cols[i_date], 10);
        g_date[n_rows][10] = 0;
        g_open[n_rows] = strtod(cols[i_open], NULL);
        g_close[n_rows] = strtod(cols[i_close], NULL);
        n_rows++;
    }
    fclose(f);
}

/* ---- rule file (a small JSON reader for the rule format) -------------- */
static const char *p;

static void ws(void) {
    while (isspace((unsigned char)*p)) p++;
}

static void expect(char ch) {
    ws();
    if (*p != ch) die("malformed rule file");
    p++;
}

static void str(char *out, size_t cap) {
    size_t i = 0;
    expect('"');
    while (*p && *p != '"') {
        if (i + 1 < cap) out[i++] = *p;
        p++;
    }
    out[i] = 0;
    if (*p != '"') die("malformed rule file");
    p++;
}

static int type_id(const char *s) {
    static const char *names[] = {"drawdown_from_high", "rise_from_low", "close_vs_sma",
                                  "trailing_return", "realized_vol", "rise_from_exit_low"};
    int i;
    for (i = 0; i < 6; i++)
        if (!strcmp(s, names[i])) return i;
    die("unknown condition type");
    return -1;
}

static void parse_cond(Cond *c) {
    char key[32], val[64], *end;
    double v;
    c->type = -1; c->lookback = 0; c->above = 0; c->confirm = 1; c->threshold = 0.0;
    expect('{');
    for (;;) {
        str(key, sizeof key);
        expect(':');
        ws();
        if (*p == '"') {
            str(val, sizeof val);
            if (!strcmp(key, "type")) c->type = type_id(val);
            else if (!strcmp(key, "direction")) c->above = !strcmp(val, "above");
        } else {
            v = strtod(p, &end);
            if (end == p) die("malformed rule file");
            p = end;
            if (!strcmp(key, "lookback")) c->lookback = (int)v;
            else if (!strcmp(key, "threshold")) c->threshold = v;
            else if (!strcmp(key, "confirm")) c->confirm = (int)v;
        }
        ws();
        if (*p == ',') { p++; continue; }
        expect('}');
        break;
    }
    if (c->type < 0) die("condition has no type");
}

static void load_rule(const char *path, Cond *ex, Cond *re) {
    FILE *f = fopen(path, "r");
    static char buf[8192];
    char key[32];
    size_t n;
    int have = 0;
    if (!f) die("cannot open rule file");
    n = fread(buf, 1, sizeof buf - 1, f);
    buf[n] = 0;
    fclose(f);
    p = buf;
    expect('{');
    for (;;) {
        str(key, sizeof key);
        expect(':');
        if (!strcmp(key, "exit")) { parse_cond(ex); have |= 1; }
        else if (!strcmp(key, "reentry")) { parse_cond(re); have |= 2; }
        else die("rule keys must be exit and reentry");
        ws();
        if (*p == ',') { p++; continue; }
        expect('}');
        break;
    }
    if (have != 3) die("rule needs both exit and reentry");
    if (ex->type == T_XL) die("rise_from_exit_low is a re-entry condition");
}

/* ---- conditions ------------------------------------------------------- */
static int need(const Cond *c) {
    switch (c->type) {
    case T_DD: case T_RL: case T_SMA: return c->lookback - 1;
    case T_TR: case T_RV: return c->lookback;
    default: return 0;
    }
}

static int first_defined(const Cond *c) {
    return need(c) + c->confirm - 1;
}

static int directed(double value, const Cond *c, double threshold) {
    return c->above ? value > threshold : value < threshold;
}

static int base(const Cond *c, int s) {
    const double *x = g_close;
    int n = c->lookback, k;
    double v, mean, acc;
    switch (c->type) {
    case T_DD:
        v = x[s - n + 1];
        for (k = s - n + 2; k <= s; k++) if (x[k] > v) v = x[k];
        return x[s] <= (1 - c->threshold) * v;
    case T_RL:
        v = x[s - n + 1];
        for (k = s - n + 2; k <= s; k++) if (x[k] < v) v = x[k];
        return x[s] >= (1 + c->threshold) * v;
    case T_SMA:
        acc = 0.0;
        for (k = s - n + 1; k <= s; k++) acc += x[k];
        return directed(x[s], c, acc / n);
    case T_TR:
        return directed(x[s] / x[s - n] - 1, c, c->threshold);
    case T_RV:
        acc = 0.0;
        for (k = s - n + 1; k <= s; k++) acc += x[k] / x[k - 1] - 1;
        mean = acc / n;
        acc = 0.0;
        for (k = s - n + 1; k <= s; k++) {
            v = (x[k] / x[k - 1] - 1) - mean;
            acc += v * v;
        }
        return directed(sqrt(acc / (n - 1)), c, c->threshold);
    }
    return 0;
}

static int confirmed(const Cond *c, int s) {
    int j;
    if (s < first_defined(c)) return 0;
    for (j = s - c->confirm + 1; j <= s; j++)
        if (!base(c, j)) return 0;
    return 1;
}

/* ---- simulation ------------------------------------------------------- */
static char *positions(const Cond *ex, const Cond *re, int delay) {
    char *pos = malloc(n_rows + 1), *out;
    int warm = first_defined(ex) > first_defined(re) ? first_defined(ex) : first_defined(re);
    int invested = 1, streak = 0, i, s;
    double low = INFINITY;
    if (!pos) die("out of memory");
    pos[0] = 1;
    for (i = 1; i < n_rows; i++) {
        s = i - 1;
        if (invested) {
            if (s >= warm && confirmed(ex, s)) { invested = 0; low = INFINITY; streak = 0; }
        } else if (re->type == T_XL) {
            if (g_close[s] < low) low = g_close[s];
            streak = g_close[s] >= (1 + re->threshold) * low ? streak + 1 : 0;
            if (streak >= re->confirm) invested = 1;
        } else if (confirmed(re, s)) {
            invested = 1;
        }
        pos[i] = (char)invested;
    }
    if (delay <= 0) return pos;
    out = malloc(n_rows + 1);
    if (!out) die("out of memory");
    for (i = 0; i < n_rows; i++) out[i] = i < delay ? 1 : pos[i - delay];
    free(pos);
    return out;
}

int main(int argc, char **argv) {
    const char *prices = NULL, *rule = NULL, *start = NULL, *end = NULL;
    int delay = 0, i, a = -1, b = -1, cash = 0;
    Cond ex, re;
    char *pos;
    double wealth = 10000.0, hold;
    for (i = 1; i + 1 < argc; i += 2) {
        if (!strcmp(argv[i], "--prices")) prices = argv[i + 1];
        else if (!strcmp(argv[i], "--rule")) rule = argv[i + 1];
        else if (!strcmp(argv[i], "--start")) start = argv[i + 1];
        else if (!strcmp(argv[i], "--end")) end = argv[i + 1];
        else if (!strcmp(argv[i], "--delay")) delay = atoi(argv[i + 1]);
        else die("unknown option");
    }
    if (!prices || !rule || !start || !end || i != argc) {
        fprintf(stderr, "usage: bt --prices FILE --rule RULE.json --start YYYY-MM-DD --end YYYY-MM-DD [--delay D]\n");
        return 2;
    }
    load_prices(prices);
    load_rule(rule, &ex, &re);
    for (i = 0; i < n_rows; i++) {
        if (a < 0 && strcmp(g_date[i], start) >= 0) a = i;
        if (strcmp(g_date[i], end) <= 0) b = i;
    }
    if (a < 0 || b < 0 || b <= a) die("the period must contain at least two sessions");
    pos = positions(&ex, &re, delay);
    for (i = a; i < b; i++) {
        if (pos[i]) wealth *= g_open[i + 1] / g_open[i];
        else cash++;
    }
    hold = 10000.0 * g_open[b] / g_open[a];
    printf("{\n  \"first_open_date\": \"%s\",\n  \"last_open_date\": \"%s\",\n"
           "  \"position_at_first_open\": \"%s\",\n  \"cash_sessions\": %d,\n"
           "  \"strategy_wealth\": %.17g,\n  \"buy_and_hold_wealth\": %.17g,\n  \"ratio\": %.17g\n}\n",
           g_date[a], g_date[b], pos[a] ? "INVESTED" : "CASH", cash, wealth, hold, wealth / hold);
    return 0;
}
