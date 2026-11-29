/* A small tool to do the statistics legwork on benchmarks etc. */

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <unistd.h>
#include <sys/ioctl.h>
#include <errno.h>

#include "t_table.h"

#define MAX_DATASETS 7

static const char symbols[MAX_DATASETS] = { 'x', '+', '*', '%', '#', '@', 'O' };

static const double conf_levels[6] = { 80.0, 90.0, 95.0, 98.0, 99.0, 99.5 };

struct dataset {
    char *name;
    char symbol;
    double *data;
    size_t count;
    size_t capacity;
    double min;
    double max;
    double median;
    double avg;
    double stddev;
};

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
        "\t-w : width of graph/test output (default 74 or terminal width)\n");
}

static int compare_double(const void *a, const void *b) {
    double da = *(const double *)a;
    double db = *(const double *)b;
    if (da < db) return -1;
    if (da > db) return 1;
    return 0;
}

static int add_point(struct dataset *ds, double val) {
    if (ds->count >= ds->capacity) {
        size_t new_cap = ds->capacity ? ds->capacity * 2 : 128;
        double *new_data = realloc(ds->data, new_cap * sizeof(double));
        if (!new_data) {
            fprintf(stderr, "Out of memory\n");
            return -1;
        }
        ds->data = new_data;
        ds->capacity = new_cap;
    }
    ds->data[ds->count++] = val;
    return 0;
}

static int parse_file(const char *progname, const char *filename, FILE *f, int target_col, const char *delim, struct dataset *ds) {
    char *line = NULL;
    size_t linecap = 0;
    ssize_t linelen;
    int linenum = 0;

    while ((linelen = getline(&line, &linecap, f)) > 0) {
        linenum++;
        if (linelen > 0 && line[linelen - 1] == '\n') {
            line[linelen - 1] = '\0';
            linelen--;
        }
        if (linelen > 0 && line[linelen - 1] == '\r') {
            line[linelen - 1] = '\0';
            linelen--;
        }

        char *p = line;
        char *token;
        int col = 0;
        while ((token = strsep(&p, delim)) != NULL) {
            if (*token == '\0') continue;
            if (*token == '#') break;
            col++;
            if (col == target_col) {
                char *endptr;
                double val = strtod(token, &endptr);
                if (endptr == token || *endptr != '\0') {
                    fprintf(stderr, "%s: Invalid data on line %d in %s\n", progname, linenum, filename);
                    free(line);
                    return -1;
                }
                if (add_point(ds, val) < 0) {
                    free(line);
                    return -1;
                }
                break;
            }
        }
    }
    free(line);
    return 0;
}

static void compute_stats(struct dataset *ds) {
    if (ds->count == 0) return;

    double sum = 0.0;
    for (size_t i = 0; i < ds->count; i++) {
        sum += ds->data[i];
    }
    ds->avg = sum / (double)ds->count;

    if (ds->count > 1) {
        double sum_sq = 0.0;
        for (size_t i = 0; i < ds->count; i++) {
            double diff = ds->data[i] - ds->avg;
            sum_sq += diff * diff;
        }
        ds->stddev = sqrt(sum_sq / (double)(ds->count - 1));
    } else {
        ds->stddev = 0.0;
    }

    qsort(ds->data, ds->count, sizeof(double), compare_double);
    ds->min = ds->data[0];
    ds->max = ds->data[ds->count - 1];

    if (ds->count % 2 == 1) {
        ds->median = ds->data[ds->count / 2];
    } else {
        ds->median = (ds->data[ds->count / 2 - 1] + ds->data[ds->count / 2]) / 2.0;
    }
}

static int get_bucket(double val, double min_plot, double span, int width) {
    if (span <= 0) return 0;
    int b = (int)round((val - min_plot) / span * (double)(width - 1));
    if (b < 0) b = 0;
    if (b >= width) b = width - 1;
    return b;
}

