#ifndef AWK_TYPES_H
#define AWK_TYPES_H

#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <math.h>
#include <sys/mman.h>
#include <setjmp.h>
#include <wchar.h>
#include <wctype.h>
#include <ctype.h>
#include <time.h>
#include <fcntl.h>
#include <locale.h>
#include <errno.h>
#include <stdarg.h>
#include <signal.h>
#include <assert.h>

extern uint64_t X[32];
extern double D[32];
extern uint64_t SP;
extern int flag_N, flag_Z, flag_C, flag_V;
extern uint64_t tmp_a, tmp_b, tmp_res;
extern uint64_t tmp_a, tmp_b, tmp_res;
extern jmp_buf awk_env;

#define COND_eq() (flag_Z == 1)
#define COND_ne() (flag_Z == 0)
#define COND_cs() (flag_C == 1)
#define COND_hs() (flag_C == 1)
#define COND_cc() (flag_C == 0)
#define COND_lo() (flag_C == 0)
#define COND_mi() (flag_N == 1)
#define COND_pl() (flag_N == 0)
#define COND_vs() (flag_V == 1)
#define COND_vc() (flag_V == 0)
#define COND_hi() (flag_C == 1 && flag_Z == 0)
#define COND_pmore() (flag_C == 1 && flag_Z == 0)
#define COND_ls() (flag_C == 0 || flag_Z == 1)
#define COND_ge() (flag_N == flag_V)
#define COND_lt() (flag_N != flag_V)
#define COND_gt() (flag_Z == 0 && flag_N == flag_V)
#define COND_le() (flag_Z == 1 || flag_N != flag_V)

static inline void SET_FLAGS_SUB64(uint64_t a, uint64_t b, uint64_t res) {
    flag_N = (res >> 63) & 1;
    flag_Z = (res == 0);
    flag_C = (a >= b);
    flag_V = (((a ^ b) & (a ^ res)) >> 63) & 1;
}

static inline void SET_FLAGS_SUB32(uint32_t a, uint32_t b, uint32_t res) {
    flag_N = (res >> 31) & 1;
    flag_Z = ((uint32_t)res == 0);
    flag_C = ((uint32_t)a >= (uint32_t)b);
    flag_V = ((((uint32_t)a ^ (uint32_t)b) & ((uint32_t)a ^ (uint32_t)res)) >> 31) & 1;
}

static inline void SET_FLAGS_ADD64(uint64_t a, uint64_t b, uint64_t res) {
    flag_N = (res >> 63) & 1;
    flag_Z = (res == 0);
    flag_C = (res < a);
    flag_V = (((~(a ^ b)) & (a ^ res)) >> 63) & 1;
}

static inline void SET_FLAGS_ADD32(uint32_t a, uint32_t b, uint32_t res) {
    flag_N = (res >> 31) & 1;
    flag_Z = ((uint32_t)res == 0);
    flag_C = ((uint32_t)res < (uint32_t)a);
    flag_V = (((~((uint32_t)a ^ (uint32_t)b)) & ((uint32_t)a ^ (uint32_t)res)) >> 31) & 1;
}

static inline void SET_FLAGS_LOGIC64(uint64_t res) {
    flag_N = (res >> 63) & 1;
    flag_Z = (res == 0);
    flag_C = 0;
    flag_V = 0;
}

static inline void SET_FLAGS_LOGIC32(uint32_t res) {
    flag_N = (res >> 31) & 1;
    flag_Z = ((uint32_t)res == 0);
    flag_C = 0;
    flag_V = 0;
}

static inline void SET_FLAGS_FCMP(double a, double b) {
    if (isnan(a) || isnan(b)) {
        flag_N = 0; flag_Z = 0; flag_C = 1; flag_V = 1;
    } else if (a == b) {
        flag_N = 0; flag_Z = 1; flag_C = 1; flag_V = 0;
    } else if (a < b) {
        flag_N = 1; flag_Z = 0; flag_C = 0; flag_V = 0;
    } else {
        flag_N = 0; flag_Z = 0; flag_C = 1; flag_V = 0;
    }
}

void init_data(void);

