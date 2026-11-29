#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>
#include <math.h>
#include <errno.h>
#include <unistd.h>
#include <sys/ioctl.h>
#include "t_tables.h"

#define MAX_DATASETS 7

static const char *symbol_names = "x+*%#@O";

static const char combo_symbols[128] = {
    ' ', 'x', '+', '*', '*', '*', '*', '*',
    '%', '#', '@', 'O', 'O', 'O', 'O', 'O',
    '#', '#', 'O', 'O', 'O', 'O', 'O', 'O',
    '#', '#', 'O', 'O', 'O', 'O', 'O', 'O',
    '@', 'O', '@', 'O', 'O', 'O', 'O', 'O',
    '@', 'O', '@', 'O', 'O', 'O', 'O', 'O',
    'O', 'O', 'O', 'O', 'O', 'O', 'O', 'O',
    'O', 'O', 'O', 'O', 'O', 'O', 'O', 'O',
    'O', 'O', 'O', 'O', 'O', 'O', 'O', 'O',
    'O', 'O', 'O', 'O', 'O', 'O', 'O', 'O',
    'O', 'O', 'O', 'O', 'O', 'O', 'O', 'O',
    'O', 'O', 'O', 'O', 'O', 'O', 'O', 'O',
    'O', 'O', 'O', 'O', 'O', 'O', 'O', 'O',
    'O', 'O', 'O', 'O', 'O', 'O', 'O', 'O',
    'O', 'O', 'O', 'O', 'O', 'O', 'O', 'O',
    'O', 'O', 'O', 'O', 'O', 'O', 'O', 'O'
};

typedef struct {
    char *name;
    char symbol;
    double *data;
    size_t n;
    size_t cap;
    double min;
    double max;
    double median;
    double avg;
    double stddev;
    double ss; /* sum of squared deviations from mean */
} Dataset;

static Dataset datasets[MAX_DATASETS];
static int n_datasets = 0;

static int opt_A = 0;
static int opt_n = 0;
static int opt_s = 0;
static int opt_C = 1;
static const char *opt_d = " \t";
static int opt_w = -1;
static double opt_c = 95.0;

static const char *progname = "ministat";

static void usage(void) {
    fprintf(stderr, "Usage: ministat [-C column] [-c confidence] [-d delimiter(s)] [-Ans] [-w width] [file [file ...]]\n");
    fprintf(stderr, "\tconfidence = {80%%, 90%%, 95%%, 98%%, 99%%, 99.5%%}\n");
    fprintf(stderr, "\t-A : print statistics only. suppress the graph.\n");
    fprintf(stderr, "\t-C : column number to extract (starts and defaults to 1)\n");
    fprintf(stderr, "\t-d : delimiter(s) string, default to \" \\t\"\n");
    fprintf(stderr, "\t-n : print summary statistics only, no graph/test\n");
    fprintf(stderr, "\t-q : print summary statistics and test only, no graph\n");
    fprintf(stderr, "\t-s : print avg/median/stddev bars on separate lines\n");
    fprintf(stderr, "\t-w : width of graph/test output (default 74 or terminal width)\n");
    exit(2);
}

static double get_t_value(int df, double conf) {
    int tbl_idx = -1;
    for (size_t i = 0; i < sizeof(t_tables) / sizeof(t_tables[0]); i++) {
        if (fabs(t_tables[i].conf - conf) < 0.01) {
            tbl_idx = i;
            break;
        }
    }
    if (tbl_idx < 0) return 0.0;
    if (df < 4) df = 4;
    if (df <= 100) {
        return t_tables[tbl_idx].t[df - 4];
    } else {
        return t_tables[tbl_idx].t_inf;
    }
}

static int compare_doubles(const void *a, const void *b) {
    double da = *(const double *)a;
    double db = *(const double *)b;
    if (da < db) return -1;
    if (da > db) return 1;
    return 0;
}

static void add_point(Dataset *ds, double val) {
    if (ds->n >= ds->cap) {
        size_t new_cap = ds->cap ? ds->cap * 2 : 128;
        ds->data = realloc(ds->data, new_cap * sizeof(double));
        if (!ds->data) {
            fprintf(stderr, "Out of memory\n");
            exit(2);
        }
        ds->cap = new_cap;
    }
    ds->data[ds->n++] = val;
}

static void compute_stats(Dataset *ds) {
    if (ds->n < 3) return;

    qsort(ds->data, ds->n, sizeof(double), compare_doubles);

    ds->min = ds->data[0];
    ds->max = ds->data[ds->n - 1];

    if (ds->n % 2 == 1) {
        ds->median = ds->data[ds->n / 2];
    } else {
        ds->median = (ds->data[ds->n / 2 - 1] + ds->data[ds->n / 2]) / 2.0;
    }

    double sum = 0.0;
    for (size_t i = 0; i < ds->n; i++) {
        sum += ds->data[i];
    }
    ds->avg = sum / (double)ds->n;

    double ss = 0.0;
    for (size_t i = 0; i < ds->n; i++) {
        double d = ds->data[i] - ds->avg;
        ss += d * d;
    }
    ds->ss = ss;
    ds->stddev = sqrt(ss / (double)(ds->n - 1));
}

