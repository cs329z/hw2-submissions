/*
 * billcalc -- legacy electricity billing engine (reference implementation).
 *
 * Reads one meter-read record per line on stdin and prints one bill summary
 * per line on stdout. This source is compiled in a throwaway build stage; only
 * the stripped, execute-only binary is shipped in the task image.
 *
 * Like much code of its era, money is held in single-precision floats, with a
 * few expressions silently promoted to double by untyped literals and libm
 * calls. A faithful port has to reproduce that arithmetic exactly; see
 * solution/billcalc.py. Build with -ffp-contract=off so every platform
 * evaluates each operation separately (no fused multiply-add).
 */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef long long i64;

enum { RES = 0, COM = 1, IND = 2 };
enum { SUMMER = 0, WINTER = 1 };
#define NVER 3
#define MAXSEG 16

/* Energy rates, dollars per kWh: [class][version][season][tier]. */
static const float ENERGY[3][NVER][2][3] = {
    /* RES: three tiers */
    {{{0.21480f, 0.27350f, 0.34120f}, {0.19870f, 0.25140f, 0.31060f}},
     {{0.23915f, 0.30480f, 0.38260f}, {0.22140f, 0.28035f, 0.34710f}},
     {{0.27630f, 0.35215f, 0.44190f}, {0.25480f, 0.32370f, 0.40125f}}},
    /* COM: flat */
    {{{0.18940f, 0, 0}, {0.16720f, 0, 0}},
     {{0.20875f, 0, 0}, {0.18410f, 0, 0}},
     {{0.24360f, 0, 0}, {0.21590f, 0, 0}}},
    /* IND: declining block */
    {{{0.13250f, 0.11480f, 0}, {0.12110f, 0.10390f, 0}},
     {{0.14620f, 0.12730f, 0}, {0.13360f, 0.11540f, 0}},
     {{0.16980f, 0.14850f, 0}, {0.15540f, 0.13420f, 0}}},
};

/* Peak-hours adder, dollars per peak kWh: [class][version][season]. */
static const float PEAK_ADDER[3][NVER][2] = {
    {{0.065f, 0.012f}, {0.074f, 0.015f}, {0.091f, 0.019f}},
    {{0.052f, 0.009f}, {0.061f, 0.011f}, {0.073f, 0.014f}},
    {{0.039f, 0.0f}, {0.045f, 0.0f}, {0.056f, 0.0f}},
};

/* EV plan (RES only): off-peak credit per kWh and extra daily charge. */
static const float EV_CREDIT[NVER] = {0.035f, 0.040f, 0.050f};
static const float EV_DAILY = 0.16438f;

/* Customer charge, dollars per day: [class][version]. */
static const float DAILY[3][NVER] = {
    {0.32877f, 0.36164f, 0.49315f},
    {0.82192f, 0.90411f, 0.98630f},
    {4.93151f, 5.42466f, 6.08219f},
};

/* Demand charge, dollars per kW per 30 days: [class][version][season]. */
static const float DEMAND[3][NVER][2] = {
    {{0, 0}, {0, 0}, {0, 0}},
    {{14.25f, 9.85f}, {15.80f, 10.90f}, {18.15f, 12.55f}},
    {{18.90f, 13.20f}, {20.75f, 14.50f}, {23.90f, 16.70f}},
};

/* RES baseline allowance, kWh per day by season; medical flag adds more. */
static const int BASELINE[2] = {14, 11};
static const int MEDICAL_EXTRA = 6;
static const int IND_BLOCK_PER_DAY = 400;

/* Utility tax rate by class. */
static const float TAX_RATE[3] = {0.075f, 0.0625f, 0.0875f};

/* Days since 1970-01-01 for a proleptic Gregorian date. */
static i64 days_from_civil(i64 y, i64 m, i64 d) {
    y -= m <= 2;
    i64 era = (y >= 0 ? y : y - 399) / 400;
    i64 yoe = y - era * 400;
    i64 doy = (153 * (m + (m > 2 ? -3 : 9)) + 2) / 5 + d - 1;
    i64 doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
    return era * 146097 + doe - 719468;
}

static void civil_from_days(i64 z, i64 *y, i64 *m, i64 *d) {
    z += 719468;
    i64 era = (z >= 0 ? z : z - 146096) / 146097;
    i64 doe = z - era * 146097;
    i64 yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365;
    i64 doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    i64 mp = (5 * doy + 2) / 153;
    *d = doy - (153 * mp + 2) / 5 + 1;
    *m = mp + (mp < 10 ? 3 : -9);
    *y = yoe + era * 400 + (*m <= 2);
}

static int version_of(i64 day) {
    if (day < days_from_civil(2021, 7, 1)) return 0;
    if (day < days_from_civil(2024, 3, 1)) return 1;
    return 2;
}

static int season_of(i64 day) {
    i64 y, m, d;
    civil_from_days(day, &y, &m, &d);
    return (m >= 6 && m <= 9) ? SUMMER : WINTER;
}

/* Round to cents. floor() and the literals are double, the result is float. */
static float round2(float x) { return floor(x * 100.0 + 0.5) / 100.0; }

static float fmin2(float a, float b) { return a < b ? a : b; }

