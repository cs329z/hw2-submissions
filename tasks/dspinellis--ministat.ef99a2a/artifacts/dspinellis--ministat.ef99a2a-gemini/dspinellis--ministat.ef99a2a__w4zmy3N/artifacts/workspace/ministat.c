#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <math.h>
#include <ctype.h>
#include <errno.h>
#include <err.h>
#include <stdint.h>
#include <sys/ioctl.h>
#include <termios.h>

static const double t_table[102][6] = {
    { 0.0000, 0.0000, 0.0000, 0.0000, 0.0000, 0.0000 },
    { 0.0000, 0.0000, 0.0000, 0.0000, 0.0000, 0.0000 },
    { 0.0000, 0.0000, 0.0000, 0.0000, 0.0000, 0.0000 },
    { 0.0000, 0.0000, 0.0000, 0.0000, 0.0000, 0.0000 },
    { 1.5330, 2.1320, 2.7760, 3.7470, 4.6040, 7.1730 },
    { 1.4760, 2.0150, 2.5710, 3.3650, 4.0320, 5.8930 },
    { 1.4400, 1.9430, 2.4470, 3.1430, 3.7070, 5.2080 },
    { 1.4150, 1.8950, 2.3650, 2.9980, 3.4990, 4.7820 },
    { 1.3970, 1.8600, 2.3060, 2.8960, 3.3550, 4.4990 },
    { 1.3830, 1.8330, 2.2620, 2.8210, 3.2500, 4.2960 },
    { 1.3720, 1.8120, 2.2280, 2.7640, 3.1690, 4.1430 },
    { 1.3630, 1.7960, 2.2010, 2.7180, 3.1060, 4.0240 },
    { 1.3560, 1.7820, 2.1790, 2.6810, 3.0550, 3.9290 },
    { 1.3500, 1.7710, 2.1600, 2.6500, 3.0120, 3.8520 },
    { 1.3450, 1.7610, 2.1450, 2.6240, 2.9770, 3.7870 },
    { 1.3410, 1.7530, 2.1310, 2.6020, 2.9470, 3.7330 },
    { 1.3370, 1.7460, 2.1200, 2.5830, 2.9210, 3.6860 },
    { 1.3330, 1.7400, 2.1100, 2.5670, 2.8980, 3.6460 },
    { 1.3300, 1.7340, 2.1010, 2.5520, 2.8780, 3.6100 },
    { 1.3280, 1.7290, 2.0930, 2.5390, 2.8610, 3.5790 },
    { 1.3250, 1.7250, 2.0860, 2.5280, 2.8450, 3.5520 },
    { 1.3230, 1.7210, 2.0800, 2.5180, 2.8310, 3.5270 },
    { 1.3210, 1.7170, 2.0740, 2.5080, 2.8190, 3.5050 },
    { 1.3190, 1.7140, 2.0690, 2.5000, 2.8070, 3.4850 },
    { 1.3180, 1.7110, 2.0640, 2.4920, 2.7970, 3.4670 },
    { 1.3160, 1.7080, 2.0600, 2.4850, 2.7870, 3.4500 },
    { 1.3150, 1.7060, 2.0560, 2.4790, 2.7790, 3.4350 },
    { 1.3140, 1.7030, 2.0520, 2.4730, 2.7710, 3.4210 },
    { 1.3130, 1.7010, 2.0480, 2.4670, 2.7630, 3.4080 },
    { 1.3110, 1.6990, 2.0450, 2.4620, 2.7560, 3.3960 },
    { 1.3100, 1.6970, 2.0420, 2.4570, 2.7500, 3.3850 },
    { 1.3090, 1.6960, 2.0400, 2.4530, 2.7440, 3.3750 },
    { 1.3090, 1.6940, 2.0370, 2.4490, 2.7380, 3.3650 },
    { 1.3080, 1.6920, 2.0350, 2.4450, 2.7330, 3.3560 },
    { 1.3070, 1.6910, 2.0320, 2.4410, 2.7280, 3.3480 },
    { 1.3060, 1.6900, 2.0300, 2.4380, 2.7240, 3.3400 },
    { 1.3060, 1.6880, 2.0280, 2.4340, 2.7190, 3.3330 },
    { 1.3050, 1.6870, 2.0260, 2.4310, 2.7150, 3.3260 },
    { 1.3040, 1.6860, 2.0240, 2.4290, 2.7120, 3.3190 },
    { 1.3040, 1.6850, 2.0230, 2.4260, 2.7080, 3.3130 },
    { 1.3030, 1.6840, 2.0210, 2.4230, 2.7040, 3.3070 },
    { 1.3030, 1.6830, 2.0200, 2.4210, 2.7010, 3.3010 },
    { 1.3020, 1.6820, 2.0180, 2.4180, 2.6980, 3.2960 },
    { 1.3020, 1.6810, 2.0170, 2.4160, 2.6950, 3.2910 },
    { 1.3010, 1.6800, 2.0150, 2.4140, 2.6920, 3.2860 },
    { 1.3010, 1.6790, 2.0140, 2.4120, 2.6900, 3.2810 },
    { 1.3000, 1.6790, 2.0130, 2.4100, 2.6870, 3.2770 },
    { 1.3000, 1.6780, 2.0120, 2.4080, 2.6850, 3.2730 },
    { 1.2990, 1.6770, 2.0110, 2.4070, 2.6820, 3.2690 },
    { 1.2990, 1.6770, 2.0100, 2.4050, 2.6800, 3.2650 },
    { 1.2990, 1.6760, 2.0090, 2.4030, 2.6780, 3.2610 },
    { 1.2980, 1.6750, 2.0080, 2.4020, 2.6760, 3.2580 },
    { 1.2980, 1.6750, 2.0070, 2.4000, 2.6740, 3.2550 },
    { 1.2980, 1.6740, 2.0060, 2.3990, 2.6720, 3.2510 },
    { 1.2970, 1.6740, 2.0050, 2.3970, 2.6700, 3.2480 },
    { 1.2970, 1.6730, 2.0040, 2.3960, 2.6680, 3.2450 },
    { 1.2970, 1.6730, 2.0030, 2.3950, 2.6670, 3.2420 },
    { 1.2970, 1.6720, 2.0020, 2.3940, 2.6650, 3.2390 },
    { 1.2960, 1.6720, 2.0020, 2.3920, 2.6630, 3.2370 },
    { 1.2960, 1.6710, 2.0010, 2.3910, 2.6620, 3.2340 },
    { 1.2960, 1.6710, 2.0000, 2.3900, 2.6600, 3.2320 },
    { 1.2960, 1.6700, 2.0000, 2.3890, 2.6590, 3.2290 },
    { 1.2950, 1.6700, 1.9990, 2.3880, 2.6570, 3.2270 },
    { 1.2950, 1.6690, 1.9980, 2.3870, 2.6560, 3.2250 },
    { 1.2950, 1.6690, 1.9980, 2.3860, 2.6550, 3.2230 },
    { 1.2950, 1.6690, 1.9970, 2.3850, 2.6540, 3.2200 },
    { 1.2950, 1.6680, 1.9970, 2.3840, 2.6520, 3.2180 },
    { 1.2940, 1.6680, 1.9960, 2.3830, 2.6510, 3.2160 },
    { 1.2940, 1.6680, 1.9950, 2.3820, 2.6500, 3.2140 },
    { 1.2940, 1.6670, 1.9950, 2.3820, 2.6490, 3.2130 },
    { 1.2940, 1.6670, 1.9940, 2.3810, 2.6480, 3.2110 },
    { 1.2940, 1.6670, 1.9940, 2.3800, 2.6470, 3.2090 },
    { 1.2930, 1.6660, 1.9930, 2.3790, 2.6460, 3.2070 },
    { 1.2930, 1.6660, 1.9930, 2.3790, 2.6450, 3.2060 },
    { 1.2930, 1.6660, 1.9930, 2.3780, 2.6440, 3.2040 },
    { 1.2930, 1.6650, 1.9920, 2.3770, 2.6430, 3.2020 },
    { 1.2930, 1.6650, 1.9920, 2.3760, 2.6420, 3.2010 },
    { 1.2930, 1.6650, 1.9910, 2.3760, 2.6410, 3.1990 },
    { 1.2920, 1.6650, 1.9910, 2.3750, 2.6400, 3.1980 },
    { 1.2920, 1.6640, 1.9900, 2.3740, 2.6400, 3.1970 },
    { 1.2920, 1.6640, 1.9900, 2.3740, 2.6390, 3.1950 },
    { 1.2920, 1.6640, 1.9900, 2.3730, 2.6380, 3.1940 },
    { 1.2920, 1.6640, 1.9890, 2.3730, 2.6370, 3.1930 },
    { 1.2920, 1.6630, 1.9890, 2.3720, 2.6360, 3.1910 },
    { 1.2920, 1.6630, 1.9890, 2.3720, 2.6360, 3.1900 },
    { 1.2920, 1.6630, 1.9880, 2.3710, 2.6350, 3.1890 },
    { 1.2910, 1.6630, 1.9880, 2.3700, 2.6340, 3.1880 },
    { 1.2910, 1.6630, 1.9880, 2.3700, 2.6340, 3.1870 },
    { 1.2910, 1.6620, 1.9870, 2.3690, 2.6330, 3.1850 },
    { 1.2910, 1.6620, 1.9870, 2.3690, 2.6320, 3.1840 },
    { 1.2910, 1.6620, 1.9870, 2.3680, 2.6320, 3.1830 },
    { 1.2910, 1.6620, 1.9860, 2.3680, 2.6310, 3.1820 },
    { 1.2910, 1.6620, 1.9860, 2.3680, 2.6300, 3.1810 },
    { 1.2910, 1.6610, 1.9860, 2.3670, 2.6300, 3.1800 },
    { 1.2910, 1.6610, 1.9860, 2.3670, 2.6290, 3.1790 },
    { 1.2910, 1.6610, 1.9850, 2.3660, 2.6290, 3.1780 },
    { 1.2900, 1.6610, 1.9850, 2.3660, 2.6280, 3.1770 },
    { 1.2900, 1.6610, 1.9850, 2.3650, 2.6270, 3.1760 },
    { 1.2900, 1.6610, 1.9840, 2.3650, 2.6270, 3.1750 },
    { 1.2900, 1.6600, 1.9840, 2.3650, 2.6260, 3.1750 },
    { 1.2900, 1.6600, 1.9840, 2.3640, 2.6260, 3.1740 },
    { 1.2820, 1.6450, 1.9600, 2.3260, 2.5760, 3.0900 }
};