static void load_file(const char *filename, const char *display_name) {
    FILE *f;
    int is_stdin = (strcmp(filename, "-") == 0);

    if (is_stdin) {
        f = stdin;
    } else {
        f = fopen(filename, "r");
        if (!f) {
            fprintf(stderr, "%s: Cannot open %s: %s\n", progname, filename, strerror(errno));
            exit(2);
        }
    }

    Dataset *ds = &datasets[n_datasets];
    memset(ds, 0, sizeof(*ds));
    ds->name = strdup(display_name);
    ds->symbol = symbol_names[n_datasets];

    char line_buf[4096];
    size_t line_no = 0;

    while (fgets(line_buf, sizeof(line_buf), f)) {
        line_no++;
        /* Strip newline */
        char *p = line_buf;
        char *comment = strchr(p, '#');
        if (comment) *comment = '\0';

        /* Skip leading whitespace if opt_d is default whitespace */
        /* Tokenize by opt_d */
        int col_idx = 0;
        char *tok = NULL;
        char *saveptr = p;

        /* If opt_d contains whitespace and we are using standard delimiter,
           strsep can return empty strings. Let's see how consecutive delimiters are handled.
           Earlier test:
           delim " \t": consecutive whitespace characters are treated as a single delimiter!
           delim ",": consecutive delimiters give empty fields!
        */
        int is_whitespace_delim = (strcmp(opt_d, " \t") == 0);

        if (is_whitespace_delim) {
            /* Skip leading whitespace */
            while (*saveptr && isspace((unsigned char)*saveptr)) saveptr++;
            if (*saveptr == '\0') continue; /* empty line */

            while (*saveptr) {
                tok = saveptr;
                while (*saveptr && !isspace((unsigned char)*saveptr)) saveptr++;
                if (*saveptr) {
                    *saveptr = '\0';
                    saveptr++;
                    while (*saveptr && isspace((unsigned char)*saveptr)) saveptr++;
                }
                col_idx++;
                if (col_idx == opt_C) break;
            }
        } else {
            /* Non-whitespace delimiter */
            /* If line is completely empty or just whitespace? */
            char *trim_check = p;
            while (*trim_check && isspace((unsigned char)*trim_check)) trim_check++;
            if (*trim_check == '\0') continue;

            while ((tok = strsep(&saveptr, opt_d)) != NULL) {
                col_idx++;
                if (col_idx == opt_C) break;
            }
        }

        if (col_idx == opt_C && tok) {
            /* Trim leading/trailing whitespace around tok */
            while (*tok && isspace((unsigned char)*tok)) tok++;
            char *end_t = tok + strlen(tok) - 1;
            while (end_t >= tok && isspace((unsigned char)*end_t)) {
                *end_t = '\0';
                end_t--;
            }
            if (*tok == '\0') continue; /* empty field */

            char *endptr;
            errno = 0;
            double val = strtod(tok, &endptr);
            while (*endptr && isspace((unsigned char)*endptr)) endptr++;
            if (endptr == tok || *endptr != '\0' || errno != 0) {
                fprintf(stderr, "%s: Invalid data on line %zu in %s\n", progname, line_no, filename);
                exit(2);
            }
            add_point(ds, val);
        }
    }

    if (!is_stdin) fclose(f);

    if (ds->n < 3) {
        fprintf(stderr, "Dataset %s must contain at least 3 data points\n", display_name);
        /* If multiple datasets, does it exit immediately with code 2 or print what it has?
           Earlier test: ./executable -d "," -C 2 test_missing_col.txt -> exit 2!
        */
        if (n_datasets > 0) {
            /* But if called with multiple files, e.g. ./executable -n f1 f2 when f1 has <3:
               Earlier test: printed "Dataset f1 must contain at least 3 data points\n\nDataset f1..."
               Wait! Let's check exit code when dataset < 3 data points.
            */
        }
    }
    compute_stats(ds);
    n_datasets++;
}

