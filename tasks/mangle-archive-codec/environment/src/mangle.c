/* mangle -- reference implementation of the MNG1 container format, version 2.
 *
 * Built only inside the Dockerfile builder stage; the final image ships the
 * stripped binary at /app/ref/mangle and nothing else from this file.
 *
 * Layout (deliberately not documented in the man page beyond behaviour):
 *
 *   offset 0    magic "MNG1"
 *   offset 4    u8  format version (2)
 *   offset 5    u8  flags, bit 0 = "at least one chunk is stored packed"
 *   offset 6    u16 reserved, must be zero
 *   offset 8    u32 little-endian original size in bytes
 *   offset 12   u32 little-endian chunk count
 *   offset 16   chunk table: per chunk, u32 stored bytes then u32 decoded bytes
 *   after table chunk payloads, back to back, no padding
 *   after last  u32 LE CRC-32C (Castagnoli) of every preceding byte
 *
 * Chunks hold 1..256 bytes of the original file. A chunk is stored packed only
 * when the packed form is strictly smaller. Packing is greedy: a repeat token
 * for every run of three or more equal bytes (at most 128 copies), literal
 * tokens for everything else (at most 128 bytes). The writer chooses chunk
 * boundaries so that the archive is as small as possible; among minimal
 * segmentations it uses the fewest chunks, and among those the longest first
 * chunk, recursively.
 */

#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define MAX_CHUNK 256u
#define TABLE_ENTRY 8u
#define FORMAT_VERSION 2u
#define HEADER_SIZE 16u
#define FLAG_PACKED 0x01u

#ifndef NO_ENCODE
static const char *PROG = "mangle";
#else
static const char *PROG = "mangle";
#endif

/* ---------------------------------------------------------------- CRC-32C */

static uint32_t crc_table[256];

static void crc_init(void) {
    for (uint32_t i = 0; i < 256; i++) {
        uint32_t c = i;
        for (int k = 0; k < 8; k++) {
            c = (c & 1u) ? (0x82F63B78u ^ (c >> 1)) : (c >> 1);
        }
        crc_table[i] = c;
    }
}

static uint32_t crc32c(const uint8_t *buf, size_t len) {
    uint32_t crc = 0xFFFFFFFFu;
    for (size_t i = 0; i < len; i++) {
        crc = crc_table[(crc ^ buf[i]) & 0xFFu] ^ (crc >> 8);
    }
    return crc ^ 0xFFFFFFFFu;
}

/* --------------------------------------------------------------- PackBits */

/* Repeat control byte c in [128, 255] -> repeat next byte (257 - c) times.
 * Literal control byte c in [0, 127]  -> copy the next (c + 1) bytes. */

#ifndef NO_ENCODE
static size_t run_length(const uint8_t *in, size_t n, size_t i) {
    size_t run = 1;
    while (i + run < n && in[i + run] == in[i] && run < 128) {
        run++;
    }
    return run;
}

/* Greedy packed size of every prefix of in[i .. i+limit), into cost[1..limit].
 * cost[k] is the packed size of exactly in[i .. i+k), so a prefix that cuts a
 * run short must be priced as literals rather than as a repeat token. */
static void greedy_row(const uint8_t *in, size_t n, size_t i, size_t limit,
                       size_t *cost) {
    size_t emitted = 0, k = 0;

    while (k < limit) {
        size_t run = run_length(in, n, i + k);
        if (run >= 3) {
            size_t span = run < limit - k ? run : limit - k;
            cost[k + 1] = emitted + 2;                 /* one byte: literal */
            if (k + 2 <= limit) {
                cost[k + 2] = emitted + 3;             /* two bytes: literal */
            }
            for (size_t extra = 3; extra <= span; extra++) {
                cost[k + extra] = emitted + 2;         /* repeat token */
            }
            emitted += 2;
            k += span;
            continue;
        }

        /* literal token: up to 128 bytes, stopping before the next long run */
        size_t lit = 0;
        while (k + lit < limit && lit < 128 && run_length(in, n, i + k + lit) < 3) {
            lit++;
            cost[k + lit] = emitted + 1 + lit;
        }
        if (lit == 0) {
            cost[k + 1] = emitted + 2;
            emitted += 2;
            k += 1;
            continue;
        }
        emitted += 1 + lit;
        k += lit;
    }
}

