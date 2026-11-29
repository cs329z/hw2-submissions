#include "awk_types.h"

uint64_t X[32];
double D[32];
uint64_t SP;
int flag_N, flag_Z, flag_C, flag_V;
uint64_t tmp_a, tmp_b, tmp_res;
jmp_buf awk_env;

static char stack_mem[8 * 1024 * 1024];

int main(int argc, char **argv) {
    init_data();
    SP = ((uint64_t)&stack_mem[sizeof(stack_mem) - 4096]) & ~15ULL;
    X[0] = (uint64_t)argc;
    X[1] = (uint64_t)argv;
    fn_3ec0();
    return (int)X[0];
}

// PLT function wrappers
void fn_plt_malloc(void) { X[0] = (uint64_t)malloc((size_t)X[0]); }
void fn_plt_calloc(void) { X[0] = (uint64_t)calloc((size_t)X[0], (size_t)X[1]); }
void fn_plt_realloc(void) { X[0] = (uint64_t)realloc((void*)X[0], (size_t)X[1]); }
void fn_plt_free(void) { free((void*)X[0]); }
void fn_plt_strlen(void) { X[0] = (uint64_t)strlen((const char*)X[0]); }
void fn_plt_strcmp(void) { X[0] = (uint64_t)(int64_t)strcmp((const char*)X[0], (const char*)X[1]); }
void fn_plt_strncmp(void) { X[0] = (uint64_t)(int64_t)strncmp((const char*)X[0], (const char*)X[1], (size_t)X[2]); }
void fn_plt_strncasecmp(void) { X[0] = (uint64_t)(int64_t)strncasecmp((const char*)X[0], (const char*)X[1], (size_t)X[2]); }
void fn_plt_strcpy(void) { X[0] = (uint64_t)strcpy((char*)X[0], (const char*)X[1]); }
void fn_plt_strncpy(void) { X[0] = (uint64_t)strncpy((char*)X[0], (const char*)X[1], (size_t)X[2]); }
void fn_plt_stpcpy(void) { X[0] = (uint64_t)stpcpy((char*)X[0], (const char*)X[1]); }
void fn_plt_strchr(void) { X[0] = (uint64_t)strchr((const char*)X[0], (int)X[1]); }
void fn_plt_strdup(void) { X[0] = (uint64_t)strdup((const char*)X[0]); }
void fn_plt_strtol(void) { X[0] = (uint64_t)strtol((const char*)X[0], (char**)X[1], (int)X[2]); }
void fn_plt_strtod(void) { D[0] = strtod((const char*)X[0], (char**)X[1]); }
void fn_plt_memset(void) { X[0] = (uint64_t)memset((void*)X[0], (int)X[1], (size_t)X[2]); }
void fn_plt_memcpy(void) { X[0] = (uint64_t)memcpy((void*)X[0], (const void*)X[1], (size_t)X[2]); }
void fn_plt_fopen(void) { X[0] = (uint64_t)fopen((const char*)X[0], (const char*)X[1]); }
void fn_plt_fclose(void) { X[0] = (uint64_t)(int64_t)fclose((FILE*)X[0]); }
void fn_plt_freopen(void) { X[0] = (uint64_t)freopen((const char*)X[0], (const char*)X[1], (FILE*)X[2]); }
void fn_plt_popen(void) { X[0] = (uint64_t)popen((const char*)X[0], (const char*)X[1]); }
void fn_plt_pclose(void) { X[0] = (uint64_t)(int64_t)pclose((FILE*)X[0]); }
void fn_plt_fflush(void) { X[0] = (uint64_t)(int64_t)fflush((FILE*)X[0]); }
void fn_plt_getc(void) { X[0] = (uint64_t)(int64_t)getc((FILE*)X[0]); }
void fn_plt_ungetc(void) { X[0] = (uint64_t)(int64_t)ungetc((int)X[0], (FILE*)X[1]); }
void fn_plt_putc(void) { X[0] = (uint64_t)(int64_t)putc((int)X[0], (FILE*)X[1]); }
void fn_plt_fputc(void) { X[0] = (uint64_t)(int64_t)fputc((int)X[0], (FILE*)X[1]); }
void fn_plt_fputs(void) { X[0] = (uint64_t)(int64_t)fputs((const char*)X[0], (FILE*)X[1]); }
void fn_plt_fwrite(void) { X[0] = (uint64_t)fwrite((const void*)X[0], (size_t)X[1], (size_t)X[2], (FILE*)X[3]); }
void fn_plt_ferror(void) { X[0] = (uint64_t)(int64_t)ferror((FILE*)X[0]); }
void fn_plt_fileno(void) { X[0] = (uint64_t)(int64_t)fileno((FILE*)X[0]); }
void fn_plt_fcntl(void) { X[0] = (uint64_t)(int64_t)fcntl((int)X[0], (int)X[1], X[2]); }
void fn_plt_system(void) { X[0] = (uint64_t)(int64_t)system((const char*)X[0]); }
void fn_plt_getenv(void) { X[0] = (uint64_t)getenv((const char*)X[0]); }
void fn_plt_time(void) { X[0] = (uint64_t)time((time_t*)X[0]); }
void fn_plt_random(void) { X[0] = (uint64_t)random(); }
void fn_plt_srandom(void) { srandom((unsigned int)X[0]); }
void fn_plt_setlocale(void) { X[0] = (uint64_t)setlocale((int)X[0], (const char*)X[1]); }
void fn_plt___ctype_get_mb_cur_max(void) { X[0] = (uint64_t)__ctype_get_mb_cur_max(); }
void fn_plt___ctype_b_loc(void) { X[0] = (uint64_t)__ctype_b_loc(); }
void fn_plt___ctype_tolower_loc(void) { X[0] = (uint64_t)__ctype_tolower_loc(); }
void fn_plt___errno_location(void) { X[0] = (uint64_t)__errno_location(); }
void fn_plt_mbtowc(void) { X[0] = (uint64_t)(int64_t)mbtowc((wchar_t*)X[0], (const char*)X[1], (size_t)X[2]); }
void fn_plt_wctomb(void) { X[0] = (uint64_t)(int64_t)wctomb((char*)X[0], (wchar_t)X[1]); }
void fn_plt_sqrt(void) { D[0] = sqrt(D[0]); }
void fn_plt_sin(void) { D[0] = sin(D[0]); }
void fn_plt_cos(void) { D[0] = cos(D[0]); }
void fn_plt_exp(void) { D[0] = exp(D[0]); }
void fn_plt_log(void) { D[0] = log(D[0]); }
void fn_plt_atan2(void) { D[0] = atan2(D[0], D[1]); }
void fn_plt_pow(void) { D[0] = pow(D[0], D[1]); }
void fn_plt_modf(void) { D[0] = modf(D[0], (double*)X[0]); }
void fn_plt_exit(void) { exit((int)X[0]); }
void fn_plt_abort(void) { abort(); }
void fn_plt_sigemptyset(void) { X[0] = (uint64_t)sigemptyset((sigset_t*)X[0]); }
void fn_plt_sigaction(void) { X[0] = (uint64_t)sigaction((int)X[0], (const struct sigaction*)X[1], (struct sigaction*)X[2]); }
void fn_plt___assert_fail(void) { __assert_fail((const char*)X[0], (const char*)X[1], (unsigned int)X[2], (const char*)X[3]); }
void fn_plt_qsort(void) { qsort((void*)X[0], (size_t)X[1], (size_t)X[2], (int(*)(const void*,const void*))X[3]); }
void fn_plt_sprintf(void) { X[0] = (uint64_t)sprintf((char*)X[0], (const char*)X[1], X[2], X[3], X[4], X[5]); }
void fn_plt_printf(void) { X[0] = (uint64_t)printf((const char*)X[0], X[1], X[2], X[3], X[4], X[5]); }
void fn_plt_fprintf(void) { X[0] = (uint64_t)fprintf((FILE*)X[0], (const char*)X[1], X[2], X[3], X[4], X[5]); }
void fn_plt_snprintf(void) {
    const char *fmt = (const char*)X[2];
    if (strchr(fmt, 'f') || strchr(fmt, 'g') || strchr(fmt, 'e') || strchr(fmt, 'E') || strchr(fmt, 'G')) {
        X[0] = (uint64_t)snprintf((char*)X[0], (size_t)X[1], fmt, D[0]);
    } else {
        X[0] = (uint64_t)snprintf((char*)X[0], (size_t)X[1], fmt, X[3], X[4], X[5], X[6]);
    }
}
void fn_plt_vfprintf(void) {
    X[0] = (uint64_t)vfprintf((FILE*)X[0], (const char*)X[1], *(va_list*)X[2]);
}
void fn_plt_isalpha(void) { X[0] = (uint64_t)isalpha((int)X[0]); }
void fn_plt_isupper(void) { X[0] = (uint64_t)isupper((int)X[0]); }
void fn_plt_islower(void) { X[0] = (uint64_t)islower((int)X[0]); }
void fn_plt_isdigit(void) { X[0] = (uint64_t)isdigit((int)X[0]); }
void fn_plt_isxdigit(void) { X[0] = (uint64_t)isxdigit((int)X[0]); }
void fn_plt_isspace(void) { X[0] = (uint64_t)isspace((int)X[0]); }
void fn_plt_isprint(void) { X[0] = (uint64_t)isprint((int)X[0]); }
void fn_plt_isgraph(void) { X[0] = (uint64_t)isgraph((int)X[0]); }
void fn_plt_iscntrl(void) { X[0] = (uint64_t)iscntrl((int)X[0]); }
void fn_plt_ispunct(void) { X[0] = (uint64_t)ispunct((int)X[0]); }
void fn_plt_isalnum(void) { X[0] = (uint64_t)isalnum((int)X[0]); }
void fn_plt__setjmp(void) { X[0] = (uint64_t)setjmp(awk_env); }
void fn_plt_longjmp(void) { longjmp(awk_env, (int)X[1]); }
void fn_plt___cxa_finalize(void) {}
void fn_plt___libc_start_main(void) {}
void fn_plt___gmon_start__(void) {}
