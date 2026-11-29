#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <ctype.h>
#include <unistd.h>
#include <errno.h>
#include <sys/ioctl.h>
#include "t_table.h"

#define MAX_DATASETS 7
static const char symbol_table[] = " x+*%#@O";

struct dataset {
    char *name;
    char symbol;
    double *data;
    size_t n;
    size_t capacity;
    double min;
    double max;
    double median;
    double avg;
    double stddev;
    double ssq;
};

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

static int compare_doubles(const void *a, const void *b) {
    double da = *(const double *)a;
    double db = *(const double *)b;
    if (da < db) return -1;
    if (da > db) return 1;
    return 0;
}

static void add_point(struct dataset *ds, double val) {
    if (ds->n >= ds->capacity) {
        ds->capacity = ds->capacity ? ds->capacity * 2 : 256;
        ds->data = realloc(ds->data, ds->capacity * sizeof(double));
        if (!ds->data) {
            perror("realloc");
            exit(2);
        }
    }
    ds->data[ds->n++] = val;
}

static void load_dataset(struct dataset *ds, const char *filename, int col, const char *delims, const char *progname) {
    FILE *f;
    int is_stdin = 0;
    if (filename == NULL || strcmp(filename, "-") == 0) {
        f = stdin;
        ds->name = strdup("<stdin>");
        is_stdin = 1;
    } else {
        f = fopen(filename, "r");
        if (!f) {
            fprintf(stderr, "%s: Cannot open %s: %s\n", progname, filename, strerror(errno));
            exit(2);
        }
        ds->name = strdup(filename);
    }

    char *line = NULL;
    size_t linecap = 0;
    ssize_t linelen;
    int linenum = 0;

    while ((linelen = getline(&line, &linecap, f)) > 0) {
        linenum++;
        /* Strip comment starting with '#' */
        char *hash = strchr(line, '#');
        if (hash) {
            *hash = '\0';
        }

        /* Tokenize line by delims */
        int cur_col = 0;
        char *tok = strtok(line, delims);
        char *target_tok = NULL;
        while (tok != NULL) {
            cur_col++;
            if (cur_col == col) {
                target_tok = tok;
                break;
            }
            tok = strtok(NULL, delims);
        }

        if (target_tok == NULL) {
            /* Column not found in this line; ignore line */
            continue;
        }

        /* Parse number with strtod */
        char *endptr;
        errno = 0;
        double val = strtod(target_tok, &endptr);
        while (isspace((unsigned char)*endptr)) {
            endptr++;
        }
        if (*endptr != '\0' || endptr == target_tok || errno != 0) {
            fprintf(stderr, "%s: Invalid data on line %d in %s\n", progname, linenum, ds->name);
            exit(2);
        }
        add_point(ds, val);
    }

    free(line);
    if (!is_stdin) {
        fclose(f);
    }

    if (ds->n < 3) {
        fprintf(stderr, "Dataset %s must contain at least 3 data points\n", ds->name);
        exit(2);
    }

    /* Compute stats */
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
    ds->avg = sum / ds->n;

    double ssq = 0.0;
    for (size_t i = 0; i < ds->n; i++) {
        double diff = ds->data[i] - ds->avg;
        ssq += diff * diff;
    }
    ds->ssq = ssq;
    ds->stddev = sqrt(ssq / (ds->n - 1));
}

static const struct t_table_entry *find_t_entry(double conf) {
    for (size_t i = 0; i < sizeof(t_tables) / sizeof(t_tables[0]); i++) {
        if (fabs(t_tables[i].conf - conf) < 0.001) {
            return &t_tables[i];
        }
    }
    return NULL;
}

static double get_t_val(const struct t_table_entry *entry, int df) {
    if (df <= 100) {
        return entry->values[df];
    }
    return entry->inf_val;
}

static int map_val(double val, double min, double span, int width) {
    if (width <= 0) return 0;
    int col = (int)floor((val - min) * (width - 1) / span + 0.5);
    if (col < 0) col = 0;
    if (col >= width) col = width - 1;
    return col;
}