static const char glyph_table[128] =
    " x+*****%#@OOOOO##OOOOOO##OOOOOO@O@OOOOO@O@OOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOO";

static const char symbols[7] = { 'x', '+', '*', '%', '#', '@', 'O' };

typedef struct {
    char *name;
    double *points;
    size_t n;
    size_t cap;
    double min;
    double max;
    double median;
    double avg;
    double stddev;
} Dataset;

static void usage(void) {
    fprintf(stderr,
        "Usage: ministat [-C column] [-c confidence] [-d delimiter(s)] [-Ans] [-w width] [file [file ...]]\n"
        "\tconfidence = {80%%, 90%%, 95%%, 98%%, 99%%, 99.5%%}\n"
        "\t-A : print statistics only. suppress the graph.\n"
        "\t-C : column number to extract (starts and defaults to 1)\n"
        "\t-d : delimiter(s) string, default to \" \\t\"\n"
        "\t-n : print summary statistics only, no graph/test\n"
        "\t-q : print summary statistics and test only, no graph\n"
        "\t-s : print avg/median/stddev bars on separate lines\n"
        "\t-w : width of graph/test output (default 74 or terminal width)\n"
    );
    exit(2);
}

static int cmp_double(const void *a, const void *b) {
    double da = *(const double *)a;
    double db = *(const double *)b;
    if (da < db) return -1;
    if (da > db) return 1;
    return 0;
}