static void plot_graph(struct dataset *datasets, int num_datasets, int width, int separate_bars) {
    double min_plot = datasets[0].min;
    double max_plot = datasets[0].max;

    for (int i = 0; i < num_datasets; i++) {
        if (datasets[i].min < min_plot) min_plot = datasets[i].min;
        if (datasets[i].max > max_plot) max_plot = datasets[i].max;
        double left = datasets[i].avg - datasets[i].stddev;
        double right = datasets[i].avg + datasets[i].stddev;
        if (left < min_plot) min_plot = left;
        if (right > max_plot) max_plot = right;
    }

    double span = max_plot - min_plot;

    if (span <= 0.0) {
        printf("[no plot, span is zero width]\n");
        return;
    }

    /* Allocate bucket counts for each dataset */
    int **counts = malloc(num_datasets * sizeof(int *));
    for (int i = 0; i < num_datasets; i++) {
        counts[i] = calloc(width, sizeof(int));
        for (size_t j = 0; j < datasets[i].count; j++) {
            int b = get_bucket(datasets[i].data[j], min_plot, span, width);
            counts[i][b]++;
        }
    }

    /* Find max height across all columns: max count for any single dataset in that column */
    int max_h = 0;
    for (int i = 0; i < num_datasets; i++) {
        for (int x = 0; x < width; x++) {
            if (counts[i][x] > max_h) max_h = counts[i][x];
        }
    }

    /* Print top border */
    putchar('+');
    for (int x = 0; x < width; x++) putchar('-');
    putchar('+');
    putchar('\n');

    /* Print dot plot rows from top (h = max_h) down to 1 */
    for (int h = max_h; h >= 1; h--) {
        putchar('|');
        for (int x = 0; x < width; x++) {
            int mask = 0;
            for (int i = 0; i < num_datasets; i++) {
                if (counts[i][x] >= h) {
                    mask |= (1 << i);
                }
            }
            static const char glyph_table[128] =
                " x+*****%#@OOOOO"
                "##OOOOOO##OOOOOO"
                "@O@OOOOO@O@OOOOO"
                "OOOOOOOOOOOOOOOO"
                "OOOOOOOOOOOOOOOO"
                "OOOOOOOOOOOOOOOO"
                "OOOOOOOOOOOOOOOO"
                "OOOOOOOOOOOOOOOO";
            char cell = glyph_table[mask];
            putchar(cell);
        }
        putchar('|');
        putchar('\n');
    }

    /* Free counts */
    for (int i = 0; i < num_datasets; i++) free(counts[i]);
    free(counts);

    /* Bar lines */
    if (separate_bars) {
        for (int i = 0; i < num_datasets; i++) {
            char *bar = malloc(width + 1);
            memset(bar, ' ', width);
            bar[width] = '\0';

            int b_left = get_bucket(datasets[i].avg - datasets[i].stddev, min_plot, span, width);
            int b_right = get_bucket(datasets[i].avg + datasets[i].stddev, min_plot, span, width);
            int b_med = get_bucket(datasets[i].median, min_plot, span, width);
            int b_avg = get_bucket(datasets[i].avg, min_plot, span, width);

            for (int x = b_left + 1; x < b_right; x++) {
                bar[x] = '_';
            }
            bar[b_left] = '|';
            bar[b_right] = '|';
            bar[b_med] = 'M';
            bar[b_avg] = 'A';

            putchar('|');
            fputs(bar, stdout);
            putchar('|');
            putchar('\n');
            free(bar);
        }
    } else {
        char *bar = malloc(width + 1);
        memset(bar, ' ', width);
        bar[width] = '\0';

        for (int i = 0; i < num_datasets; i++) {
            int b_left = get_bucket(datasets[i].avg - datasets[i].stddev, min_plot, span, width);
            int b_right = get_bucket(datasets[i].avg + datasets[i].stddev, min_plot, span, width);
            int b_med = get_bucket(datasets[i].median, min_plot, span, width);
            int b_avg = get_bucket(datasets[i].avg, min_plot, span, width);

            for (int x = b_left + 1; x < b_right; x++) {
                if (bar[x] == ' ') bar[x] = '_';
            }
            bar[b_left] = '|';
            bar[b_right] = '|';
            bar[b_med] = 'M';
            bar[b_avg] = 'A';
        }

        putchar('|');
        fputs(bar, stdout);
        putchar('|');
        putchar('\n');
        free(bar);
    }

    /* Print bottom border */
    putchar('+');
    for (int x = 0; x < width; x++) putchar('-');
    putchar('+');
    putchar('\n');
}