static void draw_graph(struct dataset *datasets, int num_datasets, int width, int separate_bars) {
    /* Global min and max include min/max and avg +/- stddev of all datasets */
    double g_min = datasets[0].min;
    double g_max = datasets[0].max;
    for (int i = 0; i < num_datasets; i++) {
        if (datasets[i].min < g_min) g_min = datasets[i].min;
        if (datasets[i].max > g_max) g_max = datasets[i].max;
        double left = datasets[i].avg - datasets[i].stddev;
        double right = datasets[i].avg + datasets[i].stddev;
        if (left < g_min) g_min = left;
        if (right > g_max) g_max = right;
    }

    if (g_max <= g_min) {
        printf("[no plot, span is zero width]\n");
        return;
    }

    double span = g_max - g_min;

    /* Top border */
    putchar('+');
    for (int i = 0; i < width; i++) putchar('-');
    putchar('+');
    putchar('\n');

    /* Count points per column for each dataset */
    int alloc_w = (width > 0) ? width : 1;
    int *counts = calloc(num_datasets * alloc_w, sizeof(int));
    int max_count = 0;
    for (int d = 0; d < num_datasets; d++) {
        for (size_t i = 0; i < datasets[d].n; i++) {
            double val = datasets[d].data[i];
            int col = map_val(val, g_min, span, width);
            counts[d * alloc_w + col]++;
            if (counts[d * alloc_w + col] > max_count) {
                max_count = counts[d * alloc_w + col];
            }
        }
    }

    /* Print point rows from row = max_count down to 1 */
    for (int r = max_count; r >= 1; r--) {
        putchar('|');
        for (int c = 0; c < width; c++) {
            int combined = 0;
            for (int d = 0; d < num_datasets; d++) {
                if (counts[d * alloc_w + c] >= r) {
                    combined |= (d + 1);
                }
            }
            putchar(symbol_table[combined]);
        }
        putchar('|');
        putchar('\n');
    }

    free(counts);

    /* Bar rows */
    if (width == 0) {
        putchar('|');
        putchar('|');
        putchar('\n');
    } else if (separate_bars) {
        for (int d = 0; d < num_datasets; d++) {
            char *line = malloc(width + 1);
            memset(line, ' ', width);
            line[width] = '\0';

            int c_min = map_val(datasets[d].avg - datasets[d].stddev, g_min, span, width);
            int c_max = map_val(datasets[d].avg + datasets[d].stddev, g_min, span, width);
            int c_avg = map_val(datasets[d].avg, g_min, span, width);
            int c_med = map_val(datasets[d].median, g_min, span, width);

            for (int i = c_min; i <= c_max; i++) {
                line[i] = '_';
            }
            line[c_min] = '|';
            line[c_max] = '|';

            line[c_med] = 'M';
            line[c_avg] = 'A';

            putchar('|');
            fputs(line, stdout);
            putchar('|');
            putchar('\n');
            free(line);
        }
    } else {
        char *line = malloc(width + 1);
        memset(line, ' ', width);
        line[width] = '\0';

        for (int d = 0; d < num_datasets; d++) {
            int c_min = map_val(datasets[d].avg - datasets[d].stddev, g_min, span, width);
            int c_max = map_val(datasets[d].avg + datasets[d].stddev, g_min, span, width);
            int c_avg = map_val(datasets[d].avg, g_min, span, width);
            int c_med = map_val(datasets[d].median, g_min, span, width);

            for (int i = c_min; i <= c_max; i++) {
                if (line[i] == ' ') {
                    line[i] = '_';
                }
            }
            line[c_min] = '|';
            line[c_max] = '|';
            line[c_med] = 'M';
            line[c_avg] = 'A';
        }

        putchar('|');
        fputs(line, stdout);
        putchar('|');
        putchar('\n');
        free(line);
    }

    /* Bottom border */
    putchar('+');
    for (int i = 0; i < width; i++) putchar('-');
    putchar('+');
    putchar('\n');
}