static void add_point(Dataset *d, double val) {
    if (d->n == d->cap) {
        size_t new_cap = d->cap ? d->cap * 2 : 1024;
        double *new_pts = realloc(d->points, new_cap * sizeof(double));
        if (!new_pts) err(2, "realloc failed");
        d->points = new_pts;
        d->cap = new_cap;
    }
    d->points[d->n++] = val;
}

static void read_dataset(Dataset *d, FILE *fp, const char *filename, long target_col, const char *delim) {
    char *line = NULL;
    size_t linecap = 0;
    ssize_t linelen;
    uintmax_t lineno = 0;

    while ((linelen = getline(&line, &linecap, fp)) > 0) {
        lineno++;
        while (linelen > 0 && (line[linelen - 1] == '\n' || line[linelen - 1] == '\r')) {
            line[--linelen] = '\0';
        }
        char *p = line;
        char *token;
        long col_idx = 0;

        while ((token = strsep(&p, delim)) != NULL) {
            if (*token == '\0') continue;
            if (*token == '#') break;
            col_idx++;
            if (col_idx == target_col) {
                char *endptr;
                double val = strtod(token, &endptr);
                if (*endptr != '\0' || endptr == token) {
                    errx(2, "Invalid data on line %ju in %s", lineno, filename);
                }
                add_point(d, val);
                break;
            }
        }
    }
    free(line);

    if (d->n < 3) {
        fprintf(stderr, "Dataset %s must contain at least 3 data points\n", filename);
        exit(2);
    }

    double sum = 0.0;
    for (size_t i = 0; i < d->n; i++) sum += d->points[i];
    d->avg = sum / (double)d->n;

    qsort(d->points, d->n, sizeof(double), cmp_double);
    d->min = d->points[0];
    d->max = d->points[d->n - 1];
    if (d->n % 2 == 1) {
        d->median = d->points[d->n / 2];
    } else {
        d->median = (d->points[d->n / 2 - 1] + d->points[d->n / 2]) / 2.0;
    }

    double var = 0.0;
    for (size_t i = 0; i < d->n; i++) {
        double diff = d->points[i] - d->avg;
        var += diff * diff;
    }
    var /= (double)(d->n - 1);
    d->stddev = sqrt(var);
}