static void test_difference(struct dataset *d1, struct dataset *d2, int conf_idx) {
    int df = (int)(d1->count + d2->count - 2);
    int df_lookup = df > 100 ? 101 : df;
    double t_val = t_table[df_lookup][conf_idx];

    double n1 = (double)d1->count;
    double n2 = (double)d2->count;
    double s1 = d1->stddev;
    double s2 = d2->stddev;

    double factor = (1.0 / n1 + 1.0 / n2) / (double)df;
    double var1 = s1 * s1 * (n1 - 1.0) * factor;
    double var2 = s2 * s2 * (n2 - 1.0) * factor;

    double se_diff = sqrt(var1 + var2);
    double moe = t_val * se_diff;
    double diff = d2->avg - d1->avg;

    double conf_pct = conf_levels[conf_idx];

    if (fabs(diff) > moe) {
        printf("Difference at %.1f%% confidence\n", conf_pct);
        printf("\t%g +/- %g\n", diff, moe);

        double term1 = (t_val * sqrt(var1)) * d2->avg / d1->avg;
        double term2 = t_val * sqrt(var2);
        double pct_moe = sqrt(term1 * term1 + term2 * term2) / d1->avg * 100.0;
        double pct_diff = diff / d1->avg * 100.0;

        printf("\t%g%% +/- %g%%\n", pct_diff, pct_moe);
        double pooled_s = sqrt(((n1 - 1.0) * s1 * s1 + (n2 - 1.0) * s2 * s2) / (double)df);
        printf("\t(Student's t, pooled s = %g)\n", pooled_s);
    } else {
        printf("No difference proven at %.1f%% confidence\n", conf_pct);
    }
}