int main(int argc, char *argv[]) {
    const char *progname = strrchr(argv[0], '/');
    progname = progname ? progname + 1 : argv[0];
    int col = 1;
    double confidence = 95.0;
    const char *delims = " \t";
    int opt_A = 0;
    int opt_n = 0;
    int opt_s = 0;
    int width = 74;
    int width_set = 0;

    int opt;
    while ((opt = getopt(argc, argv, "AnsqC:c:d:w:")) != -1) {
        switch (opt) {
        case 'A':
            opt_A = 1;
            break;
        case 'n':
            opt_n = 1;
            break;
        case 'q':
            opt_A = 1;
            break;
        case 's':
            opt_s = 1;
            break;
        case 'C': {
            char *endptr;
            col = (int)strtol(optarg, &endptr, 10);
            if (*endptr != '\0') {
                fprintf(stderr, "Invalid column number.\n");
                usage();
            }
            if (col <= 0) {
                fprintf(stderr, "Column number should be positive.\n");
                usage();
            }
            break;
        }
        case 'c': {
            char *endptr;
            confidence = strtod(optarg, &endptr);
            if (*endptr != '\0') {
                fprintf(stderr, "Not a floating point number\n");
                usage();
            }
            if (find_t_entry(confidence) == NULL) {
                fprintf(stderr, "No support for confidence level\n");
                usage();
            }
            break;
        }
        case 'd':
            delims = optarg;
            break;
        case 'w': {
            char *endptr;
            width = (int)strtol(optarg, &endptr, 10);
            if (*endptr != '\0') {
                fprintf(stderr, "Invalid width, not a number.\n");
                usage();
            }
            if (width < 0) {
                fprintf(stderr, "Unable to move beyond left margin.\n");
                usage();
            }
            width_set = 1;
            break;
        }
        default:
            fprintf(stderr, "Unknown option\n");
            usage();
        }
    }

    if (!width_set) {
        struct winsize ws;
        if (ioctl(STDOUT_FILENO, TIOCGWINSZ, &ws) == 0 && ws.ws_col > 0) {
            width = ws.ws_col - 2;
        } else {
            width = 74;
        }
    }

    int num_files = argc - optind;
    if (num_files > MAX_DATASETS) {
        fprintf(stderr, "Too many datasets.\n");
        usage();
    }

    struct dataset datasets[MAX_DATASETS];
    memset(datasets, 0, sizeof(datasets));
    int num_datasets = 0;

    if (num_files == 0) {
        datasets[0].symbol = symbol_table[1];
        load_dataset(&datasets[0], NULL, col, delims, progname);
        num_datasets = 1;
    } else {
        num_datasets = num_files;
        for (int i = 0; i < num_files; i++) {
            datasets[i].symbol = symbol_table[i + 1];
            load_dataset(&datasets[i], argv[optind + i], col, delims, progname);
        }
    }

    /* Print dataset headers */
    for (int i = 0; i < num_datasets; i++) {
        printf("%c %s\n", datasets[i].symbol, datasets[i].name);
    }

    /* Print graph */
    if (!opt_A && !opt_n) {
        draw_graph(datasets, num_datasets, width, opt_s);
    }

    /* Print table header */
    printf("    N           Min           Max        Median           Avg        Stddev\n");

    /* Print statistics for each dataset */
    const struct t_table_entry *t_entry = find_t_entry(confidence);

    for (int i = 0; i < num_datasets; i++) {
        printf("%c %3zu %13.8g %13.8g %13.8g %13.8g %13.8g\n",
               datasets[i].symbol,
               datasets[i].n,
               datasets[i].min,
               datasets[i].max,
               datasets[i].median,
               datasets[i].avg,
               datasets[i].stddev);

        if (i > 0 && !opt_n) {
            /* Compare dataset[i] with dataset[0] */
            struct dataset *d0 = &datasets[0];
            struct dataset *d1 = &datasets[i];

            int df = (int)(d0->n + d1->n - 2);
            double t_crit = get_t_val(t_entry, df);

            double ss0 = d0->ssq;
            double ss1 = d1->ssq;
            double ss_total = ss0 + ss1;
            double pooled_s = sqrt(ss_total / df);

            double se = pooled_s * sqrt(1.0 / d0->n + 1.0 / d1->n);
            double diff = d1->avg - d0->avg;
            double margin = t_crit * se;

            if (fabs(diff) > margin) {
                printf("Difference at %.1f%% confidence\n", confidence);
                printf("\t%g +/- %g\n", diff, margin);

                double scale_a = d1->avg / (d0->avg * d0->avg);
                double scale_b = 1.0 / d0->avg;
                double scale = 0.0;
                if (ss_total > 0.0) {
                    scale = sqrt((ss0 * scale_a * scale_a + ss1 * scale_b * scale_b) / ss_total);
                }
                double pct_diff = (diff / d0->avg) * 100.0;
                double pct_margin = margin * scale * 100.0;

                printf("\t%g%% +/- %g%%\n", pct_diff, fabs(pct_margin));
                printf("\t(Student's t, pooled s = %g)\n", pooled_s);
            } else {
                printf("No difference proven at %.1f%% confidence\n", confidence);
            }
        }
    }

    return 0;
}