// Declarations of functions
void fn_3ec0(void);
void fn_4400(void);
void fn_4434(void);
void fn_4460(void);
void fn_4490(void);
void fn_44cc(void);
void fn_4520(void);
void fn_4540(void);
void fn_4548(void);
void fn_65a8(void);
void fn_6624(void);
void fn_664c(void);
void fn_6660(void);
void fn_66a4(void);
void fn_6700(void);
void fn_6710(void);
void fn_6720(void);
void fn_684c(void);
void fn_6b60(void);
void fn_6bc0(void);
void fn_6c80(void);
void fn_6d10(void);
void fn_6dd0(void);
void fn_6fa0(void);
void fn_7230(void);
void fn_7248(void);
void fn_72cc(void);
void fn_73c4(void);
void fn_744c(void);
void fn_75e0(void);
void fn_77e0(void);
void fn_7870(void);
void fn_7a20(void);
void fn_7a48(void);
void fn_816c(void);
void fn_81e8(void);
void fn_8260(void);
void fn_84c0(void);
void fn_8590(void);
void fn_8600(void);
void fn_86f0(void);
void fn_8bc0(void);
void fn_8d24(void);
void fn_8eb0(void);
void fn_9080(void);
void fn_9170(void);
void fn_9308(void);
void fn_946c(void);
void fn_96a0(void);
void fn_96c0(void);
void fn_9700(void);
void fn_9760(void);
void fn_9870(void);
void fn_98c0(void);
void fn_9900(void);
void fn_990c(void);
void fn_9960(void);
void fn_99c0(void);
void fn_9a24(void);
void fn_9aa0(void);
void fn_9b00(void);
void fn_9b64(void);
void fn_9bd0(void);
void fn_9c48(void);
void fn_9ca0(void);
void fn_9d04(void);
void fn_9d70(void);
void fn_9de8(void);
void fn_9e48(void);
void fn_9ee0(void);
void fn_9f60(void);
void fn_a020(void);
void fn_a060(void);
void fn_a170(void);
void fn_a1f0(void);
void fn_a200(void);
void fn_a220(void);
void fn_a280(void);
void fn_a2e0(void);
void fn_a420(void);
void fn_a510(void);
void fn_a544(void);
void fn_a604(void);
void fn_a684(void);
void fn_a860(void);
void fn_ab40(void);
void fn_acb0(void);
void fn_ade8(void);
void fn_ae40(void);
void fn_b04c(void);
void fn_b4cc(void);
void fn_b5e8(void);
void fn_b8e0(void);
void fn_b8ec(void);
void fn_b900(void);
void fn_b940(void);
void fn_b988(void);
void fn_ba88(void);
void fn_bd08(void);
void fn_bda0(void);
void fn_bdf0(void);
void fn_beac(void);
void fn_bf60(void);
void fn_bfe8(void);
void fn_c0ac(void);
void fn_c140(void);
void fn_c380(void);
void fn_c4e0(void);
void fn_c4f0(void);
void fn_c660(void);
void fn_c6a0(void);
void fn_c760(void);
void fn_c840(void);
void fn_c920(void);
void fn_c9c0(void);
void fn_cbc0(void);
void fn_cf6c(void);
void fn_d004(void);
void fn_d0f0(void);
void fn_d260(void);
void fn_d2c8(void);
void fn_d540(void);
void fn_d86c(void);
void fn_d940(void);
void fn_d9cc(void);
void fn_da60(void);
void fn_dc50(void);
void fn_dd60(void);
void fn_de60(void);
void fn_e208(void);
void fn_e8e0(void);
void fn_e8e8(void);
void fn_ea30(void);
void fn_ed40(void);
void fn_ee30(void);
void fn_ef70(void);
void fn_f000(void);
void fn_f044(void);
void fn_f144(void);
void fn_f2a0(void);
void fn_f2c0(void);
void fn_f380(void);
void fn_f3ec(void);
void fn_f460(void);
void fn_f520(void);
void fn_f5c0(void);
void fn_f748(void);
void fn_f760(void);
void fn_f8c8(void);
void fn_faa8(void);
void fn_fc88(void);
void fn_fde0(void);
void fn_fed0(void);
void fn_ffe8(void);
void fn_10120(void);
void fn_102d0(void);
void fn_10368(void);
void fn_10400(void);
void fn_10a20(void);
void fn_10ca0(void);
void fn_10eec(void);
void fn_10fe0(void);
void fn_112a0(void);
void fn_11404(void);
void fn_11450(void);
void fn_12388(void);
void fn_12460(void);
void fn_12680(void);
void fn_12760(void);
void fn_12840(void);
void fn_12aec(void);
void fn_12c44(void);
void fn_12ca0(void);
void fn_12da0(void);
void fn_13630(void);
void fn_136a4(void);
void fn_1372c(void);
void fn_137e8(void);
void fn_138ac(void);
void fn_13990(void);
void fn_13b30(void);
void fn_14010(void);
void fn_140c4(void);
void fn_140e4(void);
void fn_14130(void);
void fn_14284(void);
void fn_143a0(void);
void fn_1466c(void);
void fn_14804(void);
void fn_14900(void);
void fn_14a40(void);
void fn_150e0(void);
void fn_150f0(void);
void fn_15240(void);
void fn_152c0(void);
void fn_155e0(void);
void fn_15b24(void);
void fn_15d28(void);
void fn_15de0(void);
void fn_160a0(void);