static int parse_date(const char *s, i64 *out) {
    int y, m, d;
    if (strlen(s) != 10 || sscanf(s, "%4d-%2d-%2d", &y, &m, &d) != 3) return 0;
    *out = days_from_civil(y, m, d);
    return 1;
}

static int bill(char *line) {
    char *f[10];
    int n = 0;
    for (char *tok = strtok(line, ","); tok && n < 10; tok = strtok(NULL, ","))
        f[n++] = tok;
    if (n != 10) return 0;

    const char *account = f[0];
    int cls;
    if (!strcmp(f[1], "RES")) cls = RES;
    else if (!strcmp(f[1], "COM")) cls = COM;
    else if (!strcmp(f[1], "IND")) cls = IND;
    else return 0;

    i64 start, end;
    if (!parse_date(f[2], &start) || !parse_date(f[3], &end)) return 0;
    int days = (int)(end - start);
    if (days < 1 || days > 95) return 0;

    int peak = atoi(f[4]), offpeak = atoi(f[5]), demand_kw = atoi(f[6]);
    int past_due_cents = atoi(f[7]), days_late = atoi(f[8]);
    if (peak < 0 || offpeak < 0 || demand_kw < 0 || past_due_cents < 0 || days_late < 0)
        return 0;

    int fl_auto = strchr(f[9], 'A') != NULL;
    int fl_paperless = strchr(f[9], 'P') != NULL;
    int fl_lowinc = cls == RES && strchr(f[9], 'L') != NULL;
    int fl_medical = cls == RES && strchr(f[9], 'M') != NULL;
    int fl_ev = cls == RES && strchr(f[9], 'E') != NULL;

    /* Split the period wherever the tariff version or the season changes. */
    int seg_days[MAXSEG], seg_ver[MAXSEG], seg_sea[MAXSEG], nseg = 0;
    for (i64 day = start; day < end; day++) {
        int v = version_of(day), s = season_of(day);
        if (nseg && seg_ver[nseg - 1] == v && seg_sea[nseg - 1] == s) {
            seg_days[nseg - 1]++;
        } else {
            seg_days[nseg] = 1;
            seg_ver[nseg] = v;
            seg_sea[nseg] = s;
            nseg++;
        }
    }

    int billed_kw = 0;
    if (cls == COM) billed_kw = demand_kw >= 20 ? demand_kw : 0;
    if (cls == IND) billed_kw = demand_kw > 50 ? demand_kw : 50;

    float energy = 0, tou = 0, fixed = 0, demand = 0;
    for (int i = 0; i < nseg; i++) {
        int v = seg_ver[i], s = seg_sea[i], d = seg_days[i];

        /* Usage is prorated by days, in fractional kWh. */
        float p = (float)peak * d / days;
        float o = (float)offpeak * d / days;
        float kwh = p + o;

        float t1 = kwh, t2 = 0, t3 = 0;
        if (cls == RES) {
            float allow = d * (BASELINE[s] + (fl_medical ? MEDICAL_EXTRA : 0));
            t1 = fmin2(kwh, allow);
            t2 = fmin2(kwh - t1, 3 * allow);
            t3 = kwh - t1 - t2;
        } else if (cls == IND) {
            t1 = fmin2(kwh, (float)(d * IND_BLOCK_PER_DAY));
            t2 = kwh - t1;
        }
        const float *rate = ENERGY[cls][v][s];
        energy += t1 * rate[0] + t2 * rate[1] + t3 * rate[2];

        tou += p * PEAK_ADDER[cls][v][s];
        if (fl_ev) tou -= o * EV_CREDIT[v];

        fixed += d * (DAILY[cls][v] + (fl_ev ? EV_DAILY : 0.0f));
        /* 30.0 is a double literal: this term is computed in double. */
        demand += billed_kw * DEMAND[cls][v][s] * d / 30.0;
    }

    float charges = energy + tou + fixed + demand;

    float discount = 0;
    if (fl_lowinc) discount += 0.30f * (energy + tou + fixed);
    if (fl_auto && past_due_cents == 0) {
        float a = 0.015f * (charges - discount);
        if (a > 7.50f) a = 7.50f;
        discount += a;
    }
    if (fl_paperless) {
        float credit = 0.75f;
        if (credit > charges - discount) credit = charges - discount;
        discount += credit;
    }
    charges = round2(charges - discount);

    float tax = round2(charges * TAX_RATE[cls]);

    float past_due = past_due_cents / 100.0f;
    float late = 0;
    if (past_due_cents > 0 && days_late > 5 && !fl_lowinc) {
        int months = (days_late + 29) / 30;
        late = past_due * 0.015f * months;
        if (past_due_cents >= 5000 && late < 5.0f) late = 5.0f;
        late = round2(late);
    }

    float due = charges + tax + late + past_due;

    printf("%s days=%d charges=%.2f tax=%.2f late=%.2f due=%.2f\n", account, days,
           charges, tax, late, due);
    return 1;
}

int main(void) {
    char line[512];
    while (fgets(line, sizeof line, stdin)) {
        line[strcspn(line, "\r\n")] = 0;
        if (!line[0]) continue;
        if (!bill(line)) printf("ERROR invalid record\n");
    }
    return 0;
}