int main(int argc, char **argv) {
    int flag_graph = 1;
    int flag_test = 1;
    int flag_s = 0;
    long target_col = 1;
    double conf_val = 95.0;
    int conf_idx = 2;
    const char *delim = " \t";
    int w = -1;

    int ch;
    while ((ch = getopt(argc, argv, "AC:c:d:nsw:")) != -1) {
        switch (ch) {
            case 'A':
                flag_graph = 0;
                break;
            case 'C': {
                char *p;
                target_col = strtol(optarg, &p, 10);
                if (*p != '\0') {
                    fprintf(stderr, "Invalid column number.\n");
                    usage();
                }
                if (target_col <= 0) {
                    fprintf(stderr, "Column number should be positive.\n");
                    usage();
                }
                break;
            }
            case 'c': {
                char *p;
                conf_val = strtod(optarg, &p);
                if (*p != '\0') {
                    fprintf(stderr, "Not a floating point number\n");
                    usage();
                }
                if (conf_val == 80.0) conf_idx = 0;
                else if (conf_val == 90.0) conf_idx = 1;
                else if (conf_val == 95.0) conf_idx = 2;
                else if (conf_val == 98.0) conf_idx = 3;
                else if (conf_val == 99.0) conf_idx = 4;
                else if (conf_val == 99.5) conf_idx = 5;
                else {
                    fprintf(stderr, "No support for confidence level\n");
                    usage();
                }
                break;
            }
            case 'd':
                delim = optarg;
                break;
            case 'n':
                flag_graph = 0;
                flag_test = 0;
                break;
            case 's':
                flag_s = 1;
                break;
            case 'w': {
                char *p;
                long lw = strtol(optarg, &p, 10);
                if (*p != '\0') {
                    fprintf(stderr, "Invalid width, not a number.\n");
                    usage();
                }
                if (lw < 0) {
                    fprintf(stderr, "Unable to move beyond left margin.\n");
                    usage();
                }
                w = (int)lw;
                break;
            }
            default:
                fprintf(stderr, "Unknown option\n");
                usage();
        }
    }

    if (w < 0) {
        struct winsize ws;
        if (ioctl(fileno(stdout), TIOCGWINSZ, &ws) != -1 && ws.ws_col > 0) {
            w = ws.ws_col - 2;
        } else {
            w = 74;
        }
    }

    int num_datasets = argc - optind;
    if (num_datasets > 7) {
        fprintf(stderr, "Too many datasets.\n");
        usage();
    }

    Dataset datasets[7];
    memset(datasets, 0, sizeof(datasets));

    if (num_datasets == 0) {
        num_datasets = 1;
        datasets[0].name = "<stdin>";
        read_dataset(&datasets[0], stdin, "<stdin>", target_col, delim);
    } else {
        for (int i = 0; i < num_datasets; i++) {
            const char *fname = argv[optind + i];
            datasets[i].name = (char *)fname;
            FILE *fp;
            if (strcmp(fname, "-") == 0) {
                fp = stdin;
            } else {
                fp = fopen(fname, "r");
                if (!fp) err(2, "Cannot open %s", fname);
            }
            read_dataset(&datasets[i], fp, fname, target_col, delim);
            if (fp != stdin) fclose(fp);
        }
    }

    for (int i = 0; i < num_datasets; i++) {
        printf("%c %s\n", symbols[i], datasets[i].name);
    }

    if (flag_graph) {
        double min_val = datasets[0].min;
        double max_val = datasets[0].max;
        for (int i = 0; i < num_datasets; i++) {
            if (datasets[i].min < min_val) min_val = datasets[i].min;
            if (datasets[i].max > max_val) max_val = datasets[i].max;
            if (datasets[i].avg - datasets[i].stddev < min_val)
                min_val = datasets[i].avg - datasets[i].stddev;
            if (datasets[i].avg + datasets[i].stddev > max_val)
                max_val = datasets[i].avg + datasets[i].stddev;
        }

        if (max_val <= min_val) {
            printf("[no plot, span is zero width]\n");
        } else if (w == 0) {
            printf("++\n");
            size_t total_points = 0;
            for (int i = 0; i < num_datasets; i++) total_points += datasets[i].n;
            for (size_t l = 0; l < total_points + 1; l++) printf("||\n");
            printf("++\n");
        } else {
            putchar('+');
            for (int c = 0; c < w; c++) putchar('-');
            printf("+\n");

            unsigned int **count = malloc(num_datasets * sizeof(unsigned int *));
            for (int i = 0; i < num_datasets; i++) count[i] = calloc(w, sizeof(unsigned int));

            unsigned int max_level = 0;
            for (int i = 0; i < num_datasets; i++) {
                for (size_t j = 0; j < datasets[i].n; j++) {
                    int col = (int)round((datasets[i].points[j] - min_val) / (max_val - min_val) * (w - 1));
                    if (col < 0) col = 0;
                    if (col >= w) col = w - 1;
                    unsigned int lvl = count[i][col]++;
                    if (lvl + 1 > max_level) max_level = lvl + 1;
                }
            }
            if (max_level == 0) max_level = 1;

            uint8_t **grid = malloc(max_level * sizeof(uint8_t *));
            for (unsigned int l = 0; l < max_level; l++) grid[l] = calloc(w, sizeof(uint8_t));

            for (int i = 0; i < num_datasets; i++) memset(count[i], 0, w * sizeof(unsigned int));
            for (int i = 0; i < num_datasets; i++) {
                for (size_t j = 0; j < datasets[i].n; j++) {
                    int col = (int)round((datasets[i].points[j] - min_val) / (max_val - min_val) * (w - 1));
                    if (col < 0) col = 0;
                    if (col >= w) col = w - 1;
                    unsigned int lvl = count[i][col]++;
                    grid[lvl][col] |= (1 << i);
                }
            }

            for (int l = (int)max_level - 1; l >= 0; l--) {
                putchar('|');
                for (int c = 0; c < w; c++) {
                    putchar(glyph_table[grid[l][c]]);
                }
                printf("|\n");
            }

            for (unsigned int l = 0; l < max_level; l++) free(grid[l]);
            free(grid);
            for (int i = 0; i < num_datasets; i++) free(count[i]);
            free(count);

            if (!flag_s) {
                char *bar = malloc(w + 1);
                memset(bar, ' ', w);
                for (int i = 0; i < num_datasets; i++) {
                    int left = (int)round((datasets[i].avg - datasets[i].stddev - min_val) / (max_val - min_val) * (w - 1));
                    int right = (int)round((datasets[i].avg + datasets[i].stddev - min_val) / (max_val - min_val) * (w - 1));
                    int med = (int)round((datasets[i].median - min_val) / (max_val - min_val) * (w - 1));
                    int mean = (int)round((datasets[i].avg - min_val) / (max_val - min_val) * (w - 1));
                    if (left < 0) left = 0;
                    if (right >= w) right = w - 1;
                    if (med < 0) med = 0;
                    if (med >= w) med = w - 1;
                    if (mean < 0) mean = 0;
                    if (mean >= w) mean = w - 1;

                    bar[left] = '|';
                    bar[right] = '|';
                    for (int c = left + 1; c < right; c++) {
                        if (bar[c] == ' ') bar[c] = '_';
                    }
                    bar[med] = 'M';
                    bar[mean] = 'A';
                }
                putchar('|');
                for (int c = 0; c < w; c++) putchar(bar[c]);
                printf("|\n");
                free(bar);
            } else {
                for (int i = 0; i < num_datasets; i++) {
                    char *bar = malloc(w + 1);
                    memset(bar, ' ', w);
                    int left = (int)round((datasets[i].avg - datasets[i].stddev - min_val) / (max_val - min_val) * (w - 1));
                    int right = (int)round((datasets[i].avg + datasets[i].stddev - min_val) / (max_val - min_val) * (w - 1));
                    int med = (int)round((datasets[i].median - min_val) / (max_val - min_val) * (w - 1));
                    int mean = (int)round((datasets[i].avg - min_val) / (max_val - min_val) * (w - 1));
                    if (left < 0) left = 0;
                    if (right >= w) right = w - 1;
                    if (med < 0) med = 0;
                    if (med >= w) med = w - 1;
                    if (mean < 0) mean = 0;
                    if (mean >= w) mean = w - 1;

                    bar[left] = '|';
                    bar[right] = '|';
                    for (int c = left + 1; c < right; c++) {
                        if (bar[c] == ' ') bar[c] = '_';
                    }
                    bar[med] = 'M';
                    bar[mean] = 'A';
                    putchar('|');
                    for (int c = 0; c < w; c++) putchar(bar[c]);
                    printf("|\n");
                    free(bar);
                }
            }

            putchar('+');
            for (int c = 0; c < w; c++) putchar('-');
            printf("+\n");
        }
    }

    printf("    N%14s%14s%14s%14s%14s\n", "Min", "Max", "Median", "Avg", "Stddev");
    printf("%c %3ju%14.8g%14.8g%14.8g%14.8g%14.8g\n",
        symbols[0], (uintmax_t)datasets[0].n,
        datasets[0].min, datasets[0].max,
        datasets[0].median, datasets[0].avg,
        datasets[0].stddev);

    for (int i = 1; i < num_datasets; i++) {
        printf("%c %3ju%14.8g%14.8g%14.8g%14.8g%14.8g\n",
            symbols[i], (uintmax_t)datasets[i].n,
            datasets[i].min, datasets[i].max,
            datasets[i].median, datasets[i].avg,
            datasets[i].stddev);

        if (flag_test) {
            double n1 = (double)datasets[0].n;
            double n2 = (double)datasets[i].n;
            int df = (int)(datasets[0].n + datasets[i].n - 2);
            double var1 = datasets[0].stddev * datasets[0].stddev;
            double var2 = datasets[i].stddev * datasets[i].stddev;
            double sp2 = ((n1 - 1.0) * var1 + (n2 - 1.0) * var2) / (double)df;
            double sp = sqrt(sp2);
            double se_diff = sp * sqrt(1.0 / n1 + 1.0 / n2);
            double t = (df <= 100) ? t_table[df][conf_idx] : t_table[101][conf_idx];
            double margin = t * se_diff;
            double diff = datasets[i].avg - datasets[0].avg;

            if (fabs(diff) <= margin) {
                printf("No difference proven at %.1f%% confidence\n", conf_val);
            } else {
                double a1 = datasets[0].avg;
                double a2 = datasets[i].avg;
                double pct_diff = (diff / a1) * 100.0;
                double r = a2 / a1;
                double rat = 0.0;
                if (sp2 > 0.0) {
                    double var_weight = ((n2 - 1.0) * var2 + (n1 - 1.0) * var1 * r * r) / ((double)df * sp2);
                    rat = sqrt(var_weight);
                } else if (a1 == 0.0) {
                    rat = 0.0 / 0.0; // nan
                }
                double pct_margin = (margin / a1) * rat * 100.0;

                printf("Difference at %.1f%% confidence\n", conf_val);
                printf("\t%g +/- %g\n", diff, margin);
                printf("\t%g%% +/- %g%%\n", pct_diff, pct_margin);
                printf("\t(Student's t, pooled s = %g)\n", sp);
            }
        }
    }

    return 0;
}
