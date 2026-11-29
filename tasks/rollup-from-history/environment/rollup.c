/* rollup - nightly sales rollup.  usage: rollup orders.txt
 * fields: date customer sku qty unit_price status */
#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct customer { char name[32]; int orders; double total, biggest, commission; };
struct family { char name[8]; double units, revenue; };

static struct customer customers[1000];
static struct family families[64];
static const char *DAYS[] = {"Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "???"};
static int day_orders[8];
static double day_total[8];

/* sales commission by SKU family, in percent; families not listed earn 1.5 */
static const struct { const char *family; double percent; } RATES[] = {
    {"WIDGET", 2.5}, {"WIDGETS", 3}, {"GADGET", 4}, {"CABLE", 1}, {"SEAL", 2}, {"PUMP", 3.5},
    {"VALVE", 2.25}, {"BOLT", 0.5}, {"NUT", 0.75}, {"HYDRAUL", 5}, {"TURBINE", 6.5}, {"REACTOR", 8},
};

/* modulus-11 check character for an account name, weights 2..7 from the right */
static char check(const char *s) {
    int n = strlen(s), sum = 0;
    for (int i = 0; i < n; i++) sum += (unsigned char) s[n - 1 - i] * (2 + i % 6);
    return "0123456789X0"[11 - sum % 11];
}

/* 0 = Sunday ... 6 = Saturday, 7 = not a date */
static int weekday(const char *date) {
    static const int t[] = {0, 3, 2, 5, 0, 3, 5, 1, 4, 6, 2, 4};
    int y, m, d;
    if (sscanf(date, "%4d-%2d-%2d", &y, &m, &d) != 3 || y < 1 || m < 1 || m > 12 || d < 1 || d > 31) return 7;
    y -= m < 3;
    return (y + y / 4 - y / 100 + y / 400 + t[m - 1] + d) % 7;
}

/* standard CRC-32, continued from a previous value */
static unsigned crc32(unsigned crc, const char *s) {
    crc = ~crc;
    for (; *s; s++) {
        crc ^= (unsigned char) *s;
        for (int k = 0; k < 8; k++) crc = (crc >> 1) ^ (0xEDB88320u & -(crc & 1));
    }
    return ~crc;
}

int main(int argc, char **argv) {
    char line[256], *f[6];
    int n, ncust = 0, nfam = 0, skipped = 0;
    FILE *in = argc > 1 ? fopen(argv[1], "r") : NULL;
    if (!in) { fprintf(stderr, "usage: rollup orders.txt\n"); return 2; }
    while (fgets(line, sizeof line, in)) {
        if (line[0] == '#') continue;
        for (n = 0; n < 6 && (f[n] = strtok(n ? NULL : line, " \t\n")); n++) ;
        if (n < 6) { skipped++; continue; }
        double qty = atof(f[3]), amount = qty * atof(f[4]);
        if (strcmp(f[5], "returned") == 0) amount = -amount;

        char fam[8] = "";                       /* SKU family: the part before the first dash */
        strncpy(fam, f[2], 7);
        if (strchr(fam, '-')) *strchr(fam, '-') = 0;
        double percent = 1.5;
        for (int r = 0; r < 12; r++) if (strcmp(fam, RATES[r].family) == 0) percent = RATES[r].percent;

        char name[32] = "";
        strncpy(name, f[1], 31);
        for (char *p = name; *p; p++) *p = toupper((unsigned char) *p);
        int c = 0;
        while (c < ncust && strcmp(customers[c].name, name)) c++;
        if (c == ncust && ncust < 1000) strcpy(customers[ncust++].name, name);
        if (c < 1000) {
            customers[c].orders++;
            customers[c].total += amount;
            if (qty > customers[c].biggest) customers[c].biggest = qty;
            customers[c].commission += amount * percent / 100;
        }

        int k = 0;
        while (k < nfam && strcmp(families[k].name, fam)) k++;
        if (k == nfam && nfam < 64) strcpy(families[nfam++].name, fam);
        if (k < 64) { families[k].units += qty; families[k].revenue += amount; }

        int day = weekday(f[0]);
        day_orders[day]++;
        day_total[day] += amount;
    }

    /* biggest totals first; customers with equal totals stay in the order they first appeared */
    for (int i = 1; i < ncust; i++) {
        struct customer key = customers[i];
        int j = i;
        for (; j > 0 && customers[j - 1].total < key.total; j--) customers[j] = customers[j - 1];
        customers[j] = key;
    }

    unsigned crc = 0;
    for (n = 0; n < ncust; n++) {
        char row[128];
        snprintf(row, sizeof row, "%s-%c\t%d\t%g\t%g\t%g\t%.2f\n", customers[n].name, check(customers[n].name),
                 customers[n].orders, customers[n].total, customers[n].total / customers[n].orders, customers[n].biggest,
                 customers[n].commission);
        crc = crc32(crc, row);
        fputs(row, stdout);
    }
    for (n = 0; n < nfam; n++)
        printf("sku %s\t%.0f\t%.2f\n", families[n].name, families[n].units, families[n].revenue);
    for (n = 0; n < 8; n++)
        if (day_orders[n]) printf("%s\t%d\t%.2f\n", DAYS[n], day_orders[n], day_total[n]);
    if (skipped) printf("%d lines skipped\n", skipped);
    printf("%d customers, checksum %08x\n", ncust, crc);
    return 0;
}