static size_t greedy_pack(const uint8_t *in, size_t n, uint8_t *out) {
    size_t i = 0, o = 0;
    while (i < n) {
        size_t run = run_length(in, n, i);
        if (run >= 3) {
            out[o++] = (uint8_t)(257 - run);
            out[o++] = in[i];
            i += run;
            continue;
        }
        size_t start = i, lit = 0;
        while (i < n && lit < 128) {
            if (run_length(in, n, i) >= 3) {
                break;
            }
            i++;
            lit++;
        }
        out[o++] = (uint8_t)(lit - 1);
        memcpy(out + o, in + start, lit);
        o += lit;
    }
    return o;
}
#endif /* !NO_ENCODE */

static int unpack_bits(const uint8_t *in, size_t n, uint8_t *out, size_t cap,
                       size_t *out_len) {
    size_t i = 0, o = 0;
    while (i < n) {
        uint8_t c = in[i++];
        if (c < 128) {
            size_t len = (size_t)c + 1;
            if (i + len > n || o + len > cap) {
                return -1;
            }
            memcpy(out + o, in + i, len);
            i += len;
            o += len;
        } else {
            size_t len = 257u - (size_t)c;
            if (i >= n || o + len > cap) {
                return -1;
            }
            memset(out + o, in[i], len);
            i++;
            o += len;
        }
    }
    *out_len = o;
    return 0;
}

/* ------------------------------------------------------------------- I/O  */

static uint8_t *read_file(const char *path, size_t *len_out) {
    FILE *f = fopen(path, "rb");
    if (!f) {
        fprintf(stderr, "%s: cannot open %s: %s\n", PROG, path, strerror(errno));
        return NULL;
    }
    size_t cap = 1u << 16, len = 0;
    uint8_t *buf = malloc(cap);
    if (!buf) {
        fclose(f);
        fprintf(stderr, "%s: out of memory\n", PROG);
        return NULL;
    }
    for (;;) {
        if (len == cap) {
            cap *= 2;
            uint8_t *grown = realloc(buf, cap);
            if (!grown) {
                free(buf);
                fclose(f);
                fprintf(stderr, "%s: out of memory\n", PROG);
                return NULL;
            }
            buf = grown;
        }
        size_t got = fread(buf + len, 1, cap - len, f);
        len += got;
        if (got == 0) {
            break;
        }
    }
    fclose(f);
    *len_out = len;
    return buf;
}

static int write_file(const char *path, const uint8_t *buf, size_t len) {
    FILE *f = fopen(path, "wb");
    if (!f) {
        fprintf(stderr, "%s: cannot open %s: %s\n", PROG, path, strerror(errno));
        return -1;
    }
    if (len && fwrite(buf, 1, len, f) != len) {
        fprintf(stderr, "%s: cannot write %s: %s\n", PROG, path, strerror(errno));
        fclose(f);
        return -1;
    }
    if (fclose(f) != 0) {
        fprintf(stderr, "%s: cannot write %s: %s\n", PROG, path, strerror(errno));
        return -1;
    }
    return 0;
}

#ifndef NO_ENCODE
static void put_u32(uint8_t *p, uint32_t v) {
    p[0] = (uint8_t)(v & 0xFFu);
    p[1] = (uint8_t)((v >> 8) & 0xFFu);
    p[2] = (uint8_t)((v >> 16) & 0xFFu);
    p[3] = (uint8_t)((v >> 24) & 0xFFu);
}

#endif /* !NO_ENCODE */