// PLT wrappers
void fn_plt_memcpy(void);
void fn_plt_isalpha(void);
void fn_plt_atan2(void);
void fn_plt_strlen(void);
void fn_plt_fputs(void);
void fn_plt_exit(void);
void fn_plt__setjmp(void);
void fn_plt___libc_start_main(void);
void fn_plt_mbtowc(void);
void fn_plt_strtod(void);
void fn_plt___cxa_finalize(void);
void fn_plt_sprintf(void);
void fn_plt_putc(void);
void fn_plt_fputc(void);
void fn_plt_qsort(void);
void fn_plt_pow(void);
void fn_plt___ctype_tolower_loc(void);
void fn_plt_snprintf(void);
void fn_plt_stpcpy(void);
void fn_plt_fileno(void);
void fn_plt_sqrt(void);
void fn_plt_fclose(void);
void fn_plt_fopen(void);
void fn_plt_isspace(void);
void fn_plt_time(void);
void fn_plt_malloc(void);
void fn_plt_islower(void);
void fn_plt_isxdigit(void);
void fn_plt_popen(void);
void fn_plt_sigemptyset(void);
void fn_plt_strncmp(void);
void fn_plt_isdigit(void);
void fn_plt_memset(void);
void fn_plt_log(void);
void fn_plt_random(void);
void fn_plt_calloc(void);
void fn_plt_isupper(void);
void fn_plt_realloc(void);
void fn_plt_getc(void);
void fn_plt_sin(void);
void fn_plt_system(void);
void fn_plt_strdup(void);
void fn_plt_sigaction(void);
void fn_plt___gmon_start__(void);
void fn_plt_abort(void);
void fn_plt_iscntrl(void);
void fn_plt_ispunct(void);
void fn_plt_strcmp(void);
void fn_plt___ctype_b_loc(void);
void fn_plt_strtol(void);
void fn_plt_wctomb(void);
void fn_plt_free(void);
void fn_plt_ungetc(void);
void fn_plt___ctype_get_mb_cur_max(void);
void fn_plt_strncasecmp(void);
void fn_plt_freopen(void);
void fn_plt_modf(void);
void fn_plt_strchr(void);
void fn_plt_fwrite(void);
void fn_plt_fcntl(void);
void fn_plt_fflush(void);
void fn_plt_strcpy(void);
void fn_plt_isgraph(void);
void fn_plt_srandom(void);
void fn_plt_longjmp(void);
void fn_plt_strncpy(void);
void fn_plt_isalnum(void);
void fn_plt_pclose(void);
void fn_plt_vfprintf(void);
void fn_plt_printf(void);
void fn_plt___assert_fail(void);
void fn_plt___errno_location(void);
void fn_plt_getenv(void);
void fn_plt_cos(void);
void fn_plt_fprintf(void);
void fn_plt_exp(void);
void fn_plt_isprint(void);
void fn_plt_setlocale(void);
void fn_plt_ferror(void);
#endif