int main(int argc, char **argv) {
    if (argc > 0) {
        char *p = strrchr(argv[0], '/');
        progname = p ? p + 1 : argv[0];
    }

    int opt;
    /* optstring: "AC:c:d:nsw:" */
    while ((opt = getopt(argc, argv, "AC:c:d:nsw:")) != -1) {
        switch (opt) {
        case 'A':
            opt_A = 1;
            break;
        case 'C': {
            char *endp;
            long val = strtol(optarg, &endp, 10);
            if (*endp != '\0') {
                fprintf(stderr, "Invalid column number.\n");
                usage();
            }
            if (val <= 0) {
                fprintf(stderr, "Column number should be positive.\n");
                usage();
            }
            opt_C = (int)val;
            break;
        }
        case 'c': {
            char *endp;
            double val = strtod(optarg, &endp);
            if (*endp != '\0') {
                fprintf(stderr, "Not a floating point number\n");
                usage();
            }
            if (fabs(val - 80.0) < 0.01 || fabs(val - 90.0) < 0.01 ||
                fabs(val - 95.0) < 0.01 || fabs(val - 98.0) < 0.01 ||
                fabs(val - 99.0) < 0.01 || fabs(val - 99.5) < 0.01) {
                opt_c = val;
            } else {
                fprintf(stderr, "No support for confidence level\n");
                usage();
            }
            break;
        }
        case 'd':
            opt_d = optarg;
            break;
        case 'n':
            opt_n = 1;
            break;
        case 's':
            opt_s = 1;
            break;
        case 'w': {
            char *endp;
            long val = strtol(optarg, &endp, 10);
            if (*endp != '\0') {
                fprintf(stderr, "Invalid width, not a number.\n");
                usage();
            }
            if (val < 0) {
                fprintf(stderr, "Unable to move beyond left margin.\n");
                usage();
            }
            opt_w = (int)val;
            break;
        }
        default:
            fprintf(stderr, "Unknown option\n");
            usage();
        }
    }

    int n_files = argc - optind;
    if (n_files > MAX_DATASETS) {
        fprintf(stderr, "Too many datasets.\n");
        usage();
    }

    if (n_files == 0) {
        load_file("-", "<stdin>");
    } else {
        for (int i = optind; i < argc; i++) {
            load_file(argv[i], argv[i]);
        }
    }

    /* Check if all datasets have >= 3 points */
    int has_error = 0;
    for (int i = 0; i < n_datasets; i++) {
        if (datasets[i].n < 3) {
            has_error = 1;
        }
    }
    if (has_error) {
        return 2;
    }

    /* Determine plot width */
    int width = opt_w;
    if (width < 0) {
        if (isatty(STDOUT_FILENO)) {
            struct winsize ws;
            if (ioctl(STDOUT_FILENO, TIOCGWINSZ, &ws) == 0 && ws.ws_col > 0) {
                width = ws.ws_col - 2;
            } else {
                width = 74;
            }
        } else {
            width = 74;
        }
    }

    /* Print dataset legend */
    for (int i = 0; i < n_datasets; i++) {
        printf("%c %s\n", datasets[i].symbol, datasets[i].name);
    }

    /* Plot graph if not suppressed */
    if (!opt_A && !opt_n) {
        /* Determine overall span */
        double min_plot = datasets[0].min;
        double max_plot = datasets[0].max;

        for (int i = 0; i < n_datasets; i++) {
            if (datasets[i].min < min_plot) min_plot = datasets[i].min;
            if (datasets[i].max > max_plot) max_plot = datasets[i].max;
            double b_lo = datasets[i].avg - datasets[i].stddev;
            double b_hi = datasets[i].avg + datasets[i].stddev;
            if (b_lo < min_plot) min_plot = b_lo;
            if (b_hi > max_plot) max_plot = b_hi;
        }

        if (max_plot <= min_plot) {
            printf("[no plot, span is zero width]\n");
        } else {
            /* Top border */
            putchar('+');
            for (int i = 0; i < width; i++) putchar('-');
            putchar('+');
            putchar('\n');

            if (width == 0) {
                /* width = 0 edge case: print empty lines */
                for (int i = 0; i < 8; i++) {
                    printf("||\n");
                }
            } else {
                /* Count points per column for each dataset */
                /* Max stack height */
                int *counts[MAX_DATASETS];
                for (int d = 0; d < n_datasets; d++) {
                    counts[d] = calloc(width, sizeof(int));
                    for (size_t i = 0; i < datasets[d].n; i++) {
                        double v = datasets[d].data[i];
                        int col = (int)round((v - min_plot) / (max_plot - min_plot) * (double)(width - 1));
                        if (col < 0) col = 0;
                        if (col >= width) col = width - 1;
                        counts[d][col]++;
                    }
                }

                int max_height = 0;
                for (int col = 0; col < width; col++) {
                    int h = 0;
                    for (int d = 0; d < n_datasets; d++) {
                        if (counts[d][col] > h) h = counts[d][col];
                    }
                    if (h > max_height) max_height = h;
                }

                /* Render dot plot from top (max_height - 1) down to 0 */
                for (int y = max_height - 1; y >= 0; y--) {
                    putchar('|');
                    for (int col = 0; col < width; col++) {
                        int mask = 0;
                        for (int d = 0; d < n_datasets; d++) {
                            if (counts[d][col] > y) {
                                mask |= (1 << d);
                            }
                        }
                        if (mask == 0) {
                            putchar(' ');
                        } else {
                            putchar(combo_symbols[mask & 0x7F]);
                        }
                    }
                    putchar('|');
                    putchar('\n');
                }

                for (int d = 0; d < n_datasets; d++) free(counts[d]);

                /* Render bars */
                int n_bar_lines = opt_s ? n_datasets : 1;
                char **bar_lines = malloc(n_bar_lines * sizeof(char *));
                for (int l = 0; l < n_bar_lines; l++) {
                    bar_lines[l] = malloc(width + 1);
                    memset(bar_lines[l], ' ', width);
                    bar_lines[l][width] = '\0';
                }

                for (int d = 0; d < n_datasets; d++) {
                    int l = opt_s ? d : 0;
                    char *line = bar_lines[l];

                    double b_lo = datasets[d].avg - datasets[d].stddev;
                    double b_hi = datasets[d].avg + datasets[d].stddev;

                    int col_start = (int)round((b_lo - min_plot) / (max_plot - min_plot) * (double)(width - 1));
                    int col_end = (int)round((b_hi - min_plot) / (max_plot - min_plot) * (double)(width - 1));
                    int col_med = (int)round((datasets[d].median - min_plot) / (max_plot - min_plot) * (double)(width - 1));
                    int col_avg = (int)round((datasets[d].avg - min_plot) / (max_plot - min_plot) * (double)(width - 1));

                    if (col_start < 0) col_start = 0;
                    if (col_start >= width) col_start = width - 1;
                    if (col_end < 0) col_end = 0;
                    if (col_end >= width) col_end = width - 1;
                    if (col_med < 0) col_med = 0;
                    if (col_med >= width) col_med = width - 1;
                    if (col_avg < 0) col_avg = 0;
                    if (col_avg >= width) col_avg = width - 1;

                    for (int c = col_start; c <= col_end; c++) {
                        if (line[c] == ' ') line[c] = '_';
                    }
                    line[col_start] = '|';
                    line[col_end] = '|';
                    line[col_med] = 'M';
                    line[col_avg] = 'A';
                }

                for (int l = 0; l < n_bar_lines; l++) {
                    putchar('|');
                    fputs(bar_lines[l], stdout);
                    putchar('|');
                    putchar('\n');
                    free(bar_lines[l]);
                }
                free(bar_lines);
            }

            /* Bottom border */
            putchar('+');
            for (int i = 0; i < width; i++) putchar('-');
            putchar('+');
            putchar('\n');
        }
    }

    /* Print statistics table header */
    printf("    N           Min           Max        Median           Avg        Stddev\n");

    /* Print rows and hypothesis tests */
    for (int i = 0; i < n_datasets; i++) {
        printf("%c %3zu%14.8g%14.8g%14.8g%14.8g%14.8g\n",
            datasets[i].symbol,
            datasets[i].n,
            datasets[i].min,
            datasets[i].max,
            datasets[i].median,
            datasets[i].avg,
            datasets[i].stddev);

        if (i > 0 && !opt_n) {
            /* Test datasets[i] against baseline datasets[0] */
            int n0 = (int)datasets[0].n;
            int n1 = (int)datasets[i].n;
            int df = n0 + n1 - 2;
            double t = get_t_value(df, opt_c);

            double diff = datasets[i].avg - datasets[0].avg;
            double sp2 = (datasets[0].ss + datasets[i].ss) / (double)df;
            double sp = sqrt(sp2);
            double se = sp * sqrt(1.0 / (double)n0 + 1.0 / (double)n1);
            double pm = t * se;

            /* Check if difference is proven */
            if (fabs(diff) > pm && fabs(diff) > 0.0) {
                printf("Difference at %.1f%% confidence\n", opt_c);
                printf("\t%g +/- %g\n", diff, pm);

                double diff_pct = (diff / datasets[0].avg) * 100.0;
                double pm_pct = 0.0;
                double ss_sum = datasets[0].ss + datasets[i].ss;
                if (ss_sum > 0.0) {
                    double r = datasets[i].avg / datasets[0].avg;
                    double num = datasets[0].ss * r * r + datasets[i].ss;
                    double ratio_sq = num / ss_sum;
                    pm_pct = (pm / datasets[0].avg) * sqrt(ratio_sq) * 100.0;
                }
                printf("\t%g%% +/- %g%%\n", diff_pct, pm_pct);
                printf("\t(Student's t, pooled s = %g)\n", sp);
            } else {
                printf("No difference proven at %.1f%% confidence\n", opt_c);
            }
        }
    }

    return 0;
}