static uint32_t get_u32(const uint8_t *p) {
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

/* ---------------------------------------------------------------- encode  */

#ifndef NO_ENCODE
static int cmd_encode(const char *in_path, const char *out_path) {
    size_t n = 0;
    uint8_t *src = read_file(in_path, &n);
    if (!src) {
        return 1;
    }

    size_t *cost = malloc((n + 1) * sizeof(size_t));
    uint32_t *count = malloc((n + 1) * sizeof(uint32_t));
    uint32_t *next = malloc((n + 1) * sizeof(uint32_t));
    size_t *row = malloc((MAX_CHUNK + 1) * sizeof(size_t));
    uint8_t *scratch = malloc(2 * MAX_CHUNK + 4);
    if (!cost || !count || !next || !row || !scratch) {
        fprintf(stderr, "%s: out of memory\n", PROG);
        return 1;
    }

    cost[n] = 0;
    count[n] = 0;
    next[n] = (uint32_t)n;

    for (size_t i = n; i-- > 0;) {
        size_t limit = n - i;
        if (limit > MAX_CHUNK) {
            limit = MAX_CHUNK;
        }
        greedy_row(src, n, i, limit, row);

        size_t best_cost = (size_t)-1, best_span = 0;
        uint32_t best_count = 0;
        for (size_t k = 1; k <= limit; k++) {
            size_t packed = row[k];
            size_t stored = packed < k ? packed : k;
            size_t cand = TABLE_ENTRY + stored + cost[i + k];
            uint32_t cand_count = count[i + k] + 1;
            if (best_cost == (size_t)-1 || cand < best_cost ||
                (cand == best_cost && cand_count < best_count) ||
                (cand == best_cost && cand_count == best_count && k > best_span)) {
                best_cost = cand;
                best_count = cand_count;
                best_span = k;
            }
        }
        cost[i] = best_cost;
        count[i] = best_count;
        next[i] = (uint32_t)(i + best_span);
    }

    size_t chunks = count[0];
    size_t total = HEADER_SIZE + TABLE_ENTRY * chunks + 4;
    size_t *stored_len = malloc((chunks + 1) * sizeof(size_t));
    size_t *plain_len = malloc((chunks + 1) * sizeof(size_t));
    uint8_t **payload = malloc((chunks + 1) * sizeof(uint8_t *));
    if (!stored_len || !plain_len || !payload) {
        fprintf(stderr, "%s: out of memory\n", PROG);
        return 1;
    }

    size_t at = 0;
    for (size_t c = 0; c < chunks; c++) {
        size_t span = next[at] - at;
        size_t packed = greedy_pack(src + at, span, scratch);
        plain_len[c] = span;
        if (packed < span) {
            payload[c] = malloc(packed);
            memcpy(payload[c], scratch, packed);
            stored_len[c] = packed;
        } else {
            payload[c] = malloc(span);
            memcpy(payload[c], src + at, span);
            stored_len[c] = span;
        }
        total += stored_len[c];
        at = next[at];
    }

    uint8_t *out = calloc(1, total);
    if (!out) {
        fprintf(stderr, "%s: out of memory\n", PROG);
        return 1;
    }
    memcpy(out, "MNG1", 4);
    out[4] = (uint8_t)FORMAT_VERSION;
    out[5] = 0;
    for (size_t c = 0; c < chunks; c++) {
        if (stored_len[c] < plain_len[c]) {
            out[5] = FLAG_PACKED;
            break;
        }
    }
    put_u32(out + 8, (uint32_t)n);
    put_u32(out + 12, (uint32_t)chunks);
    size_t pos = HEADER_SIZE;
    for (size_t c = 0; c < chunks; c++) {
        put_u32(out + pos, (uint32_t)stored_len[c]);
        put_u32(out + pos + 4, (uint32_t)plain_len[c]);
        pos += TABLE_ENTRY;
    }
    for (size_t c = 0; c < chunks; c++) {
        memcpy(out + pos, payload[c], stored_len[c]);
        pos += stored_len[c];
        free(payload[c]);
    }
    put_u32(out + pos, crc32c(out, pos));
    pos += 4;

    int rc = write_file(out_path, out, pos) == 0 ? 0 : 1;

    free(out);
    free(src);
    free(cost);
    free(count);
    free(next);
    free(row);
    free(scratch);
    free(stored_len);
    free(plain_len);
    free(payload);
    return rc;
}
#endif /* !NO_ENCODE */

/* ---------------------------------------------------------------- decode  */

typedef struct {
    size_t stored;
    size_t plain;
} ChunkInfo;

static int load_archive(const char *path, uint8_t **decoded, size_t *decoded_len,
                        int strict, FILE *dump) {
    size_t size = 0;
    uint8_t *buf = read_file(path, &size);
    if (!buf) {
        return 1;
    }

    if (size < HEADER_SIZE || memcmp(buf, "MNG1", 4) != 0) {
        fprintf(stderr, "%s: not a mangle archive\n", PROG);
        free(buf);
        return 2;
    }
    if (buf[4] != FORMAT_VERSION) {
        fprintf(stderr, "%s: unsupported version %u\n", PROG, (unsigned)buf[4]);
        free(buf);
        return 3;
    }
    if (buf[6] != 0 || buf[7] != 0) {
        fprintf(stderr, "%s: archive is inconsistent\n", PROG);
        free(buf);
        return 2;
    }

    uint32_t orig = get_u32(buf + 8);
    uint32_t nchunks = get_u32(buf + 12);
    size_t table_end = HEADER_SIZE + TABLE_ENTRY * (size_t)nchunks;
    if (table_end > size) {
        fprintf(stderr, "%s: archive is truncated\n", PROG);
        free(buf);
        return 2;
    }

    ChunkInfo *info = malloc(((size_t)nchunks + 1) * sizeof(ChunkInfo));
    if (!info) {
        fprintf(stderr, "%s: out of memory\n", PROG);
        free(buf);
        return 1;
    }

    size_t pos = table_end, sum = 0;
    int packed_seen = 0;
    for (uint32_t i = 0; i < nchunks; i++) {
        size_t stored = get_u32(buf + HEADER_SIZE + TABLE_ENTRY * i);
        size_t plain = get_u32(buf + HEADER_SIZE + TABLE_ENTRY * i + 4);
        if (plain == 0 || plain > MAX_CHUNK) {
            fprintf(stderr, "%s: archive is inconsistent\n", PROG);
            free(info);
            free(buf);
            return 2;
        }
        if (pos + stored > size) {
            fprintf(stderr, "%s: archive is truncated\n", PROG);
            free(info);
            free(buf);
            return 2;
        }
        if (stored < plain) {
            packed_seen = 1;
        } else if (stored > plain) {
            fprintf(stderr, "%s: archive is inconsistent\n", PROG);
            free(info);
            free(buf);
            return 2;
        }
        info[i].stored = stored;
        info[i].plain = plain;
        sum += plain;
        pos += stored;
    }

    if (pos + 4 > size) {
        fprintf(stderr, "%s: archive is truncated\n", PROG);
        free(info);
        free(buf);
        return 2;
    }
    size_t crc_at = pos;
    uint32_t stored_crc = get_u32(buf + crc_at);
    if (crc32c(buf, crc_at) != stored_crc) {
        fprintf(stderr, "%s: checksum mismatch\n", PROG);
        free(info);
        free(buf);
        return 2;
    }
    if (crc_at + 4 != size) {
        fprintf(stderr, "%s: archive is inconsistent\n", PROG);
        free(info);
        free(buf);
        return 2;
    }
    if (strict && (((buf[5] & FLAG_PACKED) != 0) != (packed_seen != 0))) {
        fprintf(stderr, "%s: archive is inconsistent\n", PROG);
        free(info);
        free(buf);
        return 2;
    }
    if (sum != (size_t)orig) {
        fprintf(stderr, "%s: archive is inconsistent\n", PROG);
        free(info);
        free(buf);
        return 2;
    }

    if (dump) {
        fprintf(dump, "format MNG1 v2\n");
        fprintf(dump, "flags 0x%02x %s\n", buf[5],
                (buf[5] & FLAG_PACKED) ? "packed" : "plain");
        fprintf(dump, "original %u\n", orig);
        fprintf(dump, "chunks %u\n", nchunks);
    }

    uint8_t *plain = malloc((size_t)orig + 1u);
    if (!plain) {
        fprintf(stderr, "%s: out of memory\n", PROG);
        free(info);
        free(buf);
        return 1;
    }

    pos = table_end;
    size_t out_pos = 0;
    for (uint32_t i = 0; i < nchunks; i++) {
        size_t stored = info[i].stored, want = info[i].plain;
        if (stored == want) {
            memcpy(plain + out_pos, buf + pos, stored);
        } else {
            size_t produced = 0;
            if (unpack_bits(buf + pos, stored, plain + out_pos, want, &produced) != 0 ||
                produced != want) {
                fprintf(stderr, "%s: archive is inconsistent\n", PROG);
                free(plain);
                free(info);
                free(buf);
                return 2;
            }
        }
        if (dump) {
            fprintf(dump, "chunk %u %s %zu %zu\n", i, stored < want ? "packed" : "raw",
                    stored, want);
        }
        out_pos += want;
        pos += stored;
    }

    if (dump) {
        fprintf(dump, "crc32c %08x\n", stored_crc);
    }

    free(buf);
    free(info);

    *decoded = plain;
    *decoded_len = out_pos;
    return 0;
}

static int cmd_decode(const char *in_path, const char *out_path) {
    uint8_t *plain = NULL;
    size_t len = 0;
    int rc = load_archive(in_path, &plain, &len, 0, NULL);
    if (rc != 0) {
        return rc;
    }
    rc = write_file(out_path, plain, len) == 0 ? 0 : 1;
    free(plain);
    return rc;
}

static int cmd_verify(const char *in_path, int strict) {
    uint8_t *plain = NULL;
    size_t len = 0;
    int rc = load_archive(in_path, &plain, &len, strict, NULL);
    free(plain);
    return rc;
}

static int cmd_info(const char *in_path) {
    uint8_t *plain = NULL;
    size_t len = 0;
    int rc = load_archive(in_path, &plain, &len, 0, stdout);
    free(plain);
    return rc;
}

/* ------------------------------------------------------------------ main  */

static void usage(void) {
    fprintf(stderr, "usage: mangle encode IN OUT\n");
    fprintf(stderr, "       mangle decode IN OUT\n");
    fprintf(stderr, "       mangle verify [--strict] IN\n");
    fprintf(stderr, "       mangle info IN\n");
}

int main(int argc, char **argv) {
    crc_init();

    if (argc == 2 && strcmp(argv[1], "--version") == 0) {
        printf("mangle 2.0 (MNG1 v2)\n");
        return 0;
    }
    if (argc == 4 && strcmp(argv[1], "encode") == 0) {
#ifdef NO_ENCODE
        fprintf(stderr, "%s: this build cannot write archives\n", PROG);
        return 1;
#else
        return cmd_encode(argv[2], argv[3]);
#endif
    }
    if (argc == 4 && strcmp(argv[1], "decode") == 0) {
        return cmd_decode(argv[2], argv[3]);
    }
    if (argc == 3 && strcmp(argv[1], "verify") == 0) {
        return cmd_verify(argv[2], 0);
    }
    if (argc == 4 && strcmp(argv[1], "verify") == 0 &&
        strcmp(argv[2], "--strict") == 0) {
        return cmd_verify(argv[3], 1);
    }
    if (argc == 3 && strcmp(argv[1], "info") == 0) {
        return cmd_info(argv[2]);
    }
    usage();
    return 1;
}