int main(int argc, char **argv) {
    int target_col = 1;
    int conf_idx = 2; /* default 95% */
    const char *delim = " \t";
    int opt_A = 0;
    int opt_n = 0;
    int opt_s = 0;
    int width = 0;

    char *progname = strrchr(argv[0], '/');
    if (progname) progname++;
    else progname = argv[0];

    int ch;
    while ((ch = getopt(argc, argv, "AnsAc:C:d:w:")) != -1) {
        switch (ch) {
            case 'A':
                opt_A = 1;
                break;
            case 'n':
                opt_n = 1;
                break;
            case 's':
                opt_s = 1;
                break;
            case 'C': {
                char *endptr;
                long c = strtol(optarg, &endptr, 10);
                if (endptr == optarg || *endptr != '\0') {
                    fprintf(stderr, "Invalid column number.\n");
                    usage();
                    return 2;
                }
                if (c <= 0) {
                    fprintf(stderr, "Column number should be positive.\n");
                    usage();
                    return 2;
                }
                target_col = (int)c;
                break;
            }
            case 'c': {
                char *endptr;
                double c = strtod(optarg, &endptr);
                if (endptr == optarg || *endptr != '\0') {
                    fprintf(stderr, "Not a floating point number\n");
                    usage();
                    return 2;
                }
                int found = -1;
                for (int i = 0; i < 6; i++) {
                    if (fabs(c - conf_levels[i]) < 1e-4) {
                        found = i;
                        break;
                    }
                }
                if (found == -1) {
                    fprintf(stderr, "No support for confidence level\n");
                    usage();
                    return 2;
                }
                conf_idx = found;
                break;
            }
            case 'd':
                if (*optarg == '\0') {
                    fprintf(stderr, "Can't use empty delimiter string\n");
                    usage();
                    return 2;
                }
                delim = optarg;
                break;
            case 'w': {
                char *endptr;
                long w = strtol(optarg, &endptr, 10);
                if (endptr == optarg || *endptr != '\0') {
                    fprintf(stderr, "Invalid width, not a number.\n");
                    usage();
                    return 2;
                }
                width = (int)w;
                break;
            }
            default:
                fprintf(stderr, "Unknown option\n");
                usage();
                return 2;
        }
    }

    if (width == 0) {
        struct winsize ws;
        if (ioctl(STDOUT_FILENO, TIOCGWINSZ, &ws) != -1 && ws.ws_col > 0) {
            width = ws.ws_col - 2;
            if (width < 0) width = 0;
        } else {
            width = 74;
        }
    }

    argc -= optind;
    argv += optind;

    if (argc > MAX_DATASETS) {
        fprintf(stderr, "Too many datasets.\n");
        usage();
        return 2;
    }

    struct dataset datasets[MAX_DATASETS];
    int num_datasets = 0;

    if (argc == 0) {
        memset(&datasets[0], 0, sizeof(struct dataset));
        datasets[0].name = "<stdin>";
        datasets[0].symbol = symbols[0];
        if (parse_file(progname, "<stdin>", stdin, target_col, delim, &datasets[0]) < 0) {
            return 2;
        }
        if (datasets[0].count < 3) {
            fprintf(stderr, "Dataset <stdin> must contain at least 3 data points\n");
            return 2;
        }
        compute_stats(&datasets[0]);
        num_datasets = 1;
    } else {
        for (int i = 0; i < argc; i++) {
            memset(&datasets[i], 0, sizeof(struct dataset));
            datasets[i].name = argv[i];
            datasets[i].symbol = symbols[i];

            FILE *f;
            if (i == 0 && strcmp(argv[i], "-") == 0) {
                f = stdin;
                /* keep "-" as name */
            } else {
                f = fopen(argv[i], "r");
                if (!f) {
                    fprintf(stderr, "%s: Cannot open %s: %s\n", progname, argv[i], strerror(errno));
                    return 2;
                }
            }

            if (parse_file(progname, datasets[i].name, f, target_col, delim, &datasets[i]) < 0) {
                if (f != stdin) fclose(f);
                return 2;
            }
            if (f != stdin) fclose(f);

            if (datasets[i].count < 3) {
                fprintf(stderr, "Dataset %s must contain at least 3 data points\n", datasets[i].name);
                return 2;
            }
            compute_stats(&datasets[i]);
            num_datasets++;
        }
    }

    /* Print dataset names */
    for (int i = 0; i < num_datasets; i++) {
        printf("%c %s\n", datasets[i].symbol, datasets[i].name);
    }

    /* Plot graph if not suppressed */
    if (!opt_A && !opt_n) {
        plot_graph(datasets, num_datasets, width, opt_s);
    }

    /* Print summary statistics and hypothesis tests */
    printf("%-5s %13s %13s %13s %13s %13s\n", "    N", "Min", "Max", "Median", "Avg", "Stddev");
    printf("%c %3zu %13.8g %13.8g %13.8g %13.8g %13.8g\n",
        datasets[0].symbol,
        datasets[0].count,
        datasets[0].min,
        datasets[0].max,
        datasets[0].median,
        datasets[0].avg,
        datasets[0].stddev);
    for (int i = 1; i < num_datasets; i++) {
        printf("%c %3zu %13.8g %13.8g %13.8g %13.8g %13.8g\n",
            datasets[i].symbol,
            datasets[i].count,
            datasets[i].min,
            datasets[i].max,
            datasets[i].median,
            datasets[i].avg,
            datasets[i].stddev);
        if (!opt_n) {
            test_difference(&datasets[0], &datasets[i], conf_idx);
        }
    }

    for (int i = 0; i < num_datasets; i++) {
        free(datasets[i].data);
    }

    return 0;
}
