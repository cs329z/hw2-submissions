#include "awk_types.h"

// Jump table helpers
// Jump table at 0x47f8
// Jump table at 0x6e10
// Jump table at 0x7ae0
// Jump table at 0x13ba8
// Jump table at 0x157c8
// Jump table at 0x1616c

/* Function main at 0x3ec0 */
void fn_3ec0(void) {
    SP += -272;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[2] = (uint64_t)(0x17000);
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    X[23] = (uint64_t)(0x40000);
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    X[26] = (uint64_t)(0x40000);
    *(uint64_t*)((SP + 80)) = X[27];
    *(uint64_t*)(((SP + 80)) + 8) = X[28];
    *(uint64_t*)((SP + 96)) = X[1];
    X[1] = (uint64_t)(X[2] + 4088);
    *(uint32_t*)((SP + 108)) = (uint32_t)X[0];
    X[0] = (uint32_t)(0);
    fn_plt_setlocale();
    X[1] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[1] + 568);
    X[0] = (uint32_t)(1);
    fn_plt_setlocale();
    fn_plt___ctype_get_mb_cur_max();
    X[20] = *(uint32_t*)((SP + 108));
    X[22] = *(uint64_t*)((SP + 96));
    *(uint64_t*)((X[26] + 672)) = X[0];
    X[2] = *(uint64_t*)(X[22]);
    *(uint64_t*)((X[23] + 3296)) = X[2];
    SET_FLAGS_SUB32(((uint32_t)X[20]), 1, ((uint32_t)X[20]) - (1));
    if (COND_eq()) goto loc_43cc;
    X[1] = (uint64_t)(0x9000);
    X[1] = (uint64_t)(X[1] + 1728);
    X[2] = (uint32_t)(4);
    X[19] = (uint64_t)(SP + 120);
    X[0] = (uint64_t)(SP + 128);
    *(uint64_t*)((SP + 120)) = X[1];
    *(uint32_t*)((SP + 256)) = (uint32_t)X[2];
    fn_plt_sigemptyset();
    X[1] = (uint64_t)(X[19]);
    X[2] = (uint64_t)(0);
    X[24] = (uint64_t)(X[26] + 672);
    X[0] = (uint32_t)(8);
    fn_plt_sigaction();
    X[25] = (uint64_t)(0);
    D[31] = 1.0;
    X[0] = (uint32_t)(1);
    memcpy((void*)((X[24] + 8)), &D[31], 8);
    fn_plt_srandom();
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3616));
    X[0] = (uint32_t)(1);
    *(uint64_t*)(X[1]) = 0ULL;
    fn_a280();
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3672));
    *(uint64_t*)(X[1]) = X[0];
    SET_FLAGS_SUB32(((uint32_t)X[20]), 1, ((uint32_t)X[20]) - (1));
    if (COND_le()) goto loc_43a0;
    X[24] = (uint64_t)(0x17000);
    X[27] = (uint64_t)(0x17000);
    X[24] = (uint64_t)(X[24] + 656);
    X[27] = (uint64_t)(X[27] + 672);
    X[28] = (uint64_t)(0x17000);
    goto loc_4020;
loc_3fb4:
    SET_FLAGS_SUB32(((uint32_t)X[21]), 102, ((uint32_t)X[21]) - (102));
    if (COND_eq()) goto loc_410c;
    if (COND_hi()) goto loc_40cc;
    SET_FLAGS_SUB32(((uint32_t)X[21]), 70, ((uint32_t)X[21]) - (70));
    if (COND_eq()) goto loc_4188;
    SET_FLAGS_SUB32(((uint32_t)X[21]), 100, ((uint32_t)X[21]) - (100));
    if (COND_ne()) goto loc_4174;
    X[2] = (uint32_t)(10);
    X[1] = (uint64_t)(0);
    X[0] = (uint64_t)(X[19] + 2);
    fn_plt_strtol();
    X[1] = (uint64_t)(0x40000);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    X[2] = (uint32_t)(COND_ne() ? ((uint32_t)X[0]) : (0U + 1));
    X[3] = (uint64_t)(X[23] + 3296);
    X[1] = *(uint64_t*)((X[1] + 696));
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 688);
    *(uint32_t*)((X[3] + 40)) = (uint32_t)X[2];
    fn_plt_printf();
loc_4004:
    X[20] = *(uint32_t*)((SP + 108));
    X[22] = (uint64_t)(X[22] + 8);
    *(uint64_t*)((SP + 96)) = X[22];
    X[20] = (uint32_t)(((uint32_t)X[20]) - 1);
    *(uint32_t*)((SP + 108)) = (uint32_t)X[20];
    SET_FLAGS_SUB32(((uint32_t)X[20]), 1, ((uint32_t)X[20]) - (1));
    if (COND_le()) goto loc_40ac;
loc_4020:
    X[19] = *(uint64_t*)((X[22] + 8));
    X[0] = *(uint8_t*)(X[19]);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 45, ((uint32_t)X[0]) - (45));
    if (COND_ne()) goto loc_41e4;
    X[21] = *(uint8_t*)((X[19] + 1));
    if (((uint32_t)X[21]) == 0) goto loc_41e4;
    X[1] = (uint64_t)(X[24]);
    X[0] = (uint64_t)(X[19]);
    fn_plt_strcmp();
    if (((uint32_t)X[0]) == 0) goto loc_42f0;
    X[1] = (uint64_t)(X[27]);
    X[0] = (uint64_t)(X[19]);
    fn_plt_strcmp();
    if (((uint32_t)X[0]) == 0) goto loc_42f0;
    SET_FLAGS_SUB32(((uint32_t)X[21]), 45, ((uint32_t)X[21]) - (45));
    if (COND_ne()) goto loc_4068;
    X[0] = *(uint8_t*)((X[19] + 2));
    if (((uint32_t)X[0]) == 0) goto loc_41d4;
loc_4068:
    X[1] = (uint64_t)(X[28] + 696);
    X[0] = (uint64_t)(X[19]);
    fn_plt_strcmp();
    if (((uint32_t)X[0]) != 0) goto loc_3fb4;
    X[0] = (uint64_t)(X[23] + 3296);
    X[1] = (uint32_t)(1);
    *(uint8_t*)((X[0] + 8)) = (uint8_t)X[1];
    if (X[25] == 0) goto loc_4094;
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 704);
    fn_d86c();
loc_4094:
    X[20] = (uint32_t)(((uint32_t)X[20]) - 1);
    X[22] = (uint64_t)(X[22] + 8);
    *(uint64_t*)((SP + 96)) = X[22];
    *(uint32_t*)((SP + 108)) = (uint32_t)X[20];
    SET_FLAGS_SUB32(((uint32_t)X[20]), 1, ((uint32_t)X[20]) - (1));
    if (COND_gt()) goto loc_4020;
loc_40ac:
    X[0] = (uint64_t)(X[23] + 3296);
    X[0] = *(uint64_t*)((X[0] + 16));
    if (X[0] != 0) goto loc_4224;
loc_40b8:
    X[23] = (uint64_t)(X[23] + 3296);
    X[0] = *(uint32_t*)((X[23] + 40));
    if (((uint32_t)X[0]) == 0) goto loc_43b0;
    X[0] = (uint32_t)(0);
    fn_plt_exit();
loc_40cc:
    SET_FLAGS_SUB32(((uint32_t)X[21]), 115, ((uint32_t)X[21]) - (115));
    if (COND_eq()) goto loc_4150;
    SET_FLAGS_SUB32(((uint32_t)X[21]), 118, ((uint32_t)X[21]) - (118));
    if (COND_ne()) goto loc_4174;
    X[1] = (uint64_t)(SP + 96);
    X[2] = (uint64_t)(0x17000);
    X[2] = (uint64_t)(X[2] + 848);
    X[0] = (uint64_t)(SP + 108);
    fn_9700();
    X[19] = (uint64_t)(X[0]);
    fn_d9cc();
    if (((uint32_t)X[0]) == 0) goto loc_43bc;
    X[0] = (uint64_t)(X[19]);
    fn_dc50();
    X[22] = *(uint64_t*)((SP + 96));
    goto loc_4004;
loc_410c:
    X[21] = (uint64_t)(X[23] + 3296);
    X[1] = (uint64_t)(SP + 96);
    X[0] = (uint64_t)(SP + 108);
    X[2] = (uint64_t)(0x17000);
    X[2] = (uint64_t)(X[2] + 760);
    fn_9700();
    X[19] = *(uint64_t*)((X[21] + 16));
    X[1] = *(uint64_t*)(((X[21] + 16)) + 8);
    X[20] = (uint64_t)(X[0]);
    SET_FLAGS_SUB64(X[19], X[1], X[19] - (X[1]));
    if (COND_cs()) goto loc_4320;
loc_4134:
    X[1] = (uint64_t)(X[23] + 3296);
    X[2] = (uint64_t)(X[19] + 1);
    X[22] = *(uint64_t*)((SP + 96));
    X[0] = *(uint64_t*)((X[1] + 32));
    *(uint64_t*)((X[1] + 16)) = X[2];
    *(uint64_t*)((X[0] + (X[19] << 3))) = X[20];
    goto loc_4004;
loc_4150:
    X[1] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[19]);
    X[1] = (uint64_t)(X[1] + 752);
    fn_plt_strcmp();
    if (((uint32_t)X[0]) != 0) goto loc_4004;
    X[0] = (uint64_t)(X[23] + 3296);
    X[1] = (uint32_t)(1);
    *(uint8_t*)((X[0] + 9)) = (uint8_t)X[1];
    goto loc_4004;
loc_4174:
    X[1] = (uint64_t)(X[19]);
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 904);
    fn_d86c();
    goto loc_4004;
loc_4188:
    X[1] = (uint64_t)(SP + 96);
    X[0] = (uint64_t)(SP + 108);
    X[2] = (uint64_t)(0x17000);
    X[2] = (uint64_t)(X[2] + 824);
    fn_9700();
    X[25] = (uint64_t)(X[0]);
    X[0] = *(uint8_t*)(X[0]);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 116, ((uint32_t)X[0]) - (116));
    if (COND_eq()) goto loc_430c;
loc_41ac:
    X[0] = (uint64_t)(X[23] + 3296);
    X[0] = *(uint8_t*)((X[0] + 8));
    if (((((uint32_t)X[0]) >> 0) & 1) != 0) goto loc_41c0;
    X[22] = *(uint64_t*)((SP + 96));
    goto loc_4004;
loc_41c0:
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 704);
    fn_d86c();
    X[22] = *(uint64_t*)((SP + 96));
    goto loc_4004;
loc_41d4:
    X[20] = (uint32_t)(((uint32_t)X[20]) - 1);
    X[1] = (uint64_t)(X[22] + 8);
    *(uint64_t*)((SP + 96)) = X[1];
    *(uint32_t*)((SP + 108)) = (uint32_t)X[20];
loc_41e4:
    X[0] = (uint64_t)(X[23] + 3296);
    X[1] = *(uint64_t*)((X[0] + 16));
    if (X[1] != 0) goto loc_4224;
    X[20] = *(uint32_t*)((SP + 108));
    SET_FLAGS_SUB32(((uint32_t)X[20]), 1, ((uint32_t)X[20]) - (1));
    if (COND_le()) goto loc_40b8;
    X[0] = *(uint32_t*)((X[0] + 40));
    X[19] = *(uint64_t*)((SP + 96));
    if (((uint32_t)X[0]) != 0) goto loc_4350;
loc_4208:
    X[0] = (uint64_t)(X[19]);
    X[1] = (uint64_t)(X[23] + 3296);
    X[20] = (uint32_t)(((uint32_t)X[20]) - 1);
    *(uint32_t*)((SP + 108)) = (uint32_t)X[20];
    X[0] += 8;
    X[2] = *(uint64_t*)(X[0]);
    *(uint64_t*)((X[1] + 48)) = X[2];
    *(uint64_t*)((SP + 96)) = X[0];
loc_4224:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3696));
    X[0] = *(uint32_t*)(X[0]);
    fn_c840();
    fn_a860();
    X[20] = *(uint32_t*)((SP + 108));
    X[1] = (uint64_t)(X[23] + 3296);
    X[0] = (uint64_t)(X[26] + 672);
    X[19] = *(uint64_t*)((SP + 96));
    X[3] = (uint32_t)(1);
    X[1] = *(uint32_t*)((X[1] + 40));
    X[2] = *(uint64_t*)((X[23] + 3296));
    *(uint64_t*)(X[19]) = X[2];
    *(uint32_t*)((X[0] + 16)) = (uint32_t)X[3];
    if (((uint32_t)X[1]) != 0) goto loc_438c;
loc_4260:
    X[0] = (uint32_t)(((uint32_t)X[20]));
    X[1] = (uint64_t)(X[19]);
    fn_ab40();
    X[0] = (uint64_t)(X[23] + 3296);
    X[0] = *(uint8_t*)((X[0] + 9));
    if (((((uint32_t)X[0]) >> 0) & 1) == 0) goto loc_4378;
loc_4278:
    fn_4548();
    if (X[25] == 0) goto loc_429c;
    X[2] = (uint64_t)(0x3f000);
    X[2] = *(uint64_t*)((X[2] + 3768));
    X[0] = (uint64_t)(X[25]);
    X[1] = (uint32_t)(0);
    X[19] = *(uint64_t*)(X[2]);
    fn_ba88();
    *(uint64_t*)(X[19]) = X[0];
loc_429c:
    X[23] = (uint64_t)(X[23] + 3296);
    X[19] = (uint64_t)(0x3f000);
    X[19] = *(uint64_t*)((X[19] + 3584));
    X[0] = *(uint32_t*)((X[23] + 40));
    if (((uint32_t)X[0]) != 0) goto loc_4364;
loc_42b0:
    X[0] = *(uint32_t*)(X[19]);
    if (((uint32_t)X[0]) != 0) goto loc_4348;
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3920));
    X[26] = (uint64_t)(X[26] + 672);
    X[0] = *(uint64_t*)(X[0]);
    *(uint64_t*)((X[26] + 16)) = 0ULL;
    fn_14804();
loc_42d0:
    X[0] = *(uint32_t*)(X[19]);
loc_42d4:
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    X[27] = *(uint64_t*)((SP + 80));
    X[28] = *(uint64_t*)(((SP + 80)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 272;
    return;
loc_42f0:
    X[1] = (uint64_t)(0x40000);
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 688);
    X[1] = *(uint64_t*)((X[1] + 696));
    fn_plt_printf();
    X[0] = (uint32_t)(0);
    goto loc_42d4;
loc_430c:
    X[0] = *(uint8_t*)((X[25] + 1));
    if (((uint32_t)X[0]) != 0) goto loc_41ac;
    X[25] = (uint64_t)(0x17000);
    X[25] = (uint64_t)(X[25] + 560);
    goto loc_41ac;
loc_4320:
    X[0] = *(uint64_t*)((X[21] + 32));
    X[1] = (uint64_t)(X[1] + 20);
    *(uint64_t*)((X[21] + 24)) = X[1];
    X[1] = (uint64_t)(X[1] << 3);
    fn_plt_realloc();
    *(uint64_t*)((X[21] + 32)) = X[0];
    if (X[0] != 0) goto loc_4134;
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 784);
    fn_c6a0();
loc_4348:
    fn_c0ac();
    goto loc_42d0;
loc_4350:
    X[1] = *(uint64_t*)((X[19] + 8));
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 960);
    fn_plt_printf();
    goto loc_4208;
loc_4364:
    X[1] = *(uint32_t*)(X[19]);
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 1000);
    fn_plt_printf();
    goto loc_42b0;
loc_4378:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3904));
    X[0] = *(uint64_t*)(X[0]);
    fn_acb0();
    goto loc_4278;
loc_438c:
    X[1] = (uint32_t)(((uint32_t)X[20]));
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 976);
    fn_plt_printf();
    goto loc_4260;
loc_43a0:
    X[21] = (uint64_t)(X[23] + 3296);
    X[0] = *(uint64_t*)((X[21] + 16));
    if (X[0] == 0) goto loc_40b8;
    goto loc_4224;
loc_43b0:
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 936);
    fn_c6a0();
loc_43bc:
    X[0] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[19]);
    X[0] = (uint64_t)(X[0] + 872);
    fn_c6a0();
loc_43cc:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3600));
    X[1] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[1] + 576);
    X[0] = *(uint64_t*)(X[0]);
    fn_plt_fprintf();
    X[0] = (uint32_t)(((uint32_t)X[20]));
    fn_plt_exit();
    /* nop */
    /* nop */
    /* nop */
    /* nop */
    /* nop */
}

/* Function _start at 0x4400 */
void fn_4400(void) {
    /* nop */
    X[29] = (uint64_t)(0);
    X[30] = (uint64_t)(0);
    X[5] = (uint64_t)(X[0]);
    X[1] = *(uint64_t*)(SP);
    X[2] = (uint64_t)(SP + 8);
    X[6] = (uint64_t)(SP);
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3864));
    X[3] = (uint64_t)(0);
    X[4] = (uint64_t)(0);
    fn_plt___libc_start_main();
    fn_plt_abort();
}

/* Function call_weak_fn at 0x4434 */
void fn_4434(void) {
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3752));
    if (X[0] == 0) goto loc_4444;
    fn_plt___gmon_start__(); return;
loc_4444:
    return;
    /* nop */
    /* nop */
    /* nop */
    /* nop */
    /* nop */
    /* nop */
}

/* Function deregister_tm_clones at 0x4460 */
void fn_4460(void) {
    X[0] = (uint64_t)(0x40000);
    X[0] = (uint64_t)(X[0] + 2048);
    X[1] = (uint64_t)(0x40000);
    X[1] = (uint64_t)(X[1] + 2048);
    SET_FLAGS_SUB64(X[1], X[0], X[1] - (X[0]));
    if (COND_eq()) goto loc_448c;
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3528));
    if (X[1] == 0) goto loc_448c;
    X[16] = (uint64_t)(X[1]);
    return;
loc_448c:
    return;
}

/* Function register_tm_clones at 0x4490 */
void fn_4490(void) {
    X[0] = (uint64_t)(0x40000);
    X[0] = (uint64_t)(X[0] + 2048);
    X[1] = (uint64_t)(0x40000);
    X[1] = (uint64_t)(X[1] + 2048);
    X[1] = (uint64_t)(X[1] - X[0]);
    X[2] = (uint64_t)(X[1] >> 63);
    X[1] = (uint64_t)(X[2] + (((int64_t)X[1]) >> 3));
    X[1] = (uint64_t)(((int64_t)X[1]) >> 1);
    if (X[1] == 0) goto loc_44c8;
    X[2] = (uint64_t)(0x3f000);
    X[2] = *(uint64_t*)((X[2] + 3976));
    if (X[2] == 0) goto loc_44c8;
    X[16] = (uint64_t)(X[2]);
    return;
loc_44c8:
    return;
}

/* Function __do_global_dtors_aux at 0x44cc */
void fn_44cc(void) {
    /* nop */
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    X[19] = (uint64_t)(0x40000);
    X[0] = *(uint8_t*)((X[19] + 2048));
    if (((((uint32_t)X[0]) >> 0) & 1) != 0) goto loc_450c;
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3568));
    if (X[0] == 0) goto loc_4500;
    X[0] = (uint64_t)(0x40000);
    X[0] = *(uint64_t*)((X[0] + 648));
    fn_plt___cxa_finalize();
loc_4500:
    fn_4460();
    X[0] = (uint32_t)(1);
    *(uint8_t*)((X[19] + 2048)) = (uint8_t)X[0];
loc_450c:
    X[19] = *(uint64_t*)((SP + 16));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    /* nop */
    return;
    /* nop */
}

/* Function frame_dummy at 0x4520 */
void fn_4520(void) {
    /* nop */
    fn_4490(); return;
    /* nop */
    /* nop */
    /* nop */
    /* nop */
    /* nop */
    /* nop */
}

/* Function yywrap at 0x4540 */
void fn_4540(void) {
    X[0] = (uint32_t)(1);
    return;
}

/* Function yyparse at 0x4548 */
void fn_4548(void) {
    SP = (SP - 2160);
    X[0] = (uint64_t)(0x19000);
    X[1] = (uint64_t)(SP + 160);
    X[6] = (uint64_t)(SP + 560);
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    X[23] = (uint64_t)(X[0] + 608);
    X[0] = (uint64_t)(X[23] + 1504);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[21] = (uint64_t)(0x40000);
    X[24] = (uint64_t)(400);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint64_t)(0x19000);
    X[20] = (uint64_t)(X[20] + 2720);
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    X[26] = (uint64_t)(X[1]);
    X[19] = (uint32_t)(0);
    *(uint64_t*)((SP + 80)) = X[27];
    *(uint64_t*)(((SP + 80)) + 8) = X[28];
    X[27] = (uint64_t)(X[6]);
    X[28] = (uint64_t)(X[1]);
    *(uint64_t*)((SP + 120)) = X[0];
    X[0] = (uint32_t)(4294967294);
    *(uint32_t*)((X[21] + 2056)) = (uint32_t)X[0];
    X[0] = (uint64_t)(200);
    *(uint64_t*)((SP + 96)) = X[0];
    *(uint64_t*)(((SP + 96)) + 8) = X[1];
    *(uint64_t*)((SP + 112)) = 0ULL;
loc_45b4:
    X[0] = (uint64_t)(X[24] - 2);
    *(uint16_t*)(X[28]) = (uint16_t)X[19];
    X[0] = (uint64_t)(X[26] + X[0]);
    SET_FLAGS_SUB64(X[28], X[0], X[28] - (X[0]));
    if (COND_cc()) goto loc_4674;
    X[1] = *(uint64_t*)((SP + 96));
    X[28] = (uint64_t)(X[28] - X[26]);
    X[0] = (uint64_t)(10000);
    X[22] = (uint64_t)(((int64_t)X[28]) >> 1);
    X[22] = (uint64_t)(X[22] + 1);
    SET_FLAGS_SUB64(X[1], X[0], X[1] - (X[0]));
    if (COND_eq()) goto loc_5ff4;
    SET_FLAGS_SUB64(X[24], X[0], X[24] - (X[0]));
    X[24] = (uint64_t)(COND_le() ? X[24] : X[0]);
    *(uint64_t*)((SP + 96)) = X[24];
    X[0] = (uint64_t)(X[24] + (X[24] << 2));
    X[0] = (uint64_t)(X[0] << 1);
    X[0] = (uint64_t)(X[0] + 7);
    fn_plt_malloc();
    X[25] = (uint64_t)(X[0]);
    if (X[0] == 0) goto loc_5ff4;
    X[2] = (uint64_t)(X[28] + 2);
    X[1] = (uint64_t)(X[26]);
    X[24] = (uint64_t)(X[24] << 1);
    fn_plt_memcpy();
    tmp_a = X[24]; tmp_b = 7;
    tmp_res = tmp_a + tmp_b;
    X[0] = (uint64_t)(tmp_res);
    SET_FLAGS_ADD64(tmp_a, tmp_b, tmp_res);
    X[2] = (uint64_t)(X[24] + 14);
    X[2] = (uint64_t)(COND_mi() ? X[2] : X[0]);
    X[1] = (uint64_t)(X[27]);
    X[2] = (uint64_t)(X[2] & 18446744073709551608);
    X[22] = (uint64_t)(X[22] << 3);
    X[27] = (uint64_t)(X[25] + X[2]);
    X[2] = (uint64_t)(X[22]);
    X[0] = (uint64_t)(X[27]);
    fn_plt_memcpy();
    X[0] = *(uint64_t*)((SP + 104));
    SET_FLAGS_SUB64(X[26], X[0], X[26] - (X[0]));
    if (COND_eq()) goto loc_4654;
    X[0] = (uint64_t)(X[26]);
    fn_plt_free();
loc_4654:
    X[0] = (uint64_t)(X[24] - 2);
    X[22] = (uint64_t)(X[22] - 8);
    X[28] = (uint64_t)(X[25] + X[28]);
    X[0] = (uint64_t)(X[25] + X[0]);
    X[6] = (uint64_t)(X[27] + X[22]);
    SET_FLAGS_SUB64(X[28], X[0], X[28] - (X[0]));
    if (COND_cs()) goto loc_600c;
    X[26] = (uint64_t)(X[25]);
loc_4674:
    SET_FLAGS_SUB32(((uint32_t)X[19]), 8, ((uint32_t)X[19]) - (8));
    if (COND_eq()) goto loc_5fe8;
    X[22] = (uint32_t)*(int16_t*)((X[23] + (((int64_t)(int32_t)((uint32_t)X[19])) << 1)));
    X[25] = (int64_t)(int32_t)X[19];
    X[19] = (uint32_t)(((uint32_t)X[22]));
    SET_FLAGS_ADD32(((uint32_t)X[22]), 316, ((uint32_t)X[22]) + (316));
    if (COND_eq()) goto loc_46e0;
    X[0] = *(uint32_t*)((X[21] + 2056));
    SET_FLAGS_ADD32(((uint32_t)X[0]), 2, ((uint32_t)X[0]) + (2));
    if (COND_eq()) goto loc_48f8;
loc_469c:
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    if (COND_le()) goto loc_4780;
    SET_FLAGS_SUB32(((uint32_t)X[0]), 256, ((uint32_t)X[0]) - (256));
    if (COND_eq()) goto loc_4948;
    SET_FLAGS_SUB32(((uint32_t)X[0]), 352, ((uint32_t)X[0]) - (352));
    if (COND_hi()) goto loc_48ac;
    X[1] = (uint64_t)(0x19000);
    X[1] = (uint64_t)(X[1] + 608);
    X[1] = (uint64_t)(X[1] + 752);
    X[1] = (uint32_t)*(int8_t*)((X[1] + ((int64_t)(int32_t)((uint32_t)X[0]))));
    X[0] = (uint32_t)(4608);
    X[19] = (uint32_t)(((uint32_t)X[22]) + ((uint32_t)X[1]));
    SET_FLAGS_SUB32(((uint32_t)X[19]), ((uint32_t)X[0]), ((uint32_t)X[19]) - (((uint32_t)X[0])));
    if (COND_ls()) goto loc_4794;
    /* nop */
    /* nop */
    /* nop */
loc_46e0:
    X[0] = (uint64_t)(X[23] + 1120);
    X[19] = *(uint8_t*)((X[0] + X[25]));
    if (((uint32_t)X[19]) != 0) goto loc_47c0;
loc_46ec:
    X[0] = *(uint32_t*)((SP + 112));
    if (((uint32_t)X[0]) == 0) goto loc_490c;
    X[0] = *(uint32_t*)((SP + 112));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 3, ((uint32_t)X[0]) - (3));
    if (COND_ne()) goto loc_4710;
    X[0] = *(uint32_t*)((X[21] + 2056));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    if (COND_gt()) goto loc_48b8;
    if (COND_eq()) goto loc_495c;
loc_4710:
    X[2] = (uint64_t)(0x1b000);
    X[1] = (uint32_t)(4608);
    X[2] = (uint64_t)(X[2] + 3760);
    goto loc_4734;
loc_4720:
    SET_FLAGS_SUB64(X[26], X[28], X[26] - (X[28]));
    if (COND_eq()) goto loc_4870;
    X[28] += -2;
    X[0] = (uint32_t)*(int16_t*)(X[28]);
    X[6] = (uint64_t)(X[6] - 8);
    X[22] = (uint32_t)*(int16_t*)((X[23] + (((int64_t)(int32_t)((uint32_t)X[0])) << 1)));
loc_4734:
    SET_FLAGS_ADD32(((uint32_t)X[22]), 316, ((uint32_t)X[22]) + (316));
    if (COND_eq()) goto loc_4720;
    X[22] = (uint32_t)(((uint32_t)X[22]) + 1);
    SET_FLAGS_SUB32(((uint32_t)X[22]), ((uint32_t)X[1]), ((uint32_t)X[22]) - (((uint32_t)X[1])));
    if (COND_hi()) goto loc_4720;
    X[0] = (uint32_t)*(int16_t*)((X[20] + (((int64_t)(int32_t)((uint32_t)X[22])) << 1)));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_ne()) goto loc_4720;
    X[19] = (uint32_t)*(int16_t*)((X[2] + (((int64_t)(int32_t)((uint32_t)X[22])) << 1)));
    SET_FLAGS_SUB32(((uint32_t)X[19]), 0, ((uint32_t)X[19]) - (0));
    if (COND_le()) goto loc_4720;
    X[0] = (uint64_t)(X[21] + 2056);
    X[1] = (uint32_t)(3);
    *(uint32_t*)((SP + 112)) = (uint32_t)X[1];
    X[6] = (uint64_t)(X[6] + 8);
    X[28] = (uint64_t)(X[28] + 2);
    X[0] = *(uint64_t*)((X[0] + 8));
    *(uint64_t*)(X[6]) = X[0];
    goto loc_45b4;
loc_4780:
    *(uint64_t*)((X[21] + 2056)) = 0ULL;
    X[1] = (uint32_t)(0);
loc_4788:
    X[0] = (uint32_t)(4608);
    SET_FLAGS_SUB32(((uint32_t)X[19]), ((uint32_t)X[0]), ((uint32_t)X[19]) - (((uint32_t)X[0])));
    if (COND_hi()) goto loc_46e0;
loc_4794:
    X[0] = (uint32_t)*(int16_t*)((X[20] + (((int64_t)(int32_t)((uint32_t)X[19])) << 1)));
    SET_FLAGS_SUB32(((uint32_t)X[0]), ((uint32_t)X[1]), ((uint32_t)X[0]) - (((uint32_t)X[1])));
    if (COND_ne()) goto loc_46e0;
    X[0] = (uint64_t)(0x1b000);
    X[0] = (uint64_t)(X[0] + 3760);
    X[19] = (uint32_t)*(int16_t*)((X[0] + (((int64_t)(int32_t)((uint32_t)X[19])) << 1)));
    SET_FLAGS_SUB32(((uint32_t)X[19]), 0, ((uint32_t)X[19]) - (0));
    if (COND_gt()) goto loc_48c4;
    SET_FLAGS_ADD32(((uint32_t)X[19]), 32, ((uint32_t)X[19]) + (32));
    if (COND_eq()) goto loc_46ec;
    X[19] = (uint32_t)(-((uint32_t)X[19]));
loc_47c0:
    X[0] = *(uint64_t*)((SP + 120));
    X[1] = (uint32_t)(((uint32_t)X[19]) - 2);
    X[22] = (uint32_t)*(int8_t*)((X[0] + ((int64_t)(int32_t)((uint32_t)X[19]))));
    X[0] = (uint32_t)(1);
    X[19] = (int64_t)(int32_t)X[19];
    X[0] = (uint32_t)(((uint32_t)X[0]) - ((uint32_t)X[22]));
    X[25] = *(uint64_t*)((X[6] + (((int64_t)(int32_t)((uint32_t)X[0])) << 3)));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 185, ((uint32_t)X[1]) - (185));
    if (COND_hi()) goto loc_480c;
    X[0] = (uint64_t)(0x19000);
    X[0] = (uint64_t)(X[0] + 224);
    X[0] = *(uint16_t*)((X[0] + (((uint64_t)(uint32_t)((uint32_t)X[1])) << 1)));
    X[1] = (uint64_t)(0x47fc);
    X[0] = (uint64_t)(X[1] + (((int64_t)(int16_t)((uint32_t)X[0])) << 2));
    switch ((uint32_t)X[1]) {
        case 0: goto loc_4bc0;
        case 1: goto loc_4a5c;
        case 2: goto loc_480c;
        case 3: goto loc_480c;
        case 4: goto loc_480c;
        case 5: goto loc_480c;
        case 6: goto loc_480c;
        case 7: goto loc_480c;
        case 8: goto loc_480c;
        case 9: goto loc_480c;
        case 10: goto loc_480c;
        case 11: goto loc_480c;
        case 12: goto loc_47fc;
        case 13: goto loc_49fc;
        case 14: goto loc_47fc;
        case 15: goto loc_49c4;
        case 16: goto loc_47fc;
        case 17: goto loc_5504;
        case 18: goto loc_5574;
        case 19: goto loc_54e4;
        case 20: goto loc_54b8;
        case 21: goto loc_480c;
        case 22: goto loc_480c;
        case 23: goto loc_480c;
        case 24: goto loc_480c;
        case 25: goto loc_4968;
        case 26: goto loc_480c;
        case 27: goto loc_4968;
        case 28: goto loc_480c;
        case 29: goto loc_4954;
        case 30: goto loc_480c;
        case 31: goto loc_4954;
        case 32: goto loc_54b0;
        case 33: goto loc_4970;
        case 34: goto loc_4d94;
        case 35: goto loc_59f0;
        case 36: goto loc_59b4;
        case 37: goto loc_5994;
        case 38: goto loc_5974;
        case 39: goto loc_5950;
        case 40: goto loc_592c;
        case 41: goto loc_54a0;
        case 42: goto loc_5474;
        case 43: goto loc_480c;
        case 44: goto loc_55b0;
        case 45: goto loc_480c;
        case 46: goto loc_5594;
        case 47: goto loc_55cc;
        case 48: goto loc_5430;
        case 49: goto loc_53c8;
        case 50: goto loc_5360;
        case 51: goto loc_5314;
        case 52: goto loc_4c60;
        case 53: goto loc_4b94;
        case 54: goto loc_4b68;
        case 55: goto loc_4b4c;
        case 56: goto loc_480c;
        case 57: goto loc_480c;
        case 58: goto loc_4b2c;
        case 59: goto loc_4ae8;
        case 60: goto loc_4a80;
        case 61: goto loc_516c;
        case 62: goto loc_514c;
        case 63: goto loc_512c;
        case 64: goto loc_510c;
        case 65: goto loc_50ec;
        case 66: goto loc_50cc;
        case 67: goto loc_50ac;
        case 68: goto loc_5060;
        case 69: goto loc_5028;
        case 70: goto loc_4ffc;
        case 71: goto loc_4fd0;
        case 72: goto loc_4f8c;
        case 73: goto loc_4f4c;
        case 74: goto loc_4f30;
        case 75: goto loc_480c;
        case 76: goto loc_480c;
        case 77: goto loc_4f14;
        case 78: goto loc_4ef8;
        case 79: goto loc_480c;
        case 80: goto loc_4edc;
        case 81: goto loc_4ec8;
        case 82: goto loc_480c;
        case 83: goto loc_4ec0;
        case 84: goto loc_480c;
        case 85: goto loc_480c;
        case 86: goto loc_480c;
        case 87: goto loc_480c;
        case 88: goto loc_480c;
        case 89: goto loc_480c;
        case 90: goto loc_480c;
        case 91: goto loc_480c;
        case 92: goto loc_4e70;
        case 93: goto loc_4e34;
        case 94: goto loc_4e24;
        case 95: goto loc_4e1c;
        case 96: goto loc_480c;
        case 97: goto loc_480c;
        case 98: goto loc_4df4;
        case 99: goto loc_4dcc;
        case 100: goto loc_499c;
        case 101: goto loc_5658;
        case 102: goto loc_562c;
        case 103: goto loc_5604;
        case 104: goto loc_55ec;
        case 105: goto loc_4c40;
        case 106: goto loc_480c;
        case 107: goto loc_480c;
        case 108: goto loc_4c18;
        case 109: goto loc_5904;
        case 110: goto loc_47fc;
        case 111: goto loc_58f0;
        case 112: goto loc_5a68;
        case 113: goto loc_5a4c;
        case 114: goto loc_5a30;
        case 115: goto loc_480c;
        case 116: goto loc_5a10;
        case 117: goto loc_5ab0;
        case 118: goto loc_58e8;
        case 119: goto loc_58c0;
        case 120: goto loc_5898;
        case 121: goto loc_587c;
        case 122: goto loc_5860;
        case 123: goto loc_480c;
        case 124: goto loc_47fc;
        case 125: goto loc_5830;
        case 126: goto loc_4954;
        case 127: goto loc_480c;
        case 128: goto loc_5818;
        case 129: goto loc_480c;
        case 130: goto loc_480c;
        case 131: goto loc_480c;
        case 132: goto loc_5800;
        case 133: goto loc_57e0;
        case 134: goto loc_57c0;
        case 135: goto loc_57a0;
        case 136: goto loc_5780;
        case 137: goto loc_5760;
        case 138: goto loc_5740;
        case 139: goto loc_5720;
        case 140: goto loc_5704;
        case 141: goto loc_56e8;
        case 142: goto loc_56ac;
        case 143: goto loc_567c;
        case 144: goto loc_5cec;
        case 145: goto loc_5cbc;
        case 146: goto loc_5c90;
        case 147: goto loc_5c60;
        case 148: goto loc_5c44;
        case 149: goto loc_5c28;
        case 150: goto loc_5c0c;
        case 151: goto loc_5bf0;
        case 152: goto loc_5bd4;
        case 153: goto loc_5ba0;
        case 154: goto loc_5b70;
        case 155: goto loc_5b4c;
        case 156: goto loc_5b28;
        case 157: goto loc_5b08;
        case 158: goto loc_5ad8;
        case 159: goto loc_5ad0;
        case 160: goto loc_5e70;
        case 161: goto loc_5e38;
        case 162: goto loc_5e1c;
        case 163: goto loc_5de4;
        case 164: goto loc_5d84;
        case 165: goto loc_5d50;
        case 166: goto loc_5d34;
        case 167: goto loc_5d18;
        case 168: goto loc_5efc;
        case 169: goto loc_5eb4;
        case 170: goto loc_4d48;
        case 171: goto loc_4d0c;
        case 172: goto loc_4ce8;
        case 173: goto loc_4cc4;
        case 174: goto loc_480c;
        case 175: goto loc_480c;
        case 176: goto loc_4c98;
        case 177: goto loc_52ec;
        case 178: goto loc_52d0;
        case 179: goto loc_52c0;
        case 180: goto loc_529c;
        case 181: goto loc_5214;
        case 182: goto loc_51f8;
        case 183: goto loc_51d4;
        case 184: goto loc_4bfc;
        case 185: goto loc_5548;
        default: return;
    }
loc_47fc:
    X[1] = (uint64_t)(X[21] + 2056);
    X[0] = *(uint32_t*)((X[1] + 32));
    X[0] = (uint32_t)(((uint32_t)X[0]) + 1);
    *(uint32_t*)((X[1] + 32)) = (uint32_t)X[0];
loc_480c:
    X[0] = (uint64_t)(X[23] + 1696);
    X[28] = (uint64_t)(X[28] - (((int64_t)(int32_t)((uint32_t)X[22])) << 1));
    X[1] = (uint64_t)(X[23] + 1888);
    X[22] = (uint64_t)(X[6] - (((int64_t)(int32_t)((uint32_t)X[22])) << 3));
    X[6] = (uint64_t)(X[22] + 8);
    X[3] = (uint32_t)(4608);
    X[0] = *(uint8_t*)((X[0] + X[19]));
    X[2] = (uint32_t)*(int16_t*)(X[28]);
    X[0] = (uint32_t)(((uint32_t)X[0]) - 114);
    *(uint64_t*)((X[22] + 8)) = X[25];
    X[1] = (uint32_t)*(int16_t*)((X[1] + (((int64_t)(int32_t)((uint32_t)X[0])) << 1)));
    X[1] = (uint32_t)(((uint32_t)X[1]) + ((uint32_t)X[2]));
    SET_FLAGS_SUB32(((uint32_t)X[1]), ((uint32_t)X[3]), ((uint32_t)X[1]) - (((uint32_t)X[3])));
    if (COND_hi()) goto loc_4858;
    X[3] = (uint64_t)(0x19000);
    X[3] = (uint64_t)(X[3] + 2720);
    X[3] = (uint32_t)*(int16_t*)((X[3] + (((int64_t)(int32_t)((uint32_t)X[1])) << 1)));
    SET_FLAGS_SUB32(((uint32_t)X[3]), ((uint32_t)X[2]), ((uint32_t)X[3]) - (((uint32_t)X[2])));
    if (COND_eq()) goto loc_4934;
loc_4858:
    X[1] = (uint64_t)(0x19000);
    X[1] = (uint64_t)(X[1] + 608);
    X[1] = (uint64_t)(X[1] + 2000);
    X[28] = (uint64_t)(X[28] + 2);
    X[19] = (uint32_t)*(int16_t*)((X[1] + (((int64_t)(int32_t)((uint32_t)X[0])) << 1)));
    goto loc_45b4;
loc_4870:
    X[19] = (uint32_t)(1);
loc_4874:
    X[0] = *(uint64_t*)((SP + 104));
    SET_FLAGS_SUB64(X[28], X[0], X[28] - (X[0]));
    if (COND_eq()) goto loc_4888;
loc_4880:
    X[0] = (uint64_t)(X[28]);
    fn_plt_free();
loc_4888:
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    X[0] = (uint32_t)(((uint32_t)X[19]));
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    X[27] = *(uint64_t*)((SP + 80));
    X[28] = *(uint64_t*)(((SP + 80)) + 8);
    SP = (SP + 2160);
    return;
loc_48ac:
    X[19] = (uint32_t)(((uint32_t)X[22]) + 2);
    X[1] = (uint32_t)(2);
    goto loc_4788;
loc_48b8:
    X[0] = (uint32_t)(4294967294);
    *(uint32_t*)((X[21] + 2056)) = (uint32_t)X[0];
    goto loc_4710;
loc_48c4:
    X[3] = *(uint32_t*)((SP + 112));
    X[0] = (uint64_t)(X[21] + 2056);
    X[1] = (uint32_t)(4294967294);
    *(uint32_t*)((X[21] + 2056)) = (uint32_t)X[1];
    SET_FLAGS_SUB32(((uint32_t)X[3]), 0, ((uint32_t)X[3]) - (0));
    X[6] = (uint64_t)(X[6] + 8);
    X[2] = (uint32_t)(COND_ne() ? 1 : 0);
    X[28] = (uint64_t)(X[28] + 2);
    X[0] = *(uint64_t*)((X[0] + 8));
    X[2] = (uint32_t)(((uint32_t)X[3]) - ((uint32_t)X[2]));
    *(uint32_t*)((SP + 112)) = (uint32_t)X[2];
    *(uint64_t*)(X[6]) = X[0];
    goto loc_45b4;
loc_48f8:
    *(uint64_t*)((SP + 128)) = X[6];
    fn_160a0();
    X[6] = *(uint64_t*)((SP + 128));
    *(uint32_t*)((X[21] + 2056)) = (uint32_t)X[0];
    goto loc_469c;
loc_490c:
    X[2] = (uint64_t)(X[21] + 2056);
    X[0] = (uint64_t)(0x16000);
    X[0] = (uint64_t)(X[0] + 3712);
    *(uint64_t*)((SP + 112)) = X[6];
    X[1] = *(uint32_t*)((X[2] + 64));
    X[1] = (uint32_t)(((uint32_t)X[1]) + 1);
    *(uint32_t*)((X[2] + 64)) = (uint32_t)X[1];
    fn_c4e0();
    X[6] = *(uint64_t*)((SP + 112));
    goto loc_4710;
loc_4934:
    X[0] = (uint64_t)(0x1b000);
    X[0] = (uint64_t)(X[0] + 3760);
    X[28] = (uint64_t)(X[28] + 2);
    X[19] = (uint32_t)*(int16_t*)((X[0] + (((int64_t)(int32_t)((uint32_t)X[1])) << 1)));
    goto loc_45b4;
loc_4948:
    X[0] = (uint32_t)(257);
    *(uint32_t*)((X[21] + 2056)) = (uint32_t)X[0];
    goto loc_4710;
loc_4954:
    X[25] = (uint64_t)(0);
    goto loc_480c;
loc_495c:
    X[28] = (uint64_t)(X[26]);
    X[19] = (uint32_t)(1);
    goto loc_4874;
loc_4968:
    X[25] = (uint64_t)(X[25] & 18446744069414584320);
    goto loc_480c;
loc_4970:
    X[1] = *(uint64_t*)(X[6]);
    X[0] = *(uint32_t*)((X[1] + 20));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 289, ((uint32_t)X[0]) - (289));
    if (COND_gt()) goto loc_5fb8;
    SET_FLAGS_SUB32(((uint32_t)X[0]), 283, ((uint32_t)X[0]) - (283));
    if (COND_gt()) goto loc_4994;
    X[0] = (uint32_t)(((uint32_t)X[0]) - 281);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_hi()) goto loc_5fc0;
loc_4994:
    X[25] = (uint64_t)(X[1]);
    goto loc_480c;
loc_499c:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3664));
    X[0] = *(uint8_t*)(X[0]);
    if (((((uint32_t)X[0]) >> 0) & 1) == 0) goto loc_6198;
    X[0] = (uint64_t)(0x16000);
    X[0] = (uint64_t)(X[0] + 3440);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_c380();
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_49c4:
    X[11] = (uint64_t)(X[21] + 2056);
    X[2] = (uint64_t)(0);
    X[1] = *(uint64_t*)((X[6] + -56));
    X[0] = (uint32_t)(299);
    X[10] = *(uint32_t*)((X[11] + 32));
    X[3] = *(uint64_t*)((X[6] + -24));
    X[10] = (uint32_t)(((uint32_t)X[10]) - 1);
    X[4] = *(uint64_t*)(X[6]);
    *(uint32_t*)((X[11] + 32)) = (uint32_t)X[10];
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9bd0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_49fc:
    X[1] = *(uint64_t*)((X[6] + -48));
    X[3] = (uint64_t)(X[21] + 2056);
    X[25] = *(uint64_t*)((X[6] + -72));
    X[2] = *(uint32_t*)((X[3] + 32));
    X[0] = *(uint32_t*)((X[1] + 20));
    X[2] = (uint32_t)(((uint32_t)X[2]) - 1);
    *(uint32_t*)((X[3] + 32)) = (uint32_t)X[2];
    SET_FLAGS_SUB32(((uint32_t)X[0]), 289, ((uint32_t)X[0]) - (289));
    if (COND_gt()) goto loc_61cc;
    SET_FLAGS_SUB32(((uint32_t)X[0]), 283, ((uint32_t)X[0]) - (283));
    if (COND_gt()) goto loc_4a34;
    X[0] = (uint32_t)(((uint32_t)X[0]) - 281);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_hi()) goto loc_61d4;
loc_4a34:
    X[3] = *(uint64_t*)((X[6] + -24));
    X[2] = (uint64_t)(X[1]);
    X[4] = *(uint64_t*)(X[6]);
    X[1] = (uint64_t)(X[25]);
    X[0] = (uint32_t)(299);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9bd0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_4a5c:
    X[0] = (uint32_t)(4294967294);
    *(uint32_t*)((X[21] + 2056)) = (uint32_t)X[0];
    *(uint64_t*)((SP + 128)) = X[6];
    fn_c0ac();
    X[0] = (uint64_t)(0x16000);
    X[0] = (uint64_t)(X[0] + 3272);
    fn_c380();
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_4a80:
    X[25] = *(uint64_t*)((X[6] + -16));
    X[0] = *(uint32_t*)((X[25] + 20));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 289, ((uint32_t)X[0]) - (289));
    if (COND_gt()) goto loc_61f8;
    SET_FLAGS_SUB32(((uint32_t)X[0]), 283, ((uint32_t)X[0]) - (283));
    if (COND_gt()) goto loc_4aa4;
    X[0] = (uint32_t)(((uint32_t)X[0]) - 281);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_hi()) goto loc_6200;
loc_4aa4:
    X[1] = *(uint64_t*)(X[6]);
    X[0] = *(uint32_t*)((X[1] + 20));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 289, ((uint32_t)X[0]) - (289));
    if (COND_gt()) goto loc_6088;
    SET_FLAGS_SUB32(((uint32_t)X[0]), 283, ((uint32_t)X[0]) - (283));
    if (COND_gt()) goto loc_4ac8;
    X[0] = (uint32_t)(((uint32_t)X[0]) - 281);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_hi()) goto loc_6090;
loc_4ac8:
    X[2] = (uint64_t)(X[1]);
    X[0] = (uint32_t)(282);
    X[1] = (uint64_t)(X[25]);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9ca0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_4ae8:
    X[1] = *(uint64_t*)((X[6] + -32));
    X[0] = *(uint32_t*)((X[1] + 20));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 289, ((uint32_t)X[0]) - (289));
    if (COND_gt()) goto loc_605c;
    SET_FLAGS_SUB32(((uint32_t)X[0]), 283, ((uint32_t)X[0]) - (283));
    if (COND_gt()) goto loc_4b0c;
    X[0] = (uint32_t)(((uint32_t)X[0]) - 281);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_hi()) goto loc_6064;
loc_4b0c:
    X[2] = *(uint64_t*)((X[6] + -16));
    X[0] = (uint32_t)(327);
    X[3] = *(uint64_t*)(X[6]);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9d04();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_4b2c:
    X[1] = *(uint64_t*)((X[6] + -16));
    *(uint64_t*)((SP + 128)) = X[6];
    X[2] = *(uint64_t*)(X[6]);
    X[0] = *(uint32_t*)((X[6] + -8));
    fn_9ca0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_4b4c:
    X[1] = *(uint64_t*)((X[6] + -8));
    X[2] = *(uint64_t*)(((X[6] + -8)) + 8);
    X[0] = (uint32_t)(344);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9ca0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_4b68:
    X[0] = *(uint64_t*)(X[6]);
    *(uint64_t*)((SP + 128)) = X[6];
    X[25] = *(uint64_t*)((X[6] + -24));
    fn_9ee0();
    X[2] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(X[25]);
    X[0] = (uint32_t)(326);
    fn_9ca0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_4b94:
    X[0] = *(uint64_t*)(X[6]);
    *(uint64_t*)((SP + 128)) = X[6];
    X[25] = *(uint64_t*)((X[6] + -16));
    fn_9ee0();
    X[2] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(X[25]);
    X[0] = (uint32_t)(326);
    fn_9ca0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_4bc0:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3584));
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) != 0) goto loc_480c;
    X[1] = (uint64_t)(X[21] + 2056);
    X[0] = (uint32_t)(259);
    X[2] = *(uint64_t*)(X[6]);
    X[3] = *(uint64_t*)((X[1] + 16));
    X[1] = *(uint64_t*)(((X[1] + 16)) + 8);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9b64();
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3920));
    X[6] = *(uint64_t*)((SP + 128));
    *(uint64_t*)(X[1]) = X[0];
    goto loc_480c;
loc_4bfc:
    X[1] = *(uint64_t*)(X[6]);
    X[0] = (uint32_t)(334);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9c48();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_4c18:
    X[0] = (uint64_t)(X[21] + 2056);
    X[0] = *(uint32_t*)((X[0] + 32));
    if (((uint32_t)X[0]) == 0) goto loc_6408;
loc_4c24:
    X[1] = (uint64_t)(0);
    X[0] = (uint32_t)(293);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9aa0();
    X[6] = *(uint64_t*)((SP + 128));
    X[25] = (uint64_t)(X[0]);
    goto loc_480c;
loc_4c40:
    X[1] = (uint32_t)(4294967294);
    X[0] = (uint64_t)(0x16000);
    *(uint32_t*)((X[21] + 2056)) = (uint32_t)X[1];
    X[0] = (uint64_t)(X[0] + 3464);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_c380();
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_4c60:
    X[10] = *(uint64_t*)(X[6]);
    X[2] = *(uint64_t*)((X[6] + -16));
    X[0] = *(uint32_t*)(X[10]);
    X[25] = *(uint32_t*)((X[6] + -8));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_eq()) goto loc_64d0;
loc_4c78:
    X[0] = (uint32_t)(((uint32_t)X[25]));
    X[3] = (uint64_t)(X[10]);
    X[1] = (uint64_t)(1);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9d04();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_4c98:
    X[0] = *(uint64_t*)((X[6] + -24));
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9ee0();
    X[1] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    X[0] = (uint32_t)(265);
    X[2] = *(uint64_t*)((X[6] + -8));
    fn_9ca0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_4cc4:
    X[1] = *(uint64_t*)((X[6] + -24));
    X[3] = (uint64_t)(0);
    X[2] = *(uint64_t*)((X[6] + -8));
    X[0] = (uint32_t)(342);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9d04();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_4ce8:
    X[1] = *(uint64_t*)((X[6] + -40));
    X[0] = (uint32_t)(342);
    X[2] = *(uint64_t*)((X[6] + -24));
    *(uint64_t*)((SP + 128)) = X[6];
    X[3] = *(uint64_t*)((X[6] + -8));
    fn_9d04();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_4d0c:
    X[10] = *(uint64_t*)((X[6] + -40));
    X[25] = *(uint32_t*)((X[6] + -56));
    X[1] = *(uint32_t*)(X[10]);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 1, ((uint32_t)X[1]) - (1));
    if (COND_eq()) goto loc_6520;
loc_4d20:
    X[3] = *(uint64_t*)((X[6] + -24));
    X[0] = (uint32_t)(((uint32_t)X[25]));
    X[4] = *(uint64_t*)((X[6] + -8));
    X[2] = (uint64_t)(X[10]);
    X[1] = (uint64_t)(1);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9d70();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_4d48:
    X[10] = *(uint64_t*)((X[6] + -40));
    X[1] = (uint32_t)(1);
    X[25] = *(uint32_t*)((X[6] + -56));
    X[0] = (uint64_t)(X[10]);
    *(uint64_t*)((SP + 128)) = X[6];
    *(uint64_t*)(((SP + 128)) + 8) = X[10];
    fn_8eb0();
    X[6] = *(uint64_t*)((SP + 128));
    X[2] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(0);
    X[0] = (uint32_t)(((uint32_t)X[25]));
    X[3] = *(uint64_t*)((X[6] + -24));
    X[4] = *(uint64_t*)((X[6] + -8));
    fn_9d70();
    X[25] = (uint64_t)(X[0]);
    X[10] = *(uint64_t*)((SP + 136));
    X[0] = (uint64_t)(X[10]);
    fn_plt_free();
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_4d94:
    X[25] = *(uint64_t*)(X[6]);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9e48();
    X[1] = (uint64_t)(X[0]);
    X[2] = (uint64_t)(0);
    X[0] = (uint32_t)(322);
    fn_9b00();
    X[2] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(X[25]);
    X[0] = (uint32_t)(260);
    fn_9b00();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_4dcc:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3664));
    X[0] = *(uint8_t*)(X[0]);
    if (((((uint32_t)X[0]) >> 0) & 1) == 0) goto loc_62b0;
    X[0] = (uint64_t)(0x16000);
    X[0] = (uint64_t)(X[0] + 3416);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_c380();
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_4df4:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3664));
    X[0] = *(uint8_t*)(X[0]);
    if (((((uint32_t)X[0]) >> 0) & 1) == 0) goto loc_62e4;
    X[0] = (uint64_t)(0x16000);
    X[0] = (uint64_t)(X[0] + 3392);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_c380();
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_4e1c:
    X[25] = *(uint64_t*)((X[6] + -8));
    goto loc_480c;
loc_4e24:
    *(uint64_t*)((SP + 128)) = X[6];
    fn_150e0();
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_4e34:
    X[1] = *(uint64_t*)(X[6]);
    X[0] = *(uint32_t*)((X[1] + 20));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 289, ((uint32_t)X[0]) - (289));
    if (COND_gt()) goto loc_6284;
    SET_FLAGS_SUB32(((uint32_t)X[0]), 283, ((uint32_t)X[0]) - (283));
    if (COND_gt()) goto loc_4e58;
    X[0] = (uint32_t)(((uint32_t)X[0]) - 281);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_hi()) goto loc_628c;
loc_4e58:
    X[0] = (uint32_t)(345);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9c48();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_4e70:
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9e48();
    X[6] = *(uint64_t*)((SP + 128));
    X[2] = (uint64_t)(X[0]);
    X[1] = (uint32_t)(0);
    X[25] = *(uint64_t*)(X[6]);
    *(uint64_t*)((SP + 128)) = X[2];
    *(uint64_t*)(((SP + 128)) + 8) = X[6];
    X[0] = (uint64_t)(X[25]);
    fn_8eb0();
    X[2] = *(uint64_t*)((SP + 128));
    X[1] = (uint64_t)(0);
    X[3] = (uint64_t)(X[0]);
    X[0] = (uint32_t)(266);
    fn_9d04();
    X[1] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[25]);
    X[25] = (uint64_t)(X[1]);
    fn_plt_free();
    X[6] = *(uint64_t*)((SP + 136));
    goto loc_480c;
loc_4ec0:
    X[25] = *(uint64_t*)((X[6] + -8));
    goto loc_480c;
loc_4ec8:
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9e48();
    X[6] = *(uint64_t*)((SP + 128));
    X[25] = (uint64_t)(X[0]);
    goto loc_480c;
loc_4edc:
    X[0] = *(uint64_t*)((X[6] + -16));
    *(uint64_t*)((SP + 128)) = X[6];
    X[1] = *(uint64_t*)(X[6]);
    fn_a020();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_4ef8:
    X[0] = *(uint64_t*)((X[6] + -16));
    *(uint64_t*)((SP + 128)) = X[6];
    X[1] = *(uint64_t*)(X[6]);
    fn_a020();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_4f14:
    X[0] = *(uint64_t*)((X[6] + -16));
    *(uint64_t*)((SP + 128)) = X[6];
    X[1] = *(uint64_t*)(X[6]);
    fn_a020();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_4f30:
    X[1] = *(uint64_t*)((X[6] + -8));
    X[2] = *(uint64_t*)(((X[6] + -8)) + 8);
    X[0] = (uint32_t)(344);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9ca0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_4f4c:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3664));
    X[0] = *(uint8_t*)(X[0]);
    if (((((uint32_t)X[0]) >> 0) & 1) != 0) goto loc_6018;
    X[0] = *(uint32_t*)((X[6] + -8));
    *(uint64_t*)((SP + 128)) = X[6];
    fn_a200();
    X[2] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    X[1] = (uint64_t)(0);
    X[0] = (uint32_t)(339);
    X[3] = *(uint64_t*)((X[6] + -16));
    fn_9d04();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_4f8c:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3664));
    X[0] = *(uint8_t*)(X[0]);
    if (((((uint32_t)X[0]) >> 0) & 1) != 0) goto loc_6018;
    X[0] = *(uint32_t*)((X[6] + -16));
    X[25] = *(uint64_t*)(X[6]);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_a200();
    X[2] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    X[1] = (uint64_t)(X[25]);
    X[0] = (uint32_t)(339);
    X[3] = *(uint64_t*)((X[6] + -24));
    fn_9d04();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_4fd0:
    X[0] = *(uint64_t*)(X[6]);
    *(uint64_t*)((SP + 128)) = X[6];
    X[25] = *(uint64_t*)((X[6] + -24));
    fn_9ee0();
    X[2] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(X[25]);
    X[0] = (uint32_t)(326);
    fn_9ca0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_4ffc:
    X[0] = *(uint64_t*)(X[6]);
    *(uint64_t*)((SP + 128)) = X[6];
    X[25] = *(uint64_t*)((X[6] + -16));
    fn_9ee0();
    X[2] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(X[25]);
    X[0] = (uint32_t)(326);
    fn_9ca0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5028:
    X[10] = *(uint64_t*)(X[6]);
    X[2] = *(uint64_t*)((X[6] + -16));
    X[0] = *(uint32_t*)(X[10]);
    X[25] = *(uint32_t*)((X[6] + -8));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_eq()) goto loc_6480;
loc_5040:
    X[0] = (uint32_t)(((uint32_t)X[25]));
    X[3] = (uint64_t)(X[10]);
    X[1] = (uint64_t)(1);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9d04();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5060:
    X[2] = *(uint64_t*)((X[6] + -16));
    X[1] = (uint32_t)(0);
    X[25] = *(uint64_t*)(X[6]);
    *(uint64_t*)((SP + 136)) = X[6];
    *(uint64_t*)(((SP + 136)) + 8) = X[2];
    X[2] = *(uint32_t*)((X[6] + -8));
    X[0] = (uint64_t)(X[25]);
    *(uint32_t*)((SP + 128)) = (uint32_t)X[2];
    fn_8eb0();
    X[3] = (uint64_t)(X[0]);
    X[2] = *(uint64_t*)((SP + 144));
    X[1] = (uint64_t)(0);
    X[0] = *(uint32_t*)((SP + 128));
    fn_9d04();
    X[1] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[25]);
    X[25] = (uint64_t)(X[1]);
    fn_plt_free();
    X[6] = *(uint64_t*)((SP + 136));
    goto loc_480c;
loc_50ac:
    X[1] = *(uint64_t*)((X[6] + -16));
    *(uint64_t*)((SP + 128)) = X[6];
    X[2] = *(uint64_t*)(X[6]);
    X[0] = *(uint32_t*)((X[6] + -8));
    fn_9ca0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_50cc:
    X[1] = *(uint64_t*)((X[6] + -16));
    *(uint64_t*)((SP + 128)) = X[6];
    X[2] = *(uint64_t*)(X[6]);
    X[0] = *(uint32_t*)((X[6] + -8));
    fn_9ca0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_50ec:
    X[1] = *(uint64_t*)((X[6] + -16));
    *(uint64_t*)((SP + 128)) = X[6];
    X[2] = *(uint64_t*)(X[6]);
    X[0] = *(uint32_t*)((X[6] + -8));
    fn_9ca0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_510c:
    X[1] = *(uint64_t*)((X[6] + -16));
    *(uint64_t*)((SP + 128)) = X[6];
    X[2] = *(uint64_t*)(X[6]);
    X[0] = *(uint32_t*)((X[6] + -8));
    fn_9ca0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_512c:
    X[1] = *(uint64_t*)((X[6] + -16));
    *(uint64_t*)((SP + 128)) = X[6];
    X[2] = *(uint64_t*)(X[6]);
    X[0] = *(uint32_t*)((X[6] + -8));
    fn_9ca0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_514c:
    X[1] = *(uint64_t*)((X[6] + -16));
    *(uint64_t*)((SP + 128)) = X[6];
    X[2] = *(uint64_t*)(X[6]);
    X[0] = *(uint32_t*)((X[6] + -8));
    fn_9ca0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_516c:
    X[25] = *(uint64_t*)((X[6] + -16));
    X[0] = *(uint32_t*)((X[25] + 20));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 289, ((uint32_t)X[0]) - (289));
    if (COND_gt()) goto loc_6254;
    SET_FLAGS_SUB32(((uint32_t)X[0]), 283, ((uint32_t)X[0]) - (283));
    if (COND_gt()) goto loc_5190;
    X[0] = (uint32_t)(((uint32_t)X[0]) - 281);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_hi()) goto loc_625c;
loc_5190:
    X[1] = *(uint64_t*)(X[6]);
    X[0] = *(uint32_t*)((X[1] + 20));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 289, ((uint32_t)X[0]) - (289));
    if (COND_gt()) goto loc_6228;
    SET_FLAGS_SUB32(((uint32_t)X[0]), 283, ((uint32_t)X[0]) - (283));
    if (COND_gt()) goto loc_51b4;
    X[0] = (uint32_t)(((uint32_t)X[0]) - 281);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_hi()) goto loc_6230;
loc_51b4:
    X[2] = (uint64_t)(X[1]);
    X[0] = (uint32_t)(281);
    X[1] = (uint64_t)(X[25]);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9ca0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_51d4:
    X[0] = *(uint32_t*)(X[6]);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_a200();
    X[1] = (uint64_t)(X[0]);
    X[0] = (uint32_t)(291);
    fn_9c48();
    X[6] = *(uint64_t*)((SP + 128));
    X[25] = (uint64_t)(X[0]);
    goto loc_480c;
loc_51f8:
    X[0] = *(uint64_t*)(X[6]);
    X[1] = (uint32_t)(2);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9de8();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5214:
    X[1] = *(uint64_t*)(X[6]);
    *(uint64_t*)((SP + 152)) = X[1];
    X[0] = *(uint64_t*)((X[6] + -16));
    X[1] = *(uint64_t*)((X[1] + 8));
    *(uint64_t*)((SP + 136)) = X[1];
    *(uint64_t*)(((SP + 136)) + 8) = X[0];
    if (X[0] == 0) goto loc_526c;
    X[25] = (uint64_t)(X[0]);
    goto loc_523c;
loc_5234:
    X[25] = *(uint64_t*)((X[25] + 8));
    if (X[25] == 0) goto loc_526c;
loc_523c:
    X[1] = *(uint64_t*)((X[25] + 24));
    *(uint64_t*)((SP + 128)) = X[6];
    X[0] = *(uint64_t*)((SP + 136));
    X[1] = *(uint64_t*)((X[1] + 8));
    fn_plt_strcmp();
    X[6] = *(uint64_t*)((SP + 128));
    if (((uint32_t)X[0]) != 0) goto loc_5234;
    X[1] = *(uint64_t*)((SP + 136));
    X[0] = (uint64_t)(0x16000);
    X[0] = (uint64_t)(X[0] + 3688);
    fn_c380();
    X[6] = *(uint64_t*)((SP + 128));
loc_526c:
    X[1] = (uint32_t)(2);
    X[0] = *(uint64_t*)((SP + 152));
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9de8();
    X[1] = (uint64_t)(X[0]);
    X[0] = *(uint64_t*)((SP + 144));
    fn_a020();
    X[25] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(X[21] + 2056);
    X[6] = *(uint64_t*)((SP + 128));
    *(uint64_t*)((X[1] + 56)) = X[0];
    goto loc_480c;
loc_529c:
    X[0] = *(uint64_t*)(X[6]);
    X[1] = (uint32_t)(2);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9de8();
    X[25] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(X[21] + 2056);
    X[6] = *(uint64_t*)((SP + 128));
    *(uint64_t*)((X[1] + 56)) = X[0];
    goto loc_480c;
loc_52c0:
    X[0] = (uint64_t)(X[21] + 2056);
    X[25] = (uint64_t)(0);
    *(uint64_t*)((X[0] + 56)) = 0ULL;
    goto loc_480c;
loc_52d0:
    X[1] = *(uint64_t*)(X[6]);
    X[0] = (uint32_t)(351);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9c48();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_52ec:
    X[0] = *(uint64_t*)(X[6]);
    X[1] = (uint32_t)(2);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9de8();
    X[1] = (uint64_t)(X[0]);
    X[0] = (uint32_t)(351);
    fn_9c48();
    X[6] = *(uint64_t*)((SP + 128));
    X[25] = (uint64_t)(X[0]);
    goto loc_480c;
loc_5314:
    X[2] = *(uint64_t*)((X[6] + -16));
    X[1] = (uint32_t)(0);
    X[25] = *(uint64_t*)(X[6]);
    *(uint64_t*)((SP + 136)) = X[6];
    *(uint64_t*)(((SP + 136)) + 8) = X[2];
    X[2] = *(uint32_t*)((X[6] + -8));
    X[0] = (uint64_t)(X[25]);
    *(uint32_t*)((SP + 128)) = (uint32_t)X[2];
    fn_8eb0();
    X[3] = (uint64_t)(X[0]);
    X[2] = *(uint64_t*)((SP + 144));
    X[1] = (uint64_t)(0);
    X[0] = *(uint32_t*)((SP + 128));
    fn_9d04();
    X[1] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[25]);
    X[25] = (uint64_t)(X[1]);
    fn_plt_free();
    X[6] = *(uint64_t*)((SP + 136));
    goto loc_480c;
loc_5360:
    X[25] = *(uint64_t*)((X[6] + -16));
    X[0] = *(uint32_t*)((X[25] + 20));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 289, ((uint32_t)X[0]) - (289));
    if (COND_gt()) goto loc_6168;
    SET_FLAGS_SUB32(((uint32_t)X[0]), 283, ((uint32_t)X[0]) - (283));
    if (COND_gt()) goto loc_5384;
    X[0] = (uint32_t)(((uint32_t)X[0]) - 281);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_hi()) goto loc_6170;
loc_5384:
    X[1] = *(uint64_t*)(X[6]);
    X[0] = *(uint32_t*)((X[1] + 20));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 289, ((uint32_t)X[0]) - (289));
    if (COND_gt()) goto loc_613c;
    SET_FLAGS_SUB32(((uint32_t)X[0]), 283, ((uint32_t)X[0]) - (283));
    if (COND_gt()) goto loc_53a8;
    X[0] = (uint32_t)(((uint32_t)X[0]) - 281);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_hi()) goto loc_6144;
loc_53a8:
    X[2] = (uint64_t)(X[1]);
    X[0] = (uint32_t)(281);
    X[1] = (uint64_t)(X[25]);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9ca0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_53c8:
    X[25] = *(uint64_t*)((X[6] + -16));
    X[0] = *(uint32_t*)((X[25] + 20));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 289, ((uint32_t)X[0]) - (289));
    if (COND_gt()) goto loc_610c;
    SET_FLAGS_SUB32(((uint32_t)X[0]), 283, ((uint32_t)X[0]) - (283));
    if (COND_gt()) goto loc_53ec;
    X[0] = (uint32_t)(((uint32_t)X[0]) - 281);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_hi()) goto loc_6114;
loc_53ec:
    X[1] = *(uint64_t*)(X[6]);
    X[0] = *(uint32_t*)((X[1] + 20));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 289, ((uint32_t)X[0]) - (289));
    if (COND_gt()) goto loc_60e0;
    SET_FLAGS_SUB32(((uint32_t)X[0]), 283, ((uint32_t)X[0]) - (283));
    if (COND_gt()) goto loc_5410;
    X[0] = (uint32_t)(((uint32_t)X[0]) - 281);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_hi()) goto loc_60e8;
loc_5410:
    X[2] = (uint64_t)(X[1]);
    X[0] = (uint32_t)(282);
    X[1] = (uint64_t)(X[25]);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9ca0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5430:
    X[1] = *(uint64_t*)((X[6] + -32));
    X[0] = *(uint32_t*)((X[1] + 20));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 289, ((uint32_t)X[0]) - (289));
    if (COND_gt()) goto loc_6030;
    SET_FLAGS_SUB32(((uint32_t)X[0]), 283, ((uint32_t)X[0]) - (283));
    if (COND_gt()) goto loc_5454;
    X[0] = (uint32_t)(((uint32_t)X[0]) - 281);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_hi()) goto loc_6038;
loc_5454:
    X[2] = *(uint64_t*)((X[6] + -16));
    X[0] = (uint32_t)(327);
    X[3] = *(uint64_t*)(X[6]);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9d04();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5474:
    X[0] = *(uint64_t*)((X[6] + -56));
    X[3] = (uint64_t)(X[21] + 2056);
    X[1] = *(uint64_t*)((X[6] + -40));
    *(uint64_t*)((SP + 128)) = X[6];
    X[2] = *(uint64_t*)((X[6] + -8));
    *(uint64_t*)((X[3] + 40)) = 0ULL;
    *(uint8_t*)((X[3] + 48)) = 0;
    X[25] = (uint64_t)(0);
    fn_a060();
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_54a0:
    X[0] = (uint64_t)(X[21] + 2056);
    X[1] = (uint32_t)(1);
    *(uint8_t*)((X[0] + 48)) = (uint8_t)X[1];
    goto loc_480c;
loc_54b0:
    X[25] = *(uint64_t*)((X[6] + -8));
    goto loc_480c;
loc_54b8:
    X[1] = *(uint64_t*)((X[6] + -8));
    X[0] = *(uint32_t*)((X[1] + 20));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 289, ((uint32_t)X[0]) - (289));
    if (COND_gt()) goto loc_5f58;
    SET_FLAGS_SUB32(((uint32_t)X[0]), 283, ((uint32_t)X[0]) - (283));
    if (COND_gt()) goto loc_54dc;
    X[0] = (uint32_t)(((uint32_t)X[0]) - 281);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_hi()) goto loc_5f60;
loc_54dc:
    X[25] = (uint64_t)(X[1]);
    goto loc_480c;
loc_54e4:
    X[2] = *(uint64_t*)(X[6]);
    X[0] = *(uint32_t*)((X[2] + 32));
    X[1] = *(uint64_t*)((X[2] + 8));
    if (((((uint32_t)X[0]) >> 4) & 1) != 0) goto loc_6360;
    if (((((uint32_t)X[0]) >> 5) & 1) != 0) goto loc_6344;
loc_54f8:
    X[0] = (uint64_t)(X[21] + 2056);
    *(uint64_t*)((X[0] + 40)) = X[1];
    goto loc_480c;
loc_5504:
    X[3] = (uint64_t)(X[21] + 2056);
    *(uint64_t*)((SP + 128)) = X[6];
    X[0] = *(uint64_t*)((X[6] + -24));
    X[2] = *(uint32_t*)((X[3] + 32));
    X[25] = *(uint64_t*)((X[6] + -40));
    X[2] = (uint32_t)(((uint32_t)X[2]) - 1);
    *(uint32_t*)((X[3] + 32)) = (uint32_t)X[2];
    fn_9ee0();
    X[2] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    X[1] = (uint64_t)(X[25]);
    X[0] = (uint32_t)(290);
    X[3] = *(uint64_t*)(X[6]);
    fn_9b64();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5548:
    X[1] = *(uint64_t*)((X[6] + -8));
    X[0] = *(uint32_t*)((X[1] + 20));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 289, ((uint32_t)X[0]) - (289));
    if (COND_gt()) goto loc_5f88;
    SET_FLAGS_SUB32(((uint32_t)X[0]), 283, ((uint32_t)X[0]) - (283));
    if (COND_gt()) goto loc_556c;
    X[0] = (uint32_t)(((uint32_t)X[0]) - 281);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_hi()) goto loc_5f90;
loc_556c:
    X[25] = (uint64_t)(X[1]);
    goto loc_480c;
loc_5574:
    X[2] = *(uint64_t*)(X[6]);
    X[0] = *(uint32_t*)((X[2] + 32));
    X[1] = *(uint64_t*)((X[2] + 8));
    if (((((uint32_t)X[0]) >> 4) & 1) != 0) goto loc_658c;
    if (((((uint32_t)X[0]) >> 5) & 1) != 0) goto loc_6570;
loc_5588:
    X[0] = (uint64_t)(X[21] + 2056);
    *(uint64_t*)((X[0] + 40)) = X[1];
    goto loc_480c;
loc_5594:
    X[0] = *(uint64_t*)((X[6] + -16));
    *(uint64_t*)((SP + 128)) = X[6];
    X[1] = *(uint64_t*)(X[6]);
    fn_a020();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_55b0:
    X[0] = *(uint64_t*)((X[6] + -16));
    *(uint64_t*)((SP + 128)) = X[6];
    X[1] = *(uint64_t*)(X[6]);
    fn_a020();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_55cc:
    X[1] = *(uint64_t*)((X[6] + -16));
    *(uint64_t*)((SP + 128)) = X[6];
    X[2] = *(uint64_t*)(X[6]);
    X[0] = *(uint32_t*)((X[6] + -8));
    fn_9ca0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_55ec:
    X[0] = *(uint64_t*)(X[6]);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9900();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5604:
    X[0] = *(uint64_t*)(X[6]);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9ee0();
    X[1] = (uint64_t)(X[0]);
    X[2] = (uint64_t)(0);
    X[0] = (uint32_t)(296);
    fn_9b00();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_562c:
    X[0] = *(uint64_t*)((X[6] + -24));
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9ee0();
    X[1] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    X[0] = (uint32_t)(296);
    X[2] = *(uint64_t*)((X[6] + -8));
    fn_9b00();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5658:
    X[1] = *(uint64_t*)(X[6]);
    X[3] = (uint64_t)(0);
    X[0] = *(uint32_t*)((X[6] + -8));
    X[2] = (uint64_t)(0);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9b64();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_567c:
    X[0] = *(uint32_t*)((X[6] + -16));
    *(uint64_t*)((SP + 128)) = X[6];
    fn_a200();
    X[25] = (uint64_t)(X[0]);
    fn_9e48();
    X[2] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(X[25]);
    X[0] = (uint32_t)(292);
    fn_9ca0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_56ac:
    X[1] = *(uint64_t*)(X[6]);
    X[0] = *(uint32_t*)((X[1] + 20));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 289, ((uint32_t)X[0]) - (289));
    if (COND_gt()) goto loc_60b4;
    SET_FLAGS_SUB32(((uint32_t)X[0]), 283, ((uint32_t)X[0]) - (283));
    if (COND_gt()) goto loc_56d0;
    X[0] = (uint32_t)(((uint32_t)X[0]) - 281);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_hi()) goto loc_60bc;
loc_56d0:
    X[0] = (uint32_t)(345);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9c48();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_56e8:
    X[1] = *(uint64_t*)(X[6]);
    X[0] = (uint32_t)(347);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9c48();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5704:
    X[1] = *(uint64_t*)(X[6]);
    X[0] = (uint32_t)(346);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9c48();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5720:
    X[1] = *(uint64_t*)((X[6] + -16));
    X[0] = (uint32_t)(348);
    X[2] = *(uint64_t*)(X[6]);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9ca0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5740:
    X[1] = *(uint64_t*)((X[6] + -16));
    X[0] = (uint32_t)(313);
    X[2] = *(uint64_t*)(X[6]);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9ca0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5760:
    X[1] = *(uint64_t*)((X[6] + -16));
    X[0] = (uint32_t)(312);
    X[2] = *(uint64_t*)(X[6]);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9ca0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5780:
    X[1] = *(uint64_t*)((X[6] + -16));
    X[0] = (uint32_t)(311);
    X[2] = *(uint64_t*)(X[6]);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9ca0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_57a0:
    X[1] = *(uint64_t*)((X[6] + -16));
    X[0] = (uint32_t)(310);
    X[2] = *(uint64_t*)(X[6]);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9ca0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_57c0:
    X[1] = *(uint64_t*)((X[6] + -16));
    X[0] = (uint32_t)(309);
    X[2] = *(uint64_t*)(X[6]);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9ca0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_57e0:
    X[1] = *(uint64_t*)((X[6] + -24));
    X[0] = (uint32_t)(319);
    X[2] = *(uint64_t*)(X[6]);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9ca0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5800:
    X[0] = *(uint64_t*)((X[6] + -8));
    X[1] = *(uint64_t*)(((X[6] + -8)) + 8);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_b988();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5818:
    X[0] = *(uint64_t*)((X[6] + -8));
    X[1] = *(uint64_t*)(((X[6] + -8)) + 8);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_a020();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5830:
    X[4] = (uint64_t)(X[21] + 2056);
    X[0] = (uint32_t)(343);
    X[1] = *(uint64_t*)((X[6] + -16));
    *(uint64_t*)((SP + 128)) = X[6];
    X[3] = *(uint32_t*)((X[4] + 32));
    X[2] = *(uint64_t*)(X[6]);
    X[3] = (uint32_t)(((uint32_t)X[3]) - 1);
    *(uint32_t*)((X[4] + 32)) = (uint32_t)X[3];
    fn_9b00();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5860:
    X[1] = (uint64_t)(0);
    X[0] = (uint32_t)(340);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9aa0();
    X[6] = *(uint64_t*)((SP + 128));
    X[25] = (uint64_t)(X[0]);
    goto loc_480c;
loc_587c:
    X[1] = *(uint64_t*)((X[6] + -8));
    X[0] = (uint32_t)(340);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9aa0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5898:
    X[0] = (uint64_t)(X[21] + 2056);
    X[0] = *(uint8_t*)((X[0] + 48));
    if (((((uint32_t)X[0]) >> 0) & 1) != 0) goto loc_63d8;
loc_58a4:
    X[1] = (uint64_t)(0);
    X[0] = (uint32_t)(308);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9aa0();
    X[6] = *(uint64_t*)((SP + 128));
    X[25] = (uint64_t)(X[0]);
    goto loc_480c;
loc_58c0:
    X[0] = (uint64_t)(X[21] + 2056);
    X[0] = *(uint8_t*)((X[0] + 48));
    if (((((uint32_t)X[0]) >> 0) & 1) != 0) goto loc_6420;
loc_58cc:
    X[1] = (uint64_t)(0);
    X[0] = (uint32_t)(307);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9aa0();
    X[6] = *(uint64_t*)((SP + 128));
    X[25] = (uint64_t)(X[0]);
    goto loc_480c;
loc_58e8:
    X[25] = *(uint64_t*)((X[6] + -8));
    goto loc_480c;
loc_58f0:
    X[1] = (uint64_t)(X[21] + 2056);
    X[0] = *(uint32_t*)((X[1] + 32));
    X[0] = (uint32_t)(((uint32_t)X[0]) - 1);
    *(uint32_t*)((X[1] + 32)) = (uint32_t)X[0];
    goto loc_480c;
loc_5904:
    X[0] = (uint64_t)(X[21] + 2056);
    X[0] = *(uint32_t*)((X[0] + 32));
    if (((uint32_t)X[0]) == 0) goto loc_63f0;
loc_5910:
    X[1] = (uint64_t)(0);
    X[0] = (uint32_t)(295);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9aa0();
    X[6] = *(uint64_t*)((SP + 128));
    X[25] = (uint64_t)(X[0]);
    goto loc_480c;
loc_592c:
    X[2] = (uint64_t)(X[21] + 2056);
    X[25] = (uint64_t)(0);
    X[1] = *(uint64_t*)((X[6] + -8));
    X[0] = *(uint64_t*)((X[2] + 16));
    *(uint64_t*)((SP + 128)) = X[2];
    *(uint64_t*)(((SP + 128)) + 8) = X[6];
    fn_a020();
    X[2] = *(uint64_t*)((SP + 128));
    X[6] = *(uint64_t*)(((SP + 128)) + 8);
    *(uint64_t*)((X[2] + 16)) = X[0];
    goto loc_480c;
loc_5950:
    X[2] = (uint64_t)(X[21] + 2056);
    X[25] = (uint64_t)(0);
    X[1] = *(uint64_t*)((X[6] + -8));
    X[0] = *(uint64_t*)((X[2] + 24));
    *(uint64_t*)((SP + 128)) = X[2];
    *(uint64_t*)(((SP + 128)) + 8) = X[6];
    fn_a020();
    X[2] = *(uint64_t*)((SP + 128));
    X[6] = *(uint64_t*)(((SP + 128)) + 8);
    *(uint64_t*)((X[2] + 24)) = X[0];
    goto loc_480c;
loc_5974:
    X[2] = *(uint64_t*)((X[6] + -8));
    X[1] = (uint64_t)(0);
    X[0] = (uint32_t)(260);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9b00();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5994:
    X[0] = *(uint64_t*)((X[6] + -48));
    *(uint64_t*)((SP + 128)) = X[6];
    X[1] = *(uint64_t*)((X[6] + -24));
    X[2] = *(uint64_t*)((X[6] + -8));
    fn_9f60();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_59b4:
    X[0] = *(uint64_t*)(X[6]);
    X[25] = *(uint64_t*)((X[6] + -24));
    *(uint64_t*)((SP + 128)) = X[0];
    *(uint64_t*)(((SP + 128)) + 8) = X[6];
    fn_9e48();
    X[2] = (uint64_t)(0);
    X[1] = (uint64_t)(X[0]);
    X[0] = (uint32_t)(322);
    fn_9b00();
    X[1] = *(uint64_t*)((SP + 128));
    X[2] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[25]);
    fn_9f60();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 136));
    goto loc_480c;
loc_59f0:
    X[1] = *(uint64_t*)((X[6] + -24));
    X[0] = (uint32_t)(260);
    X[2] = *(uint64_t*)((X[6] + -8));
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9b00();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5a10:
    X[1] = *(uint64_t*)((X[6] + -24));
    X[2] = *(uint64_t*)(((X[6] + -24)) + 8);
    X[0] = (uint32_t)(303);
    X[3] = *(uint64_t*)(X[6]);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9b64();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5a30:
    X[1] = (uint64_t)(0);
    X[0] = (uint32_t)(298);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9aa0();
    X[6] = *(uint64_t*)((SP + 128));
    X[25] = (uint64_t)(X[0]);
    goto loc_480c;
loc_5a4c:
    X[1] = *(uint64_t*)((X[6] + -8));
    X[0] = (uint32_t)(298);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9aa0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5a68:
    X[1] = *(uint64_t*)((X[6] + -16));
    X[25] = *(uint64_t*)((X[6] + -48));
    X[0] = *(uint32_t*)((X[1] + 20));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 289, ((uint32_t)X[0]) - (289));
    if (COND_gt()) goto loc_6318;
    SET_FLAGS_SUB32(((uint32_t)X[0]), 283, ((uint32_t)X[0]) - (283));
    if (COND_gt()) goto loc_5a90;
    X[0] = (uint32_t)(((uint32_t)X[0]) - 281);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_hi()) goto loc_6320;
loc_5a90:
    X[2] = (uint64_t)(X[1]);
    X[0] = (uint32_t)(297);
    X[1] = (uint64_t)(X[25]);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9b00();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5ab0:
    X[1] = *(uint64_t*)((X[6] + -8));
    X[2] = *(uint64_t*)(((X[6] + -8)) + 8);
    X[3] = (uint64_t)(0);
    X[0] = (uint32_t)(303);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9b64();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5ad0:
    X[25] = *(uint64_t*)((X[6] + -8));
    goto loc_480c;
loc_5ad8:
    X[0] = (uint64_t)(0x16000);
    X[0] = (uint64_t)(X[0] + 3640);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_c380();
    X[6] = *(uint64_t*)((SP + 128));
    X[0] = (uint32_t)(304);
    X[1] = *(uint64_t*)((X[6] + -24));
    X[2] = *(uint64_t*)((X[6] + -8));
    fn_9ca0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5b08:
    X[1] = *(uint64_t*)((X[6] + -24));
    X[0] = (uint32_t)(304);
    X[2] = *(uint64_t*)((X[6] + -8));
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9ca0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5b28:
    X[3] = (uint64_t)(0);
    X[2] = (uint64_t)(0);
    X[1] = (uint64_t)(0);
    X[0] = (uint32_t)(339);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9d04();
    X[6] = *(uint64_t*)((SP + 128));
    X[25] = (uint64_t)(X[0]);
    goto loc_480c;
loc_5b4c:
    X[1] = *(uint64_t*)(X[6]);
    X[3] = (uint64_t)(0);
    X[2] = (uint64_t)(0);
    X[0] = (uint32_t)(339);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9d04();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5b70:
    X[0] = *(uint32_t*)((X[6] + -8));
    *(uint64_t*)((SP + 128)) = X[6];
    fn_a200();
    X[2] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    X[1] = (uint64_t)(0);
    X[0] = (uint32_t)(339);
    X[3] = *(uint64_t*)(X[6]);
    fn_9d04();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5ba0:
    X[0] = *(uint32_t*)((X[6] + -8));
    X[25] = *(uint64_t*)((X[6] + -16));
    *(uint64_t*)((SP + 128)) = X[6];
    fn_a200();
    X[2] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    X[1] = (uint64_t)(X[25]);
    X[0] = (uint32_t)(339);
    X[3] = *(uint64_t*)(X[6]);
    fn_9d04();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5bd4:
    X[1] = *(uint64_t*)((X[6] + -8));
    X[0] = (uint32_t)(328);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9c48();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5bf0:
    X[1] = *(uint64_t*)((X[6] + -8));
    X[0] = (uint32_t)(330);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9c48();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5c0c:
    X[1] = *(uint64_t*)(X[6]);
    X[0] = (uint32_t)(329);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9c48();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5c28:
    X[1] = *(uint64_t*)(X[6]);
    X[0] = (uint32_t)(331);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9c48();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5c44:
    X[1] = *(uint64_t*)(X[6]);
    X[0] = (uint32_t)(294);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9c48();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5c60:
    X[0] = *(uint64_t*)((X[6] + -24));
    X[1] = (uint32_t)(2);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9de8();
    X[1] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    X[0] = (uint32_t)(335);
    X[2] = *(uint64_t*)((X[6] + -8));
    fn_9ca0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5c90:
    X[0] = *(uint64_t*)((X[6] + -16));
    X[1] = (uint32_t)(2);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9de8();
    X[1] = (uint64_t)(X[0]);
    X[2] = (uint64_t)(0);
    X[0] = (uint32_t)(335);
    fn_9ca0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5cbc:
    X[0] = *(uint32_t*)(X[6]);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_a200();
    X[25] = (uint64_t)(X[0]);
    fn_9e48();
    X[2] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(X[25]);
    X[0] = (uint32_t)(292);
    fn_9ca0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5cec:
    X[0] = *(uint32_t*)((X[6] + -24));
    *(uint64_t*)((SP + 128)) = X[6];
    fn_a200();
    X[1] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    X[0] = (uint32_t)(292);
    X[2] = *(uint64_t*)((X[6] + -8));
    fn_9ca0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5d18:
    X[0] = *(uint64_t*)(X[6]);
    X[1] = (uint32_t)(5);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9de8();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5d34:
    X[1] = *(uint64_t*)((X[6] + -8));
    *(uint64_t*)((SP + 128)) = X[6];
    X[0] = *(uint32_t*)((X[6] + -24));
    fn_9c48();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5d50:
    X[0] = *(uint64_t*)((X[6] + -8));
    *(uint64_t*)((SP + 128)) = X[6];
    X[25] = *(uint64_t*)((X[6] + -24));
    fn_9ee0();
    X[2] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(X[25]);
    X[4] = (uint64_t)(337);
    X[3] = (uint64_t)(0);
    X[0] = (uint32_t)(341);
    fn_9d70();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5d84:
    X[0] = *(uint64_t*)((X[6] + -24));
    *(uint64_t*)((SP + 128)) = X[6];
    X[25] = *(uint64_t*)((X[6] + -40));
    fn_9ee0();
    X[2] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    X[1] = (uint32_t)(1);
    *(uint64_t*)((SP + 144)) = X[6];
    X[10] = *(uint64_t*)((X[6] + -8));
    *(uint64_t*)((SP + 128)) = X[10];
    *(uint64_t*)(((SP + 128)) + 8) = X[2];
    X[0] = (uint64_t)(X[10]);
    fn_8eb0();
    X[3] = (uint64_t)(X[0]);
    X[2] = *(uint64_t*)((SP + 136));
    X[1] = (uint64_t)(X[25]);
    X[4] = (uint64_t)(338);
    X[0] = (uint32_t)(341);
    fn_9d70();
    X[25] = (uint64_t)(X[0]);
    X[10] = *(uint64_t*)((SP + 128));
    X[0] = (uint64_t)(X[10]);
    fn_plt_free();
    X[6] = *(uint64_t*)((SP + 144));
    goto loc_480c;
loc_5de4:
    X[0] = *(uint64_t*)((X[6] + -24));
    *(uint64_t*)((SP + 128)) = X[6];
    X[25] = *(uint64_t*)((X[6] + -40));
    fn_9ee0();
    X[2] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    X[1] = (uint64_t)(X[25]);
    X[4] = (uint64_t)(337);
    X[0] = (uint32_t)(341);
    X[3] = *(uint64_t*)((X[6] + -8));
    fn_9d70();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5e1c:
    X[0] = *(uint64_t*)(X[6]);
    X[1] = (uint32_t)(5);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9de8();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_5e38:
    X[10] = *(uint64_t*)((X[6] + -8));
    X[25] = *(uint64_t*)((X[6] + -24));
    X[1] = *(uint32_t*)(X[10]);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 1, ((uint32_t)X[1]) - (1));
    if (COND_eq()) goto loc_6438;
loc_5e4c:
    X[2] = (uint64_t)(X[25]);
    X[3] = (uint64_t)(X[10]);
    X[1] = (uint64_t)(1);
    X[0] = (uint32_t)(306);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_9d04();
    X[6] = *(uint64_t*)((SP + 128));
    X[25] = (uint64_t)(X[0]);
    goto loc_480c;
loc_5e70:
    X[10] = *(uint64_t*)((X[6] + -8));
    X[1] = (uint32_t)(1);
    X[25] = *(uint64_t*)((X[6] + -24));
    X[0] = (uint64_t)(X[10]);
    *(uint64_t*)((SP + 128)) = X[10];
    *(uint64_t*)(((SP + 128)) + 8) = X[6];
    fn_8eb0();
    X[2] = (uint64_t)(X[25]);
    X[3] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(0);
    X[0] = (uint32_t)(306);
    fn_9d04();
    X[10] = *(uint64_t*)((SP + 128));
    X[25] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[10]);
    fn_plt_free();
    X[6] = *(uint64_t*)((SP + 136));
    goto loc_480c;
loc_5eb4:
    X[25] = *(uint64_t*)((X[6] + -24));
    X[0] = *(uint32_t*)((X[6] + -40));
    *(uint32_t*)((SP + 128)) = (uint32_t)X[0];
    X[1] = *(uint32_t*)(X[25]);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 1, ((uint32_t)X[1]) - (1));
    if (COND_eq()) goto loc_637c;
loc_5ecc:
    X[3] = *(uint64_t*)((X[6] + -8));
    *(uint64_t*)((SP + 136)) = X[3];
    *(uint64_t*)(((SP + 136)) + 8) = X[6];
    fn_9e48();
    X[4] = (uint64_t)(X[0]);
    X[3] = *(uint64_t*)((SP + 136));
    X[2] = (uint64_t)(X[25]);
    X[0] = *(uint32_t*)((SP + 128));
    X[1] = (uint64_t)(1);
    fn_9d70();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 144));
    goto loc_480c;
loc_5efc:
    X[25] = *(uint64_t*)((X[6] + -24));
    X[1] = (uint32_t)(1);
    X[0] = *(uint32_t*)((X[6] + -40));
    *(uint32_t*)((SP + 128)) = (uint32_t)X[0];
    X[0] = (uint64_t)(X[25]);
    *(uint64_t*)((SP + 136)) = X[6];
    fn_8eb0();
    X[6] = *(uint64_t*)((SP + 136));
    *(uint64_t*)((SP + 152)) = X[6];
    X[3] = *(uint64_t*)((X[6] + -8));
    *(uint64_t*)((SP + 136)) = X[0];
    *(uint64_t*)(((SP + 136)) + 8) = X[3];
    fn_9e48();
    X[4] = (uint64_t)(X[0]);
    X[2] = *(uint64_t*)((SP + 136));
    X[3] = *(uint64_t*)(((SP + 136)) + 8);
    X[1] = (uint64_t)(0);
    X[0] = *(uint32_t*)((SP + 128));
    fn_9d70();
    X[1] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[25]);
    X[25] = (uint64_t)(X[1]);
    fn_plt_free();
    X[6] = *(uint64_t*)((SP + 152));
    goto loc_480c;
loc_5f58:
    SET_FLAGS_SUB32(((uint32_t)X[0]), 345, ((uint32_t)X[0]) - (345));
    if (COND_eq()) goto loc_54dc;
loc_5f60:
    X[2] = (uint64_t)(0x3f000);
    X[2] = *(uint64_t*)((X[2] + 3536));
    X[0] = (uint32_t)(289);
    *(uint64_t*)((SP + 128)) = X[6];
    X[2] = *(uint64_t*)(X[2]);
    fn_9ca0();
    X[1] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    X[25] = (uint64_t)(X[1]);
    goto loc_480c;
loc_5f88:
    SET_FLAGS_SUB32(((uint32_t)X[0]), 345, ((uint32_t)X[0]) - (345));
    if (COND_eq()) goto loc_556c;
loc_5f90:
    X[2] = (uint64_t)(0x3f000);
    X[2] = *(uint64_t*)((X[2] + 3536));
    X[0] = (uint32_t)(289);
    *(uint64_t*)((SP + 128)) = X[6];
    X[2] = *(uint64_t*)(X[2]);
    fn_9ca0();
    X[1] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    X[25] = (uint64_t)(X[1]);
    goto loc_480c;
loc_5fb8:
    SET_FLAGS_SUB32(((uint32_t)X[0]), 345, ((uint32_t)X[0]) - (345));
    if (COND_eq()) goto loc_4994;
loc_5fc0:
    X[2] = (uint64_t)(0x3f000);
    X[2] = *(uint64_t*)((X[2] + 3536));
    X[0] = (uint32_t)(289);
    *(uint64_t*)((SP + 128)) = X[6];
    X[2] = *(uint64_t*)(X[2]);
    fn_9ca0();
    X[1] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    X[25] = (uint64_t)(X[1]);
    goto loc_480c;
loc_5fe8:
    X[28] = (uint64_t)(X[26]);
    X[19] = (uint32_t)(0);
    goto loc_4874;
loc_5ff4:
    X[0] = (uint64_t)(0x16000);
    X[28] = (uint64_t)(X[26]);
    X[0] = (uint64_t)(X[0] + 3728);
    X[19] = (uint32_t)(2);
    fn_c4e0();
    goto loc_4874;
loc_600c:
    X[28] = (uint64_t)(X[25]);
    X[19] = (uint32_t)(1);
    goto loc_4880;
loc_6018:
    X[0] = (uint64_t)(0x16000);
    X[0] = (uint64_t)(X[0] + 3368);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_c380();
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_6030:
    SET_FLAGS_SUB32(((uint32_t)X[0]), 345, ((uint32_t)X[0]) - (345));
    if (COND_eq()) goto loc_5454;
loc_6038:
    X[2] = (uint64_t)(0x3f000);
    X[2] = *(uint64_t*)((X[2] + 3536));
    X[0] = (uint32_t)(289);
    *(uint64_t*)((SP + 128)) = X[6];
    X[2] = *(uint64_t*)(X[2]);
    fn_9ca0();
    X[1] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_5454;
loc_605c:
    SET_FLAGS_SUB32(((uint32_t)X[0]), 345, ((uint32_t)X[0]) - (345));
    if (COND_eq()) goto loc_4b0c;
loc_6064:
    X[2] = (uint64_t)(0x3f000);
    X[2] = *(uint64_t*)((X[2] + 3536));
    X[0] = (uint32_t)(289);
    *(uint64_t*)((SP + 128)) = X[6];
    X[2] = *(uint64_t*)(X[2]);
    fn_9ca0();
    X[1] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_4b0c;
loc_6088:
    SET_FLAGS_SUB32(((uint32_t)X[0]), 345, ((uint32_t)X[0]) - (345));
    if (COND_eq()) goto loc_4ac8;
loc_6090:
    X[2] = (uint64_t)(0x3f000);
    X[2] = *(uint64_t*)((X[2] + 3536));
    X[0] = (uint32_t)(289);
    *(uint64_t*)((SP + 128)) = X[6];
    X[2] = *(uint64_t*)(X[2]);
    fn_9ca0();
    X[1] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_4ac8;
loc_60b4:
    SET_FLAGS_SUB32(((uint32_t)X[0]), 345, ((uint32_t)X[0]) - (345));
    if (COND_eq()) goto loc_56d0;
loc_60bc:
    X[2] = (uint64_t)(0x3f000);
    X[2] = *(uint64_t*)((X[2] + 3536));
    X[0] = (uint32_t)(289);
    *(uint64_t*)((SP + 128)) = X[6];
    X[2] = *(uint64_t*)(X[2]);
    fn_9ca0();
    X[1] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_56d0;
loc_60e0:
    SET_FLAGS_SUB32(((uint32_t)X[0]), 345, ((uint32_t)X[0]) - (345));
    if (COND_eq()) goto loc_5410;
loc_60e8:
    X[2] = (uint64_t)(0x3f000);
    X[2] = *(uint64_t*)((X[2] + 3536));
    X[0] = (uint32_t)(289);
    *(uint64_t*)((SP + 128)) = X[6];
    X[2] = *(uint64_t*)(X[2]);
    fn_9ca0();
    X[1] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_5410;
loc_610c:
    SET_FLAGS_SUB32(((uint32_t)X[0]), 345, ((uint32_t)X[0]) - (345));
    if (COND_eq()) goto loc_53ec;
loc_6114:
    X[2] = (uint64_t)(0x3f000);
    X[2] = *(uint64_t*)((X[2] + 3536));
    X[1] = (uint64_t)(X[25]);
    X[0] = (uint32_t)(289);
    *(uint64_t*)((SP + 128)) = X[6];
    X[2] = *(uint64_t*)(X[2]);
    fn_9ca0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_53ec;
loc_613c:
    SET_FLAGS_SUB32(((uint32_t)X[0]), 345, ((uint32_t)X[0]) - (345));
    if (COND_eq()) goto loc_53a8;
loc_6144:
    X[2] = (uint64_t)(0x3f000);
    X[2] = *(uint64_t*)((X[2] + 3536));
    X[0] = (uint32_t)(289);
    *(uint64_t*)((SP + 128)) = X[6];
    X[2] = *(uint64_t*)(X[2]);
    fn_9ca0();
    X[1] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_53a8;
loc_6168:
    SET_FLAGS_SUB32(((uint32_t)X[0]), 345, ((uint32_t)X[0]) - (345));
    if (COND_eq()) goto loc_5384;
loc_6170:
    X[2] = (uint64_t)(0x3f000);
    X[2] = *(uint64_t*)((X[2] + 3536));
    X[1] = (uint64_t)(X[25]);
    X[0] = (uint32_t)(289);
    *(uint64_t*)((SP + 128)) = X[6];
    X[2] = *(uint64_t*)(X[2]);
    fn_9ca0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_5384;
loc_6198:
    X[1] = *(uint64_t*)((X[6] + -16));
    X[0] = *(uint32_t*)((X[6] + -8));
    X[25] = *(uint32_t*)((X[6] + -24));
    *(uint64_t*)((SP + 128)) = X[6];
    *(uint64_t*)(((SP + 128)) + 8) = X[1];
    fn_a200();
    X[2] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    X[1] = *(uint64_t*)(((SP + 128)) + 8);
    X[0] = (uint32_t)(((uint32_t)X[25]));
    X[3] = *(uint64_t*)(X[6]);
    fn_9b64();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_61cc:
    SET_FLAGS_SUB32(((uint32_t)X[0]), 345, ((uint32_t)X[0]) - (345));
    if (COND_eq()) goto loc_4a34;
loc_61d4:
    X[2] = (uint64_t)(0x3f000);
    X[2] = *(uint64_t*)((X[2] + 3536));
    X[0] = (uint32_t)(289);
    *(uint64_t*)((SP + 128)) = X[6];
    X[2] = *(uint64_t*)(X[2]);
    fn_9ca0();
    X[1] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_4a34;
loc_61f8:
    SET_FLAGS_SUB32(((uint32_t)X[0]), 345, ((uint32_t)X[0]) - (345));
    if (COND_eq()) goto loc_4aa4;
loc_6200:
    X[2] = (uint64_t)(0x3f000);
    X[2] = *(uint64_t*)((X[2] + 3536));
    X[1] = (uint64_t)(X[25]);
    X[0] = (uint32_t)(289);
    *(uint64_t*)((SP + 128)) = X[6];
    X[2] = *(uint64_t*)(X[2]);
    fn_9ca0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_4aa4;
loc_6228:
    SET_FLAGS_SUB32(((uint32_t)X[0]), 345, ((uint32_t)X[0]) - (345));
    if (COND_eq()) goto loc_51b4;
loc_6230:
    X[2] = (uint64_t)(0x3f000);
    X[2] = *(uint64_t*)((X[2] + 3536));
    X[0] = (uint32_t)(289);
    *(uint64_t*)((SP + 128)) = X[6];
    X[2] = *(uint64_t*)(X[2]);
    fn_9ca0();
    X[1] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_51b4;
loc_6254:
    SET_FLAGS_SUB32(((uint32_t)X[0]), 345, ((uint32_t)X[0]) - (345));
    if (COND_eq()) goto loc_5190;
loc_625c:
    X[2] = (uint64_t)(0x3f000);
    X[2] = *(uint64_t*)((X[2] + 3536));
    X[1] = (uint64_t)(X[25]);
    X[0] = (uint32_t)(289);
    *(uint64_t*)((SP + 128)) = X[6];
    X[2] = *(uint64_t*)(X[2]);
    fn_9ca0();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_5190;
loc_6284:
    SET_FLAGS_SUB32(((uint32_t)X[0]), 345, ((uint32_t)X[0]) - (345));
    if (COND_eq()) goto loc_4e58;
loc_628c:
    X[2] = (uint64_t)(0x3f000);
    X[2] = *(uint64_t*)((X[2] + 3536));
    X[0] = (uint32_t)(289);
    *(uint64_t*)((SP + 128)) = X[6];
    X[2] = *(uint64_t*)(X[2]);
    fn_9ca0();
    X[1] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_4e58;
loc_62b0:
    X[1] = *(uint64_t*)((X[6] + -16));
    X[0] = *(uint32_t*)((X[6] + -8));
    X[25] = *(uint32_t*)((X[6] + -24));
    *(uint64_t*)((SP + 128)) = X[6];
    *(uint64_t*)(((SP + 128)) + 8) = X[1];
    fn_a200();
    X[2] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    X[1] = *(uint64_t*)(((SP + 128)) + 8);
    X[0] = (uint32_t)(((uint32_t)X[25]));
    X[3] = *(uint64_t*)(X[6]);
    fn_9b64();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_62e4:
    X[1] = *(uint64_t*)((X[6] + -16));
    X[0] = *(uint32_t*)((X[6] + -8));
    X[25] = *(uint32_t*)((X[6] + -24));
    *(uint64_t*)((SP + 128)) = X[6];
    *(uint64_t*)(((SP + 128)) + 8) = X[1];
    fn_a200();
    X[2] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    X[1] = *(uint64_t*)(((SP + 128)) + 8);
    X[0] = (uint32_t)(((uint32_t)X[25]));
    X[3] = *(uint64_t*)(X[6]);
    fn_9b64();
    X[25] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_6318:
    SET_FLAGS_SUB32(((uint32_t)X[0]), 345, ((uint32_t)X[0]) - (345));
    if (COND_eq()) goto loc_5a90;
loc_6320:
    X[2] = (uint64_t)(0x3f000);
    X[2] = *(uint64_t*)((X[2] + 3536));
    X[0] = (uint32_t)(289);
    *(uint64_t*)((SP + 128)) = X[6];
    X[2] = *(uint64_t*)(X[2]);
    fn_9ca0();
    X[1] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_5a90;
loc_6344:
    X[0] = (uint64_t)(0x16000);
    X[0] = (uint64_t)(X[0] + 3320);
    *(uint64_t*)((SP + 128)) = X[2];
    *(uint64_t*)(((SP + 128)) + 8) = X[6];
    fn_c380();
    X[2] = *(uint64_t*)((SP + 128));
    X[6] = *(uint64_t*)(((SP + 128)) + 8);
    X[1] = *(uint64_t*)((X[2] + 8));
    goto loc_54f8;
loc_6360:
    X[0] = (uint64_t)(0x16000);
    X[0] = (uint64_t)(X[0] + 3288);
    *(uint64_t*)((SP + 128)) = X[2];
    *(uint64_t*)(((SP + 128)) + 8) = X[6];
    fn_c380();
    X[2] = *(uint64_t*)((SP + 128));
    X[6] = *(uint64_t*)(((SP + 128)) + 8);
    X[1] = *(uint64_t*)((X[2] + 8));
    goto loc_54f8;
loc_637c:
    X[0] = *(uint64_t*)((X[25] + 24));
    X[2] = *(uint8_t*)((X[0] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[2]), 5, ((uint32_t)X[2]) - (5));
    if (COND_ne()) goto loc_5ecc;
    X[0] = *(uint64_t*)((X[0] + 16));
    *(uint64_t*)((SP + 136)) = X[6];
    fn_8eb0();
    X[6] = *(uint64_t*)((SP + 136));
    *(uint64_t*)((SP + 152)) = X[6];
    X[3] = *(uint64_t*)((X[6] + -8));
    *(uint64_t*)((SP + 136)) = X[0];
    *(uint64_t*)(((SP + 136)) + 8) = X[3];
    fn_9e48();
    X[4] = (uint64_t)(X[0]);
    X[2] = *(uint64_t*)((SP + 136));
    X[3] = *(uint64_t*)(((SP + 136)) + 8);
    X[1] = (uint64_t)(0);
    X[0] = *(uint32_t*)((SP + 128));
    fn_9d70();
    X[1] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[25]);
    X[25] = (uint64_t)(X[1]);
    fn_plt_free();
    X[6] = *(uint64_t*)((SP + 152));
    goto loc_480c;
loc_63d8:
    X[0] = (uint64_t)(0x16000);
    X[0] = (uint64_t)(X[0] + 3600);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_c380();
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_58a4;
loc_63f0:
    X[0] = (uint64_t)(0x16000);
    X[0] = (uint64_t)(X[0] + 3520);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_c380();
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_5910;
loc_6408:
    X[0] = (uint64_t)(0x16000);
    X[0] = (uint64_t)(X[0] + 3488);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_c380();
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_4c24;
loc_6420:
    X[0] = (uint64_t)(0x16000);
    X[0] = (uint64_t)(X[0] + 3560);
    *(uint64_t*)((SP + 128)) = X[6];
    fn_c380();
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_58cc;
loc_6438:
    X[0] = *(uint64_t*)((X[10] + 24));
    X[3] = *(uint8_t*)((X[0] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[3]), 5, ((uint32_t)X[3]) - (5));
    if (COND_ne()) goto loc_5e4c;
    X[0] = *(uint64_t*)((X[0] + 16));
    *(uint64_t*)((SP + 128)) = X[10];
    *(uint64_t*)(((SP + 128)) + 8) = X[6];
    fn_8eb0();
    X[3] = (uint64_t)(X[0]);
    X[2] = (uint64_t)(X[25]);
    X[1] = (uint64_t)(0);
    X[0] = (uint32_t)(306);
    fn_9d04();
    X[10] = *(uint64_t*)((SP + 128));
    X[25] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[10]);
    fn_plt_free();
    X[6] = *(uint64_t*)((SP + 136));
    goto loc_480c;
loc_6480:
    X[0] = *(uint64_t*)((X[10] + 24));
    X[1] = *(uint8_t*)((X[0] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 5, ((uint32_t)X[1]) - (5));
    if (COND_ne()) goto loc_5040;
    X[0] = *(uint64_t*)((X[0] + 16));
    X[1] = (uint32_t)(0);
    *(uint64_t*)((SP + 128)) = X[10];
    *(uint64_t*)(((SP + 128)) + 8) = X[6];
    *(uint64_t*)((SP + 144)) = X[2];
    fn_8eb0();
    X[2] = *(uint64_t*)((SP + 144));
    X[3] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(0);
    X[0] = (uint32_t)(((uint32_t)X[25]));
    fn_9d04();
    X[25] = (uint64_t)(X[0]);
    X[10] = *(uint64_t*)((SP + 128));
    X[0] = (uint64_t)(X[10]);
    fn_plt_free();
    X[6] = *(uint64_t*)((SP + 136));
    goto loc_480c;
loc_64d0:
    X[0] = *(uint64_t*)((X[10] + 24));
    X[1] = *(uint8_t*)((X[0] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 5, ((uint32_t)X[1]) - (5));
    if (COND_ne()) goto loc_4c78;
    X[0] = *(uint64_t*)((X[0] + 16));
    X[1] = (uint32_t)(0);
    *(uint64_t*)((SP + 128)) = X[2];
    *(uint64_t*)(((SP + 128)) + 8) = X[10];
    *(uint64_t*)((SP + 144)) = X[6];
    fn_8eb0();
    X[2] = *(uint64_t*)((SP + 128));
    X[3] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(0);
    X[0] = (uint32_t)(((uint32_t)X[25]));
    fn_9d04();
    X[25] = (uint64_t)(X[0]);
    X[10] = *(uint64_t*)((SP + 136));
    X[0] = (uint64_t)(X[10]);
    fn_plt_free();
    X[6] = *(uint64_t*)((SP + 144));
    goto loc_480c;
loc_6520:
    X[0] = *(uint64_t*)((X[10] + 24));
    X[2] = *(uint8_t*)((X[0] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[2]), 5, ((uint32_t)X[2]) - (5));
    if (COND_ne()) goto loc_4d20;
    X[0] = *(uint64_t*)((X[0] + 16));
    *(uint64_t*)((SP + 128)) = X[6];
    *(uint64_t*)(((SP + 128)) + 8) = X[10];
    fn_8eb0();
    X[2] = (uint64_t)(X[0]);
    X[6] = *(uint64_t*)((SP + 128));
    X[0] = (uint32_t)(((uint32_t)X[25]));
    X[1] = (uint64_t)(0);
    X[3] = *(uint64_t*)((X[6] + -24));
    X[4] = *(uint64_t*)((X[6] + -8));
    fn_9d70();
    X[25] = (uint64_t)(X[0]);
    X[10] = *(uint64_t*)((SP + 136));
    X[0] = (uint64_t)(X[10]);
    fn_plt_free();
    X[6] = *(uint64_t*)((SP + 128));
    goto loc_480c;
loc_6570:
    X[0] = (uint64_t)(0x16000);
    X[0] = (uint64_t)(X[0] + 3320);
    *(uint64_t*)((SP + 128)) = X[2];
    *(uint64_t*)(((SP + 128)) + 8) = X[6];
    fn_c380();
    X[2] = *(uint64_t*)((SP + 128));
    X[6] = *(uint64_t*)(((SP + 128)) + 8);
    X[1] = *(uint64_t*)((X[2] + 8));
    goto loc_5588;
loc_658c:
    X[0] = (uint64_t)(0x16000);
    X[0] = (uint64_t)(X[0] + 3288);
    *(uint64_t*)((SP + 128)) = X[2];
    *(uint64_t*)(((SP + 128)) + 8) = X[6];
    fn_c380();
    X[2] = *(uint64_t*)((SP + 128));
    X[6] = *(uint64_t*)(((SP + 128)) + 8);
    X[1] = *(uint64_t*)((X[2] + 8));
    goto loc_5588;
}

/* Function setfname at 0x65a8 */
void fn_65a8(void) {
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    X[19] = (uint64_t)(X[0]);
    X[0] = *(uint32_t*)((X[0] + 32));
    X[1] = *(uint64_t*)((X[19] + 8));
    if (((((uint32_t)X[0]) >> 4) & 1) != 0) goto loc_6600;
    if (((((uint32_t)X[0]) >> 5) & 1) != 0) goto loc_65dc;
    X[0] = (uint64_t)(0x40000);
    X[19] = *(uint64_t*)((SP + 16));
    *(uint64_t*)((X[0] + 2096)) = X[1];
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_65dc:
    X[0] = (uint64_t)(0x16000);
    X[0] = (uint64_t)(X[0] + 3320);
    fn_c380();
    X[0] = (uint64_t)(0x40000);
    X[1] = *(uint64_t*)((X[19] + 8));
    *(uint64_t*)((X[0] + 2096)) = X[1];
    X[19] = *(uint64_t*)((SP + 16));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_6600:
    X[0] = (uint64_t)(0x16000);
    X[0] = (uint64_t)(X[0] + 3288);
    fn_c380();
    X[0] = (uint64_t)(0x40000);
    X[1] = *(uint64_t*)((X[19] + 8));
    *(uint64_t*)((X[0] + 2096)) = X[1];
    X[19] = *(uint64_t*)((SP + 16));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
}

/* Function constnode at 0x6624 */
void fn_6624(void) {
    X[1] = *(uint32_t*)(X[0]);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 1, ((uint32_t)X[1]) - (1));
    if (COND_eq()) goto loc_6638;
    X[0] = (uint32_t)(0);
    return;
loc_6638:
    X[0] = *(uint64_t*)((X[0] + 24));
    X[0] = *(uint8_t*)((X[0] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 5, ((uint32_t)X[0]) - (5));
    X[0] = (uint32_t)(COND_eq() ? 1 : 0);
    return;
}

/* Function strnode at 0x664c */
void fn_664c(void) {
    X[0] = *(uint64_t*)((X[0] + 24));
    X[0] = *(uint64_t*)((X[0] + 16));
    return;
    /* nop */
    /* nop */
}

/* Function notnull at 0x6660 */
void fn_6660(void) {
    X[1] = *(uint32_t*)((X[0] + 20));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 289, ((uint32_t)X[1]) - (289));
    if (COND_gt()) goto loc_6684;
    SET_FLAGS_SUB32(((uint32_t)X[1]), 283, ((uint32_t)X[1]) - (283));
    if (COND_gt()) goto loc_6680;
    X[1] = (uint32_t)(((uint32_t)X[1]) - 281);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 1, ((uint32_t)X[1]) - (1));
    if (COND_hi()) goto loc_668c;
loc_6680:
    return;
loc_6684:
    SET_FLAGS_SUB32(((uint32_t)X[1]), 345, ((uint32_t)X[1]) - (345));
    if (COND_eq()) goto loc_6680;
loc_668c:
    X[2] = (uint64_t)(0x3f000);
    X[2] = *(uint64_t*)((X[2] + 3536));
    X[1] = (uint64_t)(X[0]);
    X[0] = (uint32_t)(289);
    X[2] = *(uint64_t*)(X[2]);
    fn_9ca0(); return;
}

/* Function checkdup at 0x66a4 */
void fn_66a4(void) {
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = *(uint64_t*)((X[1] + 8));
    if (X[0] == 0) goto loc_66f4;
    X[19] = (uint64_t)(X[0]);
    goto loc_66c8;
loc_66c0:
    X[19] = *(uint64_t*)((X[19] + 8));
    if (X[19] == 0) goto loc_66f4;
loc_66c8:
    X[1] = *(uint64_t*)((X[19] + 24));
    X[0] = (uint64_t)(X[20]);
    X[1] = *(uint64_t*)((X[1] + 8));
    fn_plt_strcmp();
    if (((uint32_t)X[0]) != 0) goto loc_66c0;
    X[1] = (uint64_t)(X[20]);
    X[0] = (uint64_t)(0x16000);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[0] = (uint64_t)(X[0] + 3688);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    fn_c380(); return;
loc_66f4:
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
}

/* Function entry_cmp at 0x6700 */
void fn_6700(void) {
    X[2] = *(uint32_t*)(X[0]);
    X[0] = *(uint32_t*)(X[1]);
    X[0] = (uint32_t)(((uint32_t)X[2]) - ((uint32_t)X[0]));
    return;
}

/* Function xisblank at 0x6710 */
void fn_6710(void) {
    SET_FLAGS_SUB32(((uint32_t)X[0]), 32, ((uint32_t)X[0]) - (32));
    if (COND_ne()) SET_FLAGS_SUB32(((uint32_t)X[0]), 9, ((uint32_t)X[0]) - (9));
    else { flag_N = (4 >> 3)&1; flag_Z = (4 >> 2)&1; flag_C = (4 >> 1)&1; flag_V = 4&1; }
    X[0] = (uint32_t)(COND_eq() ? 1 : 0);
    return;
}

/* Function freefa.part.0 at 0x6720 */
void fn_6720(void) {
    SP += -48;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint64_t)(X[0]);
    X[1] = *(uint32_t*)((X[0] + 32));
    X[0] = *(uint64_t*)(X[0]);
    *(uint64_t*)((SP + 32)) = X[21];
    SET_FLAGS_SUB32(((uint32_t)X[1]), 0, ((uint32_t)X[1]) - (0));
    if (COND_le()) goto loc_6778;
    X[20] = (uint64_t)(0);
    X[21] = (uint32_t)(0);
loc_674c:
    X[0] = (uint64_t)(X[0] + X[20]);
    X[21] = (uint32_t)(((uint32_t)X[21]) + 1);
    X[0] = *(uint64_t*)((X[0] + 16));
    fn_plt_free();
    X[0] = *(uint64_t*)(X[19]);
    X[1] = *(uint32_t*)((X[19] + 32));
    X[2] = (uint64_t)(X[0] + X[20]);
    X[20] = (uint64_t)(X[20] + 24);
    *(uint64_t*)((X[2] + 16)) = 0ULL;
    SET_FLAGS_SUB32(((uint32_t)X[21]), ((uint32_t)X[1]), ((uint32_t)X[21]) - (((uint32_t)X[1])));
    if (COND_lt()) goto loc_674c;
loc_6778:
    fn_plt_free();
    *(uint64_t*)(X[19]) = 0ULL;
    X[0] = *(uint32_t*)((X[19] + 48));
    if (((((uint32_t)X[0]) >> 31) & 1) != 0) goto loc_67b4;
    X[0] = *(uint64_t*)((X[19] + 24));
    X[20] = (uint64_t)(0);
loc_6790:
    X[21] = (X[20] & 0xffffffffULL) << 3;
    X[20] = (uint64_t)(X[20] + 1);
    X[0] = *(uint64_t*)((X[0] + X[21]));
    fn_plt_free();
    X[0] = *(uint64_t*)((X[19] + 24));
    X[1] = *(uint32_t*)((X[19] + 48));
    *(uint64_t*)((X[0] + X[21])) = 0ULL;
    SET_FLAGS_SUB32(((uint32_t)X[1]), ((uint32_t)X[20]), ((uint32_t)X[1]) - (((uint32_t)X[20])));
    if (COND_ge()) goto loc_6790;
loc_67b4:
    X[0] = *(uint32_t*)((X[19] + 52));
    X[20] = (uint64_t)(X[19] + 56);
    X[21] = (uint32_t)(0);
    if (((((uint32_t)X[0]) >> 31) & 1) == 0) goto loc_67dc;
    goto loc_6818;
loc_67c8:
    X[0] = *(uint32_t*)((X[19] + 52));
    X[21] = (uint32_t)(((uint32_t)X[21]) + 1);
    X[20] = (uint64_t)(X[20] + 24);
    SET_FLAGS_SUB32(((uint32_t)X[21]), ((uint32_t)X[0]), ((uint32_t)X[21]) - (((uint32_t)X[0])));
    if (COND_gt()) goto loc_6818;
loc_67dc:
    X[0] = *(uint64_t*)((X[20] + 16));
    fn_plt_free();
    *(uint64_t*)((X[20] + 16)) = 0ULL;
    X[0] = *(uint64_t*)(X[20]);
    X[0] = (uint64_t)(X[0] - 272);
    SET_FLAGS_SUB64(X[0], 1, X[0] - (1));
    if (COND_hi()) goto loc_67c8;
    X[0] = *(uint64_t*)((X[20] + 8));
    X[21] = (uint32_t)(((uint32_t)X[21]) + 1);
    X[20] = (uint64_t)(X[20] + 24);
    fn_plt_free();
    *(uint64_t*)((X[20] + -16)) = 0ULL;
    X[0] = *(uint32_t*)((X[19] + 52));
    SET_FLAGS_SUB32(((uint32_t)X[21]), ((uint32_t)X[0]), ((uint32_t)X[21]) - (((uint32_t)X[0])));
    if (COND_le()) goto loc_67dc;
loc_6818:
    X[0] = *(uint64_t*)((X[19] + 16));
    fn_plt_free();
    X[0] = *(uint64_t*)((X[19] + 8));
    fn_plt_free();
    X[0] = *(uint64_t*)((X[19] + 24));
    fn_plt_free();
    X[0] = *(uint64_t*)(X[19]);
    fn_plt_free();
    X[21] = *(uint64_t*)((SP + 32));
    X[0] = (uint64_t)(X[19]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    fn_plt_free(); return;
}

/* Function replace_repeat.isra.0 at 0x684c */
void fn_684c(void) {
    SP += -144;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 80)) = X[27];
    *(uint64_t*)(((SP + 80)) + 8) = X[28];
    X[27] = (uint64_t)(0x40000);
    X[28] = *(uint64_t*)((X[27] + 2128));
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    X[23] = (uint32_t)(((uint32_t)X[1]));
    *(uint32_t*)((SP + 136)) = (uint32_t)X[1];
    X[1] = (uint32_t)(((uint32_t)X[5]) - ((uint32_t)X[4]));
    X[24] = (uint32_t)(((uint32_t)X[6]));
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint32_t)(((uint32_t)X[4]));
    X[20] = (uint64_t)(X[2]);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[21] = (uint32_t)(((uint32_t)X[3]));
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    X[26] = (uint64_t)(X[0] - X[28]);
    X[22] = (uint32_t)(((uint32_t)X[26]));
    *(uint32_t*)((SP + 120)) = (uint32_t)X[1];
    *(uint64_t*)((SP + 128)) = X[0];
    fn_plt_strlen();
    X[0] = (uint32_t)(((uint32_t)X[0]) - ((uint32_t)X[23]));
    tmp_a = ((uint32_t)X[19]); tmp_b = 1;
    tmp_res = tmp_a - tmp_b;
    X[1] = (uint32_t)(tmp_res);
    SET_FLAGS_SUB32(tmp_a, tmp_b, tmp_res);
    *(uint32_t*)((SP + 124)) = (uint32_t)X[0];
    X[0] = (uint32_t)(((uint32_t)X[0]) + ((uint32_t)X[26]));
    X[1] = (uint32_t)(((uint32_t)X[0]) + ((uint32_t)X[1]) * ((uint32_t)X[21]));
    X[0] = (uint32_t)(COND_gt() ? ((uint32_t)X[1]) : ((uint32_t)X[0]));
    SET_FLAGS_SUB32(((uint32_t)X[24]), 1, ((uint32_t)X[24]) - (1));
    if (COND_eq()) goto loc_6a0c;
    SET_FLAGS_SUB32(((uint32_t)X[24]), 2, ((uint32_t)X[24]) - (2));
    if (COND_eq()) goto loc_69cc;
    SET_FLAGS_SUB32(((uint32_t)X[24]), 3, ((uint32_t)X[24]) - (3));
    if (COND_eq()) goto loc_6ab4;
loc_68d0:
    X[0] = (uint32_t)(((uint32_t)X[0]) + 1);
    X[0] = (int64_t)(int32_t)X[0];
    fn_plt_malloc();
    X[23] = (uint64_t)(X[0]);
    if (X[0] == 0) goto loc_69f8;
loc_68e4:
    X[1] = (int64_t)(int32_t)X[26];
    X[2] = (uint64_t)(X[1]);
    X[1] = (uint64_t)(X[28]);
    *(uint64_t*)((SP + 112)) = X[2];
    fn_plt_memcpy();
    SET_FLAGS_SUB32(((uint32_t)X[19]), 1, ((uint32_t)X[19]) - (1));
    if (COND_le()) goto loc_6b14;
loc_6900:
    X[25] = (int64_t)(int32_t)X[21];
    X[3] = (uint64_t)(X[23] + ((int64_t)(int32_t)((uint32_t)X[22])));
    X[26] = (uint32_t)(1);
loc_690c:
    X[0] = (uint64_t)(X[3]);
    X[2] = (uint64_t)(X[25]);
    X[1] = (uint64_t)(X[20]);
    X[26] = (uint32_t)(((uint32_t)X[26]) + 1);
    fn_plt_memcpy();
    X[3] = (uint64_t)(X[0] + X[25]);
    SET_FLAGS_SUB32(((uint32_t)X[19]), ((uint32_t)X[26]), ((uint32_t)X[19]) - (((uint32_t)X[26])));
    if (COND_gt()) goto loc_690c;
    X[19] = (uint32_t)(((uint32_t)X[19]) - 2);
    X[22] = (uint32_t)(((uint32_t)X[22]) + ((uint32_t)X[21]));
    X[22] = (uint32_t)(((uint32_t)X[22]) + ((uint32_t)X[19]) * ((uint32_t)X[21]));
    X[0] = (int64_t)(int32_t)X[22];
    SET_FLAGS_SUB32(((uint32_t)X[24]), 1, ((uint32_t)X[24]) - (1));
    if (COND_eq()) goto loc_6a14;
    X[1] = *(uint64_t*)((SP + 112));
    X[1] = (uint64_t)(X[23] + X[1]);
    *(uint64_t*)((SP + 104)) = X[1];
    SET_FLAGS_SUB32(((uint32_t)X[24]), 2, ((uint32_t)X[24]) - (2));
    if (COND_eq()) goto loc_6a38;
loc_6958:
    X[2] = *(uint64_t*)((SP + 128));
    X[0] = (uint64_t)(X[23] + X[0]);
    X[19] = *(uint32_t*)((SP + 124));
    X[1] = *(uint32_t*)((SP + 136));
    X[22] = (uint32_t)(((uint32_t)X[19]) + ((uint32_t)X[22]));
    X[1] = (uint64_t)(X[2] + ((int64_t)(int32_t)((uint32_t)X[1])));
    X[2] = (int64_t)(int32_t)X[19];
    fn_plt_memcpy();
    *(uint8_t*)((X[23] + ((int64_t)(int32_t)((uint32_t)X[22])))) = 0;
    X[0] = (uint64_t)(X[27] + 2128);
    X[0] = *(uint64_t*)((X[0] + 16));
    SET_FLAGS_SUB64(X[28], X[0], X[28] - (X[0]));
    if (COND_eq()) goto loc_6994;
    X[0] = (uint64_t)(X[28]);
    fn_plt_free();
loc_6994:
    X[1] = *(uint64_t*)((SP + 104));
    X[0] = (uint64_t)(X[27] + 2128);
    SET_FLAGS_SUB32(((uint32_t)X[24]), 3, ((uint32_t)X[24]) - (3));
    *(uint64_t*)((X[27] + 2128)) = X[23];
    X[21] = (uint64_t)(X[1] - ((int64_t)(int32_t)((uint32_t)X[21])));
    X[21] = (uint64_t)(COND_eq() ? X[21] : X[1]);
    *(uint64_t*)((X[0] + 24)) = X[21];
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    X[27] = *(uint64_t*)((SP + 80));
    X[28] = *(uint64_t*)(((SP + 80)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 144;
    return;
loc_69cc:
    X[2] = *(uint32_t*)((SP + 120));
    SET_FLAGS_SUB32(((uint32_t)X[19]), 0, ((uint32_t)X[19]) - (0));
    X[1] = (uint32_t)(COND_eq() ? 1 : 0);
    X[1] = (uint32_t)(((uint32_t)X[2]) - ((uint32_t)X[1]));
    X[1] = (uint32_t)(((uint32_t)X[2]) + ((uint32_t)X[1]) * ((uint32_t)X[21]));
    X[0] = (uint32_t)(((uint32_t)X[0]) + ((uint32_t)X[1]));
    X[0] = (uint32_t)(((uint32_t)X[0]) + 1);
    X[0] = (int64_t)(int32_t)X[0];
    fn_plt_malloc();
    X[23] = (uint64_t)(X[0]);
    if (X[0] != 0) goto loc_68e4;
loc_69f8:
    X[27] = (uint64_t)(X[27] + 2128);
    X[0] = (uint64_t)(0x16000);
    X[0] = (uint64_t)(X[0] + 3752);
    X[1] = *(uint64_t*)((X[27] + 8));
    fn_c6a0();
loc_6a0c:
    X[0] = (uint32_t)(((uint32_t)X[0]) + 1);
    goto loc_68d0;
loc_6a14:
    X[1] = *(uint64_t*)((SP + 112));
    X[0] = (uint64_t)(X[23] + X[0]);
    X[1] = (uint64_t)(X[23] + X[1]);
    *(uint64_t*)((SP + 104)) = X[1];
loc_6a24:
    X[22] = (uint32_t)(((uint32_t)X[22]) + 1);
    X[1] = (uint32_t)(43);
    *(uint8_t*)(X[0]) = (uint8_t)X[1];
    X[0] = (int64_t)(int32_t)X[22];
    goto loc_6958;
loc_6a38:
    *(uint64_t*)((SP + 140)) = 0ULL;
loc_6a3c:
    X[1] = *(uint32_t*)((SP + 120));
    X[19] = *(uint32_t*)((SP + 140));
    SET_FLAGS_SUB32(((uint32_t)X[1]), ((uint32_t)X[19]), ((uint32_t)X[1]) - (((uint32_t)X[19])));
    if (COND_le()) goto loc_6958;
    X[26] = (int64_t)(int32_t)X[21];
    X[3] = (uint64_t)(X[23] + ((int64_t)(int32_t)((uint32_t)X[22])));
    X[0] = (uint64_t)(X[26] + 1);
    X[25] = (uint32_t)(63);
    *(uint64_t*)((SP + 112)) = X[0];
loc_6a60:
    X[0] = (uint64_t)(X[3]);
    X[2] = (uint64_t)(X[26]);
    X[1] = (uint64_t)(X[20]);
    fn_plt_memcpy();
    X[3] = (uint64_t)(X[0]);
    *(uint8_t*)((X[0] + X[26])) = (uint8_t)X[25];
    X[0] = *(uint64_t*)((SP + 112));
    X[19] = (uint32_t)(((uint32_t)X[19]) + 1);
    X[3] = (uint64_t)(X[3] + X[0]);
    X[0] = *(uint32_t*)((SP + 120));
    SET_FLAGS_SUB32(((uint32_t)X[0]), ((uint32_t)X[19]), ((uint32_t)X[0]) - (((uint32_t)X[19])));
    if (COND_ne()) goto loc_6a60;
    X[1] = *(uint32_t*)((SP + 140));
    X[0] = (uint32_t)(((uint32_t)X[0]) - 1);
    X[22] = (uint32_t)(((uint32_t)X[21]) + ((uint32_t)X[22]));
    X[0] = (uint32_t)(((uint32_t)X[0]) - ((uint32_t)X[1]));
    X[22] = (uint32_t)(((uint32_t)X[22]) + 1);
    X[0] = (uint32_t)(((uint32_t)X[0]) + ((uint32_t)X[21]) * ((uint32_t)X[0]));
    X[22] = (uint32_t)(((uint32_t)X[0]) + ((uint32_t)X[22]));
    X[0] = (int64_t)(int32_t)X[22];
    goto loc_6958;
loc_6ab4:
    X[0] = (uint32_t)(((uint32_t)X[0]) + 3);
    X[0] = (int64_t)(int32_t)X[0];
    fn_plt_malloc();
    X[23] = (uint64_t)(X[0]);
    if (X[0] == 0) goto loc_69f8;
    X[1] = (int64_t)(int32_t)X[26];
    X[26] = (uint32_t)(((uint32_t)X[26]) - ((uint32_t)X[21]));
    X[2] = (uint64_t)(X[1]);
    X[1] = (uint64_t)(X[28]);
    *(uint64_t*)((SP + 112)) = X[2];
    fn_plt_memcpy();
    X[0] = (uint32_t)(((uint32_t)X[26]) + 1);
    X[2] = (uint32_t)(40);
    *(uint8_t*)((X[23] + ((int64_t)(int32_t)((uint32_t)X[26])))) = (uint8_t)X[2];
    X[1] = (uint32_t)(41);
    X[22] = (uint32_t)(((uint32_t)X[26]) + 2);
    *(uint8_t*)((X[23] + ((int64_t)(int32_t)((uint32_t)X[0])))) = (uint8_t)X[1];
    SET_FLAGS_SUB32(((uint32_t)X[19]), 1, ((uint32_t)X[19]) - (1));
    if (COND_gt()) goto loc_6900;
    X[0] = *(uint64_t*)((SP + 112));
    X[0] = (uint64_t)(X[23] + X[0]);
    *(uint64_t*)((SP + 104)) = X[0];
    X[0] = (int64_t)(int32_t)X[22];
    goto loc_6958;
loc_6b14:
    X[0] = *(uint64_t*)((SP + 112));
    X[0] = (uint64_t)(X[23] + X[0]);
    *(uint64_t*)((SP + 104)) = X[0];
    SET_FLAGS_SUB32(((uint32_t)X[24]), 1, ((uint32_t)X[24]) - (1));
    if (COND_eq()) goto loc_6a24;
    X[0] = *(uint64_t*)((SP + 112));
    SET_FLAGS_SUB32(((uint32_t)X[24]), 2, ((uint32_t)X[24]) - (2));
    if (COND_ne()) goto loc_6958;
    if (((uint32_t)X[19]) != 0) goto loc_6a38;
    X[1] = (uint32_t)(1);
    *(uint32_t*)((SP + 140)) = (uint32_t)X[1];
    X[1] = *(uint64_t*)((SP + 104));
    X[22] = (uint32_t)(((uint32_t)X[26]) + 1);
    X[0] = (uint32_t)(63);
    *(uint8_t*)(X[1]) = (uint8_t)X[0];
    X[0] = (int64_t)(int32_t)X[22];
    goto loc_6a3c;
    /* nop */
    /* nop */
}

/* Function get_gototab.isra.0 at 0x6b60 */
void fn_6b60(void) {
    X[3] = (uint32_t)(24);
    X[0] = X[0] + (int64_t)(int32_t)X[1] * (int64_t)(int32_t)X[3];
    X[0] = *(uint64_t*)((X[0] + 8));
    X[4] = *(uint64_t*)(((X[0] + 8)) + 8);
    if (X[0] == 0) goto loc_6bb8;
loc_6b70:
    X[3] = (uint64_t)(X[0] >> 1);
    X[0] = (uint64_t)(X[0] - 1);
    X[1] = (uint64_t)(X[3] << 3);
    X[5] = (uint64_t)(X[4] + (X[3] << 3));
    X[0] = (uint64_t)(X[0] >> 1);
    X[1] = *(uint32_t*)((X[4] + X[1]));
    X[1] = (uint32_t)(((uint32_t)X[2]) - ((uint32_t)X[1]));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 0, ((uint32_t)X[1]) - (0));
    if (((uint32_t)X[1]) == 0) goto loc_6bb0;
    if (COND_le()) goto loc_6ba4;
    X[4] = (uint64_t)(X[5] + 8);
    if (X[0] != 0) goto loc_6b70;
loc_6ba0:
    return;
loc_6ba4:
    X[0] = (uint64_t)(X[3]);
    if (X[0] != 0) goto loc_6b70;
    goto loc_6ba0;
loc_6bb0:
    X[0] = *(uint32_t*)((X[5] + 4));
    return;
loc_6bb8:
    X[0] = (uint32_t)(0);
    return;
}

/* Function penter at 0x6bc0 */
void fn_6bc0(void) {
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    X[1] = *(uint32_t*)((X[0] + 20));
    *(uint64_t*)((SP + 16)) = X[19];
    X[19] = (uint64_t)(X[0]);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 279, ((uint32_t)X[1]) - (279));
    if (COND_eq()) goto loc_6c4c;
    if (COND_gt()) goto loc_6c08;
    SET_FLAGS_SUB32(((uint32_t)X[1]), 275, ((uint32_t)X[1]) - (275));
    if (COND_eq()) goto loc_6c18;
    if (COND_le()) goto loc_6c40;
    X[0] = *(uint64_t*)((X[0] + 24));
    fn_6bc0();
    X[0] = *(uint64_t*)((X[19] + 24));
    *(uint64_t*)((X[0] + 8)) = X[19];
loc_6bfc:
    X[19] = *(uint64_t*)((SP + 16));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_6c08:
    SET_FLAGS_SUB32(((uint32_t)X[1]), 280, ((uint32_t)X[1]) - (280));
    if (COND_eq()) goto loc_6bfc;
    SET_FLAGS_SUB32(((uint32_t)X[1]), 344, ((uint32_t)X[1]) - (344));
    if (COND_ne()) goto loc_6c70;
loc_6c18:
    X[0] = *(uint64_t*)((X[19] + 24));
    fn_6bc0();
    X[0] = *(uint64_t*)((X[19] + 32));
    fn_6bc0();
    X[1] = *(uint64_t*)((X[19] + 24));
    X[0] = *(uint64_t*)(((X[19] + 24)) + 8);
    *(uint64_t*)((X[1] + 8)) = X[19];
    *(uint64_t*)((X[0] + 8)) = X[19];
    X[19] = *(uint64_t*)((SP + 16));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_6c40:
    X[0] = (uint32_t)(((uint32_t)X[1]) - 269);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 5, ((uint32_t)X[0]) - (5));
    if (COND_hi()) goto loc_6c70;
loc_6c4c:
    X[0] = (uint64_t)(0x40000);
    X[0] = (uint64_t)(X[0] + 2128);
    X[1] = *(uint32_t*)((X[0] + 32));
    *(uint32_t*)(X[19]) = (uint32_t)X[1];
    X[19] = *(uint64_t*)((SP + 16));
    X[1] = (uint32_t)(((uint32_t)X[1]) + 1);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    *(uint32_t*)((X[0] + 32)) = (uint32_t)X[1];
    return;
loc_6c70:
    X[0] = (uint64_t)(0x16000);
    X[0] = (uint64_t)(X[0] + 3792);
    fn_c6a0();
    /* nop */
}

/* Function freetr at 0x6c80 */
void fn_6c80(void) {
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    X[1] = *(uint32_t*)((X[0] + 20));
    *(uint64_t*)((SP + 16)) = X[19];
    X[19] = (uint64_t)(X[0]);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 279, ((uint32_t)X[1]) - (279));
    if (COND_eq()) goto loc_6cb8;
    if (COND_gt()) goto loc_6cc8;
    SET_FLAGS_SUB32(((uint32_t)X[1]), 275, ((uint32_t)X[1]) - (275));
    if (COND_eq()) goto loc_6cf0;
    if (COND_gt()) goto loc_6cd0;
    X[0] = (uint32_t)(((uint32_t)X[1]) - 269);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 5, ((uint32_t)X[0]) - (5));
    if (COND_hi()) goto loc_6d04;
loc_6cb8:
    X[0] = (uint64_t)(X[19]);
    X[19] = *(uint64_t*)((SP + 16));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    fn_plt_free(); return;
loc_6cc8:
    SET_FLAGS_SUB32(((uint32_t)X[1]), 280, ((uint32_t)X[1]) - (280));
    if (COND_ne()) goto loc_6ce8;
loc_6cd0:
    X[0] = *(uint64_t*)((X[19] + 24));
    fn_6c80();
loc_6cd8:
    X[0] = (uint64_t)(X[19]);
    X[19] = *(uint64_t*)((SP + 16));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    fn_plt_free(); return;
loc_6ce8:
    SET_FLAGS_SUB32(((uint32_t)X[1]), 344, ((uint32_t)X[1]) - (344));
    if (COND_ne()) goto loc_6d04;
loc_6cf0:
    X[0] = *(uint64_t*)((X[19] + 24));
    fn_6c80();
    X[0] = *(uint64_t*)((X[19] + 32));
    fn_6c80();
    goto loc_6cd8;
loc_6d04:
    X[0] = (uint64_t)(0x16000);
    X[0] = (uint64_t)(X[0] + 3832);
    fn_c6a0();
}

/* Function hexstr at 0x6d10 */
void fn_6d10(void) {
    SP += -48;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = *(uint64_t*)(X[0]);
    *(uint64_t*)((SP + 32)) = X[21];
    X[21] = (uint64_t)(X[0]);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 0, ((uint32_t)X[1]) - (0));
    if (COND_le()) goto loc_6dc8;
    X[20] = (uint32_t)(((uint32_t)X[1]));
    fn_plt___ctype_b_loc();
    X[7] = *(uint64_t*)(X[0]);
    X[6] = (uint64_t)(X[19] + ((int64_t)(int32_t)((uint32_t)X[20])));
    X[3] = (uint32_t)(0);
    goto loc_6d58;
loc_6d48:
    X[3] = (uint32_t)(((uint32_t)X[5]) - 48);
loc_6d4c:
    X[19] = (uint64_t)(X[19] + 1);
    SET_FLAGS_SUB64(X[19], X[6], X[19] - (X[6]));
    if (COND_eq()) goto loc_6da4;
loc_6d58:
    X[1] = *(uint8_t*)(X[19]);
    X[2] = (uint32_t)(((uint32_t)X[1]) - 97);
    X[4] = (X[1] & 0xffULL) << 1;
    X[5] = (uint32_t)(((uint32_t)X[1]) + (((uint32_t)X[3]) << 4));
    X[2] = (uint32_t)(((uint32_t)X[2]) & 255);
    X[4] = *(uint16_t*)((X[7] + X[4]));
    if (((((uint32_t)X[4]) >> 12) & 1) == 0) goto loc_6da4;
    if (((((uint32_t)X[4]) >> 11) & 1) != 0) goto loc_6d48;
    X[5] = (uint32_t)(((uint32_t)X[1]) - 65);
    X[4] = (uint32_t)(((uint32_t)X[1]) + (((uint32_t)X[3]) << 4));
    X[5] = (uint32_t)(((uint32_t)X[5]) & 255);
    X[4] = (uint32_t)(((uint32_t)X[4]) - 55);
    X[1] = (uint32_t)(((uint32_t)X[1]) + (((uint32_t)X[3]) << 4));
    SET_FLAGS_SUB32(((uint32_t)X[2]), 5, ((uint32_t)X[2]) - (5));
    if (COND_hi()) goto loc_6dbc;
    X[19] = (uint64_t)(X[19] + 1);
    X[3] = (uint32_t)(((uint32_t)X[1]) - 87);
    SET_FLAGS_SUB64(X[19], X[6], X[19] - (X[6]));
    if (COND_ne()) goto loc_6d58;
loc_6da4:
    *(uint64_t*)(X[21]) = X[19];
    X[0] = (uint32_t)(((uint32_t)X[3]));
    X[21] = *(uint64_t*)((SP + 32));
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_6dbc:
    SET_FLAGS_SUB32(((uint32_t)X[5]), 6, ((uint32_t)X[5]) - (6));
    X[3] = (uint32_t)(COND_cc() ? ((uint32_t)X[4]) : ((uint32_t)X[3]));
    goto loc_6d4c;
loc_6dc8:
    X[3] = (uint32_t)(0);
    goto loc_6da4;
}

/* Function quoted at 0x6dd0 */
void fn_6dd0(void) {
    SP += -48;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint64_t)(X[0]);
    *(uint64_t*)((SP + 32)) = X[21];
    X[21] = *(uint64_t*)(X[0]);
    X[19] = (uint64_t)(X[21]);
    X[0] = *(uint8_t*)(X[19]);
    X[19] += 1;
    X[1] = (uint32_t)(((uint32_t)X[0]) - 48);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 72, ((uint32_t)X[1]) - (72));
    if (COND_hi()) goto loc_6e18;
    X[2] = (uint64_t)(0x1e000);
    X[2] = (uint64_t)(X[2] + 696);
    X[2] = *(uint8_t*)((X[2] + ((uint64_t)(uint32_t)((uint32_t)X[1]))));
    X[3] = (uint64_t)(0x6e14);
    X[2] = (uint64_t)(X[3] + (((int64_t)(int8_t)((uint32_t)X[2])) << 2));
    switch ((uint32_t)X[1]) {
        case 0: goto loc_6e2c;
        case 1: goto loc_6e2c;
        case 2: goto loc_6e2c;
        case 3: goto loc_6e2c;
        case 4: goto loc_6e2c;
        case 5: goto loc_6e2c;
        case 6: goto loc_6e2c;
        case 7: goto loc_6e2c;
        case 8: goto loc_6e18;
        case 9: goto loc_6e18;
        case 10: goto loc_6e18;
        case 11: goto loc_6e18;
        case 12: goto loc_6e18;
        case 13: goto loc_6e18;
        case 14: goto loc_6e18;
        case 15: goto loc_6e18;
        case 16: goto loc_6e18;
        case 17: goto loc_6e18;
        case 18: goto loc_6e18;
        case 19: goto loc_6e18;
        case 20: goto loc_6e18;
        case 21: goto loc_6e18;
        case 22: goto loc_6e18;
        case 23: goto loc_6e18;
        case 24: goto loc_6e18;
        case 25: goto loc_6e18;
        case 26: goto loc_6e18;
        case 27: goto loc_6e18;
        case 28: goto loc_6e18;
        case 29: goto loc_6e18;
        case 30: goto loc_6e18;
        case 31: goto loc_6e18;
        case 32: goto loc_6e18;
        case 33: goto loc_6e18;
        case 34: goto loc_6e18;
        case 35: goto loc_6e18;
        case 36: goto loc_6e18;
        case 37: goto loc_6e18;
        case 38: goto loc_6e18;
        case 39: goto loc_6e18;
        case 40: goto loc_6e18;
        case 41: goto loc_6e18;
        case 42: goto loc_6e18;
        case 43: goto loc_6e18;
        case 44: goto loc_6e74;
        case 45: goto loc_6e18;
        case 46: goto loc_6e18;
        case 47: goto loc_6e18;
        case 48: goto loc_6e18;
        case 49: goto loc_6e7c;
        case 50: goto loc_6e84;
        case 51: goto loc_6e18;
        case 52: goto loc_6e18;
        case 53: goto loc_6e18;
        case 54: goto loc_6e8c;
        case 55: goto loc_6e18;
        case 56: goto loc_6e18;
        case 57: goto loc_6e18;
        case 58: goto loc_6e18;
        case 59: goto loc_6e18;
        case 60: goto loc_6e18;
        case 61: goto loc_6e18;
        case 62: goto loc_6e14;
        case 63: goto loc_6e18;
        case 64: goto loc_6e18;
        case 65: goto loc_6e18;
        case 66: goto loc_6e94;
        case 67: goto loc_6e18;
        case 68: goto loc_6f94;
        case 69: goto loc_6e9c;
        case 70: goto loc_6ef8;
        case 71: goto loc_6e18;
        case 72: goto loc_6f00;
        default: return;
    }
loc_6e14:
    X[0] = (uint32_t)(10);
loc_6e18:
    X[21] = *(uint64_t*)((SP + 32));
    *(uint64_t*)(X[20]) = X[19];
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_6e2c:
    X[2] = *(uint8_t*)((X[21] + 1));
    X[0] = (uint32_t)(((uint32_t)X[1]));
    X[1] = (uint32_t)(((uint32_t)X[2]) - 48);
    X[1] = (uint32_t)(((uint32_t)X[1]) & 255);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 7, ((uint32_t)X[1]) - (7));
    if (COND_hi()) goto loc_6e18;
    X[3] = *(uint8_t*)((X[21] + 2));
    X[2] = (uint32_t)(((uint32_t)X[2]) + (((uint32_t)X[0]) << 3));
    X[0] = (uint32_t)(((uint32_t)X[2]) - 48);
    X[19] = (uint64_t)(X[21] + 2);
    X[1] = (uint32_t)(((uint32_t)X[3]) - 48);
    X[1] = (uint32_t)(((uint32_t)X[1]) & 255);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 7, ((uint32_t)X[1]) - (7));
    if (COND_hi()) goto loc_6e18;
    X[3] = (uint32_t)(((uint32_t)X[3]) + (((uint32_t)X[0]) << 3));
    X[19] = (uint64_t)(X[21] + 3);
    X[0] = (uint32_t)(((uint32_t)X[3]) - 48);
    goto loc_6e18;
loc_6e74:
    X[0] = (uint32_t)(92);
    goto loc_6e18;
loc_6e7c:
    X[0] = (uint32_t)(7);
    goto loc_6e18;
loc_6e84:
    X[0] = (uint32_t)(8);
    goto loc_6e18;
loc_6e8c:
    X[0] = (uint32_t)(12);
    goto loc_6e18;
loc_6e94:
    X[0] = (uint32_t)(13);
    goto loc_6e18;
loc_6e9c:
    fn_plt___ctype_b_loc();
    X[1] = (uint64_t)(X[0]);
    X[21] = (uint64_t)(X[21] + 9);
    X[0] = (uint32_t)(0);
    X[3] = *(uint64_t*)(X[1]);
    goto loc_6ec8;
loc_6eb4:
    X[1] = (uint32_t)(((uint32_t)X[1]) + (((uint32_t)X[0]) << 4));
    X[0] = (uint32_t)(((uint32_t)X[1]) - 48);
loc_6ebc:
    X[19] = (uint64_t)(X[19] + 1);
    SET_FLAGS_SUB64(X[19], X[21], X[19] - (X[21]));
    if (COND_eq()) goto loc_6e18;
loc_6ec8:
    X[1] = *(uint8_t*)(X[19]);
    X[2] = (X[1] & 0xffULL) << 1;
    X[2] = *(uint16_t*)((X[3] + X[2]));
    if (((((uint32_t)X[2]) >> 12) & 1) == 0) goto loc_6e18;
    if (((((uint32_t)X[2]) >> 11) & 1) != 0) goto loc_6eb4;
    X[2] = (uint32_t)(((uint32_t)X[1]) - 97);
    X[2] = (uint32_t)(((uint32_t)X[2]) & 255);
    SET_FLAGS_SUB32(((uint32_t)X[2]), 5, ((uint32_t)X[2]) - (5));
    if (COND_hi()) goto loc_6f5c;
    X[1] = (uint32_t)(((uint32_t)X[1]) + (((uint32_t)X[0]) << 4));
    X[0] = (uint32_t)(((uint32_t)X[1]) - 87);
    goto loc_6ebc;
loc_6ef8:
    X[0] = (uint32_t)(11);
    goto loc_6e18;
loc_6f00:
    fn_plt___ctype_b_loc();
    X[1] = (uint64_t)(X[0]);
    X[21] = (uint64_t)(X[21] + 3);
    X[0] = (uint32_t)(0);
    X[3] = *(uint64_t*)(X[1]);
    goto loc_6f2c;
loc_6f18:
    X[1] = (uint32_t)(((uint32_t)X[1]) + (((uint32_t)X[0]) << 4));
    X[0] = (uint32_t)(((uint32_t)X[1]) - 48);
loc_6f20:
    X[19] = (uint64_t)(X[19] + 1);
    SET_FLAGS_SUB64(X[21], X[19], X[21] - (X[19]));
    if (COND_eq()) goto loc_6e18;
loc_6f2c:
    X[1] = *(uint8_t*)(X[19]);
    X[2] = (X[1] & 0xffULL) << 1;
    X[2] = *(uint16_t*)((X[3] + X[2]));
    if (((((uint32_t)X[2]) >> 12) & 1) == 0) goto loc_6e18;
    if (((((uint32_t)X[2]) >> 11) & 1) != 0) goto loc_6f18;
    X[2] = (uint32_t)(((uint32_t)X[1]) - 97);
    X[2] = (uint32_t)(((uint32_t)X[2]) & 255);
    SET_FLAGS_SUB32(((uint32_t)X[2]), 5, ((uint32_t)X[2]) - (5));
    if (COND_hi()) goto loc_6f78;
    X[1] = (uint32_t)(((uint32_t)X[1]) + (((uint32_t)X[0]) << 4));
    X[0] = (uint32_t)(((uint32_t)X[1]) - 87);
    goto loc_6f20;
loc_6f5c:
    X[2] = (uint32_t)(((uint32_t)X[1]) - 65);
    X[1] = (uint32_t)(((uint32_t)X[1]) + (((uint32_t)X[0]) << 4));
    X[2] = (uint32_t)(((uint32_t)X[2]) & 255);
    X[1] = (uint32_t)(((uint32_t)X[1]) - 55);
    SET_FLAGS_SUB32(((uint32_t)X[2]), 6, ((uint32_t)X[2]) - (6));
    X[0] = (uint32_t)(COND_cc() ? ((uint32_t)X[1]) : ((uint32_t)X[0]));
    goto loc_6ebc;
loc_6f78:
    X[2] = (uint32_t)(((uint32_t)X[1]) - 65);
    X[1] = (uint32_t)(((uint32_t)X[1]) + (((uint32_t)X[0]) << 4));
    X[2] = (uint32_t)(((uint32_t)X[2]) & 255);
    X[1] = (uint32_t)(((uint32_t)X[1]) - 55);
    SET_FLAGS_SUB32(((uint32_t)X[2]), 6, ((uint32_t)X[2]) - (6));
    X[0] = (uint32_t)(COND_cc() ? ((uint32_t)X[1]) : ((uint32_t)X[0]));
    goto loc_6f20;
loc_6f94:
    X[0] = (uint32_t)(9);
    goto loc_6e18;
    /* nop */
}

/* Function cclenter at 0x6fa0 */
void fn_6fa0(void) {
    SP += -112;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint64_t)(X[0]);
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    X[26] = (uint64_t)(0x40000);
    X[20] = (uint64_t)(X[26] + 2128);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[21] = *(uint64_t*)((X[20] + 40));
    *(uint64_t*)((SP + 104)) = X[0];
    if (X[21] == 0) goto loc_71a8;
loc_6fcc:
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    X[20] = (uint32_t)(0);
    X[23] = (uint64_t)(SP + 96);
    X[0] = *(uint8_t*)(X[19]);
    if (((uint32_t)X[0]) == 0) goto loc_71e8;
    X[22] = (uint64_t)(0x40000);
    X[24] = (uint64_t)(X[26] + 2128);
    X[22] = (uint64_t)(X[22] + 656);
    X[25] = (uint64_t)(SP + 104);
    goto loc_7010;
loc_6ff4:
    X[0] = (uint64_t)(X[21]);
    X[1] = *(uint32_t*)((SP + 96));
    X[20] = (uint32_t)(((uint32_t)X[20]) + 1);
    *(uint32_t*)(X[0]) = (uint32_t)X[1];
    X[0] += 4;
    X[21] = (uint64_t)(X[0]);
loc_7008:
    X[0] = *(uint8_t*)(X[19]);
    if (((uint32_t)X[0]) == 0) goto loc_70d0;
loc_7010:
    X[1] = (uint64_t)(X[19]);
    X[0] = (uint64_t)(X[23]);
    fn_f144();
    X[19] = (uint64_t)(X[19] + ((int64_t)(int32_t)((uint32_t)X[0])));
    X[1] = *(uint32_t*)((SP + 96));
    *(uint64_t*)((SP + 104)) = X[19];
    SET_FLAGS_SUB32(((uint32_t)X[1]), 92, ((uint32_t)X[1]) - (92));
    if (COND_eq()) goto loc_706c;
    SET_FLAGS_SUB32(((uint32_t)X[1]), 45, ((uint32_t)X[1]) - (45));
    if (COND_eq()) SET_FLAGS_SUB32(((uint32_t)X[20]), 0, ((uint32_t)X[20]) - (0));
    else { flag_N = (4 >> 3)&1; flag_Z = (4 >> 2)&1; flag_C = (4 >> 1)&1; flag_V = 4&1; }
    if (COND_gt()) goto loc_7080;
loc_703c:
    X[1] = *(uint32_t*)(X[22]);
    SET_FLAGS_SUB32(((uint32_t)X[1]), ((uint32_t)X[20]), ((uint32_t)X[1]) - (((uint32_t)X[20])));
    if (COND_gt()) goto loc_6ff4;
    X[0] = *(uint64_t*)((X[24] + 40));
    X[1] = (uint32_t)(((uint32_t)X[1]) << 1);
    *(uint32_t*)(X[22]) = (uint32_t)X[1];
    X[1] = ((int64_t)(int32_t)(X[1] << (32 - 32)) >> (32 - 32)) << 2;
    fn_plt_realloc();
    *(uint64_t*)((X[24] + 40)) = X[0];
    if (X[0] == 0) goto loc_7208;
    X[21] = (uint64_t)(X[0] + (((int64_t)(int32_t)((uint32_t)X[20])) << 2));
    goto loc_6ff4;
loc_706c:
    X[0] = (uint64_t)(X[25]);
    fn_6dd0();
    X[19] = *(uint64_t*)((SP + 104));
    *(uint32_t*)((SP + 96)) = (uint32_t)X[0];
    goto loc_703c;
loc_7080:
    X[2] = *(uint32_t*)((X[21] + -4));
    if (((uint32_t)X[2]) == 0) goto loc_703c;
    X[0] = *(uint8_t*)(X[19]);
    if (((uint32_t)X[0]) == 0) goto loc_703c;
    X[1] = (uint64_t)(X[19]);
    X[0] = (uint64_t)(SP + 100);
    *(uint32_t*)((SP + 96)) = (uint32_t)X[2];
    fn_f144();
    X[1] = *(uint32_t*)((SP + 100));
    X[19] = (uint64_t)(X[19] + ((int64_t)(int32_t)((uint32_t)X[0])));
    *(uint64_t*)((SP + 104)) = X[19];
    SET_FLAGS_SUB32(((uint32_t)X[1]), 92, ((uint32_t)X[1]) - (92));
    if (COND_eq()) goto loc_71d0;
loc_70b4:
    X[0] = *(uint32_t*)((SP + 96));
    SET_FLAGS_SUB32(((uint32_t)X[0]), ((uint32_t)X[1]), ((uint32_t)X[0]) - (((uint32_t)X[1])));
    if (COND_le()) goto loc_712c;
    X[0] = *(uint8_t*)(X[19]);
    X[21] = (uint64_t)(X[21] - 4);
    X[20] = (uint32_t)(((uint32_t)X[20]) - 1);
    if (((uint32_t)X[0]) != 0) goto loc_7010;
loc_70d0:
    X[26] = (uint64_t)(X[26] + 2128);
    *(uint64_t*)(X[21]) = 0ULL;
    X[1] = (uint64_t)(4);
    X[20] = *(uint64_t*)((X[26] + 40));
    X[21] = (uint64_t)(X[21] - X[20]);
    X[19] = (uint64_t)(((int64_t)X[21]) >> 2);
    X[19] = (uint64_t)(X[19] + 1);
    X[0] = (uint64_t)(X[19]);
    fn_plt_calloc();
    X[3] = (uint64_t)(X[0]);
    if (((X[21] >> 63) & 1) != 0) goto loc_7110;
loc_70fc:
    X[0] = (uint64_t)(X[3]);
    X[2] = (uint64_t)(X[19] << 2);
    X[1] = (uint64_t)(X[20]);
    fn_plt_memcpy();
    X[3] = (uint64_t)(X[0]);
loc_7110:
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[0] = (uint64_t)(X[3]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 112;
    return;
loc_712c:
    if (COND_ge()) goto loc_7008;
    *(uint64_t*)((SP + 80)) = X[27];
    *(uint64_t*)(((SP + 80)) + 8) = X[28];
    X[27] = (uint64_t)(0x40000);
    X[28] = (X[20] & 0xffffffffULL) << 2;
    X[27] = (uint64_t)(X[27] + 656);
loc_7140:
    X[1] = *(uint32_t*)(X[27]);
    X[0] = (uint64_t)(X[21]);
    SET_FLAGS_SUB32(((uint32_t)X[1]), ((uint32_t)X[20]), ((uint32_t)X[1]) - (((uint32_t)X[20])));
    if (COND_le()) goto loc_7180;
loc_7150:
    X[1] = *(uint32_t*)((SP + 96));
    X[21] = (uint64_t)(X[0]);
    X[20] = (uint32_t)(((uint32_t)X[20]) + 1);
    X[28] = (uint64_t)(X[28] + 4);
    X[0] = (uint32_t)(((uint32_t)X[1]) + 1);
    *(uint32_t*)((SP + 96)) = (uint32_t)X[0];
    *(uint32_t*)(X[21]) = (uint32_t)X[0];
    X[21] += 4;
    X[1] = *(uint32_t*)((SP + 100));
    SET_FLAGS_SUB32(((uint32_t)X[0]), ((uint32_t)X[1]), ((uint32_t)X[0]) - (((uint32_t)X[1])));
    if (COND_lt()) goto loc_7140;
    X[27] = *(uint64_t*)((SP + 80));
    X[28] = *(uint64_t*)(((SP + 80)) + 8);
    goto loc_7008;
loc_7180:
    X[21] = (uint64_t)(X[26] + 2128);
    X[1] = (uint32_t)(((uint32_t)X[1]) << 1);
    *(uint32_t*)(X[27]) = (uint32_t)X[1];
    X[1] = ((int64_t)(int32_t)(X[1] << (32 - 32)) >> (32 - 32)) << 2;
    X[0] = *(uint64_t*)((X[21] + 40));
    fn_plt_realloc();
    *(uint64_t*)((X[21] + 40)) = X[0];
    if (X[0] == 0) goto loc_720c;
    X[0] = (uint64_t)(X[0] + X[28]);
    goto loc_7150;
loc_71a8:
    *(uint64_t*)((SP + 80)) = X[27];
    *(uint64_t*)(((SP + 80)) + 8) = X[28];
    X[27] = (uint64_t)(0x40000);
    X[1] = (uint64_t)(4);
    X[0] = (int64_t)*(int32_t*)((X[27] + 656));
    fn_plt_calloc();
    *(uint64_t*)((X[20] + 40)) = X[0];
    X[21] = (uint64_t)(X[0]);
    if (X[0] == 0) goto loc_721c;
    X[27] = *(uint64_t*)((SP + 80));
    X[28] = *(uint64_t*)(((SP + 80)) + 8);
    goto loc_6fcc;
loc_71d0:
    X[0] = (uint64_t)(SP + 104);
    fn_6dd0();
    X[19] = *(uint64_t*)((SP + 104));
    X[1] = (uint32_t)(((uint32_t)X[0]));
    *(uint32_t*)((SP + 100)) = (uint32_t)X[0];
    goto loc_70b4;
loc_71e8:
    *(uint64_t*)(X[21]) = 0ULL;
    X[1] = (uint64_t)(4);
    X[0] = (uint64_t)(1);
    X[20] = (uint64_t)(X[21]);
    fn_plt_calloc();
    X[19] = (uint64_t)(1);
    X[3] = (uint64_t)(X[0]);
    goto loc_70fc;
loc_7208:
    *(uint64_t*)((SP + 80)) = X[27];
    *(uint64_t*)(((SP + 80)) + 8) = X[28];
loc_720c:
    X[0] = (uint64_t)(0x16000);
    X[1] = (uint64_t)(X[19]);
    X[0] = (uint64_t)(X[0] + 3920);
    fn_c6a0();
loc_721c:
    X[0] = (uint64_t)(0x16000);
    X[1] = (uint64_t)(X[19]);
    X[0] = (uint64_t)(X[0] + 3872);
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    fn_c6a0();
}

/* Function overflo at 0x7230 */
void fn_7230(void) {
    SP += -16;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[2] = (uint64_t)(0x16000);
    X[1] = (uint64_t)(X[0]);
    X[29] = (uint64_t)(SP);
    X[0] = (uint64_t)(X[2] + 3968);
    fn_c6a0();
}

/* Function resizesetvec at 0x7248 */
void fn_7248(void) {
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint64_t)(0x40000);
    X[1] = (uint64_t)(X[19] + 2128);
    X[20] = (uint64_t)(X[0]);
    X[2] = *(uint32_t*)((X[1] + 48));
    if (((uint32_t)X[2]) == 0) goto loc_72b8;
    X[2] = (uint32_t)(((uint32_t)X[2]) << 2);
    X[1] = ((int64_t)(int32_t)(X[2] << (32 - 32)) >> (32 - 32)) << 2;
loc_7270:
    X[19] = (uint64_t)(X[19] + 2128);
    X[0] = *(uint64_t*)((X[19] + 56));
    *(uint32_t*)((X[19] + 48)) = (uint32_t)X[2];
    fn_plt_realloc();
    X[1] = (uint64_t)(X[0]);
    X[0] = *(uint64_t*)((X[19] + 64));
    *(uint64_t*)((X[19] + 56)) = X[1];
    X[1] = (int64_t)*(int32_t*)((X[19] + 48));
    X[1] = (uint64_t)(X[1] << 2);
    fn_plt_realloc();
    X[1] = *(uint64_t*)((X[19] + 56));
    *(uint64_t*)((X[19] + 64)) = X[0];
    SET_FLAGS_SUB64(X[1], 0, X[1] - (0));
    if (COND_ne()) SET_FLAGS_SUB64(X[0], 0, X[0] - (0));
    else { flag_N = (4 >> 3)&1; flag_Z = (4 >> 2)&1; flag_C = (4 >> 1)&1; flag_V = 4&1; }
    if (COND_eq()) goto loc_72c4;
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_72b8:
    X[1] = (uint64_t)(88);
    X[2] = (uint32_t)(22);
    goto loc_7270;
loc_72c4:
    X[0] = (uint64_t)(X[20]);
    fn_7230();
}

/* Function resize_state.part.0 at 0x72cc */
void fn_72cc(void) {
    SP += -80;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[21] = (uint64_t)(X[0]);
    X[0] = *(uint64_t*)(X[0]);
    *(uint64_t*)((SP + 64)) = X[25];
    X[25] = (uint32_t)(((uint32_t)X[1]) + 11);
    X[1] = (uint32_t)(24);
    X[1] = (int64_t)(int32_t)X[25] * (int64_t)(int32_t)X[1];
    fn_plt_realloc();
    if (X[0] == 0) goto loc_73b4;
    X[1] = (uint64_t)(X[0]);
    X[19] = (int64_t)(int32_t)X[25];
    X[0] = *(uint64_t*)((X[21] + 8));
    *(uint64_t*)(X[21]) = X[1];
    X[1] = (uint64_t)(X[19]);
    fn_plt_realloc();
    X[1] = (uint64_t)(X[0]);
    if (X[0] == 0) goto loc_73b4;
    X[0] = *(uint64_t*)((X[21] + 24));
    *(uint64_t*)((X[21] + 8)) = X[1];
    X[1] = (uint64_t)(X[19] << 3);
    fn_plt_realloc();
    if (X[0] == 0) goto loc_73b4;
    X[19] = *(uint32_t*)((X[21] + 32));
    *(uint64_t*)((X[21] + 24)) = X[0];
    SET_FLAGS_SUB32(((uint32_t)X[25]), ((uint32_t)X[19]), ((uint32_t)X[25]) - (((uint32_t)X[19])));
    if (COND_le()) goto loc_739c;
    X[20] = (int64_t)(int32_t)X[19];
    X[19] = ((int64_t)(int32_t)(X[19] << (32 - 32)) >> (32 - 32)) << 3;
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
loc_734c:
    X[22] = (uint64_t)(X[19] + (X[19] << 1));
    X[23] = *(uint64_t*)(X[21]);
    X[1] = (uint64_t)(8);
    X[0] = (uint64_t)(1259);
    fn_plt_calloc();
    X[24] = (uint64_t)(X[23] + X[22]);
    *(uint64_t*)((X[24] + 16)) = X[0];
    if (X[0] == 0) goto loc_73b8;
    X[1] = (uint64_t)(0x1e000);
    X[0] = *(uint64_t*)((X[21] + 8));
    *(uint8_t*)((X[0] + X[20])) = 0;
    X[20] = (uint64_t)(X[20] + 1);
    X[0] = *(uint64_t*)((X[21] + 24));
    *(uint64_t*)((X[0] + X[19])) = 0ULL;
    X[19] = (uint64_t)(X[19] + 8);
    SET_FLAGS_SUB32(((uint32_t)X[25]), ((uint32_t)X[20]), ((uint32_t)X[25]) - (((uint32_t)X[20])));
    if (COND_gt()) goto loc_734c;
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
loc_739c:
    *(uint32_t*)((X[21] + 32)) = (uint32_t)X[25];
    X[25] = *(uint64_t*)((SP + 64));
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 80;
    return;
loc_73b4:
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
loc_73b8:
    X[0] = (uint64_t)(0x1e000);
    X[0] = (uint64_t)(X[0] + 952);
    fn_7230();
}

/* Function resize_gototab at 0x73c4 */
void fn_73c4(void) {
    SP += -48;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[2] = (uint32_t)(24);
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (int64_t)(int32_t)X[1] * (int64_t)(int32_t)X[2];
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[21] = (uint64_t)(X[0]);
    X[0] = *(uint64_t*)(X[0]);
    X[2] = (uint64_t)(X[0] + X[19]);
    X[1] = *(uint64_t*)((X[0] + X[19]));
    X[0] = *(uint64_t*)((X[2] + 16));
    X[22] = (uint64_t)(X[1] << 1);
    X[1] = (uint64_t)(X[1] << 4);
    fn_plt_realloc();
    if (X[0] == 0) goto loc_743c;
    X[20] = (uint64_t)(X[0]);
    X[1] = (uint32_t)(0);
    X[0] = *(uint64_t*)(X[21]);
    X[0] = *(uint64_t*)((X[0] + X[19]));
    X[2] = (uint64_t)(X[0] << 3);
    X[0] = (uint64_t)(X[20] + (X[0] << 3));
    fn_plt_memset();
    X[0] = *(uint64_t*)(X[21]);
    X[1] = (uint64_t)(X[0] + X[19]);
    *(uint64_t*)((X[0] + X[19])) = X[22];
    *(uint64_t*)((X[1] + 16)) = X[20];
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_743c:
    X[0] = (uint64_t)(0x1e000);
    X[0] = (uint64_t)(X[0] + 952);
    X[0] = (uint64_t)(X[0] + 16);
    fn_7230();
}

/* Function set_gototab.isra.0 at 0x744c */
void fn_744c(void) {
    SP += -64;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint32_t)(24);
    X[19] = (uint32_t)(((uint32_t)X[2]));
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[20] = (int64_t)(int32_t)X[1] * (int64_t)(int32_t)X[20];
    X[12] = *(uint64_t*)(X[0]);
    X[21] = (uint64_t)(X[12] + X[20]);
    X[9] = *(uint64_t*)((X[21] + 8));
    X[11] = *(uint64_t*)(((X[21] + 8)) + 8);
    if (X[9] == 0) goto loc_7550;
    X[2] = (uint64_t)(X[9] << 3);
    X[22] = (uint64_t)(X[0]);
    X[2] = (uint64_t)(X[2] - 8);
    X[10] = (uint32_t)(((uint32_t)X[1]));
    X[5] = (uint64_t)(X[11] + X[2]);
    X[7] = (uint64_t)(X[11]);
    X[4] = (uint64_t)(X[9]);
    X[2] = *(uint32_t*)((X[11] + X[2]));
    SET_FLAGS_SUB32(((uint32_t)X[2]), ((uint32_t)X[19]), ((uint32_t)X[2]) - (((uint32_t)X[19])));
    if (COND_cc()) goto loc_7528;
loc_74a0:
    X[6] = (uint64_t)(X[4] >> 1);
    X[4] = (uint64_t)(X[4] - 1);
    X[2] = (uint64_t)(X[6] << 3);
    X[8] = (uint64_t)(X[7] + (X[6] << 3));
    X[4] = (uint64_t)(X[4] >> 1);
    X[5] = *(uint32_t*)((X[7] + X[2]));
    X[5] = (uint32_t)(((uint32_t)X[19]) - ((uint32_t)X[5]));
    SET_FLAGS_SUB32(((uint32_t)X[5]), 0, ((uint32_t)X[5]) - (0));
    if (((uint32_t)X[5]) == 0) goto loc_756c;
    if (COND_le()) goto loc_751c;
    X[7] = (uint64_t)(X[8] + 8);
    if (X[4] != 0) goto loc_74a0;
loc_74d0:
    X[0] = *(uint64_t*)((X[12] + X[20]));
    X[9] = (uint64_t)(X[9] + 1);
    X[1] = (uint64_t)(X[21]);
    SET_FLAGS_SUB64(X[9], X[0], X[9] - (X[0]));
    if (COND_cs()) goto loc_75ac;
loc_74e4:
    X[4] = (uint64_t)(X[9] << 3);
    *(uint64_t*)((X[21] + 8)) = X[9];
    X[9] = (uint64_t)(X[11] + (X[9] << 3));
    X[2] = (uint64_t)(0x6000);
    X[1] = *(uint64_t*)((X[1] + 8));
    *(uint32_t*)((X[11] + X[4])) = (uint32_t)X[19];
    *(uint32_t*)((X[9] + 4)) = (uint32_t)X[3];
    X[0] = (uint64_t)(X[11]);
    X[3] = (uint64_t)(X[2] + 1792);
    X[2] = (uint64_t)(8);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    fn_plt_qsort(); return;
loc_751c:
    X[4] = (uint64_t)(X[6]);
    if (X[4] != 0) goto loc_74a0;
    goto loc_74d0;
loc_7528:
    X[2] = *(uint64_t*)((X[12] + X[20]));
    X[9] = (uint64_t)(X[9] + 1);
    SET_FLAGS_SUB64(X[9], X[2], X[9] - (X[2]));
    if (COND_cs()) goto loc_7580;
loc_7538:
    *(uint32_t*)(X[5]) = (uint32_t)X[19];
    *(uint32_t*)((X[5]) + 4) = (uint32_t)X[3];
    *(uint64_t*)((X[21] + 8)) = X[9];
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    return;
loc_7550:
    *(uint32_t*)(X[11]) = (uint32_t)X[2];
    *(uint32_t*)((X[11]) + 4) = (uint32_t)X[3];
    X[0] = (uint64_t)(1);
    *(uint64_t*)((X[21] + 8)) = X[0];
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    return;
loc_756c:
    *(uint32_t*)((X[8] + 4)) = (uint32_t)X[3];
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    return;
loc_7580:
    *(uint32_t*)((SP + 60)) = (uint32_t)X[3];
    fn_73c4();
    X[21] = *(uint64_t*)(X[22]);
    X[3] = *(uint32_t*)((SP + 60));
    X[21] = (uint64_t)(X[21] + X[20]);
    X[0] = *(uint64_t*)((X[21] + 8));
    X[5] = *(uint64_t*)(((X[21] + 8)) + 8);
    X[9] = (uint64_t)(X[0] + 1);
    X[0] = (uint64_t)(X[0] << 3);
    X[0] = (uint64_t)(X[0] - 8);
    X[5] = (uint64_t)(X[5] + X[0]);
    goto loc_7538;
loc_75ac:
    X[1] = (uint32_t)(((uint32_t)X[10]));
    X[0] = (uint64_t)(X[22]);
    *(uint32_t*)((SP + 60)) = (uint32_t)X[3];
    fn_73c4();
    X[1] = *(uint64_t*)(X[22]);
    X[9] = *(uint64_t*)((X[21] + 8));
    X[1] = (uint64_t)(X[1] + X[20]);
    X[3] = *(uint32_t*)((SP + 60));
    X[9] = (uint64_t)(X[9] + 1);
    X[11] = *(uint64_t*)((X[1] + 16));
    goto loc_74e4;
    /* nop */
    /* nop */
}

/* Function first at 0x75e0 */
void fn_75e0(void) {
    SP += -80;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint64_t)(X[0]);
loc_75f0:
    X[1] = *(uint32_t*)((X[19] + 20));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 278, ((uint32_t)X[1]) - (278));
    if (COND_eq()) goto loc_7688;
    if (COND_gt()) goto loc_7624;
    SET_FLAGS_SUB32(((uint32_t)X[1]), 275, ((uint32_t)X[1]) - (275));
    if (COND_eq()) goto loc_7650;
    if (COND_le()) goto loc_7748;
    X[0] = *(uint64_t*)((X[19] + 24));
    fn_75e0();
loc_7614:
    X[0] = (uint32_t)(0);
loc_7618:
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 80;
    return;
loc_7624:
    SET_FLAGS_SUB32(((uint32_t)X[1]), 280, ((uint32_t)X[1]) - (280));
    if (COND_eq()) goto loc_7614;
    SET_FLAGS_SUB32(((uint32_t)X[1]), 344, ((uint32_t)X[1]) - (344));
    if (COND_ne()) goto loc_7698;
    X[0] = *(uint64_t*)((X[19] + 24));
    fn_75e0();
    if (((uint32_t)X[0]) == 0) goto loc_7690;
    X[0] = (uint32_t)(1);
loc_7644:
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 80;
    return;
loc_7650:
    X[0] = *(uint64_t*)((X[19] + 32));
    fn_75e0();
    X[1] = (uint32_t)(((uint32_t)X[0]));
    X[0] = *(uint64_t*)((X[19] + 24));
    X[19] = (uint32_t)(((uint32_t)X[1]));
    X[19] = (uint32_t)(((uint32_t)X[19]) ^ 1);
    fn_75e0();
    X[0] = (uint32_t)(((uint32_t)X[0]) ^ 1);
    X[0] = (uint32_t)(((uint32_t)X[19]) | ((uint32_t)X[0]));
    X[0] = (uint32_t)(((uint32_t)X[0]) & 1);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[0] = (uint32_t)(((uint32_t)X[0]) ^ 1);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 80;
    return;
loc_7688:
    X[19] = *(uint64_t*)((X[19] + 24));
    goto loc_75f0;
loc_7690:
    X[19] = *(uint64_t*)((X[19] + 32));
    goto loc_75f0;
loc_7698:
    SET_FLAGS_SUB32(((uint32_t)X[1]), 279, ((uint32_t)X[1]) - (279));
    if (COND_ne()) goto loc_77c0;
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    X[23] = (uint64_t)(0x40000);
    X[0] = (uint64_t)(X[23] + 2128);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[22] = *(uint32_t*)((X[0] + 72));
    X[24] = *(uint32_t*)(X[19]);
    X[1] = *(uint32_t*)((X[0] + 48));
    SET_FLAGS_SUB32(((uint32_t)X[24]), ((uint32_t)X[22]), ((uint32_t)X[24]) - (((uint32_t)X[22])));
    X[21] = (uint32_t)(COND_ge() ? ((uint32_t)X[24]) : ((uint32_t)X[22]));
    SET_FLAGS_SUB32(((uint32_t)X[21]), ((uint32_t)X[1]), ((uint32_t)X[21]) - (((uint32_t)X[1])));
    if (COND_lt()) goto loc_77a8;
loc_76cc:
    X[20] = (uint64_t)(0x1e000);
    X[20] = (uint64_t)(X[20] + 952);
    X[20] = (uint64_t)(X[20] + 32);
    *(uint64_t*)((SP + 64)) = X[25];
    X[25] = (uint64_t)(X[23] + 2128);
loc_76e0:
    X[0] = (uint64_t)(X[20]);
    fn_7248();
    X[0] = *(uint32_t*)((X[25] + 48));
    SET_FLAGS_SUB32(((uint32_t)X[0]), ((uint32_t)X[21]), ((uint32_t)X[0]) - (((uint32_t)X[21])));
    if (COND_le()) goto loc_76e0;
    X[0] = *(uint64_t*)((X[25] + 56));
    X[1] = *(uint32_t*)((X[19] + 20));
    X[25] = *(uint64_t*)((SP + 64));
    X[0] = (uint64_t)(X[0] + (((int64_t)(int32_t)((uint32_t)X[24])) << 2));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 279, ((uint32_t)X[1]) - (279));
    if (COND_eq()) goto loc_77b0;
loc_770c:
    X[2] = *(uint32_t*)(X[0]);
    SET_FLAGS_SUB32(((uint32_t)X[2]), 1, ((uint32_t)X[2]) - (1));
    if (COND_eq()) goto loc_7730;
    X[1] = (uint32_t)(1);
    *(uint32_t*)(X[0]) = (uint32_t)X[1];
    X[23] = (uint64_t)(X[23] + 2128);
    X[22] = (uint32_t)(((uint32_t)X[22]) + ((uint32_t)X[1]));
    X[1] = *(uint32_t*)((X[19] + 20));
    *(uint32_t*)((X[23] + 72)) = (uint32_t)X[22];
loc_7730:
    SET_FLAGS_SUB32(((uint32_t)X[1]), 272, ((uint32_t)X[1]) - (272));
    if (COND_eq()) goto loc_778c;
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[0] = (uint32_t)(1);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    goto loc_7644;
loc_7748:
    X[0] = (uint32_t)(((uint32_t)X[1]) - 269);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 5, ((uint32_t)X[0]) - (5));
    if (COND_hi()) goto loc_77c0;
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    X[23] = (uint64_t)(0x40000);
    X[0] = (uint64_t)(X[23] + 2128);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[22] = *(uint32_t*)((X[0] + 72));
    X[24] = *(uint32_t*)(X[19]);
    X[2] = *(uint32_t*)((X[0] + 48));
    SET_FLAGS_SUB32(((uint32_t)X[24]), ((uint32_t)X[22]), ((uint32_t)X[24]) - (((uint32_t)X[22])));
    X[21] = (uint32_t)(COND_ge() ? ((uint32_t)X[24]) : ((uint32_t)X[22]));
    SET_FLAGS_SUB32(((uint32_t)X[2]), ((uint32_t)X[21]), ((uint32_t)X[2]) - (((uint32_t)X[21])));
    if (COND_le()) goto loc_76cc;
    X[0] = *(uint64_t*)((X[0] + 56));
    X[0] = (uint64_t)(X[0] + (((int64_t)(int32_t)((uint32_t)X[24])) << 2));
    goto loc_770c;
loc_778c:
    X[0] = *(uint64_t*)((X[19] + 32));
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[0] = *(uint32_t*)(X[0]);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    X[0] = (uint32_t)(COND_ne() ? 1 : 0);
    goto loc_7618;
loc_77a8:
    X[0] = *(uint64_t*)((X[0] + 56));
    X[0] = (uint64_t)(X[0] + (((int64_t)(int32_t)((uint32_t)X[24])) << 2));
loc_77b0:
    *(uint64_t*)(X[0]) = 0ULL;
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    goto loc_7614;
loc_77c0:
    X[0] = (uint64_t)(0x16000);
    X[0] = (uint64_t)(X[0] + 4024);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    *(uint64_t*)((SP + 64)) = X[25];
    fn_c6a0();
    /* nop */
    /* nop */
}

/* Function follow at 0x77e0 */
void fn_77e0(void) {
    X[1] = *(uint32_t*)((X[0] + 20));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 269, ((uint32_t)X[1]) - (269));
    if (COND_eq()) goto loc_786c;
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
loc_77f8:
    X[19] = *(uint64_t*)((X[0] + 8));
    X[1] = *(uint32_t*)((X[19] + 20));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 278, ((uint32_t)X[1]) - (278));
    if (COND_eq()) goto loc_782c;
    if (COND_gt()) goto loc_7844;
    SET_FLAGS_SUB32(((uint32_t)X[1]), 276, ((uint32_t)X[1]) - (276));
    if (COND_eq()) goto loc_782c;
    X[1] = (uint32_t)(((uint32_t)X[1]) - 275);
    SET_FLAGS_LOGIC32(((uint32_t)X[1]) & (4294967293));
    if (COND_eq()) goto loc_783c;
loc_7820:
    X[19] = *(uint64_t*)((SP + 16));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_782c:
    fn_75e0();
    X[0] = *(uint32_t*)((X[19] + 20));
loc_7834:
    SET_FLAGS_SUB32(((uint32_t)X[0]), 269, ((uint32_t)X[0]) - (269));
    if (COND_eq()) goto loc_7820;
loc_783c:
    X[0] = (uint64_t)(X[19]);
    goto loc_77f8;
loc_7844:
    SET_FLAGS_SUB32(((uint32_t)X[1]), 344, ((uint32_t)X[1]) - (344));
    if (COND_ne()) goto loc_7820;
    X[1] = *(uint64_t*)((X[19] + 24));
    SET_FLAGS_SUB64(X[0], X[1], X[0] - (X[1]));
    if (COND_ne()) goto loc_783c;
    X[0] = *(uint64_t*)((X[19] + 32));
    fn_75e0();
    if (((uint32_t)X[0]) != 0) goto loc_7820;
    X[0] = *(uint32_t*)((X[19] + 20));
    goto loc_7834;
loc_786c:
    return;
}

/* Function cfoll at 0x7870 */
void fn_7870(void) {
    SP += -64;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint64_t)(X[0]);
    X[20] = (uint64_t)(X[1]);
loc_7884:
    X[1] = *(uint32_t*)((X[20] + 20));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 279, ((uint32_t)X[1]) - (279));
    if (COND_eq()) goto loc_78b0;
loc_7890:
    if (COND_gt()) goto loc_78bc;
    SET_FLAGS_SUB32(((uint32_t)X[1]), 275, ((uint32_t)X[1]) - (275));
    if (COND_eq()) goto loc_79e0;
    if (COND_le()) goto loc_78d0;
    X[20] = *(uint64_t*)((X[20] + 24));
    X[1] = *(uint32_t*)((X[20] + 20));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 279, ((uint32_t)X[1]) - (279));
    if (COND_ne()) goto loc_7890;
loc_78b0:
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    *(uint64_t*)((SP + 48)) = X[23];
    goto loc_78e4;
loc_78bc:
    SET_FLAGS_SUB32(((uint32_t)X[1]), 280, ((uint32_t)X[1]) - (280));
    if (COND_ne()) goto loc_79d8;
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    return;
loc_78d0:
    X[0] = (uint32_t)(((uint32_t)X[1]) - 269);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    *(uint64_t*)((SP + 48)) = X[23];
    SET_FLAGS_SUB32(((uint32_t)X[0]), 5, ((uint32_t)X[0]) - (5));
    if (COND_hi()) goto loc_79fc;
loc_78e4:
    X[2] = (int64_t)*(int32_t*)(X[20]);
    X[22] = (uint64_t)(0x40000);
    X[23] = (uint64_t)(X[22] + 2128);
    X[0] = *(uint32_t*)((X[19] + 52));
    X[4] = *(uint64_t*)((X[20] + 32));
    X[2] = (uint64_t)(X[2] + (X[2] << 1));
    X[3] = *(uint32_t*)((X[23] + 48));
    X[1] = (int64_t)(int32_t)X[1];
    X[2] = (uint64_t)(X[19] + (X[2] << 3));
    *(uint64_t*)((X[2] + 56)) = X[1];
    *(uint64_t*)(((X[2] + 56)) + 8) = X[4];
    SET_FLAGS_SUB32(((uint32_t)X[0]), ((uint32_t)X[3]), ((uint32_t)X[0]) - (((uint32_t)X[3])));
    if (COND_lt()) goto loc_7938;
    X[21] = (uint64_t)(0x1e000);
    X[21] = (uint64_t)(X[21] + 952);
    X[21] = (uint64_t)(X[21] + 40);
loc_7920:
    X[0] = (uint64_t)(X[21]);
    fn_7248();
    X[0] = *(uint32_t*)((X[19] + 52));
    X[1] = *(uint32_t*)((X[23] + 48));
    SET_FLAGS_SUB32(((uint32_t)X[0]), ((uint32_t)X[1]), ((uint32_t)X[0]) - (((uint32_t)X[1])));
    if (COND_ge()) goto loc_7920;
loc_7938:
    if (((((uint32_t)X[0]) >> 31) & 1) != 0) goto loc_795c;
    X[0] = (uint64_t)(X[22] + 2128);
    X[2] = (uint64_t)(0);
    X[1] = *(uint64_t*)((X[0] + 56));
loc_7948:
    *(uint64_t*)((X[1] + (X[2] << 2))) = 0ULL;
    X[2] = (uint64_t)(X[2] + 1);
    X[0] = *(uint32_t*)((X[19] + 52));
    SET_FLAGS_SUB32(((uint32_t)X[0]), ((uint32_t)X[2]), ((uint32_t)X[0]) - (((uint32_t)X[2])));
    if (COND_ge()) goto loc_7948;
loc_795c:
    X[22] = (uint64_t)(X[22] + 2128);
    X[0] = (uint64_t)(X[20]);
    *(uint64_t*)((X[22] + 72)) = 0ULL;
    fn_77e0();
    X[21] = *(uint32_t*)((X[22] + 72));
    X[1] = (uint64_t)(4);
    X[0] = (uint32_t)(((uint32_t)X[21]) + 1);
    X[0] = (int64_t)(int32_t)X[0];
    fn_plt_calloc();
    if (X[0] == 0) goto loc_7a08;
    X[2] = (int64_t)*(int32_t*)(X[20]);
    X[1] = *(uint32_t*)((X[19] + 52));
    *(uint32_t*)(X[0]) = (uint32_t)X[21];
    X[2] = (uint64_t)(X[2] + (X[2] << 1));
    X[2] = (uint64_t)(X[19] + (X[2] << 3));
    *(uint64_t*)((X[2] + 72)) = X[0];
    if (((((uint32_t)X[1]) >> 31) & 1) != 0) goto loc_79c4;
    X[3] = *(uint64_t*)((X[22] + 56));
    X[1] = (int64_t)(int32_t)X[1];
loc_79a8:
    X[2] = *(uint32_t*)((X[3] + (X[1] << 2)));
    SET_FLAGS_SUB32(((uint32_t)X[2]), 1, ((uint32_t)X[2]) - (1));
    if (COND_ne()) goto loc_79bc;
    X[0] = (uint64_t)(X[0] + 4);
    *(uint32_t*)(X[0]) = (uint32_t)X[1];
loc_79bc:
    X[1] = (uint64_t)(X[1] - 1);
    if (((((uint32_t)X[1]) >> 31) & 1) == 0) goto loc_79a8;
loc_79c4:
    X[23] = *(uint64_t*)((SP + 48));
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    return;
loc_79d8:
    SET_FLAGS_SUB32(((uint32_t)X[1]), 344, ((uint32_t)X[1]) - (344));
    if (COND_ne()) goto loc_79f4;
loc_79e0:
    X[1] = *(uint64_t*)((X[20] + 24));
    X[0] = (uint64_t)(X[19]);
    fn_7870();
    X[20] = *(uint64_t*)((X[20] + 32));
    goto loc_7884;
loc_79f4:
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    *(uint64_t*)((SP + 48)) = X[23];
loc_79fc:
    X[0] = (uint64_t)(0x16000);
    X[0] = (uint64_t)(X[0] + 4064);
    fn_c6a0();
loc_7a08:
    X[0] = (uint64_t)(0x1e000);
    X[0] = (uint64_t)(X[0] + 952);
    X[0] = (uint64_t)(X[0] + 40);
    fn_7230();
    /* nop */
    /* nop */
}

/* Function member at 0x7a20 */
void fn_7a20(void) {
    X[2] = (uint32_t)(((uint32_t)X[0]));
    goto loc_7a30;
loc_7a28:
    SET_FLAGS_SUB32(((uint32_t)X[0]), ((uint32_t)X[2]), ((uint32_t)X[0]) - (((uint32_t)X[2])));
    if (COND_eq()) goto loc_7a40;
loc_7a30:
    X[0] = *(uint32_t*)(X[1]);
    X[1] = (uint64_t)(X[1] + 4);
    if (((uint32_t)X[0]) != 0) goto loc_7a28;
    return;
loc_7a40:
    X[0] = (uint32_t)(1);
    return;
}

/* Function relex at 0x7a48 */
void fn_7a48(void) {
    SP += -128;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint64_t)(0x40000);
    X[19] = (uint64_t)(X[20] + 2128);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[22] = (uint64_t)(X[19] + 88);
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
loc_7a68:
    X[0] = (uint64_t)(X[22]);
    X[1] = *(uint64_t*)((X[19] + 24));
    *(uint64_t*)((X[19] + 80)) = X[1];
    fn_f144();
    X[23] = *(uint64_t*)((X[19] + 24));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_gt()) goto loc_7ffc;
    X[21] = (uint64_t)(X[23] + 1);
    *(uint64_t*)((X[19] + 24)) = X[21];
    X[0] = *(uint8_t*)(X[23]);
    if (((uint32_t)X[0]) == 0) goto loc_7dfc;
    X[1] = (uint32_t)(((uint32_t)X[0]) - 36);
    X[2] = (uint32_t)(((uint32_t)X[1]) & 255);
    SET_FLAGS_SUB32(((uint32_t)X[2]), 88, ((uint32_t)X[2]) - (88));
    if (COND_hi()) goto loc_7aac;
    SET_FLAGS_SUB32(((uint32_t)X[1]), 88, ((uint32_t)X[1]) - (88));
    if (COND_ls()) goto loc_7acc;
loc_7aac:
    X[20] = (uint64_t)(X[20] + 2128);
    *(uint32_t*)((X[20] + 88)) = (uint32_t)X[0];
    X[0] = (uint32_t)(274);
loc_7ab8:
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 128;
    return;
loc_7acc:
    X[2] = (uint64_t)(0x1e000);
    X[2] = (uint64_t)(X[2] + 772);
    X[2] = *(uint16_t*)((X[2] + (((uint64_t)(uint32_t)((uint32_t)X[1])) << 1)));
    X[1] = (uint64_t)(0x7ae4);
    X[2] = (uint64_t)(X[1] + (((int64_t)(int16_t)((uint32_t)X[2])) << 2));
    switch ((uint32_t)X[1]) {
        case 0: goto loc_7ab8;
        case 1: goto loc_7aac;
        case 2: goto loc_7aac;
        case 3: goto loc_7aac;
        case 4: goto loc_7ca0;
        case 5: goto loc_7c84;
        case 6: goto loc_7c7c;
        case 7: goto loc_7c74;
        case 8: goto loc_7aac;
        case 9: goto loc_7aac;
        case 10: goto loc_7ec0;
        case 11: goto loc_7aac;
        case 12: goto loc_7aac;
        case 13: goto loc_7aac;
        case 14: goto loc_7aac;
        case 15: goto loc_7aac;
        case 16: goto loc_7aac;
        case 17: goto loc_7aac;
        case 18: goto loc_7aac;
        case 19: goto loc_7aac;
        case 20: goto loc_7aac;
        case 21: goto loc_7aac;
        case 22: goto loc_7aac;
        case 23: goto loc_7aac;
        case 24: goto loc_7aac;
        case 25: goto loc_7aac;
        case 26: goto loc_7aac;
        case 27: goto loc_7ec8;
        case 28: goto loc_7aac;
        case 29: goto loc_7aac;
        case 30: goto loc_7aac;
        case 31: goto loc_7aac;
        case 32: goto loc_7aac;
        case 33: goto loc_7aac;
        case 34: goto loc_7aac;
        case 35: goto loc_7aac;
        case 36: goto loc_7aac;
        case 37: goto loc_7aac;
        case 38: goto loc_7aac;
        case 39: goto loc_7aac;
        case 40: goto loc_7aac;
        case 41: goto loc_7aac;
        case 42: goto loc_7aac;
        case 43: goto loc_7aac;
        case 44: goto loc_7aac;
        case 45: goto loc_7aac;
        case 46: goto loc_7aac;
        case 47: goto loc_7aac;
        case 48: goto loc_7aac;
        case 49: goto loc_7aac;
        case 50: goto loc_7aac;
        case 51: goto loc_7aac;
        case 52: goto loc_7aac;
        case 53: goto loc_7aac;
        case 54: goto loc_7aac;
        case 55: goto loc_7b2c;
        case 56: goto loc_7b14;
        case 57: goto loc_7aac;
        case 58: goto loc_7ab8;
        case 59: goto loc_7aac;
        case 60: goto loc_7aac;
        case 61: goto loc_7aac;
        case 62: goto loc_7aac;
        case 63: goto loc_7aac;
        case 64: goto loc_7aac;
        case 65: goto loc_7aac;
        case 66: goto loc_7aac;
        case 67: goto loc_7aac;
        case 68: goto loc_7aac;
        case 69: goto loc_7aac;
        case 70: goto loc_7aac;
        case 71: goto loc_7aac;
        case 72: goto loc_7aac;
        case 73: goto loc_7aac;
        case 74: goto loc_7aac;
        case 75: goto loc_7aac;
        case 76: goto loc_7aac;
        case 77: goto loc_7aac;
        case 78: goto loc_7aac;
        case 79: goto loc_7aac;
        case 80: goto loc_7aac;
        case 81: goto loc_7aac;
        case 82: goto loc_7aac;
        case 83: goto loc_7aac;
        case 84: goto loc_7aac;
        case 85: goto loc_7aac;
        case 86: goto loc_7aac;
        case 87: goto loc_7aec;
        case 88: goto loc_7ae4;
        default: return;
    }
loc_7ae4:
    X[0] = (uint32_t)(275);
    goto loc_7ab8;
loc_7aec:
    fn_plt___ctype_b_loc();
    X[5] = *(uint64_t*)(X[0]);
    X[1] = *(uint8_t*)((X[23] + 1));
    X[0] = *(uint16_t*)((X[5] + (X[1] << 1)));
    if (((((uint32_t)X[0]) >> 11) & 1) != 0) goto loc_7f10;
    X[20] = (uint64_t)(X[20] + 2128);
    X[0] = (uint32_t)(123);
    *(uint32_t*)((X[20] + 88)) = (uint32_t)X[0];
    X[0] = (uint32_t)(274);
    goto loc_7ab8;
loc_7b14:
    X[20] = (uint64_t)(X[20] + 2128);
    X[0] = (uint64_t)(X[20] + 24);
    fn_6dd0();
    *(uint32_t*)((X[20] + 88)) = (uint32_t)X[0];
    X[0] = (uint32_t)(274);
    goto loc_7ab8;
loc_7b2c:
    X[19] = (uint64_t)(X[20] + 2128);
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    *(uint64_t*)((SP + 80)) = X[27];
    *(uint64_t*)(((SP + 80)) + 8) = X[28];
    X[0] = *(uint64_t*)((X[19] + 96));
    if (X[0] == 0) goto loc_8010;
loc_7b40:
    *(uint64_t*)((SP + 120)) = X[0];
    *(uint64_t*)((SP + 108)) = 0ULL;
    X[0] = *(uint8_t*)((X[23] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 94, ((uint32_t)X[0]) - (94));
    if (COND_ne()) goto loc_7b68;
    X[0] = (uint64_t)(X[20] + 2128);
    X[21] = (uint64_t)(X[23] + 2);
    X[1] = (uint32_t)(1);
    *(uint32_t*)((SP + 108)) = (uint32_t)X[1];
    *(uint64_t*)((X[0] + 24)) = X[21];
loc_7b68:
    X[0] = (uint64_t)(X[21]);
    fn_plt_strlen();
    X[0] = (uint32_t)(((uint32_t)X[0]) + (((uint32_t)X[0]) << 2));
    X[21] = (uint64_t)(SP + 120);
    X[3] = (uint32_t)(((uint32_t)X[0]) + 1);
    X[28] = (uint64_t)(X[20] + 2128);
    X[1] = (uint64_t)(0x40000);
    X[1] = (uint64_t)(X[1] + 656);
    X[5] = (uint64_t)(0x17000);
    X[4] = (uint64_t)(X[21]);
    X[1] = (uint64_t)(X[1] + 4);
    X[2] = (uint32_t)(((uint32_t)X[3]));
    X[0] = (uint64_t)(X[28] + 96);
    X[5] = (uint64_t)(X[5] + 16);
    fn_ee30();
    if (((uint32_t)X[0]) == 0) goto loc_815c;
    X[1] = *(uint64_t*)((X[28] + 24));
    X[19] = (uint64_t)(X[28] + 88);
    X[26] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[26] + 8);
    *(uint64_t*)((SP + 96)) = X[0];
    /* nop */
loc_7bc0:
    X[0] = (uint64_t)(X[19]);
    fn_f144();
    X[2] = *(uint64_t*)((X[28] + 24));
    X[27] = (uint64_t)(X[2] + 1);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_gt()) goto loc_7c34;
loc_7bd8:
    *(uint64_t*)((X[28] + 24)) = X[27];
    X[0] = *(uint8_t*)(X[2]);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 92, ((uint32_t)X[0]) - (92));
    if (COND_eq()) goto loc_7cb8;
    SET_FLAGS_SUB32(((uint32_t)X[0]), 91, ((uint32_t)X[0]) - (91));
    if (COND_eq()) goto loc_7cf4;
    if (((uint32_t)X[0]) == 0) goto loc_80c8;
    X[2] = *(uint64_t*)((X[28] + 96));
    X[1] = *(uint64_t*)((SP + 120));
    SET_FLAGS_SUB64(X[1], X[2], X[1] - (X[2]));
    if (COND_eq()) goto loc_7d20;
    SET_FLAGS_SUB32(((uint32_t)X[0]), 93, ((uint32_t)X[0]) - (93));
    if (COND_eq()) goto loc_7ed0;
loc_7c0c:
    X[2] = (uint64_t)(X[1] + 1);
    *(uint64_t*)((SP + 120)) = X[2];
    *(uint8_t*)(X[1]) = (uint8_t)X[0];
    X[0] = (uint64_t)(X[19]);
    X[1] = *(uint64_t*)((X[28] + 24));
    fn_f144();
    X[2] = *(uint64_t*)((X[28] + 24));
    X[27] = (uint64_t)(X[2] + 1);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_le()) goto loc_7bd8;
loc_7c34:
    X[1] = (uint32_t)(0);
    /* nop */
    /* nop */
loc_7c40:
    X[2] = *(uint64_t*)((SP + 120));
    X[1] = (uint32_t)(((uint32_t)X[1]) + 1);
    X[3] = *(uint64_t*)((X[28] + 24));
    X[4] = (uint64_t)(X[2] + 1);
    *(uint64_t*)((SP + 120)) = X[4];
    X[4] = (uint64_t)(X[3] + 1);
    *(uint64_t*)((X[28] + 24)) = X[4];
    X[3] = *(uint8_t*)(X[3]);
    *(uint8_t*)(X[2]) = (uint8_t)X[3];
    SET_FLAGS_SUB32(((uint32_t)X[0]), ((uint32_t)X[1]), ((uint32_t)X[0]) - (((uint32_t)X[1])));
    if (COND_ne()) goto loc_7c40;
    X[1] = *(uint64_t*)((X[28] + 24));
    goto loc_7bc0;
loc_7c74:
    X[0] = (uint32_t)(278);
    goto loc_7ab8;
loc_7c7c:
    X[0] = (uint32_t)(276);
    goto loc_7ab8;
loc_7c84:
    X[20] = (uint64_t)(X[20] + 2128);
    X[0] = *(uint32_t*)((X[20] + 92));
    if (((uint32_t)X[0]) != 0) goto loc_7f00;
    X[0] = (uint32_t)(41);
    *(uint32_t*)((X[20] + 88)) = (uint32_t)X[0];
    X[0] = (uint32_t)(274);
    goto loc_7ab8;
loc_7ca0:
    X[20] = (uint64_t)(X[20] + 2128);
    X[0] = (uint32_t)(40);
    X[1] = *(uint32_t*)((X[20] + 92));
    X[1] = (uint32_t)(((uint32_t)X[1]) + 1);
    *(uint32_t*)((X[20] + 92)) = (uint32_t)X[1];
    goto loc_7ab8;
loc_7cb8:
    X[1] = *(uint64_t*)((SP + 120));
    X[2] = (uint64_t)(X[1] + 1);
    *(uint64_t*)((SP + 120)) = X[2];
    *(uint8_t*)(X[1]) = (uint8_t)X[0];
    X[0] = *(uint64_t*)((X[28] + 24));
    X[1] = (uint64_t)(X[0] + 1);
    *(uint64_t*)((X[28] + 24)) = X[1];
    X[1] = *(uint8_t*)(X[0]);
    if (((uint32_t)X[1]) == 0) goto loc_80d8;
    X[0] = *(uint64_t*)((SP + 120));
    X[2] = (uint64_t)(X[0] + 1);
    *(uint64_t*)((SP + 120)) = X[2];
    *(uint8_t*)(X[0]) = (uint8_t)X[1];
    X[1] = *(uint64_t*)((X[28] + 24));
    goto loc_7bc0;
loc_7cf4:
    X[1] = *(uint8_t*)((X[2] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 58, ((uint32_t)X[1]) - (58));
    if (COND_eq()) goto loc_7da0;
    SET_FLAGS_SUB32(((uint32_t)X[1]), 46, ((uint32_t)X[1]) - (46));
    if (COND_eq()) goto loc_7d88;
    SET_FLAGS_SUB32(((uint32_t)X[1]), 61, ((uint32_t)X[1]) - (61));
    if (COND_eq()) goto loc_7d34;
    X[2] = *(uint64_t*)((X[28] + 96));
    X[1] = *(uint64_t*)((SP + 120));
    SET_FLAGS_SUB64(X[1], X[2], X[1] - (X[2]));
    if (COND_ne()) goto loc_7c0c;
loc_7d20:
    X[1] = (uint64_t)(X[2] + 1);
    *(uint64_t*)((SP + 120)) = X[1];
    *(uint8_t*)(X[2]) = (uint8_t)X[0];
    X[1] = *(uint64_t*)((X[28] + 24));
    goto loc_7bc0;
loc_7d34:
    X[1] = (uint64_t)(X[2] + 3);
    *(uint64_t*)((X[28] + 24)) = X[1];
    X[0] = *(uint8_t*)((X[2] + 3));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 61, ((uint32_t)X[0]) - (61));
    if (COND_ne()) goto loc_7bc0;
loc_7d48:
    X[0] = *(uint8_t*)((X[2] + 4));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 93, ((uint32_t)X[0]) - (93));
    if (COND_ne()) goto loc_7bc0;
    X[3] = *(uint8_t*)((X[2] + 2));
    X[1] = (uint64_t)(X[2] + 5);
    *(uint64_t*)((X[28] + 24)) = X[1];
    X[0] = *(uint8_t*)((X[2] + 5));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 93, ((uint32_t)X[0]) - (93));
    if (COND_ne()) goto loc_7bc0;
    X[2] = (uint64_t)(X[2] + 6);
    *(uint64_t*)((X[28] + 24)) = X[2];
    *(uint32_t*)((X[28] + 88)) = (uint32_t)X[3];
    X[0] = (uint32_t)(274);
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    X[27] = *(uint64_t*)((SP + 80));
    X[28] = *(uint64_t*)(((SP + 80)) + 8);
    goto loc_7ab8;
loc_7d88:
    X[1] = (uint64_t)(X[2] + 3);
    *(uint64_t*)((X[28] + 24)) = X[1];
    X[0] = *(uint8_t*)((X[2] + 3));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 46, ((uint32_t)X[0]) - (46));
    if (COND_ne()) goto loc_7bc0;
    goto loc_7d48;
loc_7da0:
    X[1] = *(uint64_t*)((SP + 96));
    X[0] = (uint64_t)(0x3f000);
    X[22] = (uint64_t)(X[2] + 2);
    X[26] = (uint64_t)(X[0] + 2584);
    goto loc_7dbc;
loc_7db4:
    X[26] += 24;
    X[1] = *(uint64_t*)(X[26]);
    if (X[1] == 0) goto loc_7de0;
loc_7dbc:
    X[2] = (int64_t)*(int32_t*)((X[26] + 8));
    X[0] = (uint64_t)(X[22]);
    fn_plt_strncmp();
    if (((uint32_t)X[0]) != 0) goto loc_7db4;
    X[0] = *(uint32_t*)((X[26] + 8));
    X[1] = (uint32_t)(((uint32_t)X[0]) + 1);
    X[1] = *(uint8_t*)((X[27] + ((int64_t)(int32_t)((uint32_t)X[1]))));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 58, ((uint32_t)X[1]) - (58));
    if (COND_eq()) goto loc_7e04;
loc_7de0:
    X[0] = *(uint64_t*)((SP + 120));
    X[1] = (uint32_t)(91);
    X[2] = (uint64_t)(X[0] + 1);
    *(uint64_t*)((SP + 120)) = X[2];
    *(uint8_t*)(X[0]) = (uint8_t)X[1];
    X[1] = *(uint64_t*)((X[28] + 24));
    goto loc_7bc0;
loc_7dfc:
    *(uint64_t*)((X[19] + 24)) = X[23];
    goto loc_7ab8;
loc_7e04:
    X[1] = (uint32_t)(((uint32_t)X[0]) + 2);
    X[1] = *(uint8_t*)((X[27] + ((int64_t)(int32_t)((uint32_t)X[1]))));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 93, ((uint32_t)X[1]) - (93));
    if (COND_ne()) goto loc_7de0;
    X[23] = (uint64_t)(X[20] + 2128);
    X[0] = (int64_t)(int32_t)X[0];
    X[0] = (uint64_t)(X[0] + 3);
    X[1] = (uint64_t)(0x40000);
    X[22] = (uint64_t)(X[1] + 656);
    X[0] = (uint64_t)(X[27] + X[0]);
    X[24] = (uint64_t)(0x17000);
    X[25] = (uint64_t)(X[23] + 96);
    X[22] = (uint64_t)(X[22] + 4);
    X[24] = (uint64_t)(X[24] + 104);
    X[27] = (uint32_t)(1);
    *(uint64_t*)((X[23] + 24)) = X[0];
    goto loc_7e54;
loc_7e48:
    X[27] = (uint32_t)(((uint32_t)X[27]) + 1);
    SET_FLAGS_SUB32(((uint32_t)X[27]), 256, ((uint32_t)X[27]) - (256));
    if (COND_eq()) goto loc_806c;
loc_7e54:
    X[0] = *(uint64_t*)((X[23] + 96));
    X[5] = (uint64_t)(X[24]);
    X[2] = *(uint64_t*)((SP + 120));
    X[4] = (uint64_t)(X[21]);
    X[1] = (uint64_t)(X[22]);
    X[3] = (uint32_t)(100);
    X[2] = (uint64_t)(X[2] - X[0]);
    X[0] = (uint64_t)(X[25]);
    X[2] = (uint32_t)(((uint32_t)X[2]) + 2);
    fn_ee30();
    if (((uint32_t)X[0]) == 0) goto loc_8104;
    X[1] = *(uint64_t*)((X[26] + 16));
    X[0] = (uint32_t)(((uint32_t)X[27]));
    X[0] = (uint64_t)((int(*)(int))X[1])((int)X[27]);
    if (((uint32_t)X[0]) == 0) goto loc_7e48;
    X[0] = *(uint64_t*)((SP + 120));
    X[1] = (uint64_t)(X[0] + 1);
    *(uint64_t*)((SP + 120)) = X[1];
    *(uint8_t*)(X[0]) = (uint8_t)X[27];
    SET_FLAGS_SUB32(((uint32_t)X[27]), 92, ((uint32_t)X[27]) - (92));
    if (COND_ne()) goto loc_7e48;
    X[0] = *(uint64_t*)((SP + 120));
    X[1] = (uint64_t)(X[0] + 1);
    *(uint64_t*)((SP + 120)) = X[1];
    *(uint8_t*)(X[0]) = (uint8_t)X[27];
    X[27] = (uint32_t)(93);
    goto loc_7e54;
loc_7ec0:
    X[0] = (uint32_t)(270);
    goto loc_7ab8;
loc_7ec8:
    X[0] = (uint32_t)(277);
    goto loc_7ab8;
loc_7ed0:
    X[0] = (uint64_t)(X[1] + 1);
    *(uint64_t*)((SP + 120)) = X[0];
    *(uint8_t*)(X[1]) = 0;
    X[0] = *(uint64_t*)((X[28] + 96));
    fn_b900();
    X[1] = (uint64_t)(X[0]);
    X[0] = *(uint32_t*)((SP + 108));
    *(uint64_t*)((X[28] + 104)) = X[1];
    X[0] = (uint32_t)(((uint32_t)X[0]) + 272);
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    X[27] = *(uint64_t*)((SP + 80));
    X[28] = *(uint64_t*)(((SP + 80)) + 8);
    goto loc_7ab8;
loc_7f00:
    X[1] = (uint32_t)(((uint32_t)X[0]) - 1);
    X[0] = (uint32_t)(41);
    *(uint32_t*)((X[20] + 92)) = (uint32_t)X[1];
    goto loc_7ab8;
loc_7f10:
    X[6] = (uint64_t)(X[20] + 2128);
    X[2] = (uint64_t)(X[23] + 2);
    *(uint64_t*)((X[6] + 24)) = X[2];
    X[0] = *(uint8_t*)((X[23] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 125, ((uint32_t)X[0]) - (125));
    if (COND_eq()) goto loc_80e8;
    X[3] = (uint32_t)(0);
    X[21] = (uint32_t)(0);
    X[24] = (uint32_t)(4294967295);
    /* nop */
    /* nop */
    /* nop */
loc_7f40:
    if (((uint32_t)X[0]) == 0) goto loc_8140;
    X[1] = (X[0] & 0xffULL) << 1;
    X[1] = *(uint16_t*)((X[5] + X[1]));
    if (((((uint32_t)X[1]) >> 11) & 1) == 0) goto loc_7f7c;
    X[21] = (uint32_t)(((uint32_t)X[21]) + (((uint32_t)X[21]) << 2));
    X[7] = (uint32_t)(1);
    X[21] = (uint32_t)(((uint32_t)X[0]) + (((uint32_t)X[21]) << 1));
    X[21] = (uint32_t)(((uint32_t)X[21]) - 48);
loc_7f60:
    X[1] = (uint64_t)(X[2] + 1);
    *(uint64_t*)((X[6] + 24)) = X[1];
    X[0] = *(uint8_t*)(X[2]);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 125, ((uint32_t)X[0]) - (125));
    if (COND_eq()) goto loc_7f9c;
    X[2] = (uint64_t)(X[1]);
    goto loc_7f40;
loc_7f7c:
    SET_FLAGS_SUB32(((uint32_t)X[0]), 44, ((uint32_t)X[0]) - (44));
    if (COND_ne()) goto loc_80e8;
    if (((uint32_t)X[3]) != 0) goto loc_80e8;
    X[24] = (uint32_t)(((uint32_t)X[21]));
    X[7] = (uint32_t)(((uint32_t)X[3]));
    X[21] = (uint32_t)(0);
    X[3] = (uint32_t)(1);
    goto loc_7f60;
loc_7f9c:
    if (((uint32_t)X[3]) == 0) goto loc_8038;
    if (((((uint32_t)X[7]) >> 0) & 1) == 0) goto loc_8078;
    SET_FLAGS_SUB32(((uint32_t)X[21]), ((uint32_t)X[24]), ((uint32_t)X[21]) - (((uint32_t)X[24])));
    if (COND_lt()) goto loc_8114;
    SET_FLAGS_SUB32(((uint32_t)X[24]), 0, ((uint32_t)X[24]) - (0));
    if (COND_eq()) SET_FLAGS_SUB32(((uint32_t)X[21]), 1, ((uint32_t)X[21]) - (1));
    else { flag_N = (0 >> 3)&1; flag_Z = (0 >> 2)&1; flag_C = (0 >> 1)&1; flag_V = 0&1; }
    if (COND_eq()) goto loc_7ec8;
    X[0] = *(uint64_t*)((X[6] + 80));
    X[2] = *(uint64_t*)((X[6] + 112));
    X[4] = (uint64_t)(X[1] - X[0]);
    X[1] = (uint32_t)(((uint32_t)X[4]));
    X[23] = (uint64_t)(X[23] - X[2]);
    X[3] = (uint32_t)(((uint32_t)X[23]));
    if (((((uint32_t)X[21]) >> 31) & 1) != 0) goto loc_8098;
    SET_FLAGS_SUB32(((uint32_t)X[21]), ((uint32_t)X[24]), ((uint32_t)X[21]) - (((uint32_t)X[24])));
    if (COND_eq()) goto loc_8050;
    X[5] = (uint32_t)(((uint32_t)X[21]));
    X[4] = (uint32_t)(((uint32_t)X[24]));
    X[6] = (uint32_t)(2);
    X[21] = (uint32_t)(((uint32_t)X[21]) | ((uint32_t)X[24]));
    fn_684c();
    if (((uint32_t)X[21]) != 0) goto loc_7a68;
    X[0] = (uint32_t)(280);
    goto loc_7ab8;
loc_7ffc:
    X[0] = (uint64_t)(X[23] + ((int64_t)(int32_t)((uint32_t)X[0])));
    *(uint64_t*)((X[19] + 24)) = X[0];
    *(uint64_t*)((X[19] + 80)) = X[0];
    X[0] = (uint32_t)(274);
    goto loc_7ab8;
loc_8010:
    X[0] = (uint64_t)(0x40000);
    X[0] = (uint64_t)(X[0] + 656);
    X[0] = (int64_t)*(int32_t*)((X[0] + 4));
    fn_plt_malloc();
    *(uint64_t*)((X[19] + 96)) = X[0];
    if (X[0] != 0) goto loc_7b40;
    X[1] = *(uint64_t*)((X[19] + 8));
    X[0] = (uint64_t)(0x16000);
    X[0] = (uint64_t)(X[0] + 3752);
    fn_c6a0();
loc_8038:
    if (((((uint32_t)X[7]) >> 0) & 1) == 0) goto loc_80e8;
    if (((((uint32_t)X[21]) >> 31) & 1) != 0) goto loc_812c;
    X[0] = *(uint64_t*)((X[6] + 80));
    X[2] = *(uint64_t*)((X[6] + 112));
    X[1] = (uint32_t)(((uint32_t)X[1]) - ((uint32_t)X[0]));
    X[3] = (uint32_t)(((uint32_t)X[23]) - ((uint32_t)X[2]));
loc_8050:
    if (((uint32_t)X[21]) != 0) goto loc_80b4;
    X[6] = (uint32_t)(3);
    X[5] = (uint32_t)(0);
    X[4] = (uint32_t)(0);
    fn_684c();
    X[0] = (uint32_t)(280);
    goto loc_7ab8;
loc_806c:
    X[0] = (uint64_t)(X[20] + 2128);
    X[1] = *(uint64_t*)((X[0] + 24));
    goto loc_7bc0;
loc_8078:
    if (((uint32_t)X[24]) == 0) goto loc_7c7c;
    SET_FLAGS_SUB32(((uint32_t)X[24]), 1, ((uint32_t)X[24]) - (1));
    if (COND_eq()) goto loc_7c74;
    X[0] = *(uint64_t*)((X[6] + 80));
    X[21] = (uint32_t)(4294967295);
    X[2] = *(uint64_t*)((X[6] + 112));
    X[1] = (uint32_t)(((uint32_t)X[1]) - ((uint32_t)X[0]));
    X[3] = (uint32_t)(((uint32_t)X[23]) - ((uint32_t)X[2]));
loc_8098:
    SET_FLAGS_SUB32(((uint32_t)X[24]), 1, ((uint32_t)X[24]) - (1));
    if (COND_le()) goto loc_812c;
    X[5] = (uint32_t)(((uint32_t)X[21]));
    X[4] = (uint32_t)(((uint32_t)X[24]));
    X[6] = (uint32_t)(1);
    fn_684c();
    goto loc_7a68;
loc_80b4:
    X[5] = (uint32_t)(((uint32_t)X[21]));
    X[4] = (uint32_t)(((uint32_t)X[21]));
    X[6] = (uint32_t)(0);
    fn_684c();
    goto loc_7a68;
loc_80c8:
    X[1] = *(uint64_t*)((X[28] + 8));
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 112);
    fn_c6a0();
loc_80d8:
    X[1] = *(uint64_t*)((X[28] + 8));
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 64);
    fn_c6a0();
loc_80e8:
    X[20] = (uint64_t)(X[20] + 2128);
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    X[0] = (uint64_t)(0x17000);
    *(uint64_t*)((SP + 80)) = X[27];
    *(uint64_t*)(((SP + 80)) + 8) = X[28];
    X[0] = (uint64_t)(X[0] + 152);
    X[1] = *(uint64_t*)((X[20] + 8));
    fn_c6a0();
loc_8104:
    X[1] = *(uint64_t*)((X[23] + 8));
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 24);
    fn_c6a0();
loc_8114:
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 152);
    *(uint64_t*)((SP + 80)) = X[27];
    *(uint64_t*)(((SP + 80)) + 8) = X[28];
    X[1] = *(uint64_t*)((X[6] + 8));
    fn_c6a0();
loc_812c:
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 200);
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    *(uint64_t*)((SP + 80)) = X[27];
    *(uint64_t*)(((SP + 80)) + 8) = X[28];
    fn_c6a0();
loc_8140:
    X[20] = (uint64_t)(X[20] + 2128);
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    X[0] = (uint64_t)(0x17000);
    *(uint64_t*)((SP + 80)) = X[27];
    *(uint64_t*)(((SP + 80)) + 8) = X[28];
    X[0] = (uint64_t)(X[0] + 112);
    X[1] = *(uint64_t*)((X[20] + 8));
    fn_c6a0();
loc_815c:
    X[1] = *(uint64_t*)((X[28] + 8));
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 24);
    fn_c6a0();
}

/* Function unary at 0x816c */
void fn_816c(void) {
    SP += -48;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint64_t)(X[0]);
    *(uint64_t*)((SP + 32)) = X[21];
    X[21] = (uint64_t)(0x40000);
    X[21] = (uint64_t)(X[21] + 2128);
    goto loc_81bc;
loc_818c:
    SET_FLAGS_SUB32(((uint32_t)X[20]), 276, ((uint32_t)X[20]) - (276));
    if (COND_eq()) goto loc_819c;
    SET_FLAGS_SUB32(((uint32_t)X[20]), 277, ((uint32_t)X[20]) - (277));
    if (COND_ne()) goto loc_81d4;
loc_819c:
    fn_7a48();
    X[3] = (uint32_t)(((uint32_t)X[0]));
    X[1] = (uint64_t)(X[19]);
    X[0] = (uint32_t)(((uint32_t)X[20]));
    X[2] = (uint64_t)(0);
    *(uint32_t*)((X[21] + 120)) = (uint32_t)X[3];
    fn_9ca0();
    X[19] = (uint64_t)(X[0]);
loc_81bc:
    X[20] = *(uint32_t*)((X[21] + 120));
    SET_FLAGS_SUB32(((uint32_t)X[20]), 278, ((uint32_t)X[20]) - (278));
    if (COND_eq()) goto loc_819c;
    if (COND_le()) goto loc_818c;
    SET_FLAGS_SUB32(((uint32_t)X[20]), 280, ((uint32_t)X[20]) - (280));
    if (COND_eq()) goto loc_819c;
loc_81d4:
    X[21] = *(uint64_t*)((SP + 32));
    X[0] = (uint64_t)(X[19]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
}

/* Function regexp at 0x81e8 */
void fn_81e8(void) {
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint64_t)(0x40000);
    X[20] = (uint64_t)(X[20] + 2128);
    fn_8260();
    fn_84c0();
    X[19] = (uint64_t)(X[0]);
    X[0] = *(uint32_t*)((X[20] + 120));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 275, ((uint32_t)X[0]) - (275));
    if (COND_ne()) goto loc_8250;
    /* nop */
    /* nop */
    /* nop */
loc_8220:
    fn_7a48();
    *(uint32_t*)((X[20] + 120)) = (uint32_t)X[0];
    fn_8260();
    fn_84c0();
    X[2] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(X[19]);
    X[0] = (uint32_t)(275);
    fn_9ca0();
    X[19] = (uint64_t)(X[0]);
    X[1] = *(uint32_t*)((X[20] + 120));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 275, ((uint32_t)X[1]) - (275));
    if (COND_eq()) goto loc_8220;
loc_8250:
    X[0] = (uint64_t)(X[19]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
}

/* Function primary at 0x8260 */
void fn_8260(void) {
    SP += -48;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[21] = (uint64_t)(0x40000);
    X[19] = (uint64_t)(X[21] + 2128);
    X[20] = *(uint32_t*)((X[19] + 120));
    SET_FLAGS_SUB32(((uint32_t)X[20]), 271, ((uint32_t)X[20]) - (271));
    if (COND_eq()) goto loc_8364;
    if (COND_gt()) goto loc_8304;
    SET_FLAGS_SUB32(((uint32_t)X[20]), 94, ((uint32_t)X[20]) - (94));
    if (COND_eq()) goto loc_83e8;
    if (COND_gt()) goto loc_83c0;
    SET_FLAGS_SUB32(((uint32_t)X[20]), 36, ((uint32_t)X[20]) - (36));
    if (COND_eq()) goto loc_83a8;
    SET_FLAGS_SUB32(((uint32_t)X[20]), 40, ((uint32_t)X[20]) - (40));
    if (COND_ne()) goto loc_8460;
    X[0] = *(uint64_t*)((X[19] + 80));
    *(uint64_t*)((X[19] + 112)) = X[0];
    X[1] = *(uint64_t*)((X[21] + 2128));
    X[20] = (uint64_t)(X[0] - X[1]);
    fn_7a48();
    *(uint32_t*)((X[19] + 120)) = (uint32_t)X[0];
    SET_FLAGS_SUB32(((uint32_t)X[0]), 41, ((uint32_t)X[0]) - (41));
    if (COND_eq()) goto loc_8478;
    fn_81e8();
    X[22] = (uint64_t)(X[0]);
    X[1] = *(uint32_t*)((X[19] + 120));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 41, ((uint32_t)X[1]) - (41));
    if (COND_ne()) goto loc_84a0;
    X[0] = *(uint64_t*)((X[21] + 2128));
    X[20] = (uint64_t)(X[0] + ((int64_t)(int32_t)((uint32_t)X[20])));
    *(uint64_t*)((X[19] + 112)) = X[20];
    fn_7a48();
    X[1] = (uint32_t)(((uint32_t)X[0]));
    *(uint32_t*)((X[19] + 120)) = (uint32_t)X[1];
    X[0] = (uint64_t)(X[22]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    fn_816c(); return;
loc_8304:
    SET_FLAGS_SUB32(((uint32_t)X[20]), 274, ((uint32_t)X[20]) - (274));
    if (COND_eq()) goto loc_841c;
    if (COND_gt()) goto loc_835c;
    SET_FLAGS_SUB32(((uint32_t)X[20]), 272, ((uint32_t)X[20]) - (272));
    if (COND_eq()) goto loc_8390;
    X[0] = *(uint64_t*)((X[19] + 104));
    fn_6fa0();
    X[2] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(0);
    X[0] = (uint32_t)(273);
loc_832c:
    fn_9ca0();
    X[20] = (uint64_t)(X[0]);
    X[1] = *(uint64_t*)((X[19] + 80));
    *(uint64_t*)((X[19] + 112)) = X[1];
    fn_7a48();
    X[1] = (uint32_t)(((uint32_t)X[0]));
    *(uint32_t*)((X[19] + 120)) = (uint32_t)X[1];
    X[0] = (uint64_t)(X[20]);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    fn_816c(); return;
loc_835c:
    SET_FLAGS_SUB32(((uint32_t)X[20]), 279, ((uint32_t)X[20]) - (279));
    if (COND_ne()) goto loc_8460;
loc_8364:
    fn_7a48();
    X[3] = (uint32_t)(((uint32_t)X[0]));
    X[0] = (uint32_t)(((uint32_t)X[20]));
    X[2] = (uint64_t)(0);
    X[1] = (uint64_t)(0);
loc_8378:
    *(uint32_t*)((X[19] + 120)) = (uint32_t)X[3];
loc_837c:
    fn_9ca0();
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    fn_816c(); return;
loc_8390:
    X[0] = *(uint64_t*)((X[19] + 104));
    fn_6fa0();
    X[2] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(0);
    X[0] = (uint32_t)(((uint32_t)X[20]));
    goto loc_832c;
loc_83a8:
    fn_7a48();
    X[3] = (uint32_t)(((uint32_t)X[0]));
    X[2] = (uint64_t)(0);
    X[1] = (uint64_t)(0);
    X[0] = (uint32_t)(274);
    goto loc_8378;
loc_83c0:
    SET_FLAGS_SUB32(((uint32_t)X[20]), 270, ((uint32_t)X[20]) - (270));
    if (COND_ne()) goto loc_8460;
    X[0] = *(uint64_t*)((X[19] + 80));
    *(uint64_t*)((X[19] + 112)) = X[0];
    fn_7a48();
    X[3] = (uint32_t)(((uint32_t)X[0]));
    X[2] = (uint64_t)(0);
    X[0] = (uint32_t)(((uint32_t)X[20]));
    X[1] = (uint64_t)(0);
    goto loc_8378;
loc_83e8:
    fn_7a48();
    X[1] = (uint32_t)(((uint32_t)X[0]));
    X[0] = (uint32_t)(1261);
    *(uint32_t*)((X[19] + 120)) = (uint32_t)X[1];
    fn_a200();
    X[2] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(0);
    X[0] = (uint32_t)(274);
    fn_9ca0();
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    fn_816c(); return;
loc_841c:
    X[1] = *(uint64_t*)((X[19] + 80));
    *(uint64_t*)((X[19] + 112)) = X[1];
    X[0] = *(uint32_t*)((X[19] + 88));
    fn_a200();
    X[2] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(0);
    X[0] = (uint32_t)(((uint32_t)X[20]));
    fn_9ca0();
    X[20] = (uint64_t)(X[0]);
    fn_7a48();
    X[1] = (uint32_t)(((uint32_t)X[0]));
    *(uint32_t*)((X[19] + 120)) = (uint32_t)X[1];
    X[0] = (uint64_t)(X[20]);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    fn_816c(); return;
loc_8460:
    X[21] = (uint64_t)(X[21] + 2128);
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 264);
    X[1] = *(uint64_t*)((X[21] + 8));
    X[2] = *(uint64_t*)((X[21] + 24));
    fn_c6a0();
loc_8478:
    fn_7a48();
    X[1] = (uint32_t)(((uint32_t)X[0]));
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 4088);
    *(uint32_t*)((X[19] + 120)) = (uint32_t)X[1];
    fn_6fa0();
    X[2] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(0);
    X[0] = (uint32_t)(272);
    goto loc_837c;
loc_84a0:
    X[1] = *(uint64_t*)((X[19] + 8));
    X[0] = (uint64_t)(0x17000);
    X[2] = *(uint64_t*)((X[19] + 24));
    X[0] = (uint64_t)(X[0] + 216);
    fn_c6a0();
    /* nop */
    /* nop */
    /* nop */
}

/* Function concat at 0x84c0 */
void fn_84c0(void) {
    SP += -48;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint64_t)(0x40000);
    X[20] = (uint64_t)(X[20] + 2128);
    *(uint64_t*)((SP + 32)) = X[21];
    X[19] = (uint64_t)(X[0]);
    X[21] = (uint64_t)(0x17000);
    X[21] = (uint64_t)(X[21] + 4088);
    X[1] = *(uint32_t*)((X[20] + 120));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 279, ((uint32_t)X[1]) - (279));
    if (COND_eq()) goto loc_8530;
loc_84f0:
    if (COND_gt()) goto loc_857c;
    SET_FLAGS_SUB32(((uint32_t)X[1]), 40, ((uint32_t)X[1]) - (40));
    if (COND_eq()) goto loc_850c;
    X[0] = (uint32_t)(((uint32_t)X[1]) - 270);
    if (COND_gt()) goto loc_8574;
    SET_FLAGS_SUB32(((uint32_t)X[1]), 36, ((uint32_t)X[1]) - (36));
    if (COND_ne()) goto loc_857c;
loc_850c:
    fn_8260();
    X[2] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(X[19]);
    X[0] = (uint32_t)(344);
    fn_9ca0();
    X[19] = (uint64_t)(X[0]);
loc_8524:
    X[1] = *(uint32_t*)((X[20] + 120));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 279, ((uint32_t)X[1]) - (279));
    if (COND_ne()) goto loc_84f0;
loc_8530:
    fn_7a48();
    X[1] = (uint32_t)(((uint32_t)X[0]));
    X[0] = (uint64_t)(X[21]);
    *(uint32_t*)((X[20] + 120)) = (uint32_t)X[1];
    fn_6fa0();
    X[2] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(0);
    X[0] = (uint32_t)(272);
    fn_9ca0();
    X[19] = (uint64_t)(X[0]);
    fn_8260();
    X[2] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(X[19]);
    X[0] = (uint32_t)(344);
    fn_9ca0();
    X[19] = (uint64_t)(X[0]);
    goto loc_8524;
loc_8574:
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_ls()) goto loc_850c;
loc_857c:
    X[21] = *(uint64_t*)((SP + 32));
    X[0] = (uint64_t)(X[19]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
}

/* Function alt at 0x8590 */
void fn_8590(void) {
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint64_t)(0x40000);
    X[20] = (uint64_t)(X[20] + 2128);
    X[19] = (uint64_t)(X[0]);
    X[0] = *(uint32_t*)((X[20] + 120));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 275, ((uint32_t)X[0]) - (275));
    if (COND_ne()) goto loc_85f0;
    /* nop */
    /* nop */
    /* nop */
loc_85c0:
    fn_7a48();
    *(uint32_t*)((X[20] + 120)) = (uint32_t)X[0];
    fn_8260();
    fn_84c0();
    X[2] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(X[19]);
    X[0] = (uint32_t)(275);
    fn_9ca0();
    X[19] = (uint64_t)(X[0]);
    X[1] = *(uint32_t*)((X[20] + 120));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 275, ((uint32_t)X[1]) - (275));
    if (COND_eq()) goto loc_85c0;
loc_85f0:
    X[0] = (uint64_t)(X[19]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
}

/* Function reparse at 0x8600 */
void fn_8600(void) {
    SP += -48;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3712));
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint64_t)(X[0]);
    X[0] = *(uint32_t*)(X[1]);
    *(uint64_t*)((SP + 32)) = X[21];
    if (((uint32_t)X[0]) != 0) goto loc_86c4;
loc_8624:
    X[21] = (uint64_t)(0x40000);
    X[20] = (uint64_t)(X[21] + 2128);
    *(uint64_t*)((X[20] + 8)) = X[19];
    *(uint64_t*)((X[20] + 24)) = X[19];
    fn_7a48();
    *(uint32_t*)((X[20] + 120)) = (uint32_t)X[0];
    if (((uint32_t)X[0]) == 0) goto loc_86a8;
    fn_8260();
    fn_84c0();
    X[19] = (uint64_t)(X[0]);
    X[1] = *(uint32_t*)((X[20] + 120));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 275, ((uint32_t)X[1]) - (275));
    if (COND_ne()) goto loc_8690;
    /* nop */
    /* nop */
loc_8660:
    fn_7a48();
    *(uint32_t*)((X[20] + 120)) = (uint32_t)X[0];
    fn_8260();
    fn_84c0();
    X[2] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(X[19]);
    X[0] = (uint32_t)(275);
    fn_9ca0();
    X[19] = (uint64_t)(X[0]);
    X[1] = *(uint32_t*)((X[20] + 120));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 275, ((uint32_t)X[1]) - (275));
    if (COND_eq()) goto loc_8660;
loc_8690:
    if (((uint32_t)X[1]) != 0) goto loc_86d8;
    X[21] = *(uint64_t*)((SP + 32));
    X[0] = (uint64_t)(X[19]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_86a8:
    X[21] = *(uint64_t*)((SP + 32));
    X[2] = (uint64_t)(0);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[1] = (uint64_t)(0);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    X[0] = (uint32_t)(279);
    fn_9ca0(); return;
loc_86c4:
    X[1] = (uint64_t)(X[19]);
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 312);
    fn_plt_printf();
    goto loc_8624;
loc_86d8:
    X[21] = (uint64_t)(X[21] + 2128);
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 216);
    X[1] = *(uint64_t*)((X[21] + 8));
    X[2] = *(uint64_t*)((X[21] + 24));
    fn_c6a0();
}

/* Function cgoto at 0x86f0 */
void fn_86f0(void) {
    SP += -112;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    X[24] = (uint64_t)(0x40000);
    X[20] = (uint64_t)(X[24] + 2128);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[21] = (uint32_t)(((uint32_t)X[2]));
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    *(uint64_t*)((SP + 80)) = X[27];
    *(uint64_t*)(((SP + 80)) + 8) = X[28];
    X[28] = (uint64_t)(X[0]);
    X[0] = *(uint32_t*)((X[0] + 52));
    *(uint32_t*)((SP + 108)) = (uint32_t)X[1];
    X[1] = *(uint32_t*)((X[20] + 48));
    SET_FLAGS_SUB32(((uint32_t)X[0]), ((uint32_t)X[1]), ((uint32_t)X[0]) - (((uint32_t)X[1])));
    if (COND_lt()) goto loc_8758;
    X[19] = (uint64_t)(0x1e000);
    X[19] = (uint64_t)(X[19] + 952);
    X[19] = (uint64_t)(X[19] + 48);
    /* nop */
loc_8740:
    X[0] = (uint64_t)(X[19]);
    fn_7248();
    X[1] = *(uint32_t*)((X[20] + 48));
    X[0] = *(uint32_t*)((X[28] + 52));
    SET_FLAGS_SUB32(((uint32_t)X[0]), ((uint32_t)X[1]), ((uint32_t)X[0]) - (((uint32_t)X[1])));
    if (COND_ge()) goto loc_8740;
loc_8758:
    if (((((uint32_t)X[0]) >> 31) & 1) != 0) goto loc_877c;
    X[1] = (uint64_t)(X[24] + 2128);
    X[0] = (uint64_t)(0);
    X[2] = *(uint64_t*)((X[1] + 56));
loc_8768:
    *(uint64_t*)((X[2] + (X[0] << 2))) = 0ULL;
    X[0] = (uint64_t)(X[0] + 1);
    X[1] = *(uint32_t*)((X[28] + 52));
    SET_FLAGS_SUB32(((uint32_t)X[1]), ((uint32_t)X[0]), ((uint32_t)X[1]) - (((uint32_t)X[0])));
    if (COND_ge()) goto loc_8768;
loc_877c:
    X[1] = (uint64_t)(X[24] + 2128);
    X[0] = *(uint32_t*)((SP + 108));
    X[2] = *(uint32_t*)((X[28] + 32));
    X[0] = (uint32_t)(((uint32_t)X[0]) + 1);
    *(uint64_t*)((X[1] + 72)) = 0ULL;
    SET_FLAGS_SUB32(((uint32_t)X[0]), ((uint32_t)X[2]), ((uint32_t)X[0]) - (((uint32_t)X[2])));
    if (COND_lt()) goto loc_87a4;
    X[1] = *(uint32_t*)((SP + 108));
    X[0] = (uint64_t)(X[28]);
    fn_72cc();
loc_87a4:
    X[0] = *(uint64_t*)((X[28] + 24));
    X[1] = *(uint32_t*)((SP + 108));
    X[22] = *(uint64_t*)((X[0] + (((int64_t)(int32_t)((uint32_t)X[1])) << 3)));
    X[3] = *(uint32_t*)(X[22]);
    SET_FLAGS_SUB32(((uint32_t)X[3]), 0, ((uint32_t)X[3]) - (0));
    if (COND_le()) goto loc_8ba4;
    SET_FLAGS_SUB32(((uint32_t)X[21]), 0, ((uint32_t)X[21]) - (0));
    X[23] = (uint64_t)(0x1e000);
    X[23] = (uint64_t)(X[23] + 952);
    X[0] = (uint32_t)(COND_ne() ? 1 : 0);
    X[23] = (uint64_t)(X[23] + 48);
    X[20] = (uint64_t)(X[24] + 2128);
    X[25] = (uint64_t)(1);
    *(uint32_t*)((SP + 104)) = (uint32_t)X[0];
    goto loc_87f4;
loc_87e0:
    SET_FLAGS_SUB32(((uint32_t)X[21]), 1261, ((uint32_t)X[21]) - (1261));
    if (COND_ne()) goto loc_8838;
loc_87e8:
    X[25] = (uint64_t)(X[25] + 1);
    SET_FLAGS_SUB32(((uint32_t)X[3]), ((uint32_t)X[25]), ((uint32_t)X[3]) - (((uint32_t)X[25])));
    if (COND_lt()) goto loc_88cc;
loc_87f4:
    X[1] = (int64_t)*(int32_t*)((X[22] + (X[25] << 2)));
    X[0] = (uint64_t)(X[1] + (X[1] << 1));
    X[0] = (uint64_t)(X[28] + (X[0] << 3));
    X[2] = *(uint64_t*)((X[0] + 56));
    SET_FLAGS_SUB32(((uint32_t)X[2]), 269, ((uint32_t)X[2]) - (269));
    if (COND_eq()) goto loc_87e8;
    SET_FLAGS_SUB32(((uint32_t)X[2]), 274, ((uint32_t)X[2]) - (274));
    if (COND_eq()) goto loc_88ac;
    X[4] = *(uint32_t*)((SP + 104));
    SET_FLAGS_SUB32(((uint32_t)X[2]), 270, ((uint32_t)X[2]) - (270));
    if (COND_eq()) SET_FLAGS_SUB32(((uint32_t)X[4]), 0, ((uint32_t)X[4]) - (0));
    else { flag_N = (4 >> 3)&1; flag_Z = (4 >> 2)&1; flag_C = (4 >> 1)&1; flag_V = 4&1; }
    if (COND_ne()) goto loc_87e0;
    X[4] = *(uint32_t*)((SP + 104));
    X[5] = (uint32_t)(((uint32_t)X[2]) - 271);
    SET_FLAGS_LOGIC32(((uint32_t)X[5]) & (4294967287));
    if (COND_eq()) SET_FLAGS_SUB32(((uint32_t)X[4]), 0, ((uint32_t)X[4]) - (0));
    else { flag_N = (4 >> 3)&1; flag_Z = (4 >> 2)&1; flag_C = (4 >> 1)&1; flag_V = 4&1; }
    if (COND_eq()) goto loc_8b44;
loc_8838:
    X[1] = (uint64_t)(X[1] + (X[1] << 1));
    X[19] = (uint64_t)(1);
    X[26] = (uint32_t)(((uint32_t)X[19]));
    X[1] = (uint64_t)(X[28] + (X[1] << 3));
    X[27] = *(uint64_t*)((X[1] + 72));
    X[0] = *(uint32_t*)(X[27]);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    if (COND_gt()) goto loc_888c;
    goto loc_88bc;
loc_885c:
    X[1] = *(uint64_t*)((X[20] + 56));
    X[3] = ((int64_t)(int32_t)(X[3] << (32 - 32)) >> (32 - 32)) << 2;
    X[2] = *(uint32_t*)((X[1] + X[3]));
    if (((uint32_t)X[2]) != 0) goto loc_887c;
    X[2] = *(uint32_t*)((X[20] + 72));
    *(uint32_t*)((X[1] + X[3])) = (uint32_t)X[26];
    X[1] = (uint32_t)(((uint32_t)X[2]) + 1);
    *(uint32_t*)((X[20] + 72)) = (uint32_t)X[1];
loc_887c:
    X[1] = *(uint32_t*)(X[27]);
    X[19] = (uint64_t)(X[19] + 1);
    SET_FLAGS_SUB32(((uint32_t)X[1]), ((uint32_t)X[19]), ((uint32_t)X[1]) - (((uint32_t)X[19])));
    if (COND_lt()) goto loc_88bc;
loc_888c:
    X[3] = *(uint32_t*)((X[27] + (X[19] << 2)));
    X[1] = *(uint32_t*)((X[20] + 48));
    SET_FLAGS_SUB32(((uint32_t)X[3]), ((uint32_t)X[1]), ((uint32_t)X[3]) - (((uint32_t)X[1])));
    if (COND_lt()) goto loc_885c;
    X[0] = (uint64_t)(X[23]);
    fn_7248();
    X[3] = *(uint32_t*)((X[27] + (X[19] << 2)));
    goto loc_885c;
loc_88ac:
    X[0] = *(uint64_t*)((X[0] + 64));
    fn_a1f0();
    SET_FLAGS_SUB32(((uint32_t)X[0]), ((uint32_t)X[21]), ((uint32_t)X[0]) - (((uint32_t)X[21])));
    if (COND_eq()) goto loc_8b08;
loc_88bc:
    X[3] = *(uint32_t*)(X[22]);
    X[25] = (uint64_t)(X[25] + 1);
    SET_FLAGS_SUB32(((uint32_t)X[3]), ((uint32_t)X[25]), ((uint32_t)X[3]) - (((uint32_t)X[25])));
    if (COND_ge()) goto loc_87f4;
loc_88cc:
    X[0] = (uint64_t)(X[24] + 2128);
    X[19] = *(uint32_t*)((X[0] + 72));
loc_88d4:
    X[1] = (uint64_t)(X[24] + 2128);
    X[4] = *(uint64_t*)((X[1] + 64));
    *(uint32_t*)(X[4]) = (uint32_t)X[19];
    X[0] = *(uint32_t*)((X[28] + 52));
    if (((((uint32_t)X[0]) >> 31) & 1) != 0) goto loc_8918;
    X[3] = *(uint64_t*)((X[1] + 56));
    X[0] = (int64_t)(int32_t)X[0];
    X[2] = (uint32_t)(1);
    /* nop */
    /* nop */
    /* nop */
loc_8900:
    X[1] = *(uint32_t*)((X[3] + (X[0] << 2)));
    if (((uint32_t)X[1]) == 0) goto loc_8910;
    *(uint32_t*)((X[4] + (((uint64_t)(uint32_t)((uint32_t)X[2])) << 2))) = (uint32_t)X[0];
    X[2] = (uint32_t)(((uint32_t)X[2]) + 1);
loc_8910:
    X[0] = (uint64_t)(X[0] - 1);
    if (((((uint32_t)X[0]) >> 31) & 1) == 0) goto loc_8900;
loc_8918:
    X[8] = *(uint32_t*)((X[28] + 48));
    X[1] = *(uint32_t*)((SP + 108));
    X[0] = *(uint32_t*)((X[28] + 32));
    SET_FLAGS_SUB32(((uint32_t)X[8]), ((uint32_t)X[1]), ((uint32_t)X[8]) - (((uint32_t)X[1])));
    X[1] = (uint32_t)(COND_ge() ? ((uint32_t)X[8]) : ((uint32_t)X[1]));
    X[2] = (uint32_t)(((uint32_t)X[1]) + 1);
    SET_FLAGS_SUB32(((uint32_t)X[2]), ((uint32_t)X[0]), ((uint32_t)X[2]) - (((uint32_t)X[0])));
    if (COND_lt()) goto loc_8944;
    X[0] = (uint64_t)(X[28]);
    fn_72cc();
    X[8] = *(uint32_t*)((X[28] + 48));
loc_8944:
    SET_FLAGS_SUB32(((uint32_t)X[8]), 0, ((uint32_t)X[8]) - (0));
    if (COND_le()) goto loc_897c;
    X[0] = (uint64_t)(X[24] + 2128);
    X[5] = (uint64_t)(1);
    X[9] = *(uint64_t*)((X[28] + 24));
    X[7] = *(uint64_t*)((X[0] + 64));
    X[6] = *(uint32_t*)(X[7]);
loc_8960:
    X[4] = *(uint64_t*)((X[9] + (X[5] << 3)));
    X[0] = *(uint32_t*)(X[4]);
    SET_FLAGS_SUB32(((uint32_t)X[0]), ((uint32_t)X[6]), ((uint32_t)X[0]) - (((uint32_t)X[6])));
    if (COND_eq()) goto loc_8a78;
loc_8970:
    X[5] = (uint64_t)(X[5] + 1);
    SET_FLAGS_SUB32(((uint32_t)X[8]), ((uint32_t)X[5]), ((uint32_t)X[8]) - (((uint32_t)X[5])));
    if (COND_ge()) goto loc_8960;
loc_897c:
    X[0] = *(uint32_t*)((X[28] + 32));
    X[20] = (uint32_t)(((uint32_t)X[8]) + 1);
    X[8] = (uint32_t)(((uint32_t)X[8]) + 2);
    *(uint32_t*)((X[28] + 48)) = (uint32_t)X[20];
    SET_FLAGS_SUB32(((uint32_t)X[8]), ((uint32_t)X[0]), ((uint32_t)X[8]) - (((uint32_t)X[0])));
    if (COND_ge()) goto loc_8b10;
loc_8994:
    X[2] = (uint32_t)(24);
    X[1] = (uint32_t)(0);
    X[0] = *(uint64_t*)(X[28]);
    X[20] = (int64_t)(int32_t)X[20] * (int64_t)(int32_t)X[2];
    X[3] = (uint64_t)(X[0] + X[20]);
    X[2] = *(uint64_t*)((X[0] + X[20]));
    X[0] = *(uint64_t*)((X[3] + 16));
    X[2] = (uint64_t)(X[2] << 3);
    fn_plt_memset();
    X[1] = *(uint64_t*)(X[28]);
    X[0] = *(uint64_t*)((X[28] + 24));
    X[1] = (uint64_t)(X[1] + X[20]);
    X[2] = (int64_t)*(int32_t*)((X[28] + 48));
    X[0] = *(uint64_t*)((X[0] + (X[2] << 3)));
    *(uint64_t*)((X[1] + 8)) = 0ULL;
    fn_plt_free();
    X[26] = *(uint32_t*)((X[28] + 48));
    X[23] = *(uint64_t*)((X[28] + 24));
    X[0] = (uint32_t)(((uint32_t)X[19]) + 1);
    X[22] = ((int64_t)(int32_t)(X[26] << (32 - 32)) >> (32 - 32)) << 3;
    X[1] = (uint64_t)(4);
    X[0] = (int64_t)(int32_t)X[0];
    *(uint64_t*)((X[23] + X[22])) = 0ULL;
    fn_plt_calloc();
    X[20] = (uint64_t)(X[0]);
    if (X[0] == 0) goto loc_8bac;
    *(uint64_t*)((X[23] + X[22])) = X[0];
    SET_FLAGS_SUB32(((uint32_t)X[21]), 1261, ((uint32_t)X[21]) - (1261));
    if (COND_ne()) goto loc_8b24;
loc_8a08:
    if (((((uint32_t)X[19]) >> 31) & 1) != 0) goto loc_8a34;
    X[0] = (uint64_t)(X[24] + 2128);
    X[19] = (int64_t)(int32_t)X[19];
    X[1] = (uint64_t)(0);
    X[0] = *(uint64_t*)((X[0] + 64));
    /* nop */
loc_8a20:
    SET_FLAGS_SUB64(X[1], X[19], X[1] - (X[19]));
    X[3] = *(uint32_t*)((X[0] + (X[1] << 2)));
    *(uint32_t*)((X[20] + (X[1] << 2))) = (uint32_t)X[3];
    X[1] = (uint64_t)(X[1] + 1);
    if (COND_ne()) goto loc_8a20;
loc_8a34:
    X[24] = (uint64_t)(X[24] + 2128);
    X[0] = (int64_t)*(int32_t*)((X[28] + 48));
    X[3] = (int64_t)*(int32_t*)(((X[28] + 48)) + 4);
    X[2] = *(uint64_t*)((X[24] + 56));
    X[1] = *(uint64_t*)((X[28] + 8));
    X[2] = *(uint32_t*)((X[2] + (X[3] << 2)));
    SET_FLAGS_SUB32(((uint32_t)X[2]), 0, ((uint32_t)X[2]) - (0));
    X[2] = (uint32_t)(COND_ne() ? 1 : 0);
    *(uint8_t*)((X[1] + X[0])) = (uint8_t)X[2];
    X[20] = *(uint32_t*)((X[28] + 48));
loc_8a58:
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[0] = (uint32_t)(((uint32_t)X[20]));
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    X[27] = *(uint64_t*)((SP + 80));
    X[28] = *(uint64_t*)(((SP + 80)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 112;
    return;
loc_8a78:
    X[20] = (uint32_t)(((uint32_t)X[5]));
    SET_FLAGS_SUB32(((uint32_t)X[6]), 0, ((uint32_t)X[6]) - (0));
    if (COND_le()) goto loc_8acc;
loc_8a84:
    X[1] = (uint64_t)(1);
    goto loc_8a98;
loc_8a8c:
    X[1] = (uint64_t)(X[1] + 1);
    SET_FLAGS_SUB32(((uint32_t)X[6]), ((uint32_t)X[1]), ((uint32_t)X[6]) - (((uint32_t)X[1])));
    if (COND_lt()) goto loc_8acc;
loc_8a98:
    X[2] = *(uint32_t*)((X[7] + (X[1] << 2)));
    X[0] = *(uint32_t*)((X[4] + (X[1] << 2)));
    SET_FLAGS_SUB32(((uint32_t)X[2]), ((uint32_t)X[0]), ((uint32_t)X[2]) - (((uint32_t)X[0])));
    if (COND_eq()) goto loc_8a8c;
    X[5] = (uint64_t)(X[5] + 1);
    SET_FLAGS_SUB32(((uint32_t)X[8]), ((uint32_t)X[5]), ((uint32_t)X[8]) - (((uint32_t)X[5])));
    if (COND_lt()) goto loc_897c;
    X[4] = *(uint64_t*)((X[9] + (X[5] << 3)));
    X[20] = (uint32_t)(((uint32_t)X[5]));
    X[0] = *(uint32_t*)(X[4]);
    SET_FLAGS_SUB32(((uint32_t)X[6]), ((uint32_t)X[0]), ((uint32_t)X[6]) - (((uint32_t)X[0])));
    if (COND_ne()) goto loc_8970;
    goto loc_8a84;
loc_8acc:
    SET_FLAGS_SUB32(((uint32_t)X[21]), 1261, ((uint32_t)X[21]) - (1261));
    if (COND_eq()) goto loc_8a58;
    X[1] = *(uint32_t*)((SP + 108));
    X[2] = (uint32_t)(((uint32_t)X[21]));
    X[0] = (uint64_t)(X[28]);
    X[3] = (uint32_t)(((uint32_t)X[20]));
    fn_744c();
    X[0] = (uint32_t)(((uint32_t)X[20]));
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    X[27] = *(uint64_t*)((SP + 80));
    X[28] = *(uint64_t*)(((SP + 80)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 112;
    return;
loc_8b08:
    X[1] = (int64_t)*(int32_t*)((X[22] + (X[25] << 2)));
    goto loc_8838;
loc_8b10:
    X[1] = (uint32_t)(((uint32_t)X[20]));
    X[0] = (uint64_t)(X[28]);
    fn_72cc();
    X[20] = *(uint32_t*)((X[28] + 48));
    goto loc_8994;
loc_8b24:
    X[1] = *(uint32_t*)((SP + 108));
    X[0] = (uint64_t)(X[28]);
    X[3] = (uint32_t)(((uint32_t)X[26]));
    X[2] = (uint32_t)(((uint32_t)X[21]));
    fn_744c();
    X[0] = (uint64_t)(X[24] + 2128);
    X[19] = *(uint32_t*)((X[0] + 72));
    goto loc_8a08;
loc_8b44:
    SET_FLAGS_SUB32(((uint32_t)X[2]), 272, ((uint32_t)X[2]) - (272));
    if (COND_ne()) goto loc_8b6c;
    X[0] = *(uint64_t*)((X[0] + 64));
    goto loc_8b60;
loc_8b54:
    X[0] = (uint64_t)(X[0] + 4);
    SET_FLAGS_SUB32(((uint32_t)X[21]), ((uint32_t)X[2]), ((uint32_t)X[21]) - (((uint32_t)X[2])));
    if (COND_eq()) goto loc_8838;
loc_8b60:
    X[2] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[2]) != 0) goto loc_8b54;
    goto loc_87e8;
loc_8b6c:
    SET_FLAGS_SUB32(((uint32_t)X[2]), 273, ((uint32_t)X[2]) - (273));
    if (COND_ne()) goto loc_87e8;
    X[0] = *(uint64_t*)((X[0] + 64));
    goto loc_8b88;
loc_8b7c:
    X[0] = (uint64_t)(X[0] + 4);
    SET_FLAGS_SUB32(((uint32_t)X[21]), ((uint32_t)X[2]), ((uint32_t)X[21]) - (((uint32_t)X[2])));
    if (COND_eq()) goto loc_87e8;
loc_8b88:
    X[2] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[2]) != 0) goto loc_8b7c;
    X[0] = *(uint32_t*)((SP + 104));
    SET_FLAGS_SUB32(((uint32_t)X[21]), 1261, ((uint32_t)X[21]) - (1261));
    if (COND_ne()) SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    else { flag_N = (4 >> 3)&1; flag_Z = (4 >> 2)&1; flag_C = (4 >> 1)&1; flag_V = 4&1; }
    if (COND_eq()) goto loc_87e8;
    goto loc_8838;
loc_8ba4:
    X[19] = (uint32_t)(0);
    goto loc_88d4;
loc_8bac:
    X[0] = (uint64_t)(0x1e000);
    X[0] = (uint64_t)(X[0] + 952);
    X[0] = (uint64_t)(X[0] + 48);
    fn_7230();
    /* nop */
}

/* Function makeinit at 0x8bc0 */
void fn_8bc0(void) {
    SP += -48;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[2] = (uint32_t)(2);
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint64_t)(X[0]);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[21] = (uint32_t)(((uint32_t)X[1]) & 255);
    X[0] = *(uint64_t*)((X[0] + 8));
    *(uint32_t*)((X[19] + 48)) = (uint32_t)X[2];
    *(uint8_t*)((X[0] + 2)) = 0;
    X[0] = *(uint64_t*)((X[19] + 24));
    X[1] = *(uint64_t*)((X[19] + 72));
    X[0] = *(uint64_t*)((X[0] + 16));
    X[20] = *(uint32_t*)(X[1]);
    fn_plt_free();
    X[22] = *(uint64_t*)((X[19] + 24));
    X[0] = (uint32_t)(((uint32_t)X[20]) + 1);
    X[1] = (uint64_t)(4);
    X[0] = (int64_t)(int32_t)X[0];
    *(uint64_t*)((X[22] + 16)) = 0ULL;
    fn_plt_calloc();
    if (X[0] == 0) goto loc_8d14;
    *(uint64_t*)((X[22] + 16)) = X[0];
    if (((((uint32_t)X[20]) >> 31) & 1) != 0) goto loc_8c40;
    X[5] = *(uint64_t*)((X[19] + 72));
    X[4] = (int64_t)(int32_t)X[20];
    X[1] = (uint64_t)(0);
loc_8c2c:
    X[3] = *(uint32_t*)((X[5] + (X[1] << 2)));
    SET_FLAGS_SUB64(X[4], X[1], X[4] - (X[1]));
    *(uint32_t*)((X[0] + (X[1] << 2))) = (uint32_t)X[3];
    X[1] = (uint64_t)(X[1] + 1);
    if (COND_ne()) goto loc_8c2c;
loc_8c40:
    X[1] = *(uint32_t*)((X[0] + 4));
    X[0] = *(uint32_t*)((X[19] + 52));
    SET_FLAGS_SUB32(((uint32_t)X[1]), ((uint32_t)X[0]), ((uint32_t)X[1]) - (((uint32_t)X[0])));
    if (COND_ne()) goto loc_8c5c;
    X[0] = *(uint64_t*)((X[19] + 8));
    X[1] = (uint32_t)(1);
    *(uint8_t*)((X[0] + 2)) = (uint8_t)X[1];
loc_8c5c:
    X[0] = *(uint64_t*)(X[19]);
    X[1] = (uint32_t)(0);
    X[2] = *(uint64_t*)((X[0] + 48));
    X[0] = *(uint64_t*)((X[0] + 64));
    X[2] = (uint64_t)(X[2] << 3);
    fn_plt_memset();
    X[3] = *(uint64_t*)(X[19]);
    X[0] = (uint64_t)(X[19]);
    X[2] = (uint32_t)(1261);
    X[1] = (uint32_t)(2);
    *(uint64_t*)((X[3] + 56)) = 0ULL;
    fn_86f0();
    *(uint32_t*)((X[19] + 48)) = (uint32_t)X[0];
    if (((((uint32_t)X[21]) >> 0) & 1) == 0) goto loc_8d04;
    X[1] = *(uint64_t*)((X[19] + 24));
    X[0] = (uint32_t)(((uint32_t)X[20]) - 1);
    X[2] = *(uint64_t*)((X[1] + 16));
    *(uint32_t*)(X[2]) = (uint32_t)X[0];
    SET_FLAGS_SUB32(((uint32_t)X[20]), 0, ((uint32_t)X[20]) - (0));
    if (COND_le()) goto loc_8cd4;
    X[20] = (X[20] & 0xffffffffULL) << 2;
    X[3] = *(uint64_t*)(X[1]);
    X[1] = (uint64_t)(0);
    /* nop */
    /* nop */
loc_8cc0:
    X[0] = *(uint32_t*)((X[2] + X[1]));
    *(uint32_t*)((X[3] + X[1])) = (uint32_t)X[0];
    X[1] = (uint64_t)(X[1] + 4);
    SET_FLAGS_SUB64(X[1], X[20], X[1] - (X[20]));
    if (COND_ne()) goto loc_8cc0;
loc_8cd4:
    X[0] = *(uint64_t*)((X[19] + 8));
    X[1] = *(uint8_t*)((X[0] + 2));
    *(uint8_t*)(X[0]) = (uint8_t)X[1];
    X[0] = *(uint32_t*)((X[19] + 48));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 2, ((uint32_t)X[0]) - (2));
    if (COND_eq()) goto loc_8d04;
    X[1] = *(uint64_t*)((X[19] + 24));
    X[1] = *(uint64_t*)((X[1] + (((int64_t)(int32_t)((uint32_t)X[0])) << 3)));
    X[0] = *(uint32_t*)(X[1]);
    X[0] = (uint32_t)(((uint32_t)X[0]) - 1);
    *(uint32_t*)(X[1]) = (uint32_t)X[0];
    X[0] = *(uint32_t*)((X[19] + 48));
loc_8d04:
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_8d14:
    X[0] = (uint64_t)(0x1e000);
    X[0] = (uint64_t)(X[0] + 952);
    X[0] = (uint64_t)(X[0] + 56);
    fn_7230();
}

/* Function mkdfa at 0x8d24 */
void fn_8d24(void) {
    SP += -64;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint64_t)(X[0]);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[21] = (uint64_t)(0x40000);
    X[19] = (uint64_t)(X[21] + 2128);
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    X[24] = (uint32_t)(((uint32_t)X[1]) & 255);
    *(uint64_t*)((X[21] + 2128)) = X[0];
    *(uint64_t*)((X[19] + 16)) = X[0];
    fn_8600();
    X[2] = (uint64_t)(0);
    X[22] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(0);
    X[0] = (uint32_t)(271);
    fn_9ca0();
    X[1] = (uint64_t)(X[0]);
    X[2] = (uint64_t)(0);
    X[0] = (uint32_t)(276);
    fn_9ca0();
    X[1] = (uint64_t)(X[0]);
    X[2] = (uint64_t)(X[22]);
    X[0] = (uint32_t)(344);
    fn_9ca0();
    X[22] = (uint64_t)(X[0]);
    X[2] = (uint64_t)(0);
    X[1] = (uint64_t)(0);
    X[0] = (uint32_t)(269);
    fn_9ca0();
    X[1] = (uint64_t)(X[22]);
    X[2] = (uint64_t)(X[0]);
    X[0] = (uint32_t)(344);
    fn_9ca0();
    X[22] = (uint64_t)(X[0]);
    *(uint64_t*)((X[19] + 32)) = 0ULL;
    fn_6bc0();
    X[23] = *(uint32_t*)((X[19] + 32));
    X[2] = (uint32_t)(24);
    X[1] = (uint64_t)(80);
    X[0] = (uint64_t)(1);
    X[1] = X[1] + (int64_t)(int32_t)X[23] * (int64_t)(int32_t)X[2];
    fn_plt_calloc();
    if (X[0] == 0) goto loc_8ea0;
    X[1] = (uint64_t)(X[22]);
    X[23] = (uint32_t)(((uint32_t)X[23]) - 1);
    *(uint32_t*)((X[0] + 52)) = (uint32_t)X[23];
    X[19] = (uint64_t)(X[0]);
    fn_7870();
    X[0] = (uint64_t)(X[22]);
    fn_6c80();
    X[0] = *(uint32_t*)((X[19] + 32));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 2, ((uint32_t)X[0]) - (2));
    if (COND_gt()) goto loc_8e08;
    X[0] = (uint64_t)(X[19]);
    X[1] = (uint32_t)(1);
    fn_72cc();
loc_8e08:
    X[0] = *(uint64_t*)((X[19] + 72));
    X[1] = (uint64_t)(4);
    X[22] = *(uint64_t*)((X[19] + 24));
    X[0] = (int64_t)*(int32_t*)(X[0]);
    fn_plt_calloc();
    if (X[0] == 0) goto loc_8ea0;
    *(uint64_t*)(X[22]) = X[0];
    X[1] = (uint64_t)(4);
    X[0] = (uint64_t)(1);
    fn_plt_calloc();
    X[2] = (uint64_t)(X[0]);
    if (X[0] == 0) goto loc_8ea0;
    *(uint64_t*)((X[22] + 8)) = X[2];
    X[1] = (uint32_t)(((uint32_t)X[24]));
    *(uint64_t*)(X[2]) = 0ULL;
    X[0] = (uint64_t)(X[19]);
    fn_8bc0();
    X[1] = (uint32_t)(((uint32_t)X[0]));
    *(uint8_t*)((X[19] + 36)) = (uint8_t)X[24];
    X[0] = (uint64_t)(X[20]);
    *(uint32_t*)((X[19] + 44)) = (uint32_t)X[1];
    fn_b900();
    *(uint64_t*)((X[19] + 16)) = X[0];
    X[1] = (uint64_t)(X[21] + 2128);
    X[2] = *(uint64_t*)((X[21] + 2128));
    X[0] = *(uint64_t*)((X[1] + 16));
    SET_FLAGS_SUB64(X[2], 0, X[2] - (0));
    if (COND_ne()) SET_FLAGS_SUB64(X[0], X[2], X[0] - (X[2]));
    else { flag_N = (4 >> 3)&1; flag_Z = (4 >> 2)&1; flag_C = (4 >> 1)&1; flag_V = 4&1; }
    if (COND_eq()) goto loc_8e88;
    X[0] = (uint64_t)(X[2]);
    fn_plt_free();
    *(uint64_t*)((X[21] + 2128)) = 0ULL;
loc_8e88:
    X[0] = (uint64_t)(X[19]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    return;
loc_8ea0:
    X[0] = (uint64_t)(0x1e000);
    X[0] = (uint64_t)(X[0] + 952);
    X[0] = (uint64_t)(X[0] + 72);
    fn_7230();
}

/* Function makedfa at 0x8eb0 */
void fn_8eb0(void) {
    SP += -80;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    X[24] = (uint64_t)(0x40000);
    X[2] = (uint64_t)(X[24] + 2128);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[21] = (uint32_t)(((uint32_t)X[1]) & 255);
    *(uint64_t*)((SP + 64)) = X[25];
    X[25] = (uint64_t)(X[0]);
    X[0] = *(uint64_t*)((X[2] + 56));
    if (X[0] == 0) goto loc_9068;
loc_8edc:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3640));
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) != 0) goto loc_904c;
    X[0] = (uint64_t)(X[24] + 2128);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[22] = (uint64_t)(X[0] + 128);
    X[19] = (uint64_t)(0);
    X[0] = *(uint32_t*)((X[0] + 124));
    X[23] = (int64_t)(int32_t)X[0];
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    if (COND_gt()) goto loc_8f1c;
    goto loc_8f70;
loc_8f10:
    X[19] = (uint64_t)(X[19] + 1);
    SET_FLAGS_SUB64(X[19], X[23], X[19] - (X[23]));
    if (COND_eq()) goto loc_8f70;
loc_8f1c:
    X[20] = *(uint64_t*)((X[22] + (X[19] << 3)));
    X[2] = *(uint8_t*)((X[20] + 36));
    SET_FLAGS_SUB32(((uint32_t)X[2]), ((uint32_t)X[21]), ((uint32_t)X[2]) - (((uint32_t)X[21])));
    if (COND_ne()) goto loc_8f10;
    X[0] = *(uint64_t*)((X[20] + 16));
    X[1] = (uint64_t)(X[25]);
    fn_plt_strcmp();
    if (((uint32_t)X[0]) != 0) goto loc_8f10;
    X[0] = (uint64_t)(0x40000);
    X[0] = (uint64_t)(X[0] + 656);
    X[25] = *(uint64_t*)((SP + 64));
    X[1] = *(uint32_t*)((X[0] + 8));
    *(uint32_t*)((X[20] + 40)) = (uint32_t)X[1];
    X[1] = (uint32_t)(((uint32_t)X[1]) + 1);
    *(uint32_t*)((X[0] + 8)) = (uint32_t)X[1];
    X[0] = (uint64_t)(X[20]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 80;
    return;
loc_8f70:
    X[1] = (uint32_t)(((uint32_t)X[21]));
    X[0] = (uint64_t)(X[25]);
    fn_8d24();
    X[21] = (uint64_t)(0x40000);
    X[3] = (uint64_t)(X[24] + 2128);
    X[1] = (uint64_t)(X[21] + 656);
    X[20] = (uint64_t)(X[0]);
    X[22] = *(uint32_t*)((X[1] + 8));
    X[4] = *(uint32_t*)((X[3] + 124));
    X[23] = (uint32_t)(((uint32_t)X[22]) + 1);
    SET_FLAGS_SUB32(((uint32_t)X[4]), 127, ((uint32_t)X[4]) - (127));
    if (COND_le()) goto loc_9018;
    X[3] += 128;
    X[1] = *(uint64_t*)(X[3]);
    X[19] = (uint32_t)(0);
    X[0] = (uint64_t)(1);
    X[1] = *(uint32_t*)((X[1] + 40));
loc_8fb0:
    X[2] = *(uint64_t*)((X[3] + (X[0] << 3)));
    X[2] = *(uint32_t*)((X[2] + 40));
    SET_FLAGS_SUB32(((uint32_t)X[2]), ((uint32_t)X[1]), ((uint32_t)X[2]) - (((uint32_t)X[1])));
    X[19] = (uint32_t)(COND_ge() ? ((uint32_t)X[19]) : ((uint32_t)X[0]));
    X[0] = (uint64_t)(X[0] + 1);
    X[1] = (uint32_t)(COND_ge() ? ((uint32_t)X[1]) : ((uint32_t)X[2]));
    SET_FLAGS_SUB32(((uint32_t)X[4]), ((uint32_t)X[0]), ((uint32_t)X[4]) - (((uint32_t)X[0])));
    if (COND_gt()) goto loc_8fb0;
    X[0] = (uint64_t)(X[24] + 2128);
    X[0] = (uint64_t)(X[0] + 128);
    X[0] = *(uint64_t*)((X[0] + (((int64_t)(int32_t)((uint32_t)X[19])) << 3)));
    if (X[0] == 0) goto loc_8fe4;
    fn_6720();
loc_8fe4:
    X[24] = (uint64_t)(X[24] + 2128);
    X[21] = (uint64_t)(X[21] + 656);
    X[24] = (uint64_t)(X[24] + 128);
    X[0] = (uint64_t)(X[20]);
    X[25] = *(uint64_t*)((SP + 64));
    *(uint32_t*)((X[21] + 8)) = (uint32_t)X[23];
    *(uint64_t*)((X[24] + (((int64_t)(int32_t)((uint32_t)X[19])) << 3))) = X[20];
    *(uint32_t*)((X[20] + 40)) = (uint32_t)X[22];
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 80;
    return;
loc_9018:
    X[0] = (uint64_t)(X[3] + 128);
    X[2] = (uint32_t)(((uint32_t)X[4]) + 1);
    *(uint32_t*)((X[1] + 8)) = (uint32_t)X[23];
    *(uint32_t*)((X[3] + 124)) = (uint32_t)X[2];
    *(uint64_t*)((X[0] + (((int64_t)(int32_t)((uint32_t)X[4])) << 3))) = X[20];
    X[0] = (uint64_t)(X[20]);
    *(uint32_t*)((X[20] + 40)) = (uint32_t)X[22];
    X[25] = *(uint64_t*)((SP + 64));
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 80;
    return;
loc_904c:
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[1] = (uint32_t)(((uint32_t)X[21]));
    X[0] = (uint64_t)(X[25]);
    X[25] = *(uint64_t*)((SP + 64));
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 80;
    fn_8d24(); return;
loc_9068:
    X[0] = (uint64_t)(0x1e000);
    X[0] = (uint64_t)(X[0] + 952);
    X[0] = (uint64_t)(X[0] + 80);
    fn_7248();
    goto loc_8edc;
    /* nop */
}

/* Function match at 0x9080 */
void fn_9080(void) {
    SP += -80;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint64_t)(X[0]);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[0] = *(uint32_t*)((X[0] + 32));
    X[21] = *(uint32_t*)((X[20] + 44));
    SET_FLAGS_SUB32(((uint32_t)X[0]), ((uint32_t)X[21]), ((uint32_t)X[0]) - (((uint32_t)X[21])));
    if (COND_le()) goto loc_9148;
    X[0] = *(uint64_t*)((X[20] + 8));
    X[0] = *(uint8_t*)((X[0] + ((int64_t)(int32_t)((uint32_t)X[21]))));
    if (((uint32_t)X[0]) != 0) goto loc_911c;
    X[19] = (uint64_t)(X[1]);
    X[22] = (uint64_t)(SP + 76);
    *(uint64_t*)((SP + 48)) = X[23];
    goto loc_90dc;
loc_90c0:
    X[1] = *(uint64_t*)((X[20] + 8));
    X[1] = *(uint8_t*)((X[1] + ((int64_t)(int32_t)((uint32_t)X[0]))));
    if (((uint32_t)X[1]) != 0) goto loc_9118;
loc_90cc:
    X[1] = *(uint8_t*)(X[19]);
    if (((uint32_t)X[1]) == 0) goto loc_9130;
    X[19] = (uint64_t)(X[19] + ((int64_t)(int32_t)((uint32_t)X[23])));
    X[21] = (uint32_t)(((uint32_t)X[0]));
loc_90dc:
    X[1] = (uint64_t)(X[19]);
    X[0] = (uint64_t)(X[22]);
    fn_f144();
    X[23] = (uint32_t)(((uint32_t)X[0]));
    X[0] = *(uint64_t*)(X[20]);
    X[1] = (uint32_t)(((uint32_t)X[21]));
    X[2] = *(uint32_t*)((SP + 76));
    fn_6b60();
    if (((uint32_t)X[0]) != 0) goto loc_90c0;
    X[1] = (uint32_t)(((uint32_t)X[21]));
    X[0] = (uint64_t)(X[20]);
    fn_86f0();
    X[1] = *(uint64_t*)((X[20] + 8));
    X[1] = *(uint8_t*)((X[1] + ((int64_t)(int32_t)((uint32_t)X[0]))));
    if (((uint32_t)X[1]) == 0) goto loc_90cc;
loc_9118:
    X[23] = *(uint64_t*)((SP + 48));
loc_911c:
    X[0] = (uint32_t)(1);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 80;
    return;
loc_9130:
    X[23] = *(uint64_t*)((SP + 48));
    X[0] = (uint32_t)(0);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 80;
    return;
loc_9148:
    X[3] = (uint64_t)(0x1e000);
    X[3] = (uint64_t)(X[3] + 952);
    X[1] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(0x17000);
    X[3] = (uint64_t)(X[3] + 88);
    X[1] = (uint64_t)(X[1] + 328);
    X[0] = (uint64_t)(X[0] + 336);
    X[2] = (uint32_t)(707);
    *(uint64_t*)((SP + 48)) = X[23];
    fn_plt___assert_fail();
}

/* Function pmatch at 0x9170 */
void fn_9170(void) {
    SP += -96;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    X[25] = (uint64_t)(X[0]);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    X[0] = *(uint32_t*)((X[0] + 32));
    X[26] = *(uint32_t*)((X[25] + 44));
    SET_FLAGS_SUB32(((uint32_t)X[0]), ((uint32_t)X[26]), ((uint32_t)X[0]) - (((uint32_t)X[26])));
    if (COND_le()) goto loc_92e4;
    X[24] = (uint64_t)(0x40000);
    X[23] = (uint64_t)(X[24] + 2128);
    X[22] = (uint64_t)(X[1]);
    X[21] = (uint64_t)(SP + 92);
    X[0] = (uint32_t)(4294967295);
    *(uint64_t*)((X[23] + 1152)) = X[1];
    *(uint32_t*)((X[23] + 1160)) = (uint32_t)X[0];
    /* nop */
    /* nop */
loc_91c0:
    X[19] = (uint64_t)(X[22]);
    goto loc_91ec;
loc_91c8:
    X[1] = *(uint32_t*)((X[25] + 32));
    SET_FLAGS_SUB32(((uint32_t)X[1]), ((uint32_t)X[0]), ((uint32_t)X[1]) - (((uint32_t)X[0])));
    if (COND_le()) goto loc_92c0;
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_eq()) goto loc_9234;
    X[1] = *(uint8_t*)(X[19]);
    if (((uint32_t)X[1]) == 0) goto loc_925c;
    X[19] = (uint64_t)(X[19] + ((int64_t)(int32_t)((uint32_t)X[20])));
    X[26] = (uint32_t)(((uint32_t)X[0]));
loc_91ec:
    X[0] = *(uint64_t*)((X[25] + 8));
    X[0] = *(uint8_t*)((X[0] + ((int64_t)(int32_t)((uint32_t)X[26]))));
    if (((uint32_t)X[0]) == 0) goto loc_9200;
    X[0] = (uint64_t)(X[19] - X[22]);
    *(uint32_t*)((X[23] + 1160)) = (uint32_t)X[0];
loc_9200:
    X[1] = (uint64_t)(X[19]);
    X[0] = (uint64_t)(X[21]);
    fn_f144();
    X[20] = (uint32_t)(((uint32_t)X[0]));
    X[0] = *(uint64_t*)(X[25]);
    X[1] = (uint32_t)(((uint32_t)X[26]));
    X[2] = *(uint32_t*)((SP + 92));
    fn_6b60();
    if (((uint32_t)X[0]) != 0) goto loc_91c8;
    X[1] = (uint32_t)(((uint32_t)X[26]));
    X[0] = (uint64_t)(X[25]);
    fn_86f0();
    goto loc_91c8;
loc_9234:
    X[0] = *(uint32_t*)((X[23] + 1160));
    if (((((uint32_t)X[0]) >> 31) & 1) == 0) goto loc_9270;
loc_923c:
    X[0] = *(uint8_t*)(X[22]);
    if (((uint32_t)X[0]) == 0) goto loc_92a4;
    X[1] = (uint64_t)(X[22]);
    X[0] = (uint64_t)(X[21]);
    X[26] = (uint32_t)(2);
    fn_f144();
    X[22] = (uint64_t)(X[22] + ((int64_t)(int32_t)((uint32_t)X[0])));
    goto loc_91c0;
loc_925c:
    X[1] = *(uint64_t*)((X[25] + 8));
    X[0] = *(uint8_t*)((X[1] + ((int64_t)(int32_t)((uint32_t)X[0]))));
    if (((uint32_t)X[0]) != 0) goto loc_9294;
    X[19] = *(uint32_t*)((X[23] + 1160));
    if (((((uint32_t)X[19]) >> 31) & 1) != 0) goto loc_923c;
loc_9270:
    X[24] = (uint64_t)(X[24] + 2128);
    X[0] = (uint32_t)(1);
    *(uint64_t*)((X[24] + 1152)) = X[22];
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 96;
    return;
loc_9294:
    X[19] = (uint32_t)(((uint32_t)X[19]) - ((uint32_t)X[22]));
    *(uint32_t*)((X[23] + 1160)) = (uint32_t)X[19];
    if (((((uint32_t)X[19]) >> 31) & 1) != 0) goto loc_923c;
    goto loc_9270;
loc_92a4:
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[0] = (uint32_t)(0);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 96;
    return;
loc_92c0:
    X[3] = (uint64_t)(0x1e000);
    X[3] = (uint64_t)(X[3] + 952);
    X[1] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(0x17000);
    X[3] = (uint64_t)(X[3] + 96);
    X[1] = (uint64_t)(X[1] + 328);
    X[0] = (uint64_t)(X[0] + 336);
    X[2] = (uint32_t)(752);
    fn_plt___assert_fail();
loc_92e4:
    X[3] = (uint64_t)(0x1e000);
    X[3] = (uint64_t)(X[3] + 952);
    X[1] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(0x17000);
    X[3] = (uint64_t)(X[3] + 96);
    X[1] = (uint64_t)(X[1] + 328);
    X[0] = (uint64_t)(X[0] + 336);
    X[2] = (uint32_t)(736);
    fn_plt___assert_fail();
}

/* Function nematch at 0x9308 */
void fn_9308(void) {
    SP += -96;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint64_t)(X[0]);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    X[0] = *(uint32_t*)((X[0] + 32));
    X[26] = *(uint32_t*)((X[20] + 44));
    SET_FLAGS_SUB32(((uint32_t)X[0]), ((uint32_t)X[26]), ((uint32_t)X[0]) - (((uint32_t)X[26])));
    if (COND_le()) goto loc_9448;
    X[24] = (uint64_t)(0x40000);
    X[23] = (uint64_t)(X[24] + 2128);
    X[0] = (uint32_t)(4294967295);
    X[22] = (uint64_t)(X[1]);
    X[21] = (uint64_t)(SP + 92);
    *(uint64_t*)((X[23] + 1152)) = X[1];
    *(uint32_t*)((X[23] + 1160)) = (uint32_t)X[0];
    X[0] = *(uint8_t*)(X[1]);
    if (((uint32_t)X[0]) == 0) goto loc_93e4;
    /* nop */
    /* nop */
loc_9360:
    X[19] = (uint64_t)(X[22]);
    goto loc_9380;
loc_9368:
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_eq()) goto loc_93cc;
loc_9370:
    X[1] = *(uint8_t*)(X[19]);
    if (((uint32_t)X[1]) == 0) goto loc_9400;
    X[19] = (uint64_t)(X[19] + ((int64_t)(int32_t)((uint32_t)X[25])));
    X[26] = (uint32_t)(((uint32_t)X[0]));
loc_9380:
    X[0] = *(uint64_t*)((X[20] + 8));
    X[0] = *(uint8_t*)((X[0] + ((int64_t)(int32_t)((uint32_t)X[26]))));
    if (((uint32_t)X[0]) == 0) goto loc_9394;
    X[0] = (uint64_t)(X[19] - X[22]);
    *(uint32_t*)((X[23] + 1160)) = (uint32_t)X[0];
loc_9394:
    X[1] = (uint64_t)(X[19]);
    X[0] = (uint64_t)(X[21]);
    fn_f144();
    X[25] = (uint32_t)(((uint32_t)X[0]));
    X[0] = *(uint64_t*)(X[20]);
    X[1] = (uint32_t)(((uint32_t)X[26]));
    X[2] = *(uint32_t*)((SP + 92));
    fn_6b60();
    if (((uint32_t)X[0]) != 0) goto loc_9368;
    X[1] = (uint32_t)(((uint32_t)X[26]));
    X[0] = (uint64_t)(X[20]);
    fn_86f0();
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_ne()) goto loc_9370;
loc_93cc:
    X[0] = *(uint32_t*)((X[23] + 1160));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    if (COND_gt()) goto loc_9418;
loc_93d8:
    X[22] += 1;
    X[0] = *(uint8_t*)(X[22]);
    X[26] = (uint32_t)(2);
    if (((uint32_t)X[0]) != 0) goto loc_9360;
loc_93e4:
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[0] = (uint32_t)(0);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 96;
    return;
loc_9400:
    X[1] = *(uint64_t*)((X[20] + 8));
    X[0] = *(uint8_t*)((X[1] + ((int64_t)(int32_t)((uint32_t)X[0]))));
    if (((uint32_t)X[0]) != 0) goto loc_943c;
    X[19] = *(uint32_t*)((X[23] + 1160));
loc_9410:
    SET_FLAGS_SUB32(((uint32_t)X[19]), 0, ((uint32_t)X[19]) - (0));
    if (COND_le()) goto loc_93d8;
loc_9418:
    X[24] = (uint64_t)(X[24] + 2128);
    X[0] = (uint32_t)(1);
    *(uint64_t*)((X[24] + 1152)) = X[22];
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 96;
    return;
loc_943c:
    X[19] = (uint32_t)(((uint32_t)X[19]) - ((uint32_t)X[22]));
    *(uint32_t*)((X[23] + 1160)) = (uint32_t)X[19];
    goto loc_9410;
loc_9448:
    X[3] = (uint64_t)(0x1e000);
    X[3] = (uint64_t)(X[3] + 952);
    X[1] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(0x17000);
    X[3] = (uint64_t)(X[3] + 104);
    X[1] = (uint64_t)(X[1] + 328);
    X[0] = (uint64_t)(X[0] + 336);
    X[2] = (uint32_t)(792);
    fn_plt___assert_fail();
}

/* Function fnematch at 0x946c */
void fn_946c(void) {
    SP += -144;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[22] = (uint64_t)(0x40000);
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    X[23] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[22] + 2128);
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    X[25] = (uint64_t)(X[1]);
    X[1] = (uint64_t)(0x17000);
    *(uint64_t*)((SP + 80)) = X[27];
    *(uint64_t*)(((SP + 80)) + 8) = X[28];
    X[1] = (uint64_t)(X[1] + 360);
    X[27] = (uint64_t)(X[3]);
    X[26] = *(uint64_t*)(X[2]);
    *(uint64_t*)((SP + 104)) = X[1];
    X[24] = *(uint32_t*)((X[23] + 44));
    X[1] = (uint64_t)(SP + 136);
    *(uint64_t*)((SP + 112)) = X[1];
    *(uint64_t*)(((SP + 112)) + 8) = X[2];
    X[28] = (uint64_t)(SP + 128);
    X[19] = (uint64_t)(X[26]);
    X[2] = *(uint32_t*)(X[3]);
    X[20] = (uint64_t)(X[26]);
    *(uint32_t*)((SP + 100)) = (uint32_t)X[4];
    *(uint32_t*)((SP + 128)) = (uint32_t)X[2];
    *(uint64_t*)((SP + 136)) = X[26];
    *(uint64_t*)((X[0] + 1160)) = 0ULL;
    /* nop */
    /* nop */
loc_94e0:
    X[0] = (uint64_t)(X[26] - X[19]);
    SET_FLAGS_SUB64(X[0], 3, X[0] - (3));
    if (COND_le()) goto loc_9578;
loc_94ec:
    X[21] = (uint64_t)(SP + 132);
    X[1] = (uint64_t)(X[19]);
    X[0] = (uint64_t)(X[21]);
    fn_f144();
    X[2] = *(uint32_t*)((SP + 132));
    X[19] = (uint64_t)(X[19] + ((int64_t)(int32_t)((uint32_t)X[0])));
    X[0] = *(uint64_t*)(X[23]);
    X[1] = (uint32_t)(((uint32_t)X[24]));
    fn_6b60();
    if (((uint32_t)X[0]) == 0) goto loc_95c0;
loc_9514:
    X[1] = *(uint64_t*)((X[23] + 8));
    X[1] = *(uint8_t*)((X[1] + ((int64_t)(int32_t)((uint32_t)X[0]))));
    if (((uint32_t)X[1]) == 0) goto loc_9534;
    X[3] = (uint64_t)(X[22] + 2128);
    X[1] = (uint64_t)(X[19] - X[20]);
    *(uint64_t*)((X[3] + 1152)) = X[20];
    if (((uint32_t)X[2]) == 0) goto loc_95d4;
    *(uint32_t*)((X[3] + 1160)) = (uint32_t)X[1];
loc_9534:
    SET_FLAGS_SUB32(((uint32_t)X[2]), 0, ((uint32_t)X[2]) - (0));
    if (COND_ne()) SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    else { flag_N = (4 >> 3)&1; flag_Z = (4 >> 2)&1; flag_C = (4 >> 1)&1; flag_V = 4&1; }
    if (COND_ne()) goto loc_9640;
    X[0] = (uint64_t)(X[22] + 2128);
    X[0] = *(uint32_t*)((X[0] + 1160));
    if (((uint32_t)X[0]) != 0) goto loc_95e0;
loc_954c:
    X[1] = (uint64_t)(X[20]);
    X[0] = (uint64_t)(X[21]);
    fn_f144();
    X[20] = (uint64_t)(X[20] + ((int64_t)(int32_t)((uint32_t)X[0])));
    X[1] = *(uint32_t*)((SP + 132));
    if (((uint32_t)X[1]) == 0) goto loc_95e0;
    X[19] = (uint64_t)(X[20]);
    X[24] = (uint32_t)(2);
    X[0] = (uint64_t)(X[26] - X[19]);
    SET_FLAGS_SUB64(X[0], 3, X[0] - (3));
    if (COND_gt()) goto loc_94ec;
loc_9578:
    X[0] = *(uint64_t*)((SP + 136));
    X[21] = (uint64_t)(X[26] + 4);
    X[2] = *(uint32_t*)((SP + 128));
    X[0] = (uint64_t)(X[0] + ((int64_t)(int32_t)((uint32_t)X[2])));
    SET_FLAGS_SUB64(X[21], X[0], X[21] - (X[0]));
    if (COND_hi()) goto loc_9648;
loc_9590:
    X[0] = (uint64_t)(X[25]);
    fn_plt_getc();
    SET_FLAGS_ADD32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) + (1));
    *(uint32_t*)((SP + 132)) = (uint32_t)X[0];
    X[0] = (uint32_t)(COND_ne() ? ((uint32_t)X[0]) : 0U);
    *(uint8_t*)(X[26]) = (uint8_t)X[0];
    X[26] += 1;
    X[0] = *(uint32_t*)((SP + 132));
    SET_FLAGS_ADD32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) + (1));
    if (COND_eq()) goto loc_9664;
    SET_FLAGS_SUB64(X[21], X[26], X[21] - (X[26]));
    if (COND_ne()) goto loc_9590;
    goto loc_94ec;
loc_95c0:
    X[1] = (uint32_t)(((uint32_t)X[24]));
    X[0] = (uint64_t)(X[23]);
    fn_86f0();
    X[2] = *(uint32_t*)((SP + 132));
    goto loc_9514;
loc_95d4:
    X[0] = (uint32_t)(((uint32_t)X[1]) - 1);
    *(uint32_t*)((X[3] + 1160)) = (uint32_t)X[0];
    if (((uint32_t)X[0]) == 0) goto loc_954c;
loc_95e0:
    X[2] = *(uint64_t*)((SP + 120));
    X[22] = (uint64_t)(X[22] + 2128);
    X[1] = *(uint64_t*)((SP + 136));
    X[0] = *(uint32_t*)((SP + 128));
    *(uint64_t*)(X[2]) = X[1];
    *(uint32_t*)(X[27]) = (uint32_t)X[0];
    X[0] = *(uint32_t*)((X[22] + 1160));
    if (((uint32_t)X[0]) != 0) goto loc_9618;
    goto loc_9684;
loc_9604:
    X[0] = *(uint64_t*)((X[22] + 1152));
    X[1] = (int64_t)*(int32_t*)((X[22] + 1160));
    X[0] = (uint64_t)(X[0] + X[1]);
    SET_FLAGS_SUB64(X[26], X[0], X[26] - (X[0]));
    if (COND_ls()) goto loc_967c;
loc_9618:
    X[26] += -1;
    X[0] = *(uint8_t*)(X[26]);
    if (((uint32_t)X[0]) == 0) goto loc_9604;
    X[1] = (uint64_t)(X[25]);
    fn_plt_ungetc();
    SET_FLAGS_ADD32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) + (1));
    if (COND_ne()) goto loc_9604;
    X[1] = *(uint8_t*)(X[26]);
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 400);
    fn_c6a0();
loc_9640:
    X[24] = (uint32_t)(((uint32_t)X[0]));
    goto loc_94e0;
loc_9648:
    X[5] = *(uint64_t*)((SP + 104));
    X[0] = *(uint64_t*)(((SP + 104)) + 8);
    X[2] = (uint32_t)(((uint32_t)X[2]) + 4);
    X[3] = *(uint32_t*)((SP + 100));
    X[1] = (uint64_t)(X[28]);
    X[4] = (uint64_t)(0);
    fn_ee30();
    goto loc_9590;
loc_9664:
    X[0] = (uint64_t)(X[25]);
    fn_plt_ferror();
    if (((uint32_t)X[0]) == 0) goto loc_94ec;
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 376);
    fn_c6a0();
loc_967c:
    X[0] = (uint32_t)(1);
    *(uint8_t*)(X[26]) = 0;
loc_9684:
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    X[27] = *(uint64_t*)((SP + 80));
    X[28] = *(uint64_t*)(((SP + 80)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 144;
    return;
}

/* Function freefa at 0x96a0 */
void fn_96a0(void) {
    if (X[0] == 0) goto loc_96a8;
    fn_6720(); return;
loc_96a8:
    return;
    /* nop */
    /* nop */
    /* nop */
    /* nop */
    /* nop */
}

/* Function fpecatch at 0x96c0 */
void fn_96c0(void) {
    SP += -16;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    X[0] = *(uint32_t*)((X[1] + 8));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 8, ((uint32_t)X[0]) - (8));
    if (COND_hi()) goto loc_96f0;
    X[1] = (uint64_t)(0x3f000);
    X[1] = (uint64_t)(X[1] + 768);
    X[1] = *(uint64_t*)((X[1] + (((int64_t)(int32_t)((uint32_t)X[0])) << 3)));
    if (X[1] == 0) goto loc_96f0;
loc_96e4:
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 528);
    fn_c6a0();
loc_96f0:
    X[1] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[1] + 512);
    goto loc_96e4;
    /* nop */
}

/* Function getarg at 0x9700 */
void fn_9700(void) {
    X[4] = *(uint64_t*)(X[1]);
    X[3] = *(uint64_t*)((X[4] + 8));
    X[5] = *(uint8_t*)((X[3] + 2));
    if (((uint32_t)X[5]) != 0) goto loc_9734;
    X[3] = *(uint32_t*)(X[0]);
    X[5] = (uint64_t)(X[4] + 8);
    X[3] = (uint32_t)(((uint32_t)X[3]) - 1);
    *(uint32_t*)(X[0]) = (uint32_t)X[3];
    *(uint64_t*)(X[1]) = X[5];
    SET_FLAGS_SUB32(((uint32_t)X[3]), 1, ((uint32_t)X[3]) - (1));
    if (COND_le()) goto loc_973c;
    X[0] = *(uint64_t*)((X[4] + 16));
    return;
loc_9734:
    X[0] = (uint64_t)(X[3] + 2);
    return;
loc_973c:
    SP += -16;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[0] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[2]);
    X[29] = (uint64_t)(SP);
    X[0] = (uint64_t)(X[0] + 1032);
    fn_c6a0();
    /* nop */
    /* nop */
    /* nop */
}

/* Function pgetc at 0x9760 */
void fn_9760(void) {
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint64_t)(0x3f000);
    X[19] = *(uint64_t*)((X[19] + 3616));
    X[0] = *(uint64_t*)(X[19]);
    if (X[0] == 0) goto loc_984c;
    fn_plt_getc();
    SET_FLAGS_ADD32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) + (1));
    if (COND_ne()) goto loc_9814;
loc_9788:
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3728));
    X[0] = *(uint64_t*)(X[19]);
    X[1] = *(uint64_t*)(X[1]);
    SET_FLAGS_SUB64(X[0], X[1], X[0] - (X[1]));
    if (COND_eq()) goto loc_97a4;
    fn_plt_fclose();
loc_97a4:
    X[20] = (uint64_t)(0x40000);
    X[1] = (uint64_t)(X[20] + 3296);
    *(uint64_t*)(X[19]) = 0ULL;
    X[0] = *(uint64_t*)((X[1] + 56));
    X[0] = (uint64_t)(X[0] + 1);
    *(uint64_t*)((X[1] + 56)) = X[0];
loc_97bc:
    X[0] = (uint64_t)(X[20] + 3296);
    X[2] = *(uint64_t*)((X[0] + 16));
    X[1] = *(uint64_t*)((X[0] + 56));
    SET_FLAGS_SUB64(X[1], X[2], X[1] - (X[2]));
    if (COND_cs()) goto loc_983c;
    X[0] = *(uint64_t*)((X[0] + 32));
    X[0] = *(uint64_t*)((X[0] + (X[1] << 3)));
    X[1] = *(uint8_t*)(X[0]);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 45, ((uint32_t)X[1]) - (45));
    if (COND_eq()) goto loc_9820;
loc_97e4:
    X[1] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[1] + 3728);
    fn_plt_fopen();
    *(uint64_t*)(X[19]) = X[0];
    if (X[0] == 0) goto loc_9854;
loc_97f8:
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3816));
    X[2] = (uint32_t)(1);
    *(uint32_t*)(X[1]) = (uint32_t)X[2];
    fn_plt_getc();
    SET_FLAGS_ADD32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) + (1));
    if (COND_eq()) goto loc_9788;
loc_9814:
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_9820:
    X[1] = *(uint8_t*)((X[0] + 1));
    if (((uint32_t)X[1]) != 0) goto loc_97e4;
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3728));
    X[0] = *(uint64_t*)(X[0]);
    *(uint64_t*)(X[19]) = X[0];
    goto loc_97f8;
loc_983c:
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[0] = (uint32_t)(4294967295);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_984c:
    X[20] = (uint64_t)(0x40000);
    goto loc_97bc;
loc_9854:
    X[20] = (uint64_t)(X[20] + 3296);
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 1016);
    X[1] = *(uint64_t*)((X[20] + 32));
    X[2] = *(uint64_t*)((X[20] + 56));
    X[1] = *(uint64_t*)((X[1] + (X[2] << 3)));
    fn_c6a0();
}

/* Function cursource at 0x9870 */
void fn_9870(void) {
    X[1] = (uint64_t)(0x40000);
    X[1] = (uint64_t)(X[1] + 3296);
    X[0] = (uint64_t)(0);
    X[3] = *(uint64_t*)((X[1] + 16));
    if (X[3] == 0) goto loc_98a4;
    X[2] = *(uint64_t*)((X[1] + 56));
    X[1] = *(uint64_t*)((X[1] + 32));
    X[0] = (uint64_t)(X[2] - 1);
    SET_FLAGS_SUB64(X[3], X[2], X[3] - (X[2]));
    X[2] = (uint64_t)(X[2] << 3);
    X[0] = (uint64_t)(X[0] << 3);
    X[0] = (uint64_t)(COND_ls() ? X[0] : X[2]);
    X[0] = *(uint64_t*)((X[1] + X[0]));
loc_98a4:
    return;
    /* nop */
    /* nop */
    /* nop */
    /* nop */
    /* nop */
    /* nop */
}

/* Function nodealloc at 0x98c0 */
void fn_98c0(void) {
    SP += -16;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[0] = (uint64_t)(X[0] + 3);
    X[29] = (uint64_t)(SP);
    X[0] = (uint64_t)(X[0] << 3);
    fn_plt_malloc();
    if (X[0] == 0) goto loc_98f4;
    X[2] = (uint64_t)(0x3f000);
    X[2] = *(uint64_t*)((X[2] + 3816));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 16;
    *(uint64_t*)((X[0] + 8)) = 0ULL;
    X[2] = *(uint32_t*)(X[2]);
    *(uint32_t*)((X[0] + 16)) = (uint32_t)X[2];
    return;
loc_98f4:
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 1296);
    fn_c6a0();
}

/* Function exptostat at 0x9900 */
void fn_9900(void) {
    X[1] = (uint32_t)(2);
    *(uint32_t*)(X[0]) = (uint32_t)X[1];
    return;
}

/* Function node1 at 0x990c */
void fn_990c(void) {
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint32_t)(((uint32_t)X[0]));
    X[20] = (uint64_t)(X[1]);
    X[0] = (uint64_t)(32);
    fn_plt_malloc();
    if (X[0] == 0) goto loc_9950;
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3816));
    *(uint64_t*)((X[0] + 8)) = 0ULL;
    *(uint64_t*)((X[0] + 24)) = X[20];
    X[1] = *(uint32_t*)(X[1]);
    *(uint32_t*)((X[0] + 16)) = (uint32_t)X[1];
    *(uint32_t*)(((X[0] + 16)) + 4) = (uint32_t)X[19];
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_9950:
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 1296);
    fn_c6a0();
    /* nop */
}

/* Function node2 at 0x9960 */
void fn_9960(void) {
    SP += -48;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint32_t)(((uint32_t)X[0]));
    X[20] = (uint64_t)(X[1]);
    X[0] = (uint64_t)(40);
    *(uint64_t*)((SP + 32)) = X[21];
    X[21] = (uint64_t)(X[2]);
    fn_plt_malloc();
    if (X[0] == 0) goto loc_99b0;
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3816));
    *(uint64_t*)((X[0] + 24)) = X[20];
    *(uint64_t*)(((X[0] + 24)) + 8) = X[21];
    X[1] = *(uint32_t*)(X[1]);
    *(uint32_t*)((X[0] + 16)) = (uint32_t)X[1];
    *(uint32_t*)(((X[0] + 16)) + 4) = (uint32_t)X[19];
    X[21] = *(uint64_t*)((SP + 32));
    *(uint64_t*)((X[0] + 8)) = 0ULL;
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_99b0:
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 1296);
    fn_c6a0();
    /* nop */
}

/* Function node3 at 0x99c0 */
void fn_99c0(void) {
    SP += -48;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint32_t)(((uint32_t)X[0]));
    X[19] = (uint64_t)(X[3]);
    X[0] = (uint64_t)(48);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[21] = (uint64_t)(X[1]);
    X[22] = (uint64_t)(X[2]);
    fn_plt_malloc();
    if (X[0] == 0) goto loc_9a18;
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3816));
    *(uint64_t*)((X[0] + 24)) = X[21];
    *(uint64_t*)(((X[0] + 24)) + 8) = X[22];
    *(uint64_t*)((X[0] + 8)) = 0ULL;
    X[1] = *(uint32_t*)(X[1]);
    *(uint32_t*)((X[0] + 16)) = (uint32_t)X[1];
    *(uint32_t*)(((X[0] + 16)) + 4) = (uint32_t)X[20];
    *(uint64_t*)((X[0] + 40)) = X[19];
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_9a18:
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 1296);
    fn_c6a0();
}

/* Function node4 at 0x9a24 */
void fn_9a24(void) {
    SP += -64;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint64_t)(X[3]);
    X[20] = (uint64_t)(X[4]);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[21] = (uint32_t)(((uint32_t)X[0]));
    X[22] = (uint64_t)(X[1]);
    X[0] = (uint64_t)(56);
    *(uint64_t*)((SP + 48)) = X[23];
    X[23] = (uint64_t)(X[2]);
    fn_plt_malloc();
    if (X[0] == 0) goto loc_9a88;
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3816));
    *(uint64_t*)((X[0] + 24)) = X[22];
    *(uint64_t*)(((X[0] + 24)) + 8) = X[23];
    X[1] = *(uint32_t*)(X[1]);
    *(uint32_t*)((X[0] + 16)) = (uint32_t)X[1];
    *(uint32_t*)(((X[0] + 16)) + 4) = (uint32_t)X[21];
    *(uint64_t*)((X[0] + 40)) = X[19];
    *(uint64_t*)(((X[0] + 40)) + 8) = X[20];
    X[23] = *(uint64_t*)((SP + 48));
    *(uint64_t*)((X[0] + 8)) = 0ULL;
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    return;
loc_9a88:
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 1296);
    fn_c6a0();
    /* nop */
    /* nop */
    /* nop */
}

/* Function stat1 at 0x9aa0 */
void fn_9aa0(void) {
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint32_t)(((uint32_t)X[0]));
    X[19] = (uint64_t)(X[1]);
    X[0] = (uint64_t)(32);
    fn_plt_malloc();
    if (X[0] == 0) goto loc_9aec;
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3816));
    X[3] = (uint32_t)(2);
    *(uint32_t*)(X[0]) = (uint32_t)X[3];
    *(uint64_t*)((X[0] + 8)) = 0ULL;
    X[1] = *(uint32_t*)(X[1]);
    *(uint32_t*)((X[0] + 16)) = (uint32_t)X[1];
    *(uint32_t*)(((X[0] + 16)) + 4) = (uint32_t)X[20];
    *(uint64_t*)((X[0] + 24)) = X[19];
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_9aec:
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 1296);
    fn_c6a0();
    /* nop */
    /* nop */
}

/* Function stat2 at 0x9b00 */
void fn_9b00(void) {
    SP += -48;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint64_t)(X[1]);
    X[20] = (uint64_t)(X[2]);
    *(uint64_t*)((SP + 32)) = X[21];
    X[21] = (uint32_t)(((uint32_t)X[0]));
    X[0] = (uint64_t)(40);
    fn_plt_malloc();
    if (X[0] == 0) goto loc_9b58;
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3816));
    X[2] = (uint32_t)(2);
    X[1] = *(uint32_t*)(X[1]);
    *(uint32_t*)((X[0] + 16)) = (uint32_t)X[1];
    *(uint32_t*)(((X[0] + 16)) + 4) = (uint32_t)X[21];
    *(uint64_t*)((X[0] + 24)) = X[19];
    *(uint64_t*)(((X[0] + 24)) + 8) = X[20];
    X[21] = *(uint64_t*)((SP + 32));
    *(uint32_t*)(X[0]) = (uint32_t)X[2];
    *(uint64_t*)((X[0] + 8)) = 0ULL;
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_9b58:
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 1296);
    fn_c6a0();
}

/* Function stat3 at 0x9b64 */
void fn_9b64(void) {
    SP += -48;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint64_t)(X[1]);
    X[19] = (uint64_t)(X[3]);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[22] = (uint32_t)(((uint32_t)X[0]));
    X[21] = (uint64_t)(X[2]);
    X[0] = (uint64_t)(48);
    fn_plt_malloc();
    if (X[0] == 0) goto loc_9bc4;
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3816));
    X[2] = (uint32_t)(2);
    *(uint32_t*)(X[0]) = (uint32_t)X[2];
    *(uint64_t*)((X[0] + 8)) = 0ULL;
    X[1] = *(uint32_t*)(X[1]);
    *(uint32_t*)((X[0] + 16)) = (uint32_t)X[1];
    *(uint32_t*)(((X[0] + 16)) + 4) = (uint32_t)X[22];
    *(uint64_t*)((X[0] + 24)) = X[20];
    *(uint64_t*)(((X[0] + 24)) + 8) = X[21];
    *(uint64_t*)((X[0] + 40)) = X[19];
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_9bc4:
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 1296);
    fn_c6a0();
}

/* Function stat4 at 0x9bd0 */
void fn_9bd0(void) {
    SP += -64;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint64_t)(X[3]);
    X[20] = (uint64_t)(X[4]);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[21] = (uint64_t)(X[1]);
    X[22] = (uint64_t)(X[2]);
    *(uint64_t*)((SP + 48)) = X[23];
    X[23] = (uint32_t)(((uint32_t)X[0]));
    X[0] = (uint64_t)(56);
    fn_plt_malloc();
    if (X[0] == 0) goto loc_9c3c;
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3816));
    X[2] = (uint32_t)(2);
    X[1] = *(uint32_t*)(X[1]);
    *(uint32_t*)((X[0] + 16)) = (uint32_t)X[1];
    *(uint32_t*)(((X[0] + 16)) + 4) = (uint32_t)X[23];
    *(uint64_t*)((X[0] + 24)) = X[21];
    *(uint64_t*)(((X[0] + 24)) + 8) = X[22];
    *(uint64_t*)((X[0] + 40)) = X[19];
    *(uint64_t*)(((X[0] + 40)) + 8) = X[20];
    X[23] = *(uint64_t*)((SP + 48));
    *(uint32_t*)(X[0]) = (uint32_t)X[2];
    *(uint64_t*)((X[0] + 8)) = 0ULL;
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    return;
loc_9c3c:
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 1296);
    fn_c6a0();
}

/* Function op1 at 0x9c48 */
void fn_9c48(void) {
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint32_t)(((uint32_t)X[0]));
    X[19] = (uint64_t)(X[1]);
    X[0] = (uint64_t)(32);
    fn_plt_malloc();
    if (X[0] == 0) goto loc_9c94;
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3816));
    X[3] = (uint32_t)(3);
    *(uint32_t*)(X[0]) = (uint32_t)X[3];
    *(uint64_t*)((X[0] + 8)) = 0ULL;
    X[1] = *(uint32_t*)(X[1]);
    *(uint32_t*)((X[0] + 16)) = (uint32_t)X[1];
    *(uint32_t*)(((X[0] + 16)) + 4) = (uint32_t)X[20];
    *(uint64_t*)((X[0] + 24)) = X[19];
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_9c94:
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 1296);
    fn_c6a0();
}

/* Function op2 at 0x9ca0 */
void fn_9ca0(void) {
    SP += -48;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint64_t)(X[1]);
    X[20] = (uint64_t)(X[2]);
    *(uint64_t*)((SP + 32)) = X[21];
    X[21] = (uint32_t)(((uint32_t)X[0]));
    X[0] = (uint64_t)(40);
    fn_plt_malloc();
    if (X[0] == 0) goto loc_9cf8;
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3816));
    X[2] = (uint32_t)(3);
    X[1] = *(uint32_t*)(X[1]);
    *(uint32_t*)((X[0] + 16)) = (uint32_t)X[1];
    *(uint32_t*)(((X[0] + 16)) + 4) = (uint32_t)X[21];
    *(uint64_t*)((X[0] + 24)) = X[19];
    *(uint64_t*)(((X[0] + 24)) + 8) = X[20];
    X[21] = *(uint64_t*)((SP + 32));
    *(uint32_t*)(X[0]) = (uint32_t)X[2];
    *(uint64_t*)((X[0] + 8)) = 0ULL;
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_9cf8:
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 1296);
    fn_c6a0();
}

/* Function op3 at 0x9d04 */
void fn_9d04(void) {
    SP += -48;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint64_t)(X[1]);
    X[19] = (uint64_t)(X[3]);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[22] = (uint32_t)(((uint32_t)X[0]));
    X[21] = (uint64_t)(X[2]);
    X[0] = (uint64_t)(48);
    fn_plt_malloc();
    if (X[0] == 0) goto loc_9d64;
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3816));
    X[2] = (uint32_t)(3);
    *(uint32_t*)(X[0]) = (uint32_t)X[2];
    *(uint64_t*)((X[0] + 8)) = 0ULL;
    X[1] = *(uint32_t*)(X[1]);
    *(uint32_t*)((X[0] + 16)) = (uint32_t)X[1];
    *(uint32_t*)(((X[0] + 16)) + 4) = (uint32_t)X[22];
    *(uint64_t*)((X[0] + 24)) = X[20];
    *(uint64_t*)(((X[0] + 24)) + 8) = X[21];
    *(uint64_t*)((X[0] + 40)) = X[19];
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_9d64:
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 1296);
    fn_c6a0();
}

/* Function op4 at 0x9d70 */
void fn_9d70(void) {
    SP += -64;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint64_t)(X[3]);
    X[20] = (uint64_t)(X[4]);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[21] = (uint64_t)(X[1]);
    X[22] = (uint64_t)(X[2]);
    *(uint64_t*)((SP + 48)) = X[23];
    X[23] = (uint32_t)(((uint32_t)X[0]));
    X[0] = (uint64_t)(56);
    fn_plt_malloc();
    if (X[0] == 0) goto loc_9ddc;
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3816));
    X[2] = (uint32_t)(3);
    X[1] = *(uint32_t*)(X[1]);
    *(uint32_t*)((X[0] + 16)) = (uint32_t)X[1];
    *(uint32_t*)(((X[0] + 16)) + 4) = (uint32_t)X[23];
    *(uint64_t*)((X[0] + 24)) = X[21];
    *(uint64_t*)(((X[0] + 24)) + 8) = X[22];
    *(uint64_t*)((X[0] + 40)) = X[19];
    *(uint64_t*)(((X[0] + 40)) + 8) = X[20];
    X[23] = *(uint64_t*)((SP + 48));
    *(uint32_t*)(X[0]) = (uint32_t)X[2];
    *(uint64_t*)((X[0] + 8)) = 0ULL;
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    return;
loc_9ddc:
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 1296);
    fn_c6a0();
}

/* Function celltonode at 0x9de8 */
void fn_9de8(void) {
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[2] = (uint32_t)(1);
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    X[19] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(32);
    *(uint8_t*)(X[19]) = (uint8_t)X[2];
    *(uint8_t*)((X[19] + 1)) = (uint8_t)X[1];
    fn_plt_malloc();
    if (X[0] == 0) goto loc_9e3c;
    X[2] = (uint64_t)(0x3f000);
    X[2] = *(uint64_t*)((X[2] + 3816));
    X[3] = (uint32_t)(1);
    *(uint32_t*)(X[0]) = (uint32_t)X[3];
    *(uint64_t*)((X[0] + 8)) = 0ULL;
    X[2] = *(uint32_t*)(X[2]);
    *(uint32_t*)((X[0] + 16)) = (uint32_t)X[2];
    *(uint32_t*)(((X[0] + 16)) + 4) = 0;
    *(uint64_t*)((X[0] + 24)) = X[19];
    X[19] = *(uint64_t*)((SP + 16));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_9e3c:
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 1296);
    fn_c6a0();
}

/* Function rectonode at 0x9e48 */
void fn_9e48(void) {
    SP += -48;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[2] = (uint32_t)(1);
    X[0] = (uint64_t)(32);
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3776));
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    *(uint64_t*)((SP + 32)) = X[21];
    X[21] = *(uint64_t*)(X[1]);
    *(uint16_t*)(X[21]) = (uint16_t)X[2];
    fn_plt_malloc();
    if (X[0] == 0) goto loc_9ed4;
    X[20] = (uint64_t)(0x3f000);
    X[20] = *(uint64_t*)((X[20] + 3816));
    X[19] = (uint64_t)(X[0]);
    X[1] = (uint32_t)(1);
    X[0] = (uint64_t)(32);
    *(uint32_t*)(X[19]) = (uint32_t)X[1];
    X[1] = *(uint32_t*)(X[20]);
    *(uint64_t*)((X[19] + 8)) = 0ULL;
    *(uint32_t*)((X[19] + 16)) = (uint32_t)X[1];
    *(uint32_t*)(((X[19] + 16)) + 4) = 0;
    *(uint64_t*)((X[19] + 24)) = X[21];
    fn_plt_malloc();
    if (X[0] == 0) goto loc_9ed4;
    X[2] = *(uint32_t*)(X[20]);
    X[3] = (uint32_t)(351);
    *(uint32_t*)((X[0] + 16)) = (uint32_t)X[2];
    *(uint32_t*)(((X[0] + 16)) + 4) = (uint32_t)X[3];
    X[4] = (uint32_t)(3);
    X[21] = *(uint64_t*)((SP + 32));
    *(uint32_t*)(X[0]) = (uint32_t)X[4];
    *(uint64_t*)((X[0] + 8)) = 0ULL;
    *(uint64_t*)((X[0] + 24)) = X[19];
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_9ed4:
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 1296);
    fn_c6a0();
}

/* Function makearr at 0x9ee0 */
void fn_9ee0(void) {
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint64_t)(X[0]);
    X[0] = *(uint32_t*)(X[0]);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_eq()) goto loc_9f0c;
loc_9efc:
    X[0] = (uint64_t)(X[19]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_9f0c:
    X[20] = *(uint64_t*)((X[19] + 24));
    X[0] = *(uint32_t*)((X[20] + 32));
    if (((((uint32_t)X[0]) >> 5) & 1) != 0) goto loc_9f40;
    if (((((uint32_t)X[0]) >> 4) & 1) != 0) goto loc_9efc;
    X[0] = *(uint64_t*)((X[20] + 16));
    fn_plt_free();
    *(uint64_t*)((X[20] + 16)) = 0ULL;
    X[0] = (uint32_t)(50);
    fn_a280();
    *(uint64_t*)((X[20] + 16)) = X[0];
    X[1] = (uint32_t)(16);
    *(uint32_t*)((X[20] + 32)) = (uint32_t)X[1];
    goto loc_9efc;
loc_9f40:
    X[1] = *(uint64_t*)((X[20] + 8));
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 1328);
    fn_c380();
    X[0] = (uint64_t)(X[19]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
}

/* Function pa2stat at 0x9f60 */
void fn_9f60(void) {
    SP += -80;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    X[24] = (uint64_t)(0x40000);
    X[23] = (uint64_t)(X[1]);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = *(uint32_t*)((X[24] + 3360));
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[22] = (uint64_t)(X[0]);
    X[21] = (uint64_t)(X[2]);
    X[0] = (uint64_t)(56);
    *(uint64_t*)((SP + 64)) = X[25];
    fn_plt_malloc();
    if (X[0] == 0) goto loc_a008;
    X[19] = (uint64_t)(X[0]);
    X[2] = (uint32_t)(((uint32_t)X[20]) + 1);
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3816));
    *(uint32_t*)((X[24] + 3360)) = (uint32_t)X[2];
    X[25] = (int64_t)(int32_t)X[20];
    X[1] = (uint32_t)(261);
    *(uint64_t*)((X[19] + 8)) = 0ULL;
    X[0] = *(uint32_t*)(X[0]);
    *(uint32_t*)((X[19] + 16)) = (uint32_t)X[0];
    *(uint32_t*)(((X[19] + 16)) + 4) = (uint32_t)X[1];
    *(uint64_t*)((X[19] + 24)) = X[22];
    *(uint64_t*)(((X[19] + 24)) + 8) = X[23];
    *(uint64_t*)((X[19] + 40)) = X[21];
    *(uint64_t*)(((X[19] + 40)) + 8) = X[25];
    SET_FLAGS_SUB32(((uint32_t)X[20]), 49, ((uint32_t)X[20]) - (49));
    if (COND_gt()) goto loc_9ff4;
loc_9fd0:
    X[25] = *(uint64_t*)((SP + 64));
    X[1] = (uint32_t)(2);
    *(uint32_t*)(X[19]) = (uint32_t)X[1];
    X[0] = (uint64_t)(X[19]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 80;
    return;
loc_9ff4:
    X[0] = (uint64_t)(0x17000);
    X[1] = (uint32_t)(50);
    X[0] = (uint64_t)(X[0] + 1360);
    fn_c380();
    goto loc_9fd0;
loc_a008:
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 1296);
    fn_c6a0();
    /* nop */
    /* nop */
    /* nop */
}

/* Function linkum at 0xa020 */
void fn_a020(void) {
    X[2] = (uint64_t)(0x3f000);
    X[2] = *(uint64_t*)((X[2] + 3584));
    X[2] = *(uint32_t*)(X[2]);
    if (((uint32_t)X[2]) != 0) goto loc_a050;
    if (X[0] == 0) goto loc_a054;
    if (X[1] == 0) goto loc_a050;
    X[2] = (uint64_t)(X[0]);
    /* nop */
loc_a040:
    X[3] = (uint64_t)(X[2]);
    X[2] = *(uint64_t*)((X[2] + 8));
    if (X[2] != 0) goto loc_a040;
    *(uint64_t*)((X[3] + 8)) = X[1];
loc_a050:
    return;
loc_a054:
    X[0] = (uint64_t)(X[1]);
    return;
    /* nop */
}

/* Function defn at 0xa060 */
void fn_a060(void) {
    SP += -64;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    X[23] = (uint64_t)(X[0]);
    X[0] = *(uint32_t*)((X[0] + 32));
    X[22] = *(uint64_t*)((X[23] + 8));
    if (((((uint32_t)X[0]) >> 4) & 1) != 0) goto loc_a128;
    X[21] = (uint32_t)(((uint32_t)X[0]) & 16);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[24] = (uint64_t)(X[2]);
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3968));
    X[20] = (uint64_t)(X[1]);
    X[19] = *(uint64_t*)(X[0]);
    if (X[19] != 0) goto loc_a0ac;
    goto loc_a0e0;
loc_a0a4:
    X[19] = *(uint64_t*)((X[19] + 8));
    if (X[19] == 0) goto loc_a0e0;
loc_a0ac:
    X[3] = *(uint64_t*)((X[19] + 24));
    X[1] = (uint64_t)(X[22]);
    X[0] = *(uint64_t*)((X[3] + 8));
    fn_plt_strcmp();
    if (((uint32_t)X[0]) != 0) goto loc_a0a4;
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[1] = (uint64_t)(X[22]);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[0] = (uint64_t)(0x17000);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[0] = (uint64_t)(X[0] + 1480);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    fn_c380(); return;
loc_a0e0:
    X[0] = (uint32_t)(32);
    *(uint64_t*)((X[23] + 16)) = X[24];
    *(uint32_t*)((X[23] + 32)) = (uint32_t)X[0];
    if (X[20] == 0) goto loc_a144;
loc_a0f0:
    X[20] = *(uint64_t*)((X[20] + 8));
    X[21] = (uint32_t)(((uint32_t)X[21]) + 1);
    if (X[20] != 0) goto loc_a0f0;
    D[31] = (double)(int32_t)X[21];
loc_a100:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    memcpy((void*)((X[23] + 24)), &D[31], 8);
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) != 0) goto loc_a14c;
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    return;
loc_a128:
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[1] = (uint64_t)(X[22]);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[0] = (uint64_t)(0x17000);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    X[0] = (uint64_t)(X[0] + 1400);
    fn_c380(); return;
loc_a144:
    D[31] = (double)0;
    goto loc_a100;
loc_a14c:
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[2] = (uint32_t)(((uint32_t)X[21]));
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[1] = (uint64_t)(X[22]);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[0] = (uint64_t)(0x17000);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    X[0] = (uint64_t)(X[0] + 1448);
    fn_plt_printf(); return;
}

/* Function isarg at 0xa170 */
void fn_a170(void) {
    SP += -48;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3968));
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = *(uint64_t*)(X[1]);
    if (X[19] == 0) goto loc_a1e8;
    X[20] = (uint32_t)(0);
    *(uint64_t*)((SP + 32)) = X[21];
    X[21] = (uint64_t)(X[0]);
    goto loc_a1a8;
loc_a19c:
    X[19] = *(uint64_t*)((X[19] + 8));
    X[20] = (uint32_t)(((uint32_t)X[20]) + 1);
    if (X[19] == 0) goto loc_a1d0;
loc_a1a8:
    X[2] = *(uint64_t*)((X[19] + 24));
    X[1] = (uint64_t)(X[21]);
    X[0] = *(uint64_t*)((X[2] + 8));
    fn_plt_strcmp();
    if (((uint32_t)X[0]) != 0) goto loc_a19c;
    X[21] = *(uint64_t*)((SP + 32));
loc_a1c0:
    X[0] = (uint32_t)(((uint32_t)X[20]));
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_a1d0:
    X[20] = (uint32_t)(4294967295);
    X[0] = (uint32_t)(((uint32_t)X[20]));
    X[21] = *(uint64_t*)((SP + 32));
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_a1e8:
    X[20] = (uint32_t)(4294967295);
    goto loc_a1c0;
}

/* Function ptoi at 0xa1f0 */
void fn_a1f0(void) {
    return;
    /* nop */
    /* nop */
    /* nop */
}

/* Function itonp at 0xa200 */
void fn_a200(void) {
    X[0] = (int64_t)(int32_t)X[0];
    return;
    /* nop */
    /* nop */
    /* nop */
    /* nop */
    /* nop */
    /* nop */
}

/* Function tokname at 0xa220 */
void fn_a220(void) {
    X[1] = (uint32_t)(((uint32_t)X[0]) - 258);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 94, ((uint32_t)X[1]) - (94));
    if (COND_hi()) goto loc_a23c;
    X[0] = (uint64_t)(0x3f000);
    X[0] = (uint64_t)(X[0] + 848);
    X[0] = *(uint64_t*)((X[0] + (((int64_t)(int32_t)((uint32_t)X[1])) << 3)));
    return;
loc_a23c:
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[3] = (uint32_t)(((uint32_t)X[0]));
    X[1] = (uint64_t)(100);
    X[29] = (uint64_t)(SP);
    X[2] = (uint64_t)(0x17000);
    *(uint64_t*)((SP + 16)) = X[19];
    X[19] = (uint64_t)(0x40000);
    X[19] = (uint64_t)(X[19] + 3584);
    X[2] = (uint64_t)(X[2] + 1528);
    X[0] = (uint64_t)(X[19]);
    fn_plt_snprintf();
    X[0] = (uint64_t)(X[19]);
    X[19] = *(uint64_t*)((SP + 16));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
    /* nop */
    /* nop */
}

/* Function makesymtab at 0xa280 */
void fn_a280(void) {
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint32_t)(((uint32_t)X[0]));
    X[0] = (uint64_t)(16);
    fn_plt_malloc();
    X[19] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(8);
    X[0] = (int64_t)(int32_t)X[20];
    fn_plt_calloc();
    SET_FLAGS_SUB64(X[19], 0, X[19] - (0));
    if (COND_ne()) SET_FLAGS_SUB64(X[0], 0, X[0] - (0));
    else { flag_N = (4 >> 3)&1; flag_Z = (4 >> 2)&1; flag_C = (4 >> 1)&1; flag_V = 4&1; }
    if (COND_eq()) goto loc_a2d0;
    X[1] = (uint64_t)(X[0]);
    *(uint32_t*)(X[19]) = 0;
    *(uint32_t*)((X[19]) + 4) = (uint32_t)X[20];
    *(uint64_t*)((X[19] + 8)) = X[1];
    X[0] = (uint64_t)(X[19]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_a2d0:
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 2384);
    fn_c6a0();
    /* nop */
}

/* Function freesymtab at 0xa2e0 */
void fn_a2e0(void) {
    SP += -64;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    X[24] = (uint64_t)(X[0]);
    X[0] = *(uint32_t*)((X[0] + 32));
    if (((((uint32_t)X[0]) >> 4) & 1) == 0) goto loc_a3dc;
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[21] = *(uint64_t*)((X[24] + 16));
    if (X[21] == 0) goto loc_a3d8;
    X[2] = *(uint32_t*)((X[21] + 4));
    SET_FLAGS_SUB32(((uint32_t)X[2]), 0, ((uint32_t)X[2]) - (0));
    if (COND_le()) goto loc_a3b4;
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[22] = (uint64_t)(0);
    X[0] = *(uint64_t*)((X[21] + 8));
    /* nop */
loc_a320:
    X[23] = (X[22] & 0xffffffffULL) << 3;
    X[1] = (uint64_t)(X[0] + X[23]);
    X[19] = *(uint64_t*)((X[0] + X[23]));
    if (X[19] != 0) goto loc_a354;
    goto loc_a3a0;
loc_a334:
    X[20] = *(uint64_t*)((X[19] + 48));
    X[0] = (uint64_t)(X[19]);
    fn_plt_free();
    X[1] = *(uint32_t*)(X[21]);
    X[19] = (uint64_t)(X[20]);
    X[1] = (uint32_t)(((uint32_t)X[1]) - 1);
    *(uint32_t*)(X[21]) = (uint32_t)X[1];
    if (X[20] == 0) goto loc_a394;
loc_a354:
    X[0] = *(uint64_t*)((X[19] + 8));
    fn_plt_free();
    X[1] = *(uint32_t*)((X[19] + 32));
    X[1] = (uint32_t)(((uint32_t)X[1]) & 6);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 2, ((uint32_t)X[1]) - (2));
    if (COND_ne()) goto loc_a334;
    X[0] = *(uint64_t*)((X[19] + 16));
    fn_plt_free();
    X[20] = *(uint64_t*)((X[19] + 48));
    X[0] = (uint64_t)(X[19]);
    fn_plt_free();
    X[1] = *(uint32_t*)(X[21]);
    X[19] = (uint64_t)(X[20]);
    X[1] = (uint32_t)(((uint32_t)X[1]) - 1);
    *(uint32_t*)(X[21]) = (uint32_t)X[1];
    if (X[20] != 0) goto loc_a354;
loc_a394:
    X[0] = *(uint64_t*)((X[21] + 8));
    X[2] = *(uint32_t*)((X[21] + 4));
    X[1] = (uint64_t)(X[0] + X[23]);
loc_a3a0:
    X[22] = (uint64_t)(X[22] + 1);
    *(uint64_t*)(X[1]) = 0ULL;
    SET_FLAGS_SUB32(((uint32_t)X[2]), ((uint32_t)X[22]), ((uint32_t)X[2]) - (((uint32_t)X[22])));
    if (COND_gt()) goto loc_a320;
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
loc_a3b4:
    X[0] = *(uint32_t*)(X[21]);
    if (((uint32_t)X[0]) != 0) goto loc_a3e8;
    X[0] = *(uint64_t*)((X[21] + 8));
    fn_plt_free();
    X[0] = (uint64_t)(X[21]);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    fn_plt_free(); return;
loc_a3d8:
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
loc_a3dc:
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    return;
loc_a3e8:
    X[1] = *(uint64_t*)((X[24] + 8));
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 2416);
    fn_d86c();
    X[0] = *(uint64_t*)((X[21] + 8));
    fn_plt_free();
    X[0] = (uint64_t)(X[21]);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    fn_plt_free(); return;
    /* nop */
    /* nop */
    /* nop */
}

/* Function freeelem at 0xa420 */
void fn_a420(void) {
    SP += -64;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[21] = (uint64_t)(X[1]);
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    X[22] = *(uint64_t*)((X[0] + 16));
    X[3] = *(uint8_t*)(X[1]);
    X[1] = *(uint32_t*)((X[22] + 4));
    if (((uint32_t)X[3]) == 0) goto loc_a4f8;
    X[4] = (uint64_t)(X[21]);
    X[2] = (uint32_t)(0);
loc_a450:
    X[5] = (uint32_t)(((uint32_t)X[3]) + (((uint32_t)X[2]) << 5));
    X[4] += 1;
    X[3] = *(uint8_t*)(X[4]);
    X[2] = (uint32_t)(((uint32_t)X[5]) - ((uint32_t)X[2]));
    if (((uint32_t)X[3]) != 0) goto loc_a450;
    X[0] = (uint32_t)(((uint32_t)X[1]) == 0 ? 0 : (((uint32_t)X[2]) / ((uint32_t)X[1])));
    X[0] = (uint32_t)(((uint32_t)X[2]) - ((uint32_t)X[0]) * ((uint32_t)X[1]));
    X[0] = ((int64_t)(int32_t)(X[0] << (32 - 32)) >> (32 - 32)) << 3;
loc_a46c:
    X[1] = *(uint64_t*)((X[22] + 8));
    X[24] = (uint64_t)(X[1] + X[0]);
    X[19] = *(uint64_t*)((X[1] + X[0]));
    if (X[19] == 0) goto loc_a4dc;
    X[23] = (uint64_t)(0);
    goto loc_a490;
loc_a484:
    X[23] = (uint64_t)(X[19]);
    X[19] = (uint64_t)(X[2]);
    if (X[2] == 0) goto loc_a4dc;
loc_a490:
    X[20] = *(uint64_t*)((X[19] + 8));
    X[0] = (uint64_t)(X[21]);
    X[1] = (uint64_t)(X[20]);
    fn_plt_strcmp();
    X[2] = *(uint64_t*)((X[19] + 48));
    if (((uint32_t)X[0]) != 0) goto loc_a484;
    if (X[23] == 0) goto loc_a4f0;
    *(uint64_t*)((X[23] + 48)) = X[2];
loc_a4b0:
    X[0] = *(uint32_t*)((X[19] + 32));
    X[0] = (uint32_t)(((uint32_t)X[0]) & 6);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 2, ((uint32_t)X[0]) - (2));
    if (COND_eq()) goto loc_a500;
loc_a4c0:
    X[0] = (uint64_t)(X[20]);
    fn_plt_free();
    X[0] = (uint64_t)(X[19]);
    fn_plt_free();
    X[0] = *(uint32_t*)(X[22]);
    X[0] = (uint32_t)(((uint32_t)X[0]) - 1);
    *(uint32_t*)(X[22]) = (uint32_t)X[0];
loc_a4dc:
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    return;
loc_a4f0:
    *(uint64_t*)(X[24]) = X[2];
    goto loc_a4b0;
loc_a4f8:
    X[0] = (uint64_t)(0);
    goto loc_a46c;
loc_a500:
    X[0] = *(uint64_t*)((X[19] + 16));
    fn_plt_free();
    X[20] = *(uint64_t*)((X[19] + 8));
    goto loc_a4c0;
}

/* Function hash at 0xa510 */
void fn_a510(void) {
    X[3] = *(uint8_t*)(X[0]);
    if (((uint32_t)X[3]) == 0) goto loc_a53c;
    X[2] = (uint32_t)(0);
    /* nop */
loc_a520:
    X[4] = (uint32_t)(((uint32_t)X[3]) + (((uint32_t)X[2]) << 5));
    X[0] += 1;
    X[3] = *(uint8_t*)(X[0]);
    X[2] = (uint32_t)(((uint32_t)X[4]) - ((uint32_t)X[2]));
    if (((uint32_t)X[3]) != 0) goto loc_a520;
    X[0] = (uint32_t)(((uint32_t)X[1]) == 0 ? 0 : (((uint32_t)X[2]) / ((uint32_t)X[1])));
    X[0] = (uint32_t)(((uint32_t)X[2]) - ((uint32_t)X[0]) * ((uint32_t)X[1]));
    return;
loc_a53c:
    X[0] = (uint32_t)(0);
    return;
}

/* Function rehash at 0xa544 */
void fn_a544(void) {
    SP += -48;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[1] = (uint64_t)(8);
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[21] = (uint64_t)(X[0]);
    X[22] = *(uint32_t*)((X[0] + 4));
    X[19] = (uint32_t)(((uint32_t)X[22]) << 2);
    X[0] = (int64_t)(int32_t)X[19];
    fn_plt_calloc();
    if (X[0] == 0) goto loc_a5ec;
    X[20] = (uint64_t)(X[0]);
    X[0] = *(uint64_t*)((X[21] + 8));
    X[7] = (uint64_t)(X[0]);
    X[8] = (uint64_t)(X[0] + (((uint64_t)(uint32_t)((uint32_t)X[22])) << 3));
    SET_FLAGS_SUB32(((uint32_t)X[22]), 0, ((uint32_t)X[22]) - (0));
    if (COND_le()) goto loc_a5e0;
loc_a588:
    X[5] = *(uint64_t*)(X[7]);
    if (X[5] == 0) goto loc_a5d4;
loc_a590:
    X[6] = (uint64_t)(X[5]);
    X[5] = *(uint64_t*)((X[5] + 48));
    X[3] = *(uint64_t*)((X[6] + 8));
    X[2] = *(uint8_t*)(X[3]);
    if (((uint32_t)X[2]) == 0) goto loc_a5fc;
    X[1] = (uint32_t)(0);
loc_a5a8:
    X[4] = (uint32_t)(((uint32_t)X[2]) + (((uint32_t)X[1]) << 5));
    X[3] += 1;
    X[2] = *(uint8_t*)(X[3]);
    X[1] = (uint32_t)(((uint32_t)X[4]) - ((uint32_t)X[1]));
    if (((uint32_t)X[2]) != 0) goto loc_a5a8;
    X[2] = (uint32_t)(((uint32_t)X[19]) == 0 ? 0 : (((uint32_t)X[1]) / ((uint32_t)X[19])));
    X[1] = (uint32_t)(((uint32_t)X[1]) - ((uint32_t)X[2]) * ((uint32_t)X[19]));
    X[1] = (uint64_t)(X[20] + (X[1] << 3));
loc_a5c4:
    X[2] = *(uint64_t*)(X[1]);
    *(uint64_t*)((X[6] + 48)) = X[2];
    *(uint64_t*)(X[1]) = X[6];
    if (X[5] != 0) goto loc_a590;
loc_a5d4:
    X[7] = (uint64_t)(X[7] + 8);
    SET_FLAGS_SUB64(X[7], X[8], X[7] - (X[8]));
    if (COND_ne()) goto loc_a588;
loc_a5e0:
    fn_plt_free();
    *(uint32_t*)((X[21] + 4)) = (uint32_t)X[19];
    *(uint64_t*)((X[21] + 8)) = X[20];
loc_a5ec:
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_a5fc:
    X[1] = (uint64_t)(X[20]);
    goto loc_a5c4;
}

/* Function lookup at 0xa604 */
void fn_a604(void) {
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint64_t)(X[0]);
    X[3] = *(uint8_t*)(X[0]);
    X[6] = *(uint32_t*)((X[1] + 4));
    if (((uint32_t)X[3]) == 0) goto loc_a67c;
    X[4] = (uint64_t)(X[0]);
    X[2] = (uint32_t)(0);
loc_a628:
    X[5] = (uint32_t)(((uint32_t)X[3]) + (((uint32_t)X[2]) << 5));
    X[4] += 1;
    X[3] = *(uint8_t*)(X[4]);
    X[2] = (uint32_t)(((uint32_t)X[5]) - ((uint32_t)X[2]));
    if (((uint32_t)X[3]) != 0) goto loc_a628;
    X[0] = (uint32_t)(((uint32_t)X[6]) == 0 ? 0 : (((uint32_t)X[2]) / ((uint32_t)X[6])));
    X[0] = (uint32_t)(((uint32_t)X[2]) - ((uint32_t)X[0]) * ((uint32_t)X[6]));
    X[0] = ((int64_t)(int32_t)(X[0] << (32 - 32)) >> (32 - 32)) << 3;
loc_a644:
    X[1] = *(uint64_t*)((X[1] + 8));
    X[19] = *(uint64_t*)((X[1] + X[0]));
    if (X[19] != 0) goto loc_a65c;
    goto loc_a66c;
loc_a654:
    X[19] = *(uint64_t*)((X[19] + 48));
    if (X[19] == 0) goto loc_a66c;
loc_a65c:
    X[1] = *(uint64_t*)((X[19] + 8));
    X[0] = (uint64_t)(X[20]);
    fn_plt_strcmp();
    if (((uint32_t)X[0]) != 0) goto loc_a654;
loc_a66c:
    X[0] = (uint64_t)(X[19]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_a67c:
    X[0] = (uint64_t)(0);
    goto loc_a644;
}

/* Function setsymtab at 0xa684 */
void fn_a684(void) {
    SP += -80;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint64_t)(X[0]);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[21] = (uint64_t)(X[3]);
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    X[23] = (uint64_t)(X[1]);
    X[24] = (uint32_t)(((uint32_t)X[2]));
    memcpy((void*)((SP + 64)), &D[15], 8);
    D[15] = D[0];
    if (X[0] == 0) goto loc_a724;
    X[1] = (uint64_t)(X[3]);
    fn_a604();
    X[22] = (uint64_t)(X[0]);
    if (X[0] == 0) goto loc_a724;
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) == 0) goto loc_a708;
    X[2] = *(uint64_t*)((X[22] + 8));
    X[3] = *(uint64_t*)(((X[22] + 8)) + 8);
    X[0] = (uint64_t)(0x17000);
    X[4] = *(uint32_t*)((X[22] + 32));
    X[0] = (uint64_t)(X[0] + 2472);
    memcpy(&D[0], (void*)((X[22] + 24)), 8);
    X[1] = (uint64_t)(X[22]);
    SET_FLAGS_SUB64(X[2], 0, X[2] - (0));
    X[2] = (uint64_t)(COND_eq() ? X[0] : X[2]);
    SET_FLAGS_SUB64(X[3], 0, X[3] - (0));
    X[3] = (uint64_t)(COND_eq() ? X[0] : X[3]);
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 2480);
    fn_plt_printf();
loc_a708:
    memcpy(&D[15], (void*)((SP + 64)), 8);
    X[0] = (uint64_t)(X[22]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 80;
    return;
loc_a724:
    X[0] = (uint64_t)(56);
    fn_plt_malloc();
    X[20] = (uint64_t)(X[0]);
    X[22] = (uint64_t)(X[0]);
    if (X[0] == 0) goto loc_a824;
    X[0] = (uint64_t)(X[19]);
    fn_plt_strdup();
    if (X[0] == 0) goto loc_a844;
    *(uint64_t*)((X[20] + 8)) = X[0];
    if (X[23] == 0) goto loc_a810;
loc_a74c:
    X[0] = (uint64_t)(X[23]);
    fn_plt_strdup();
    if (X[0] == 0) goto loc_a834;
    X[1] = *(uint32_t*)(X[21]);
    X[3] = *(uint32_t*)((X[21]) + 4);
    X[2] = (uint32_t)(1);
    *(uint16_t*)(X[20]) = (uint16_t)X[2];
    X[1] = (uint32_t)(((uint32_t)X[1]) + 1);
    *(uint32_t*)(X[21]) = (uint32_t)X[1];
    *(uint64_t*)((X[20] + 16)) = X[0];
    memcpy((void*)((X[20] + 24)), &D[15], 8);
    *(uint32_t*)((X[20] + 32)) = (uint32_t)X[24];
    SET_FLAGS_SUB32(((uint32_t)X[1]), (((uint32_t)X[3]) << 1), ((uint32_t)X[1]) - ((((uint32_t)X[3]) << 1)));
    if (COND_gt()) goto loc_a800;
loc_a780:
    X[4] = *(uint8_t*)(X[19]);
    if (((uint32_t)X[4]) == 0) goto loc_a81c;
    X[2] = (uint32_t)(0);
loc_a78c:
    X[5] = (uint32_t)(((uint32_t)X[4]) + (((uint32_t)X[2]) << 5));
    X[19] += 1;
    X[4] = *(uint8_t*)(X[19]);
    X[2] = (uint32_t)(((uint32_t)X[5]) - ((uint32_t)X[2]));
    if (((uint32_t)X[4]) != 0) goto loc_a78c;
    X[0] = (uint32_t)(((uint32_t)X[3]) == 0 ? 0 : (((uint32_t)X[2]) / ((uint32_t)X[3])));
    X[0] = (uint32_t)(((uint32_t)X[2]) - ((uint32_t)X[0]) * ((uint32_t)X[3]));
    X[0] = ((int64_t)(int32_t)(X[0] << (32 - 32)) >> (32 - 32)) << 3;
loc_a7a8:
    X[2] = *(uint64_t*)((X[21] + 8));
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3712));
    X[3] = *(uint64_t*)((X[2] + X[0]));
    *(uint64_t*)((X[20] + 48)) = X[3];
    X[1] = *(uint32_t*)(X[1]);
    *(uint64_t*)((X[2] + X[0])) = X[20];
    if (((uint32_t)X[1]) == 0) goto loc_a708;
    X[2] = *(uint64_t*)((X[20] + 8));
    X[3] = *(uint64_t*)(((X[20] + 8)) + 8);
    X[1] = (uint64_t)(X[20]);
    X[4] = *(uint32_t*)((X[20] + 32));
    X[0] = (uint64_t)(0x17000);
    memcpy(&D[0], (void*)((X[20] + 24)), 8);
    X[0] = (uint64_t)(X[0] + 2600);
    fn_plt_printf();
    memcpy(&D[15], (void*)((SP + 64)), 8);
    X[0] = (uint64_t)(X[22]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 80;
    return;
loc_a800:
    X[0] = (uint64_t)(X[21]);
    fn_a544();
    X[3] = *(uint32_t*)((X[21] + 4));
    goto loc_a780;
loc_a810:
    X[23] = (uint64_t)(0x17000);
    X[23] = (uint64_t)(X[23] + 4088);
    goto loc_a74c;
loc_a81c:
    X[0] = (uint64_t)(0);
    goto loc_a7a8;
loc_a824:
    X[0] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[19]);
    X[0] = (uint64_t)(X[0] + 2528);
    fn_c6a0();
loc_a834:
    X[0] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[23]);
    X[0] = (uint64_t)(X[0] + 2568);
    fn_c6a0();
loc_a844:
    X[0] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[19]);
    X[0] = (uint64_t)(X[0] + 2568);
    fn_c6a0();
    /* nop */
    /* nop */
    /* nop */
}

/* Function syminit at 0xa860 */
void fn_a860(void) {
    SP += -64;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    D[0] = (double)0;
    X[1] = (uint64_t)(0x17000);
    X[29] = (uint64_t)(SP);
    X[1] = (uint64_t)(X[1] + 2648);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint64_t)(0x40000);
    X[0] = (uint64_t)(X[1]);
    X[3] = *(uint64_t*)((X[20] + 3696));
    X[2] = (uint32_t)(15);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[19] = (uint64_t)(X[20] + 3696);
    X[21] = (uint64_t)(0x17000);
    *(uint64_t*)((SP + 48)) = X[23];
    fn_a684();
    X[3] = *(uint64_t*)((X[20] + 3696));
    D[0] = (double)0;
    X[4] = (uint64_t)(X[0]);
    X[21] = (uint64_t)(X[21] + 4088);
    X[2] = (uint32_t)(15);
    X[1] = (uint64_t)(X[21]);
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 2656);
    *(uint64_t*)((X[19] + 8)) = X[4];
    fn_a684();
    X[1] = (uint32_t)(5);
    *(uint64_t*)((X[19] + 16)) = X[0];
    fn_9de8();
    X[4] = (uint64_t)(X[0]);
    X[3] = *(uint64_t*)((X[20] + 3696));
    D[0] = (double)0;
    X[23] = (uint64_t)(0x17000);
    X[23] = (uint64_t)(X[23] + 2672);
    X[1] = (uint64_t)(X[23]);
    X[2] = (uint32_t)(6);
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 2680);
    *(uint64_t*)((X[19] + 24)) = X[4];
    fn_a684();
    X[3] = *(uint64_t*)((X[20] + 3696));
    D[0] = (double)0;
    X[4] = (uint64_t)(X[0]);
    X[5] = (uint64_t)(X[0] + 16);
    *(uint64_t*)((X[19] + 32)) = X[4];
    *(uint64_t*)(((X[19] + 32)) + 8) = X[5];
    X[22] = (uint64_t)(0x18000);
    X[22] = (uint64_t)(X[22] + 1656);
    X[1] = (uint64_t)(X[22]);
    X[2] = (uint32_t)(6);
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 2688);
    fn_a684();
    X[4] = (uint64_t)(X[0]);
    X[3] = *(uint64_t*)((X[20] + 3696));
    D[0] = (double)0;
    X[5] = (uint64_t)(X[0] + 16);
    *(uint64_t*)((X[19] + 48)) = X[4];
    *(uint64_t*)(((X[19] + 48)) + 8) = X[5];
    X[1] = (uint64_t)(X[23]);
    X[2] = (uint32_t)(6);
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 2696);
    fn_a684();
    X[3] = *(uint64_t*)((X[20] + 3696));
    D[0] = (double)0;
    X[4] = (uint64_t)(X[0]);
    X[5] = (uint64_t)(X[0] + 16);
    *(uint64_t*)((X[19] + 64)) = X[4];
    *(uint64_t*)(((X[19] + 64)) + 8) = X[5];
    X[1] = (uint64_t)(X[22]);
    X[2] = (uint32_t)(6);
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 2704);
    fn_a684();
    X[5] = (uint64_t)(X[0] + 16);
    X[3] = *(uint64_t*)((X[20] + 3696));
    D[0] = (double)0;
    X[4] = (uint64_t)(X[0]);
    *(uint64_t*)((X[19] + 80)) = X[4];
    *(uint64_t*)(((X[19] + 80)) + 8) = X[5];
    X[22] = (uint64_t)(0x17000);
    X[22] = (uint64_t)(X[22] + 2712);
    X[2] = (uint32_t)(6);
    X[1] = (uint64_t)(X[22]);
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 2720);
    fn_a684();
    X[3] = *(uint64_t*)((X[20] + 3696));
    D[0] = (double)0;
    X[4] = (uint64_t)(X[0] + 16);
    X[1] = (uint64_t)(X[22]);
    X[2] = (uint32_t)(6);
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 2728);
    *(uint64_t*)((X[19] + 96)) = X[4];
    fn_a684();
    X[4] = (uint64_t)(X[0] + 16);
    X[3] = *(uint64_t*)((X[20] + 3696));
    D[0] = (double)0;
    X[1] = (uint64_t)(X[21]);
    X[2] = (uint32_t)(6);
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 2736);
    *(uint64_t*)((X[19] + 104)) = X[4];
    fn_a684();
    X[4] = (uint64_t)(X[0] + 16);
    X[3] = *(uint64_t*)((X[20] + 3696));
    D[0] = (double)0;
    X[1] = (uint64_t)(X[21]);
    X[2] = (uint32_t)(1);
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 2752);
    *(uint64_t*)((X[19] + 112)) = X[4];
    fn_a684();
    X[4] = (uint64_t)(X[0]);
    X[3] = *(uint64_t*)((X[20] + 3696));
    D[0] = (double)0;
    X[5] = (uint64_t)(X[0] + 24);
    *(uint64_t*)((X[19] + 120)) = X[4];
    *(uint64_t*)(((X[19] + 120)) + 8) = X[5];
    X[1] = (uint64_t)(X[21]);
    X[2] = (uint32_t)(1);
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 2760);
    fn_a684();
    X[3] = *(uint64_t*)((X[20] + 3696));
    D[0] = (double)0;
    X[4] = (uint64_t)(X[0]);
    X[5] = (uint64_t)(X[0] + 24);
    *(uint64_t*)((X[19] + 136)) = X[4];
    *(uint64_t*)(((X[19] + 136)) + 8) = X[5];
    X[1] = (uint64_t)(X[21]);
    X[2] = (uint32_t)(1);
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 2768);
    fn_a684();
    X[4] = (uint64_t)(X[0]);
    X[3] = *(uint64_t*)((X[20] + 3696));
    D[0] = (double)0;
    X[5] = (uint64_t)(X[0] + 24);
    *(uint64_t*)((X[19] + 152)) = X[4];
    *(uint64_t*)(((X[19] + 152)) + 8) = X[5];
    X[2] = (uint32_t)(6);
    X[1] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[1] + 2776);
    X[0] = (uint64_t)(X[0] + 2784);
    fn_a684();
    X[4] = (uint64_t)(X[0]);
    X[3] = *(uint64_t*)((X[20] + 3696));
    D[0] = (double)0;
    X[5] = (uint64_t)(X[0] + 16);
    *(uint64_t*)((X[19] + 168)) = X[4];
    *(uint64_t*)(((X[19] + 168)) + 8) = X[5];
    X[1] = (uint64_t)(X[21]);
    X[2] = (uint32_t)(1);
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 2792);
    fn_a684();
    X[3] = *(uint64_t*)((X[20] + 3696));
    D[0] = (double)0;
    X[4] = (uint64_t)(X[0]);
    X[5] = (uint64_t)(X[0] + 24);
    *(uint64_t*)((X[19] + 184)) = X[4];
    *(uint64_t*)(((X[19] + 184)) + 8) = X[5];
    X[1] = (uint64_t)(X[21]);
    X[2] = (uint32_t)(1);
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 2800);
    fn_a684();
    X[4] = (uint64_t)(X[0]);
    X[3] = *(uint64_t*)((X[20] + 3696));
    D[0] = (double)0;
    X[5] = (uint64_t)(X[0] + 24);
    *(uint64_t*)((X[19] + 200)) = X[4];
    *(uint64_t*)(((X[19] + 200)) + 8) = X[5];
    X[1] = (uint64_t)(X[21]);
    X[2] = (uint32_t)(16);
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 2808);
    fn_a684();
    *(uint64_t*)((X[19] + 216)) = X[0];
    X[0] = *(uint64_t*)((X[0] + 16));
    fn_plt_free();
    X[0] = *(uint64_t*)((X[19] + 216));
    X[1] = *(uint64_t*)((X[20] + 3696));
    X[23] = *(uint64_t*)((SP + 48));
    *(uint64_t*)((X[0] + 16)) = X[1];
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    return;
    /* nop */
    /* nop */
}

/* Function arginit at 0xab40 */
void fn_ab40(void) {
    SP += -144;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[2] = (uint32_t)(1);
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[21] = (uint64_t)(0x40000);
    X[22] = (int64_t)(int32_t)X[0];
    X[3] = *(uint64_t*)((X[21] + 3696));
    D[0] = (double)(int32_t)X[22];
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint64_t)(0x17000);
    X[19] = (uint64_t)(X[19] + 4088);
    X[20] = (uint64_t)(X[1]);
    X[0] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[19]);
    X[0] = (uint64_t)(X[0] + 2816);
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    fn_a684();
    D[0] = (double)0;
    X[3] = *(uint64_t*)((X[21] + 3696));
    X[4] = (uint64_t)(X[0] + 24);
    X[23] = (uint64_t)(X[21] + 3696);
    X[1] = (uint64_t)(X[19]);
    X[2] = (uint32_t)(16);
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 2824);
    *(uint64_t*)((X[23] + 224)) = X[4];
    fn_a684();
    X[21] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(16);
    fn_plt_malloc();
    X[19] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(8);
    X[0] = (uint64_t)(50);
    fn_plt_calloc();
    SET_FLAGS_SUB64(X[19], 0, X[19] - (0));
    if (COND_ne()) SET_FLAGS_SUB64(X[0], 0, X[0] - (0));
    else { flag_N = (4 >> 3)&1; flag_Z = (4 >> 2)&1; flag_C = (4 >> 1)&1; flag_V = 4&1; }
    if (COND_eq()) goto loc_aca0;
    X[1] = (uint64_t)(X[0]);
    *(uint64_t*)((X[23] + 232)) = X[19];
    X[0] = *(uint64_t*)((X[21] + 16));
    *(uint64_t*)((X[19] + 8)) = X[1];
    X[1] = (uint64_t)(0x1e000);
    memcpy(&D[31], (void*)((X[1] + 1088)), 8);
    memcpy((void*)(X[19]), &D[31], 8);
    fn_plt_free();
    X[0] = *(uint64_t*)((X[23] + 232));
    *(uint64_t*)((X[21] + 16)) = X[0];
    SET_FLAGS_SUB32(((uint32_t)X[22]), 0, ((uint32_t)X[22]) - (0));
    if (COND_le()) goto loc_ac8c;
    X[24] = (uint64_t)(0x17000);
    X[21] = (uint64_t)(SP + 88);
    X[24] = (uint64_t)(X[24] + 3776);
    X[19] = (uint64_t)(0);
    *(uint64_t*)((SP + 64)) = X[25];
    X[25] = (uint64_t)(SP + 80);
    goto loc_ac3c;
loc_ac20:
    memcpy(&D[0], (void*)((SP + 80)), 8);
    X[0] = (uint64_t)(X[21]);
    X[2] = (uint32_t)(3);
    X[19] = (uint64_t)(X[19] + 1);
    fn_a684();
    SET_FLAGS_SUB64(X[22], X[19], X[22] - (X[19]));
    if (COND_eq()) goto loc_ac88;
loc_ac3c:
    X[2] = (uint32_t)(((uint32_t)X[19]));
    X[1] = (uint64_t)(X[24]);
    X[0] = (uint64_t)(X[21]);
    fn_plt_sprintf();
    X[0] = *(uint64_t*)((X[20] + (X[19] << 3)));
    X[3] = (uint64_t)(X[25]);
    X[1] = (uint32_t)(0);
    X[2] = (uint64_t)(0);
    fn_da60();
    X[1] = *(uint64_t*)((X[20] + (X[19] << 3)));
    X[3] = *(uint64_t*)((X[23] + 232));
    if (((((uint32_t)X[0]) >> 0) & 1) != 0) goto loc_ac20;
    D[0] = (double)0;
    X[0] = (uint64_t)(X[21]);
    X[2] = (uint32_t)(2);
    X[19] = (uint64_t)(X[19] + 1);
    fn_a684();
    SET_FLAGS_SUB64(X[22], X[19], X[22] - (X[19]));
    if (COND_ne()) goto loc_ac3c;
loc_ac88:
    X[25] = *(uint64_t*)((SP + 64));
loc_ac8c:
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 144;
    return;
loc_aca0:
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 2384);
    *(uint64_t*)((SP + 64)) = X[25];
    fn_c6a0();
}

/* Function envinit at 0xacb0 */
void fn_acb0(void) {
    SP += -80;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[1] = (uint64_t)(0x40000);
    D[0] = (double)0;
    X[29] = (uint64_t)(SP);
    X[2] = (uint32_t)(16);
    X[3] = *(uint64_t*)((X[1] + 3696));
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[22] = (uint64_t)(X[1] + 3696);
    X[1] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[1] + 4088);
    X[21] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 2832);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    fn_a684();
    X[20] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(16);
    fn_plt_malloc();
    X[1] = (uint64_t)(8);
    X[19] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(50);
    fn_plt_calloc();
    SET_FLAGS_SUB64(X[19], 0, X[19] - (0));
    if (COND_ne()) SET_FLAGS_SUB64(X[0], 0, X[0] - (0));
    else { flag_N = (4 >> 3)&1; flag_Z = (4 >> 2)&1; flag_C = (4 >> 1)&1; flag_V = 4&1; }
    if (COND_eq()) goto loc_addc;
    X[1] = (uint64_t)(X[0]);
    *(uint64_t*)((X[22] + 240)) = X[19];
    X[0] = *(uint64_t*)((X[20] + 16));
    *(uint64_t*)((X[19] + 8)) = X[1];
    X[1] = (uint64_t)(0x1e000);
    X[24] = (uint64_t)(SP + 72);
    X[23] = (uint32_t)(61);
    memcpy(&D[31], (void*)((X[1] + 1088)), 8);
    memcpy((void*)(X[19]), &D[31], 8);
    fn_plt_free();
    X[0] = *(uint64_t*)((X[22] + 240));
    *(uint64_t*)((X[20] + 16)) = X[0];
    X[20] = *(uint64_t*)(X[21]);
    if (X[20] == 0) goto loc_adb4;
loc_ad50:
    X[0] = (uint64_t)(X[20]);
    X[1] = (uint32_t)(61);
    fn_plt_strchr();
    SET_FLAGS_SUB64(X[0], 0, X[0] - (0));
    X[19] = (uint64_t)(X[0]);
    if (COND_ne()) SET_FLAGS_SUB64(X[0], X[20], X[0] - (X[20]));
    else { flag_N = (4 >> 3)&1; flag_Z = (4 >> 2)&1; flag_C = (4 >> 1)&1; flag_V = 4&1; }
    if (COND_eq()) goto loc_adac;
    X[20] = (uint64_t)(X[0]);
    X[3] = (uint64_t)(X[24]);
    X[1] = (uint32_t)(0);
    X[2] = (uint64_t)(0);
    *(uint8_t*)(X[20]) = 0;
    X[20] += 1;
    X[0] = (uint64_t)(X[20]);
    fn_da60();
    X[3] = *(uint64_t*)((X[22] + 240));
    X[1] = (uint32_t)(((uint32_t)X[0]));
    X[0] = *(uint64_t*)(X[21]);
    if (((((uint32_t)X[1]) >> 0) & 1) == 0) goto loc_adc8;
    memcpy(&D[0], (void*)((SP + 72)), 8);
    X[1] = (uint64_t)(X[20]);
    X[2] = (uint32_t)(3);
    fn_a684();
loc_ada8:
    *(uint8_t*)(X[19]) = (uint8_t)X[23];
loc_adac:
    X[21] += 8;
    X[20] = *(uint64_t*)(X[21]);
    if (X[20] != 0) goto loc_ad50;
loc_adb4:
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 80;
    return;
loc_adc8:
    D[0] = (double)0;
    X[1] = (uint64_t)(X[20]);
    X[2] = (uint32_t)(2);
    fn_a684();
    goto loc_ada8;
loc_addc:
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 2384);
    fn_c6a0();
}

/* Function funnyvar at 0xade8 */
void fn_ade8(void) {
    SP += -16;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    X[4] = *(uint32_t*)((X[0] + 32));
    X[2] = *(uint64_t*)((X[0] + 8));
    if (((((uint32_t)X[4]) >> 4) & 1) != 0) goto loc_ae1c;
    if (((((uint32_t)X[4]) >> 5) & 1) != 0) goto loc_ae28;
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 16;
    X[1] = (uint64_t)(X[0]);
    X[3] = *(uint64_t*)((X[0] + 16));
    X[5] = (uint64_t)(0x17000);
    memcpy(&D[0], (void*)((X[0] + 24)), 8);
    X[0] = (uint64_t)(X[5] + 2912);
    fn_d86c(); return;
loc_ae1c:
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 2840);
    fn_c6a0();
loc_ae28:
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 2880);
    fn_c6a0();
    /* nop */
    /* nop */
    /* nop */
}

/* Function setfval at 0xae40 */
void fn_ae40(void) {
    SP += -48;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    D[1] = (double)0;
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint64_t)(X[0]);
    X[3] = *(uint32_t*)((X[0] + 32));
    memcpy((void*)((SP + 40)), &D[15], 8);
    D[15] = D[0] + D[1];
    SET_FLAGS_LOGIC64(X[3] & (3));
    if (COND_eq()) goto loc_af10;
    if (((((uint32_t)X[3]) >> 6) & 1) != 0) goto loc_af24;
loc_ae6c:
    X[0] = (uint64_t)(0x40000);
    X[0] = (uint64_t)(X[0] + 3696);
    X[1] = (uint64_t)(X[19] + 24);
    X[2] = *(uint64_t*)((X[0] + 128));
    SET_FLAGS_SUB64(X[2], X[1], X[2] - (X[1]));
    if (COND_eq()) goto loc_afc8;
    if (((((uint32_t)X[3]) >> 7) & 1) != 0) goto loc_af98;
    X[0] = *(uint64_t*)((X[0] + 64));
    SET_FLAGS_SUB64(X[0], X[19], X[0] - (X[19]));
    if (COND_eq()) goto loc_aff4;
loc_ae94:
    X[20] = (uint64_t)(0x3f000);
    X[20] = *(uint64_t*)((X[20] + 3712));
loc_ae9c:
    X[0] = (uint32_t)(((uint32_t)X[3]) & 6);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 2, ((uint32_t)X[0]) - (2));
    if (COND_eq()) goto loc_af84;
loc_aea8:
    SET_FLAGS_FCMP(D[15], 0.0);
    D[31] = (double)0;
    X[0] = *(uint32_t*)(X[20]);
    X[1] = (uint32_t)(4294966525);
    X[3] = (uint32_t)(((uint32_t)X[3]) & ((uint32_t)X[1]));
    *(uint64_t*)((X[19] + 40)) = 0ULL;
    X[3] = (uint32_t)(((uint32_t)X[3]) | 1);
    *(uint32_t*)((X[19] + 32)) = (uint32_t)X[3];
    D[15] = COND_ne() ? D[15] : D[31];
    if (((uint32_t)X[0]) == 0) goto loc_aef8;
    X[2] = *(uint64_t*)((X[19] + 8));
    D[0] = D[15];
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 2472);
    SET_FLAGS_SUB64(X[2], 0, X[2] - (0));
    X[1] = (uint64_t)(X[19]);
    X[2] = (uint64_t)(COND_eq() ? X[0] : X[2]);
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 3032);
    fn_plt_printf();
loc_aef8:
    D[0] = D[15];
    memcpy((void*)((X[19] + 24)), &D[15], 8);
    memcpy(&D[15], (void*)((SP + 40)), 8);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_af10:
    X[1] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[1] + 2960);
    fn_ade8();
    X[3] = *(uint32_t*)((X[19] + 32));
    if (((((uint32_t)X[3]) >> 6) & 1) == 0) goto loc_ae6c;
loc_af24:
    X[0] = *(uint64_t*)((X[19] + 8));
    *(uint64_t*)((SP + 32)) = X[21];
    X[3] = (uint64_t)(0x3f000);
    X[3] = *(uint64_t*)((X[3] + 3704));
    X[1] = (uint64_t)(0);
    X[2] = (uint32_t)(10);
    *(uint8_t*)(X[3]) = 0;
    fn_plt_strtol();
    X[1] = (uint64_t)(0x40000);
    X[21] = (uint64_t)(X[0]);
    X[0] = *(uint64_t*)((X[1] + 3824));
    D[30] = (double)(int32_t)X[21];
    memcpy(&D[0], (void*)(X[0]), 8);
    SET_FLAGS_FCMP(D[30], D[0]);
    if (COND_gt()) goto loc_b028;
loc_af60:
    X[20] = (uint64_t)(0x3f000);
    X[20] = *(uint64_t*)((X[20] + 3712));
    X[0] = *(uint32_t*)(X[20]);
    if (((uint32_t)X[0]) != 0) goto loc_b010;
loc_af70:
    X[3] = *(uint32_t*)((X[19] + 32));
    X[21] = *(uint64_t*)((SP + 32));
    X[0] = (uint32_t)(((uint32_t)X[3]) & 6);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 2, ((uint32_t)X[0]) - (2));
    if (COND_ne()) goto loc_aea8;
loc_af84:
    X[0] = *(uint64_t*)((X[19] + 16));
    fn_plt_free();
    *(uint64_t*)((X[19] + 16)) = 0ULL;
    X[3] = *(uint32_t*)((X[19] + 32));
    goto loc_aea8;
loc_af98:
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3656));
    X[2] = (uint32_t)(1);
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3704));
    *(uint8_t*)(X[1]) = 0;
    X[20] = (uint64_t)(0x3f000);
    X[20] = *(uint64_t*)((X[20] + 3712));
    *(uint8_t*)(X[0]) = (uint8_t)X[2];
    fn_c920();
    X[3] = *(uint32_t*)((X[19] + 32));
    goto loc_ae9c;
loc_afc8:
    X[0] = (uint32_t)(int32_t)D[15];
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3704));
    X[20] = (uint64_t)(0x3f000);
    X[20] = *(uint64_t*)((X[20] + 3712));
    *(uint8_t*)(X[1]) = 0;
    fn_d0f0();
    X[0] = *(uint32_t*)(X[20]);
    if (((uint32_t)X[0]) != 0) goto loc_b034;
    X[3] = *(uint32_t*)((X[19] + 32));
    goto loc_ae9c;
loc_aff4:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3704));
    X[0] = *(uint8_t*)(X[0]);
    if (((((uint32_t)X[0]) >> 0) & 1) != 0) goto loc_ae94;
    fn_d540();
    X[3] = *(uint32_t*)((X[19] + 32));
    goto loc_ae94;
loc_b010:
    D[0] = D[15];
    X[1] = (uint32_t)(((uint32_t)X[21]));
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 2976);
    fn_plt_printf();
    goto loc_af70;
loc_b028:
    X[0] = (uint32_t)(((uint32_t)X[21]));
    fn_d004();
    goto loc_af60;
loc_b034:
    D[0] = D[15];
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 3000);
    fn_plt_printf();
    X[3] = *(uint32_t*)((X[19] + 32));
    goto loc_ae9c;
}

/* Function get_str_val at 0xb04c */
void fn_b04c(void) {
    SP += -320;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint64_t)(X[0]);
    X[20] = (uint64_t)(X[1]);
    X[2] = *(uint32_t*)((X[0] + 32));
    SET_FLAGS_LOGIC64(X[2] & (3));
    if (COND_eq()) goto loc_b1a8;
loc_b06c:
    if (((((uint32_t)X[2]) >> 6) & 1) == 0) goto loc_b080;
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3656));
    X[0] = *(uint8_t*)(X[0]);
    if (((((uint32_t)X[0]) >> 0) & 1) == 0) goto loc_b2b8;
loc_b080:
    if (((((uint32_t)X[2]) >> 7) & 1) != 0) goto loc_b18c;
loc_b084:
    if (((((uint32_t)X[2]) >> 1) & 1) != 0) goto loc_b124;
    memcpy((void*)((SP + 40)), &D[15], 8);
    X[0] = (uint64_t)(9218868437227405311);
    memcpy(&D[15], (void*)((X[19] + 24)), 8);
    memcpy(&D[31], &X[0], 8);
    *(uint64_t*)((SP + 32)) = X[21];
    D[30] = fabs(D[15]);
    SET_FLAGS_FCMP(D[30], D[31]);
    if (COND_le()) goto loc_b1bc;
    SET_FLAGS_FCMP(D[15], 0.0);
    X[1] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[1] + 3072);
    X[0] = (uint64_t)(X[0] + 3080);
    X[0] = (uint64_t)(COND_mi() ? X[0] : X[1]);
loc_b0c0:
    X[21] = (uint64_t)(SP + 64);
    X[1] = *(uint32_t*)(X[0]);
    X[0] = *(uint8_t*)((X[0] + 4));
    *(uint32_t*)((SP + 64)) = (uint32_t)X[1];
    *(uint8_t*)((X[21] + 4)) = (uint8_t)X[0];
loc_b0d4:
    X[0] = (uint64_t)(X[21]);
    fn_plt_strdup();
    X[4] = (uint64_t)(X[0]);
    if (X[0] == 0) goto loc_b4bc;
    X[1] = (uint64_t)(0x40000);
    *(uint64_t*)((X[19] + 16)) = X[4];
    X[0] = *(uint32_t*)((X[19] + 32));
    X[1] = *(uint64_t*)((X[1] + 3792));
    SET_FLAGS_SUB64(X[1], X[20], X[1] - (X[20]));
    if (COND_eq()) goto loc_b354;
    X[1] = (uint32_t)(4294966779);
    X[0] = (uint32_t)(((uint32_t)X[0]) & ((uint32_t)X[1]));
    X[1] = (uint32_t)(258);
    X[0] = (uint32_t)(((uint32_t)X[0]) | ((uint32_t)X[1]));
loc_b10c:
    X[1] = *(uint64_t*)(X[20]);
    X[21] = *(uint64_t*)((SP + 32));
    memcpy(&D[15], (void*)((SP + 40)), 8);
    *(uint32_t*)((X[19] + 32)) = (uint32_t)X[0];
    *(uint64_t*)((X[19] + 40)) = X[1];
    goto loc_b13c;
loc_b124:
    X[0] = *(uint64_t*)((X[19] + 32));
    X[1] = (uint64_t)(69);
    X[0] = (uint64_t)(X[0] & X[1]);
    SET_FLAGS_SUB64(X[0], 1, X[0] - (1));
    if (COND_eq()) goto loc_b1f8;
loc_b138:
    X[4] = *(uint64_t*)((X[19] + 16));
loc_b13c:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) == 0) goto loc_b17c;
    X[2] = *(uint64_t*)((X[19] + 8));
    X[1] = (uint64_t)(0x17000);
    X[5] = *(uint32_t*)((X[19] + 32));
    X[1] = (uint64_t)(X[1] + 2472);
    SET_FLAGS_SUB64(X[2], 0, X[2] - (0));
    X[3] = (uint64_t)(X[4]);
    X[2] = (uint64_t)(COND_eq() ? X[1] : X[2]);
    X[0] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[19]);
    X[0] = (uint64_t)(X[0] + 3120);
    fn_plt_printf();
    X[4] = *(uint64_t*)((X[19] + 16));
loc_b17c:
    X[0] = (uint64_t)(X[4]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 320;
    return;
loc_b18c:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3704));
    X[0] = *(uint8_t*)(X[0]);
    if (((((uint32_t)X[0]) >> 0) & 1) != 0) goto loc_b084;
    fn_d540();
    X[2] = *(uint32_t*)((X[19] + 32));
    goto loc_b084;
loc_b1a8:
    X[1] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[1] + 3096);
    fn_ade8();
    X[2] = *(uint32_t*)((X[19] + 32));
    goto loc_b06c;
loc_b1bc:
    SET_FLAGS_FCMP(D[15], D[15]);
    if (COND_vs()) goto loc_b3a4;
    D[0] = D[15];
    X[0] = (uint64_t)(SP + 56);
    fn_plt_modf();
    SET_FLAGS_FCMP(D[0], 0.0);
    if (COND_ne()) goto loc_b2c4;
    D[0] = D[15];
    X[21] = (uint64_t)(SP + 64);
    X[0] = (uint64_t)(X[21]);
    X[2] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(256);
    X[2] = (uint64_t)(X[2] + 3112);
    fn_plt_snprintf();
    goto loc_b0d4;
loc_b1f8:
    X[0] = (uint64_t)(0x40000);
    X[0] = *(uint64_t*)((X[0] + 3792));
    SET_FLAGS_SUB64(X[0], X[20], X[0] - (X[20]));
    if (COND_eq()) goto loc_b2e0;
    if (((((uint32_t)X[2]) >> 9) & 1) != 0) goto loc_b220;
    if (((((uint32_t)X[2]) >> 8) & 1) == 0) goto loc_b138;
    X[0] = *(uint64_t*)(X[20]);
    X[1] = *(uint64_t*)((X[19] + 40));
    SET_FLAGS_SUB64(X[1], X[0], X[1] - (X[0]));
    if (COND_eq()) goto loc_b138;
loc_b220:
    X[2] = (uint32_t)(((uint32_t)X[2]) & 6);
    *(uint64_t*)((SP + 32)) = X[21];
    memcpy((void*)((SP + 40)), &D[15], 8);
    SET_FLAGS_SUB32(((uint32_t)X[2]), 2, ((uint32_t)X[2]) - (2));
    if (COND_eq()) goto loc_b450;
loc_b234:
    memcpy(&D[15], (void*)((X[19] + 24)), 8);
    X[0] = (uint64_t)(9218868437227405311);
    memcpy(&D[31], &X[0], 8);
    D[30] = fabs(D[15]);
    SET_FLAGS_FCMP(D[30], D[31]);
    if (COND_le()) goto loc_b368;
    SET_FLAGS_FCMP(D[15], 0.0);
    X[1] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[1] + 3072);
    X[0] = (uint64_t)(X[0] + 3080);
    X[0] = (uint64_t)(COND_mi() ? X[0] : X[1]);
loc_b264:
    X[21] = (uint64_t)(SP + 64);
    X[1] = *(uint32_t*)(X[0]);
    X[0] = *(uint8_t*)((X[0] + 4));
    *(uint32_t*)((SP + 64)) = (uint32_t)X[1];
    *(uint8_t*)((X[21] + 4)) = (uint8_t)X[0];
loc_b278:
    X[0] = (uint64_t)(X[21]);
    fn_plt_strdup();
    X[4] = (uint64_t)(X[0]);
    if (X[0] == 0) goto loc_b4bc;
    X[0] = *(uint32_t*)((X[19] + 32));
    X[1] = (uint32_t)(4294966779);
    X[2] = (uint32_t)(258);
    *(uint64_t*)((X[19] + 16)) = X[4];
loc_b298:
    X[0] = (uint32_t)(((uint32_t)X[0]) & ((uint32_t)X[1]));
    memcpy(&D[15], (void*)((SP + 40)), 8);
    X[1] = *(uint64_t*)(X[20]);
    X[0] = (uint32_t)(((uint32_t)X[0]) | ((uint32_t)X[2]));
    X[21] = *(uint64_t*)((SP + 32));
    *(uint32_t*)((X[19] + 32)) = (uint32_t)X[0];
    *(uint64_t*)((X[19] + 40)) = X[1];
    goto loc_b13c;
loc_b2b8:
    fn_e208();
    X[2] = *(uint32_t*)((X[19] + 32));
    goto loc_b084;
loc_b2c4:
    X[2] = *(uint64_t*)(X[20]);
    D[0] = D[15];
    X[21] = (uint64_t)(SP + 64);
    X[1] = (uint64_t)(256);
    X[0] = (uint64_t)(X[21]);
    fn_plt_snprintf();
    goto loc_b0d4;
loc_b2e0:
    if (((((uint32_t)X[2]) >> 8) & 1) != 0) goto loc_b2f8;
    if (((((uint32_t)X[2]) >> 9) & 1) == 0) goto loc_b138;
    X[0] = *(uint64_t*)(X[20]);
    X[1] = *(uint64_t*)((X[19] + 40));
    SET_FLAGS_SUB64(X[1], X[0], X[1] - (X[0]));
    if (COND_eq()) goto loc_b138;
loc_b2f8:
    X[2] = (uint32_t)(((uint32_t)X[2]) & 6);
    *(uint64_t*)((SP + 32)) = X[21];
    memcpy((void*)((SP + 40)), &D[15], 8);
    SET_FLAGS_SUB32(((uint32_t)X[2]), 2, ((uint32_t)X[2]) - (2));
    if (COND_eq()) goto loc_b440;
loc_b30c:
    memcpy(&D[15], (void*)((X[19] + 24)), 8);
    X[0] = (uint64_t)(9218868437227405311);
    memcpy(&D[31], &X[0], 8);
    D[30] = fabs(D[15]);
    SET_FLAGS_FCMP(D[30], D[31]);
    if (COND_le()) goto loc_b3c4;
    SET_FLAGS_FCMP(D[15], 0.0);
    X[1] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[1] + 3072);
    X[0] = (uint64_t)(X[0] + 3080);
    X[0] = (uint64_t)(COND_mi() ? X[0] : X[1]);
loc_b33c:
    X[21] = (uint64_t)(SP + 64);
    X[1] = *(uint32_t*)(X[0]);
    X[0] = *(uint8_t*)((X[0] + 4));
    *(uint32_t*)((SP + 64)) = (uint32_t)X[1];
    *(uint8_t*)((X[21] + 4)) = (uint8_t)X[0];
    goto loc_b400;
loc_b354:
    X[1] = (uint32_t)(4294967035);
    X[0] = (uint32_t)(((uint32_t)X[0]) & ((uint32_t)X[1]));
    X[1] = (uint32_t)(514);
    X[0] = (uint32_t)(((uint32_t)X[0]) | ((uint32_t)X[1]));
    goto loc_b10c;
loc_b368:
    SET_FLAGS_FCMP(D[15], D[15]);
    if (COND_vs()) goto loc_b460;
    D[0] = D[15];
    X[0] = (uint64_t)(SP + 56);
    fn_plt_modf();
    SET_FLAGS_FCMP(D[0], 0.0);
    if (COND_ne()) goto loc_b424;
    D[0] = D[15];
    X[21] = (uint64_t)(SP + 64);
    X[0] = (uint64_t)(X[21]);
    X[2] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(256);
    X[2] = (uint64_t)(X[2] + 3112);
    fn_plt_snprintf();
    goto loc_b278;
loc_b3a4:
    memcpy(&X[0], &D[15], 8);
    X[1] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[1] + 3088);
    SET_FLAGS_SUB64(X[0], 0, X[0] - (0));
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 3064);
    X[0] = (uint64_t)(COND_ge() ? X[0] : X[1]);
    goto loc_b0c0;
loc_b3c4:
    SET_FLAGS_FCMP(D[15], D[15]);
    if (COND_vs()) goto loc_b49c;
    D[0] = D[15];
    X[0] = (uint64_t)(SP + 56);
    fn_plt_modf();
    SET_FLAGS_FCMP(D[0], 0.0);
    if (COND_ne()) goto loc_b480;
    D[0] = D[15];
    X[21] = (uint64_t)(SP + 64);
    X[2] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[21]);
    X[2] = (uint64_t)(X[2] + 3112);
    X[1] = (uint64_t)(256);
    fn_plt_snprintf();
    /* nop */
loc_b400:
    X[0] = (uint64_t)(X[21]);
    fn_plt_strdup();
    X[4] = (uint64_t)(X[0]);
    if (X[0] == 0) goto loc_b4bc;
    X[0] = *(uint32_t*)((X[19] + 32));
    X[1] = (uint32_t)(4294967035);
    X[2] = (uint32_t)(514);
    *(uint64_t*)((X[19] + 16)) = X[4];
    goto loc_b298;
loc_b424:
    X[2] = *(uint64_t*)(X[20]);
    D[0] = D[15];
    X[21] = (uint64_t)(SP + 64);
    X[1] = (uint64_t)(256);
    X[0] = (uint64_t)(X[21]);
    fn_plt_snprintf();
    goto loc_b278;
loc_b440:
    X[0] = *(uint64_t*)((X[19] + 16));
    fn_plt_free();
    *(uint64_t*)((X[19] + 16)) = 0ULL;
    goto loc_b30c;
loc_b450:
    X[0] = *(uint64_t*)((X[19] + 16));
    fn_plt_free();
    *(uint64_t*)((X[19] + 16)) = 0ULL;
    goto loc_b234;
loc_b460:
    memcpy(&X[0], &D[15], 8);
    X[1] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[1] + 3088);
    SET_FLAGS_SUB64(X[0], 0, X[0] - (0));
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 3064);
    X[0] = (uint64_t)(COND_ge() ? X[0] : X[1]);
    goto loc_b264;
loc_b480:
    X[2] = *(uint64_t*)(X[20]);
    D[0] = D[15];
    X[21] = (uint64_t)(SP + 64);
    X[1] = (uint64_t)(256);
    X[0] = (uint64_t)(X[21]);
    fn_plt_snprintf();
    goto loc_b400;
loc_b49c:
    memcpy(&X[0], &D[15], 8);
    X[1] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[1] + 3088);
    SET_FLAGS_SUB64(X[0], 0, X[0] - (0));
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 3064);
    X[0] = (uint64_t)(COND_ge() ? X[0] : X[1]);
    goto loc_b33c;
loc_b4bc:
    X[0] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[21]);
    X[0] = (uint64_t)(X[0] + 2568);
    fn_c6a0();
}

/* Function getfval at 0xb4cc */
void fn_b4cc(void) {
    SP += -48;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    X[1] = *(uint32_t*)((X[0] + 32));
    *(uint64_t*)((SP + 16)) = X[19];
    X[19] = (uint64_t)(X[0]);
    memcpy((void*)((SP + 24)), &D[15], 8);
    SET_FLAGS_LOGIC64(X[1] & (3));
    if (COND_eq()) goto loc_b5bc;
loc_b4ec:
    if (((((uint32_t)X[1]) >> 6) & 1) == 0) goto loc_b500;
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3656));
    X[0] = *(uint8_t*)(X[0]);
    if (((((uint32_t)X[0]) >> 0) & 1) == 0) goto loc_b5dc;
loc_b500:
    if (((((uint32_t)X[1]) >> 7) & 1) != 0) goto loc_b560;
loc_b504:
    if (((((uint32_t)X[1]) >> 0) & 1) == 0) goto loc_b580;
loc_b508:
    memcpy(&D[15], (void*)((X[19] + 24)), 8);
loc_b50c:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) == 0) goto loc_b54c;
    X[2] = *(uint64_t*)((X[19] + 8));
    D[0] = D[15];
    X[3] = *(uint32_t*)((X[19] + 32));
    X[0] = (uint64_t)(0x17000);
    SET_FLAGS_SUB64(X[2], 0, X[2] - (0));
    X[0] = (uint64_t)(X[0] + 2472);
    X[2] = (uint64_t)(COND_eq() ? X[0] : X[2]);
    X[1] = (uint64_t)(X[19]);
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 3160);
    fn_plt_printf();
    memcpy(&D[15], (void*)((X[19] + 24)), 8);
loc_b54c:
    X[19] = *(uint64_t*)((SP + 16));
    D[0] = D[15];
    memcpy(&D[15], (void*)((SP + 24)), 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_b560:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3704));
    X[0] = *(uint8_t*)(X[0]);
    if (((((uint32_t)X[0]) >> 0) & 1) != 0) goto loc_b504;
    fn_d540();
    X[1] = *(uint32_t*)((X[19] + 32));
    if (((((uint32_t)X[1]) >> 0) & 1) != 0) goto loc_b508;
    /* nop */
loc_b580:
    X[0] = *(uint64_t*)((X[19] + 16));
    X[3] = (uint64_t)(SP + 40);
    X[2] = (uint64_t)(SP + 39);
    X[1] = (uint32_t)(1);
    fn_da60();
    if (((((uint32_t)X[0]) >> 0) & 1) == 0) goto loc_b5d0;
    memcpy(&D[15], (void*)((SP + 40)), 8);
    X[0] = *(uint8_t*)((SP + 39));
    memcpy((void*)((X[19] + 24)), &D[15], 8);
    if (((((uint32_t)X[0]) >> 0) & 1) == 0) goto loc_b50c;
    X[0] = *(uint32_t*)((X[19] + 32));
    if (((((uint32_t)X[0]) >> 3) & 1) != 0) goto loc_b50c;
    X[0] = (uint32_t)(((uint32_t)X[0]) | 1);
    *(uint32_t*)((X[19] + 32)) = (uint32_t)X[0];
    goto loc_b50c;
loc_b5bc:
    X[1] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[1] + 3096);
    fn_ade8();
    X[1] = *(uint32_t*)((X[19] + 32));
    goto loc_b4ec;
loc_b5d0:
    D[15] = (double)0;
    memcpy((void*)((X[19] + 24)), &D[15], 8);
    goto loc_b50c;
loc_b5dc:
    fn_e208();
    X[1] = *(uint32_t*)((X[19] + 32));
    goto loc_b504;
}

/* Function setsval at 0xb5e8 */
void fn_b5e8(void) {
    SP += -64;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[21] = (uint64_t)(X[1]);
    X[22] = (uint64_t)(0x3f000);
    X[22] = *(uint64_t*)((X[22] + 3712));
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint64_t)(X[0]);
    X[0] = *(uint32_t*)(X[22]);
    *(uint64_t*)((SP + 48)) = X[23];
    if (((uint32_t)X[0]) == 0) goto loc_b658;
    X[5] = (uint64_t)(0x3f000);
    X[5] = *(uint64_t*)((X[5] + 3656));
    X[1] = (uint64_t)(0x17000);
    X[3] = (uint64_t)(0x3f000);
    X[3] = *(uint64_t*)((X[3] + 3704));
    X[1] = (uint64_t)(X[1] + 2472);
    X[2] = *(uint64_t*)((X[19] + 8));
    X[0] = (uint64_t)(0x17000);
    X[6] = *(uint8_t*)(X[5]);
    X[0] = (uint64_t)(X[0] + 3192);
    X[5] = *(uint8_t*)(X[3]);
    SET_FLAGS_SUB64(X[2], 0, X[2] - (0));
    X[4] = *(uint32_t*)((X[19] + 32));
    X[2] = (uint64_t)(COND_eq() ? X[1] : X[2]);
    X[3] = (uint64_t)(X[21]);
    X[1] = (uint64_t)(X[19]);
    fn_plt_printf();
loc_b658:
    X[0] = *(uint32_t*)((X[19] + 32));
    SET_FLAGS_LOGIC64(X[0] & (3));
    if (COND_eq()) goto loc_b7f4;
loc_b664:
    X[23] = (uint64_t)(0x3f000);
    X[23] = *(uint64_t*)((X[23] + 3808));
    X[0] = *(uint8_t*)(X[23]);
    if (((((uint32_t)X[0]) >> 0) & 1) == 0) goto loc_b698;
    X[20] = (uint64_t)(0x40000);
    X[0] = (uint64_t)(X[20] + 3696);
    X[0] = *(uint64_t*)((X[0] + 48));
    SET_FLAGS_SUB64(X[0], X[19], X[0] - (X[19]));
    if (COND_eq()) goto loc_b834;
loc_b688:
    X[20] = (uint64_t)(X[20] + 3696);
    X[0] = *(uint64_t*)((X[20] + 32));
    SET_FLAGS_SUB64(X[0], X[19], X[0] - (X[19]));
    if (COND_eq()) goto loc_b84c;
loc_b698:
    X[0] = *(uint32_t*)((X[19] + 32));
    if (((((uint32_t)X[0]) >> 6) & 1) != 0) goto loc_b798;
    if (((((uint32_t)X[0]) >> 7) & 1) != 0) goto loc_b768;
    X[0] = (uint64_t)(0x40000);
    X[0] = *(uint64_t*)((X[0] + 3760));
    SET_FLAGS_SUB64(X[0], X[19], X[0] - (X[19]));
    if (COND_eq()) goto loc_b81c;
loc_b6b4:
    if (X[21] == 0) goto loc_b78c;
loc_b6b8:
    X[0] = (uint64_t)(X[21]);
    fn_plt_strdup();
    X[20] = (uint64_t)(X[0]);
    if (X[0] == 0) goto loc_b8c8;
    X[5] = *(uint32_t*)((X[19] + 32));
    X[0] = (uint32_t)(((uint32_t)X[5]) & 6);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 2, ((uint32_t)X[0]) - (2));
    if (COND_eq()) goto loc_b808;
loc_b6d8:
    X[0] = *(uint32_t*)(X[22]);
    X[1] = (uint32_t)(4294966522);
    X[5] = (uint32_t)(((uint32_t)X[5]) & ((uint32_t)X[1]));
    *(uint64_t*)((X[19] + 40)) = 0ULL;
    X[5] = (uint32_t)(((uint32_t)X[5]) | 2);
    *(uint32_t*)((X[19] + 32)) = (uint32_t)X[5];
    if (((uint32_t)X[0]) == 0) goto loc_b738;
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3656));
    X[1] = (uint64_t)(0x17000);
    X[3] = (uint64_t)(0x3f000);
    X[3] = *(uint64_t*)((X[3] + 3704));
    X[1] = (uint64_t)(X[1] + 2472);
    X[2] = *(uint64_t*)((X[19] + 8));
    X[4] = (uint64_t)(X[20]);
    X[7] = *(uint8_t*)(X[0]);
    X[0] = (uint64_t)(0x17000);
    X[6] = *(uint8_t*)(X[3]);
    SET_FLAGS_SUB64(X[2], 0, X[2] - (0));
    X[2] = (uint64_t)(COND_eq() ? X[1] : X[2]);
    X[0] = (uint64_t)(X[0] + 3328);
    X[3] = (uint64_t)(X[20]);
    X[1] = (uint64_t)(X[19]);
    fn_plt_printf();
loc_b738:
    X[1] = (uint64_t)(0x40000);
    X[0] = (uint64_t)(X[19] + 24);
    *(uint64_t*)((X[19] + 16)) = X[20];
    X[1] = *(uint64_t*)((X[1] + 3824));
    SET_FLAGS_SUB64(X[1], X[0], X[1] - (X[0]));
    if (COND_eq()) goto loc_b85c;
    X[23] = *(uint64_t*)((SP + 48));
    X[0] = (uint64_t)(X[20]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    return;
loc_b768:
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3656));
    X[2] = (uint32_t)(1);
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3704));
    *(uint8_t*)(X[1]) = 0;
    *(uint8_t*)(X[0]) = (uint8_t)X[2];
    fn_c920();
    if (X[21] != 0) goto loc_b6b8;
loc_b78c:
    X[21] = (uint64_t)(0x17000);
    X[21] = (uint64_t)(X[21] + 4088);
    goto loc_b6b8;
loc_b798:
    X[0] = *(uint64_t*)((X[19] + 8));
    X[1] = (uint64_t)(0);
    X[3] = (uint64_t)(0x3f000);
    X[3] = *(uint64_t*)((X[3] + 3704));
    X[2] = (uint32_t)(10);
    *(uint8_t*)(X[3]) = 0;
    fn_plt_strtol();
    X[1] = (uint64_t)(0x40000);
    X[20] = (uint64_t)(X[0]);
    X[0] = *(uint64_t*)((X[1] + 3824));
    D[31] = (double)(int32_t)X[20];
    memcpy(&D[30], (void*)(X[0]), 8);
    SET_FLAGS_FCMP(D[31], D[30]);
    if (COND_gt()) goto loc_b8a8;
loc_b7d0:
    X[0] = *(uint32_t*)(X[22]);
    if (((uint32_t)X[0]) == 0) goto loc_b6b4;
    X[1] = (uint32_t)(((uint32_t)X[20]));
    X[3] = (uint64_t)(X[21]);
    X[2] = (uint64_t)(X[21]);
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 3296);
    fn_plt_printf();
    goto loc_b6b4;
loc_b7f4:
    X[0] = (uint64_t)(X[19]);
    X[1] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[1] + 2960);
    fn_ade8();
    goto loc_b664;
loc_b808:
    X[0] = *(uint64_t*)((X[19] + 16));
    fn_plt_free();
    *(uint64_t*)((X[19] + 16)) = 0ULL;
    X[5] = *(uint32_t*)((X[19] + 32));
    goto loc_b6d8;
loc_b81c:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3704));
    X[0] = *(uint8_t*)(X[0]);
    if (((((uint32_t)X[0]) >> 0) & 1) != 0) goto loc_b6b4;
    fn_d540();
    goto loc_b6b4;
loc_b834:
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 3248);
    fn_d86c();
    X[0] = *(uint8_t*)(X[23]);
    if (((((uint32_t)X[0]) >> 0) & 1) != 0) goto loc_b688;
    goto loc_b698;
loc_b84c:
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 704);
    fn_d86c();
    goto loc_b698;
loc_b85c:
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3704));
    X[0] = (uint64_t)(X[19]);
    memcpy((void*)((SP + 56)), &D[15], 8);
    *(uint8_t*)(X[1]) = 0;
    fn_b4cc();
    X[0] = (uint32_t)(int32_t)D[0];
    D[15] = D[0];
    fn_d0f0();
    X[0] = *(uint32_t*)(X[22]);
    if (((uint32_t)X[0]) != 0) goto loc_b8b4;
loc_b888:
    X[20] = *(uint64_t*)((X[19] + 16));
    X[23] = *(uint64_t*)((SP + 48));
    X[0] = (uint64_t)(X[20]);
    memcpy(&D[15], (void*)((SP + 56)), 8);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    return;
loc_b8a8:
    X[0] = (uint32_t)(((uint32_t)X[20]));
    fn_d004();
    goto loc_b7d0;
loc_b8b4:
    D[0] = D[15];
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 3376);
    fn_plt_printf();
    goto loc_b888;
loc_b8c8:
    X[0] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[21]);
    X[0] = (uint64_t)(X[0] + 2568);
    memcpy((void*)((SP + 56)), &D[15], 8);
    fn_c6a0();
    /* nop */
}

/* Function getsval at 0xb8e0 */
void fn_b8e0(void) {
    X[1] = (uint64_t)(0x40000);
    X[1] = *(uint64_t*)((X[1] + 3800));
    fn_b04c(); return;
}

/* Function getpssval at 0xb8ec */
void fn_b8ec(void) {
    X[1] = (uint64_t)(0x40000);
    X[1] = *(uint64_t*)((X[1] + 3792));
    fn_b04c(); return;
    /* nop */
    /* nop */
}

/* Function tostring at 0xb900 */
void fn_b900(void) {
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    X[19] = (uint64_t)(X[0]);
    fn_plt_strdup();
    if (X[0] == 0) goto loc_b924;
    X[19] = *(uint64_t*)((SP + 16));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_b924:
    X[0] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[19]);
    X[0] = (uint64_t)(X[0] + 2568);
    fn_c6a0();
    /* nop */
    /* nop */
    /* nop */
}

/* Function tostringN at 0xb940 */
void fn_b940(void) {
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[1]);
    fn_plt_malloc();
    if (X[0] == 0) goto loc_b978;
    X[19] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(X[20]);
    fn_plt_strcpy();
    X[0] = (uint64_t)(X[19]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_b978:
    X[0] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[20]);
    X[0] = (uint64_t)(X[0] + 2568);
    fn_c6a0();
}

/* Function catstr at 0xb988 */
void fn_b988(void) {
    SP += -64;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint64_t)(X[1]);
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    X[24] = (uint64_t)(0x40000);
    X[20] = (uint64_t)(X[24] + 3696);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[1] = *(uint64_t*)((X[20] + 104));
    fn_b04c();
    X[22] = (uint64_t)(X[0]);
    X[1] = *(uint64_t*)((X[20] + 104));
    X[0] = (uint64_t)(X[19]);
    fn_b04c();
    X[23] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[22]);
    fn_plt_strlen();
    X[19] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[23]);
    fn_plt_strlen();
    X[19] = (uint64_t)(X[19] + X[0]);
    X[21] = (uint64_t)(X[19] + 1);
    X[0] = (uint64_t)(X[21]);
    fn_plt_malloc();
    if (X[0] == 0) goto loc_ba74;
    X[1] = (uint64_t)(X[21]);
    X[4] = (uint64_t)(X[23]);
    X[3] = (uint64_t)(X[22]);
    X[2] = (uint64_t)(0x17000);
    X[2] = (uint64_t)(X[2] + 3448);
    X[20] = (uint64_t)(X[0]);
    X[19] = (uint64_t)(X[19] + 2);
    fn_plt_snprintf();
    X[0] = (uint64_t)(X[19]);
    fn_plt_malloc();
    X[21] = (uint64_t)(X[0]);
    if (X[0] == 0) goto loc_ba74;
    X[1] = (uint64_t)(X[19]);
    X[3] = (uint64_t)(X[20]);
    X[2] = (uint64_t)(0x17000);
    X[2] = (uint64_t)(X[2] + 3456);
    fn_plt_snprintf();
    X[3] = *(uint64_t*)((X[24] + 3696));
    D[0] = (double)0;
    X[1] = (uint64_t)(X[20]);
    X[2] = (uint32_t)(14);
    X[0] = (uint64_t)(X[21]);
    fn_a684();
    X[19] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[20]);
    fn_plt_free();
    X[0] = (uint64_t)(X[21]);
    fn_plt_free();
    X[0] = (uint64_t)(X[19]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    return;
loc_ba74:
    X[0] = (uint64_t)(0x17000);
    X[2] = (uint64_t)(X[23]);
    X[1] = (uint64_t)(X[22]);
    X[0] = (uint64_t)(X[0] + 3408);
    fn_c6a0();
}

/* Function qstring at 0xba88 */
void fn_ba88(void) {
    SP += -96;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[22] = (uint64_t)(X[0]);
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    X[26] = (uint32_t)(((uint32_t)X[1]));
    fn_plt_strlen();
    X[0] = (uint64_t)(X[0] + 3);
    fn_plt_malloc();
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    if (X[0] == 0) goto loc_bcf4;
    X[2] = *(uint8_t*)(X[22]);
    X[24] = (uint64_t)(0x17000);
    X[23] = (uint64_t)(X[0]);
    X[20] = (uint64_t)(X[0]);
    X[24] = (uint64_t)(X[24] + 3496);
    X[19] = (uint64_t)(X[22]);
    SET_FLAGS_SUB32(((uint32_t)X[26]), ((uint32_t)X[2]), ((uint32_t)X[26]) - (((uint32_t)X[2])));
    if (COND_eq()) goto loc_bb64;
    *(uint64_t*)((SP + 80)) = X[27];
    goto loc_baf8;
loc_bae0:
    *(uint8_t*)(X[20]) = (uint8_t)X[2];
    X[2] = (uint32_t)(((uint32_t)X[21]));
    X[20] = (uint64_t)(X[25]);
loc_baec:
    X[19] = (uint64_t)(X[19] + 1);
    SET_FLAGS_SUB32(((uint32_t)X[2]), ((uint32_t)X[26]), ((uint32_t)X[2]) - (((uint32_t)X[26])));
    if (COND_eq()) goto loc_bb60;
loc_baf8:
    SET_FLAGS_SUB32(((uint32_t)X[2]), 10, ((uint32_t)X[2]) - (10));
    if (COND_eq()) goto loc_bb84;
    X[21] = *(uint8_t*)((X[19] + 1));
    X[25] = (uint64_t)(X[20] + 1);
    SET_FLAGS_SUB32(((uint32_t)X[2]), 92, ((uint32_t)X[2]) - (92));
    if (COND_ne()) goto loc_bae0;
    if (((uint32_t)X[21]) == 0) goto loc_bc84;
    X[27] = (uint64_t)(X[19] + 1);
    SET_FLAGS_SUB32(((uint32_t)X[21]), 110, ((uint32_t)X[21]) - (110));
    if (COND_eq()) goto loc_bc6c;
    if (COND_hi()) goto loc_bb98;
    SET_FLAGS_SUB32(((uint32_t)X[21]), 98, ((uint32_t)X[21]) - (98));
    if (COND_eq()) goto loc_bc54;
    if (COND_hi()) goto loc_bc04;
    SET_FLAGS_SUB32(((uint32_t)X[21]), 92, ((uint32_t)X[21]) - (92));
    if (COND_eq()) goto loc_bbc8;
    SET_FLAGS_SUB32(((uint32_t)X[21]), 97, ((uint32_t)X[21]) - (97));
    if (COND_ne()) goto loc_bbdc;
    X[2] = *(uint8_t*)((X[19] + 2));
    X[0] = (uint32_t)(7);
    X[19] = (uint64_t)(X[27]);
    *(uint8_t*)(X[20]) = (uint8_t)X[0];
    X[19] = (uint64_t)(X[19] + 1);
    X[20] = (uint64_t)(X[25]);
    SET_FLAGS_SUB32(((uint32_t)X[2]), ((uint32_t)X[26]), ((uint32_t)X[2]) - (((uint32_t)X[26])));
    if (COND_ne()) goto loc_baf8;
loc_bb60:
    X[27] = *(uint64_t*)((SP + 80));
loc_bb64:
    *(uint8_t*)(X[20]) = 0;
    X[0] = (uint64_t)(X[23]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 96;
    return;
loc_bb84:
    X[1] = (uint64_t)(X[22]);
    X[0] = (uint64_t)(X[24]);
    fn_c380();
    X[2] = *(uint8_t*)((X[19] + 1));
    goto loc_baec;
loc_bb98:
    SET_FLAGS_SUB32(((uint32_t)X[21]), 116, ((uint32_t)X[21]) - (116));
    if (COND_eq()) goto loc_bc24;
    SET_FLAGS_SUB32(((uint32_t)X[21]), 118, ((uint32_t)X[21]) - (118));
    if (COND_eq()) goto loc_bc3c;
    SET_FLAGS_SUB32(((uint32_t)X[21]), 114, ((uint32_t)X[21]) - (114));
    if (COND_ne()) goto loc_bbdc;
    X[2] = *(uint8_t*)((X[19] + 2));
    X[0] = (uint32_t)(13);
    X[19] = (uint64_t)(X[27]);
    *(uint8_t*)(X[20]) = (uint8_t)X[0];
    X[20] = (uint64_t)(X[25]);
    goto loc_baec;
loc_bbc8:
    *(uint8_t*)(X[20]) = (uint8_t)X[2];
    X[20] = (uint64_t)(X[25]);
    X[2] = *(uint8_t*)((X[19] + 2));
    X[19] = (uint64_t)(X[27]);
    goto loc_baec;
loc_bbdc:
    fn_plt___ctype_b_loc();
    X[0] = *(uint64_t*)(X[0]);
    X[1] = (X[21] & 0xffULL) << 1;
    X[2] = *(uint8_t*)((X[19] + 2));
    X[1] = *(uint16_t*)((X[0] + X[1]));
    if (((((uint32_t)X[1]) >> 11) & 1) != 0) goto loc_bcb0;
loc_bbf4:
    X[19] = (uint64_t)(X[27]);
loc_bbf8:
    *(uint8_t*)(X[20]) = (uint8_t)X[21];
    X[20] = (uint64_t)(X[25]);
    goto loc_baec;
loc_bc04:
    SET_FLAGS_SUB32(((uint32_t)X[21]), 102, ((uint32_t)X[21]) - (102));
    if (COND_ne()) goto loc_bbdc;
    X[2] = *(uint8_t*)((X[19] + 2));
    X[0] = (uint32_t)(12);
    X[19] = (uint64_t)(X[27]);
    *(uint8_t*)(X[20]) = (uint8_t)X[0];
    X[20] = (uint64_t)(X[25]);
    goto loc_baec;
loc_bc24:
    X[2] = *(uint8_t*)((X[19] + 2));
    X[0] = (uint32_t)(9);
    X[19] = (uint64_t)(X[27]);
    *(uint8_t*)(X[20]) = (uint8_t)X[0];
    X[20] = (uint64_t)(X[25]);
    goto loc_baec;
loc_bc3c:
    X[2] = *(uint8_t*)((X[19] + 2));
    X[0] = (uint32_t)(11);
    X[19] = (uint64_t)(X[27]);
    *(uint8_t*)(X[20]) = (uint8_t)X[0];
    X[20] = (uint64_t)(X[25]);
    goto loc_baec;
loc_bc54:
    X[2] = *(uint8_t*)((X[19] + 2));
    X[0] = (uint32_t)(8);
    X[19] = (uint64_t)(X[27]);
    *(uint8_t*)(X[20]) = (uint8_t)X[0];
    X[20] = (uint64_t)(X[25]);
    goto loc_baec;
loc_bc6c:
    X[2] = *(uint8_t*)((X[19] + 2));
    X[0] = (uint32_t)(10);
    X[19] = (uint64_t)(X[27]);
    *(uint8_t*)(X[20]) = (uint8_t)X[0];
    X[20] = (uint64_t)(X[25]);
    goto loc_baec;
loc_bc84:
    *(uint8_t*)(X[20]) = (uint8_t)X[2];
    X[20] = (uint64_t)(X[25]);
    X[0] = (uint64_t)(X[23]);
    X[27] = *(uint64_t*)((SP + 80));
    *(uint8_t*)(X[20]) = 0;
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 96;
    return;
loc_bcb0:
    X[1] = (X[2] & 0xffULL) << 1;
    X[21] = (uint32_t)(((uint32_t)X[21]) - 48);
    X[1] = *(uint16_t*)((X[0] + X[1]));
    if (((((uint32_t)X[1]) >> 11) & 1) == 0) goto loc_bbf4;
    X[21] = (uint32_t)(((uint32_t)X[2]) + (((uint32_t)X[21]) << 3));
    X[2] = *(uint8_t*)((X[19] + 3));
    X[21] = (uint32_t)(((uint32_t)X[21]) - 48);
    X[1] = (X[2] & 0xffULL) << 1;
    X[0] = *(uint16_t*)((X[0] + X[1]));
    if (((((uint32_t)X[0]) >> 11) & 1) == 0) goto loc_bcec;
    X[21] = (uint32_t)(((uint32_t)X[2]) + (((uint32_t)X[21]) << 3));
    X[19] = (uint64_t)(X[19] + 3);
    X[2] = *(uint8_t*)((X[19] + 1));
    X[21] = (uint32_t)(((uint32_t)X[21]) - 48);
    goto loc_bbf8;
loc_bcec:
    X[19] = (uint64_t)(X[19] + 2);
    goto loc_bbf8;
loc_bcf4:
    X[0] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[22]);
    X[0] = (uint64_t)(X[0] + 3464);
    *(uint64_t*)((SP + 80)) = X[27];
    fn_c6a0();
}

/* Function flags2str at 0xbd08 */
void fn_bd08(void) {
    SP += -64;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint64_t)(0x40000);
    X[1] = (uint64_t)(X[20] + 3696);
    X[19] = (uint64_t)(0x3f000);
    X[19] = (uint64_t)(X[19] + 1608);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[21] = (uint32_t)(((uint32_t)X[0]));
    X[0] = (uint64_t)(X[1] + 256);
    X[22] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(0x17000);
    X[19] = (uint64_t)(X[19] + 8);
    X[1] = (uint64_t)(X[1] + 3528);
    *(uint64_t*)((SP + 48)) = X[23];
    X[23] = (uint32_t)(124);
loc_bd48:
    X[2] = *(uint32_t*)(X[19]);
    SET_FLAGS_LOGIC32(((uint32_t)X[21]) & (((uint32_t)X[2])));
    if (COND_eq()) goto loc_bd6c;
    X[2] = (uint64_t)(X[0]);
    SET_FLAGS_SUB64(X[0], X[22], X[0] - (X[22]));
    if (COND_ls()) goto loc_bd68;
    *(uint8_t*)(X[2]) = (uint8_t)X[23];
    X[2] += 1;
    X[0] = (uint64_t)(X[2]);
loc_bd68:
    fn_plt_stpcpy();
loc_bd6c:
    X[1] = *(uint64_t*)((X[19] + 8));
    X[19] = (uint64_t)(X[19] + 16);
    if (X[1] != 0) goto loc_bd48;
    X[0] = (uint64_t)(X[20] + 3696);
    X[23] = *(uint64_t*)((SP + 48));
    X[0] = (uint64_t)(X[0] + 256);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    return;
    /* nop */
    /* nop */
    /* nop */
}

/* Function nextfile at 0xbda0 */
void fn_bda0(void) {
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    X[19] = (uint64_t)(0x40000);
    X[0] = *(uint64_t*)((X[19] + 4056));
    if (X[0] == 0) goto loc_bdd0;
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3728));
    X[1] = *(uint64_t*)(X[1]);
    SET_FLAGS_SUB64(X[0], X[1], X[0] - (X[1]));
    if (COND_eq()) goto loc_bdd0;
    fn_plt_fclose();
loc_bdd0:
    X[1] = (uint64_t)(0x40000);
    *(uint64_t*)((X[19] + 4056)) = 0ULL;
    X[19] = *(uint64_t*)((SP + 16));
    X[0] = *(uint32_t*)((X[1] + 1464));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    X[0] = (uint32_t)(((uint32_t)X[0]) + 1);
    *(uint32_t*)((X[1] + 1464)) = (uint32_t)X[0];
    return;
}

/* Function getargv at 0xbdf0 */
void fn_bdf0(void) {
    SP += -112;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[1] = (uint64_t)(50);
    X[2] = (uint64_t)(0x17000);
    X[29] = (uint64_t)(SP);
    X[2] = (uint64_t)(X[2] + 3776);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[21] = (uint64_t)(SP + 56);
    X[22] = (uint64_t)(0x3f000);
    X[22] = *(uint64_t*)((X[22] + 4056));
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint32_t)(((uint32_t)X[0]));
    X[3] = (uint32_t)(((uint32_t)X[20]));
    X[0] = (uint64_t)(X[21]);
    fn_plt_snprintf();
    X[1] = *(uint64_t*)(X[22]);
    X[0] = (uint64_t)(X[21]);
    fn_a604();
    X[19] = (uint64_t)(X[0]);
    if (X[0] == 0) goto loc_be70;
    X[3] = *(uint64_t*)(X[22]);
    D[0] = (double)0;
    X[1] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[1] + 4088);
    X[2] = (uint32_t)(2);
    X[0] = (uint64_t)(X[21]);
    fn_a684();
    fn_b8e0();
    X[19] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3712));
    X[0] = *(uint32_t*)(X[1]);
    if (((uint32_t)X[0]) != 0) goto loc_be84;
loc_be70:
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[0] = (uint64_t)(X[19]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 112;
    return;
loc_be84:
    X[1] = (uint32_t)(((uint32_t)X[20]));
    X[2] = (uint64_t)(X[19]);
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 3616);
    fn_plt_printf();
    X[0] = (uint64_t)(X[19]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 112;
    return;
}

/* Function cleanfld at 0xbeac */
void fn_beac(void) {
    SET_FLAGS_SUB32(((uint32_t)X[0]), ((uint32_t)X[1]), ((uint32_t)X[0]) - (((uint32_t)X[1])));
    if (COND_gt()) goto loc_bf50;
    SP += -64;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[2] = (int64_t)(int32_t)X[0];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[21] = (uint32_t)(((uint32_t)X[1]) - ((uint32_t)X[0]));
    X[1] = (uint64_t)(X[2] + 1);
    X[21] = (uint64_t)(X[21] + X[1]);
    X[22] = (uint64_t)(0x40000);
    X[22] = (uint64_t)(X[22] + 4056);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[21] = (uint64_t)(X[21] << 3);
    X[19] = ((int64_t)(int32_t)(X[0] << (32 - 32)) >> (32 - 32)) << 3;
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    X[24] = (uint64_t)(X[22] + 16);
    X[23] = (uint32_t)(70);
    goto loc_bf08;
loc_bef4:
    X[19] = (uint64_t)(X[19] + 8);
    *(uint64_t*)((X[20] + 16)) = X[24];
    *(uint32_t*)((X[20] + 32)) = (uint32_t)X[23];
    SET_FLAGS_SUB64(X[21], X[19], X[21] - (X[19]));
    if (COND_eq()) goto loc_bf3c;
loc_bf08:
    X[0] = *(uint64_t*)((X[22] + 8));
    X[20] = *(uint64_t*)((X[0] + X[19]));
    X[0] = *(uint32_t*)((X[20] + 32));
    X[0] = (uint32_t)(((uint32_t)X[0]) & 6);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 2, ((uint32_t)X[0]) - (2));
    if (COND_ne()) goto loc_bef4;
    X[0] = *(uint64_t*)((X[20] + 16));
    X[19] = (uint64_t)(X[19] + 8);
    fn_plt_free();
    *(uint64_t*)((X[20] + 16)) = X[24];
    *(uint32_t*)((X[20] + 32)) = (uint32_t)X[23];
    SET_FLAGS_SUB64(X[21], X[19], X[21] - (X[19]));
    if (COND_ne()) goto loc_bf08;
loc_bf3c:
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    return;
loc_bf50:
    return;
    /* nop */
    /* nop */
    /* nop */
}

/* Function bcheck2 at 0xbf60 */
void fn_bf60(void) {
    X[3] = (uint32_t)(((uint32_t)X[2]));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_eq()) goto loc_bf9c;
    if (COND_gt()) goto loc_bf80;
    SET_FLAGS_ADD32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) + (1));
    if (COND_eq()) goto loc_bfd0;
    if (COND_lt()) goto loc_bfb4;
    return;
loc_bf80:
    X[4] = (uint64_t)(0x3f000);
    X[4] = *(uint64_t*)((X[4] + 3600));
    X[2] = (uint32_t)(((uint32_t)X[0]));
    X[1] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[1] + 3664);
    X[0] = *(uint64_t*)(X[4]);
    fn_plt_fprintf(); return;
loc_bf9c:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3600));
    X[1] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[1] + 3648);
    X[0] = *(uint64_t*)(X[0]);
    fn_plt_fprintf(); return;
loc_bfb4:
    X[4] = (uint64_t)(0x3f000);
    X[4] = *(uint64_t*)((X[4] + 3600));
    X[2] = (uint32_t)(-((uint32_t)X[0]));
    X[1] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[1] + 3704);
    X[0] = *(uint64_t*)(X[4]);
    fn_plt_fprintf(); return;
loc_bfd0:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3600));
    X[1] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[1] + 3688);
    X[0] = *(uint64_t*)(X[0]);
    fn_plt_fprintf(); return;
}

/* Function bclass at 0xbfe8 */
void fn_bfe8(void) {
    SET_FLAGS_SUB32(((uint32_t)X[0]), 93, ((uint32_t)X[0]) - (93));
    if (COND_eq()) goto loc_c094;
    if (COND_gt()) goto loc_c024;
    SET_FLAGS_SUB32(((uint32_t)X[0]), 41, ((uint32_t)X[0]) - (41));
    if (COND_eq()) goto loc_c07c;
    SET_FLAGS_SUB32(((uint32_t)X[0]), 91, ((uint32_t)X[0]) - (91));
    if (COND_eq()) goto loc_c064;
    SET_FLAGS_SUB32(((uint32_t)X[0]), 40, ((uint32_t)X[0]) - (40));
    if (COND_ne()) goto loc_c020;
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3688));
    X[0] = *(uint32_t*)(X[1]);
    X[0] = (uint32_t)(((uint32_t)X[0]) + 1);
    *(uint32_t*)(X[1]) = (uint32_t)X[0];
loc_c020:
    return;
loc_c024:
    SET_FLAGS_SUB32(((uint32_t)X[0]), 123, ((uint32_t)X[0]) - (123));
    if (COND_eq()) goto loc_c04c;
    SET_FLAGS_SUB32(((uint32_t)X[0]), 125, ((uint32_t)X[0]) - (125));
    if (COND_ne()) goto loc_c020;
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 4000));
    X[0] = *(uint32_t*)(X[1]);
    X[0] = (uint32_t)(((uint32_t)X[0]) - 1);
    *(uint32_t*)(X[1]) = (uint32_t)X[0];
    return;
loc_c04c:
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 4000));
    X[0] = *(uint32_t*)(X[1]);
    X[0] = (uint32_t)(((uint32_t)X[0]) + 1);
    *(uint32_t*)(X[1]) = (uint32_t)X[0];
    return;
loc_c064:
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3824));
    X[0] = *(uint32_t*)(X[1]);
    X[0] = (uint32_t)(((uint32_t)X[0]) + 1);
    *(uint32_t*)(X[1]) = (uint32_t)X[0];
    return;
loc_c07c:
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3688));
    X[0] = *(uint32_t*)(X[1]);
    X[0] = (uint32_t)(((uint32_t)X[0]) - 1);
    *(uint32_t*)(X[1]) = (uint32_t)X[0];
    return;
loc_c094:
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3824));
    X[0] = *(uint32_t*)(X[1]);
    X[0] = (uint32_t)(((uint32_t)X[0]) - 1);
    *(uint32_t*)(X[1]) = (uint32_t)X[0];
    return;
}

/* Function bracecheck at 0xc0ac */
void fn_c0ac(void) {
    X[0] = (uint64_t)(0x40000);
    X[0] = (uint64_t)(X[0] + 4056);
    X[1] = *(uint32_t*)((X[0] + 20));
    X[2] = (uint32_t)(((uint32_t)X[1]) + 1);
    *(uint32_t*)((X[0] + 20)) = (uint32_t)X[2];
    if (((uint32_t)X[1]) != 0) goto loc_c130;
    SP += -16;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    goto loc_c0d4;
loc_c0d0:
    fn_bfe8();
loc_c0d4:
    fn_150f0();
    X[1] = (uint32_t)(((uint32_t)X[0]) + 1);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 1, ((uint32_t)X[1]) - (1));
    if (COND_hi()) goto loc_c0d0;
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 4000));
    X[2] = (uint32_t)(125);
    X[1] = (uint32_t)(123);
    X[0] = *(uint32_t*)(X[0]);
    fn_bf60();
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3824));
    X[2] = (uint32_t)(93);
    X[1] = (uint32_t)(91);
    X[0] = *(uint32_t*)(X[0]);
    fn_bf60();
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3688));
    X[2] = (uint32_t)(41);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 16;
    X[1] = (uint32_t)(40);
    X[0] = *(uint32_t*)(X[0]);
    fn_bf60(); return;
loc_c130:
    return;
    /* nop */
    /* nop */
    /* nop */
}

/* Function eprint at 0xc140 */
void fn_c140(void) {
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3640));
    X[0] = *(uint32_t*)(X[0]);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_ne()) goto loc_c324;
    X[0] = (uint64_t)(0x40000);
    X[0] = (uint64_t)(X[0] + 4056);
    X[1] = *(uint32_t*)((X[0] + 24));
    X[2] = (uint32_t)(((uint32_t)X[1]) + 1);
    *(uint32_t*)((X[0] + 24)) = (uint32_t)X[2];
    SET_FLAGS_SUB32(((uint32_t)X[1]), 0, ((uint32_t)X[1]) - (0));
    if (COND_gt()) goto loc_c324;
    SP += -64;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[21] = (uint64_t)(0x3f000);
    X[21] = *(uint64_t*)((X[21] + 3760));
    X[22] = (uint64_t)(0x3f000);
    X[22] = *(uint64_t*)((X[22] + 3576));
    X[1] = *(uint64_t*)(X[21]);
    SET_FLAGS_SUB64(X[1], X[22], X[1] - (X[22]));
    if (COND_eq()) goto loc_c318;
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint64_t)(X[1] - 1);
    *(uint64_t*)((SP + 48)) = X[23];
    X[0] = *(uint8_t*)((X[1] + -1));
    SET_FLAGS_SUB64(X[19], X[22], X[19] - (X[22]));
    if (COND_ls()) goto loc_c1e8;
    SET_FLAGS_SUB32(((uint32_t)X[0]), 10, ((uint32_t)X[0]) - (10));
    if (COND_ne()) goto loc_c1c0;
    goto loc_c358;
loc_c1bc:
    X[19] = (uint64_t)(X[1]);
loc_c1c0:
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    X[1] = (uint64_t)(X[19] - 1);
    if (COND_ne()) SET_FLAGS_SUB32(((uint32_t)X[0]), 10, ((uint32_t)X[0]) - (10));
    else { flag_N = (4 >> 3)&1; flag_Z = (4 >> 2)&1; flag_C = (4 >> 1)&1; flag_V = 4&1; }
    if (COND_eq()) goto loc_c1e8;
    X[0] = *(uint8_t*)((X[19] + -1));
    SET_FLAGS_SUB64(X[1], X[22], X[1] - (X[22]));
    if (COND_ne()) goto loc_c1bc;
    X[19] = (uint64_t)(X[22]);
    goto loc_c1e8;
loc_c1e4:
    X[19] += 1;
    X[0] = *(uint8_t*)(X[19]);
loc_c1e8:
    SET_FLAGS_SUB32(((uint32_t)X[0]), 10, ((uint32_t)X[0]) - (10));
    if (COND_eq()) goto loc_c1e4;
    X[23] = (uint64_t)(0x3f000);
    X[23] = *(uint64_t*)((X[23] + 3600));
    X[0] = (uint64_t)(0x17000);
    X[2] = (uint64_t)(13);
    X[0] = (uint64_t)(X[0] + 3720);
    X[1] = (uint64_t)(1);
    X[3] = *(uint64_t*)(X[23]);
    fn_plt_fwrite();
    X[20] = *(uint64_t*)(X[21]);
    X[20] = (uint64_t)(X[20] - 1);
    SET_FLAGS_SUB64(X[20], X[19], X[20] - (X[19]));
    if (COND_cc()) goto loc_c36c;
    X[1] = (uint64_t)(X[19] - 1);
    goto loc_c23c;
loc_c228:
    SET_FLAGS_SUB32(((uint32_t)X[0]), 8, ((uint32_t)X[0]) - (8));
    if (COND_hi()) goto loc_c250;
loc_c230:
    X[20] = (uint64_t)(X[20] - 1);
    SET_FLAGS_SUB64(X[20], X[1], X[20] - (X[1]));
    if (COND_eq()) goto loc_c250;
loc_c23c:
    X[0] = *(uint8_t*)(X[20]);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 10, ((uint32_t)X[0]) - (10));
    if (COND_ls()) goto loc_c228;
    SET_FLAGS_SUB32(((uint32_t)X[0]), 32, ((uint32_t)X[0]) - (32));
    if (COND_ne()) goto loc_c230;
loc_c250:
    SET_FLAGS_SUB64(X[19], X[20], X[19] - (X[20]));
    if (COND_cc()) goto loc_c268;
    goto loc_c36c;
loc_c25c:
    X[19] = (uint64_t)(X[19] + 1);
    SET_FLAGS_SUB64(X[19], X[20], X[19] - (X[20]));
    if (COND_eq()) goto loc_c284;
loc_c268:
    X[0] = *(uint8_t*)(X[19]);
    if (((uint32_t)X[0]) == 0) goto loc_c25c;
    X[1] = *(uint64_t*)(X[23]);
    X[19] = (uint64_t)(X[19] + 1);
    fn_plt_putc();
    SET_FLAGS_SUB64(X[19], X[20], X[19] - (X[20]));
    if (COND_ne()) goto loc_c268;
loc_c284:
    X[3] = *(uint64_t*)(X[23]);
    X[0] = (uint64_t)(0x17000);
    X[2] = (uint64_t)(5);
    X[0] = (uint64_t)(X[0] + 3736);
    X[1] = (uint64_t)(1);
    fn_plt_fwrite();
    X[0] = *(uint64_t*)(X[21]);
    SET_FLAGS_SUB64(X[0], X[20], X[0] - (X[20]));
    if (COND_hi()) goto loc_c2bc;
    goto loc_c2dc;
loc_c2ac:
    X[0] = *(uint64_t*)(X[21]);
    X[20] = (uint64_t)(X[20] + 1);
    SET_FLAGS_SUB64(X[0], X[20], X[0] - (X[20]));
    if (COND_ls()) goto loc_c2dc;
loc_c2bc:
    X[0] = *(uint8_t*)(X[20]);
    if (((uint32_t)X[0]) == 0) goto loc_c2ac;
    X[1] = *(uint64_t*)(X[23]);
    X[20] = (uint64_t)(X[20] + 1);
    fn_plt_putc();
    X[0] = *(uint64_t*)(X[21]);
    SET_FLAGS_SUB64(X[0], X[20], X[0] - (X[20]));
    if (COND_hi()) goto loc_c2bc;
loc_c2dc:
    X[3] = *(uint64_t*)(X[23]);
    X[0] = (uint64_t)(0x17000);
    X[2] = (uint64_t)(5);
    X[0] = (uint64_t)(X[0] + 3744);
    X[1] = (uint64_t)(1);
    fn_plt_fwrite();
    X[0] = *(uint64_t*)(X[21]);
    X[0] = *(uint8_t*)(X[0]);
    if (((uint32_t)X[0]) != 0) goto loc_c33c;
loc_c300:
    X[1] = *(uint64_t*)(X[23]);
    X[0] = (uint32_t)(10);
    fn_plt_putc();
    X[23] = *(uint64_t*)((SP + 48));
    *(uint64_t*)(X[21]) = X[22];
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
loc_c318:
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    return;
loc_c324:
    return;
loc_c328:
    SET_FLAGS_SUB32(((uint32_t)X[2]), 1, ((uint32_t)X[2]) - (1));
    if (COND_ls()) goto loc_c300;
    fn_plt_putc();
    X[0] = (uint32_t)(((uint32_t)X[19]));
    fn_bfe8();
loc_c33c:
    fn_150f0();
    X[19] = (uint32_t)(((uint32_t)X[0]));
    X[1] = *(uint64_t*)(X[23]);
    X[2] = (uint32_t)(((uint32_t)X[0]) + 1);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 10, ((uint32_t)X[0]) - (10));
    if (COND_ne()) goto loc_c328;
    goto loc_c300;
loc_c358:
    X[19] = (uint64_t)(X[1] - 2);
    X[0] = *(uint8_t*)((X[1] + -2));
    SET_FLAGS_SUB64(X[19], X[22], X[19] - (X[22]));
    if (COND_hi()) goto loc_c1c0;
    goto loc_c1e8;
loc_c36c:
    X[20] = (uint64_t)(X[19]);
    goto loc_c284;
    /* nop */
    /* nop */
    /* nop */
}

/* Function SYNTAX at 0xc380 */
void fn_c380(void) {
    SP += -304;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint64_t)(0x40000);
    X[8] = (uint64_t)(X[20] + 4056);
    X[19] = (uint64_t)(X[0]);
    X[0] = *(uint32_t*)((X[8] + 28));
    X[9] = (uint32_t)(((uint32_t)X[0]) + 1);
    *(uint32_t*)((X[8] + 28)) = (uint32_t)X[9];
    *(uint64_t*)((SP + 248)) = X[1];
    *(uint64_t*)(((SP + 248)) + 8) = X[2];
    *(uint64_t*)((SP + 264)) = X[3];
    *(uint64_t*)(((SP + 264)) + 8) = X[4];
    *(uint64_t*)((SP + 280)) = X[5];
    *(uint64_t*)(((SP + 280)) + 8) = X[6];
    *(uint64_t*)((SP + 296)) = X[7];
    SET_FLAGS_SUB32(((uint32_t)X[0]), 2, ((uint32_t)X[0]) - (2));
    if (COND_le()) goto loc_c3d8;
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 304;
    return;
loc_c3d8:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3744));
    X[1] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[1] + 3752);
    X[2] = *(uint64_t*)(X[0]);
    *(uint64_t*)((SP + 32)) = X[21];
    X[21] = (uint64_t)(0x3f000);
    X[21] = *(uint64_t*)((X[21] + 3600));
    X[0] = *(uint64_t*)(X[21]);
    fn_plt_fprintf();
    X[4] = (uint64_t)(SP + 240);
    X[3] = (uint32_t)(4294967240);
    X[1] = (uint64_t)(SP + 304);
    X[0] = (uint32_t)(4294967168);
    *(uint64_t*)((SP + 80)) = X[1];
    *(uint64_t*)(((SP + 80)) + 8) = X[1];
    X[2] = (uint64_t)(SP + 48);
    X[1] = (uint64_t)(X[19]);
    *(uint64_t*)((SP + 96)) = X[4];
    *(uint32_t*)((SP + 104)) = (uint32_t)X[3];
    *(uint32_t*)(((SP + 104)) + 4) = (uint32_t)X[0];
    X[0] = *(uint64_t*)(X[21]);
    fn_plt_vfprintf();
    X[1] = (uint64_t)(0x17000);
    X[2] = (uint64_t)(0x3f000);
    X[2] = *(uint64_t*)((X[2] + 3816));
    X[1] = (uint64_t)(X[1] + 3760);
    X[0] = *(uint64_t*)(X[21]);
    X[2] = *(uint32_t*)(X[2]);
    fn_plt_fprintf();
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3560));
    X[2] = *(uint64_t*)(X[0]);
    if (X[2] == 0) goto loc_c474;
    X[0] = *(uint64_t*)(X[21]);
    X[1] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[1] + 3784);
    fn_plt_fprintf();
loc_c474:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3640));
    X[0] = *(uint32_t*)(X[0]);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_eq()) goto loc_c4b4;
loc_c488:
    X[1] = *(uint64_t*)(X[21]);
    X[20] = (uint64_t)(X[20] + 4056);
    X[0] = (uint32_t)(10);
    fn_plt_fputc();
    X[0] = (uint32_t)(2);
    *(uint32_t*)((X[20] + 32)) = (uint32_t)X[0];
    fn_c140();
    X[21] = *(uint64_t*)((SP + 32));
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 304;
    return;
loc_c4b4:
    fn_9870();
    if (X[0] == 0) goto loc_c488;
    X[19] = *(uint64_t*)(X[21]);
    fn_9870();
    X[1] = (uint64_t)(0x17000);
    X[2] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(X[1] + 3800);
    X[0] = (uint64_t)(X[19]);
    fn_plt_fprintf();
    goto loc_c488;
    /* nop */
}

/* Function yyerror at 0xc4e0 */
void fn_c4e0(void) {
    X[1] = (uint64_t)(X[0]);
    X[2] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[2] + 1032);
    fn_c380(); return;
}

/* Function error.part.0 at 0xc4f0 */
void fn_c4f0(void) {
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3512));
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[0] = *(uint64_t*)(X[0]);
    if (X[0] == 0) goto loc_c518;
    memcpy(&D[31], (void*)(X[0]), 8);
    SET_FLAGS_FCMP(D[31], 0.0);
    if (COND_gt()) goto loc_c570;
loc_c518:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3888));
    X[19] = (uint64_t)(0x3f000);
    X[19] = *(uint64_t*)((X[19] + 3600));
    X[2] = *(uint64_t*)(X[0]);
    if (X[2] == 0) goto loc_c5dc;
loc_c530:
    X[0] = *(uint64_t*)(X[19]);
    X[1] = (uint64_t)(0x17000);
    X[2] = *(uint32_t*)((X[2] + 16));
    X[1] = (uint64_t)(X[1] + 3856);
    fn_plt_fprintf();
loc_c544:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3640));
    X[0] = *(uint32_t*)(X[0]);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_eq()) goto loc_c610;
loc_c558:
    X[1] = *(uint64_t*)(X[19]);
    X[0] = (uint32_t)(10);
    fn_plt_fputc();
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    fn_c140(); return;
loc_c570:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3896));
    X[1] = (uint64_t)(0x17000);
    X[19] = (uint64_t)(0x3f000);
    X[19] = *(uint64_t*)((X[19] + 3600));
    X[1] = (uint64_t)(X[1] + 3816);
    X[2] = *(uint64_t*)(X[0]);
    X[0] = *(uint64_t*)(X[19]);
    memcpy(&D[30], (void*)(X[2]), 8);
    X[2] = (uint32_t)(int32_t)D[30];
    fn_plt_fprintf();
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 4008));
    X[0] = *(uint64_t*)(X[0]);
    X[2] = *(uint64_t*)(X[0]);
    X[0] = *(uint8_t*)(X[2]);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 45, ((uint32_t)X[0]) - (45));
    if (COND_ne()) goto loc_c64c;
    X[0] = *(uint8_t*)((X[2] + 1));
    if (((uint32_t)X[0]) != 0) goto loc_c64c;
loc_c5c0:
    X[1] = *(uint64_t*)(X[19]);
    X[0] = (uint32_t)(10);
    fn_plt_fputc();
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3888));
    X[2] = *(uint64_t*)(X[0]);
    if (X[2] != 0) goto loc_c530;
loc_c5dc:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3816));
    X[2] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[2]) == 0) goto loc_c544;
    X[0] = *(uint64_t*)(X[19]);
    X[1] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[1] + 3856);
    fn_plt_fprintf();
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3640));
    X[0] = *(uint32_t*)(X[0]);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_ne()) goto loc_c558;
loc_c610:
    fn_9870();
    if (X[0] == 0) goto loc_c558;
    X[20] = *(uint64_t*)(X[19]);
    fn_9870();
    X[1] = (uint64_t)(0x17000);
    X[2] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(X[1] + 3800);
    X[0] = (uint64_t)(X[20]);
    fn_plt_fprintf();
    X[1] = *(uint64_t*)(X[19]);
    X[0] = (uint32_t)(10);
    fn_plt_fputc();
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    fn_c140(); return;
loc_c64c:
    X[0] = *(uint64_t*)(X[19]);
    X[1] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[1] + 3840);
    fn_plt_fprintf();
    goto loc_c5c0;
}

/* Function error at 0xc660 */
void fn_c660(void) {
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3600));
    SP += -16;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[0] = (uint32_t)(10);
    X[29] = (uint64_t)(SP);
    X[1] = *(uint64_t*)(X[1]);
    fn_plt_fputc();
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3640));
    X[0] = *(uint32_t*)(X[0]);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 2, ((uint32_t)X[0]) - (2));
    if (COND_eq()) goto loc_c698;
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 16;
    fn_c4f0(); return;
loc_c698:
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 16;
    return;
}

/* Function FATAL at 0xc6a0 */
void fn_c6a0(void) {
    X[8] = (uint64_t)(0x3f000);
    X[8] = *(uint64_t*)((X[8] + 3680));
    SP += -288;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint64_t)(X[0]);
    X[0] = *(uint64_t*)(X[8]);
    *(uint64_t*)((SP + 232)) = X[1];
    *(uint64_t*)(((SP + 232)) + 8) = X[2];
    *(uint64_t*)((SP + 248)) = X[3];
    *(uint64_t*)(((SP + 248)) + 8) = X[4];
    *(uint64_t*)((SP + 264)) = X[5];
    *(uint64_t*)(((SP + 264)) + 8) = X[6];
    *(uint64_t*)((SP + 280)) = X[7];
    fn_plt_fflush();
    X[19] = (uint64_t)(0x3f000);
    X[19] = *(uint64_t*)((X[19] + 3600));
    X[1] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3744));
    X[1] = (uint64_t)(X[1] + 3752);
    X[2] = *(uint64_t*)(X[0]);
    X[0] = *(uint64_t*)(X[19]);
    fn_plt_fprintf();
    X[4] = (uint64_t)(SP + 224);
    X[3] = (uint32_t)(4294967240);
    X[1] = (uint64_t)(SP + 288);
    X[0] = (uint32_t)(4294967168);
    *(uint64_t*)((SP + 64)) = X[1];
    *(uint64_t*)(((SP + 64)) + 8) = X[1];
    X[2] = (uint64_t)(SP + 32);
    X[1] = (uint64_t)(X[20]);
    *(uint64_t*)((SP + 80)) = X[4];
    *(uint32_t*)((SP + 88)) = (uint32_t)X[3];
    *(uint32_t*)(((SP + 88)) + 4) = (uint32_t)X[0];
    X[0] = *(uint64_t*)(X[19]);
    fn_plt_vfprintf();
    fn_c660();
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[0] = *(uint32_t*)(X[0]);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_gt()) goto loc_c75c;
    X[0] = (uint32_t)(2);
    fn_plt_exit();
loc_c75c:
    fn_plt_abort();
}

/* Function makefields at 0xc760 */
void fn_c760(void) {
    SET_FLAGS_SUB32(((uint32_t)X[0]), ((uint32_t)X[1]), ((uint32_t)X[0]) - (((uint32_t)X[1])));
    if (COND_gt()) goto loc_c828;
    SP += -144;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint32_t)(((uint32_t)X[0]));
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[21] = (uint64_t)(0x3f000);
    X[22] = ((int64_t)(int32_t)(X[0] << (32 - 32)) >> (32 - 32)) << 3;
    X[21] = (uint64_t)(X[21] + 1784);
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    X[23] = (uint64_t)(0x40000);
    X[24] = (uint32_t)(((uint32_t)X[1]));
    X[23] = (uint64_t)(X[23] + 4056);
    *(uint64_t*)((SP + 64)) = X[25];
    X[25] = (uint64_t)(0x17000);
    X[25] = (uint64_t)(X[25] + 3776);
loc_c7a4:
    X[19] = *(uint64_t*)((X[23] + 8));
    X[0] = (uint64_t)(56);
    fn_plt_malloc();
    X[4] = (uint64_t)(X[0]);
    *(uint64_t*)((X[19] + X[22])) = X[0];
    if (X[0] == 0) goto loc_c82c;
    X[19] = (uint64_t)(SP + 88);
    X[5] = *(uint64_t*)((X[21] + 48));
    *(uint64_t*)((X[4] + 48)) = X[5];
    X[3] = (uint32_t)(((uint32_t)X[20]));
    X[0] = (uint64_t)(X[19]);
    X[2] = (uint64_t)(X[25]);
    X[1] = (uint64_t)(50);
    X[20] = (uint32_t)(((uint32_t)X[20]) + 1);
    fn_plt_snprintf();
    X[0] = (uint64_t)(X[19]);
    X[1] = *(uint64_t*)((X[23] + 8));
    X[19] = *(uint64_t*)((X[1] + X[22]));
    fn_b900();
    X[22] = (uint64_t)(X[22] + 8);
    *(uint64_t*)((X[19] + 8)) = X[0];
    SET_FLAGS_SUB32(((uint32_t)X[24]), ((uint32_t)X[20]), ((uint32_t)X[24]) - (((uint32_t)X[20])));
    if (COND_ge()) goto loc_c7a4;
    X[25] = *(uint64_t*)((SP + 64));
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 144;
    return;
loc_c828:
    return;
loc_c82c:
    X[0] = (uint64_t)(0x17000);
    X[1] = (uint32_t)(((uint32_t)X[20]));
    X[0] = (uint64_t)(X[0] + 3880);
    fn_c6a0();
    /* nop */
}

/* Function recinit at 0xc840 */
void fn_c840(void) {
    SP += -48;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[0] = (uint32_t)(((uint32_t)X[0]));
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint64_t)(0x40000);
    X[19] = (uint64_t)(X[19] + 4056);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[21] = (uint64_t)(X[0]);
    fn_plt_malloc();
    *(uint64_t*)((X[19] + 40)) = X[0];
    if (X[0] == 0) goto loc_c914;
    X[20] = (uint64_t)(X[0]);
    X[0] = (uint32_t)(((uint32_t)X[21]) + 1);
    fn_plt_malloc();
    *(uint64_t*)((X[19] + 48)) = X[0];
    if (X[0] == 0) goto loc_c914;
    X[22] = (uint64_t)(0x40000);
    X[22] = (uint64_t)(X[22] + 1464);
    X[1] = (uint64_t)(8);
    X[0] = *(uint32_t*)((X[22] + 4));
    X[0] = (uint32_t)(((uint32_t)X[0]) + 2);
    X[0] = (int64_t)(int32_t)X[0];
    fn_plt_calloc();
    *(uint64_t*)((X[19] + 8)) = X[0];
    X[21] = (uint64_t)(X[0]);
    if (X[0] == 0) goto loc_c914;
    X[0] = (uint64_t)(56);
    fn_plt_malloc();
    *(uint64_t*)(X[21]) = X[0];
    X[19] = (uint64_t)(X[0]);
    if (X[0] == 0) goto loc_c914;
    X[1] = (uint64_t)(0x3f000);
    X[1] = (uint64_t)(X[1] + 1784);
    X[1] = (uint64_t)(X[1] + 56);
    *(uint8_t*)(X[20]) = 0;
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 2648);
    X[1] = *(uint64_t*)((X[1] + 48));
    *(uint64_t*)((X[19] + 48)) = X[1];
    *(uint64_t*)((X[19] + 16)) = X[20];
    fn_b900();
    X[2] = (uint64_t)(X[0]);
    *(uint64_t*)((X[19] + 8)) = X[2];
    X[1] = *(uint32_t*)((X[22] + 4));
    X[0] = (uint32_t)(1);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    fn_c760(); return;
loc_c914:
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 3912);
    fn_c6a0();
}

/* Function savefs at 0xc920 */
void fn_c920(void) {
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 4016));
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint64_t)(0x40000);
    X[20] = (uint64_t)(X[20] + 4056);
    X[0] = *(uint64_t*)(X[0]);
    fn_b8e0();
    fn_plt_strlen();
    X[1] = (uint64_t)(X[0]);
    X[0] = *(uint64_t*)((X[20] + 56));
    X[2] = *(uint64_t*)(((X[20] + 56)) + 8);
    SET_FLAGS_SUB64(X[2], X[1], X[2] - (X[1]));
    if (COND_hi()) goto loc_c990;
    X[19] = (uint64_t)(X[1] + 1);
    *(uint64_t*)((X[20] + 64)) = X[19];
    X[1] = (uint64_t)(X[19]);
    fn_plt_realloc();
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3768));
    *(uint64_t*)((X[20] + 56)) = X[0];
    X[1] = *(uint64_t*)(X[1]);
    X[1] = *(uint64_t*)(X[1]);
    if (X[0] == 0) goto loc_c9ac;
    X[2] = (uint64_t)(X[19]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    fn_plt_memcpy(); return;
loc_c990:
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3768));
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[1] = *(uint64_t*)(X[1]);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    X[1] = *(uint64_t*)(X[1]);
    fn_plt_strcpy(); return;
loc_c9ac:
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 3944);
    fn_c6a0();
    /* nop */
    /* nop */
}

/* Function readcsvrec at 0xc9c0 */
void fn_c9c0(void) {
    SP += -144;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint64_t)(X[2]);
    X[19] = (uint32_t)(0);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[21] = (uint64_t)(0x17000);
    X[22] = (uint64_t)(SP + 124);
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    X[21] = (uint64_t)(X[21] + 3984);
    X[23] = (uint64_t)(SP + 128);
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    X[24] = (uint64_t)(SP + 136);
    *(uint64_t*)((SP + 80)) = X[27];
    *(uint64_t*)(((SP + 80)) + 8) = X[28];
    X[27] = (uint64_t)(X[1]);
    X[28] = (uint64_t)(0x40000);
    X[1] = *(uint32_t*)(X[1]);
    X[25] = (uint64_t)(X[28] + 1464);
    *(uint64_t*)((SP + 104)) = X[0];
    X[0] = *(uint64_t*)(X[0]);
    *(uint32_t*)((SP + 124)) = (uint32_t)X[1];
    *(uint64_t*)((SP + 128)) = X[0];
    *(uint64_t*)(((SP + 128)) + 8) = X[0];
    X[0] = (uint64_t)(X[20]);
    fn_plt_getc();
    X[26] = (uint32_t)(((uint32_t)X[0]));
    X[0] = *(uint64_t*)((SP + 128));
    X[2] = *(uint64_t*)(((SP + 128)) + 8);
    SET_FLAGS_ADD32(((uint32_t)X[26]), 1, ((uint32_t)X[26]) + (1));
    if (COND_eq()) goto loc_ca78;
loc_ca30:
    SET_FLAGS_SUB32(((uint32_t)X[26]), 10, ((uint32_t)X[26]) - (10));
    if (COND_eq()) goto loc_caf0;
loc_ca38:
    X[3] = (int64_t)*(int32_t*)((SP + 124));
    X[4] = (uint64_t)(X[0] - X[2]);
    X[1] = (uint64_t)(X[0] + 1);
    SET_FLAGS_SUB64(X[4], X[3], X[4] - (X[3]));
    if (COND_ge()) goto loc_cb28;
loc_ca4c:
    SET_FLAGS_SUB32(((uint32_t)X[26]), 34, ((uint32_t)X[26]) - (34));
    *(uint64_t*)((SP + 128)) = X[1];
    X[1] = (uint32_t)(COND_eq() ? 1 : 0);
    *(uint8_t*)(X[0]) = (uint8_t)X[26];
    X[19] = (uint32_t)(((uint32_t)X[19]) ^ ((uint32_t)X[1]));
    X[0] = (uint64_t)(X[20]);
    fn_plt_getc();
    X[26] = (uint32_t)(((uint32_t)X[0]));
    X[0] = *(uint64_t*)((SP + 128));
    X[2] = *(uint64_t*)(((SP + 128)) + 8);
    SET_FLAGS_ADD32(((uint32_t)X[26]), 1, ((uint32_t)X[26]) + (1));
    if (COND_ne()) goto loc_ca30;
loc_ca78:
    X[0] = (uint64_t)(X[0] + 1);
loc_ca7c:
    X[28] = (uint64_t)(X[28] + 1464);
    X[2] = (uint32_t)(((uint32_t)X[0]) - ((uint32_t)X[2]));
    X[5] = (uint64_t)(0x17000);
    X[4] = (uint64_t)(X[23]);
    X[1] = (uint64_t)(X[22]);
    X[0] = (uint64_t)(X[24]);
    X[3] = *(uint32_t*)((X[28] + 8));
    X[5] = (uint64_t)(X[5] + 4040);
    fn_ee30();
    if (((uint32_t)X[0]) == 0) goto loc_cba4;
    X[1] = *(uint64_t*)((SP + 128));
    X[2] = *(uint64_t*)((SP + 104));
    *(uint8_t*)(X[1]) = 0;
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[1] = *(uint64_t*)((SP + 136));
    *(uint64_t*)(X[2]) = X[1];
    X[2] = *(uint32_t*)((SP + 124));
    *(uint32_t*)(X[27]) = (uint32_t)X[2];
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) != 0) goto loc_cb74;
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[0] = (uint32_t)(((uint32_t)X[26]));
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    X[27] = *(uint64_t*)((SP + 80));
    X[28] = *(uint64_t*)(((SP + 80)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 144;
    return;
loc_caf0:
    if (((((uint32_t)X[19]) >> 0) & 1) == 0) goto loc_cb54;
    SET_FLAGS_SUB64(X[0], X[2], X[0] - (X[2]));
    if (COND_ls()) goto loc_ca38;
    X[1] = *(uint8_t*)((X[0] + -1));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 13, ((uint32_t)X[1]) - (13));
    if (COND_ne()) goto loc_ca38;
    X[3] = (uint64_t)(X[0] - 1);
    X[1] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[3]);
    *(uint64_t*)((SP + 128)) = X[3];
    X[3] = (int64_t)*(int32_t*)((SP + 124));
    X[4] = (uint64_t)(X[0] - X[2]);
    SET_FLAGS_SUB64(X[4], X[3], X[4] - (X[3]));
    if (COND_lt()) goto loc_ca4c;
loc_cb28:
    X[3] = *(uint32_t*)((X[25] + 8));
    X[2] = (uint32_t)(((uint32_t)X[1]) - ((uint32_t)X[2]));
    X[5] = (uint64_t)(X[21]);
    X[4] = (uint64_t)(X[23]);
    X[1] = (uint64_t)(X[22]);
    X[0] = (uint64_t)(X[24]);
    fn_ee30();
    if (((uint32_t)X[0]) == 0) goto loc_cba4;
    X[0] = *(uint64_t*)((SP + 128));
    X[1] = (uint64_t)(X[0] + 1);
    goto loc_ca4c;
loc_cb54:
    SET_FLAGS_SUB64(X[0], X[2], X[0] - (X[2]));
    if (COND_ls()) goto loc_ca78;
    X[1] = *(uint8_t*)((X[0] + -1));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 13, ((uint32_t)X[1]) - (13));
    if (COND_ne()) goto loc_ca78;
    X[1] = (uint64_t)(X[0] - 1);
    *(uint64_t*)((SP + 128)) = X[1];
    goto loc_ca7c;
loc_cb74:
    X[2] = (uint32_t)(((uint32_t)X[26]));
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 4056);
    fn_plt_printf();
    X[0] = (uint32_t)(((uint32_t)X[26]));
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    X[27] = *(uint64_t*)((SP + 80));
    X[28] = *(uint64_t*)(((SP + 80)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 144;
    return;
loc_cba4:
    X[1] = *(uint64_t*)((SP + 136));
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 4000);
    fn_c6a0();
    /* nop */
    /* nop */
    /* nop */
}

/* Function readrec at 0xcbc0 */
void fn_cbc0(void) {
    SP += -160;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[5] = (uint64_t)(X[0]);
    X[29] = (uint64_t)(SP);
    X[4] = (uint64_t)(0x3f000);
    X[4] = *(uint64_t*)((X[4] + 3848));
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint64_t)(X[2]);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[21] = (uint32_t)(((uint32_t)X[3]) & 255);
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    X[2] = *(uint32_t*)(X[1]);
    *(uint64_t*)((SP + 112)) = X[0];
    *(uint64_t*)(((SP + 112)) + 8) = X[1];
    X[1] = *(uint64_t*)(X[5]);
    *(uint32_t*)((SP + 140)) = (uint32_t)X[2];
    X[0] = *(uint64_t*)(X[4]);
    *(uint64_t*)((SP + 144)) = X[1];
    *(uint64_t*)(((SP + 144)) + 8) = X[1];
    fn_b8e0();
    X[26] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3808));
    X[0] = *(uint8_t*)(X[1]);
    if (((((uint32_t)X[0]) >> 0) & 1) != 0) goto loc_cdfc;
    X[20] = *(uint8_t*)(X[26]);
    if (((uint32_t)X[20]) == 0) goto loc_cd28;
    X[0] = *(uint8_t*)((X[26] + 1));
    if (((uint32_t)X[0]) != 0) goto loc_cec0;
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    *(uint64_t*)((SP + 80)) = X[27];
    *(uint64_t*)(((SP + 80)) + 8) = X[28];
loc_cc30:
    X[24] = (uint64_t)(0x40000);
    X[0] = *(uint64_t*)((SP + 152));
    X[27] = (uint64_t)(0x18000);
    X[25] = (uint64_t)(X[24] + 1464);
    X[27] = (uint64_t)(X[27] + 16);
    X[22] = (uint64_t)(SP + 140);
    X[21] = (uint64_t)(SP + 152);
    X[23] = (uint64_t)(SP + 144);
    X[1] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[1] + 0);
    *(uint64_t*)((SP + 104)) = X[1];
    *(uint64_t*)((SP + 144)) = X[0];
loc_cc60:
    X[0] = (uint64_t)(X[19]);
    fn_plt_getc();
    X[28] = (uint32_t)(((uint32_t)X[0]));
    SET_FLAGS_SUB32(((uint32_t)X[20]), ((uint32_t)X[0]), ((uint32_t)X[20]) - (((uint32_t)X[0])));
    if (COND_eq()) goto loc_ccb0;
loc_cc74:
    X[0] = *(uint64_t*)((SP + 144));
    X[2] = *(uint64_t*)(((SP + 144)) + 8);
    SET_FLAGS_ADD32(((uint32_t)X[28]), 1, ((uint32_t)X[28]) + (1));
    if (COND_eq()) goto loc_cd50;
    X[1] = (int64_t)*(int32_t*)((SP + 140));
    X[3] = (uint64_t)(X[0] - X[2]);
    SET_FLAGS_SUB64(X[3], X[1], X[3] - (X[1]));
    if (COND_ge()) goto loc_cdd0;
loc_cc90:
    X[1] = (uint64_t)(X[0] + 1);
    *(uint64_t*)((SP + 144)) = X[1];
    *(uint8_t*)(X[0]) = (uint8_t)X[28];
    X[0] = (uint64_t)(X[19]);
    fn_plt_getc();
    X[28] = (uint32_t)(((uint32_t)X[0]));
    SET_FLAGS_SUB32(((uint32_t)X[20]), ((uint32_t)X[0]), ((uint32_t)X[20]) - (((uint32_t)X[0])));
    if (COND_ne()) goto loc_cc74;
loc_ccb0:
    X[0] = *(uint8_t*)(X[26]);
    SET_FLAGS_SUB32(((uint32_t)X[20]), ((uint32_t)X[0]), ((uint32_t)X[20]) - (((uint32_t)X[0])));
    if (COND_eq()) goto loc_ce64;
    X[0] = (uint64_t)(X[19]);
    fn_plt_getc();
    X[28] = (uint32_t)(((uint32_t)X[0]));
    X[3] = *(uint32_t*)((X[25] + 8));
    X[0] = *(uint64_t*)((SP + 144));
    X[2] = *(uint64_t*)(((SP + 144)) + 8);
    SET_FLAGS_SUB32(((uint32_t)X[28]), 10, ((uint32_t)X[28]) - (10));
    if (COND_eq()) goto loc_ce68;
    SET_FLAGS_ADD32(((uint32_t)X[28]), 1, ((uint32_t)X[28]) + (1));
    if (COND_eq()) goto loc_cd50;
    X[0] = (uint64_t)(X[0] + 2);
    X[5] = (uint64_t)(X[27]);
    X[2] = (uint32_t)(((uint32_t)X[0]) - ((uint32_t)X[2]));
    X[4] = (uint64_t)(X[23]);
    X[1] = (uint64_t)(X[22]);
    X[0] = (uint64_t)(X[21]);
    fn_ee30();
    if (((uint32_t)X[0]) == 0) goto loc_cf5c;
    X[0] = *(uint64_t*)((SP + 144));
    X[1] = (uint32_t)(10);
    X[2] = (uint64_t)(X[0] + 1);
    *(uint64_t*)((SP + 144)) = X[2];
    *(uint8_t*)(X[0]) = (uint8_t)X[1];
    X[0] = *(uint64_t*)((SP + 144));
    X[1] = (uint64_t)(X[0] + 1);
    *(uint64_t*)((SP + 144)) = X[1];
    *(uint8_t*)(X[0]) = (uint8_t)X[28];
    goto loc_cc60;
loc_cd28:
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    *(uint64_t*)((SP + 80)) = X[27];
    *(uint64_t*)(((SP + 80)) + 8) = X[28];
loc_cd30:
    X[0] = (uint64_t)(X[19]);
    fn_plt_getc();
    SET_FLAGS_SUB32(((uint32_t)X[0]), 10, ((uint32_t)X[0]) - (10));
    if (COND_eq()) goto loc_cd30;
    SET_FLAGS_ADD32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) + (1));
    if (COND_ne()) goto loc_ceb0;
    X[20] = (uint32_t)(10);
    goto loc_cc30;
loc_cd50:
    X[24] = (uint64_t)(X[24] + 1464);
    X[0] = (uint64_t)(X[0] + 1);
    X[2] = (uint32_t)(((uint32_t)X[0]) - ((uint32_t)X[2]));
    X[5] = (uint64_t)(0x18000);
    X[4] = (uint64_t)(X[23]);
    X[1] = (uint64_t)(X[22]);
    X[3] = *(uint32_t*)((X[24] + 8));
    X[0] = (uint64_t)(X[21]);
    X[5] = (uint64_t)(X[5] + 32);
    fn_ee30();
    if (((uint32_t)X[0]) == 0) goto loc_cf5c;
    X[0] = *(uint64_t*)((SP + 144));
    *(uint8_t*)(X[0]) = 0;
    X[0] = *(uint64_t*)((SP + 144));
    X[1] = *(uint64_t*)(((SP + 144)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[27] = *(uint64_t*)((SP + 80));
    X[28] = *(uint64_t*)(((SP + 80)) + 8);
    SET_FLAGS_SUB64(X[0], X[1], X[0] - (X[1]));
    X[19] = (uint32_t)(COND_ne() ? 1 : 0);
loc_cd98:
    X[2] = *(uint64_t*)((SP + 112));
    X[3] = *(uint64_t*)(((SP + 112)) + 8);
    *(uint64_t*)(X[2]) = X[1];
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[2] = *(uint32_t*)((SP + 140));
    *(uint32_t*)(X[3]) = (uint32_t)X[2];
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) != 0) goto loc_ce3c;
loc_cdb8:
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[0] = (uint32_t)(((uint32_t)X[19]));
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 160;
    return;
loc_cdd0:
    X[5] = *(uint64_t*)((SP + 104));
    X[0] = (uint64_t)(X[0] + 1);
    X[3] = *(uint32_t*)((X[25] + 8));
    X[2] = (uint32_t)(((uint32_t)X[0]) - ((uint32_t)X[2]));
    X[4] = (uint64_t)(X[23]);
    X[1] = (uint64_t)(X[22]);
    X[0] = (uint64_t)(X[21]);
    fn_ee30();
    if (((uint32_t)X[0]) == 0) goto loc_cf5c;
    X[0] = *(uint64_t*)((SP + 144));
    goto loc_cc90;
loc_cdfc:
    X[0] = *(uint64_t*)((SP + 112));
    X[1] = *(uint64_t*)(((SP + 112)) + 8);
    X[2] = (uint64_t)(X[19]);
    X[3] = (uint32_t)(((uint32_t)X[21]));
    fn_c9c0();
    X[2] = *(uint64_t*)((SP + 144));
    X[1] = *(uint64_t*)(((SP + 144)) + 8);
    SET_FLAGS_SUB64(X[2], X[1], X[2] - (X[1]));
    X[2] = *(uint64_t*)((SP + 112));
    X[3] = *(uint64_t*)(((SP + 112)) + 8);
    if (COND_eq()) SET_FLAGS_ADD32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) + (1));
    else { flag_N = (0 >> 3)&1; flag_Z = (0 >> 2)&1; flag_C = (0 >> 1)&1; flag_V = 0&1; }
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    *(uint64_t*)(X[2]) = X[1];
    X[2] = *(uint32_t*)((SP + 140));
    X[19] = (uint32_t)(COND_ne() ? 1 : 0);
    *(uint32_t*)(X[3]) = (uint32_t)X[2];
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) == 0) goto loc_cdb8;
loc_ce3c:
    X[2] = (uint32_t)(((uint32_t)X[19]));
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 48);
    fn_plt_printf();
    X[0] = (uint32_t)(((uint32_t)X[19]));
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 160;
    return;
loc_ce64:
    X[0] = *(uint64_t*)((SP + 144));
    X[2] = *(uint64_t*)(((SP + 144)) + 8);
loc_ce68:
    X[24] = (uint64_t)(X[24] + 1464);
    X[0] = (uint64_t)(X[0] + 1);
    X[5] = (uint64_t)(0x18000);
    X[2] = (uint32_t)(((uint32_t)X[0]) - ((uint32_t)X[2]));
    X[4] = (uint64_t)(X[23]);
    X[3] = *(uint32_t*)((X[24] + 8));
    X[1] = (uint64_t)(X[22]);
    X[0] = (uint64_t)(X[21]);
    X[5] = (uint64_t)(X[5] + 32);
    fn_ee30();
    if (((uint32_t)X[0]) == 0) goto loc_cf5c;
    X[0] = *(uint64_t*)((SP + 144));
    X[19] = (uint32_t)(1);
    *(uint8_t*)(X[0]) = 0;
    X[1] = *(uint64_t*)((SP + 152));
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[27] = *(uint64_t*)((SP + 80));
    X[28] = *(uint64_t*)(((SP + 80)) + 8);
    goto loc_cd98;
loc_ceb0:
    X[1] = (uint64_t)(X[19]);
    X[20] = (uint32_t)(10);
    fn_plt_ungetc();
    goto loc_cc30;
loc_cec0:
    X[0] = *(uint64_t*)((SP + 152));
    X[1] = (uint32_t)(0);
    X[2] = (int64_t)*(int32_t*)((SP + 140));
    fn_plt_memset();
    X[1] = (uint32_t)(1);
    X[0] = (uint64_t)(X[26]);
    fn_8eb0();
    X[20] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(0x40000);
    X[4] = *(uint32_t*)((X[1] + 1472));
    if (((((uint32_t)X[21]) >> 0) & 1) == 0) goto loc_cf18;
    X[1] = (uint64_t)(X[19]);
    X[3] = (uint64_t)(SP + 140);
    X[2] = (uint64_t)(SP + 152);
    fn_946c();
    X[0] = (uint32_t)(((uint32_t)X[0]) & 255);
loc_cf00:
    if (((((uint32_t)X[0]) >> 0) & 1) != 0) goto loc_cf40;
    X[1] = *(uint64_t*)((SP + 152));
    X[0] = *(uint8_t*)(X[1]);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    X[19] = (uint32_t)(COND_ne() ? 1 : 0);
    goto loc_cd98;
loc_cf18:
    X[21] = *(uint32_t*)((X[0] + 44));
    X[1] = (uint32_t)(2);
    *(uint32_t*)((X[0] + 44)) = (uint32_t)X[1];
    X[3] = (uint64_t)(SP + 140);
    X[2] = (uint64_t)(SP + 152);
    X[1] = (uint64_t)(X[19]);
    fn_946c();
    X[0] = (uint32_t)(((uint32_t)X[0]) & 255);
    *(uint32_t*)((X[20] + 44)) = (uint32_t)X[21];
    goto loc_cf00;
loc_cf40:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3800));
    X[19] = (uint32_t)(1);
    X[0] = *(uint64_t*)(X[0]);
    *(uint8_t*)(X[0]) = 0;
    X[1] = *(uint64_t*)((SP + 152));
    goto loc_cd98;
loc_cf5c:
    X[1] = *(uint64_t*)((SP + 152));
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 4000);
    fn_c6a0();
}

/* Function growfldtab at 0xcf6c */
void fn_cf6c(void) {
    SP += -48;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint64_t)(0x40000);
    X[20] = (uint64_t)(X[20] + 1464);
    X[19] = *(uint32_t*)((X[20] + 4));
    *(uint64_t*)((SP + 32)) = X[21];
    X[21] = (uint64_t)(0x40000);
    X[21] = (uint64_t)(X[21] + 4056);
    X[19] = (uint32_t)(((uint32_t)X[19]) << 1);
    SET_FLAGS_SUB32(((uint32_t)X[19]), ((uint32_t)X[0]), ((uint32_t)X[19]) - (((uint32_t)X[0])));
    X[19] = (uint32_t)(COND_ge() ? ((uint32_t)X[19]) : ((uint32_t)X[0]));
    X[1] = (uint32_t)(((uint32_t)X[19]) + 1);
    X[0] = *(uint64_t*)((X[21] + 8));
    X[2] = (int64_t)(int32_t)X[1];
    X[2] = (uint64_t)(X[2] & 2305843009213693951);
    X[2] = (uint64_t)(X[2] - 1);
    SET_FLAGS_SUB64(X[2], ((int64_t)(int32_t)((uint32_t)X[19])), X[2] - (((int64_t)(int32_t)((uint32_t)X[19]))));
    if (COND_eq()) goto loc_cfd0;
    fn_plt_free();
    *(uint64_t*)((X[21] + 8)) = 0ULL;
loc_cfc0:
    X[0] = (uint64_t)(0x18000);
    X[1] = (uint32_t)(((uint32_t)X[19]));
    X[0] = (uint64_t)(X[0] + 80);
    fn_c6a0();
loc_cfd0:
    X[1] = ((int64_t)(int32_t)(X[1] << (32 - 32)) >> (32 - 32)) << 3;
    fn_plt_realloc();
    *(uint64_t*)((X[21] + 8)) = X[0];
    if (X[0] == 0) goto loc_cfc0;
    X[0] = *(uint32_t*)((X[20] + 4));
    X[1] = (uint32_t)(((uint32_t)X[19]));
    X[0] = (uint32_t)(((uint32_t)X[0]) + 1);
    fn_c760();
    X[21] = *(uint64_t*)((SP + 32));
    *(uint32_t*)((X[20] + 4)) = (uint32_t)X[19];
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
}

/* Function newfld at 0xd004 */
void fn_d004(void) {
    SP += -80;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[1] = (uint64_t)(0x40000);
    X[29] = (uint64_t)(SP);
    X[1] = *(uint32_t*)((X[1] + 1468));
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    X[25] = (uint32_t)(((uint32_t)X[0]));
    SET_FLAGS_SUB32(((uint32_t)X[1]), ((uint32_t)X[0]), ((uint32_t)X[1]) - (((uint32_t)X[0])));
    if (COND_lt()) goto loc_d0e8;
loc_d02c:
    X[26] = (uint64_t)(0x40000);
    X[22] = (uint64_t)(X[26] + 4056);
    X[0] = *(uint32_t*)((X[22] + 72));
    X[19] = (uint32_t)(((uint32_t)X[0]) + 1);
    SET_FLAGS_SUB32(((uint32_t)X[19]), ((uint32_t)X[25]), ((uint32_t)X[19]) - (((uint32_t)X[25])));
    if (COND_gt()) goto loc_d0bc;
    X[21] = (uint32_t)(((uint32_t)X[25]) - ((uint32_t)X[0]));
    X[0] = (int64_t)(int32_t)X[0];
    X[21] = (uint32_t)(((uint32_t)X[21]) - 1);
    X[0] = (uint64_t)(X[0] + 2);
    X[21] = (uint64_t)(X[21] + X[0]);
    X[19] = ((int64_t)(int32_t)(X[19] << (32 - 32)) >> (32 - 32)) << 3;
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    X[24] = (uint64_t)(X[22] + 16);
    X[21] = (uint64_t)(X[21] << 3);
    X[23] = (uint32_t)(70);
    goto loc_d084;
loc_d070:
    X[19] = (uint64_t)(X[19] + 8);
    *(uint64_t*)((X[20] + 16)) = X[24];
    *(uint32_t*)((X[20] + 32)) = (uint32_t)X[23];
    SET_FLAGS_SUB64(X[21], X[19], X[21] - (X[19]));
    if (COND_eq()) goto loc_d0b8;
loc_d084:
    X[1] = *(uint64_t*)((X[22] + 8));
    X[20] = *(uint64_t*)((X[1] + X[19]));
    X[1] = *(uint32_t*)((X[20] + 32));
    X[1] = (uint32_t)(((uint32_t)X[1]) & 6);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 2, ((uint32_t)X[1]) - (2));
    if (COND_ne()) goto loc_d070;
    X[0] = *(uint64_t*)((X[20] + 16));
    X[19] = (uint64_t)(X[19] + 8);
    fn_plt_free();
    *(uint64_t*)((X[20] + 16)) = X[24];
    *(uint32_t*)((X[20] + 32)) = (uint32_t)X[23];
    SET_FLAGS_SUB64(X[21], X[19], X[21] - (X[19]));
    if (COND_ne()) goto loc_d084;
loc_d0b8:
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
loc_d0bc:
    X[26] = (uint64_t)(X[26] + 4056);
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3784));
    D[0] = (double)(int32_t)X[25];
    *(uint32_t*)((X[26] + 72)) = (uint32_t)X[25];
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 80;
    X[0] = *(uint64_t*)(X[0]);
    fn_ae40(); return;
loc_d0e8:
    fn_cf6c();
    goto loc_d02c;
}

/* Function setlastfld at 0xd0f0 */
void fn_d0f0(void) {
    SP += -80;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    if (((((uint32_t)X[0]) >> 31) & 1) != 0) goto loc_d248;
    X[1] = (uint64_t)(0x40000);
    X[23] = (uint32_t)(((uint32_t)X[0]));
    X[1] = *(uint32_t*)((X[1] + 1468));
    SET_FLAGS_SUB32(((uint32_t)X[1]), ((uint32_t)X[0]), ((uint32_t)X[1]) - (((uint32_t)X[0])));
    if (COND_lt()) goto loc_d240;
loc_d11c:
    X[24] = (uint64_t)(0x40000);
    X[22] = (uint64_t)(X[24] + 4056);
    X[1] = *(uint32_t*)((X[22] + 72));
    SET_FLAGS_SUB32(((uint32_t)X[1]), ((uint32_t)X[23]), ((uint32_t)X[1]) - (((uint32_t)X[23])));
    if (COND_ge()) goto loc_d1d0;
    X[19] = (uint32_t)(((uint32_t)X[1]) + 1);
    SET_FLAGS_SUB32(((uint32_t)X[19]), ((uint32_t)X[23]), ((uint32_t)X[19]) - (((uint32_t)X[23])));
    if (COND_gt()) goto loc_d1b4;
    X[21] = (uint32_t)(((uint32_t)X[23]) - ((uint32_t)X[1]));
    X[1] = (int64_t)(int32_t)X[1];
    X[21] = (uint32_t)(((uint32_t)X[21]) - 1);
    X[1] = (uint64_t)(X[1] + 2);
    X[21] = (uint64_t)(X[21] + X[1]);
    X[19] = ((int64_t)(int32_t)(X[19] << (32 - 32)) >> (32 - 32)) << 3;
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    X[26] = (uint64_t)(X[22] + 16);
    X[21] = (uint64_t)(X[21] << 3);
    X[25] = (uint32_t)(70);
    goto loc_d17c;
loc_d168:
    X[19] = (uint64_t)(X[19] + 8);
    *(uint64_t*)((X[20] + 16)) = X[26];
    *(uint32_t*)((X[20] + 32)) = (uint32_t)X[25];
    SET_FLAGS_SUB64(X[21], X[19], X[21] - (X[19]));
    if (COND_eq()) goto loc_d1b0;
loc_d17c:
    X[0] = *(uint64_t*)((X[22] + 8));
    X[20] = *(uint64_t*)((X[0] + X[19]));
    X[1] = *(uint32_t*)((X[20] + 32));
    X[1] = (uint32_t)(((uint32_t)X[1]) & 6);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 2, ((uint32_t)X[1]) - (2));
    if (COND_ne()) goto loc_d168;
    X[0] = *(uint64_t*)((X[20] + 16));
    X[19] = (uint64_t)(X[19] + 8);
    fn_plt_free();
    *(uint64_t*)((X[20] + 16)) = X[26];
    *(uint32_t*)((X[20] + 32)) = (uint32_t)X[25];
    SET_FLAGS_SUB64(X[21], X[19], X[21] - (X[19]));
    if (COND_ne()) goto loc_d17c;
loc_d1b0:
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
loc_d1b4:
    X[24] = (uint64_t)(X[24] + 4056);
    *(uint32_t*)((X[24] + 72)) = (uint32_t)X[23];
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 80;
    return;
loc_d1d0:
    X[19] = (uint32_t)(((uint32_t)X[23]) + 1);
    SET_FLAGS_SUB32(((uint32_t)X[1]), ((uint32_t)X[19]), ((uint32_t)X[1]) - (((uint32_t)X[19])));
    if (COND_lt()) goto loc_d1b4;
    X[21] = (uint32_t)(((uint32_t)X[1]) - 1);
    X[0] = (int64_t)(int32_t)X[23];
    X[21] = (uint32_t)(((uint32_t)X[21]) - ((uint32_t)X[23]));
    X[0] = (uint64_t)(X[0] + 2);
    X[21] = (uint64_t)(X[21] + X[0]);
    X[19] = (X[19] & 0xffffffffULL) << 3;
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    X[26] = (uint64_t)(X[22] + 16);
    X[21] = (uint64_t)(X[21] << 3);
    X[25] = (uint32_t)(70);
    goto loc_d21c;
loc_d208:
    X[19] = (uint64_t)(X[19] + 8);
    *(uint64_t*)((X[20] + 16)) = X[26];
    *(uint32_t*)((X[20] + 32)) = (uint32_t)X[25];
    SET_FLAGS_SUB64(X[19], X[21], X[19] - (X[21]));
    if (COND_eq()) goto loc_d1b0;
loc_d21c:
    X[0] = *(uint64_t*)((X[22] + 8));
    X[20] = *(uint64_t*)((X[0] + X[19]));
    X[1] = *(uint32_t*)((X[20] + 32));
    X[1] = (uint32_t)(((uint32_t)X[1]) & 6);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 2, ((uint32_t)X[1]) - (2));
    if (COND_ne()) goto loc_d208;
    X[0] = *(uint64_t*)((X[20] + 16));
    fn_plt_free();
    goto loc_d208;
loc_d240:
    fn_cf6c();
    goto loc_d11c;
loc_d248:
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 112);
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    fn_c6a0();
    /* nop */
    /* nop */
}

/* Function fieldadr at 0xd260 */
void fn_d260(void) {
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    X[19] = (uint32_t)(((uint32_t)X[0]));
    if (((((uint32_t)X[0]) >> 31) & 1) != 0) goto loc_d2b8;
    X[1] = (uint64_t)(0x40000);
    X[1] = *(uint32_t*)((X[1] + 1468));
    SET_FLAGS_SUB32(((uint32_t)X[1]), ((uint32_t)X[0]), ((uint32_t)X[1]) - (((uint32_t)X[0])));
    if (COND_lt()) goto loc_d29c;
    X[0] = (uint64_t)(0x40000);
    X[0] = *(uint64_t*)((X[0] + 4064));
    X[0] = *(uint64_t*)((X[0] + (((uint64_t)(uint32_t)((uint32_t)X[19])) << 3)));
    X[19] = *(uint64_t*)((SP + 16));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_d29c:
    fn_cf6c();
    X[0] = (uint64_t)(0x40000);
    X[0] = *(uint64_t*)((X[0] + 4064));
    X[0] = *(uint64_t*)((X[0] + (((uint64_t)(uint32_t)((uint32_t)X[19])) << 3)));
    X[19] = *(uint64_t*)((SP + 16));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_d2b8:
    X[1] = (uint32_t)(((uint32_t)X[0]));
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 152);
    fn_c6a0();
}

/* Function refldbld at 0xd2c8 */
void fn_d2c8(void) {
    SP += -128;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    X[25] = (uint64_t)(0x40000);
    X[22] = (uint64_t)(X[25] + 1464);
    X[26] = (uint64_t)(0x40000);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint64_t)(X[0]);
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    X[23] = (uint64_t)(X[26] + 4056);
    *(uint64_t*)((SP + 80)) = X[27];
    *(uint64_t*)(((SP + 80)) + 8) = X[28];
    X[27] = (uint64_t)(X[1]);
    fn_plt_strlen();
    X[20] = (uint64_t)(X[0]);
    X[0] = *(uint32_t*)((X[22] + 12));
    X[21] = *(uint64_t*)((X[23] + 48));
    SET_FLAGS_SUB32(((uint32_t)X[0]), ((uint32_t)X[20]), ((uint32_t)X[0]) - (((uint32_t)X[20])));
    if (COND_lt()) goto loc_d4d0;
loc_d314:
    *(uint8_t*)(X[21]) = 0;
    X[22] = (uint32_t)(0);
    X[0] = *(uint8_t*)(X[19]);
    if (((uint32_t)X[0]) != 0) goto loc_d344;
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[0] = (uint32_t)(((uint32_t)X[22]));
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    X[27] = *(uint64_t*)((SP + 80));
    X[28] = *(uint64_t*)(((SP + 80)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 128;
    return;
loc_d344:
    X[24] = (uint64_t)(0x3f000);
    X[24] = *(uint64_t*)((X[24] + 3712));
    X[0] = (uint64_t)(X[27]);
    X[1] = (uint32_t)(1);
    fn_8eb0();
    X[23] = (uint64_t)(X[0]);
    X[0] = *(uint32_t*)(X[24]);
    if (((uint32_t)X[0]) != 0) goto loc_d4f8;
loc_d364:
    X[0] = *(uint32_t*)((X[23] + 44));
    X[25] = (uint64_t)(X[25] + 1464);
    X[27] = (uint64_t)(0x3f000);
    X[27] = *(uint64_t*)((X[27] + 3840));
    X[20] = (uint64_t)(0);
    X[28] = (uint64_t)(0x3f000);
    X[28] = *(uint64_t*)((X[28] + 3800));
    *(uint32_t*)((SP + 124)) = (uint32_t)X[0];
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 272);
    *(uint64_t*)((SP + 96)) = X[0];
    goto loc_d424;
loc_d394:
    X[4] = (uint64_t)(X[26] + 4056);
    X[1] = (uint32_t)(((uint32_t)X[20]) + 1);
    X[20] = (uint64_t)(X[20] + 1);
    X[1] = (uint64_t)(X[1] << 3);
    X[0] = *(uint64_t*)((X[4] + 8));
    X[0] = *(uint64_t*)((X[0] + X[1]));
    X[2] = *(uint32_t*)((X[0] + 32));
    X[2] = (uint32_t)(((uint32_t)X[2]) & 6);
    SET_FLAGS_SUB32(((uint32_t)X[2]), 2, ((uint32_t)X[2]) - (2));
    if (COND_eq()) goto loc_d4b0;
loc_d3bc:
    X[1] = *(uint32_t*)(X[24]);
    X[2] = (uint32_t)(70);
    *(uint64_t*)((X[0] + 16)) = X[21];
    *(uint32_t*)((X[0] + 32)) = (uint32_t)X[2];
    if (((uint32_t)X[1]) != 0) goto loc_d440;
    X[1] = (uint64_t)(X[19]);
    X[0] = (uint64_t)(X[23]);
    fn_9308();
    X[1] = *(uint32_t*)(X[24]);
    if (((uint32_t)X[0]) == 0) goto loc_d460;
loc_d3e4:
    X[0] = (uint32_t)(2);
    *(uint32_t*)((X[23] + 44)) = (uint32_t)X[0];
    if (((uint32_t)X[1]) != 0) goto loc_d498;
loc_d3f0:
    X[2] = *(uint64_t*)(X[28]);
    X[1] = (uint64_t)(X[19]);
    X[0] = (uint64_t)(X[21]);
    X[2] = (uint64_t)(X[2] - X[19]);
    fn_plt_strncpy();
    X[0] = *(uint64_t*)(X[28]);
    X[0] = (uint64_t)(X[0] - X[19]);
    X[0] = (uint64_t)(X[0] + 1);
    X[21] = (uint64_t)(X[21] + X[0]);
    *(uint8_t*)((X[21] + -1)) = 0;
    X[19] = *(uint64_t*)(X[28]);
    X[0] = (int64_t)*(int32_t*)(X[27]);
    X[19] = (uint64_t)(X[19] + X[0]);
loc_d424:
    X[0] = *(uint32_t*)((X[25] + 4));
    X[22] = (uint32_t)(((uint32_t)X[20]) + 1);
    SET_FLAGS_SUB32(((uint32_t)X[0]), ((uint32_t)X[22]), ((uint32_t)X[0]) - (((uint32_t)X[22])));
    if (COND_ge()) goto loc_d394;
    X[0] = (uint32_t)(((uint32_t)X[22]));
    fn_cf6c();
    goto loc_d394;
loc_d440:
    X[0] = *(uint64_t*)((SP + 96));
    X[1] = (uint32_t)(((uint32_t)X[22]));
    fn_plt_printf();
    X[1] = (uint64_t)(X[19]);
    X[0] = (uint64_t)(X[23]);
    fn_9308();
    X[1] = *(uint32_t*)(X[24]);
    if (((uint32_t)X[0]) != 0) goto loc_d3e4;
loc_d460:
    if (((uint32_t)X[1]) != 0) goto loc_d510;
loc_d464:
    X[1] = (uint64_t)(X[19]);
    X[0] = (uint64_t)(X[21]);
    fn_plt_strcpy();
    X[0] = *(uint32_t*)((SP + 124));
    *(uint32_t*)((X[23] + 44)) = (uint32_t)X[0];
    X[0] = (uint32_t)(((uint32_t)X[22]));
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    X[27] = *(uint64_t*)((SP + 80));
    X[28] = *(uint64_t*)(((SP + 80)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 128;
    return;
loc_d498:
    X[1] = *(uint64_t*)(X[28]);
    X[0] = (uint64_t)(0x18000);
    X[2] = *(uint32_t*)(X[27]);
    X[0] = (uint64_t)(X[0] + 288);
    fn_plt_printf();
    goto loc_d3f0;
loc_d4b0:
    X[0] = *(uint64_t*)((X[0] + 16));
    *(uint64_t*)((SP + 104)) = X[1];
    *(uint64_t*)(((SP + 104)) + 8) = X[4];
    fn_plt_free();
    X[1] = *(uint64_t*)((SP + 104));
    X[4] = *(uint64_t*)(((SP + 104)) + 8);
    X[0] = *(uint64_t*)((X[4] + 8));
    X[0] = *(uint64_t*)((X[0] + X[1]));
    *(uint64_t*)((X[0] + 16)) = 0ULL;
    goto loc_d3bc;
loc_d4d0:
    X[0] = (uint64_t)(X[21]);
    fn_plt_free();
    X[0] = (uint32_t)(((uint32_t)X[20]) + 1);
    X[0] = (int64_t)(int32_t)X[0];
    fn_plt_malloc();
    *(uint64_t*)((X[23] + 48)) = X[0];
    X[21] = (uint64_t)(X[0]);
    if (X[0] == 0) goto loc_d524;
    *(uint32_t*)((X[22] + 12)) = (uint32_t)X[20];
    goto loc_d314;
loc_d4f8:
    X[2] = (uint64_t)(X[27]);
    X[1] = (uint64_t)(X[19]);
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 232);
    fn_plt_printf();
    goto loc_d364;
loc_d510:
    X[1] = (uint64_t)(X[19]);
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 312);
    fn_plt_printf();
    goto loc_d464;
loc_d524:
    X[0] = (uint64_t)(0x18000);
    X[1] = (uint32_t)(((uint32_t)X[20]));
    X[0] = (uint64_t)(X[0] + 192);
    fn_c6a0();
    /* nop */
    /* nop */
    /* nop */
}

/* Function recbld at 0xd540 */
void fn_d540(void) {
    SP += -144;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3880));
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    X[0] = *(uint64_t*)(X[0]);
    fn_b8e0();
    *(uint64_t*)((SP + 112)) = X[0];
    X[1] = (uint64_t)(0x40000);
    X[26] = (uint64_t)(X[1] + 4056);
    X[0] = *(uint8_t*)((X[26] + 76));
    if (((((uint32_t)X[0]) >> 0) & 1) != 0) goto loc_d73c;
    X[25] = (uint64_t)(0x3f000);
    X[25] = *(uint64_t*)((X[25] + 3520));
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[0] = *(uint64_t*)((X[26] + 40));
    X[1] = *(uint64_t*)(X[25]);
    memcpy(&D[0], (void*)(X[1]), 8);
    memcpy((void*)((SP + 96)), &D[15], 8);
    D[15] = 1.0;
    *(uint64_t*)((SP + 136)) = X[0];
    SET_FLAGS_FCMP(D[0], D[15]);
    if (COND_ge()) goto loc_d5b0;
    X[1] = (uint64_t)(0x40000);
    X[2] = (uint64_t)(X[0]);
    X[19] = (uint64_t)(SP + 136);
    *(uint64_t*)((SP + 120)) = X[1];
    goto loc_d698;
loc_d5b0:
    X[0] = (uint64_t)(0x40000);
    X[20] = (uint64_t)(X[0] + 1464);
    X[19] = (uint64_t)(SP + 136);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[22] = (uint64_t)(X[20] + 8);
    X[21] = (uint64_t)(X[26] + 40);
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    X[23] = (uint64_t)(0x18000);
    X[23] = (uint64_t)(X[23] + 328);
    X[24] = (uint64_t)(8);
    *(uint64_t*)((SP + 80)) = X[27];
    *(uint64_t*)(((SP + 80)) + 8) = X[28];
    X[28] = (uint32_t)(1);
    *(uint64_t*)((SP + 120)) = X[0];
loc_d5e4:
    X[0] = *(uint64_t*)((X[26] + 8));
    X[0] = *(uint64_t*)((X[0] + X[24]));
    fn_b8e0();
    X[27] = (uint64_t)(X[0]);
    fn_plt_strlen();
    X[0] = (uint64_t)(X[0] + 1);
    X[1] = *(uint64_t*)((SP + 136));
    X[5] = (uint64_t)(X[23]);
    X[3] = *(uint32_t*)((X[20] + 8));
    X[4] = (uint64_t)(X[19]);
    X[2] = *(uint64_t*)((X[26] + 40));
    X[0] = (uint64_t)(X[1] + X[0]);
    X[1] = (uint64_t)(X[22]);
    X[2] = (uint32_t)(((uint32_t)X[0]) - ((uint32_t)X[2]));
    X[0] = (uint64_t)(X[21]);
    fn_ee30();
    if (((uint32_t)X[0]) == 0) goto loc_d840;
    X[0] = (uint64_t)(X[27]);
    X[2] = *(uint64_t*)((SP + 136));
    X[1] = *(uint8_t*)(X[0]);
    X[0] += 1;
    *(uint8_t*)(X[2]) = (uint8_t)X[1];
    if (((uint32_t)X[1]) == 0) goto loc_d658;
    /* nop */
loc_d640:
    X[2] = *(uint64_t*)((SP + 136));
    X[1] = (uint64_t)(X[2] + 1);
    *(uint64_t*)((SP + 136)) = X[1];
    X[1] = *(uint8_t*)(X[0]);
    X[0] += 1;
    *(uint8_t*)((X[2] + 1)) = (uint8_t)X[1];
    if (((uint32_t)X[1]) != 0) goto loc_d640;
loc_d658:
    X[0] = *(uint64_t*)(X[25]);
    memcpy(&D[31], (void*)(X[0]), 8);
    SET_FLAGS_FCMP(D[31], D[15]);
    if (COND_gt()) goto loc_d748;
loc_d668:
    X[28] = (uint32_t)(((uint32_t)X[28]) + 1);
    X[24] = (uint64_t)(X[24] + 8);
    D[15] = (double)(int32_t)X[28];
    SET_FLAGS_FCMP(D[15], D[31]);
    if (COND_ls()) goto loc_d5e4;
    X[0] = (uint64_t)(0x40000);
    X[1] = (uint64_t)(X[0] + 4056);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[27] = *(uint64_t*)((SP + 80));
    X[28] = *(uint64_t*)(((SP + 80)) + 8);
    X[2] = *(uint64_t*)((X[1] + 40));
    X[0] = *(uint64_t*)((SP + 136));
loc_d698:
    X[3] = (uint64_t)(0x40000);
    X[1] = *(uint64_t*)((SP + 120));
    X[20] = (uint64_t)(X[3] + 4056);
    X[0] = (uint64_t)(X[0] + 2);
    X[5] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[1] + 1464);
    X[2] = (uint32_t)(((uint32_t)X[0]) - ((uint32_t)X[2]));
    X[4] = (uint64_t)(X[19]);
    X[0] = (uint64_t)(X[20] + 40);
    X[5] = (uint64_t)(X[5] + 392);
    X[1] += 8;
    X[3] = *(uint32_t*)(X[1]);
    fn_ee30();
    if (((uint32_t)X[0]) == 0) goto loc_d850;
    X[0] = *(uint64_t*)((SP + 136));
    X[19] = (uint64_t)(0x3f000);
    X[19] = *(uint64_t*)((X[19] + 3712));
    *(uint8_t*)(X[0]) = 0;
    X[0] = *(uint32_t*)(X[19]);
    if (((uint32_t)X[0]) != 0) goto loc_d7f0;
    X[0] = (uint64_t)(0x40000);
    X[20] = (uint64_t)(X[0] + 4056);
    X[0] = *(uint64_t*)((X[20] + 8));
    X[2] = *(uint64_t*)(X[0]);
    X[0] = *(uint32_t*)((X[2] + 32));
    X[0] = (uint32_t)(((uint32_t)X[0]) & 6);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 2, ((uint32_t)X[0]) - (2));
    if (COND_eq()) goto loc_d828;
loc_d704:
    X[0] = (uint64_t)(0x40000);
    X[20] = (uint64_t)(X[0] + 4056);
    X[1] = (uint32_t)(134);
    X[0] = *(uint32_t*)(X[19]);
    *(uint32_t*)((X[2] + 32)) = (uint32_t)X[1];
    X[1] = *(uint64_t*)((X[20] + 40));
    *(uint64_t*)((X[2] + 16)) = X[1];
    if (((uint32_t)X[0]) != 0) goto loc_d7c4;
loc_d724:
    X[0] = (uint64_t)(0x40000);
    X[25] = (uint64_t)(X[0] + 4056);
    X[0] = (uint32_t)(1);
    memcpy(&D[15], (void*)((SP + 96)), 8);
    *(uint8_t*)((X[25] + 76)) = (uint8_t)X[0];
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
loc_d73c:
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 144;
    return;
loc_d748:
    X[27] = *(uint64_t*)((SP + 112));
    X[0] = (uint64_t)(X[27]);
    fn_plt_strlen();
    X[1] = *(uint64_t*)((SP + 136));
    X[0] = (uint64_t)(X[0] + 2);
    X[3] = *(uint32_t*)((X[20] + 8));
    X[5] = (uint64_t)(0x18000);
    X[2] = *(uint64_t*)((X[26] + 40));
    X[0] = (uint64_t)(X[1] + X[0]);
    X[4] = (uint64_t)(X[19]);
    X[5] = (uint64_t)(X[5] + 376);
    X[2] = (uint32_t)(((uint32_t)X[0]) - ((uint32_t)X[2]));
    X[1] = (uint64_t)(X[22]);
    X[0] = (uint64_t)(X[21]);
    fn_ee30();
    if (((uint32_t)X[0]) == 0) goto loc_d840;
    X[2] = (uint64_t)(X[27]);
    X[1] = *(uint64_t*)((SP + 136));
    X[0] = *(uint8_t*)(X[2]);
    X[2] += 1;
    *(uint8_t*)(X[1]) = (uint8_t)X[0];
    if (((uint32_t)X[0]) == 0) goto loc_d7b8;
    /* nop */
loc_d7a0:
    X[1] = *(uint64_t*)((SP + 136));
    X[0] = (uint64_t)(X[1] + 1);
    *(uint64_t*)((SP + 136)) = X[0];
    X[0] = *(uint8_t*)(X[2]);
    X[2] += 1;
    *(uint8_t*)((X[1] + 1)) = (uint8_t)X[0];
    if (((uint32_t)X[0]) != 0) goto loc_d7a0;
loc_d7b8:
    X[0] = *(uint64_t*)(X[25]);
    memcpy(&D[31], (void*)(X[0]), 8);
    goto loc_d668;
loc_d7c4:
    X[1] = *(uint64_t*)((X[20] + 56));
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 440);
    fn_plt_printf();
    X[0] = *(uint32_t*)(X[19]);
    if (((uint32_t)X[0]) == 0) goto loc_d724;
    X[1] = *(uint64_t*)((X[20] + 40));
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 480);
    fn_plt_printf();
    goto loc_d724;
loc_d7f0:
    X[2] = *(uint64_t*)((X[20] + 8));
    X[0] = (uint64_t)(0x18000);
    X[1] = *(uint64_t*)((X[20] + 56));
    X[0] = (uint64_t)(X[0] + 440);
    X[2] = *(uint64_t*)(X[2]);
    fn_plt_printf();
    X[0] = (uint64_t)(0x40000);
    X[20] = (uint64_t)(X[0] + 4056);
    X[0] = *(uint64_t*)((X[20] + 8));
    X[2] = *(uint64_t*)(X[0]);
    X[0] = *(uint32_t*)((X[2] + 32));
    X[0] = (uint32_t)(((uint32_t)X[0]) & 6);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 2, ((uint32_t)X[0]) - (2));
    if (COND_ne()) goto loc_d704;
loc_d828:
    X[0] = *(uint64_t*)((X[2] + 16));
    fn_plt_free();
    X[0] = *(uint64_t*)((X[20] + 8));
    X[2] = *(uint64_t*)(X[0]);
    *(uint64_t*)((X[2] + 16)) = 0ULL;
    goto loc_d704;
loc_d840:
    X[1] = *(uint64_t*)((X[26] + 40));
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 344);
    fn_c6a0();
loc_d850:
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 408);
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    *(uint64_t*)((SP + 80)) = X[27];
    *(uint64_t*)(((SP + 80)) + 8) = X[28];
    X[1] = *(uint64_t*)((X[20] + 40));
    fn_c6a0();
}

/* Function WARNING at 0xd86c */
void fn_d86c(void) {
    X[8] = (uint64_t)(0x3f000);
    X[8] = *(uint64_t*)((X[8] + 3680));
    SP += -288;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint64_t)(X[0]);
    X[0] = *(uint64_t*)(X[8]);
    *(uint64_t*)((SP + 232)) = X[1];
    *(uint64_t*)(((SP + 232)) + 8) = X[2];
    *(uint64_t*)((SP + 248)) = X[3];
    *(uint64_t*)(((SP + 248)) + 8) = X[4];
    *(uint64_t*)((SP + 264)) = X[5];
    *(uint64_t*)(((SP + 264)) + 8) = X[6];
    *(uint64_t*)((SP + 280)) = X[7];
    fn_plt_fflush();
    X[19] = (uint64_t)(0x3f000);
    X[19] = *(uint64_t*)((X[19] + 3600));
    X[1] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3744));
    X[1] = (uint64_t)(X[1] + 3752);
    X[2] = *(uint64_t*)(X[0]);
    X[0] = *(uint64_t*)(X[19]);
    fn_plt_fprintf();
    X[4] = (uint64_t)(SP + 224);
    X[3] = (uint32_t)(4294967240);
    X[1] = (uint64_t)(SP + 288);
    X[0] = (uint32_t)(4294967168);
    *(uint64_t*)((SP + 64)) = X[1];
    *(uint64_t*)(((SP + 64)) + 8) = X[1];
    X[2] = (uint64_t)(SP + 32);
    X[1] = (uint64_t)(X[20]);
    *(uint64_t*)((SP + 80)) = X[4];
    *(uint32_t*)((SP + 88)) = (uint32_t)X[3];
    *(uint32_t*)(((SP + 88)) + 4) = (uint32_t)X[0];
    X[0] = *(uint64_t*)(X[19]);
    fn_plt_vfprintf();
    X[0] = (uint32_t)(10);
    X[1] = *(uint64_t*)(X[19]);
    fn_plt_fputc();
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3640));
    X[0] = *(uint32_t*)(X[0]);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 2, ((uint32_t)X[0]) - (2));
    if (COND_eq()) goto loc_d92c;
    fn_c4f0();
loc_d92c:
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 288;
    return;
    /* nop */
    /* nop */
}

/* Function errcheck at 0xd940 */
void fn_d940(void) {
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    memcpy((void*)((SP + 24)), &D[15], 8);
    D[15] = D[0];
    *(uint64_t*)((SP + 16)) = X[19];
    X[19] = (uint64_t)(X[0]);
    fn_plt___errno_location();
    X[1] = *(uint32_t*)(X[0]);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 33, ((uint32_t)X[1]) - (33));
    if (COND_eq()) goto loc_d984;
    SET_FLAGS_SUB32(((uint32_t)X[1]), 34, ((uint32_t)X[1]) - (34));
    if (COND_eq()) goto loc_d9b0;
    X[19] = *(uint64_t*)((SP + 16));
    D[0] = D[15];
    memcpy(&D[15], (void*)((SP + 24)), 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_d984:
    *(uint64_t*)(X[0]) = 0ULL;
    X[1] = (uint64_t)(X[19]);
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 496);
    fn_d86c();
    D[15] = 1.0;
loc_d99c:
    X[19] = *(uint64_t*)((SP + 16));
    D[0] = D[15];
    memcpy(&D[15], (void*)((SP + 24)), 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_d9b0:
    *(uint64_t*)(X[0]) = 0ULL;
    X[1] = (uint64_t)(X[19]);
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 528);
    fn_d86c();
    D[15] = 1.0;
    goto loc_d99c;
}

/* Function isclvar at 0xd9cc */
void fn_d9cc(void) {
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    X[19] = (uint64_t)(X[0]);
    fn_plt___ctype_b_loc();
    X[4] = *(uint64_t*)(X[0]);
    X[1] = *(uint8_t*)(X[19]);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 95, ((uint32_t)X[1]) - (95));
    X[0] = (X[1] & 0xffULL) << 1;
    X[2] = *(uint16_t*)((X[4] + X[0]));
    X[0] = (uint32_t)(((uint32_t)X[2]) & 1024);
    if (COND_ne()) SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    else { flag_N = (0 >> 3)&1; flag_Z = (0 >> 2)&1; flag_C = (0 >> 1)&1; flag_V = 0&1; }
    if (COND_eq()) goto loc_da2c;
    if (((uint32_t)X[1]) == 0) goto loc_da2c;
    X[3] = (uint64_t)(X[19]);
    goto loc_da10;
loc_da0c:
    X[2] = *(uint16_t*)((X[4] + X[2]));
loc_da10:
    X[2] = (uint32_t)(((uint32_t)X[2]) & 8);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 95, ((uint32_t)X[1]) - (95));
    if (COND_ne()) SET_FLAGS_SUB32(((uint32_t)X[2]), 0, ((uint32_t)X[2]) - (0));
    else { flag_N = (0 >> 3)&1; flag_Z = (0 >> 2)&1; flag_C = (0 >> 1)&1; flag_V = 0&1; }
    if (COND_eq()) goto loc_da3c;
    X[3] += 1;
    X[1] = *(uint8_t*)(X[3]);
    X[2] = (X[1] & 0xffULL) << 1;
    if (((uint32_t)X[1]) != 0) goto loc_da0c;
loc_da2c:
    X[19] = *(uint64_t*)((SP + 16));
    X[0] = (uint32_t)(0);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_da3c:
    SET_FLAGS_SUB32(((uint32_t)X[1]), 61, ((uint32_t)X[1]) - (61));
    if (COND_eq()) SET_FLAGS_SUB64(X[19], X[3], X[19] - (X[3]));
    else { flag_N = (2 >> 3)&1; flag_Z = (2 >> 2)&1; flag_C = (2 >> 1)&1; flag_V = 2&1; }
    X[19] = *(uint64_t*)((SP + 16));
    X[0] = (uint32_t)(COND_cc() ? 1 : 0);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
    /* nop */
    /* nop */
    /* nop */
}

/* Function is_valid_number at 0xda60 */
void fn_da60(void) {
    SP += -96;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint64_t)(X[0]);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    X[23] = (uint64_t)(X[2]);
    X[24] = (uint32_t)(((uint32_t)X[1]) & 255);
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    X[26] = (uint64_t)(X[3]);
    if (X[2] == 0) goto loc_da90;
    *(uint8_t*)(X[2]) = 0;
loc_da90:
    fn_plt___ctype_b_loc();
    X[25] = (uint64_t)(X[0]);
    X[20] = *(uint8_t*)(X[19]);
    X[22] = *(uint64_t*)(X[25]);
    X[0] = (X[20] & 0xffULL) << 1;
    X[21] = *(uint16_t*)((X[22] + X[0]));
    if (((((uint32_t)X[21]) >> 13) & 1) == 0) goto loc_dabc;
loc_daac:
    X[19] += 1;
    X[20] = *(uint8_t*)(X[19]);
    X[1] = (X[20] & 0xffULL) << 1;
    X[21] = *(uint16_t*)((X[22] + X[1]));
    if (((((uint32_t)X[21]) >> 13) & 1) != 0) goto loc_daac;
loc_dabc:
    SET_FLAGS_SUB32(((uint32_t)X[20]), 48, ((uint32_t)X[20]) - (48));
    if (COND_eq()) goto loc_db64;
    X[0] = (uint32_t)(((uint32_t)X[20]) - 43);
    X[1] = (uint32_t)(253);
    SET_FLAGS_LOGIC32(((uint32_t)X[0]) & (((uint32_t)X[1])));
    if (COND_ne()) goto loc_db7c;
    X[20] = (uint64_t)(X[19] + 1);
    X[2] = (uint64_t)(3);
    X[0] = (uint64_t)(X[20]);
    X[1] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[1] + 552);
    fn_plt_strncasecmp();
    X[2] = (uint32_t)(((uint32_t)X[0]));
    X[1] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[20]);
    X[1] = (uint64_t)(X[1] + 560);
    X[20] = (uint32_t)(((uint32_t)X[2]));
    X[2] = (uint64_t)(3);
    fn_plt_strncasecmp();
    SET_FLAGS_SUB32(((uint32_t)X[20]), 0, ((uint32_t)X[20]) - (0));
    if (COND_ne()) SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    else { flag_N = (4 >> 3)&1; flag_Z = (4 >> 2)&1; flag_C = (4 >> 1)&1; flag_V = 4&1; }
    if (COND_ne()) goto loc_db2c;
    X[0] = *(uint8_t*)((X[19] + 4));
    X[1] = (X[0] & 0xffULL) << 1;
    X[1] = *(uint16_t*)((X[22] + X[1]));
    SET_FLAGS_LOGIC64(X[1] & (8192));
    if (COND_eq()) SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    else { flag_N = (4 >> 3)&1; flag_Z = (4 >> 2)&1; flag_C = (4 >> 1)&1; flag_V = 4&1; }
    if (COND_eq()) goto loc_db8c;
loc_db2c:
    X[0] = *(uint8_t*)((X[19] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 46, ((uint32_t)X[0]) - (46));
    X[0] = (X[0] & 0xffULL) << 1;
    X[0] = *(uint16_t*)((X[22] + X[0]));
    X[0] = (uint32_t)(((uint32_t)X[0]) & 2048);
    if (COND_ne()) SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    else { flag_N = (0 >> 3)&1; flag_Z = (0 >> 2)&1; flag_C = (0 >> 1)&1; flag_V = 0&1; }
    if (COND_ne()) goto loc_db8c;
loc_db48:
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[0] = (uint32_t)(0);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 96;
    return;
loc_db64:
    fn_plt___ctype_tolower_loc();
    X[0] = *(uint64_t*)(X[0]);
    X[1] = *(uint8_t*)((X[19] + 1));
    X[0] = *(uint32_t*)((X[0] + (X[1] << 2)));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 120, ((uint32_t)X[0]) - (120));
    if (COND_eq()) goto loc_db48;
loc_db7c:
    X[21] = (uint32_t)(((uint32_t)X[21]) & 2048);
    SET_FLAGS_SUB32(((uint32_t)X[20]), 46, ((uint32_t)X[20]) - (46));
    if (COND_ne()) SET_FLAGS_SUB32(((uint32_t)X[21]), 0, ((uint32_t)X[21]) - (0));
    else { flag_N = (0 >> 3)&1; flag_Z = (0 >> 2)&1; flag_C = (0 >> 1)&1; flag_V = 0&1; }
    if (COND_eq()) goto loc_db48;
loc_db8c:
    fn_plt___errno_location();
    X[20] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(SP + 88);
    X[0] = (uint64_t)(X[19]);
    *(uint64_t*)(X[20]) = 0ULL;
    fn_plt_strtod();
    X[3] = *(uint64_t*)((SP + 88));
    SET_FLAGS_SUB64(X[3], X[19], X[3] - (X[19]));
    if (COND_eq()) goto loc_db48;
    X[0] = *(uint32_t*)(X[20]);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 34, ((uint32_t)X[0]) - (34));
    if (COND_eq()) goto loc_db48;
    SET_FLAGS_FCMP(D[0], D[0]);
    if (COND_vs()) goto loc_dc34;
loc_dbc4:
    if (X[26] == 0) goto loc_dbcc;
    memcpy((void*)(X[26]), &D[0], 8);
loc_dbcc:
    X[1] = (uint64_t)(X[3]);
    X[4] = *(uint64_t*)(X[25]);
    X[0] = *(uint8_t*)(X[1]);
    X[1] += 1;
    X[2] = (X[0] & 0xffULL) << 1;
    X[2] = *(uint16_t*)((X[4] + X[2]));
    if (((((uint32_t)X[2]) >> 13) & 1) == 0) goto loc_dbfc;
loc_dbe4:
    *(uint64_t*)((SP + 88)) = X[1];
    X[3] = (uint64_t)(X[1]);
    X[0] = *(uint8_t*)(X[1]);
    X[1] += 1;
    X[2] = (X[0] & 0xffULL) << 1;
    X[2] = *(uint16_t*)((X[4] + X[2]));
    if (((((uint32_t)X[2]) >> 13) & 1) != 0) goto loc_dbe4;
loc_dbfc:
    if (X[23] == 0) goto loc_dc0c;
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    X[0] = (uint32_t)(COND_eq() ? 1 : 0);
    *(uint8_t*)(X[23]) = (uint8_t)X[0];
loc_dc0c:
    X[0] = *(uint8_t*)(X[3]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    if (COND_ne()) SET_FLAGS_SUB32(((uint32_t)X[24]), 0, ((uint32_t)X[24]) - (0));
    else { flag_N = (0 >> 3)&1; flag_Z = (0 >> 2)&1; flag_C = (0 >> 1)&1; flag_V = 0&1; }
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[0] = (uint32_t)(COND_ne() ? 1 : 0);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 96;
    return;
loc_dc34:
    X[0] = *(uint8_t*)(X[19]);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 45, ((uint32_t)X[0]) - (45));
    if (COND_ne()) goto loc_dbc4;
    D[31] = (double)0;
    D[31] = -D[31];
    (*(uint64_t*)&D[0]) = ((*(uint64_t*)&D[0]) | (*(uint64_t*)&D[31]));
    goto loc_dbc4;
}

/* Function setclvar at 0xdc50 */
void fn_dc50(void) {
    SP += -64;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[21] = (uint64_t)(X[0]);
    X[19] = (uint64_t)(X[21]);
    X[0] = *(uint8_t*)(X[0]);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 61, ((uint32_t)X[0]) - (61));
    if (COND_eq()) goto loc_dc8c;
    /* nop */
    /* nop */
    /* nop */
loc_dc80:
    X[19] += 1;
    X[2] = *(uint8_t*)(X[19]);
    SET_FLAGS_SUB32(((uint32_t)X[2]), 61, ((uint32_t)X[2]) - (61));
    if (COND_ne()) goto loc_dc80;
loc_dc8c:
    X[0] = (uint64_t)(X[19]);
    X[1] = (uint32_t)(0);
    *(uint8_t*)(X[0]) = 0;
    X[0] += 1;
    fn_ba88();
    X[20] = (uint64_t)(X[0]);
    X[3] = (uint64_t)(0x3f000);
    X[3] = *(uint64_t*)((X[3] + 3672));
    D[0] = (double)0;
    X[2] = (uint32_t)(2);
    X[1] = (uint64_t)(X[20]);
    X[0] = (uint64_t)(X[21]);
    X[3] = *(uint64_t*)(X[3]);
    fn_a684();
    X[22] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(X[20]);
    fn_b5e8();
    X[3] = (uint64_t)(SP + 56);
    X[2] = (uint64_t)(0);
    X[0] = *(uint64_t*)((X[22] + 16));
    X[1] = (uint32_t)(0);
    fn_da60();
    if (((((uint32_t)X[0]) >> 0) & 1) == 0) goto loc_dcf8;
    X[0] = *(uint32_t*)((X[22] + 32));
    memcpy(&D[31], (void*)((SP + 56)), 8);
    X[0] = (uint32_t)(((uint32_t)X[0]) | 1);
    *(uint32_t*)((X[22] + 32)) = (uint32_t)X[0];
    memcpy((void*)((X[22] + 24)), &D[31], 8);
loc_dcf8:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) != 0) goto loc_dd28;
    X[0] = (uint64_t)(X[20]);
    fn_plt_free();
    X[0] = (uint32_t)(61);
    *(uint8_t*)(X[19]) = (uint8_t)X[0];
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    return;
loc_dd28:
    X[1] = (uint64_t)(X[21]);
    X[2] = (uint64_t)(X[20]);
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 568);
    fn_plt_printf();
    X[0] = (uint64_t)(X[20]);
    fn_plt_free();
    X[0] = (uint32_t)(61);
    *(uint8_t*)(X[19]) = (uint8_t)X[0];
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    return;
    /* nop */
}

/* Function initgetrec at 0xdd60 */
void fn_dd60(void) {
    SP += -64;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    D[30] = 1.0;
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[21] = (uint64_t)(0x3f000);
    X[21] = *(uint64_t*)((X[21] + 3872));
    X[0] = *(uint64_t*)(X[21]);
    memcpy(&D[31], (void*)(X[0]), 8);
    SET_FLAGS_FCMP(D[31], D[30]);
    if (COND_gt()) goto loc_dd8c;
    goto loc_ddf8;
loc_dd8c:
    X[22] = (uint64_t)(0x40000);
    *(uint64_t*)((SP + 48)) = X[23];
    X[23] = (uint64_t)(X[22] + 1464);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint32_t)(1);
loc_dda0:
    X[0] = (uint32_t)(((uint32_t)X[20]));
    fn_bdf0();
    X[19] = (uint64_t)(X[0]);
    if (X[0] == 0) goto loc_ddcc;
    X[1] = *(uint8_t*)(X[0]);
    if (((uint32_t)X[1]) == 0) goto loc_ddcc;
    fn_d9cc();
    X[1] = (uint32_t)(((uint32_t)X[0]));
    X[0] = (uint64_t)(X[19]);
    if (((uint32_t)X[1]) == 0) goto loc_de24;
    fn_dc50();
loc_ddcc:
    X[1] = *(uint64_t*)(X[21]);
    X[20] = (uint32_t)(((uint32_t)X[20]) + 1);
    X[0] = *(uint32_t*)(X[23]);
    D[29] = (double)(int32_t)X[20];
    memcpy(&D[28], (void*)(X[1]), 8);
    X[0] = (uint32_t)(((uint32_t)X[0]) + 1);
    *(uint32_t*)((X[22] + 1464)) = (uint32_t)X[0];
    SET_FLAGS_FCMP(D[29], D[28]);
    if (COND_mi()) goto loc_dda0;
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
loc_ddf8:
    X[1] = (uint64_t)(0x40000);
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3728));
    X[2] = (uint64_t)(X[1] + 4056);
    X[3] = (uint32_t)(1);
    *(uint8_t*)((X[2] + 77)) = (uint8_t)X[3];
    X[0] = *(uint64_t*)(X[0]);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    *(uint64_t*)((X[1] + 4056)) = X[0];
    return;
loc_de24:
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3672));
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 2736);
    X[1] = *(uint64_t*)(X[1]);
    fn_a604();
    X[23] = *(uint64_t*)((SP + 48));
    X[1] = (uint64_t)(X[19]);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    fn_b5e8(); return;
    /* nop */
    /* nop */
    /* nop */
}

/* Function getrec at 0xde60 */
void fn_de60(void) {
    SP += -192;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    X[23] = (uint64_t)(0x40000);
    X[3] = (uint64_t)(X[23] + 1464);
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    *(uint64_t*)((SP + 80)) = X[27];
    *(uint64_t*)(((SP + 80)) + 8) = X[28];
    X[26] = *(uint64_t*)(X[0]);
    *(uint64_t*)((SP + 176)) = X[26];
    X[25] = *(uint32_t*)(X[1]);
    *(uint64_t*)((SP + 128)) = X[1];
    *(uint64_t*)(((SP + 128)) + 8) = X[0];
    X[0] = (uint32_t)(((uint32_t)X[2]) & 255);
    *(uint32_t*)((SP + 144)) = (uint32_t)X[0];
    X[0] = *(uint8_t*)((X[3] + 16));
    *(uint32_t*)((SP + 172)) = (uint32_t)X[25];
    if (((((uint32_t)X[0]) >> 0) & 1) != 0) goto loc_e1b4;
loc_dea8:
    X[20] = (uint64_t)(0x3f000);
    X[20] = *(uint64_t*)((X[20] + 3712));
    X[0] = *(uint32_t*)(X[20]);
    if (((uint32_t)X[0]) != 0) goto loc_e164;
    X[21] = (uint64_t)(0x3f000);
    X[21] = *(uint64_t*)((X[21] + 3872));
loc_dec0:
    X[22] = (uint64_t)(0x18000);
    X[0] = *(uint8_t*)(X[26]);
    X[22] = (uint64_t)(X[22] + 640);
    X[19] = (uint64_t)(0x3f000);
    X[19] = *(uint64_t*)((X[19] + 3728));
    *(uint32_t*)((SP + 156)) = (uint32_t)X[0];
    X[27] = (uint64_t)(0x3f000);
    X[27] = *(uint64_t*)((X[27] + 4008));
    X[24] = (uint64_t)(0x40000);
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 4040));
    *(uint8_t*)(X[26]) = 0;
    *(uint64_t*)((SP + 120)) = X[0];
    /* nop */
    /* nop */
    /* nop */
loc_df00:
    X[0] = *(uint64_t*)(X[21]);
    X[1] = *(uint32_t*)((X[23] + 1464));
    memcpy(&D[30], (void*)(X[0]), 8);
    D[31] = (double)(int32_t)X[1];
    SET_FLAGS_FCMP(D[31], D[30]);
    if (COND_mi()) goto loc_df28;
    X[0] = *(uint64_t*)(X[19]);
    X[2] = *(uint64_t*)((X[24] + 4056));
    SET_FLAGS_SUB64(X[2], X[0], X[2] - (X[0]));
    if (COND_ne()) goto loc_e1c0;
loc_df28:
    X[0] = *(uint32_t*)(X[20]);
    if (((uint32_t)X[0]) != 0) goto loc_df90;
    X[2] = *(uint64_t*)((X[24] + 4056));
    if (X[2] == 0) goto loc_dfa8;
loc_df38:
    X[28] = (uint64_t)(X[24] + 4056);
    X[1] = (uint64_t)(SP + 172);
    X[0] = (uint64_t)(SP + 176);
    X[3] = *(uint8_t*)((X[28] + 77));
    fn_cbc0();
    X[1] = *(uint8_t*)((X[28] + 77));
    if (((((uint32_t)X[1]) >> 0) & 1) == 0) goto loc_df58;
    *(uint8_t*)((X[28] + 77)) = 0;
loc_df58:
    X[28] = *(uint64_t*)((SP + 176));
    if (((uint32_t)X[0]) != 0) goto loc_e050;
    X[0] = *(uint8_t*)(X[28]);
    if (((uint32_t)X[0]) != 0) goto loc_e050;
    X[1] = *(uint64_t*)(X[19]);
    X[0] = *(uint64_t*)((X[24] + 4056));
    SET_FLAGS_SUB64(X[0], X[1], X[0] - (X[1]));
    if (COND_eq()) goto loc_df7c;
    fn_plt_fclose();
loc_df7c:
    X[0] = *(uint32_t*)((X[23] + 1464));
    *(uint64_t*)((X[24] + 4056)) = 0ULL;
    X[0] = (uint32_t)(((uint32_t)X[0]) + 1);
    *(uint32_t*)((X[23] + 1464)) = (uint32_t)X[0];
    goto loc_df00;
loc_df90:
    X[2] = (uint64_t)(0x40000);
    X[0] = (uint64_t)(X[22]);
    X[2] = *(uint64_t*)((X[2] + 1488));
    fn_plt_printf();
    X[2] = *(uint64_t*)((X[24] + 4056));
    if (X[2] != 0) goto loc_df38;
loc_dfa8:
    X[0] = *(uint32_t*)((X[23] + 1464));
    X[28] = (uint64_t)(0x40000);
    fn_bdf0();
    *(uint64_t*)((X[28] + 1488)) = X[0];
    X[26] = (uint64_t)(X[0]);
    if (X[0] == 0) goto loc_e040;
    X[3] = *(uint8_t*)(X[0]);
    if (((uint32_t)X[3]) == 0) goto loc_e040;
    fn_d9cc();
    if (((uint32_t)X[0]) != 0) goto loc_e030;
    X[3] = *(uint64_t*)(X[27]);
    X[0] = *(uint32_t*)(X[20]);
    *(uint64_t*)(X[3]) = X[26];
    if (((uint32_t)X[0]) != 0) goto loc_e13c;
loc_dfe0:
    X[0] = *(uint64_t*)((X[28] + 1488));
    X[1] = *(uint8_t*)(X[0]);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 45, ((uint32_t)X[1]) - (45));
    if (COND_ne()) goto loc_dff8;
    X[1] = *(uint8_t*)((X[0] + 1));
    if (((uint32_t)X[1]) == 0) goto loc_e150;
loc_dff8:
    X[1] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[1] + 3728);
    fn_plt_fopen();
    *(uint64_t*)((X[24] + 4056)) = X[0];
    if (X[0] == 0) goto loc_e1f4;
loc_e00c:
    X[0] = *(uint64_t*)((SP + 120));
    D[0] = (double)0;
    X[1] = (uint64_t)(X[24] + 4056);
    X[2] = (uint32_t)(1);
    X[0] = *(uint64_t*)(X[0]);
    *(uint8_t*)((X[1] + 77)) = (uint8_t)X[2];
    fn_ae40();
    X[2] = *(uint64_t*)((X[24] + 4056));
    goto loc_df38;
loc_e030:
    X[0] = (uint64_t)(X[26]);
    fn_dc50();
    /* nop */
    /* nop */
loc_e040:
    X[0] = *(uint32_t*)((X[23] + 1464));
    X[0] = (uint32_t)(((uint32_t)X[0]) + 1);
    *(uint32_t*)((X[23] + 1464)) = (uint32_t)X[0];
    goto loc_df00;
loc_e050:
    X[0] = *(uint64_t*)((SP + 144));
    memcpy((void*)((SP + 96)), &D[15], 8);
    if (((((uint32_t)X[0]) >> 0) & 1) == 0) goto loc_e0d0;
    X[19] = (uint64_t)(X[24] + 4056);
    X[0] = *(uint64_t*)((X[19] + 8));
    X[0] = *(uint64_t*)(X[0]);
    X[1] = *(uint32_t*)((X[0] + 32));
    X[1] = (uint32_t)(((uint32_t)X[1]) & 6);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 2, ((uint32_t)X[1]) - (2));
    if (COND_eq()) goto loc_e1dc;
loc_e078:
    X[1] = (uint32_t)(134);
    *(uint64_t*)((X[0] + 16)) = X[28];
    *(uint32_t*)((X[0] + 32)) = (uint32_t)X[1];
    X[3] = (uint64_t)(SP + 184);
    X[0] = (uint64_t)(X[28]);
    X[2] = (uint64_t)(0);
    X[1] = (uint32_t)(0);
    fn_da60();
    if (((((uint32_t)X[0]) >> 0) & 1) == 0) goto loc_e0bc;
    X[0] = (uint64_t)(X[24] + 4056);
    memcpy(&D[31], (void*)((SP + 184)), 8);
    X[0] = *(uint64_t*)((X[0] + 8));
    X[0] = *(uint64_t*)(X[0]);
    X[1] = *(uint32_t*)((X[0] + 32));
    memcpy((void*)((X[0] + 24)), &D[31], 8);
    X[1] = (uint32_t)(((uint32_t)X[1]) | 1);
    *(uint32_t*)((X[0] + 32)) = (uint32_t)X[1];
loc_e0bc:
    X[4] = (uint64_t)(X[24] + 4056);
    X[0] = (uint32_t)(1);
    *(uint8_t*)((X[4] + 76)) = (uint8_t)X[0];
    *(uint8_t*)((X[4] + 78)) = 0;
    fn_c920();
loc_e0d0:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3832));
    D[15] = 1.0;
    X[0] = *(uint64_t*)(X[0]);
    memcpy(&D[0], (void*)((X[0] + 24)), 8);
    D[0] = D[0] + D[15];
    fn_ae40();
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 4040));
    X[0] = *(uint64_t*)(X[0]);
    memcpy(&D[0], (void*)((X[0] + 24)), 8);
    D[0] = D[0] + D[15];
    fn_ae40();
    X[25] = *(uint32_t*)((SP + 172));
    X[1] = *(uint64_t*)((SP + 136));
    X[0] = (uint32_t)(1);
    memcpy(&D[15], (void*)((SP + 96)), 8);
    *(uint64_t*)(X[1]) = X[28];
loc_e118:
    X[1] = *(uint64_t*)((SP + 128));
    *(uint32_t*)(X[1]) = (uint32_t)X[25];
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    X[27] = *(uint64_t*)((SP + 80));
    X[28] = *(uint64_t*)(((SP + 80)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 192;
    return;
loc_e13c:
    X[1] = (uint64_t)(X[26]);
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 664);
    fn_plt_printf();
    goto loc_dfe0;
loc_e150:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3728));
    X[0] = *(uint64_t*)(X[0]);
    *(uint64_t*)((X[24] + 4056)) = X[0];
    goto loc_e00c;
loc_e164:
    X[3] = (uint64_t)(0x3f000);
    X[3] = *(uint64_t*)((X[3] + 4008));
    X[0] = (uint64_t)(0x18000);
    X[2] = (uint64_t)(0x3f000);
    X[2] = *(uint64_t*)((X[2] + 3768));
    X[0] = (uint64_t)(X[0] + 600);
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3552));
    X[21] = (uint64_t)(0x3f000);
    X[21] = *(uint64_t*)((X[21] + 3872));
    X[1] = *(uint64_t*)(X[1]);
    X[2] = *(uint64_t*)(X[2]);
    X[3] = *(uint64_t*)(X[3]);
    X[4] = *(uint64_t*)(X[21]);
    X[1] = *(uint64_t*)(X[1]);
    X[2] = *(uint64_t*)(X[2]);
    X[3] = *(uint64_t*)(X[3]);
    memcpy(&D[0], (void*)(X[4]), 8);
    fn_plt_printf();
    goto loc_dec0;
loc_e1b4:
    *(uint8_t*)((X[3] + 16)) = 0;
    fn_dd60();
    goto loc_dea8;
loc_e1c0:
    X[1] = *(uint64_t*)((SP + 176));
    X[0] = (uint32_t)(0);
    X[2] = *(uint8_t*)((SP + 156));
    *(uint8_t*)(X[1]) = (uint8_t)X[2];
    X[2] = *(uint64_t*)((SP + 136));
    *(uint64_t*)(X[2]) = X[1];
    goto loc_e118;
loc_e1dc:
    X[0] = *(uint64_t*)((X[0] + 16));
    fn_plt_free();
    X[0] = *(uint64_t*)((X[19] + 8));
    X[0] = *(uint64_t*)(X[0]);
    *(uint64_t*)((X[0] + 16)) = 0ULL;
    goto loc_e078;
loc_e1f4:
    X[1] = *(uint64_t*)((X[28] + 1488));
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 1016);
    memcpy((void*)((SP + 96)), &D[15], 8);
    fn_c6a0();
}

/* Function fldbld at 0xe208 */
void fn_e208(void) {
    SP += -128;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint64_t)(0x40000);
    X[19] = (uint64_t)(X[20] + 4056);
    X[0] = *(uint8_t*)((X[19] + 78));
    if (((((uint32_t)X[0]) >> 0) & 1) != 0) goto loc_e460;
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    X[0] = *(uint64_t*)((X[19] + 8));
    X[0] = *(uint64_t*)(X[0]);
    X[1] = *(uint32_t*)((X[0] + 32));
    if (((((uint32_t)X[1]) >> 1) & 1) == 0) goto loc_e5b4;
loc_e240:
    X[19] = *(uint64_t*)((X[0] + 16));
    X[21] = (uint64_t)(0x40000);
    X[24] = (uint64_t)(X[21] + 1464);
    X[25] = (uint64_t)(X[20] + 4056);
    X[0] = (uint64_t)(X[19]);
    fn_plt_strlen();
    X[23] = (uint64_t)(X[0]);
    X[0] = *(uint32_t*)((X[24] + 12));
    X[22] = *(uint64_t*)((X[25] + 48));
    SET_FLAGS_SUB32(((uint32_t)X[0]), ((uint32_t)X[23]), ((uint32_t)X[0]) - (((uint32_t)X[23])));
    if (COND_lt()) goto loc_e57c;
    X[0] = (uint64_t)(X[20] + 4056);
    X[0] = *(uint64_t*)((X[0] + 56));
    if (X[0] == 0) goto loc_e5ac;
loc_e278:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3808));
    X[0] = *(uint8_t*)(X[0]);
    if (((((uint32_t)X[0]) >> 0) & 1) != 0) goto loc_e46c;
    *(uint64_t*)((SP + 80)) = X[27];
    *(uint64_t*)(((SP + 80)) + 8) = X[28];
    X[27] = (uint64_t)(X[20] + 4056);
    X[23] = *(uint64_t*)((X[27] + 56));
    X[0] = (uint64_t)(X[23]);
    fn_plt_strlen();
    SET_FLAGS_SUB64(X[0], 1, X[0] - (1));
    if (COND_hi()) goto loc_e5c4;
    X[24] = *(uint8_t*)(X[23]);
    X[0] = *(uint8_t*)(X[19]);
    SET_FLAGS_SUB32(((uint32_t)X[24]), 32, ((uint32_t)X[24]) - (32));
    if (COND_eq()) goto loc_e69c;
    X[23] = (uint32_t)(0);
    if (((uint32_t)X[24]) != 0) goto loc_e5dc;
    if (((uint32_t)X[0]) == 0) goto loc_e368;
    X[26] = (uint64_t)(SP + 112);
    X[25] = (uint64_t)(X[21] + 1464);
    X[28] = (uint64_t)(8);
loc_e2cc:
    X[0] = *(uint32_t*)((X[25] + 4));
    X[23] = (uint32_t)(((uint32_t)X[23]) + 1);
    SET_FLAGS_SUB32(((uint32_t)X[0]), ((uint32_t)X[23]), ((uint32_t)X[0]) - (((uint32_t)X[23])));
    if (COND_lt()) goto loc_e7e8;
    X[0] = *(uint64_t*)((X[27] + 8));
    X[1] = *(uint64_t*)((X[0] + X[28]));
    X[0] = *(uint32_t*)((X[1] + 32));
    X[0] = (uint32_t)(((uint32_t)X[0]) & 6);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 2, ((uint32_t)X[0]) - (2));
    if (COND_eq()) goto loc_e808;
loc_e2f4:
    X[0] = (uint64_t)(X[19]);
    fn_f2a0();
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    if (COND_le()) goto loc_e8a4;
    X[5] = (int64_t)(int32_t)X[0];
    X[6] = (uint64_t)(X[19] - 1);
    X[1] = (uint64_t)(1);
loc_e310:
    X[3] = (uint64_t)(X[26] + X[1]);
    X[4] = *(uint8_t*)((X[6] + X[1]));
    SET_FLAGS_SUB64(X[1], X[5], X[1] - (X[5]));
    X[1] = (uint64_t)(X[1] + 1);
    *(uint8_t*)((X[3] + -1)) = (uint8_t)X[4];
    if (COND_ne()) goto loc_e310;
    X[0] = (uint32_t)(((uint32_t)X[0]) - 1);
    X[19] = (uint64_t)(X[19] + 1);
    X[19] = (uint64_t)(X[0] + X[19]);
loc_e334:
    X[1] = *(uint64_t*)((X[27] + 8));
    *(uint8_t*)((X[26] + X[5])) = 0;
    X[0] = (uint64_t)(X[26]);
    X[24] = *(uint64_t*)((X[1] + X[28]));
    fn_b900();
    X[1] = (uint32_t)(66);
    *(uint64_t*)((X[24] + 16)) = X[0];
    X[0] = *(uint64_t*)((X[27] + 8));
    X[0] = *(uint64_t*)((X[0] + X[28]));
    X[28] = (uint64_t)(X[28] + 8);
    *(uint32_t*)((X[0] + 32)) = (uint32_t)X[1];
    X[0] = *(uint8_t*)(X[19]);
    if (((uint32_t)X[0]) != 0) goto loc_e2cc;
loc_e368:
    *(uint8_t*)(X[22]) = 0;
    X[27] = *(uint64_t*)((SP + 80));
    X[28] = *(uint64_t*)(((SP + 80)) + 8);
    goto loc_e4f8;
loc_e374:
    X[24] = (uint64_t)(X[20] + 4056);
    X[0] = (uint32_t)(1);
    X[26] = (uint64_t)(SP + 112);
    X[22] = (uint64_t)(8);
    X[21] = (uint32_t)(1);
    *(uint32_t*)((X[24] + 72)) = (uint32_t)X[23];
    *(uint8_t*)((X[24] + 78)) = (uint8_t)X[0];
    if (((uint32_t)X[23]) == 0) goto loc_e3e8;
    /* nop */
    /* nop */
    /* nop */
loc_e3a0:
    X[0] = *(uint64_t*)((X[24] + 8));
    X[3] = (uint64_t)(X[26]);
    X[2] = (uint64_t)(0);
    X[1] = (uint32_t)(0);
    X[19] = *(uint64_t*)((X[0] + X[22]));
    X[0] = *(uint64_t*)((X[19] + 16));
    fn_da60();
    if (((((uint32_t)X[0]) >> 0) & 1) == 0) goto loc_e3d4;
    X[0] = *(uint32_t*)((X[19] + 32));
    memcpy(&D[31], (void*)((SP + 112)), 8);
    X[0] = (uint32_t)(((uint32_t)X[0]) | 1);
    *(uint32_t*)((X[19] + 32)) = (uint32_t)X[0];
    memcpy((void*)((X[19] + 24)), &D[31], 8);
loc_e3d4:
    X[23] = *(uint32_t*)((X[24] + 72));
    X[21] = (uint32_t)(((uint32_t)X[21]) + 1);
    X[22] = (uint64_t)(X[22] + 8);
    SET_FLAGS_SUB32(((uint32_t)X[23]), ((uint32_t)X[21]), ((uint32_t)X[23]) - (((uint32_t)X[21])));
    if (COND_ge()) goto loc_e3a0;
loc_e3e8:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3784));
    D[0] = (double)(int32_t)X[23];
    X[20] = (uint64_t)(X[20] + 4056);
    X[0] = *(uint64_t*)(X[0]);
    fn_ae40();
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[1] = (uint32_t)(1);
    *(uint8_t*)((X[20] + 76)) = (uint8_t)X[1];
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) == 0) goto loc_e454;
    X[0] = *(uint32_t*)((X[20] + 72));
    if (((((uint32_t)X[0]) >> 31) & 1) != 0) goto loc_e454;
    X[21] = (uint64_t)(0x18000);
    X[21] = (uint64_t)(X[21] + 784);
    X[19] = (uint64_t)(0);
loc_e42c:
    X[2] = *(uint64_t*)((X[20] + 8));
    X[1] = (uint32_t)(((uint32_t)X[19]));
    X[0] = (uint64_t)(X[21]);
    X[2] = *(uint64_t*)((X[2] + (((uint64_t)(uint32_t)((uint32_t)X[19])) << 3)));
    X[19] = (uint64_t)(X[19] + 1);
    X[2] = *(uint64_t*)((X[2] + 8));
    X[3] = *(uint64_t*)(((X[2] + 8)) + 8);
    fn_plt_printf();
    X[0] = *(uint32_t*)((X[20] + 72));
    SET_FLAGS_SUB32(((uint32_t)X[0]), ((uint32_t)X[19]), ((uint32_t)X[0]) - (((uint32_t)X[19])));
    if (COND_ge()) goto loc_e42c;
loc_e454:
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
loc_e460:
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 128;
    return;
loc_e46c:
    X[0] = *(uint8_t*)(X[19]);
    X[23] = (uint32_t)(0);
    if (((uint32_t)X[0]) == 0) goto loc_e4f4;
    X[25] = (uint64_t)(X[20] + 4056);
    *(uint64_t*)((SP + 80)) = X[27];
    *(uint64_t*)(((SP + 80)) + 8) = X[28];
    X[27] = (uint64_t)(X[21] + 1464);
    X[24] = (uint64_t)(8);
    X[26] = (uint32_t)(70);
loc_e48c:
    X[0] = *(uint32_t*)((X[27] + 4));
    X[23] = (uint32_t)(((uint32_t)X[23]) + 1);
    SET_FLAGS_SUB32(((uint32_t)X[0]), ((uint32_t)X[23]), ((uint32_t)X[0]) - (((uint32_t)X[23])));
    if (COND_lt()) goto loc_e7b0;
    X[0] = *(uint64_t*)((X[25] + 8));
    X[0] = *(uint64_t*)((X[0] + X[24]));
    X[1] = *(uint32_t*)((X[0] + 32));
    X[1] = (uint32_t)(((uint32_t)X[1]) & 6);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 2, ((uint32_t)X[1]) - (2));
    if (COND_eq()) goto loc_e7d0;
loc_e4b4:
    *(uint64_t*)((X[0] + 16)) = X[22];
    *(uint32_t*)((X[0] + 32)) = (uint32_t)X[26];
    X[1] = *(uint8_t*)(X[19]);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 34, ((uint32_t)X[1]) - (34));
    if (COND_ne()) goto loc_e4d4;
    goto loc_e750;
loc_e4cc:
    *(uint8_t*)(X[22]) = (uint8_t)X[1];
    X[22] += 1;
    X[19] += 1;
    X[1] = *(uint8_t*)(X[19]);
loc_e4d4:
    SET_FLAGS_SUB32(((uint32_t)X[1]), 44, ((uint32_t)X[1]) - (44));
    if (COND_ne()) SET_FLAGS_SUB32(((uint32_t)X[1]), 0, ((uint32_t)X[1]) - (0));
    else { flag_N = (4 >> 3)&1; flag_Z = (4 >> 2)&1; flag_C = (4 >> 1)&1; flag_V = 4&1; }
    if (COND_ne()) goto loc_e4cc;
loc_e4e0:
    *(uint8_t*)(X[22]) = 0;
    X[22] += 1;
    X[24] = (uint64_t)(X[24] + 8);
    X[0] = *(uint8_t*)(X[19]);
    X[19] += 1;
    if (((uint32_t)X[0]) != 0) goto loc_e48c;
    X[27] = *(uint64_t*)((SP + 80));
    X[28] = *(uint64_t*)(((SP + 80)) + 8);
loc_e4f4:
    *(uint8_t*)(X[22]) = 0;
loc_e4f8:
    X[21] = (uint64_t)(X[21] + 1464);
    X[0] = *(uint32_t*)((X[21] + 4));
    SET_FLAGS_SUB32(((uint32_t)X[0]), ((uint32_t)X[23]), ((uint32_t)X[0]) - (((uint32_t)X[23])));
    if (COND_lt()) goto loc_e8c8;
    X[24] = (uint64_t)(X[20] + 4056);
    X[19] = (uint32_t)(((uint32_t)X[23]) + 1);
    X[0] = *(uint32_t*)((X[24] + 72));
    SET_FLAGS_SUB32(((uint32_t)X[19]), ((uint32_t)X[0]), ((uint32_t)X[19]) - (((uint32_t)X[0])));
    if (COND_gt()) goto loc_e374;
    X[22] = (uint32_t)(((uint32_t)X[0]) - 1);
    X[0] = (int64_t)(int32_t)X[23];
    X[22] = (uint32_t)(((uint32_t)X[22]) - ((uint32_t)X[23]));
    X[0] = (uint64_t)(X[0] + 2);
    X[22] = (uint64_t)(X[22] + X[0]);
    X[19] = (X[19] & 0xffffffffULL) << 3;
    X[26] = (uint64_t)(X[24] + 16);
    X[25] = (uint32_t)(70);
    X[22] = (uint64_t)(X[22] << 3);
    goto loc_e558;
loc_e544:
    X[19] = (uint64_t)(X[19] + 8);
    *(uint64_t*)((X[21] + 16)) = X[26];
    *(uint32_t*)((X[21] + 32)) = (uint32_t)X[25];
    SET_FLAGS_SUB64(X[19], X[22], X[19] - (X[22]));
    if (COND_eq()) goto loc_e374;
loc_e558:
    X[0] = *(uint64_t*)((X[24] + 8));
    X[21] = *(uint64_t*)((X[0] + X[19]));
    X[1] = *(uint32_t*)((X[21] + 32));
    X[1] = (uint32_t)(((uint32_t)X[1]) & 6);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 2, ((uint32_t)X[1]) - (2));
    if (COND_ne()) goto loc_e544;
    X[0] = *(uint64_t*)((X[21] + 16));
    fn_plt_free();
    goto loc_e544;
loc_e57c:
    X[0] = (uint64_t)(X[22]);
    fn_plt_free();
    X[0] = (uint32_t)(((uint32_t)X[23]) + 2);
    X[0] = (int64_t)(int32_t)X[0];
    fn_plt_malloc();
    *(uint64_t*)((X[25] + 48)) = X[0];
    X[22] = (uint64_t)(X[0]);
    if (X[0] == 0) goto loc_e8b4;
    X[0] = (uint64_t)(X[20] + 4056);
    *(uint32_t*)((X[24] + 12)) = (uint32_t)X[23];
    X[0] = *(uint64_t*)((X[0] + 56));
    if (X[0] != 0) goto loc_e278;
loc_e5ac:
    fn_c920();
    goto loc_e278;
loc_e5b4:
    fn_b8e0();
    X[0] = *(uint64_t*)((X[19] + 8));
    X[0] = *(uint64_t*)(X[0]);
    goto loc_e240;
loc_e5c4:
    X[1] = (uint64_t)(X[23]);
    X[0] = (uint64_t)(X[19]);
    fn_d2c8();
    X[23] = (uint32_t)(((uint32_t)X[0]));
    X[27] = *(uint64_t*)((SP + 80));
    X[28] = *(uint64_t*)(((SP + 80)) + 8);
    goto loc_e4f8;
loc_e5dc:
    if (((uint32_t)X[0]) == 0) goto loc_e8ac;
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3552));
    X[25] = (uint32_t)(10);
    X[3] = (uint64_t)(X[21] + 1464);
    X[26] = (uint64_t)(8);
    X[28] = (uint32_t)(70);
    X[0] = *(uint64_t*)(X[0]);
    X[0] = *(uint64_t*)(X[0]);
    X[0] = *(uint8_t*)(X[0]);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    X[25] = (uint32_t)(COND_ne() ? 0U : ((uint32_t)X[25]));
loc_e60c:
    X[0] = *(uint32_t*)((X[3] + 4));
    X[23] = (uint32_t)(((uint32_t)X[23]) + 1);
    SET_FLAGS_SUB32(((uint32_t)X[0]), ((uint32_t)X[23]), ((uint32_t)X[0]) - (((uint32_t)X[23])));
    if (COND_lt()) goto loc_e870;
loc_e61c:
    X[0] = *(uint64_t*)((X[27] + 8));
    X[0] = *(uint64_t*)((X[0] + X[26]));
    X[1] = *(uint32_t*)((X[0] + 32));
    X[1] = (uint32_t)(((uint32_t)X[1]) & 6);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 2, ((uint32_t)X[1]) - (2));
    if (COND_eq()) goto loc_e884;
loc_e634:
    *(uint64_t*)((X[0] + 16)) = X[22];
    *(uint32_t*)((X[0] + 32)) = (uint32_t)X[28];
    X[1] = *(uint8_t*)(X[19]);
    SET_FLAGS_SUB32(((uint32_t)X[24]), ((uint32_t)X[1]), ((uint32_t)X[24]) - (((uint32_t)X[1])));
    if (COND_ne()) goto loc_e65c;
    goto loc_e864;
loc_e64c:
    *(uint8_t*)((X[22] + -1)) = (uint8_t)X[1];
    X[1] = *(uint8_t*)((X[0] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[1]), ((uint32_t)X[24]), ((uint32_t)X[1]) - (((uint32_t)X[24])));
    if (COND_eq()) goto loc_e864;
loc_e65c:
    SET_FLAGS_SUB32(((uint32_t)X[1]), 0, ((uint32_t)X[1]) - (0));
    X[0] = (uint64_t)(X[19]);
    X[2] = (uint64_t)(X[22]);
    X[19] = (uint64_t)(X[19] + 1);
    if (COND_ne()) SET_FLAGS_SUB32(((uint32_t)X[1]), ((uint32_t)X[25]), ((uint32_t)X[1]) - (((uint32_t)X[25])));
    else { flag_N = (4 >> 3)&1; flag_Z = (4 >> 2)&1; flag_C = (4 >> 1)&1; flag_V = 4&1; }
    X[22] = (uint64_t)(X[22] + 1);
    if (COND_ne()) goto loc_e64c;
loc_e678:
    X[22] = (uint64_t)(X[2]);
    X[19] = (uint64_t)(X[0]);
    X[26] = (uint64_t)(X[26] + 8);
    *(uint8_t*)(X[22]) = 0;
    X[22] += 1;
    X[0] = *(uint8_t*)(X[19]);
    X[19] += 1;
    if (((uint32_t)X[0]) != 0) goto loc_e60c;
    *(uint8_t*)((X[2] + 1)) = 0;
    X[27] = *(uint64_t*)((SP + 80));
    X[28] = *(uint64_t*)(((SP + 80)) + 8);
    goto loc_e4f8;
loc_e69c:
    X[26] = (uint64_t)(X[21] + 1464);
    X[23] = (uint32_t)(0);
    X[25] = (uint32_t)(70);
loc_e6a8:
    X[1] = *(uint8_t*)(X[19]);
    X[0] = (uint32_t)(((uint32_t)X[1]) - 9);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 32, ((uint32_t)X[1]) - (32));
    X[0] = (uint32_t)(((uint32_t)X[0]) & 255);
    if (COND_ne()) SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    else { flag_N = (0 >> 3)&1; flag_Z = (0 >> 2)&1; flag_C = (0 >> 1)&1; flag_V = 0&1; }
    if (COND_hi()) goto loc_e6dc;
loc_e6c0:
    X[1] = *(uint8_t*)((X[19] + 1));
    X[19] = (uint64_t)(X[19] + 1);
    X[0] = (uint32_t)(((uint32_t)X[1]) - 9);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 32, ((uint32_t)X[1]) - (32));
    X[0] = (uint32_t)(((uint32_t)X[0]) & 255);
    if (COND_ne()) SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    else { flag_N = (0 >> 3)&1; flag_Z = (0 >> 2)&1; flag_C = (0 >> 1)&1; flag_V = 0&1; }
    if (COND_ls()) goto loc_e6c0;
loc_e6dc:
    if (((uint32_t)X[1]) == 0) goto loc_e368;
    X[0] = *(uint32_t*)((X[26] + 4));
    X[23] = (uint32_t)(((uint32_t)X[23]) + 1);
    SET_FLAGS_SUB32(((uint32_t)X[0]), ((uint32_t)X[23]), ((uint32_t)X[0]) - (((uint32_t)X[23])));
    if (COND_lt()) goto loc_e828;
    X[0] = *(uint64_t*)((X[27] + 8));
    X[24] = (X[23] & 0xffffffffULL) << 3;
    X[0] = *(uint64_t*)((X[0] + X[24]));
    X[1] = *(uint32_t*)((X[0] + 32));
    X[1] = (uint32_t)(((uint32_t)X[1]) & 6);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 2, ((uint32_t)X[1]) - (2));
    if (COND_eq()) goto loc_e84c;
loc_e70c:
    *(uint64_t*)((X[0] + 16)) = X[22];
    *(uint32_t*)((X[0] + 32)) = (uint32_t)X[25];
    /* nop */
    /* nop */
    /* nop */
loc_e720:
    X[0] = *(uint8_t*)(X[19]);
    X[19] += 1;
    X[2] = (uint64_t)(X[22]);
    *(uint8_t*)(X[22]) = (uint8_t)X[0];
    X[22] += 1;
    X[1] = *(uint8_t*)(X[19]);
    tmp_res = ((uint32_t)X[1]) & (4294967263);
    X[0] = (uint32_t)(tmp_res);
    SET_FLAGS_LOGIC32(tmp_res);
    X[1] = (uint32_t)(((uint32_t)X[1]) - 9);
    X[1] = (uint32_t)(((uint32_t)X[1]) & 255);
    if (COND_ne()) SET_FLAGS_SUB32(((uint32_t)X[1]), 1, ((uint32_t)X[1]) - (1));
    else { flag_N = (0 >> 3)&1; flag_Z = (0 >> 2)&1; flag_C = (0 >> 1)&1; flag_V = 0&1; }
    if (COND_hi()) goto loc_e720;
    *(uint8_t*)(X[22]) = 0;
    X[22] = (uint64_t)(X[2] + 2);
    goto loc_e6a8;
loc_e750:
    X[1] = *(uint8_t*)((X[19] + 1));
    X[19] = (uint64_t)(X[19] + 1);
    if (((uint32_t)X[1]) == 0) goto loc_e4e0;
    X[2] = (uint64_t)(X[22]);
    X[22] = (uint64_t)(X[22] + 1);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 34, ((uint32_t)X[1]) - (34));
    if (COND_eq()) goto loc_e78c;
loc_e76c:
    X[19] = (uint64_t)(X[19] + 1);
loc_e770:
    *(uint8_t*)((X[22] + -1)) = (uint8_t)X[1];
    X[1] = *(uint8_t*)(X[19]);
    if (((uint32_t)X[1]) == 0) goto loc_e4e0;
    X[2] = (uint64_t)(X[22]);
    X[22] = (uint64_t)(X[22] + 1);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 34, ((uint32_t)X[1]) - (34));
    if (COND_ne()) goto loc_e76c;
loc_e78c:
    X[0] = *(uint8_t*)((X[19] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 34, ((uint32_t)X[0]) - (34));
    if (COND_eq()) goto loc_e820;
    SET_FLAGS_SUB32(((uint32_t)X[0]), 44, ((uint32_t)X[0]) - (44));
    if (COND_ne()) SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    else { flag_N = (4 >> 3)&1; flag_Z = (4 >> 2)&1; flag_C = (4 >> 1)&1; flag_V = 4&1; }
    if (COND_ne()) goto loc_e76c;
    X[19] = (uint64_t)(X[19] + 1);
    X[22] = (uint64_t)(X[2]);
    goto loc_e4e0;
loc_e7b0:
    X[0] = (uint32_t)(((uint32_t)X[23]));
    fn_cf6c();
    X[0] = *(uint64_t*)((X[25] + 8));
    X[0] = *(uint64_t*)((X[0] + X[24]));
    X[1] = *(uint32_t*)((X[0] + 32));
    X[1] = (uint32_t)(((uint32_t)X[1]) & 6);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 2, ((uint32_t)X[1]) - (2));
    if (COND_ne()) goto loc_e4b4;
loc_e7d0:
    X[0] = *(uint64_t*)((X[0] + 16));
    fn_plt_free();
    X[0] = *(uint64_t*)((X[25] + 8));
    X[0] = *(uint64_t*)((X[0] + X[24]));
    *(uint64_t*)((X[0] + 16)) = 0ULL;
    goto loc_e4b4;
loc_e7e8:
    X[0] = (uint32_t)(((uint32_t)X[23]));
    fn_cf6c();
    X[0] = *(uint64_t*)((X[27] + 8));
    X[1] = *(uint64_t*)((X[0] + X[28]));
    X[0] = *(uint32_t*)((X[1] + 32));
    X[0] = (uint32_t)(((uint32_t)X[0]) & 6);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 2, ((uint32_t)X[0]) - (2));
    if (COND_ne()) goto loc_e2f4;
loc_e808:
    X[0] = *(uint64_t*)((X[1] + 16));
    fn_plt_free();
    X[0] = *(uint64_t*)((X[27] + 8));
    X[0] = *(uint64_t*)((X[0] + X[28]));
    *(uint64_t*)((X[0] + 16)) = 0ULL;
    goto loc_e2f4;
loc_e820:
    X[19] = (uint64_t)(X[19] + 2);
    goto loc_e770;
loc_e828:
    X[0] = (uint32_t)(((uint32_t)X[23]));
    fn_cf6c();
    X[0] = *(uint64_t*)((X[27] + 8));
    X[24] = (X[23] & 0xffffffffULL) << 3;
    X[0] = *(uint64_t*)((X[0] + X[24]));
    X[1] = *(uint32_t*)((X[0] + 32));
    X[1] = (uint32_t)(((uint32_t)X[1]) & 6);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 2, ((uint32_t)X[1]) - (2));
    if (COND_ne()) goto loc_e70c;
loc_e84c:
    X[0] = *(uint64_t*)((X[0] + 16));
    fn_plt_free();
    X[0] = *(uint64_t*)((X[27] + 8));
    X[0] = *(uint64_t*)((X[0] + X[24]));
    *(uint64_t*)((X[0] + 16)) = 0ULL;
    goto loc_e70c;
loc_e864:
    X[2] = (uint64_t)(X[22]);
    X[0] = (uint64_t)(X[19]);
    goto loc_e678;
loc_e870:
    X[0] = (uint32_t)(((uint32_t)X[23]));
    *(uint64_t*)((SP + 104)) = X[3];
    fn_cf6c();
    X[3] = *(uint64_t*)((SP + 104));
    goto loc_e61c;
loc_e884:
    X[0] = *(uint64_t*)((X[0] + 16));
    *(uint64_t*)((SP + 104)) = X[3];
    fn_plt_free();
    X[0] = *(uint64_t*)((X[27] + 8));
    X[3] = *(uint64_t*)((SP + 104));
    X[0] = *(uint64_t*)((X[0] + X[26]));
    *(uint64_t*)((X[0] + 16)) = 0ULL;
    goto loc_e634;
loc_e8a4:
    X[5] = (uint64_t)(0);
    goto loc_e334;
loc_e8ac:
    X[27] = *(uint64_t*)((SP + 80));
    X[28] = *(uint64_t*)(((SP + 80)) + 8);
    goto loc_e4f8;
loc_e8b4:
    X[0] = (uint64_t)(0x18000);
    X[1] = (uint32_t)(((uint32_t)X[23]));
    X[0] = (uint64_t)(X[0] + 688);
    *(uint64_t*)((SP + 80)) = X[27];
    *(uint64_t*)(((SP + 80)) + 8) = X[28];
    fn_c6a0();
loc_e8c8:
    X[0] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[19]);
    X[0] = (uint64_t)(X[0] + 728);
    *(uint64_t*)((SP + 80)) = X[27];
    *(uint64_t*)(((SP + 80)) + 8) = X[28];
    fn_c6a0();
    /* nop */
}

/* Function nullproc at 0xe8e0 */
void fn_e8e0(void) {
    X[0] = (uint64_t)(0);
    return;
}

/* Function nawk_convert at 0xe8e8 */
void fn_e8e8(void) {
    SP += -96;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[3] = (uint64_t)(0x3f000);
    X[3] = *(uint64_t*)((X[3] + 3720));
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    X[21] = *(uint64_t*)(X[3]);
    SET_FLAGS_SUB64(X[21], 1, X[21] - (1));
    if (COND_eq()) goto loc_e9d0;
    X[22] = (uint64_t)(X[2]);
    *(uint64_t*)((SP + 64)) = X[25];
    X[25] = (uint64_t)(X[0]);
    fn_plt_strlen();
    X[1] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[25]);
    X[23] = (uint64_t)(SP + 92);
    X[19] = (uint64_t)(X[25]);
    X[1] = (uint64_t)(X[1] * X[21]);
    X[1] = (uint64_t)(X[1] + 1);
    fn_b940();
    X[2] = (uint64_t)(0);
    X[24] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(0);
    X[0] = (uint64_t)(0);
    fn_plt_mbtowc();
    X[20] = (uint64_t)(X[24]);
    X[1] = (uint32_t)(0);
    X[0] = (uint64_t)(0);
    fn_plt_wctomb();
    goto loc_e98c;
loc_e964:
    X[0] = *(uint32_t*)((SP + 92));
    X[19] = (uint64_t)(X[19] + X[1]);
    X[0] = (uint64_t)((wint_t(*)(wint_t))X[22])((wint_t)X[0]);
    X[1] = (uint32_t)(((uint32_t)X[0]));
    X[0] = (uint64_t)(X[20]);
    fn_plt_wctomb();
    X[1] = (int64_t)(int32_t)X[0];
    SET_FLAGS_ADD32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) + (1));
    if (COND_eq()) goto loc_ea10;
    X[20] = (uint64_t)(X[20] + X[1]);
loc_e98c:
    X[1] = (uint64_t)(X[19]);
    X[2] = (uint64_t)(X[21]);
    X[0] = (uint64_t)(X[23]);
    fn_plt_mbtowc();
    X[1] = (int64_t)(int32_t)X[0];
    X[0] = (uint64_t)(X[1] - 1);
    SET_FLAGS_ADD64(X[0], 4, X[0] + (4));
    if (COND_ls()) goto loc_e964;
    *(uint8_t*)(X[20]) = 0;
    if (X[1] != 0) goto loc_ea20;
    X[25] = *(uint64_t*)((SP + 64));
loc_e9b8:
    X[0] = (uint64_t)(X[24]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 96;
    return;
loc_e9d0:
    X[20] = (uint64_t)(X[1]);
    fn_b900();
    X[24] = (uint64_t)(X[0]);
    X[0] = *(uint8_t*)(X[0]);
    if (((uint32_t)X[0]) == 0) goto loc_e9b8;
    X[19] = (uint64_t)(X[24]);
loc_e9e8:
    X[0] = (uint64_t)((int(*)(int))X[20])((int)X[0]);
    *(uint8_t*)(X[19]) = (uint8_t)X[0];
    X[19] += 1;
    X[0] = *(uint8_t*)(X[19]);
    if (((uint32_t)X[0]) != 0) goto loc_e9e8;
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[0] = (uint64_t)(X[24]);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 96;
    return;
loc_ea10:
    X[0] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[25]);
    X[0] = (uint64_t)(X[0] + 808);
    fn_c6a0();
loc_ea20:
    X[0] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[25]);
    X[0] = (uint64_t)(X[0] + 840);
    fn_c6a0();
}

/* Function openfile.part.0 at 0xea30 */
void fn_ea30(void) {
    SP += -96;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    X[24] = (uint64_t)(0x41000);
    *(uint64_t*)((SP + 80)) = X[27];
    X[27] = *(uint64_t*)((X[24] + 40));
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[21] = (uint32_t)(((uint32_t)X[0]));
    X[22] = (uint64_t)(X[1]);
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    X[0] = (uint64_t)(X[24] + 40);
    X[25] = (uint64_t)(X[2]);
    if (X[27] == 0) goto loc_ecf8;
    X[26] = *(uint64_t*)((X[0] + 8));
    X[20] = (uint64_t)(0);
    X[23] = (uint64_t)(X[26]);
    X[19] = (uint64_t)(X[26]);
    goto loc_ea94;
loc_ea7c:
    SET_FLAGS_SUB32(((uint32_t)X[21]), 14, ((uint32_t)X[21]) - (14));
    if (COND_eq()) goto loc_eac4;
loc_ea84:
    X[20] = (uint64_t)(X[20] + 1);
    X[19] = (uint64_t)(X[19] + 24);
    SET_FLAGS_SUB64(X[20], X[27], X[20] - (X[27]));
    if (COND_eq()) goto loc_eaec;
loc_ea94:
    X[1] = *(uint64_t*)((X[19] + 8));
    if (X[1] == 0) goto loc_ea84;
    X[0] = (uint64_t)(X[22]);
    fn_plt_strcmp();
    if (((uint32_t)X[0]) != 0) goto loc_ea84;
    X[0] = *(uint32_t*)((X[19] + 16));
    SET_FLAGS_SUB32(((uint32_t)X[0]), ((uint32_t)X[21]), ((uint32_t)X[0]) - (((uint32_t)X[21])));
    if (COND_eq()) goto loc_eac4;
    SET_FLAGS_SUB32(((uint32_t)X[21]), 283, ((uint32_t)X[21]) - (283));
    if (COND_ne()) goto loc_ea7c;
    SET_FLAGS_SUB32(((uint32_t)X[0]), 286, ((uint32_t)X[0]) - (286));
    if (COND_ne()) goto loc_ea84;
loc_eac4:
    if (X[25] == 0) goto loc_eacc;
    *(uint8_t*)(X[25]) = 0;
loc_eacc:
    X[0] = *(uint64_t*)(X[19]);
loc_ead0:
    X[27] = *(uint64_t*)((SP + 80));
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 96;
    return;
loc_eaec:
    SET_FLAGS_SUB32(((uint32_t)X[21]), 14, ((uint32_t)X[21]) - (14));
    if (COND_eq()) goto loc_ec04;
    X[19] = (uint64_t)(0);
    goto loc_eb0c;
loc_eafc:
    X[19] = (uint64_t)(X[19] + 1);
    X[23] = (uint64_t)(X[23] + 24);
    SET_FLAGS_SUB64(X[19], X[27], X[19] - (X[27]));
    if (COND_eq()) goto loc_ec24;
loc_eb0c:
    X[0] = *(uint64_t*)(X[23]);
    if (X[0] != 0) goto loc_eafc;
    SET_FLAGS_SUB64(X[27], X[19], X[27] - (X[19]));
    if (COND_ls()) goto loc_ec24;
    X[20] = (uint64_t)(0x3f000);
    X[20] = *(uint64_t*)((X[20] + 3680));
    X[0] = *(uint64_t*)(X[20]);
    fn_plt_fflush();
    SET_FLAGS_SUB32(((uint32_t)X[21]), 286, ((uint32_t)X[21]) - (286));
    if (COND_eq()) goto loc_ec7c;
loc_eb34:
    SET_FLAGS_SUB32(((uint32_t)X[21]), 283, ((uint32_t)X[21]) - (283));
    if (COND_eq()) goto loc_ecac;
    SET_FLAGS_SUB32(((uint32_t)X[21]), 124, ((uint32_t)X[21]) - (124));
    if (COND_eq()) goto loc_ecc8;
    SET_FLAGS_SUB32(((uint32_t)X[21]), 287, ((uint32_t)X[21]) - (287));
    if (COND_eq()) goto loc_ece0;
    SET_FLAGS_SUB32(((uint32_t)X[21]), 288, ((uint32_t)X[21]) - (288));
    if (COND_ne()) goto loc_ed28;
    X[0] = *(uint8_t*)(X[22]);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 45, ((uint32_t)X[0]) - (45));
    if (COND_ne()) goto loc_ec94;
    X[0] = *(uint8_t*)((X[22] + 1));
    if (((uint32_t)X[0]) != 0) goto loc_ec94;
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3728));
    X[23] = *(uint64_t*)(X[0]);
loc_eb74:
    if (X[23] == 0) goto loc_ec04;
    X[24] = (uint64_t)(X[24] + 40);
    X[19] = (uint64_t)(X[19] + (X[19] << 1));
    X[0] = (uint64_t)(X[22]);
    X[22] = (uint64_t)(X[19] << 3);
    X[1] = *(uint64_t*)((X[24] + 8));
    X[19] = (uint64_t)(X[1] + (X[19] << 3));
    fn_b900();
    *(uint64_t*)((X[19] + 8)) = X[0];
    X[0] = *(uint64_t*)((X[24] + 8));
    X[1] = (uint64_t)(X[0] + X[22]);
    *(uint64_t*)((X[0] + X[22])) = X[23];
    *(uint32_t*)((X[1] + 16)) = (uint32_t)X[21];
    if (X[25] == 0) goto loc_ebb4;
    X[0] = (uint32_t)(1);
    *(uint8_t*)(X[25]) = (uint8_t)X[0];
loc_ebb4:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3728));
    X[0] = *(uint64_t*)(X[0]);
    SET_FLAGS_SUB64(X[23], X[0], X[23] - (X[0]));
    if (COND_eq()) goto loc_ead0;
    X[0] = *(uint64_t*)(X[20]);
    SET_FLAGS_SUB64(X[23], X[0], X[23] - (X[0]));
    if (COND_eq()) goto loc_ead0;
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3600));
    X[0] = *(uint64_t*)(X[0]);
    SET_FLAGS_SUB64(X[23], X[0], X[23] - (X[0]));
    if (COND_eq()) goto loc_ebfc;
    X[0] = (uint64_t)(X[23]);
    fn_plt_fileno();
    X[2] = (uint32_t)(1);
    X[1] = (uint32_t)(2);
    fn_plt_fcntl();
loc_ebfc:
    X[0] = (uint64_t)(X[23]);
    goto loc_ead0;
loc_ec04:
    X[27] = *(uint64_t*)((SP + 80));
    X[0] = (uint64_t)(0);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 96;
    return;
loc_ec24:
    X[27] = (uint64_t)(X[27] + 16);
    X[1] = (uint64_t)(X[27] + (X[27] << 1));
    X[1] = (uint64_t)(X[1] << 3);
loc_ec30:
    X[0] = (uint64_t)(X[26]);
    fn_plt_realloc();
    X[20] = (uint64_t)(X[0]);
    if (X[0] == 0) goto loc_ed14;
    X[0] = *(uint64_t*)((X[24] + 40));
    X[23] = (uint64_t)(X[24] + 40);
    X[2] = (uint64_t)(384);
    X[1] = (uint32_t)(0);
    X[0] = (uint64_t)(X[0] + (X[0] << 1));
    X[0] = (uint64_t)(X[20] + (X[0] << 3));
    fn_plt_memset();
    *(uint64_t*)((X[23] + 8)) = X[20];
    X[20] = (uint64_t)(0x3f000);
    X[20] = *(uint64_t*)((X[20] + 3680));
    *(uint64_t*)((X[24] + 40)) = X[27];
    X[0] = *(uint64_t*)(X[20]);
    fn_plt_fflush();
    SET_FLAGS_SUB32(((uint32_t)X[21]), 286, ((uint32_t)X[21]) - (286));
    if (COND_ne()) goto loc_eb34;
loc_ec7c:
    X[0] = (uint64_t)(X[22]);
    X[1] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[1] + 912);
    fn_plt_fopen();
    X[23] = (uint64_t)(X[0]);
    goto loc_eb74;
loc_ec94:
    X[0] = (uint64_t)(X[22]);
    X[1] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[1] + 3728);
    fn_plt_fopen();
    X[23] = (uint64_t)(X[0]);
    goto loc_eb74;
loc_ecac:
    X[0] = (uint64_t)(X[22]);
    X[1] = (uint64_t)(0x18000);
    X[21] = (uint32_t)(286);
    X[1] = (uint64_t)(X[1] + 920);
    fn_plt_fopen();
    X[23] = (uint64_t)(X[0]);
    goto loc_eb74;
loc_ecc8:
    X[0] = (uint64_t)(X[22]);
    X[1] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[1] + 912);
    fn_plt_popen();
    X[23] = (uint64_t)(X[0]);
    goto loc_eb74;
loc_ece0:
    X[0] = (uint64_t)(X[22]);
    X[1] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[1] + 3728);
    fn_plt_popen();
    X[23] = (uint64_t)(X[0]);
    goto loc_eb74;
loc_ecf8:
    SET_FLAGS_SUB32(((uint32_t)X[21]), 14, ((uint32_t)X[21]) - (14));
    if (COND_eq()) goto loc_ec04;
    X[26] = *(uint64_t*)((X[0] + 8));
    X[19] = (uint64_t)(0);
    X[1] = (uint64_t)(384);
    X[27] = (uint64_t)(16);
    goto loc_ec30;
loc_ed14:
    X[0] = (uint64_t)(0x18000);
    X[2] = (uint64_t)(X[27]);
    X[1] = (uint64_t)(X[22]);
    X[0] = (uint64_t)(X[0] + 872);
    fn_c6a0();
loc_ed28:
    X[0] = (uint64_t)(0x18000);
    X[1] = (uint32_t)(((uint32_t)X[21]));
    X[0] = (uint64_t)(X[0] + 928);
    fn_c6a0();
    /* nop */
    /* nop */
}

/* Function ipow.part.0 at 0xed40 */
void fn_ed40(void) {
    SP += -64;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    D[31] = 1.0;
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint32_t)(((uint32_t)X[0]));
    X[20] = (uint32_t)(((int32_t)(uint32_t)X[0]) >> 1);
    memcpy((void*)((SP + 56)), &D[15], 8);
    D[15] = D[0];
    if (((uint32_t)X[20]) == 0) goto loc_edc0;
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    D[30] = D[31];
    X[21] = (uint32_t)(((int32_t)(uint32_t)X[0]) >> 2);
    if (((uint32_t)X[21]) == 0) goto loc_edb4;
    X[22] = (uint32_t)(((int32_t)(uint32_t)X[0]) >> 3);
    if (((uint32_t)X[22]) == 0) goto loc_edac;
    *(uint64_t*)((SP + 48)) = X[23];
    X[23] = (uint32_t)(((int32_t)(uint32_t)X[0]) >> 4);
    if (((uint32_t)X[23]) == 0) goto loc_eda0;
    X[0] = (uint32_t)(((int32_t)(uint32_t)X[0]) >> 5);
    if (((uint32_t)X[0]) == 0) goto loc_ed98;
    fn_ed40();
    D[31] = D[0];
loc_ed98:
    if (((((uint32_t)X[23]) >> 0) & 1) != 0) goto loc_ee24;
    D[30] = D[31] * D[31];
loc_eda0:
    if (((((uint32_t)X[22]) >> 0) & 1) != 0) goto loc_ee10;
    X[23] = *(uint64_t*)((SP + 48));
    D[30] = D[30] * D[30];
loc_edac:
    if (((((uint32_t)X[21]) >> 0) & 1) != 0) goto loc_ee00;
loc_edb0:
    D[30] = D[30] * D[30];
loc_edb4:
    if (((((uint32_t)X[20]) >> 0) & 1) != 0) goto loc_edf0;
loc_edb8:
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    D[31] = D[30] * D[30];
loc_edc0:
    if (((((uint32_t)X[19]) >> 0) & 1) != 0) goto loc_edd8;
    memcpy(&D[15], (void*)((SP + 56)), 8);
    D[0] = D[31] * D[31];
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    return;
loc_edd8:
    D[15] = D[15] * D[31];
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    D[0] = D[15] * D[31];
    memcpy(&D[15], (void*)((SP + 56)), 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    return;
loc_edf0:
    D[31] = D[15] * D[30];
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    D[31] = D[31] * D[30];
    goto loc_edc0;
loc_ee00:
    D[31] = D[15] * D[30];
    D[30] = D[31] * D[30];
    if (((((uint32_t)X[20]) >> 0) & 1) != 0) goto loc_edf0;
    goto loc_edb8;
loc_ee10:
    D[31] = D[15] * D[30];
    X[23] = *(uint64_t*)((SP + 48));
    D[30] = D[31] * D[30];
    if (((((uint32_t)X[21]) >> 0) & 1) != 0) goto loc_ee00;
    goto loc_edb0;
loc_ee24:
    D[30] = D[15] * D[31];
    D[30] = D[30] * D[31];
    goto loc_eda0;
}

/* Function adjbuf at 0xee30 */
void fn_ee30(void) {
    SP += -80;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint32_t)(((uint32_t)X[2]));
    X[2] = *(uint32_t*)(X[1]);
    SET_FLAGS_SUB32(((uint32_t)X[2]), ((uint32_t)X[19]), ((uint32_t)X[2]) - (((uint32_t)X[19])));
    if (COND_lt()) goto loc_ee5c;
loc_ee4c:
    X[0] = (uint32_t)(1);
loc_ee50:
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 80;
    return;
loc_ee5c:
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[20] = (uint64_t)(X[4]);
    X[22] = (uint64_t)(X[5]);
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    X[24] = (uint64_t)(X[0]);
    X[0] = *(uint64_t*)(X[0]);
    *(uint64_t*)((SP + 64)) = X[25];
    X[25] = (uint64_t)(X[1]);
    if (((uint32_t)X[3]) == 0) goto loc_eee8;
    X[1] = (uint32_t)(((int32_t)(uint32_t)X[3]) == 0 ? 0 : (((int32_t)(uint32_t)X[19]) / ((int32_t)(uint32_t)X[3])));
    X[23] = (uint32_t)(0);
    X[1] = (uint32_t)(((uint32_t)X[19]) - ((uint32_t)X[1]) * ((uint32_t)X[3]));
    if (X[4] == 0) goto loc_ee98;
    X[23] = *(uint64_t*)(X[4]);
    X[23] = (uint32_t)(((uint32_t)X[23]) - ((uint32_t)X[0]));
loc_ee98:
    if (((uint32_t)X[1]) == 0) goto loc_eea4;
    X[3] = (uint32_t)(((uint32_t)X[3]) - ((uint32_t)X[1]));
    X[19] = (uint32_t)(((uint32_t)X[19]) + ((uint32_t)X[3]));
loc_eea4:
    X[1] = (int64_t)(int32_t)X[19];
    fn_plt_realloc();
    X[2] = (uint64_t)(0x3f000);
    X[2] = *(uint64_t*)((X[2] + 3712));
    X[21] = (uint64_t)(X[0]);
    X[0] = *(uint32_t*)(X[2]);
    if (((uint32_t)X[0]) != 0) goto loc_ef14;
loc_eec0:
    if (X[21] == 0) goto loc_ef48;
    *(uint64_t*)(X[24]) = X[21];
    *(uint32_t*)(X[25]) = (uint32_t)X[19];
    if (X[20] == 0) goto loc_ef38;
    X[25] = *(uint64_t*)((SP + 64));
    X[23] = (uint64_t)(X[21] + ((int64_t)(int32_t)((uint32_t)X[23])));
    *(uint64_t*)(X[20]) = X[23];
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    goto loc_ee4c;
loc_eee8:
    X[23] = (uint32_t)(0);
    if (X[4] == 0) goto loc_eea4;
    X[23] = *(uint64_t*)(X[4]);
    X[1] = (int64_t)(int32_t)X[19];
    X[23] = (uint32_t)(((uint32_t)X[23]) - ((uint32_t)X[0]));
    fn_plt_realloc();
    X[2] = (uint64_t)(0x3f000);
    X[2] = *(uint64_t*)((X[2] + 3712));
    X[21] = (uint64_t)(X[0]);
    X[0] = *(uint32_t*)(X[2]);
    if (((uint32_t)X[0]) == 0) goto loc_eec0;
loc_ef14:
    X[4] = *(uint64_t*)(X[24]);
    X[5] = (uint64_t)(X[21]);
    X[2] = *(uint32_t*)(X[25]);
    X[3] = (uint32_t)(((uint32_t)X[19]));
    X[1] = (uint64_t)(X[22]);
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 952);
    fn_plt_printf();
    goto loc_eec0;
loc_ef38:
    X[25] = *(uint64_t*)((SP + 64));
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    goto loc_ee4c;
loc_ef48:
    X[0] = (uint32_t)(0);
    if (X[22] != 0) goto loc_ef60;
    X[25] = *(uint64_t*)((SP + 64));
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    goto loc_ee50;
loc_ef60:
    X[0] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[22]);
    X[0] = (uint64_t)(X[0] + 992);
    fn_c6a0();
}

/* Function arg at 0xef70 */
void fn_ef70(void) {
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint64_t)(0x41000);
    X[0] = *(uint64_t*)(X[0]);
    fn_a1f0();
    X[19] = (uint32_t)(((uint32_t)X[0]));
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3712));
    X[0] = *(uint32_t*)(X[1]);
    if (((uint32_t)X[0]) != 0) goto loc_efc4;
loc_ef9c:
    X[20] = (uint64_t)(X[20] + 40);
    X[0] = *(uint64_t*)((X[20] + 16));
    X[1] = *(uint32_t*)(X[0]);
    SET_FLAGS_SUB32(((uint32_t)X[1]), ((uint32_t)X[19]), ((uint32_t)X[1]) - (((uint32_t)X[19])));
    if (COND_le()) goto loc_efe4;
    X[0] = *(uint64_t*)((X[0] + 16));
    X[0] = *(uint64_t*)((X[0] + (((int64_t)(int32_t)((uint32_t)X[19])) << 3)));
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_efc4:
    X[2] = (uint64_t)(X[20] + 40);
    X[1] = (uint32_t)(((uint32_t)X[19]));
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 1016);
    X[2] = *(uint64_t*)((X[2] + 16));
    X[2] = *(uint32_t*)(X[2]);
    fn_plt_printf();
    goto loc_ef9c;
loc_efe4:
    X[2] = *(uint64_t*)((X[0] + 8));
    X[1] = (uint32_t)(((uint32_t)X[19]) + 1);
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 1040);
    X[2] = *(uint64_t*)((X[2] + 8));
    fn_c6a0();
    /* nop */
}

/* Function getnf at 0xf000 */
void fn_f000(void) {
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3656));
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    X[19] = (uint64_t)(X[0]);
    X[0] = *(uint8_t*)(X[1]);
    if (((((uint32_t)X[0]) >> 0) & 1) == 0) goto loc_f030;
    X[0] = *(uint64_t*)(X[19]);
    X[19] = *(uint64_t*)((SP + 16));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_f030:
    fn_e208();
    X[0] = *(uint64_t*)(X[19]);
    X[19] = *(uint64_t*)((SP + 16));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
}

/* Function u8_isutf at 0xf044 */
void fn_f044(void) {
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[1] = (uint32_t)(1);
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = *(uint8_t*)(X[0]);
    if (((((uint32_t)X[20]) >> 7) & 1) == 0) goto loc_f0b8;
    X[2] = (uint64_t)(0x3f000);
    X[2] = *(uint64_t*)((X[2] + 3720));
    X[1] = (uint32_t)(1);
    X[2] = *(uint64_t*)(X[2]);
    SET_FLAGS_SUB64(X[2], 1, X[2] - (1));
    if (COND_eq()) goto loc_f0b8;
    X[19] = (uint64_t)(X[0]);
    fn_plt_strlen();
    X[1] = (uint32_t)(0);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_le()) goto loc_f0b8;
    X[2] = (uint32_t)(((uint32_t)X[20]) >> 5);
    SET_FLAGS_SUB32(((uint32_t)X[2]), 6, ((uint32_t)X[2]) - (6));
    if (COND_eq()) goto loc_f0c8;
    SET_FLAGS_SUB32(((uint32_t)X[0]), 2, ((uint32_t)X[0]) - (2));
    if (COND_eq()) goto loc_f0b8;
    X[2] = (uint32_t)(((uint32_t)X[20]) >> 4);
    SET_FLAGS_SUB32(((uint32_t)X[2]), 14, ((uint32_t)X[2]) - (14));
    if (COND_ne()) goto loc_f0e0;
    X[0] = *(uint8_t*)((X[19] + 1));
    X[0] = (uint32_t)(((uint32_t)X[0]) & 192);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 128, ((uint32_t)X[0]) - (128));
    if (COND_eq()) goto loc_f12c;
loc_f0b8:
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[0] = (uint32_t)(((uint32_t)X[1]));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_f0c8:
    X[0] = *(uint8_t*)((X[19] + 1));
    X[0] = (uint32_t)(((uint32_t)X[0]) & 192);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 128, ((uint32_t)X[0]) - (128));
    X[1] = (uint32_t)(COND_eq() ? 1 : 0);
    X[1] = (uint32_t)(((uint32_t)X[1]) << 1);
    goto loc_f0b8;
loc_f0e0:
    SET_FLAGS_SUB32(((uint32_t)X[0]), 3, ((uint32_t)X[0]) - (3));
    if (COND_eq()) goto loc_f0b8;
    X[20] = (uint32_t)(((uint32_t)X[20]) >> 3);
    SET_FLAGS_SUB32(((uint32_t)X[20]), 30, ((uint32_t)X[20]) - (30));
    if (COND_ne()) goto loc_f0b8;
    X[0] = *(uint8_t*)((X[19] + 1));
    X[0] = (uint32_t)(((uint32_t)X[0]) & 192);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 128, ((uint32_t)X[0]) - (128));
    if (COND_ne()) goto loc_f0b8;
    X[0] = *(uint8_t*)((X[19] + 2));
    X[0] = (uint32_t)(((uint32_t)X[0]) & 192);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 128, ((uint32_t)X[0]) - (128));
    if (COND_ne()) goto loc_f0b8;
    X[0] = *(uint8_t*)((X[19] + 3));
    X[0] = (uint32_t)(((uint32_t)X[0]) & 192);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 128, ((uint32_t)X[0]) - (128));
    X[1] = (uint32_t)(COND_eq() ? 1 : 0);
    X[1] = (uint32_t)(((uint32_t)X[1]) << 2);
    goto loc_f0b8;
loc_f12c:
    X[0] = *(uint8_t*)((X[19] + 2));
    X[1] = (uint32_t)(3);
    X[0] = (uint32_t)(((uint32_t)X[0]) & 192);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 128, ((uint32_t)X[0]) - (128));
    X[1] = (uint32_t)(COND_eq() ? ((uint32_t)X[1]) : 0U);
    goto loc_f0b8;
}

/* Function u8_rune at 0xf144 */
void fn_f144(void) {
    SP += -48;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint64_t)(X[0]);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[22] = (uint32_t)(1);
    X[21] = *(uint8_t*)(X[1]);
    if (((((uint32_t)X[21]) >> 7) & 1) == 0) goto loc_f1c0;
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3720));
    X[22] = (uint32_t)(1);
    X[0] = *(uint64_t*)(X[0]);
    SET_FLAGS_SUB64(X[0], 1, X[0] - (1));
    if (COND_eq()) goto loc_f1c0;
    X[19] = (uint64_t)(X[1]);
    X[0] = (uint64_t)(X[1]);
    fn_plt_strlen();
    SET_FLAGS_SUB32(((uint32_t)X[0]), ((uint32_t)X[22]), ((uint32_t)X[0]) - (((uint32_t)X[22])));
    if (COND_le()) goto loc_f1c0;
    X[1] = (uint32_t)(((uint32_t)X[21]) >> 5);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 6, ((uint32_t)X[1]) - (6));
    if (COND_eq()) goto loc_f1d8;
    SET_FLAGS_SUB32(((uint32_t)X[0]), 2, ((uint32_t)X[0]) - (2));
    if (COND_eq()) goto loc_f1c0;
    X[1] = (X[21] >> 4) & 0xffULL;
    SET_FLAGS_SUB32(((uint32_t)X[1]), 14, ((uint32_t)X[1]) - (14));
    if (COND_ne()) goto loc_f1fc;
    X[0] = *(uint8_t*)((X[19] + 1));
    X[1] = (uint32_t)(((uint32_t)X[0]) & 192);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 128, ((uint32_t)X[1]) - (128));
    if (COND_eq()) goto loc_f268;
loc_f1c0:
    *(uint32_t*)(X[20]) = (uint32_t)X[21];
    X[0] = (uint32_t)(((uint32_t)X[22]));
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_f1d8:
    X[0] = *(uint8_t*)((X[19] + 1));
    X[1] = (uint32_t)(((uint32_t)X[0]) & 192);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 128, ((uint32_t)X[1]) - (128));
    if (COND_ne()) goto loc_f1c0;
    X[21] = (X[21] & 0x1fULL) << 6;
    X[0] = (uint32_t)(((uint32_t)X[0]) & 63);
    X[21] = (uint32_t)(((uint32_t)X[21]) | ((uint32_t)X[0]));
    X[22] = (uint32_t)(2);
    goto loc_f1c0;
loc_f1fc:
    SET_FLAGS_SUB32(((uint32_t)X[0]), 3, ((uint32_t)X[0]) - (3));
    if (COND_eq()) goto loc_f1c0;
    X[0] = (X[21] >> 3) & 0xffULL;
    SET_FLAGS_SUB32(((uint32_t)X[0]), 30, ((uint32_t)X[0]) - (30));
    if (COND_ne()) goto loc_f1c0;
    X[0] = *(uint8_t*)((X[19] + 1));
    X[1] = (uint32_t)(((uint32_t)X[0]) & 192);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 128, ((uint32_t)X[1]) - (128));
    if (COND_ne()) goto loc_f1c0;
    X[1] = *(uint8_t*)((X[19] + 2));
    X[2] = (uint32_t)(((uint32_t)X[1]) & 192);
    SET_FLAGS_SUB32(((uint32_t)X[2]), 128, ((uint32_t)X[2]) - (128));
    if (COND_ne()) goto loc_f1c0;
    X[2] = *(uint8_t*)((X[19] + 3));
    X[22] = (uint32_t)(1);
    X[3] = (uint32_t)(((uint32_t)X[2]) & 192);
    SET_FLAGS_SUB32(((uint32_t)X[3]), 128, ((uint32_t)X[3]) - (128));
    if (COND_ne()) goto loc_f1c0;
    X[0] = (X[0] & 0x3fULL) << 12;
    X[21] = (X[21] & 0x7ULL) << 18;
    X[1] = (X[1] & 0x3fULL) << 6;
    X[2] = (uint32_t)(((uint32_t)X[2]) & 63);
    X[21] = (uint32_t)(((uint32_t)X[21]) | ((uint32_t)X[0]));
    X[0] = (uint32_t)(((uint32_t)X[1]) | ((uint32_t)X[2]));
    X[21] = (uint32_t)(((uint32_t)X[21]) | ((uint32_t)X[0]));
    X[22] = (uint32_t)(4);
    goto loc_f1c0;
loc_f268:
    X[1] = *(uint8_t*)((X[19] + 2));
    X[2] = (uint32_t)(((uint32_t)X[1]) & 192);
    SET_FLAGS_SUB32(((uint32_t)X[2]), 128, ((uint32_t)X[2]) - (128));
    if (COND_ne()) goto loc_f1c0;
    X[21] = (X[21] & 0xfULL) << 12;
    X[0] = (X[0] & 0x3fULL) << 6;
    X[21] = (uint32_t)(((uint32_t)X[21]) | ((uint32_t)X[0]));
    X[1] = (uint32_t)(((uint32_t)X[1]) & 63);
    X[21] = (uint32_t)(((uint32_t)X[21]) | ((uint32_t)X[1]));
    X[22] = (uint32_t)(3);
    goto loc_f1c0;
    /* nop */
    /* nop */
    /* nop */
}

/* Function u8_nextlen at 0xf2a0 */
void fn_f2a0(void) {
    SP += -16;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    fn_f044();
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    X[0] = (uint32_t)(COND_gt() ? ((uint32_t)X[0]) : (0U + 1));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 16;
    return;
    /* nop */
}

/* Function u8_strlen at 0xf2c0 */
void fn_f2c0(void) {
    SP += -64;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint64_t)(X[0]);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    fn_plt_strlen();
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    if (COND_le()) goto loc_f35c;
    X[22] = (uint32_t)(((uint32_t)X[0]));
    X[21] = (uint32_t)(0);
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3720));
    X[19] = (uint32_t)(0);
    *(uint64_t*)((SP + 48)) = X[23];
    X[23] = *(uint64_t*)(X[0]);
    goto loc_f310;
loc_f300:
    X[19] = (uint32_t)(((uint32_t)X[19]) + ((uint32_t)X[1]));
    X[21] = (uint32_t)(((uint32_t)X[21]) + 1);
    SET_FLAGS_SUB32(((uint32_t)X[22]), ((uint32_t)X[19]), ((uint32_t)X[22]) - (((uint32_t)X[19])));
    if (COND_le()) goto loc_f344;
loc_f310:
    X[2] = (uint32_t)*(int8_t*)((X[20] + ((int64_t)(int32_t)((uint32_t)X[19]))));
    X[0] = (uint64_t)(X[20] + ((int64_t)(int32_t)((uint32_t)X[19])));
    X[1] = (uint32_t)(1);
    if (((((uint32_t)X[2]) >> 31) & 1) == 0) goto loc_f300;
    SET_FLAGS_SUB64(X[23], 1, X[23] - (1));
    if (COND_eq()) goto loc_f300;
    fn_f044();
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    X[1] = (uint32_t)(COND_gt() ? ((uint32_t)X[0]) : (0U + 1));
    X[21] = (uint32_t)(((uint32_t)X[21]) + 1);
    X[19] = (uint32_t)(((uint32_t)X[19]) + ((uint32_t)X[1]));
    SET_FLAGS_SUB32(((uint32_t)X[22]), ((uint32_t)X[19]), ((uint32_t)X[22]) - (((uint32_t)X[19])));
    if (COND_gt()) goto loc_f310;
loc_f344:
    X[23] = *(uint64_t*)((SP + 48));
    X[0] = (uint32_t)(((uint32_t)X[21]));
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    return;
loc_f35c:
    X[21] = (uint32_t)(0);
    X[0] = (uint32_t)(((uint32_t)X[21]));
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    return;
    /* nop */
    /* nop */
    /* nop */
}

/* Function u8_char2byte at 0xf380 */
void fn_f380(void) {
    SP += -48;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 32)) = X[21];
    SET_FLAGS_SUB32(((uint32_t)X[1]), 0, ((uint32_t)X[1]) - (0));
    if (COND_le()) goto loc_f3d8;
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint32_t)(((uint32_t)X[1]));
    X[20] = (uint64_t)(X[0]);
    X[21] = (uint32_t)(0);
loc_f3a4:
    X[0] = (uint64_t)(X[20]);
    fn_f044();
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    X[0] = (uint32_t)(COND_gt() ? ((uint32_t)X[0]) : (0U + 1));
    tmp_a = ((uint32_t)X[19]); tmp_b = 1;
    tmp_res = tmp_a - tmp_b;
    X[19] = (uint32_t)(tmp_res);
    SET_FLAGS_SUB32(tmp_a, tmp_b, tmp_res);
    X[21] = (uint32_t)(((uint32_t)X[21]) + ((uint32_t)X[0]));
    X[20] = (uint64_t)(X[20] + ((int64_t)(int32_t)((uint32_t)X[0])));
    if (COND_ne()) goto loc_f3a4;
    X[0] = (uint32_t)(((uint32_t)X[21]));
    X[21] = *(uint64_t*)((SP + 32));
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_f3d8:
    X[21] = (uint32_t)(0);
    X[0] = (uint32_t)(((uint32_t)X[21]));
    X[21] = *(uint64_t*)((SP + 32));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
}

/* Function u8_byte2char at 0xf3ec */
void fn_f3ec(void) {
    SP += -48;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[21] = (uint32_t)(((uint32_t)X[1]));
    X[22] = (uint64_t)(X[0]);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    fn_plt_strlen();
    SET_FLAGS_SUB32(((uint32_t)X[21]), ((uint32_t)X[0]), ((uint32_t)X[21]) - (((uint32_t)X[0])));
    if (COND_gt()) goto loc_f454;
    X[20] = (uint32_t)(0);
    if (((((uint32_t)X[21]) >> 31) & 1) != 0) goto loc_f440;
    X[19] = (uint32_t)(0);
    /* nop */
loc_f420:
    X[0] = (uint64_t)(X[22] + ((int64_t)(int32_t)((uint32_t)X[19])));
    fn_f044();
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    X[20] = (uint32_t)(((uint32_t)X[20]) + 1);
    X[0] = (uint32_t)(COND_gt() ? ((uint32_t)X[0]) : (0U + 1));
    X[19] = (uint32_t)(((uint32_t)X[19]) + ((uint32_t)X[0]));
    SET_FLAGS_SUB32(((uint32_t)X[21]), ((uint32_t)X[19]), ((uint32_t)X[21]) - (((uint32_t)X[19])));
    if (COND_ge()) goto loc_f420;
loc_f440:
    X[0] = (uint32_t)(((uint32_t)X[20]));
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_f454:
    X[20] = (uint32_t)(4294967295);
    goto loc_f440;
    /* nop */
}

/* Function runetochar at 0xf460 */
void fn_f460(void) {
    X[2] = (uint64_t)(X[0]);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 127, ((uint32_t)X[1]) - (127));
    if (COND_le()) goto loc_f4c8;
    SET_FLAGS_SUB32(((uint32_t)X[1]), 2047, ((uint32_t)X[1]) - (2047));
    if (COND_le()) goto loc_f4f4;
    X[0] = (uint32_t)(1114111);
    SET_FLAGS_SUB32(((uint32_t)X[1]), ((uint32_t)X[0]), ((uint32_t)X[1]) - (((uint32_t)X[0])));
    if (COND_gt()) goto loc_f4d4;
    X[5] = (X[1] >> 6) & 0x3fULL;
    X[3] = (uint32_t)(((uint32_t)X[1]) & 63);
    X[5] = (uint32_t)(((uint32_t)X[5]) | 128);
    X[3] = (uint32_t)(((uint32_t)X[3]) | 128);
    X[0] = ((int64_t)X[1] << (64 - 12 - 8)) >> (64 - 8);
    X[4] = (uint32_t)(65535);
    SET_FLAGS_SUB32(((uint32_t)X[1]), ((uint32_t)X[4]), ((uint32_t)X[1]) - (((uint32_t)X[4])));
    if (COND_le()) goto loc_f514;
    X[0] = (uint32_t)(((uint32_t)X[0]) & 63);
    X[1] = (uint32_t)(((int32_t)(uint32_t)X[1]) >> 18);
    X[4] = (uint32_t)(((uint32_t)X[0]) | 4294967168);
    X[1] = (uint32_t)(((uint32_t)X[1]) | 4294967280);
    X[0] = (uint32_t)(4);
    *(uint8_t*)(X[2]) = (uint8_t)X[1];
    *(uint8_t*)((X[2] + 1)) = (uint8_t)X[4];
    *(uint8_t*)((X[2] + 2)) = (uint8_t)X[5];
    *(uint8_t*)((X[2] + 3)) = (uint8_t)X[3];
    return;
loc_f4c8:
    X[0] = (uint32_t)(1);
    *(uint8_t*)(X[2]) = (uint8_t)X[1];
    return;
loc_f4d4:
    X[3] = (uint32_t)(128);
    X[5] = (uint32_t)(130);
    X[1] = (uint32_t)(224);
loc_f4e0:
    X[0] = (uint32_t)(3);
    *(uint8_t*)(X[2]) = (uint8_t)X[1];
    *(uint8_t*)((X[2] + 1)) = (uint8_t)X[5];
    *(uint8_t*)((X[2] + 2)) = (uint8_t)X[3];
    return;
loc_f4f4:
    X[3] = (uint32_t)(((int32_t)(uint32_t)X[1]) >> 6);
    X[1] = (uint32_t)(((uint32_t)X[1]) & 63);
    X[3] = (uint32_t)(((uint32_t)X[3]) | 4294967232);
    X[1] = (uint32_t)(((uint32_t)X[1]) | 4294967168);
    X[0] = (uint32_t)(2);
    *(uint8_t*)(X[2]) = (uint8_t)X[3];
    *(uint8_t*)((X[2] + 1)) = (uint8_t)X[1];
    return;
loc_f514:
    X[0] = (uint32_t)(((uint32_t)X[0]) | 4294967264);
    X[1] = (uint32_t)(((uint32_t)X[0]) & 255);
    goto loc_f4e0;
}

/* Function tfree at 0xf520 */
void fn_f520(void) {
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    X[3] = *(uint32_t*)((X[0] + 32));
    *(uint64_t*)((SP + 16)) = X[19];
    X[19] = (uint64_t)(X[0]);
    X[0] = (uint32_t)(((uint32_t)X[3]) & 6);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 2, ((uint32_t)X[0]) - (2));
    if (COND_eq()) goto loc_f568;
loc_f540:
    X[0] = (uint64_t)(0x41000);
    X[0] = (uint64_t)(X[0] + 40);
    X[1] = *(uint64_t*)((X[0] + 24));
    SET_FLAGS_SUB64(X[1], X[19], X[1] - (X[19]));
    if (COND_eq()) goto loc_f5b0;
    *(uint64_t*)((X[0] + 24)) = X[19];
    *(uint64_t*)((X[19] + 48)) = X[1];
    X[19] = *(uint64_t*)((SP + 16));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_f568:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) == 0) goto loc_f5a0;
    X[1] = *(uint64_t*)((X[19] + 8));
    X[2] = *(uint64_t*)(((X[19] + 8)) + 8);
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 2472);
    SET_FLAGS_SUB64(X[1], 0, X[1] - (0));
    X[1] = (uint64_t)(COND_eq() ? X[0] : X[1]);
    SET_FLAGS_SUB64(X[2], 0, X[2] - (0));
    X[2] = (uint64_t)(COND_eq() ? X[0] : X[2]);
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 1088);
    fn_plt_printf();
loc_f5a0:
    X[0] = *(uint64_t*)((X[19] + 16));
    fn_plt_free();
    *(uint64_t*)((X[19] + 16)) = 0ULL;
    goto loc_f540;
loc_f5b0:
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 1112);
    fn_c6a0();
    /* nop */
}

/* Function execute.part.0 at 0xf5c0 */
void fn_f5c0(void) {
    SP += -80;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint64_t)(X[0]);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[22] = (uint64_t)(0x41000);
    X[1] = (uint64_t)(X[22] + 40);
    X[0] = *(uint32_t*)(X[0]);
    *(uint64_t*)((X[1] + 32)) = X[19];
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_eq()) goto loc_f6b4;
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    X[21] = (uint64_t)(0xe000);
    X[21] = (uint64_t)(X[21] + 2272);
    X[23] = (uint64_t)(0x3f000);
    X[23] = *(uint64_t*)((X[23] + 4032));
    *(uint64_t*)((SP + 64)) = X[25];
    X[24] = (uint64_t)(0x3f000);
    X[24] = *(uint64_t*)((X[24] + 3656));
    X[25] = (uint64_t)(0x3f000);
    X[25] = *(uint64_t*)((X[25] + 3704));
    /* nop */
    /* nop */
    /* nop */
loc_f620:
    X[1] = *(uint32_t*)((X[19] + 20));
    X[0] = (uint32_t)(((uint32_t)X[1]) - 259);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 92, ((uint32_t)X[0]) - (92));
    if (COND_hi()) goto loc_f73c;
    X[0] = (uint32_t)(((uint32_t)X[1]) - 258);
    X[2] = *(uint64_t*)((X[23] + (((int64_t)(int32_t)((uint32_t)X[0])) << 3)));
    SET_FLAGS_SUB64(X[2], X[21], X[2] - (X[21]));
    if (COND_eq()) goto loc_f73c;
    X[0] = (uint64_t)(X[19] + 24);
    ((void(*)(void))X[2])();
    X[20] = (uint64_t)(X[0]);
    X[0] = *(uint32_t*)((X[0] + 32));
    if (((((uint32_t)X[0]) >> 6) & 1) == 0) goto loc_f65c;
    X[1] = *(uint8_t*)(X[24]);
    if (((((uint32_t)X[1]) >> 0) & 1) == 0) goto loc_f6ec;
loc_f65c:
    if (((((uint32_t)X[0]) >> 7) & 1) == 0) goto loc_f668;
    X[0] = *(uint8_t*)(X[25]);
    if (((((uint32_t)X[0]) >> 0) & 1) == 0) goto loc_f72c;
loc_f668:
    X[0] = *(uint32_t*)(X[19]);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 3, ((uint32_t)X[0]) - (3));
    if (COND_eq()) goto loc_f700;
loc_f674:
    X[0] = *(uint8_t*)(X[20]);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 3, ((uint32_t)X[0]) - (3));
    if (COND_eq()) goto loc_f700;
    X[0] = *(uint64_t*)((X[19] + 8));
    if (X[0] == 0) goto loc_f700;
    X[1] = *(uint8_t*)((X[20] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 4, ((uint32_t)X[1]) - (4));
    if (COND_eq()) goto loc_f71c;
    X[19] = (uint64_t)(X[0]);
loc_f698:
    X[0] = (uint64_t)(X[22] + 40);
    X[1] = *(uint32_t*)(X[19]);
    *(uint64_t*)((X[0] + 32)) = X[19];
    SET_FLAGS_SUB32(((uint32_t)X[1]), 1, ((uint32_t)X[1]) - (1));
    if (COND_ne()) goto loc_f620;
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[25] = *(uint64_t*)((SP + 64));
loc_f6b4:
    X[20] = *(uint64_t*)((X[19] + 24));
    X[0] = *(uint32_t*)((X[20] + 32));
    if (((((uint32_t)X[0]) >> 6) & 1) == 0) goto loc_f6d0;
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3656));
    X[1] = *(uint8_t*)(X[1]);
    if (((((uint32_t)X[1]) >> 0) & 1) == 0) goto loc_f734;
loc_f6d0:
    if (((((uint32_t)X[0]) >> 7) & 1) == 0) goto loc_f708;
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3704));
    X[0] = *(uint8_t*)(X[0]);
    if (((((uint32_t)X[0]) >> 0) & 1) != 0) goto loc_f708;
    fn_d540();
    goto loc_f708;
loc_f6ec:
    fn_e208();
    X[0] = *(uint32_t*)(X[19]);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 3, ((uint32_t)X[0]) - (3));
    if (COND_ne()) goto loc_f674;
    /* nop */
loc_f700:
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[25] = *(uint64_t*)((SP + 64));
loc_f708:
    X[0] = (uint64_t)(X[20]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 80;
    return;
loc_f71c:
    X[0] = (uint64_t)(X[20]);
    fn_f520();
    X[19] = *(uint64_t*)((X[19] + 8));
    goto loc_f698;
loc_f72c:
    fn_d540();
    goto loc_f668;
loc_f734:
    fn_e208();
    goto loc_f708;
loc_f73c:
    X[0] = (uint64_t)(0x16000);
    X[0] = (uint64_t)(X[0] + 3464);
    fn_c6a0();
}

/* Function execute at 0xf748 */
void fn_f748(void) {
    if (X[0] == 0) goto loc_f750;
    fn_f5c0(); return;
loc_f750:
    X[0] = (uint64_t)(0x40000);
    X[0] = *(uint64_t*)((X[0] + 1952));
    return;
    /* nop */
}

/* Function program at 0xf760 */
void fn_f760(void) {
    SP += -64;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[1] = (uint64_t)(0x41000);
    X[1] = (uint64_t)(X[1] + 40);
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)((SP + 56)) = X[0];
    X[0] = (uint64_t)(X[1] + 40);
    X[0] = (uint64_t)setjmp(awk_env);
    if (((uint32_t)X[0]) != 0) goto loc_f828;
    X[0] = *(uint64_t*)((SP + 56));
    X[0] = *(uint64_t*)(X[0]);
    if (X[0] == 0) goto loc_f7b8;
    fn_f5c0();
    X[2] = *(uint8_t*)((X[0] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[2]), 21, ((uint32_t)X[2]) - (21));
    if (COND_eq()) goto loc_f870;
    X[1] = *(uint8_t*)(X[0]);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 3, ((uint32_t)X[1]) - (3));
    if (COND_eq()) goto loc_f8bc;
    SET_FLAGS_SUB32(((uint32_t)X[2]), 4, ((uint32_t)X[2]) - (4));
    if (COND_eq()) goto loc_f8a8;
loc_f7b8:
    X[0] = *(uint64_t*)((SP + 56));
    X[0] = *(uint64_t*)((X[0] + 8));
    if (X[0] == 0) goto loc_f890;
loc_f7c4:
    X[20] = (uint64_t)(0x3f000);
    X[20] = *(uint64_t*)((X[20] + 3696));
    X[21] = (uint64_t)(0x40000);
    X[19] = (uint64_t)(0x3f000);
    X[19] = *(uint64_t*)((X[19] + 3544));
    goto loc_f7f4;
loc_f7dc:
    fn_f5c0();
    X[1] = *(uint8_t*)((X[0] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 21, ((uint32_t)X[1]) - (21));
    if (COND_eq()) goto loc_f828;
loc_f7ec:
    SET_FLAGS_SUB32(((uint32_t)X[1]), 4, ((uint32_t)X[1]) - (4));
    if (COND_eq()) goto loc_f888;
loc_f7f4:
    X[1] = (uint64_t)(X[20]);
    X[0] = (uint64_t)(X[19]);
    X[2] = (uint32_t)(1);
    fn_de60();
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    if (COND_le()) goto loc_f828;
    X[0] = *(uint64_t*)((SP + 56));
    X[0] = *(uint64_t*)((X[0] + 8));
    if (X[0] != 0) goto loc_f7dc;
    X[0] = *(uint64_t*)((X[21] + 1952));
    X[1] = *(uint8_t*)((X[0] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 21, ((uint32_t)X[1]) - (21));
    if (COND_ne()) goto loc_f7ec;
loc_f828:
    X[0] = (uint64_t)(0x41000);
    X[0] = (uint64_t)(X[0] + 40);
    X[0] = (uint64_t)(X[0] + 40);
    X[0] = (uint64_t)setjmp(awk_env);
    if (((uint32_t)X[0]) != 0) goto loc_f870;
    X[0] = *(uint64_t*)((SP + 56));
    X[0] = *(uint64_t*)((X[0] + 16));
    if (X[0] == 0) goto loc_f870;
    fn_f5c0();
    X[1] = *(uint8_t*)((X[0] + 1));
    X[2] = (uint32_t)(((uint32_t)X[1]) - 22);
    X[2] = (uint32_t)(((uint32_t)X[2]) & 255);
    SET_FLAGS_SUB32(((uint32_t)X[2]), 2, ((uint32_t)X[2]) - (2));
    if (COND_ls()) goto loc_f8b0;
    SET_FLAGS_SUB32(((uint32_t)X[1]), 26, ((uint32_t)X[1]) - (26));
    if (COND_eq()) goto loc_f8b0;
    SET_FLAGS_SUB32(((uint32_t)X[1]), 4, ((uint32_t)X[1]) - (4));
    if (COND_eq()) goto loc_f8a0;
loc_f870:
    X[0] = (uint64_t)(0x40000);
    X[21] = *(uint64_t*)((SP + 32));
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[0] = *(uint64_t*)((X[0] + 1952));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    return;
loc_f888:
    fn_f520();
    goto loc_f7f4;
loc_f890:
    X[0] = *(uint64_t*)((SP + 56));
    X[0] = *(uint64_t*)((X[0] + 16));
    if (X[0] != 0) goto loc_f7c4;
    goto loc_f828;
loc_f8a0:
    fn_f520();
    goto loc_f870;
loc_f8a8:
    fn_f520();
    goto loc_f7b8;
loc_f8b0:
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 1200);
    fn_c6a0();
loc_f8bc:
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 1144);
    fn_c6a0();
}

/* Function jump at 0xf8c8 */
void fn_f8c8(void) {
    SET_FLAGS_SUB32(((uint32_t)X[1]), 307, ((uint32_t)X[1]) - (307));
    if (COND_eq()) goto loc_f99c;
    SP += -48;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    if (COND_gt()) goto loc_f904;
    SET_FLAGS_SUB32(((uint32_t)X[1]), 295, ((uint32_t)X[1]) - (295));
    if (COND_eq()) goto loc_f98c;
    SET_FLAGS_SUB32(((uint32_t)X[1]), 298, ((uint32_t)X[1]) - (298));
    if (COND_eq()) goto loc_fa40;
    SET_FLAGS_SUB32(((uint32_t)X[1]), 293, ((uint32_t)X[1]) - (293));
    if (COND_ne()) goto loc_f9a8;
    X[0] = (uint64_t)(0x40000);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    X[0] = *(uint64_t*)((X[0] + 1984));
    return;
loc_f904:
    SET_FLAGS_SUB32(((uint32_t)X[1]), 308, ((uint32_t)X[1]) - (308));
    if (COND_eq()) goto loc_f978;
    SET_FLAGS_SUB32(((uint32_t)X[1]), 340, ((uint32_t)X[1]) - (340));
    if (COND_ne()) goto loc_f9a8;
    X[0] = *(uint64_t*)(X[0]);
    if (X[0] == 0) goto loc_f968;
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    fn_f5c0();
    X[1] = *(uint32_t*)((X[0] + 32));
    X[19] = (uint64_t)(X[0]);
    X[2] = (uint32_t)(((uint32_t)X[1]) & 3);
    SET_FLAGS_SUB32(((uint32_t)X[2]), 3, ((uint32_t)X[2]) - (3));
    if (COND_eq()) goto loc_f9ec;
    if (((((uint32_t)X[1]) >> 1) & 1) != 0) goto loc_f9bc;
    if (((((uint32_t)X[1]) >> 0) & 1) == 0) goto loc_fa98;
    X[1] = (uint64_t)(0x41000);
    X[1] = *(uint64_t*)((X[1] + 56));
    X[20] = *(uint64_t*)((X[1] + 24));
    fn_b4cc();
    X[0] = (uint64_t)(X[20]);
    fn_ae40();
loc_f958:
    X[0] = *(uint8_t*)((X[19] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_f9dc;
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
loc_f968:
    X[0] = (uint64_t)(0x40000);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    X[0] = *(uint64_t*)((X[0] + 1960));
    return;
loc_f978:
    fn_bda0();
    X[0] = (uint64_t)(0x40000);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    X[0] = *(uint64_t*)((X[0] + 1976));
    return;
loc_f98c:
    X[0] = (uint64_t)(0x40000);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    X[0] = *(uint64_t*)((X[0] + 1992));
    return;
loc_f99c:
    X[0] = (uint64_t)(0x40000);
    X[0] = *(uint64_t*)((X[0] + 1968));
    return;
loc_f9a8:
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 1280);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    *(uint64_t*)((SP + 32)) = X[21];
    fn_c6a0();
loc_f9bc:
    X[1] = (uint64_t)(0x41000);
    X[1] = *(uint64_t*)((X[1] + 56));
    X[20] = *(uint64_t*)((X[1] + 24));
    fn_b8e0();
    X[1] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[20]);
    fn_b5e8();
    goto loc_f958;
loc_f9dc:
    X[0] = (uint64_t)(X[19]);
    fn_f520();
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    goto loc_f968;
loc_f9ec:
    X[20] = (uint64_t)(0x41000);
    X[20] = (uint64_t)(X[20] + 40);
    X[1] = *(uint64_t*)((X[20] + 16));
    *(uint64_t*)((SP + 32)) = X[21];
    X[21] = *(uint64_t*)((X[1] + 24));
    fn_b8e0();
    X[1] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[21]);
    fn_b5e8();
    X[1] = *(uint64_t*)((X[20] + 16));
    X[0] = (uint64_t)(X[19]);
    X[21] = *(uint64_t*)((X[1] + 24));
    fn_b4cc();
    X[0] = *(uint64_t*)((X[20] + 16));
    X[1] = *(uint64_t*)((X[0] + 24));
    X[0] = *(uint32_t*)((X[1] + 32));
    memcpy((void*)((X[21] + 24)), &D[0], 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[0] = (uint32_t)(((uint32_t)X[0]) | 1);
    *(uint32_t*)((X[1] + 32)) = (uint32_t)X[0];
    goto loc_f958;
loc_fa40:
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[0] = *(uint64_t*)(X[0]);
    *(uint64_t*)((SP + 32)) = X[21];
    if (X[0] == 0) goto loc_fa78;
    fn_f5c0();
    X[19] = (uint64_t)(X[0]);
    fn_b4cc();
    X[1] = (uint32_t)(int32_t)D[0];
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3584));
    *(uint32_t*)(X[0]) = (uint32_t)X[1];
    X[0] = *(uint8_t*)((X[19] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_fa8c;
loc_fa78:
    X[0] = (uint64_t)(0x41000);
    X[0] = (uint64_t)(X[0] + 40);
    X[0] = (uint64_t)(X[0] + 40);
    X[1] = (uint32_t)(1);
    longjmp(awk_env, (int)X[1]);
loc_fa8c:
    X[0] = (uint64_t)(X[19]);
    fn_f520();
    goto loc_fa78;
loc_fa98:
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 1256);
    *(uint64_t*)((SP + 32)) = X[21];
    fn_c6a0();
}

/* Function makearraystring at 0xfaa8 */
void fn_faa8(void) {
    SP += -160;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 80)) = X[27];
    *(uint64_t*)(((SP + 80)) + 8) = X[28];
    X[27] = (uint64_t)(0x3f000);
    X[27] = *(uint64_t*)((X[27] + 3696));
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint64_t)(X[0]);
    *(uint64_t*)((SP + 104)) = X[1];
    X[0] = *(uint32_t*)(X[27]);
    *(uint32_t*)((SP + 148)) = (uint32_t)X[0];
    X[0] = (int64_t)(int32_t)X[0];
    fn_plt_malloc();
    *(uint64_t*)((SP + 152)) = X[0];
    if (X[0] == 0) goto loc_fc6c;
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    X[26] = (uint64_t)(X[0]);
    *(uint8_t*)(X[0]) = 0;
    if (X[19] == 0) goto loc_fbc0;
    X[0] = (uint64_t)(SP + 148);
    *(uint64_t*)((SP + 120)) = X[0];
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3632));
    *(uint64_t*)((SP + 112)) = X[0];
    X[0] = (uint64_t)(SP + 152);
    *(uint64_t*)((SP + 128)) = X[0];
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3912));
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    X[23] = (uint64_t)(0);
    *(uint64_t*)((SP + 136)) = X[0];
loc_fb24:
    X[0] = (uint64_t)(X[19]);
    fn_f5c0();
    X[21] = (uint64_t)(X[0]);
    fn_b8e0();
    X[20] = (uint64_t)(X[0]);
    X[0] = *(uint64_t*)((SP + 112));
    X[0] = *(uint64_t*)(X[0]);
    fn_b8e0();
    X[1] = *(uint64_t*)((X[19] + 8));
    if (X[1] == 0) goto loc_fbf4;
    fn_plt_strlen();
    X[22] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[20]);
    fn_plt_strlen();
    X[24] = (uint64_t)(X[0] + X[23]);
    X[28] = (uint64_t)(X[0]);
    X[1] = *(uint64_t*)((SP + 120));
    X[0] = *(uint64_t*)(((SP + 120)) + 8);
    X[25] = (uint64_t)(X[24] + X[22]);
    X[5] = *(uint64_t*)((SP + 104));
    X[2] = (uint32_t)(((uint32_t)X[25]) + 1);
    X[3] = *(uint32_t*)(X[27]);
    X[4] = (uint64_t)(0);
    fn_ee30();
    X[26] = *(uint64_t*)((SP + 152));
    if (((uint32_t)X[0]) == 0) goto loc_fc54;
    X[2] = (uint64_t)(X[28]);
    X[1] = (uint64_t)(X[20]);
    X[0] = (uint64_t)(X[26] + X[23]);
    fn_plt_memcpy();
    if (X[22] != 0) goto loc_fbd8;
loc_fb9c:
    X[23] = (uint64_t)(X[25]);
    *(uint8_t*)((X[26] + X[23])) = 0;
    X[0] = *(uint8_t*)((X[21] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_fc48;
loc_fbb0:
    X[19] = *(uint64_t*)((X[19] + 8));
    if (X[19] != 0) goto loc_fb24;
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
loc_fbc0:
    X[0] = (uint64_t)(X[26]);
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[27] = *(uint64_t*)((SP + 80));
    X[28] = *(uint64_t*)(((SP + 80)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 160;
    return;
loc_fbd8:
    X[0] = *(uint64_t*)((SP + 136));
    X[2] = (uint64_t)(X[22]);
    X[1] = *(uint64_t*)(X[0]);
    X[0] = (uint64_t)(X[26] + X[24]);
    X[1] = *(uint64_t*)(X[1]);
    fn_plt_memcpy();
    goto loc_fb9c;
loc_fbf4:
    X[0] = (uint64_t)(X[20]);
    fn_plt_strlen();
    X[22] = (uint64_t)(X[0] + X[23]);
    X[24] = (uint64_t)(X[0]);
    X[1] = *(uint64_t*)((SP + 120));
    X[0] = *(uint64_t*)(((SP + 120)) + 8);
    X[2] = (uint32_t)(((uint32_t)X[22]) + 1);
    X[5] = *(uint64_t*)((SP + 104));
    X[4] = (uint64_t)(0);
    X[3] = *(uint32_t*)(X[27]);
    fn_ee30();
    X[26] = *(uint64_t*)((SP + 152));
    if (((uint32_t)X[0]) == 0) goto loc_fc54;
    X[0] = (uint64_t)(X[26] + X[23]);
    X[23] = (uint64_t)(X[22]);
    X[2] = (uint64_t)(X[24]);
    X[1] = (uint64_t)(X[20]);
    fn_plt_memcpy();
    *(uint8_t*)((X[26] + X[23])) = 0;
    X[0] = *(uint8_t*)((X[21] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_ne()) goto loc_fbb0;
loc_fc48:
    X[0] = (uint64_t)(X[21]);
    fn_f520();
    goto loc_fbb0;
loc_fc54:
    X[2] = *(uint64_t*)((X[21] + 8));
    X[0] = (uint64_t)(0x18000);
    X[1] = *(uint64_t*)((SP + 104));
    X[3] = (uint64_t)(X[26]);
    X[0] = (uint64_t)(X[0] + 1328);
    fn_c6a0();
loc_fc6c:
    X[1] = *(uint64_t*)((SP + 104));
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 1304);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    fn_c6a0();
}

/* Function array at 0xfc88 */
void fn_fc88(void) {
    SP += -48;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint64_t)(X[0]);
    X[0] = *(uint64_t*)(X[0]);
    *(uint64_t*)((SP + 32)) = X[21];
    if (X[0] == 0) goto loc_fdcc;
    fn_f5c0();
    X[19] = (uint64_t)(X[0]);
loc_fcac:
    X[0] = *(uint64_t*)((X[20] + 8));
    X[1] = (uint64_t)(0x1e000);
    X[1] = (uint64_t)(X[1] + 1136);
    fn_faa8();
    X[21] = (uint64_t)(X[0]);
    X[1] = *(uint32_t*)((X[19] + 32));
    if (((((uint32_t)X[1]) >> 4) & 1) == 0) goto loc_fd18;
    X[3] = *(uint64_t*)((X[19] + 16));
loc_fccc:
    D[0] = (double)0;
    X[0] = (uint64_t)(X[21]);
    X[1] = (uint64_t)(0x17000);
    X[2] = (uint32_t)(3);
    X[1] = (uint64_t)(X[1] + 4088);
    fn_a684();
    X[20] = (uint64_t)(X[0]);
    X[0] = (uint32_t)(513);
    *(uint16_t*)(X[20]) = (uint16_t)X[0];
    X[0] = *(uint8_t*)((X[19] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_fd78;
    X[0] = (uint64_t)(X[21]);
    fn_plt_free();
    X[21] = *(uint64_t*)((SP + 32));
    X[0] = (uint64_t)(X[20]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_fd18:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) == 0) goto loc_fd4c;
    X[2] = *(uint64_t*)((X[19] + 8));
    X[1] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[1] + 2472);
    X[0] = (uint64_t)(0x18000);
    SET_FLAGS_SUB64(X[2], 0, X[2] - (0));
    X[0] = (uint64_t)(X[0] + 1360);
    X[1] = (uint64_t)(COND_eq() ? X[1] : X[2]);
    fn_plt_printf();
    X[1] = *(uint32_t*)((X[19] + 32));
loc_fd4c:
    X[0] = (uint32_t)(((uint32_t)X[1]) & 6);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 2, ((uint32_t)X[0]) - (2));
    if (COND_eq()) goto loc_fd9c;
    X[1] = (uint32_t)(((uint32_t)X[1]) & 4294967288);
    X[0] = (uint32_t)(50);
    X[1] = (uint32_t)(((uint32_t)X[1]) | 16);
    *(uint32_t*)((X[19] + 32)) = (uint32_t)X[1];
    fn_a280();
    X[3] = (uint64_t)(X[0]);
    *(uint64_t*)((X[19] + 16)) = X[0];
    goto loc_fccc;
loc_fd78:
    X[0] = (uint64_t)(X[19]);
    fn_f520();
    X[0] = (uint64_t)(X[21]);
    fn_plt_free();
    X[21] = *(uint64_t*)((SP + 32));
    X[0] = (uint64_t)(X[20]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_fd9c:
    X[0] = *(uint64_t*)((X[19] + 16));
    fn_plt_free();
    *(uint64_t*)((X[19] + 16)) = 0ULL;
    X[1] = *(uint32_t*)((X[19] + 32));
    X[0] = (uint32_t)(50);
    X[1] = (uint32_t)(((uint32_t)X[1]) & 4294967288);
    X[1] = (uint32_t)(((uint32_t)X[1]) | 16);
    *(uint32_t*)((X[19] + 32)) = (uint32_t)X[1];
    fn_a280();
    X[3] = (uint64_t)(X[0]);
    *(uint64_t*)((X[19] + 16)) = X[0];
    goto loc_fccc;
loc_fdcc:
    X[0] = (uint64_t)(0x40000);
    X[19] = *(uint64_t*)((X[0] + 1952));
    goto loc_fcac;
    /* nop */
    /* nop */
}

/* Function awkdelete at 0xfde0 */
void fn_fde0(void) {
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint64_t)(X[0]);
    X[0] = *(uint64_t*)(X[0]);
    if (X[0] == 0) goto loc_feb8;
    fn_f5c0();
    X[19] = (uint64_t)(X[0]);
loc_fe00:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3624));
    X[0] = *(uint64_t*)(X[0]);
    SET_FLAGS_SUB64(X[0], X[19], X[0] - (X[19]));
    if (COND_eq()) goto loc_fec4;
    X[0] = *(uint32_t*)((X[19] + 32));
    if (((((uint32_t)X[0]) >> 4) & 1) == 0) goto loc_fe58;
    X[0] = *(uint64_t*)((X[20] + 8));
    if (X[0] == 0) goto loc_fe6c;
    X[1] = (uint64_t)(0x1e000);
    X[1] = (uint64_t)(X[1] + 1136);
    X[1] = (uint64_t)(X[1] + 8);
    fn_faa8();
    X[20] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[19]);
    X[1] = (uint64_t)(X[20]);
    fn_a420();
    X[0] = (uint64_t)(X[20]);
    fn_plt_free();
    X[0] = *(uint8_t*)((X[19] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_fe9c;
loc_fe58:
    X[0] = (uint64_t)(0x40000);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[0] = *(uint64_t*)((X[0] + 1952));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_fe6c:
    X[0] = (uint64_t)(X[19]);
    fn_a2e0();
    X[1] = *(uint32_t*)((X[19] + 32));
    X[0] = (uint32_t)(50);
    X[1] = (uint32_t)(((uint32_t)X[1]) & 4294967293);
    X[1] = (uint32_t)(((uint32_t)X[1]) | 16);
    *(uint32_t*)((X[19] + 32)) = (uint32_t)X[1];
    fn_a280();
    *(uint64_t*)((X[19] + 16)) = X[0];
    X[0] = *(uint8_t*)((X[19] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_ne()) goto loc_fe58;
loc_fe9c:
    X[0] = (uint64_t)(X[19]);
    fn_f520();
    X[0] = (uint64_t)(0x40000);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[0] = *(uint64_t*)((X[0] + 1952));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_feb8:
    X[0] = (uint64_t)(0x40000);
    X[19] = *(uint64_t*)((X[0] + 1952));
    goto loc_fe00;
loc_fec4:
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 1392);
    fn_c6a0();
}

/* Function intest at 0xfed0 */
void fn_fed0(void) {
    SP += -48;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint64_t)(X[0]);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[0] = *(uint64_t*)((X[0] + 8));
    if (X[0] == 0) goto loc_ffdc;
    fn_f5c0();
    X[19] = (uint64_t)(X[0]);
    X[22] = (uint64_t)(0x40000);
loc_fef8:
    X[1] = *(uint32_t*)((X[19] + 32));
    if (((((uint32_t)X[1]) >> 4) & 1) != 0) goto loc_ff34;
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) != 0) goto loc_ffa8;
    X[0] = (uint32_t)(((uint32_t)X[1]) & 6);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 2, ((uint32_t)X[0]) - (2));
    if (COND_eq()) goto loc_ffc8;
loc_ff1c:
    X[1] = (uint32_t)(((uint32_t)X[1]) & 4294967288);
    X[0] = (uint32_t)(50);
    X[1] = (uint32_t)(((uint32_t)X[1]) | 16);
    *(uint32_t*)((X[19] + 32)) = (uint32_t)X[1];
    fn_a280();
    *(uint64_t*)((X[19] + 16)) = X[0];
loc_ff34:
    X[0] = *(uint64_t*)(X[20]);
    X[1] = (uint64_t)(0x1e000);
    X[1] = (uint64_t)(X[1] + 1136);
    X[1] = (uint64_t)(X[1] + 24);
    fn_faa8();
    X[21] = (uint64_t)(X[0]);
    X[1] = *(uint64_t*)((X[19] + 16));
    fn_a604();
    X[20] = (uint64_t)(X[0]);
    X[1] = *(uint8_t*)((X[19] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 4, ((uint32_t)X[1]) - (4));
    if (COND_eq()) goto loc_ff9c;
loc_ff64:
    X[0] = (uint64_t)(X[21]);
    fn_plt_free();
    if (X[20] == 0) goto loc_ff84;
    X[0] = *(uint64_t*)((X[22] + 1952));
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_ff84:
    X[22] = (uint64_t)(X[22] + 1952);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[0] = *(uint64_t*)((X[22] + 48));
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_ff9c:
    X[0] = (uint64_t)(X[19]);
    fn_f520();
    goto loc_ff64;
loc_ffa8:
    X[1] = *(uint64_t*)((X[19] + 8));
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 1360);
    fn_plt_printf();
    X[1] = *(uint32_t*)((X[19] + 32));
    X[0] = (uint32_t)(((uint32_t)X[1]) & 6);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 2, ((uint32_t)X[0]) - (2));
    if (COND_ne()) goto loc_ff1c;
loc_ffc8:
    X[0] = *(uint64_t*)((X[19] + 16));
    fn_plt_free();
    *(uint64_t*)((X[19] + 16)) = 0ULL;
    X[1] = *(uint32_t*)((X[19] + 32));
    goto loc_ff1c;
loc_ffdc:
    X[22] = (uint64_t)(0x40000);
    X[19] = *(uint64_t*)((X[22] + 1952));
    goto loc_fef8;
}

/* Function boolop at 0xffe8 */
void fn_ffe8(void) {
    SP += -48;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint64_t)(X[0]);
    X[19] = (uint32_t)(((uint32_t)X[1]));
    X[0] = *(uint64_t*)(X[0]);
    if (X[0] == 0) goto loc_100e0;
    fn_f5c0();
loc_10008:
    X[1] = *(uint8_t*)((X[0] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 4, ((uint32_t)X[1]) - (4));
    if (COND_eq()) goto loc_10090;
    SET_FLAGS_SUB32(((uint32_t)X[19]), 282, ((uint32_t)X[19]) - (282));
    if (COND_eq()) goto loc_100c0;
    SET_FLAGS_SUB32(((uint32_t)X[19]), 345, ((uint32_t)X[19]) - (345));
    if (COND_eq()) goto loc_10074;
    SET_FLAGS_SUB32(((uint32_t)X[19]), 281, ((uint32_t)X[19]) - (281));
    if (COND_ne()) goto loc_10108;
    SET_FLAGS_SUB32(((uint32_t)X[1]), 11, ((uint32_t)X[1]) - (11));
    if (COND_ne()) goto loc_100ac;
loc_10034:
    X[0] = *(uint64_t*)((X[20] + 8));
    *(uint64_t*)((SP + 32)) = X[21];
    if (X[0] == 0) goto loc_100fc;
    X[21] = (uint64_t)(0x40000);
    fn_f5c0();
loc_10048:
    X[1] = *(uint8_t*)((X[0] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 4, ((uint32_t)X[1]) - (4));
    if (COND_eq()) goto loc_100f4;
    SET_FLAGS_SUB32(((uint32_t)X[1]), 11, ((uint32_t)X[1]) - (11));
    if (COND_eq()) goto loc_100cc;
loc_1005c:
    X[21] = (uint64_t)(X[21] + 1952);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[0] = *(uint64_t*)((X[21] + 48));
    X[21] = *(uint64_t*)((SP + 32));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_10074:
    SET_FLAGS_SUB32(((uint32_t)X[1]), 11, ((uint32_t)X[1]) - (11));
    if (COND_eq()) goto loc_100ac;
loc_1007c:
    X[0] = (uint64_t)(0x40000);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[0] = *(uint64_t*)((X[0] + 1952));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_10090:
    fn_f520();
    SET_FLAGS_SUB32(((uint32_t)X[19]), 282, ((uint32_t)X[19]) - (282));
    if (COND_eq()) goto loc_10034;
    SET_FLAGS_SUB32(((uint32_t)X[19]), 345, ((uint32_t)X[19]) - (345));
    if (COND_eq()) goto loc_1007c;
    SET_FLAGS_SUB32(((uint32_t)X[19]), 281, ((uint32_t)X[19]) - (281));
    if (COND_ne()) goto loc_10108;
loc_100ac:
    X[0] = (uint64_t)(0x40000);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[0] = *(uint64_t*)((X[0] + 2000));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_100c0:
    SET_FLAGS_SUB32(((uint32_t)X[1]), 11, ((uint32_t)X[1]) - (11));
    if (COND_ne()) goto loc_10034;
    goto loc_1007c;
loc_100cc:
    X[0] = *(uint64_t*)((X[21] + 1952));
    X[21] = *(uint64_t*)((SP + 32));
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_100e0:
    *(uint64_t*)((SP + 32)) = X[21];
    X[21] = (uint64_t)(0x40000);
    X[0] = *(uint64_t*)((X[21] + 1952));
    X[21] = *(uint64_t*)((SP + 32));
    goto loc_10008;
loc_100f4:
    fn_f520();
    goto loc_1005c;
loc_100fc:
    X[21] = (uint64_t)(0x40000);
    X[0] = *(uint64_t*)((X[21] + 1952));
    goto loc_10048;
loc_10108:
    X[0] = (uint64_t)(0x18000);
    X[1] = (uint32_t)(((uint32_t)X[19]));
    X[0] = (uint64_t)(X[0] + 1432);
    *(uint64_t*)((SP + 32)) = X[21];
    fn_c6a0();
    /* nop */
}

/* Function relop at 0x10120 */
void fn_10120(void) {
    SP += -64;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint64_t)(X[0]);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[21] = (uint32_t)(((uint32_t)X[1]));
    memcpy((void*)((SP + 48)), &D[14], 8);
    memcpy((void*)(((SP + 48)) + 8), &D[15], 8);
    X[0] = *(uint64_t*)(X[0]);
    if (X[0] == 0) goto loc_1029c;
    fn_f5c0();
    X[19] = (uint64_t)(X[0]);
    X[0] = *(uint64_t*)((X[20] + 8));
    if (X[0] == 0) goto loc_102ac;
loc_10154:
    fn_f5c0();
    X[20] = (uint64_t)(X[0]);
loc_1015c:
    X[0] = *(uint32_t*)((X[19] + 32));
    memcpy(&D[15], (void*)((X[19] + 24)), 8);
    memcpy(&D[14], (void*)((X[20] + 24)), 8);
    if (((((uint32_t)X[0]) >> 0) & 1) == 0) goto loc_10174;
    X[0] = *(uint32_t*)((X[20] + 32));
    if (((((uint32_t)X[0]) >> 0) & 1) != 0) goto loc_101f4;
loc_10174:
    X[0] = (uint64_t)(X[19]);
    fn_b8e0();
    X[22] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[20]);
    fn_b8e0();
    X[1] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[22]);
    fn_plt_strcmp();
    X[22] = (uint32_t)(((uint32_t)X[0]));
    X[0] = *(uint8_t*)((X[19] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_1021c;
loc_101a4:
    X[0] = *(uint8_t*)((X[20] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_10230;
loc_101b0:
    SET_FLAGS_SUB32(((uint32_t)X[21]), 287, ((uint32_t)X[21]) - (287));
    if (COND_eq()) goto loc_10240;
loc_101b8:
    if (COND_gt()) goto loc_1024c;
    SET_FLAGS_SUB32(((uint32_t)X[21]), 285, ((uint32_t)X[21]) - (285));
    if (COND_eq()) goto loc_102b8;
    SET_FLAGS_SUB32(((uint32_t)X[21]), 286, ((uint32_t)X[21]) - (286));
    if (COND_eq()) goto loc_10288;
    SET_FLAGS_SUB32(((uint32_t)X[21]), 284, ((uint32_t)X[21]) - (284));
    if (COND_ne()) goto loc_102c0;
    if (((uint32_t)X[22]) == 0) goto loc_1026c;
loc_101d8:
    X[0] = (uint64_t)(0x40000);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[0] = *(uint64_t*)((X[0] + 2000));
    memcpy(&D[14], (void*)((SP + 48)), 8);
    memcpy(&D[15], (void*)(((SP + 48)) + 8), 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    return;
loc_101f4:
    SET_FLAGS_SUB32(((uint32_t)X[21]), 289, ((uint32_t)X[21]) - (289));
    if (COND_ne()) SET_FLAGS_FCMP(D[15], D[14]);
    else { flag_N = (0 >> 3)&1; flag_Z = (0 >> 2)&1; flag_C = (0 >> 1)&1; flag_V = 0&1; }
    if (COND_vs()) goto loc_101d8;
    D[31] = D[15] - D[14];
    X[0] = *(uint8_t*)((X[19] + 1));
    SET_FLAGS_FCMP(D[31], 0.0);
    X[22] = (uint32_t)(COND_gt() ? 1 : 0);
    X[22] = (uint32_t)(COND_pl() ? ((uint32_t)X[22]) : ~0U);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_ne()) goto loc_101a4;
loc_1021c:
    X[0] = (uint64_t)(X[19]);
    fn_f520();
    X[0] = *(uint8_t*)((X[20] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_ne()) goto loc_101b0;
loc_10230:
    X[0] = (uint64_t)(X[20]);
    fn_f520();
    SET_FLAGS_SUB32(((uint32_t)X[21]), 287, ((uint32_t)X[21]) - (287));
    if (COND_ne()) goto loc_101b8;
loc_10240:
    SET_FLAGS_SUB32(((uint32_t)X[22]), 0, ((uint32_t)X[22]) - (0));
    if (COND_gt()) goto loc_101d8;
    goto loc_1026c;
loc_1024c:
    SET_FLAGS_SUB32(((uint32_t)X[21]), 288, ((uint32_t)X[21]) - (288));
    if (COND_eq()) goto loc_10294;
    SET_FLAGS_SUB32(((uint32_t)X[21]), 289, ((uint32_t)X[21]) - (289));
    if (COND_ne()) goto loc_102c0;
    SET_FLAGS_FCMP(D[15], D[15]);
    if (COND_vs()) SET_FLAGS_FCMP(D[14], D[14]);
    else { flag_N = (0 >> 3)&1; flag_Z = (0 >> 2)&1; flag_C = (0 >> 1)&1; flag_V = 0&1; }
    if (COND_vs()) goto loc_1026c;
    if (((uint32_t)X[22]) == 0) goto loc_101d8;
loc_1026c:
    X[0] = (uint64_t)(0x40000);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[0] = *(uint64_t*)((X[0] + 1952));
    memcpy(&D[14], (void*)((SP + 48)), 8);
    memcpy(&D[15], (void*)(((SP + 48)) + 8), 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    return;
loc_10288:
    SET_FLAGS_SUB32(((uint32_t)X[22]), 0, ((uint32_t)X[22]) - (0));
    if (COND_gt()) goto loc_1026c;
    goto loc_101d8;
loc_10294:
    if (((((uint32_t)X[22]) >> 31) & 1) == 0) goto loc_101d8;
    goto loc_1026c;
loc_1029c:
    X[0] = (uint64_t)(0x40000);
    X[19] = *(uint64_t*)((X[0] + 1952));
    X[0] = *(uint64_t*)((X[20] + 8));
    if (X[0] != 0) goto loc_10154;
loc_102ac:
    X[0] = (uint64_t)(0x40000);
    X[20] = *(uint64_t*)((X[0] + 1952));
    goto loc_1015c;
loc_102b8:
    if (((((uint32_t)X[22]) >> 31) & 1) == 0) goto loc_1026c;
    goto loc_101d8;
loc_102c0:
    X[0] = (uint64_t)(0x18000);
    X[1] = (uint32_t)(((uint32_t)X[21]));
    X[0] = (uint64_t)(X[0] + 1464);
    fn_c6a0();
}

/* Function gettemp at 0x102d0 */
void fn_102d0(void) {
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint64_t)(0x41000);
    X[20] = (uint64_t)(X[19] + 40);
    X[0] = *(uint64_t*)((X[20] + 24));
    if (X[0] == 0) goto loc_10324;
loc_102ec:
    X[1] = (uint64_t)(0x3f000);
    X[1] = (uint64_t)(X[1] + 2896);
    X[19] = (uint64_t)(X[19] + 40);
    X[2] = *(uint64_t*)((X[0] + 48));
    *(uint64_t*)((X[19] + 24)) = X[2];
    X[1] = *(uint64_t*)((X[1] + 48));
    *(uint64_t*)((X[0] + 48)) = X[1];
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_10324:
    X[1] = (uint64_t)(56);
    X[0] = (uint64_t)(100);
    fn_plt_calloc();
    *(uint64_t*)((X[20] + 24)) = X[0];
    if (X[0] == 0) goto loc_1035c;
    X[2] = (uint64_t)(5600);
    X[1] = (uint64_t)(X[0] + 56);
    X[2] = (uint64_t)(X[0] + X[2]);
loc_10344:
    *(uint64_t*)((X[1] + -8)) = X[1];
    X[1] = (uint64_t)(X[1] + 56);
    SET_FLAGS_SUB64(X[2], X[1], X[2] - (X[1]));
    if (COND_ne()) goto loc_10344;
    *(uint64_t*)((X[0] + 5592)) = 0ULL;
    goto loc_102ec;
loc_1035c:
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 1496);
    fn_c6a0();
}

/* Function copycell at 0x10368 */
void fn_10368(void) {
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint64_t)(X[0]);
    fn_102d0();
    X[19] = (uint64_t)(X[0]);
    X[2] = (uint32_t)(6);
    X[1] = *(uint32_t*)((X[20] + 32));
    X[0] = (uint32_t)(4294967095);
    *(uint8_t*)((X[19] + 1)) = (uint8_t)X[2];
    X[0] = (uint32_t)(((uint32_t)X[1]) & ((uint32_t)X[0]));
    *(uint32_t*)((X[19] + 32)) = (uint32_t)X[0];
    X[1] = (uint32_t)(((uint32_t)X[0]) | 4);
    X[0] = *(uint64_t*)((X[20] + 8));
    *(uint64_t*)((X[19] + 8)) = X[0];
    X[0] = *(uint32_t*)((X[20] + 32));
    if (((((uint32_t)X[0]) >> 1) & 1) != 0) goto loc_103c8;
    memcpy(&D[31], (void*)((X[20] + 24)), 8);
    X[0] = (uint64_t)(X[19]);
    *(uint32_t*)((X[19] + 32)) = (uint32_t)X[1];
    memcpy((void*)((X[19] + 24)), &D[31], 8);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_103c8:
    X[0] = *(uint64_t*)((X[20] + 16));
    fn_b900();
    *(uint64_t*)((X[19] + 16)) = X[0];
    X[1] = *(uint32_t*)((X[19] + 32));
    X[0] = (uint64_t)(X[19]);
    memcpy(&D[31], (void*)((X[20] + 24)), 8);
    X[1] = (uint32_t)(((uint32_t)X[1]) & 4294967291);
    *(uint32_t*)((X[19] + 32)) = (uint32_t)X[1];
    memcpy((void*)((X[19] + 24)), &D[31], 8);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
    /* nop */
    /* nop */
}

/* Function call at 0x10400 */
void fn_10400(void) {
    SP = (SP - 944);
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint64_t)(X[0]);
    X[0] = *(uint64_t*)(X[0]);
    if (X[0] == 0) goto loc_1095c;
    fn_f5c0();
    *(uint64_t*)((SP + 128)) = X[0];
loc_10424:
    X[1] = *(uint64_t*)((SP + 128));
    X[0] = *(uint32_t*)((X[1] + 32));
    X[1] = *(uint64_t*)((X[1] + 8));
    *(uint64_t*)((SP + 136)) = X[1];
    if (((((uint32_t)X[0]) >> 5) & 1) == 0) goto loc_109d4;
    X[0] = (uint64_t)(0x41000);
    X[20] = (uint64_t)(X[0] + 40);
    X[0] = *(uint64_t*)((X[20] + 352));
    if (X[0] == 0) goto loc_1096c;
loc_10448:
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[22] = (uint32_t)(0);
    X[1] = *(uint64_t*)((X[19] + 8));
    if (X[1] == 0) goto loc_1046c;
    /* nop */
    /* nop */
loc_10460:
    X[1] = *(uint64_t*)((X[1] + 8));
    X[22] = (uint32_t)(((uint32_t)X[22]) + 1);
    if (X[1] != 0) goto loc_10460;
loc_1046c:
    X[0] = *(uint64_t*)((SP + 128));
    X[20] = (uint64_t)(0x3f000);
    X[20] = *(uint64_t*)((X[20] + 3712));
    memcpy(&D[31], (void*)((X[0] + 24)), 8);
    X[0] = *(uint32_t*)(X[20]);
    X[1] = (uint32_t)(int32_t)D[31];
    *(uint32_t*)((SP + 112)) = (uint32_t)X[1];
    if (((uint32_t)X[0]) != 0) goto loc_1084c;
loc_1048c:
    X[0] = *(uint32_t*)((SP + 112));
    SET_FLAGS_SUB32(((uint32_t)X[0]), ((uint32_t)X[22]), ((uint32_t)X[0]) - (((uint32_t)X[22])));
    if (COND_lt()) goto loc_10830;
loc_10498:
    X[0] = *(uint32_t*)((SP + 112));
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    X[2] = (uint32_t)(((uint32_t)X[0]) + ((uint32_t)X[22]));
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    *(uint64_t*)((SP + 80)) = X[27];
    *(uint64_t*)(((SP + 80)) + 8) = X[28];
    SET_FLAGS_SUB32(((uint32_t)X[2]), 50, ((uint32_t)X[2]) - (50));
    if (COND_gt()) goto loc_10a08;
    X[19] = *(uint64_t*)((X[19] + 8));
    if (X[19] == 0) goto loc_109b4;
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 1752);
    X[25] = (uint64_t)(0x17000);
    X[23] = (uint64_t)(SP + 544);
    X[25] = (uint64_t)(X[25] + 2472);
    X[28] = (uint64_t)(1);
    *(uint64_t*)((SP + 120)) = X[0];
    X[0] = (uint64_t)(0x41000);
    X[26] = (uint64_t)(X[0] + 40);
    goto loc_1056c;
loc_104e4:
    X[0] = (uint64_t)(X[19]);
    fn_f5c0();
    X[1] = (uint64_t)(X[23] + (X[28] << 3));
    X[2] = *(uint32_t*)(X[20]);
    X[27] = (uint64_t)(X[0]);
    X[24] = (uint64_t)(X[28] << 3);
    *(uint64_t*)((X[1] + -8)) = X[0];
    if (((uint32_t)X[2]) == 0) goto loc_10538;
    X[2] = *(uint64_t*)((X[0] + 8));
    X[4] = *(uint32_t*)((X[0] + 32));
    SET_FLAGS_SUB64(X[2], 0, X[2] - (0));
    memcpy(&D[0], (void*)((X[0] + 24)), 8);
    X[2] = (uint64_t)(COND_eq() ? X[25] : X[2]);
    if (((((uint32_t)X[4]) >> 4) & 1) != 0) goto loc_10794;
    X[3] = *(uint64_t*)((X[0] + 16));
    SET_FLAGS_SUB64(X[3], 0, X[3] - (0));
    X[3] = (uint64_t)(COND_eq() ? X[25] : X[3]);
loc_10528:
    X[0] = (uint64_t)(0x18000);
    X[1] = (uint32_t)(((uint32_t)X[21]));
    X[0] = (uint64_t)(X[0] + 1784);
    fn_plt_printf();
loc_10538:
    X[1] = *(uint32_t*)((X[27] + 32));
    if (((((uint32_t)X[1]) >> 5) & 1) != 0) goto loc_109bc;
    X[0] = (uint64_t)(X[27]);
    if (((((uint32_t)X[1]) >> 4) & 1) == 0) goto loc_10598;
    X[1] = (uint64_t)(SP + X[24]);
    *(uint64_t*)((X[1] + 136)) = X[0];
    X[0] = *(uint8_t*)((X[27] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_105b0;
loc_1055c:
    X[19] = *(uint64_t*)((X[19] + 8));
    X[0] = (uint64_t)(X[28] + 1);
    if (X[19] == 0) goto loc_105c4;
loc_10568:
    X[28] = (uint64_t)(X[0]);
loc_1056c:
    X[0] = *(uint32_t*)(X[20]);
    X[21] = (uint32_t)(((uint32_t)X[28]) - 1);
    if (((uint32_t)X[0]) == 0) goto loc_104e4;
    X[2] = *(uint64_t*)((X[26] + 16));
    X[1] = (uint32_t)(((uint32_t)X[21]));
    X[3] = *(uint64_t*)((X[26] + 352));
    X[0] = *(uint64_t*)((SP + 120));
    X[2] = (uint64_t)(X[2] - X[3]);
    X[2] = (X[2] >> 5) & 0xffffffffULL;
    fn_plt_printf();
    goto loc_104e4;
loc_10598:
    fn_10368();
    X[1] = (uint64_t)(SP + X[24]);
    *(uint64_t*)((X[1] + 136)) = X[0];
    X[0] = *(uint8_t*)((X[27] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_ne()) goto loc_1055c;
loc_105b0:
    X[0] = (uint64_t)(X[27]);
    fn_f520();
    X[19] = *(uint64_t*)((X[19] + 8));
    X[0] = (uint64_t)(X[28] + 1);
    if (X[19] != 0) goto loc_10568;
loc_105c4:
    X[6] = (uint32_t)(((uint32_t)X[28]));
loc_105c8:
    X[0] = *(uint32_t*)((SP + 112));
    SET_FLAGS_SUB32(((uint32_t)X[0]), ((uint32_t)X[6]), ((uint32_t)X[0]) - (((uint32_t)X[6])));
    if (COND_le()) goto loc_10620;
    X[0] = *(uint32_t*)((SP + 112));
    X[21] = (uint64_t)(SP + 144);
    X[23] = (uint64_t)(0x3f000);
    X[21] = (uint64_t)(X[21] + (((uint64_t)(uint32_t)((uint32_t)X[6])) << 3));
    X[23] = (uint64_t)(X[23] + 2896);
    X[19] = (uint32_t)(((uint32_t)X[0]) - ((uint32_t)X[6]));
    X[25] = (uint64_t)(0);
loc_105f0:
    fn_102d0();
    *(uint64_t*)((X[21] + (X[25] << 3))) = X[0];
    X[1] = (uint64_t)(X[23] + 56);
    X[25] = (uint64_t)(X[25] + 1);
    X[1] = *(uint64_t*)((X[1] + 48));
    *(uint64_t*)((X[0] + 48)) = X[1];
    SET_FLAGS_SUB64(X[19], X[25], X[19] - (X[25]));
    if (COND_ne()) goto loc_105f0;
loc_10620:
    X[0] = (uint64_t)(0x41000);
    X[21] = (uint64_t)(X[0] + 40);
    X[2] = *(uint32_t*)((X[21] + 360));
    X[19] = *(uint64_t*)((X[21] + 16));
    X[0] = *(uint64_t*)((X[21] + 352));
    X[1] = ((int64_t)(int32_t)(X[2] << (32 - 32)) >> (32 - 32)) << 5;
    X[19] = (uint64_t)(X[19] + 32);
    *(uint64_t*)((X[21] + 16)) = X[19];
    X[3] = (uint64_t)(X[0] + X[1]);
    SET_FLAGS_SUB64(X[19], X[3], X[19] - (X[3]));
    if (COND_cs()) goto loc_107e4;
loc_1064c:
    X[1] = *(uint32_t*)((SP + 112));
    X[0] = (uint64_t)(SP + 144);
    *(uint32_t*)(X[19]) = (uint32_t)X[1];
    X[1] = *(uint64_t*)((SP + 128));
    *(uint64_t*)((X[19] + 8)) = X[1];
    *(uint64_t*)(((X[19] + 8)) + 8) = X[0];
    fn_102d0();
    *(uint64_t*)((X[19] + 24)) = X[0];
    X[1] = *(uint32_t*)(X[20]);
    if (((uint32_t)X[1]) != 0) goto loc_108d4;
    X[0] = *(uint64_t*)((SP + 128));
    X[0] = *(uint64_t*)((X[0] + 16));
    if (X[0] == 0) goto loc_10904;
loc_1067c:
    fn_f5c0();
    X[26] = (uint64_t)(X[0]);
loc_10684:
    X[0] = *(uint32_t*)(X[20]);
    if (((uint32_t)X[0]) != 0) goto loc_10880;
    X[0] = *(uint32_t*)((SP + 112));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    if (COND_le()) goto loc_108b4;
loc_10698:
    X[24] = (int64_t)(int32_t)X[0];
    X[25] = (uint64_t)(SP + 544);
    X[0] = (uint64_t)(0x41000);
    X[19] = (uint64_t)(0);
    X[21] = (uint64_t)(X[0] + 40);
    X[27] = (uint32_t)(0);
    X[23] = (uint32_t)(4);
    goto loc_106d4;
loc_106b8:
    X[3] = *(uint8_t*)((X[0] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[3]), 6, ((uint32_t)X[3]) - (6));
    if (COND_eq()) goto loc_107c4;
loc_106c4:
    X[19] = (uint64_t)(X[19] + 1);
    X[25] = (uint64_t)(X[25] + 8);
    SET_FLAGS_SUB64(X[24], X[19], X[24] - (X[19]));
    if (COND_eq()) goto loc_10708;
loc_106d4:
    X[1] = *(uint64_t*)((X[21] + 16));
    X[1] = *(uint64_t*)((X[1] + 16));
    X[0] = *(uint64_t*)((X[1] + (((uint64_t)(uint32_t)((uint32_t)X[19])) << 3)));
    X[1] = *(uint32_t*)((X[0] + 32));
    if (((((uint32_t)X[1]) >> 4) & 1) != 0) goto loc_106b8;
    SET_FLAGS_SUB64(X[0], X[26], X[0] - (X[26]));
    if (COND_eq()) goto loc_107a0;
    *(uint8_t*)((X[0] + 1)) = (uint8_t)X[23];
    X[19] = (uint64_t)(X[19] + 1);
    X[25] = (uint64_t)(X[25] + 8);
    fn_f520();
    SET_FLAGS_SUB64(X[24], X[19], X[24] - (X[19]));
    if (COND_ne()) goto loc_106d4;
loc_10708:
    X[0] = *(uint64_t*)((SP + 128));
    X[0] = *(uint8_t*)((X[0] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_108c8;
loc_10718:
    X[1] = *(uint8_t*)((X[26] + 1));
    X[0] = (uint32_t)(((uint32_t)X[1]) - 21);
    X[0] = (uint32_t)(((uint32_t)X[0]) & 255);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_ls()) goto loc_10770;
    SET_FLAGS_SUB32(((uint32_t)X[1]), 26, ((uint32_t)X[1]) - (26));
    if (COND_eq()) goto loc_10770;
    SET_FLAGS_SUB32(((uint32_t)X[1]), 4, ((uint32_t)X[1]) - (4));
    X[21] = (uint32_t)(((uint32_t)X[27]) ^ 1);
    X[0] = (uint32_t)(COND_eq() ? 1 : 0);
    SET_FLAGS_LOGIC32(((uint32_t)X[0]) & (((uint32_t)X[21])));
    if (COND_ne()) goto loc_10950;
loc_10748:
    X[0] = (uint64_t)(0x41000);
    X[19] = (uint64_t)(X[0] + 40);
    X[1] = *(uint32_t*)(X[20]);
    X[0] = *(uint64_t*)((X[19] + 16));
    X[26] = *(uint64_t*)((X[0] + 24));
    if (((uint32_t)X[1]) != 0) goto loc_10910;
loc_10760:
    X[1] = (uint64_t)(0x41000);
    X[28] = (uint64_t)(X[1] + 40);
    X[0] = (uint64_t)(X[0] - 32);
    *(uint64_t*)((X[28] + 16)) = X[0];
loc_10770:
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[0] = (uint64_t)(X[26]);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    X[27] = *(uint64_t*)((SP + 80));
    X[28] = *(uint64_t*)(((SP + 80)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    SP = (SP + 944);
    return;
loc_10794:
    X[3] = (uint64_t)(0x18000);
    X[3] = (uint64_t)(X[3] + 1528);
    goto loc_10528;
loc_107a0:
    X[0] = *(uint8_t*)((X[26] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 6, ((uint32_t)X[0]) - (6));
    if (COND_ne()) goto loc_106c4;
    X[0] = (uint32_t)(4);
    *(uint8_t*)((X[26] + 1)) = (uint8_t)X[0];
    X[27] = (uint32_t)(1);
    X[0] = (uint64_t)(X[26]);
    fn_f520();
    goto loc_106c4;
loc_107c4:
    SET_FLAGS_SUB32(((uint32_t)X[22]), ((uint32_t)X[19]), ((uint32_t)X[22]) - (((uint32_t)X[19])));
    if (COND_le()) goto loc_10814;
    X[3] = *(uint64_t*)(X[25]);
    X[1] = (uint32_t)(((uint32_t)X[1]) & 4294967288);
    X[0] = *(uint64_t*)((X[0] + 16));
    *(uint64_t*)((X[3] + 16)) = X[0];
    *(uint32_t*)((X[3] + 32)) = (uint32_t)X[1];
    goto loc_106c4;
loc_107e4:
    X[2] = (uint32_t)(((uint32_t)X[2]) + 100);
    X[19] = (uint64_t)(X[19] - X[0]);
    X[1] = (uint64_t)(X[1] + 3200);
    *(uint32_t*)((X[21] + 360)) = (uint32_t)X[2];
    X[19] = (uint64_t)(((int64_t)X[19]) >> 5);
    fn_plt_realloc();
    *(uint64_t*)((X[21] + 352)) = X[0];
    if (X[0] == 0) goto loc_109f4;
    X[19] = ((int64_t)(int32_t)(X[19] << (32 - 32)) >> (32 - 32)) << 5;
    X[19] = (uint64_t)(X[0] + X[19]);
    *(uint64_t*)((X[21] + 16)) = X[19];
    goto loc_1064c;
loc_10814:
    *(uint64_t*)((SP + 112)) = X[0];
    fn_a2e0();
    X[0] = *(uint64_t*)((SP + 112));
    X[1] = (uint32_t)(4);
    *(uint8_t*)((X[0] + 1)) = (uint8_t)X[1];
    fn_f520();
    goto loc_106c4;
loc_10830:
    X[1] = *(uint64_t*)((SP + 136));
    X[2] = (uint32_t)(((uint32_t)X[22]));
    X[3] = *(uint32_t*)((SP + 112));
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 1664);
    fn_d86c();
    goto loc_10498;
loc_1084c:
    X[0] = (uint64_t)(0x41000);
    X[4] = (uint64_t)(X[0] + 40);
    X[3] = (uint32_t)(((uint32_t)X[1]));
    X[2] = (uint32_t)(((uint32_t)X[22]));
    X[1] = *(uint64_t*)((SP + 136));
    X[0] = (uint64_t)(0x18000);
    X[5] = *(uint64_t*)((X[4] + 16));
    X[0] = (uint64_t)(X[0] + 1616);
    X[4] = *(uint64_t*)((X[4] + 352));
    X[4] = (uint64_t)(X[5] - X[4]);
    X[4] = (X[4] >> 5) & 0xffffffffULL;
    fn_plt_printf();
    goto loc_1048c;
loc_10880:
    X[0] = (uint64_t)(0x41000);
    X[2] = (uint64_t)(X[0] + 40);
    X[1] = *(uint64_t*)((SP + 136));
    X[0] = (uint64_t)(0x18000);
    X[3] = *(uint64_t*)((X[2] + 16));
    X[0] = (uint64_t)(X[0] + 1928);
    X[2] = *(uint64_t*)((X[2] + 352));
    X[2] = (uint64_t)(X[3] - X[2]);
    X[2] = (X[2] >> 5) & 0xffffffffULL;
    fn_plt_printf();
    X[0] = *(uint32_t*)((SP + 112));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    if (COND_gt()) goto loc_10698;
loc_108b4:
    X[0] = *(uint64_t*)((SP + 128));
    X[27] = (uint32_t)(0);
    X[0] = *(uint8_t*)((X[0] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_ne()) goto loc_10718;
loc_108c8:
    X[0] = *(uint64_t*)((SP + 128));
    fn_f520();
    goto loc_10718;
loc_108d4:
    X[0] = (uint64_t)(0x41000);
    X[2] = (uint64_t)(X[0] + 40);
    X[1] = *(uint64_t*)((SP + 136));
    X[0] = (uint64_t)(0x18000);
    X[2] = *(uint64_t*)((X[2] + 352));
    X[0] = (uint64_t)(X[0] + 1896);
    X[2] = (uint64_t)(X[19] - X[2]);
    X[2] = (X[2] >> 5) & 0xffffffffULL;
    fn_plt_printf();
    X[0] = *(uint64_t*)((SP + 128));
    X[0] = *(uint64_t*)((X[0] + 16));
    if (X[0] != 0) goto loc_1067c;
loc_10904:
    X[0] = (uint64_t)(0x40000);
    X[26] = *(uint64_t*)((X[0] + 1952));
    goto loc_10684;
loc_10910:
    X[0] = (uint64_t)(X[26]);
    memcpy((void*)((SP + 96)), &D[15], 8);
    fn_b4cc();
    D[15] = D[0];
    X[0] = (uint64_t)(X[26]);
    fn_b8e0();
    D[0] = D[15];
    X[1] = *(uint64_t*)((SP + 136));
    X[2] = (uint64_t)(X[0]);
    X[3] = *(uint32_t*)((X[26] + 32));
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 1960);
    fn_plt_printf();
    X[0] = *(uint64_t*)((X[19] + 16));
    memcpy(&D[15], (void*)((SP + 96)), 8);
    goto loc_10760;
loc_10950:
    X[0] = (uint64_t)(X[26]);
    fn_f520();
    goto loc_10748;
loc_1095c:
    X[0] = (uint64_t)(0x40000);
    X[0] = *(uint64_t*)((X[0] + 1952));
    *(uint64_t*)((SP + 128)) = X[0];
    goto loc_10424;
loc_1096c:
    X[0] = *(uint32_t*)((X[20] + 360));
    X[1] = (uint64_t)(32);
    X[0] = (uint32_t)(((uint32_t)X[0]) + 100);
    *(uint32_t*)((X[20] + 360)) = (uint32_t)X[0];
    X[0] = (int64_t)(int32_t)X[0];
    fn_plt_calloc();
    *(uint64_t*)((X[20] + 16)) = X[0];
    *(uint64_t*)((X[20] + 352)) = X[0];
    if (X[0] != 0) goto loc_10448;
    X[1] = *(uint64_t*)((SP + 136));
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 1568);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    *(uint64_t*)((SP + 80)) = X[27];
    *(uint64_t*)(((SP + 80)) + 8) = X[28];
    memcpy((void*)((SP + 96)), &D[15], 8);
    fn_c6a0();
loc_109b4:
    X[6] = (uint32_t)(0);
    goto loc_105c8;
loc_109bc:
    X[1] = *(uint64_t*)((X[27] + 8));
    X[0] = (uint64_t)(0x18000);
    X[2] = *(uint64_t*)((SP + 136));
    X[0] = (uint64_t)(X[0] + 1816);
    memcpy((void*)((SP + 96)), &D[15], 8);
    fn_c6a0();
loc_109d4:
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 1536);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    *(uint64_t*)((SP + 80)) = X[27];
    *(uint64_t*)(((SP + 80)) + 8) = X[28];
    memcpy((void*)((SP + 96)), &D[15], 8);
    fn_c6a0();
loc_109f4:
    X[1] = *(uint64_t*)((SP + 136));
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 1856);
    memcpy((void*)((SP + 96)), &D[15], 8);
    fn_c6a0();
loc_10a08:
    X[1] = *(uint64_t*)((SP + 136));
    X[0] = (uint64_t)(0x18000);
    X[3] = (uint32_t)(50);
    X[0] = (uint64_t)(X[0] + 1712);
    memcpy((void*)((SP + 96)), &D[15], 8);
    fn_c6a0();
}

/* Function matchop at 0x10a20 */
void fn_10a20(void) {
    SP += -80;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint32_t)(((uint32_t)X[1]));
    X[20] = (uint64_t)(X[0]);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    *(uint64_t*)((SP + 64)) = X[25];
    SET_FLAGS_SUB32(((uint32_t)X[1]), 306, ((uint32_t)X[1]) - (306));
    if (COND_eq()) goto loc_10b1c;
    X[0] = *(uint64_t*)((X[20] + 8));
    X[25] = (uint32_t)(0);
    X[24] = (uint64_t)(0x3f000);
    X[24] = *(uint64_t*)((X[24] + 3856));
    if (X[0] == 0) goto loc_10b30;
loc_10a5c:
    fn_f5c0();
    X[21] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[21]);
    fn_b8e0();
    X[1] = *(uint64_t*)(X[20]);
    X[23] = (uint64_t)(X[0]);
    X[0] = *(uint64_t*)((X[20] + 16));
    if (X[1] == 0) goto loc_10b50;
loc_10a7c:
    if (X[0] == 0) goto loc_10c78;
    fn_f5c0();
    X[22] = (uint64_t)(X[0]);
loc_10a88:
    X[0] = (uint64_t)(X[22]);
    fn_b8e0();
    X[1] = (uint32_t)(((uint32_t)X[25]));
    fn_8eb0();
    X[1] = (uint64_t)(X[23]);
    ((void(*)(void))X[24])();
    X[1] = *(uint8_t*)((X[22] + 1));
    X[20] = (uint32_t)(((uint32_t)X[0]));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 4, ((uint32_t)X[1]) - (4));
    if (COND_eq()) goto loc_10c6c;
loc_10ab0:
    X[0] = *(uint8_t*)((X[21] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_10b68;
loc_10abc:
    SET_FLAGS_SUB32(((uint32_t)X[19]), 306, ((uint32_t)X[19]) - (306));
    if (COND_eq()) goto loc_10b78;
loc_10ac4:
    SET_FLAGS_SUB32(((uint32_t)X[19]), 266, ((uint32_t)X[19]) - (266));
    if (COND_eq()) SET_FLAGS_SUB32(((uint32_t)X[20]), 1, ((uint32_t)X[20]) - (1));
    else { flag_N = (0 >> 3)&1; flag_Z = (0 >> 2)&1; flag_C = (0 >> 1)&1; flag_V = 0&1; }
    if (COND_eq()) goto loc_10adc;
    SET_FLAGS_SUB32(((uint32_t)X[19]), 267, ((uint32_t)X[19]) - (267));
    if (COND_eq()) SET_FLAGS_SUB32(((uint32_t)X[20]), 0, ((uint32_t)X[20]) - (0));
    else { flag_N = (0 >> 3)&1; flag_Z = (0 >> 2)&1; flag_C = (0 >> 1)&1; flag_V = 0&1; }
    if (COND_ne()) goto loc_10afc;
loc_10adc:
    X[0] = (uint64_t)(0x40000);
    X[25] = *(uint64_t*)((SP + 64));
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[0] = *(uint64_t*)((X[0] + 1952));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 80;
    return;
loc_10afc:
    X[0] = (uint64_t)(0x40000);
    X[25] = *(uint64_t*)((SP + 64));
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[0] = *(uint64_t*)((X[0] + 2000));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 80;
    return;
loc_10b1c:
    X[0] = *(uint64_t*)((X[20] + 8));
    X[25] = (uint32_t)(1);
    X[24] = (uint64_t)(0x3f000);
    X[24] = *(uint64_t*)((X[24] + 3608));
    if (X[0] != 0) goto loc_10a5c;
loc_10b30:
    X[0] = (uint64_t)(0x40000);
    X[21] = *(uint64_t*)((X[0] + 1952));
    X[0] = (uint64_t)(X[21]);
    fn_b8e0();
    X[1] = *(uint64_t*)(X[20]);
    X[23] = (uint64_t)(X[0]);
    X[0] = *(uint64_t*)((X[20] + 16));
    if (X[1] != 0) goto loc_10a7c;
loc_10b50:
    X[1] = (uint64_t)(X[23]);
    ((void(*)(void))X[24])();
    X[20] = (uint32_t)(((uint32_t)X[0]));
    X[0] = *(uint8_t*)((X[21] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_ne()) goto loc_10abc;
loc_10b68:
    X[0] = (uint64_t)(X[21]);
    fn_f520();
    SET_FLAGS_SUB32(((uint32_t)X[19]), 306, ((uint32_t)X[19]) - (306));
    if (COND_ne()) goto loc_10ac4;
loc_10b78:
    X[22] = (uint64_t)(0x3f000);
    X[22] = *(uint64_t*)((X[22] + 3840));
    X[20] = *(uint32_t*)(X[22]);
    memcpy((void*)((SP + 72)), &D[15], 8);
    D[15] = (double)0;
    if (((((uint32_t)X[20]) >> 31) & 1) != 0) goto loc_10c14;
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3800));
    X[0] = (uint64_t)(X[23]);
    X[21] = *(uint64_t*)(X[1]);
    X[19] = (uint64_t)(X[21] - X[23]);
    X[25] = (uint32_t)(((uint32_t)X[19]));
    fn_plt_strlen();
    SET_FLAGS_SUB32(((uint32_t)X[19]), ((uint32_t)X[0]), ((uint32_t)X[19]) - (((uint32_t)X[0])));
    if (COND_gt()) goto loc_10c8c;
    if (((((uint32_t)X[19]) >> 31) & 1) != 0) goto loc_10c84;
    X[19] = (uint32_t)(0);
    X[24] = (uint32_t)(0);
loc_10bc0:
    X[0] = (uint64_t)(X[23] + ((int64_t)(int32_t)((uint32_t)X[24])));
    fn_f044();
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    X[19] = (uint32_t)(((uint32_t)X[19]) + 1);
    X[2] = (uint32_t)(COND_gt() ? ((uint32_t)X[0]) : (0U + 1));
    X[24] = (uint32_t)(((uint32_t)X[24]) + ((uint32_t)X[2]));
    SET_FLAGS_SUB32(((uint32_t)X[25]), ((uint32_t)X[24]), ((uint32_t)X[25]) - (((uint32_t)X[24])));
    if (COND_ge()) goto loc_10bc0;
loc_10be0:
    X[24] = (uint32_t)(0);
    if (((uint32_t)X[20]) == 0) goto loc_10c0c;
    X[23] = (uint32_t)(0);
loc_10bec:
    X[0] = (uint64_t)(X[21] + ((int64_t)(int32_t)((uint32_t)X[23])));
    fn_f044();
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    X[24] = (uint32_t)(((uint32_t)X[24]) + 1);
    X[0] = (uint32_t)(COND_gt() ? ((uint32_t)X[0]) : (0U + 1));
    X[23] = (uint32_t)(((uint32_t)X[23]) + ((uint32_t)X[0]));
    SET_FLAGS_SUB32(((uint32_t)X[20]), ((uint32_t)X[23]), ((uint32_t)X[20]) - (((uint32_t)X[23])));
    if (COND_gt()) goto loc_10bec;
loc_10c0c:
    D[15] = (double)(int32_t)X[19];
    *(uint32_t*)(X[22]) = (uint32_t)X[24];
loc_10c14:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3592));
    D[0] = D[15];
    X[0] = *(uint64_t*)(X[0]);
    fn_ae40();
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 4024));
    X[1] = *(uint32_t*)(X[22]);
    X[0] = *(uint64_t*)(X[0]);
    D[0] = (double)(int32_t)X[1];
    fn_ae40();
    fn_102d0();
    memcpy((void*)((X[0] + 24)), &D[15], 8);
    X[1] = (uint32_t)(1);
    *(uint32_t*)((X[0] + 32)) = (uint32_t)X[1];
    X[25] = *(uint64_t*)((SP + 64));
    memcpy(&D[15], (void*)((SP + 72)), 8);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 80;
    return;
loc_10c6c:
    X[0] = (uint64_t)(X[22]);
    fn_f520();
    goto loc_10ab0;
loc_10c78:
    X[0] = (uint64_t)(0x40000);
    X[22] = *(uint64_t*)((X[0] + 1952));
    goto loc_10a88;
loc_10c84:
    X[19] = (uint32_t)(0);
    goto loc_10be0;
loc_10c8c:
    X[19] = (uint32_t)(4294967295);
    goto loc_10be0;
    /* nop */
    /* nop */
    /* nop */
}

/* Function awkgetline at 0x10ca0 */
void fn_10ca0(void) {
    SP += -80;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[21] = (uint64_t)(0x3f000);
    X[21] = *(uint64_t*)((X[21] + 3696));
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint64_t)(X[0]);
    X[0] = *(uint32_t*)(X[21]);
    *(uint32_t*)((SP + 60)) = (uint32_t)X[0];
    X[0] = (int64_t)(int32_t)X[0];
    fn_plt_malloc();
    *(uint64_t*)((SP + 64)) = X[0];
    if (X[0] == 0) goto loc_10ed4;
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3680));
    X[0] = *(uint64_t*)(X[0]);
    fn_plt_fflush();
    fn_102d0();
    X[20] = (uint64_t)(X[0]);
    X[1] = *(uint64_t*)((X[19] + 8));
    if (X[1] == 0) goto loc_10df8;
    X[0] = *(uint64_t*)((X[19] + 16));
    if (X[0] == 0) goto loc_10ea0;
    fn_f5c0();
    X[22] = (uint64_t)(X[0]);
    X[1] = *(uint64_t*)((X[19] + 8));
loc_10d08:
    X[0] = (uint64_t)(X[1]);
    fn_a1f0();
    X[21] = (uint32_t)(((uint32_t)X[0]));
    SET_FLAGS_SUB32(((uint32_t)X[21]), 124, ((uint32_t)X[21]) - (124));
    X[1] = (uint32_t)(287);
    X[0] = (uint64_t)(X[22]);
    X[21] = (uint32_t)(COND_ne() ? ((uint32_t)X[21]) : ((uint32_t)X[1]));
    fn_b8e0();
    X[1] = (uint64_t)(X[0]);
    X[0] = *(uint8_t*)(X[0]);
    if (((uint32_t)X[0]) == 0) goto loc_10ee0;
    X[0] = (uint32_t)(((uint32_t)X[21]));
    X[2] = (uint64_t)(SP + 59);
    fn_ea30();
    X[21] = (uint64_t)(X[0]);
    X[1] = *(uint8_t*)((X[22] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 4, ((uint32_t)X[1]) - (4));
    if (COND_eq()) goto loc_10e94;
loc_10d50:
    D[0] = -1.0;
    if (X[21] == 0) goto loc_10dd4;
    X[3] = *(uint8_t*)((SP + 59));
    X[2] = (uint64_t)(X[21]);
    X[1] = (uint64_t)(SP + 60);
    X[0] = (uint64_t)(SP + 64);
    fn_cbc0();
    X[21] = (uint32_t)(((uint32_t)X[0]));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    if (COND_le()) goto loc_10dd0;
    X[0] = *(uint64_t*)(X[19]);
    if (X[0] == 0) goto loc_10e38;
    fn_f5c0();
    X[19] = (uint64_t)(X[0]);
    X[1] = *(uint64_t*)((SP + 64));
loc_10d8c:
    fn_b5e8();
    X[0] = *(uint64_t*)((X[19] + 16));
    X[3] = (uint64_t)(SP + 72);
    X[2] = (uint64_t)(0);
    X[1] = (uint32_t)(0);
    fn_da60();
    if (((((uint32_t)X[0]) >> 0) & 1) == 0) goto loc_10dbc;
    X[0] = *(uint32_t*)((X[19] + 32));
    memcpy(&D[31], (void*)((SP + 72)), 8);
    X[0] = (uint32_t)(((uint32_t)X[0]) | 1);
    *(uint32_t*)((X[19] + 32)) = (uint32_t)X[0];
    memcpy((void*)((X[19] + 24)), &D[31], 8);
loc_10dbc:
    X[0] = *(uint8_t*)((X[19] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_ne()) goto loc_10dd0;
    X[0] = (uint64_t)(X[19]);
    fn_f520();
loc_10dd0:
    D[0] = (double)(int32_t)X[21];
loc_10dd4:
    X[0] = (uint64_t)(X[20]);
    fn_ae40();
    X[0] = *(uint64_t*)((SP + 64));
    fn_plt_free();
    X[0] = (uint64_t)(X[20]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 80;
    return;
loc_10df8:
    X[0] = *(uint64_t*)(X[19]);
    if (X[0] == 0) goto loc_10eac;
    X[1] = (uint64_t)(SP + 60);
    X[0] = (uint64_t)(SP + 64);
    X[2] = (uint32_t)(0);
    fn_de60();
    X[21] = (uint32_t)(((uint32_t)X[0]));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    if (COND_le()) goto loc_10dd0;
    X[0] = *(uint64_t*)(X[19]);
    if (X[0] == 0) goto loc_10ec8;
    fn_f5c0();
    X[19] = (uint64_t)(X[0]);
loc_10e2c:
    X[1] = *(uint64_t*)((SP + 64));
    X[0] = (uint64_t)(X[19]);
    goto loc_10d8c;
loc_10e38:
    X[19] = (uint64_t)(0x3f000);
    X[19] = *(uint64_t*)((X[19] + 3792));
    X[1] = *(uint64_t*)((SP + 64));
    X[0] = *(uint64_t*)(X[19]);
    X[0] = *(uint64_t*)(X[0]);
    fn_b5e8();
    X[0] = *(uint64_t*)(X[19]);
    X[3] = (uint64_t)(SP + 72);
    X[2] = (uint64_t)(0);
    X[1] = (uint32_t)(0);
    X[0] = *(uint64_t*)(X[0]);
    X[0] = *(uint64_t*)((X[0] + 16));
    fn_da60();
    D[0] = (double)(int32_t)X[21];
    if (((((uint32_t)X[0]) >> 0) & 1) == 0) goto loc_10dd4;
    X[0] = *(uint64_t*)(X[19]);
    memcpy(&D[31], (void*)((SP + 72)), 8);
    X[0] = *(uint64_t*)(X[0]);
    X[1] = *(uint32_t*)((X[0] + 32));
    memcpy((void*)((X[0] + 24)), &D[31], 8);
    X[1] = (uint32_t)(((uint32_t)X[1]) | 1);
    *(uint32_t*)((X[0] + 32)) = (uint32_t)X[1];
    goto loc_10dd4;
loc_10e94:
    X[0] = (uint64_t)(X[22]);
    fn_f520();
    goto loc_10d50;
loc_10ea0:
    X[0] = (uint64_t)(0x40000);
    X[22] = *(uint64_t*)((X[0] + 1952));
    goto loc_10d08;
loc_10eac:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3544));
    X[1] = (uint64_t)(X[21]);
    X[2] = (uint32_t)(1);
    fn_de60();
    D[0] = (double)(int32_t)X[0];
    goto loc_10dd4;
loc_10ec8:
    X[0] = (uint64_t)(0x40000);
    X[19] = *(uint64_t*)((X[0] + 1952));
    goto loc_10e2c;
loc_10ed4:
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 1984);
    fn_c6a0();
loc_10ee0:
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 2016);
    fn_c6a0();
}

/* Function indirect at 0x10eec */
void fn_10eec(void) {
    SP += -48;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[0] = *(uint64_t*)(X[0]);
    if (X[0] == 0) goto loc_10fac;
    fn_f5c0();
    X[19] = (uint64_t)(X[0]);
loc_10f08:
    X[0] = (uint64_t)(X[19]);
    fn_b4cc();
    X[0] = (uint64_t)(281474972516352);
    X[0] = (X[0] & -0xffff000000000001ULL) | 0x41df000000000000ULL;
    memcpy(&D[31], &X[0], 8);
    SET_FLAGS_FCMP(D[0], D[31]);
    if (COND_gt()) goto loc_10fb8;
    X[20] = (uint32_t)(int32_t)D[0];
    if (((uint32_t)X[20]) == 0) goto loc_10f54;
    X[0] = *(uint8_t*)((X[19] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_10f88;
loc_10f38:
    X[0] = (uint32_t)(((uint32_t)X[20]));
    fn_d260();
    X[1] = (uint32_t)(257);
    *(uint16_t*)(X[0]) = (uint16_t)X[1];
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_10f54:
    X[0] = (uint64_t)(X[19]);
    *(uint64_t*)((SP + 32)) = X[21];
    fn_b8e0();
    X[21] = (uint64_t)(X[0]);
    X[3] = (uint64_t)(0);
    X[2] = (uint64_t)(0);
    X[1] = (uint32_t)(0);
    fn_da60();
    if (((((uint32_t)X[0]) >> 0) & 1) == 0) goto loc_10fcc;
    X[0] = *(uint8_t*)((X[19] + 1));
    X[21] = *(uint64_t*)((SP + 32));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_ne()) goto loc_10f38;
loc_10f88:
    X[0] = (uint64_t)(X[19]);
    fn_f520();
    X[0] = (uint32_t)(((uint32_t)X[20]));
    fn_d260();
    X[1] = (uint32_t)(257);
    *(uint16_t*)(X[0]) = (uint16_t)X[1];
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_10fac:
    X[0] = (uint64_t)(0x40000);
    X[19] = *(uint64_t*)((X[0] + 1952));
    goto loc_10f08;
loc_10fb8:
    X[1] = *(uint64_t*)((X[19] + 8));
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 2056);
    *(uint64_t*)((SP + 32)) = X[21];
    fn_c6a0();
loc_10fcc:
    X[2] = *(uint64_t*)((X[19] + 8));
    X[0] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[21]);
    X[0] = (uint64_t)(X[0] + 2096);
    fn_c6a0();
}

/* Function substr at 0x10fe0 */
void fn_10fe0(void) {
    SP += -96;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint64_t)(X[0]);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    X[0] = *(uint64_t*)(X[0]);
    if (X[0] == 0) goto loc_11220;
    fn_f5c0();
    X[21] = (uint64_t)(X[0]);
    X[0] = *(uint64_t*)((X[19] + 8));
    if (X[0] == 0) goto loc_11230;
loc_11014:
    fn_f5c0();
    X[25] = (uint64_t)(X[0]);
loc_1101c:
    X[24] = *(uint64_t*)((X[19] + 16));
    if (X[24] == 0) goto loc_11030;
    X[0] = (uint64_t)(X[24]);
    fn_f5c0();
    X[24] = (uint64_t)(X[0]);
loc_11030:
    X[0] = (uint64_t)(X[21]);
    fn_b8e0();
    X[20] = (uint64_t)(X[0]);
    fn_f2c0();
    X[22] = (uint32_t)(((uint32_t)X[0]));
    X[26] = (uint32_t)(((uint32_t)X[0]) + 1);
    if (((uint32_t)X[0]) == 0) goto loc_111c4;
    X[0] = (uint64_t)(X[25]);
    *(uint64_t*)((SP + 80)) = X[27];
    fn_b4cc();
    X[1] = (uint32_t)(int32_t)D[0];
    SET_FLAGS_SUB32(((uint32_t)X[1]), 0, ((uint32_t)X[1]) - (0));
    if (COND_le()) goto loc_11168;
    SET_FLAGS_SUB32(((uint32_t)X[26]), ((uint32_t)X[1]), ((uint32_t)X[26]) - (((uint32_t)X[1])));
    X[0] = *(uint8_t*)((X[25] + 1));
    X[27] = (uint32_t)(COND_le() ? ((uint32_t)X[26]) : ((uint32_t)X[1]));
    X[23] = (uint32_t)(((uint32_t)X[27]) - 1);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_1117c;
loc_1107c:
    X[0] = *(uint64_t*)((X[19] + 16));
    if (X[0] == 0) goto loc_1118c;
loc_11084:
    X[0] = (uint64_t)(X[24]);
    fn_b4cc();
    X[0] = *(uint8_t*)((X[24] + 1));
    X[22] = (uint32_t)(int32_t)D[0];
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_11284;
loc_1109c:
    X[19] = (uint32_t)(((uint32_t)X[23]));
    X[2] = (uint32_t)(0);
    if (((((uint32_t)X[22]) >> 31) & 1) == 0) goto loc_1118c;
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) != 0) goto loc_111ac;
loc_110b8:
    fn_102d0();
    X[22] = (uint64_t)(X[0]);
    if (((uint32_t)X[23]) == 0) goto loc_11264;
    X[24] = (uint64_t)(X[20]);
    X[25] = (uint32_t)(0);
loc_110cc:
    X[0] = (uint64_t)(X[24]);
    fn_f044();
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    X[2] = (uint32_t)(COND_gt() ? ((uint32_t)X[0]) : (0U + 1));
    tmp_a = ((uint32_t)X[23]); tmp_b = 1;
    tmp_res = tmp_a - tmp_b;
    X[23] = (uint32_t)(tmp_res);
    SET_FLAGS_SUB32(tmp_a, tmp_b, tmp_res);
    X[25] = (uint32_t)(((uint32_t)X[25]) + ((uint32_t)X[2]));
    X[24] = (uint64_t)(X[24] + ((int64_t)(int32_t)((uint32_t)X[2])));
    if (COND_ne()) goto loc_110cc;
    X[25] = (uint64_t)(X[20] + ((int64_t)(int32_t)((uint32_t)X[25])));
loc_110f0:
    SET_FLAGS_SUB32(((uint32_t)X[19]), 0, ((uint32_t)X[19]) - (0));
    if (COND_le()) goto loc_11124;
    X[23] = (uint64_t)(X[20]);
    X[24] = (uint32_t)(0);
loc_11100:
    X[0] = (uint64_t)(X[23]);
    fn_f044();
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    X[1] = (uint32_t)(COND_gt() ? ((uint32_t)X[0]) : (0U + 1));
    tmp_a = ((uint32_t)X[19]); tmp_b = 1;
    tmp_res = tmp_a - tmp_b;
    X[19] = (uint32_t)(tmp_res);
    SET_FLAGS_SUB32(tmp_a, tmp_b, tmp_res);
    X[24] = (uint32_t)(((uint32_t)X[24]) + ((uint32_t)X[1]));
    X[23] = (uint64_t)(X[23] + ((int64_t)(int32_t)((uint32_t)X[1])));
    if (COND_ne()) goto loc_11100;
    X[20] = (uint64_t)(X[20] + ((int64_t)(int32_t)((uint32_t)X[24])));
loc_11124:
    X[19] = *(uint8_t*)(X[20]);
    X[1] = (uint64_t)(X[25]);
    *(uint8_t*)(X[20]) = 0;
    X[0] = (uint64_t)(X[22]);
    fn_b5e8();
    *(uint8_t*)(X[20]) = (uint8_t)X[19];
    X[0] = *(uint8_t*)((X[21] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_1123c;
    X[27] = *(uint64_t*)((SP + 80));
    X[0] = (uint64_t)(X[22]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 96;
    return;
loc_11168:
    X[0] = *(uint8_t*)((X[25] + 1));
    X[23] = (uint32_t)(0);
    X[27] = (uint32_t)(1);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_ne()) goto loc_1107c;
loc_1117c:
    X[0] = (uint64_t)(X[25]);
    fn_f520();
    X[0] = *(uint64_t*)((X[19] + 16));
    if (X[0] != 0) goto loc_11084;
loc_1118c:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[26] = (uint32_t)(((uint32_t)X[26]) - ((uint32_t)X[27]));
    SET_FLAGS_SUB32(((uint32_t)X[26]), ((uint32_t)X[22]), ((uint32_t)X[26]) - (((uint32_t)X[22])));
    X[2] = (uint32_t)(COND_le() ? ((uint32_t)X[26]) : ((uint32_t)X[22]));
    X[0] = *(uint32_t*)(X[0]);
    X[19] = (uint32_t)(((uint32_t)X[2]) + ((uint32_t)X[23]));
    if (((uint32_t)X[0]) == 0) goto loc_110b8;
loc_111ac:
    X[1] = (uint32_t)(((uint32_t)X[27]));
    X[3] = (uint64_t)(X[20]);
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 2128);
    fn_plt_printf();
    goto loc_110b8;
loc_111c4:
    X[0] = *(uint8_t*)((X[21] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_11278;
loc_111d0:
    X[0] = *(uint8_t*)((X[25] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_1126c;
loc_111dc:
    X[0] = *(uint64_t*)((X[19] + 16));
    if (X[0] == 0) goto loc_111f0;
    X[0] = *(uint8_t*)((X[24] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_11290;
loc_111f0:
    fn_102d0();
    X[22] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[1] + 4088);
    fn_b5e8();
    X[0] = (uint64_t)(X[22]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 96;
    return;
loc_11220:
    X[0] = (uint64_t)(0x40000);
    X[21] = *(uint64_t*)((X[0] + 1952));
    X[0] = *(uint64_t*)((X[19] + 8));
    if (X[0] != 0) goto loc_11014;
loc_11230:
    X[0] = (uint64_t)(0x40000);
    X[25] = *(uint64_t*)((X[0] + 1952));
    goto loc_1101c;
loc_1123c:
    X[0] = (uint64_t)(X[21]);
    fn_f520();
    X[27] = *(uint64_t*)((SP + 80));
    X[0] = (uint64_t)(X[22]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 96;
    return;
loc_11264:
    X[25] = (uint64_t)(X[20]);
    goto loc_110f0;
loc_1126c:
    X[0] = (uint64_t)(X[25]);
    fn_f520();
    goto loc_111dc;
loc_11278:
    X[0] = (uint64_t)(X[21]);
    fn_f520();
    goto loc_111d0;
loc_11284:
    X[0] = (uint64_t)(X[24]);
    fn_f520();
    goto loc_1109c;
loc_11290:
    X[0] = (uint64_t)(X[24]);
    fn_f520();
    goto loc_111f0;
    /* nop */
}

/* Function sindex at 0x112a0 */
void fn_112a0(void) {
    SP += -80;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint64_t)(X[0]);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    memcpy((void*)((SP + 64)), &D[14], 8);
    memcpy((void*)(((SP + 64)) + 8), &D[15], 8);
    X[0] = *(uint64_t*)(X[0]);
    if (X[0] == 0) goto loc_113f8;
    fn_f5c0();
    X[23] = (uint64_t)(X[0]);
loc_112cc:
    X[0] = (uint64_t)(X[23]);
    fn_b8e0();
    X[1] = *(uint64_t*)((X[19] + 8));
    X[20] = (uint64_t)(X[0]);
    if (X[1] == 0) goto loc_113ec;
    X[0] = (uint64_t)(X[1]);
    fn_f5c0();
    X[22] = (uint64_t)(X[0]);
loc_112ec:
    X[0] = (uint64_t)(X[22]);
    fn_b8e0();
    X[19] = (uint64_t)(X[0]);
    fn_102d0();
    X[1] = *(uint8_t*)(X[20]);
    X[21] = (uint64_t)(X[0]);
    if (((uint32_t)X[1]) == 0) goto loc_113bc;
    X[5] = *(uint8_t*)(X[19]);
    X[1] = (uint64_t)(X[20]);
    if (((uint32_t)X[5]) != 0) goto loc_11398;
loc_11314:
    tmp_a = X[1]; tmp_b = X[20];
    tmp_res = tmp_a - tmp_b;
    X[19] = (uint64_t)(tmp_res);
    SET_FLAGS_SUB64(tmp_a, tmp_b, tmp_res);
    if (COND_mi()) goto loc_113bc;
    D[15] = (double)0;
    X[24] = (uint32_t)(0);
    X[0] = (uint64_t)(0);
    D[14] = 1.0;
loc_1132c:
    X[0] = (uint64_t)(X[20] + X[0]);
    fn_f044();
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    D[15] = D[15] + D[14];
    X[1] = (uint32_t)(COND_gt() ? ((uint32_t)X[0]) : (0U + 1));
    X[24] = (uint32_t)(((uint32_t)X[24]) + ((uint32_t)X[1]));
    X[0] = (int64_t)(int32_t)X[24];
    SET_FLAGS_SUB64(X[0], X[19], X[0] - (X[19]));
    if (COND_le()) goto loc_1132c;
    X[0] = *(uint8_t*)((X[23] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_113cc;
loc_1135c:
    X[0] = *(uint8_t*)((X[22] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_113e0;
loc_11368:
    D[0] = D[15];
    X[0] = (uint64_t)(X[21]);
    fn_ae40();
    X[0] = (uint64_t)(X[21]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    memcpy(&D[14], (void*)((SP + 64)), 8);
    memcpy(&D[15], (void*)(((SP + 64)) + 8), 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 80;
    return;
loc_11390:
    X[1] += 1;
    X[2] = *(uint8_t*)(X[1]);
    if (((uint32_t)X[2]) == 0) goto loc_113bc;
loc_11398:
    X[3] = (uint32_t)(((uint32_t)X[5]));
    X[2] = (uint64_t)(0);
loc_113a0:
    X[4] = *(uint8_t*)((X[1] + X[2]));
    SET_FLAGS_SUB32(((uint32_t)X[4]), ((uint32_t)X[3]), ((uint32_t)X[4]) - (((uint32_t)X[3])));
    if (COND_ne()) goto loc_11390;
    X[2] = (uint64_t)(X[2] + 1);
    X[3] = *(uint8_t*)((X[19] + X[2]));
    if (((uint32_t)X[3]) != 0) goto loc_113a0;
    goto loc_11314;
loc_113bc:
    X[0] = *(uint8_t*)((X[23] + 1));
    D[15] = (double)0;
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_ne()) goto loc_1135c;
loc_113cc:
    X[0] = (uint64_t)(X[23]);
    fn_f520();
    X[0] = *(uint8_t*)((X[22] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_ne()) goto loc_11368;
loc_113e0:
    X[0] = (uint64_t)(X[22]);
    fn_f520();
    goto loc_11368;
loc_113ec:
    X[0] = (uint64_t)(0x40000);
    X[22] = *(uint64_t*)((X[0] + 1952));
    goto loc_112ec;
loc_113f8:
    X[0] = (uint64_t)(0x40000);
    X[23] = *(uint64_t*)((X[0] + 1952));
    goto loc_112cc;
}

/* Function has_utf8 at 0x11404 */
void fn_11404(void) {
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    X[19] = (uint64_t)(X[0]);
    X[0] = *(uint8_t*)(X[0]);
    if (((uint32_t)X[0]) != 0) goto loc_11428;
    goto loc_11448;
loc_11420:
    X[19] += 1;
    X[0] = *(uint8_t*)(X[19]);
    if (((uint32_t)X[0]) == 0) goto loc_1143c;
loc_11428:
    X[0] = (uint64_t)(X[19]);
    fn_f044();
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_le()) goto loc_11420;
    X[0] = (uint32_t)(1);
loc_1143c:
    X[19] = *(uint64_t*)((SP + 16));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_11448:
    X[0] = (uint32_t)(0);
    goto loc_1143c;
}

/* Function format at 0x11450 */
void fn_11450(void) {
    SP += -320;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint64_t)(0x3f000);
    X[20] = *(uint64_t*)((X[20] + 3696));
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    X[23] = (uint64_t)(0x40000);
    *(uint64_t*)((SP + 80)) = X[27];
    *(uint64_t*)(((SP + 80)) + 8) = X[28];
    X[27] = (uint64_t)(X[3]);
    X[21] = *(uint64_t*)(X[0]);
    *(uint64_t*)((SP + 168)) = X[1];
    X[19] = *(uint32_t*)(X[1]);
    X[22] = *(uint32_t*)(X[20]);
    *(uint64_t*)((SP + 152)) = X[2];
    *(uint64_t*)(((SP + 152)) + 8) = X[0];
    X[0] = *(uint8_t*)((X[23] + 1496));
    *(uint32_t*)((SP + 176)) = (uint32_t)X[22];
    *(uint32_t*)(((SP + 176)) + 4) = (uint32_t)X[19];
    *(uint64_t*)((SP + 208)) = X[21];
    if (((((uint32_t)X[0]) >> 0) & 1) != 0) goto loc_11f20;
loc_1149c:
    X[0] = (int64_t)(int32_t)X[22];
    *(uint64_t*)((SP + 192)) = X[21];
    fn_plt_malloc();
    *(uint64_t*)((SP + 184)) = X[0];
    X[28] = (uint64_t)(X[0]);
    if (X[0] == 0) goto loc_12364;
    X[0] = *(uint64_t*)((SP + 152));
    X[0] = *(uint8_t*)(X[0]);
    if (((uint32_t)X[0]) == 0) goto loc_1231c;
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 2232);
    *(uint64_t*)((SP + 144)) = X[0];
    X[0] = (uint64_t)(SP + 192);
    *(uint64_t*)((SP + 104)) = X[0];
    X[0] = (uint64_t)(SP + 180);
    X[19] = *(uint64_t*)((SP + 152));
    X[23] = (uint64_t)(X[21]);
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    X[25] = (uint64_t)(0x18000);
    X[25] = (uint64_t)(X[25] + 2296);
    *(uint64_t*)((SP + 96)) = X[0];
    X[0] = (uint64_t)(SP + 208);
    *(uint64_t*)((SP + 112)) = X[0];
    goto loc_11514;
loc_114fc:
    X[21] = (uint64_t)(X[22] + 1);
    X[19] = (uint64_t)(X[19] + 1);
    *(uint64_t*)((SP + 192)) = X[21];
    *(uint8_t*)(X[22]) = (uint8_t)X[0];
loc_1150c:
    X[0] = *(uint8_t*)(X[19]);
    if (((uint32_t)X[0]) == 0) goto loc_1156c;
loc_11514:
    X[1] = *(uint64_t*)((SP + 96));
    X[4] = *(uint64_t*)(((SP + 96)) + 8);
    X[0] = (uint64_t)(0x18000);
    X[3] = *(uint32_t*)(X[20]);
    X[5] = (uint64_t)(X[0] + 2224);
    X[0] = *(uint64_t*)((SP + 112));
    X[2] = (uint64_t)(X[21] + 51);
    X[2] = (uint32_t)(((uint32_t)X[2]) - ((uint32_t)X[23]));
    fn_ee30();
    X[0] = *(uint8_t*)(X[19]);
    X[22] = *(uint64_t*)((SP + 192));
    X[23] = *(uint64_t*)((SP + 208));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 37, ((uint32_t)X[0]) - (37));
    if (COND_ne()) goto loc_114fc;
    X[0] = *(uint8_t*)((X[19] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 37, ((uint32_t)X[0]) - (37));
    if (COND_ne()) goto loc_115e0;
    X[21] = (uint64_t)(X[22] + 1);
    X[19] = (uint64_t)(X[19] + 2);
    *(uint64_t*)((SP + 192)) = X[21];
    *(uint8_t*)(X[22]) = (uint8_t)X[0];
    X[0] = *(uint8_t*)(X[19]);
    if (((uint32_t)X[0]) != 0) goto loc_11514;
loc_1156c:
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    X[20] = (uint32_t)(((uint32_t)X[21]) - ((uint32_t)X[23]));
    X[19] = *(uint32_t*)((SP + 180));
loc_11578:
    *(uint8_t*)(X[21]) = 0;
    X[0] = (uint64_t)(X[28]);
    fn_plt_free();
    if (X[27] != 0) goto loc_11594;
    goto loc_115b4;
loc_1158c:
    X[27] = *(uint64_t*)((X[27] + 8));
    if (X[27] == 0) goto loc_115b4;
loc_11594:
    X[0] = (uint64_t)(X[27]);
    fn_f5c0();
    X[1] = *(uint8_t*)((X[0] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 4, ((uint32_t)X[1]) - (4));
    if (COND_ne()) goto loc_1158c;
    fn_f520();
    X[27] = *(uint64_t*)((X[27] + 8));
    if (X[27] != 0) goto loc_11594;
loc_115b4:
    X[0] = *(uint64_t*)((SP + 160));
    *(uint64_t*)(X[0]) = X[23];
    X[0] = *(uint64_t*)((SP + 168));
    *(uint32_t*)(X[0]) = (uint32_t)X[19];
    X[0] = (uint32_t)(((uint32_t)X[20]));
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[27] = *(uint64_t*)((SP + 80));
    X[28] = *(uint64_t*)(((SP + 80)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 320;
    return;
loc_115e0:
    X[2] = (uint32_t)(10);
    X[1] = (uint64_t)(0);
    X[0] = (uint64_t)(X[19] + 1);
    fn_plt_strtol();
    X[1] = *(uint64_t*)((SP + 96));
    X[4] = *(uint64_t*)(((SP + 96)) + 8);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    X[21] = (uint32_t)(COND_lt() ? -((uint32_t)X[0]) : ((uint32_t)X[0]));
    X[3] = *(uint32_t*)(X[20]);
    X[5] = *(uint64_t*)((SP + 144));
    X[26] = (uint32_t)(((uint32_t)X[0]));
    X[0] = *(uint64_t*)((SP + 112));
    X[24] = (int64_t)(int32_t)X[21];
    X[24] = (uint64_t)(X[24] + 1);
    X[2] = (uint64_t)(X[22] + X[24]);
    X[2] = (uint32_t)(((uint32_t)X[2]) - ((uint32_t)X[23]));
    fn_ee30();
    X[0] = *(uint8_t*)(X[19]);
    X[7] = (uint64_t)(X[28] + 1);
    *(uint64_t*)((SP + 200)) = X[7];
    *(uint8_t*)(X[28]) = (uint8_t)X[0];
    if (((uint32_t)X[0]) == 0) goto loc_116fc;
    X[21] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(0x17000);
    X[21] = (uint64_t)(X[21] + 2240);
    X[0] = (uint64_t)(X[0] + 3776);
    X[2] = (uint64_t)(X[28]);
    X[24] = (uint64_t)(SP + 200);
    X[23] = (uint64_t)(SP + 176);
    X[22] = (uint64_t)(SP + 184);
    *(uint64_t*)((SP + 136)) = X[0];
    goto loc_11678;
loc_1165c:
    X[7] = *(uint64_t*)((SP + 200));
    X[28] = (uint64_t)(X[7] - 1);
loc_11664:
    X[19] += 1;
    X[0] = *(uint8_t*)(X[19]);
    *(uint8_t*)(X[28]) = (uint8_t)X[0];
    *(uint64_t*)((SP + 200)) = X[7];
    if (((uint32_t)X[0]) == 0) goto loc_116ec;
loc_11674:
    X[2] = *(uint64_t*)((SP + 184));
loc_11678:
    X[28] = (uint64_t)(X[28] + 52);
    X[3] = *(uint32_t*)(X[20]);
    X[2] = (uint32_t)(((uint32_t)X[28]) - ((uint32_t)X[2]));
    X[5] = (uint64_t)(X[21]);
    X[4] = (uint64_t)(X[24]);
    X[1] = (uint64_t)(X[23]);
    X[0] = (uint64_t)(X[22]);
    fn_ee30();
    if (((uint32_t)X[0]) == 0) goto loc_122ec;
    X[28] = *(uint8_t*)(X[19]);
    X[0] = (uint64_t)(X[25]);
    X[1] = (uint32_t)(((uint32_t)X[28]));
    fn_plt_strchr();
    if (X[0] != 0) goto loc_1165c;
    fn_plt___ctype_b_loc();
    X[0] = *(uint64_t*)(X[0]);
    X[2] = (X[28] & 0xffULL) << 1;
    X[0] = *(uint16_t*)((X[0] + X[2]));
    if (((((uint32_t)X[0]) >> 10) & 1) != 0) goto loc_11bd8;
    SET_FLAGS_SUB32(((uint32_t)X[28]), 36, ((uint32_t)X[28]) - (36));
    if (COND_eq()) goto loc_12310;
    SET_FLAGS_SUB32(((uint32_t)X[28]), 42, ((uint32_t)X[28]) - (42));
    if (COND_eq()) goto loc_11938;
    X[28] = *(uint64_t*)((SP + 200));
    X[19] += 1;
    X[0] = *(uint8_t*)(X[19]);
    X[7] = (uint64_t)(X[28] + 1);
    *(uint64_t*)((SP + 200)) = X[7];
    *(uint8_t*)(X[28]) = (uint8_t)X[0];
    if (((uint32_t)X[0]) != 0) goto loc_11674;
loc_116ec:
    SET_FLAGS_SUB32(((uint32_t)X[26]), 0, ((uint32_t)X[26]) - (0));
    X[21] = (uint32_t)(COND_lt() ? -((uint32_t)X[26]) : ((uint32_t)X[26]));
    X[24] = (int64_t)(int32_t)X[21];
    X[24] = (uint64_t)(X[24] + 1);
loc_116fc:
    *(uint8_t*)(X[7]) = 0;
    X[5] = (uint64_t)(0x18000);
    X[0] = *(uint64_t*)((SP + 112));
    X[5] = (uint64_t)(X[5] + 2384);
    X[1] = *(uint64_t*)((SP + 96));
    X[4] = *(uint64_t*)(((SP + 96)) + 8);
    *(uint64_t*)((SP + 120)) = X[7];
    X[2] = *(uint64_t*)((SP + 192));
    X[6] = *(uint64_t*)((SP + 208));
    X[2] = (uint64_t)(X[2] + X[24]);
    X[3] = *(uint32_t*)(X[20]);
    X[2] = (uint32_t)(((uint32_t)X[2]) - ((uint32_t)X[6]));
    fn_ee30();
    X[0] = *(uint8_t*)(X[19]);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 99, ((uint32_t)X[0]) - (99));
    if (COND_eq()) goto loc_11bf0;
    X[7] = *(uint64_t*)((SP + 120));
    if (COND_ls()) goto loc_119f0;
    X[1] = (uint32_t)(((uint32_t)X[0]) - 100);
    X[1] = (uint32_t)(((uint32_t)X[1]) & 255);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 20, ((uint32_t)X[1]) - (20));
    if (COND_hi()) goto loc_11ab8;
    X[2] = (uint64_t)(1);
    X[3] = (uint64_t)(2081);
    X[3] = (X[3] & -0xffff0001ULL) | 0x120000ULL;
    X[2] = (uint64_t)(X[2] << (X[1] & 63));
    SET_FLAGS_LOGIC64(X[2] & (X[3]));
    if (COND_ne()) goto loc_11c98;
    tmp_res = X[2] & (14);
    X[23] = (uint64_t)(tmp_res);
    SET_FLAGS_LOGIC64(tmp_res);
    if (COND_ne()) goto loc_11a0c;
    SET_FLAGS_SUB32(((uint32_t)X[1]), 15, ((uint32_t)X[1]) - (15));
    if (COND_ne()) goto loc_11ab8;
    if (X[27] == 0) goto loc_11ea4;
    X[0] = (uint64_t)(X[27]);
    fn_f5c0();
    X[4] = *(uint64_t*)((SP + 192));
    SET_FLAGS_SUB32(((uint32_t)X[21]), 50, ((uint32_t)X[21]) - (50));
    X[1] = (uint32_t)(50);
    X[1] = (uint32_t)(COND_ge() ? ((uint32_t)X[21]) : ((uint32_t)X[1]));
    X[2] = *(uint64_t*)((SP + 208));
    X[1] = (uint32_t)(((uint32_t)X[1]) + 1);
    X[3] = *(uint32_t*)(X[20]);
    X[22] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(X[4] + ((int64_t)(int32_t)((uint32_t)X[1])));
    X[5] = (uint64_t)(0x18000);
    X[2] = (uint32_t)(((uint32_t)X[1]) - ((uint32_t)X[2]));
    X[5] = (uint64_t)(X[5] + 2424);
    X[1] = *(uint64_t*)((SP + 96));
    X[4] = *(uint64_t*)(((SP + 96)) + 8);
    X[0] = *(uint64_t*)((SP + 112));
    X[27] = *(uint64_t*)((X[27] + 8));
    fn_ee30();
    X[0] = (uint64_t)(X[22]);
    fn_b8e0();
    X[24] = (uint64_t)(X[0]);
    X[28] = (uint64_t)(X[0]);
    *(uint64_t*)((SP + 200)) = X[0];
    fn_plt_strlen();
    *(uint32_t*)((SP + 120)) = (uint32_t)X[0];
    X[26] = (uint64_t)(X[0]);
    X[2] = *(uint8_t*)(X[24]);
    if (((uint32_t)X[2]) != 0) goto loc_117f8;
    goto loc_11d9c;
loc_117f0:
    X[28] += 1;
    X[0] = *(uint8_t*)(X[28]);
    if (((uint32_t)X[0]) == 0) goto loc_11d9c;
loc_117f8:
    X[0] = (uint64_t)(X[28]);
    fn_f044();
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_le()) goto loc_117f0;
    X[28] = *(uint64_t*)((SP + 184));
    X[0] = *(uint8_t*)(X[28]);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 37, ((uint32_t)X[0]) - (37));
    if (COND_eq()) goto loc_11d88;
loc_11818:
    X[21] = (uint64_t)(X[28] + 1);
    *(uint64_t*)((SP + 216)) = X[21];
    *(uint64_t*)((SP + 128)) = 0ULL;
    X[26] = *(uint8_t*)((X[28] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[26]), 45, ((uint32_t)X[26]) - (45));
    if (COND_ne()) goto loc_11844;
    X[21] = (uint64_t)(X[28] + 2);
    *(uint64_t*)((SP + 216)) = X[21];
    X[0] = (uint32_t)(1);
    *(uint32_t*)((SP + 128)) = (uint32_t)X[0];
    X[26] = *(uint8_t*)((X[28] + 2));
loc_11844:
    SET_FLAGS_SUB32(((uint32_t)X[26]), 48, ((uint32_t)X[26]) - (48));
    if (COND_eq()) goto loc_12214;
loc_1184c:
    SET_FLAGS_SUB32(((uint32_t)X[26]), 43, ((uint32_t)X[26]) - (43));
    if (COND_eq()) goto loc_12278;
loc_11854:
    fn_plt___ctype_b_loc();
    X[0] = *(uint64_t*)(X[0]);
    X[2] = (X[26] & 0xffULL) << 1;
    X[5] = (uint32_t)(0);
    X[0] = *(uint16_t*)((X[0] + X[2]));
    if (((((uint32_t)X[0]) >> 11) & 1) != 0) goto loc_12244;
loc_1186c:
    SET_FLAGS_SUB32(((uint32_t)X[26]), 46, ((uint32_t)X[26]) - (46));
    if (COND_eq()) goto loc_122c8;
loc_11874:
    X[0] = (uint64_t)(X[24]);
    *(uint32_t*)((SP + 136)) = (uint32_t)X[5];
    fn_f2c0();
    X[3] = (uint32_t)(((uint32_t)X[0]));
    X[0] = *(uint32_t*)((SP + 120));
    X[5] = *(uint32_t*)((SP + 136));
    SET_FLAGS_SUB32(((uint32_t)X[3]), ((uint32_t)X[0]), ((uint32_t)X[3]) - (((uint32_t)X[0])));
    X[3] = (uint32_t)(COND_le() ? ((uint32_t)X[3]) : ((uint32_t)X[0]));
    X[26] = *(uint64_t*)((SP + 192));
    SET_FLAGS_SUB32(((uint32_t)X[3]), ((uint32_t)X[5]), ((uint32_t)X[3]) - (((uint32_t)X[5])));
    if (COND_lt()) goto loc_11f74;
    X[0] = *(uint32_t*)((SP + 128));
    if (((uint32_t)X[0]) != 0) goto loc_120a4;
loc_118a8:
    SET_FLAGS_SUB32(((uint32_t)X[3]), 0, ((uint32_t)X[3]) - (0));
    if (COND_le()) goto loc_11918;
    X[21] = (uint64_t)(X[24]);
    X[2] = (uint32_t)(0);
loc_118b8:
    X[0] = (uint64_t)(X[21]);
    *(uint32_t*)((SP + 120)) = (uint32_t)X[2];
    *(uint32_t*)((SP + 128)) = (uint32_t)X[3];
    fn_f044();
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    X[2] = *(uint32_t*)((SP + 120));
    X[0] = (uint32_t)(COND_gt() ? ((uint32_t)X[0]) : (0U + 1));
    X[3] = *(uint32_t*)((SP + 128));
    X[2] = (uint32_t)(((uint32_t)X[2]) + ((uint32_t)X[0]));
    X[21] = (uint64_t)(X[21] + ((int64_t)(int32_t)((uint32_t)X[0])));
    tmp_a = ((uint32_t)X[3]); tmp_b = 1;
    tmp_res = tmp_a - tmp_b;
    X[3] = (uint32_t)(tmp_res);
    SET_FLAGS_SUB32(tmp_a, tmp_b, tmp_res);
    if (COND_ne()) goto loc_118b8;
    SET_FLAGS_SUB32(((uint32_t)X[2]), 0, ((uint32_t)X[2]) - (0));
    if (COND_le()) goto loc_11918;
    X[1] = (int64_t)(int32_t)X[2];
loc_118f4:
    X[0] = *(uint8_t*)((X[24] + X[23]));
    *(uint8_t*)((X[26] + X[23])) = (uint8_t)X[0];
    X[23] = (uint64_t)(X[23] + 1);
    SET_FLAGS_SUB64(X[23], X[1], X[23] - (X[1]));
    if (COND_ne()) goto loc_118f4;
    X[0] = (uint32_t)(((uint32_t)X[2]) - 1);
    X[4] = (uint64_t)(X[26] + 1);
    X[26] = (uint64_t)(X[0] + X[4]);
    *(uint64_t*)((SP + 192)) = X[26];
loc_11918:
    X[23] = *(uint64_t*)((SP + 208));
    *(uint8_t*)(X[26]) = 0;
    X[0] = *(uint8_t*)((X[22] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_ne()) goto loc_11a90;
loc_1192c:
    X[0] = (uint64_t)(X[22]);
    fn_f520();
    goto loc_11a90;
loc_11938:
    if (X[27] == 0) goto loc_11ea4;
    X[0] = (uint64_t)(X[27]);
    fn_f5c0();
    X[2] = *(uint64_t*)((SP + 200));
    X[28] = *(uint64_t*)((SP + 184));
    X[2] = (uint64_t)(X[2] - 1);
    X[26] = (int64_t)*(int32_t*)((SP + 176));
    X[1] = (uint64_t)(X[2] - X[28]);
    X[27] = *(uint64_t*)((X[27] + 8));
    X[26] = (uint64_t)(X[26] - X[1]);
    *(uint64_t*)((SP + 120)) = X[2];
    *(uint64_t*)(((SP + 120)) + 8) = X[0];
    fn_b4cc();
    X[1] = (uint64_t)(X[26]);
    X[2] = *(uint64_t*)((SP + 120));
    X[26] = (uint32_t)(int32_t)D[0];
    X[0] = (uint64_t)(X[2]);
    X[2] = *(uint64_t*)((SP + 136));
    X[3] = (uint32_t)(((uint32_t)X[26]));
    fn_plt_snprintf();
    SET_FLAGS_SUB32(((uint32_t)X[26]), 0, ((uint32_t)X[26]) - (0));
    X[3] = *(uint32_t*)(X[20]);
    X[1] = (uint32_t)(COND_lt() ? -((uint32_t)X[26]) : ((uint32_t)X[26]));
    X[5] = (uint64_t)(0x18000);
    X[2] = *(uint64_t*)((SP + 192));
    X[1] = (int64_t)(int32_t)X[1];
    X[0] = *(uint64_t*)((SP + 208));
    X[1] = (uint64_t)(X[1] + 1);
    X[2] = (uint64_t)(X[2] + X[1]);
    X[5] = (uint64_t)(X[5] + 2376);
    X[1] = *(uint64_t*)((SP + 96));
    X[4] = *(uint64_t*)(((SP + 96)) + 8);
    X[2] = (uint32_t)(((uint32_t)X[2]) - ((uint32_t)X[0]));
    X[0] = *(uint64_t*)((SP + 112));
    fn_ee30();
    X[0] = (uint64_t)(X[28]);
    fn_plt_strlen();
    X[8] = *(uint64_t*)((SP + 128));
    X[28] = (uint64_t)(X[28] + X[0]);
    X[7] = (uint64_t)(X[28] + 1);
    X[1] = *(uint8_t*)((X[8] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 4, ((uint32_t)X[1]) - (4));
    if (COND_ne()) goto loc_11664;
    X[0] = (uint64_t)(X[8]);
    *(uint64_t*)((SP + 120)) = X[7];
    fn_f520();
    X[7] = *(uint64_t*)((SP + 120));
    goto loc_11664;
loc_119f0:
    SET_FLAGS_SUB32(((uint32_t)X[0]), 71, ((uint32_t)X[0]) - (71));
    if (COND_eq()) goto loc_11a0c;
    if (COND_hi()) goto loc_11aa8;
    SET_FLAGS_SUB32(((uint32_t)X[0]), 65, ((uint32_t)X[0]) - (65));
    if (COND_eq()) goto loc_11a0c;
    SET_FLAGS_SUB32(((uint32_t)X[0]), 69, ((uint32_t)X[0]) - (69));
    if (COND_ne()) goto loc_11ab8;
loc_11a0c:
    if (X[27] == 0) goto loc_11ea4;
    X[0] = (uint64_t)(X[27]);
    fn_f5c0();
    X[4] = *(uint64_t*)((SP + 192));
    SET_FLAGS_SUB32(((uint32_t)X[21]), 50, ((uint32_t)X[21]) - (50));
    X[1] = (uint32_t)(50);
    X[1] = (uint32_t)(COND_ge() ? ((uint32_t)X[21]) : ((uint32_t)X[1]));
    X[2] = *(uint64_t*)((SP + 208));
    X[1] = (uint32_t)(((uint32_t)X[1]) + 1);
    X[3] = *(uint32_t*)(X[20]);
    X[22] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(X[4] + ((int64_t)(int32_t)((uint32_t)X[1])));
    X[5] = (uint64_t)(0x18000);
    X[2] = (uint32_t)(((uint32_t)X[1]) - ((uint32_t)X[2]));
    X[5] = (uint64_t)(X[5] + 2424);
    X[1] = *(uint64_t*)((SP + 96));
    X[4] = *(uint64_t*)(((SP + 96)) + 8);
    X[0] = *(uint64_t*)((SP + 112));
    X[27] = *(uint64_t*)((X[27] + 8));
    fn_ee30();
    X[21] = (int64_t)*(int32_t*)((SP + 180));
    X[28] = *(uint64_t*)((SP + 184));
    X[26] = *(uint64_t*)(((SP + 184)) + 8);
    X[0] = (uint64_t)(X[22]);
    X[23] = *(uint64_t*)((SP + 208));
    X[1] = (uint64_t)(X[26] - X[23]);
    X[21] = (uint64_t)(X[21] - X[1]);
    fn_b4cc();
    X[2] = (uint64_t)(X[28]);
    X[1] = (uint64_t)(X[21]);
    X[0] = (uint64_t)(X[26]);
    fn_plt_snprintf();
loc_11a84:
    X[0] = *(uint8_t*)((X[22] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_1192c;
loc_11a90:
    X[0] = (uint64_t)(X[26]);
    X[19] = (uint64_t)(X[19] + 1);
    fn_plt_strlen();
    X[21] = (uint64_t)(X[26] + X[0]);
    *(uint64_t*)((SP + 192)) = X[21];
    goto loc_1150c;
loc_11aa8:
    SET_FLAGS_SUB32(((uint32_t)X[0]), 88, ((uint32_t)X[0]) - (88));
    if (COND_eq()) goto loc_12054;
    SET_FLAGS_SUB32(((uint32_t)X[0]), 97, ((uint32_t)X[0]) - (97));
    if (COND_eq()) goto loc_11a0c;
loc_11ab8:
    X[28] = *(uint64_t*)((SP + 184));
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 2392);
    X[1] = (uint64_t)(X[28]);
    fn_d86c();
    if (X[27] == 0) goto loc_11ea4;
    X[0] = (uint64_t)(X[27]);
    fn_f5c0();
    X[4] = *(uint64_t*)((SP + 192));
    SET_FLAGS_SUB32(((uint32_t)X[21]), 50, ((uint32_t)X[21]) - (50));
    X[1] = (uint32_t)(50);
    X[1] = (uint32_t)(COND_ge() ? ((uint32_t)X[21]) : ((uint32_t)X[1]));
    X[2] = *(uint64_t*)((SP + 208));
    X[1] = (uint32_t)(((uint32_t)X[1]) + 1);
    X[3] = *(uint32_t*)(X[20]);
    X[22] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(X[4] + ((int64_t)(int32_t)((uint32_t)X[1])));
    X[5] = (uint64_t)(0x18000);
    X[2] = (uint32_t)(((uint32_t)X[1]) - ((uint32_t)X[2]));
    X[5] = (uint64_t)(X[5] + 2424);
    X[1] = *(uint64_t*)((SP + 96));
    X[4] = *(uint64_t*)(((SP + 96)) + 8);
    X[26] = (uint64_t)(0x17000);
    X[0] = *(uint64_t*)((SP + 112));
    X[27] = *(uint64_t*)((X[27] + 8));
    fn_ee30();
    X[24] = *(uint64_t*)((SP + 192));
    X[6] = (uint64_t)(X[26] + 1032);
    X[8] = *(uint64_t*)((SP + 208));
    X[3] = (uint64_t)(X[28]);
    X[2] = (int64_t)*(int32_t*)((SP + 180));
    X[0] = (uint64_t)(X[24]);
    X[1] = (uint64_t)(X[24] - X[8]);
    *(uint64_t*)((SP + 128)) = X[6];
    *(uint64_t*)(((SP + 128)) + 8) = X[8];
    X[1] = (uint64_t)(X[2] - X[1]);
    X[2] = (uint64_t)(X[6]);
    fn_plt_snprintf();
    X[0] = (uint64_t)(X[22]);
    fn_b8e0();
    *(uint64_t*)((SP + 120)) = X[0];
    *(uint64_t*)((SP + 200)) = X[0];
    fn_plt_strlen();
    X[23] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[24]);
    fn_plt_strlen();
    X[0] = (uint64_t)(X[0] + 1);
    SET_FLAGS_SUB32(((uint32_t)X[21]), ((uint32_t)X[23]), ((uint32_t)X[21]) - (((uint32_t)X[23])));
    X[3] = *(uint32_t*)(X[20]);
    X[2] = (uint32_t)(COND_gt() ? ((uint32_t)X[21]) : ((uint32_t)X[23]));
    X[5] = (uint64_t)(0x18000);
    X[1] = *(uint64_t*)((SP + 96));
    X[4] = *(uint64_t*)(((SP + 96)) + 8);
    X[2] = (uint64_t)(X[0] + ((int64_t)(int32_t)((uint32_t)X[2])));
    X[0] = *(uint64_t*)((SP + 112));
    X[2] = (uint64_t)(X[24] + X[2]);
    X[8] = *(uint64_t*)((SP + 136));
    X[5] = (uint64_t)(X[5] + 2520);
    X[2] = (uint32_t)(((uint32_t)X[2]) - ((uint32_t)X[8]));
    fn_ee30();
    X[26] = *(uint64_t*)((SP + 192));
    X[0] = (uint64_t)(X[26]);
    fn_plt_strlen();
    X[7] = *(uint64_t*)((SP + 120));
    X[6] = *(uint64_t*)(((SP + 120)) + 8);
    X[26] = (uint64_t)(X[26] + X[0]);
    X[23] = *(uint64_t*)((SP + 208));
    X[0] = (uint64_t)(X[26]);
    X[5] = (int64_t)*(int32_t*)((SP + 180));
    X[1] = (uint64_t)(X[26] - X[23]);
    *(uint64_t*)((SP + 192)) = X[26];
    X[3] = (uint64_t)(X[7]);
    X[2] = (uint64_t)(X[6]);
    X[1] = (uint64_t)(X[5] - X[1]);
    fn_plt_snprintf();
    goto loc_11a84;
loc_11bd8:
    SET_FLAGS_SUB32(((uint32_t)X[26]), 0, ((uint32_t)X[26]) - (0));
    X[21] = (uint32_t)(COND_lt() ? -((uint32_t)X[26]) : ((uint32_t)X[26]));
    X[7] = *(uint64_t*)((SP + 200));
    X[24] = (int64_t)(int32_t)X[21];
    X[24] = (uint64_t)(X[24] + 1);
    goto loc_116fc;
loc_11bf0:
    if (X[27] == 0) goto loc_11ea4;
    X[0] = (uint64_t)(X[27]);
    fn_f5c0();
    X[4] = *(uint64_t*)((SP + 192));
    SET_FLAGS_SUB32(((uint32_t)X[21]), 50, ((uint32_t)X[21]) - (50));
    X[1] = (uint32_t)(50);
    X[1] = (uint32_t)(COND_ge() ? ((uint32_t)X[21]) : ((uint32_t)X[1]));
    X[2] = *(uint64_t*)((SP + 208));
    X[1] = (uint32_t)(((uint32_t)X[1]) + 1);
    X[22] = (uint64_t)(X[0]);
    X[3] = *(uint32_t*)(X[20]);
    X[1] = (uint64_t)(X[4] + ((int64_t)(int32_t)((uint32_t)X[1])));
    X[5] = (uint64_t)(0x18000);
    X[2] = (uint32_t)(((uint32_t)X[1]) - ((uint32_t)X[2]));
    X[5] = (uint64_t)(X[5] + 2424);
    X[1] = *(uint64_t*)((SP + 96));
    X[4] = *(uint64_t*)(((SP + 96)) + 8);
    X[0] = *(uint64_t*)((SP + 112));
    X[27] = *(uint64_t*)((X[27] + 8));
    fn_ee30();
    X[0] = *(uint32_t*)((X[22] + 32));
    X[23] = *(uint64_t*)((SP + 208));
    X[28] = *(uint64_t*)((SP + 184));
    X[24] = *(uint64_t*)(((SP + 184)) + 8);
    if (((((uint32_t)X[0]) >> 0) & 1) == 0) goto loc_11dfc;
    X[0] = (uint64_t)(X[22]);
    fn_b4cc();
    X[3] = (uint32_t)(int32_t)D[0];
    if (((uint32_t)X[3]) == 0) goto loc_11eb4;
    SET_FLAGS_SUB32(((uint32_t)X[3]), 127, ((uint32_t)X[3]) - (127));
    if (COND_le()) goto loc_11c78;
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3720));
    X[0] = *(uint64_t*)(X[0]);
    SET_FLAGS_SUB64(X[0], 1, X[0] - (1));
    if (COND_ne()) goto loc_120c8;
loc_11c78:
    X[1] = (int64_t)*(int32_t*)((SP + 180));
    X[0] = (uint64_t)(X[24] - X[23]);
    X[2] = (uint64_t)(X[28]);
    X[26] = (uint64_t)(X[24]);
    X[1] = (uint64_t)(X[1] - X[0]);
    X[0] = (uint64_t)(X[24]);
    fn_plt_snprintf();
    goto loc_11a84;
loc_11c98:
    SET_FLAGS_SUB32(((uint32_t)X[0]), 100, ((uint32_t)X[0]) - (100));
    X[1] = (uint32_t)(105);
    if (COND_ne()) SET_FLAGS_SUB32(((uint32_t)X[0]), ((uint32_t)X[1]), ((uint32_t)X[0]) - (((uint32_t)X[1])));
    else { flag_N = (4 >> 3)&1; flag_Z = (4 >> 2)&1; flag_C = (4 >> 1)&1; flag_V = 4&1; }
    X[23] = (uint32_t)(100);
    X[0] = (uint32_t)(117);
    X[23] = (uint32_t)(COND_eq() ? ((uint32_t)X[23]) : ((uint32_t)X[0]));
loc_11cb0:
    X[0] = (uint64_t)(X[7]);
    X[1] = (uint32_t)(106);
    *(uint8_t*)((X[7] + -1)) = (uint8_t)X[1];
    X[1] = *(uint8_t*)(X[19]);
    *(uint8_t*)(X[0]) = (uint8_t)X[1];
    X[0] += 1;
    *(uint8_t*)((X[7] + 1)) = 0;
    *(uint64_t*)((SP + 200)) = X[0];
    if (X[27] == 0) goto loc_11ea4;
    X[0] = (uint64_t)(X[27]);
    fn_f5c0();
    X[4] = *(uint64_t*)((SP + 192));
    SET_FLAGS_SUB32(((uint32_t)X[21]), 50, ((uint32_t)X[21]) - (50));
    X[1] = (uint32_t)(50);
    X[1] = (uint32_t)(COND_ge() ? ((uint32_t)X[21]) : ((uint32_t)X[1]));
    X[2] = *(uint64_t*)((SP + 208));
    X[1] = (uint32_t)(((uint32_t)X[1]) + 1);
    X[22] = (uint64_t)(X[0]);
    X[3] = *(uint32_t*)(X[20]);
    X[1] = (uint64_t)(X[4] + ((int64_t)(int32_t)((uint32_t)X[1])));
    X[5] = (uint64_t)(0x18000);
    X[2] = (uint32_t)(((uint32_t)X[1]) - ((uint32_t)X[2]));
    X[5] = (uint64_t)(X[5] + 2424);
    X[1] = *(uint64_t*)((SP + 96));
    X[4] = *(uint64_t*)(((SP + 96)) + 8);
    X[0] = *(uint64_t*)((SP + 112));
    X[27] = *(uint64_t*)((X[27] + 8));
    fn_ee30();
    SET_FLAGS_SUB32(((uint32_t)X[23]), 115, ((uint32_t)X[23]) - (115));
    if (COND_le()) goto loc_11d54;
    X[28] = *(uint64_t*)((SP + 184));
    X[26] = *(uint64_t*)(((SP + 184)) + 8);
    X[0] = (uint64_t)(X[22]);
    X[23] = *(uint64_t*)((SP + 208));
    X[21] = (int64_t)*(int32_t*)((SP + 180));
    X[1] = (uint64_t)(X[26] - X[23]);
    X[21] = (uint64_t)(X[21] - X[1]);
    fn_b4cc();
    X[3] = (uint64_t)D[0];
    X[1] = (uint64_t)(X[21]);
    X[2] = (uint64_t)(X[28]);
    X[0] = (uint64_t)(X[26]);
    fn_plt_snprintf();
    goto loc_11a84;
loc_11d54:
    X[28] = *(uint64_t*)((SP + 184));
    X[26] = *(uint64_t*)(((SP + 184)) + 8);
    X[0] = (uint64_t)(X[22]);
    X[23] = *(uint64_t*)((SP + 208));
    X[21] = (int64_t)*(int32_t*)((SP + 180));
    X[1] = (uint64_t)(X[26] - X[23]);
    X[21] = (uint64_t)(X[21] - X[1]);
    fn_b4cc();
    X[3] = (int64_t)D[0];
    X[1] = (uint64_t)(X[21]);
    X[2] = (uint64_t)(X[28]);
    X[0] = (uint64_t)(X[26]);
    fn_plt_snprintf();
    goto loc_11a84;
loc_11d88:
    X[0] = *(uint8_t*)((X[28] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 115, ((uint32_t)X[0]) - (115));
    if (COND_ne()) goto loc_11818;
    X[0] = *(uint8_t*)((X[28] + 2));
    if (((uint32_t)X[0]) != 0) goto loc_11818;
loc_11d9c:
    X[1] = *(uint64_t*)((SP + 192));
    SET_FLAGS_SUB32(((uint32_t)X[26]), ((uint32_t)X[21]), ((uint32_t)X[26]) - (((uint32_t)X[21])));
    X[26] = (uint32_t)(COND_ge() ? ((uint32_t)X[26]) : ((uint32_t)X[21]));
    X[3] = *(uint32_t*)(X[20]);
    X[0] = (uint32_t)(((uint32_t)X[26]) + 1);
    X[5] = (uint64_t)(0x18000);
    X[2] = *(uint64_t*)((SP + 208));
    X[0] = (uint64_t)(X[1] + ((int64_t)(int32_t)((uint32_t)X[0])));
    X[1] = *(uint64_t*)((SP + 96));
    X[4] = *(uint64_t*)(((SP + 96)) + 8);
    X[2] = (uint32_t)(((uint32_t)X[0]) - ((uint32_t)X[2]));
    X[0] = *(uint64_t*)((SP + 112));
    X[5] = (uint64_t)(X[5] + 2432);
    fn_ee30();
    if (((uint32_t)X[0]) == 0) goto loc_12374;
    X[28] = *(uint64_t*)((SP + 184));
    X[26] = *(uint64_t*)(((SP + 184)) + 8);
    X[3] = (uint64_t)(X[24]);
    X[23] = *(uint64_t*)((SP + 208));
    X[5] = (int64_t)*(int32_t*)((SP + 180));
    X[1] = (uint64_t)(X[26] - X[23]);
    X[0] = (uint64_t)(X[26]);
    X[2] = (uint64_t)(X[28]);
    X[1] = (uint64_t)(X[5] - X[1]);
    fn_plt_snprintf();
    goto loc_11a84;
loc_11dfc:
    X[0] = (uint64_t)(X[22]);
    fn_b8e0();
    X[21] = (uint64_t)(X[0]);
    *(uint64_t*)((SP + 200)) = X[0];
    fn_f044();
    X[26] = (uint32_t)(((uint32_t)X[0]));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_le()) goto loc_12140;
loc_11e1c:
    X[1] = (uint64_t)(X[28] + 1);
    *(uint64_t*)((SP + 216)) = X[1];
    *(uint64_t*)((SP + 120)) = 0ULL;
    X[2] = *(uint8_t*)((X[28] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[2]), 45, ((uint32_t)X[2]) - (45));
    if (COND_eq()) goto loc_1205c;
    SET_FLAGS_SUB32(((uint32_t)X[2]), 48, ((uint32_t)X[2]) - (48));
    if (COND_eq()) goto loc_12078;
loc_11e3c:
    SET_FLAGS_SUB32(((uint32_t)X[2]), 43, ((uint32_t)X[2]) - (43));
    if (COND_eq()) goto loc_121ec;
loc_11e44:
    *(uint64_t*)((SP + 128)) = X[1];
    *(uint32_t*)((SP + 136)) = (uint32_t)X[2];
    fn_plt___ctype_b_loc();
    X[2] = *(uint32_t*)((SP + 136));
    X[0] = *(uint64_t*)(X[0]);
    X[4] = (X[2] & 0xffULL) << 1;
    X[1] = *(uint64_t*)((SP + 128));
    X[0] = *(uint16_t*)((X[0] + X[4]));
    if (((((uint32_t)X[0]) >> 11) & 1) != 0) goto loc_12174;
    SET_FLAGS_SUB32(((uint32_t)X[2]), 46, ((uint32_t)X[2]) - (46));
    if (COND_eq()) goto loc_122a0;
loc_11e70:
    X[0] = *(uint32_t*)((SP + 120));
    X[5] = (uint32_t)(0);
    if (((uint32_t)X[0]) != 0) goto loc_11ec4;
loc_11e7c:
    X[0] = (uint64_t)(0);
loc_11e80:
    X[1] = *(uint8_t*)((X[21] + X[0]));
    *(uint8_t*)((X[24] + X[0])) = (uint8_t)X[1];
    X[0] = (uint64_t)(X[0] + 1);
    SET_FLAGS_SUB32(((uint32_t)X[26]), ((uint32_t)X[0]), ((uint32_t)X[26]) - (((uint32_t)X[0])));
    if (COND_gt()) goto loc_11e80;
    X[26] = (uint64_t)(X[24] + ((uint64_t)(uint32_t)((uint32_t)X[26])));
    *(uint64_t*)((SP + 192)) = X[26];
loc_11e9c:
    *(uint8_t*)(X[26]) = 0;
    goto loc_11a84;
loc_11ea4:
    X[1] = *(uint64_t*)((SP + 152));
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 2344);
    fn_c6a0();
loc_11eb4:
    X[26] = (uint64_t)(X[24] + 1);
    *(uint16_t*)(X[24]) = 0;
    *(uint64_t*)((SP + 192)) = X[26];
    goto loc_11a84;
loc_11ec4:
    X[0] = (uint64_t)(0);
loc_11ec8:
    X[1] = *(uint8_t*)((X[21] + X[0]));
    *(uint8_t*)((X[24] + X[0])) = (uint8_t)X[1];
    X[0] = (uint64_t)(X[0] + 1);
    SET_FLAGS_SUB32(((uint32_t)X[26]), ((uint32_t)X[0]), ((uint32_t)X[26]) - (((uint32_t)X[0])));
    if (COND_gt()) goto loc_11ec8;
    X[4] = (uint32_t)(((uint32_t)X[26]) - 1);
    X[24] = (uint64_t)(X[24] + 1);
    X[26] = (uint64_t)(X[4] + X[24]);
    *(uint64_t*)((SP + 192)) = X[26];
    if (((uint32_t)X[5]) == 0) goto loc_11e9c;
    X[2] = (uint32_t)(((uint32_t)X[5]));
    X[0] = (uint64_t)(X[26]);
    X[1] = (uint32_t)(32);
    *(uint32_t*)((SP + 120)) = (uint32_t)X[5];
    fn_plt_memset();
    X[5] = *(uint32_t*)((SP + 120));
    X[4] = (uint64_t)(X[26] + 1);
    X[5] = (uint32_t)(((uint32_t)X[5]) - 1);
    X[26] = (uint64_t)(X[5] + X[4]);
    *(uint64_t*)((SP + 192)) = X[26];
    *(uint8_t*)(X[26]) = 0;
    goto loc_11a84;
loc_11f20:
    X[4] = (uint64_t)(SP + 216);
    X[0] = (uint64_t)(4631107791820423168);
    memcpy(&D[0], &X[0], 8);
    X[2] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[4]);
    X[2] = (uint64_t)(X[2] + 2168);
    X[1] = (uint64_t)(100);
    *(uint64_t*)((SP + 96)) = X[4];
    fn_plt_snprintf();
    X[0] = (uint64_t)(0x1e000);
    memcpy(&D[31], (void*)((SP + 216)), 8);
    memcpy(&D[30], (void*)((X[0] + 1096)), 8);
    (*(uint64_t*)&D[31]) = ((*(uint64_t*)&D[31]) ^ (*(uint64_t*)&D[30]));
    memcpy(&X[0], &D[31], 8);
    if (X[0] == 0) goto loc_12094;
loc_11f5c:
    X[0] = (uint32_t)(1);
loc_11f60:
    X[1] = (uint64_t)(0x41000);
    X[0] = (uint32_t)(((uint32_t)X[0]) ^ 1);
    *(uint8_t*)((X[23] + 1496)) = 0;
    *(uint8_t*)((X[1] + 413)) = (uint8_t)X[0];
    goto loc_1149c;
loc_11f74:
    X[0] = (uint32_t)(((uint32_t)X[5]) - ((uint32_t)X[3]));
    *(uint32_t*)((SP + 136)) = (uint32_t)X[0];
    X[0] = *(uint32_t*)((SP + 128));
    if (((uint32_t)X[0]) == 0) goto loc_12024;
    SET_FLAGS_SUB32(((uint32_t)X[3]), 0, ((uint32_t)X[3]) - (0));
    if (COND_le()) goto loc_11ffc;
loc_11f8c:
    X[1] = (uint64_t)(X[24]);
    X[21] = (uint32_t)(0);
loc_11f94:
    X[0] = (uint64_t)(X[1]);
    *(uint64_t*)((SP + 120)) = X[1];
    *(uint32_t*)((SP + 128)) = (uint32_t)X[3];
    fn_f044();
    X[1] = *(uint64_t*)((SP + 120));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    X[0] = (uint32_t)(COND_gt() ? ((uint32_t)X[0]) : (0U + 1));
    X[3] = *(uint32_t*)((SP + 128));
    X[21] = (uint32_t)(((uint32_t)X[21]) + ((uint32_t)X[0]));
    tmp_a = ((uint32_t)X[3]); tmp_b = 1;
    tmp_res = tmp_a - tmp_b;
    X[3] = (uint32_t)(tmp_res);
    SET_FLAGS_SUB32(tmp_a, tmp_b, tmp_res);
    X[1] = (uint64_t)(X[1] + ((int64_t)(int32_t)((uint32_t)X[0])));
    if (COND_ne()) goto loc_11f94;
    SET_FLAGS_SUB32(((uint32_t)X[21]), 0, ((uint32_t)X[21]) - (0));
    if (COND_le()) goto loc_11ff4;
    X[2] = (int64_t)(int32_t)X[21];
loc_11fd0:
    X[0] = *(uint8_t*)((X[24] + X[23]));
    *(uint8_t*)((X[26] + X[23])) = (uint8_t)X[0];
    X[23] = (uint64_t)(X[23] + 1);
    SET_FLAGS_SUB64(X[23], X[2], X[23] - (X[2]));
    if (COND_ne()) goto loc_11fd0;
    X[4] = (uint64_t)(X[26] + 1);
    X[1] = (uint32_t)(((uint32_t)X[21]) - 1);
    X[26] = (uint64_t)(X[4] + X[1]);
    *(uint64_t*)((SP + 192)) = X[26];
loc_11ff4:
    X[0] = *(uint32_t*)((SP + 136));
    if (((uint32_t)X[0]) == 0) goto loc_11918;
loc_11ffc:
    X[21] = *(uint32_t*)((SP + 136));
    X[0] = (uint64_t)(X[26]);
    X[1] = (uint32_t)(32);
    X[2] = (uint32_t)(((uint32_t)X[21]));
    fn_plt_memset();
    X[4] = (uint64_t)(X[26] + 1);
    X[0] = (uint32_t)(((uint32_t)X[21]) - 1);
    X[26] = (uint64_t)(X[4] + X[0]);
    *(uint64_t*)((SP + 192)) = X[26];
    goto loc_11918;
loc_12024:
    X[21] = *(uint32_t*)((SP + 136));
    X[0] = (uint64_t)(X[26]);
    X[1] = (uint32_t)(32);
    *(uint32_t*)((SP + 120)) = (uint32_t)X[3];
    X[2] = (uint32_t)(((uint32_t)X[21]));
    fn_plt_memset();
    X[21] = (uint32_t)(((uint32_t)X[21]) - 1);
    X[4] = (uint64_t)(X[26] + 1);
    X[26] = (uint64_t)(X[21] + X[4]);
    X[3] = *(uint32_t*)((SP + 120));
    *(uint64_t*)((SP + 192)) = X[26];
    goto loc_118a8;
loc_12054:
    X[23] = (uint32_t)(117);
    goto loc_11cb0;
loc_1205c:
    X[1] = (uint64_t)(X[28] + 2);
    *(uint64_t*)((SP + 216)) = X[1];
    X[0] = (uint32_t)(1);
    *(uint32_t*)((SP + 120)) = (uint32_t)X[0];
    X[2] = *(uint8_t*)((X[28] + 2));
    SET_FLAGS_SUB32(((uint32_t)X[2]), 48, ((uint32_t)X[2]) - (48));
    if (COND_ne()) goto loc_11e3c;
loc_12078:
    X[0] = (uint64_t)(X[1] + 1);
    *(uint64_t*)((SP + 216)) = X[0];
    X[2] = *(uint8_t*)((X[1] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[2]), 43, ((uint32_t)X[2]) - (43));
    if (COND_eq()) goto loc_120b4;
loc_1208c:
    X[1] = (uint64_t)(X[0]);
    goto loc_11e44;
loc_12094:
    X[4] = *(uint64_t*)((SP + 96));
    X[0] = *(uint8_t*)((X[4] + 8));
    if (((uint32_t)X[0]) == 0) goto loc_11f60;
    goto loc_11f5c;
loc_120a4:
    *(uint64_t*)((SP + 136)) = 0ULL;
    SET_FLAGS_SUB32(((uint32_t)X[3]), 0, ((uint32_t)X[3]) - (0));
    if (COND_gt()) goto loc_11f8c;
    goto loc_11918;
loc_120b4:
    X[0] = (uint64_t)(X[1] + 2);
    *(uint64_t*)((SP + 216)) = X[0];
    X[2] = *(uint8_t*)((X[1] + 2));
    X[1] = (uint64_t)(X[0]);
    goto loc_11e3c;
loc_120c8:
    X[0] = (uint32_t)(1114111);
    SET_FLAGS_SUB32(((uint32_t)X[3]), ((uint32_t)X[0]), ((uint32_t)X[3]) - (((uint32_t)X[0])));
    if (COND_hi()) goto loc_12328;
    X[4] = (uint64_t)(0x41000);
    X[7] = (uint64_t)(X[4] + 40);
    X[5] = (uint64_t)(X[7] + 368);
    X[8] = (uint32_t)(((uint32_t)X[3]) & 63);
    X[8] = (uint32_t)(((uint32_t)X[8]) | 128);
    X[0] = ((int64_t)X[3] << (64 - 6 - 8)) >> (64 - 8);
    *(uint64_t*)((X[7] + 368)) = 0ULL;
    *(uint8_t*)((X[5] + 4)) = 0;
    SET_FLAGS_SUB32(((uint32_t)X[3]), 2047, ((uint32_t)X[3]) - (2047));
    if (COND_le()) goto loc_122fc;
    X[0] = (uint32_t)(((uint32_t)X[0]) & 63);
    X[2] = ((int64_t)X[3] << (64 - 12 - 8)) >> (64 - 8);
    X[1] = (uint32_t)(((uint32_t)X[0]) | 128);
    X[0] = (uint32_t)(65535);
    SET_FLAGS_SUB32(((uint32_t)X[3]), ((uint32_t)X[0]), ((uint32_t)X[3]) - (((uint32_t)X[0])));
    if (COND_gt()) goto loc_1233c;
    X[2] = (uint32_t)(((uint32_t)X[2]) | 4294967264);
    X[26] = (uint32_t)(3);
    *(uint8_t*)((X[5] + 1)) = (uint8_t)X[1];
    *(uint8_t*)((X[5] + 2)) = (uint8_t)X[8];
    *(uint8_t*)((X[7] + 368)) = (uint8_t)X[2];
loc_12128:
    X[0] = (uint64_t)(X[4] + 40);
    X[0] = (uint64_t)(X[0] + 368);
    X[21] = (uint64_t)(X[0]);
    *(uint64_t*)((SP + 200)) = X[21];
    *(uint8_t*)((X[0] + ((int64_t)(int32_t)((uint32_t)X[26])))) = 0;
    goto loc_11e1c;
loc_12140:
    X[1] = (uint64_t)(X[24] - X[23]);
    X[21] = (int64_t)*(int32_t*)((SP + 180));
    X[0] = (uint64_t)(X[22]);
    X[26] = (uint64_t)(X[24]);
    X[21] = (uint64_t)(X[21] - X[1]);
    fn_b8e0();
    X[3] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(X[21]);
    X[2] = (uint64_t)(X[28]);
    X[0] = (uint64_t)(X[24]);
    X[3] = *(uint8_t*)(X[3]);
    fn_plt_snprintf();
    goto loc_11a84;
loc_12174:
    X[4] = (uint64_t)(SP + 216);
    X[0] = (uint64_t)(X[1]);
    X[2] = (uint32_t)(10);
    X[1] = (uint64_t)(X[4]);
    *(uint64_t*)((SP + 128)) = X[4];
    fn_plt_strtol();
    X[5] = (uint32_t)(((uint32_t)X[0]));
    X[1] = *(uint64_t*)((SP + 216));
    X[0] = (uint32_t)(((uint32_t)X[26]));
    X[4] = *(uint64_t*)((SP + 128));
    X[2] = *(uint8_t*)(X[1]);
    SET_FLAGS_SUB32(((uint32_t)X[2]), 46, ((uint32_t)X[2]) - (46));
    if (COND_eq()) goto loc_122a8;
loc_121a8:
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    X[0] = (uint32_t)(COND_le() ? ((uint32_t)X[0]) : (0U + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), ((uint32_t)X[5]), ((uint32_t)X[0]) - (((uint32_t)X[5])));
    if (COND_ge()) goto loc_11e70;
    X[5] = (uint32_t)(((uint32_t)X[5]) - ((uint32_t)X[0]));
    X[0] = *(uint32_t*)((SP + 120));
    if (((uint32_t)X[0]) != 0) goto loc_11ec4;
    X[2] = (uint32_t)(((uint32_t)X[5]));
    X[0] = (uint64_t)(X[24]);
    X[1] = (uint32_t)(32);
    *(uint32_t*)((SP + 120)) = (uint32_t)X[5];
    fn_plt_memset();
    X[24] = (uint64_t)(X[24] + 1);
    X[5] = *(uint32_t*)((SP + 120));
    X[5] = (uint32_t)(((uint32_t)X[5]) - 1);
    X[24] = (uint64_t)(X[5] + X[24]);
    goto loc_11e7c;
loc_121ec:
    X[0] = (uint64_t)(X[1] + 1);
    *(uint64_t*)((SP + 216)) = X[0];
    X[2] = *(uint8_t*)((X[1] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[2]), 48, ((uint32_t)X[2]) - (48));
    if (COND_ne()) goto loc_1208c;
    X[0] = (uint64_t)(X[1] + 2);
    *(uint64_t*)((SP + 216)) = X[0];
    X[2] = *(uint8_t*)((X[1] + 2));
    X[1] = (uint64_t)(X[0]);
    goto loc_11e44;
loc_12214:
    X[0] = (uint64_t)(X[21] + 1);
    *(uint64_t*)((SP + 216)) = X[0];
    X[26] = *(uint8_t*)((X[21] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[26]), 43, ((uint32_t)X[26]) - (43));
    if (COND_eq()) goto loc_12264;
loc_12228:
    X[21] = (uint64_t)(X[0]);
    fn_plt___ctype_b_loc();
    X[0] = *(uint64_t*)(X[0]);
    X[2] = (X[26] & 0xffULL) << 1;
    X[5] = (uint32_t)(0);
    X[0] = *(uint16_t*)((X[0] + X[2]));
    if (((((uint32_t)X[0]) >> 11) & 1) == 0) goto loc_1186c;
loc_12244:
    X[0] = (uint64_t)(X[21]);
    X[1] = (uint64_t)(SP + 216);
    X[2] = (uint32_t)(10);
    fn_plt_strtol();
    X[21] = *(uint64_t*)((SP + 216));
    X[5] = (uint32_t)(((uint32_t)X[0]));
    X[26] = *(uint8_t*)(X[21]);
    goto loc_1186c;
loc_12264:
    X[0] = (uint64_t)(X[21] + 2);
    *(uint64_t*)((SP + 216)) = X[0];
    X[26] = *(uint8_t*)((X[21] + 2));
    X[21] = (uint64_t)(X[0]);
    goto loc_1184c;
loc_12278:
    X[0] = (uint64_t)(X[21] + 1);
    *(uint64_t*)((SP + 216)) = X[0];
    X[26] = *(uint8_t*)((X[21] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[26]), 48, ((uint32_t)X[26]) - (48));
    if (COND_ne()) goto loc_12228;
    X[0] = (uint64_t)(X[21] + 2);
    *(uint64_t*)((SP + 216)) = X[0];
    X[26] = *(uint8_t*)((X[21] + 2));
    X[21] = (uint64_t)(X[0]);
    goto loc_11854;
loc_122a0:
    X[4] = (uint64_t)(SP + 216);
    X[5] = (uint32_t)(0);
loc_122a8:
    X[0] = (uint64_t)(X[1] + 1);
    X[2] = (uint32_t)(10);
    X[1] = (uint64_t)(X[4]);
    *(uint32_t*)((SP + 128)) = (uint32_t)X[5];
    *(uint64_t*)((SP + 216)) = X[0];
    fn_plt_strtol();
    X[5] = *(uint32_t*)((SP + 128));
    goto loc_121a8;
loc_122c8:
    X[0] = (uint64_t)(X[21] + 1);
    X[1] = (uint64_t)(SP + 216);
    X[2] = (uint32_t)(10);
    *(uint32_t*)((SP + 136)) = (uint32_t)X[5];
    *(uint64_t*)((SP + 216)) = X[0];
    fn_plt_strtol();
    X[5] = *(uint32_t*)((SP + 136));
    *(uint32_t*)((SP + 120)) = (uint32_t)X[0];
    goto loc_11874;
loc_122ec:
    X[1] = *(uint64_t*)((SP + 152));
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 2248);
    fn_c6a0();
loc_122fc:
    X[0] = (uint32_t)(((uint32_t)X[0]) | 4294967232);
    X[26] = (uint32_t)(2);
    *(uint8_t*)((X[5] + 1)) = (uint8_t)X[8];
    *(uint8_t*)((X[7] + 368)) = (uint8_t)X[0];
    goto loc_12128;
loc_12310:
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 2304);
    fn_c6a0();
loc_1231c:
    X[23] = (uint64_t)(X[21]);
    X[20] = (uint32_t)(0);
    goto loc_11578;
loc_12328:
    X[3] = (uint64_t)(0x18000);
    X[26] = (uint32_t)(3);
    X[21] = (uint64_t)(X[3] + 2160);
    *(uint64_t*)((SP + 200)) = X[21];
    goto loc_11e1c;
loc_1233c:
    X[0] = (uint32_t)(((int32_t)(uint32_t)X[3]) >> 18);
    X[2] = (uint32_t)(((uint32_t)X[2]) & 63);
    X[0] = (uint32_t)(((uint32_t)X[0]) | 4294967280);
    X[2] = (uint32_t)(((uint32_t)X[2]) | 4294967168);
    X[26] = (uint32_t)(4);
    *(uint8_t*)((X[5] + 1)) = (uint8_t)X[2];
    *(uint8_t*)((X[5] + 2)) = (uint8_t)X[1];
    *(uint8_t*)((X[5] + 3)) = (uint8_t)X[8];
    *(uint8_t*)((X[7] + 368)) = (uint8_t)X[0];
    goto loc_12128;
loc_12364:
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 2192);
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    fn_c6a0();
loc_12374:
    X[0] = (uint64_t)(0x18000);
    X[2] = (uint64_t)(X[24]);
    X[1] = (uint32_t)(((uint32_t)X[26]));
    X[0] = (uint64_t)(X[0] + 2440);
    fn_c6a0();
}

/* Function awksprintf at 0x12388 */
void fn_12388(void) {
    SP += -48;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3696));
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint64_t)(X[0]);
    X[1] = *(uint32_t*)(X[1]);
    X[1] = (uint32_t)(((uint32_t)X[1]) + (((uint32_t)X[1]) << 1));
    *(uint32_t*)((SP + 36)) = (uint32_t)X[1];
    X[0] = (int64_t)(int32_t)X[1];
    fn_plt_malloc();
    *(uint64_t*)((SP + 40)) = X[0];
    if (X[0] == 0) goto loc_1244c;
    X[0] = *(uint64_t*)(X[19]);
    X[20] = *(uint64_t*)((X[0] + 8));
    fn_f5c0();
    X[19] = (uint64_t)(X[0]);
    fn_b8e0();
    X[3] = (uint64_t)(X[20]);
    X[2] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(SP + 36);
    X[0] = (uint64_t)(SP + 40);
    fn_11450();
    X[20] = *(uint64_t*)((SP + 40));
    SET_FLAGS_ADD32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) + (1));
    if (COND_eq()) goto loc_1243c;
    X[0] = *(uint8_t*)((X[19] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_12418;
    fn_102d0();
    *(uint64_t*)((X[0] + 16)) = X[20];
    X[2] = (uint32_t)(2);
    *(uint32_t*)((X[0] + 32)) = (uint32_t)X[2];
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_12418:
    X[0] = (uint64_t)(X[19]);
    fn_f520();
    fn_102d0();
    *(uint64_t*)((X[0] + 16)) = X[20];
    X[2] = (uint32_t)(2);
    *(uint32_t*)((X[0] + 32)) = (uint32_t)X[2];
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_1243c:
    X[0] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[20]);
    X[0] = (uint64_t)(X[0] + 2560);
    fn_c6a0();
loc_1244c:
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 2528);
    fn_c6a0();
    /* nop */
    /* nop */
}

/* Function arith at 0x12460 */
void fn_12460(void) {
    SP += -80;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint32_t)(((uint32_t)X[1]));
    *(uint64_t*)((SP + 32)) = X[21];
    X[21] = (uint64_t)(X[0]);
    memcpy((void*)((SP + 48)), &D[14], 8);
    memcpy((void*)(((SP + 48)) + 8), &D[15], 8);
    X[0] = *(uint64_t*)(X[0]);
    if (X[0] == 0) goto loc_125f0;
    fn_f5c0();
    X[20] = (uint64_t)(X[0]);
loc_1248c:
    X[0] = (uint64_t)(X[20]);
    fn_b4cc();
    X[0] = *(uint8_t*)((X[20] + 1));
    D[15] = D[0];
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_12544;
loc_124a4:
    X[0] = (uint32_t)(((uint32_t)X[19]) - 346);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_ls()) goto loc_1250c;
    X[0] = *(uint64_t*)((X[21] + 8));
    if (X[0] == 0) goto loc_12550;
    fn_f5c0();
    X[20] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[20]);
    fn_b4cc();
    D[14] = D[0];
    X[0] = *(uint8_t*)((X[20] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_12570;
loc_124d8:
    fn_102d0();
    X[20] = (uint64_t)(X[0]);
    SET_FLAGS_SUB32(((uint32_t)X[19]), 312, ((uint32_t)X[19]) - (312));
    if (COND_eq()) goto loc_12588;
loc_124e8:
    if (COND_le()) goto loc_125d0;
    SET_FLAGS_SUB32(((uint32_t)X[19]), 347, ((uint32_t)X[19]) - (347));
    if (COND_gt()) goto loc_12598;
    SET_FLAGS_SUB32(((uint32_t)X[19]), 313, ((uint32_t)X[19]) - (313));
    if (COND_eq()) goto loc_1263c;
loc_124fc:
    X[0] = (uint64_t)(0x18000);
    X[1] = (uint32_t)(((uint32_t)X[19]));
    X[0] = (uint64_t)(X[0] + 2672);
    fn_c6a0();
loc_1250c:
    fn_102d0();
    D[31] = -D[15];
    SET_FLAGS_SUB32(((uint32_t)X[19]), 347, ((uint32_t)X[19]) - (347));
    X[20] = (uint64_t)(X[0]);
    D[15] = COND_ne() ? D[31] : D[15];
loc_12520:
    D[0] = D[15];
    X[0] = (uint64_t)(X[20]);
    fn_ae40();
    X[21] = *(uint64_t*)((SP + 32));
    X[0] = (uint64_t)(X[20]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    memcpy(&D[14], (void*)((SP + 48)), 8);
    memcpy(&D[15], (void*)(((SP + 48)) + 8), 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 80;
    return;
loc_12544:
    X[0] = (uint64_t)(X[20]);
    fn_f520();
    goto loc_124a4;
loc_12550:
    X[0] = (uint64_t)(0x40000);
    X[20] = *(uint64_t*)((X[0] + 1952));
    X[0] = (uint64_t)(X[20]);
    fn_b4cc();
    X[0] = *(uint8_t*)((X[20] + 1));
    D[14] = D[0];
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_ne()) goto loc_124d8;
loc_12570:
    X[0] = (uint64_t)(X[20]);
    fn_f520();
    fn_102d0();
    X[20] = (uint64_t)(X[0]);
    SET_FLAGS_SUB32(((uint32_t)X[19]), 312, ((uint32_t)X[19]) - (312));
    if (COND_ne()) goto loc_124e8;
loc_12588:
    SET_FLAGS_FCMP(D[14], 0.0);
    if (COND_eq()) goto loc_12664;
    D[15] = D[15] / D[14];
    goto loc_12520;
loc_12598:
    SET_FLAGS_SUB32(((uint32_t)X[19]), 348, ((uint32_t)X[19]) - (348));
    if (COND_ne()) goto loc_124fc;
    SET_FLAGS_FCMP(D[14], 0.0);
    if (COND_ge()) goto loc_1260c;
loc_125a8:
    fn_plt___errno_location();
    D[0] = D[15];
    D[1] = D[14];
    *(uint64_t*)(X[0]) = 0ULL;
    fn_plt_pow();
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 2664);
    fn_d940();
    D[15] = D[0];
    goto loc_12520;
loc_125d0:
    SET_FLAGS_SUB32(((uint32_t)X[19]), 310, ((uint32_t)X[19]) - (310));
    if (COND_eq()) goto loc_12604;
    SET_FLAGS_SUB32(((uint32_t)X[19]), 311, ((uint32_t)X[19]) - (311));
    if (COND_eq()) goto loc_125fc;
    SET_FLAGS_SUB32(((uint32_t)X[19]), 309, ((uint32_t)X[19]) - (309));
    if (COND_ne()) goto loc_124fc;
    D[15] = D[15] + D[14];
    goto loc_12520;
loc_125f0:
    X[0] = (uint64_t)(0x40000);
    X[20] = *(uint64_t*)((X[0] + 1952));
    goto loc_1248c;
loc_125fc:
    D[15] = D[15] * D[14];
    goto loc_12520;
loc_12604:
    D[15] = D[15] - D[14];
    goto loc_12520;
loc_1260c:
    D[0] = D[14];
    X[0] = (uint64_t)(SP + 72);
    fn_plt_modf();
    SET_FLAGS_FCMP(D[0], 0.0);
    if (COND_ne()) goto loc_125a8;
    X[0] = (uint32_t)(int32_t)D[14];
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    if (COND_le()) goto loc_1265c;
    D[0] = D[15];
    fn_ed40();
    D[15] = D[0];
    goto loc_12520;
loc_1263c:
    SET_FLAGS_FCMP(D[14], 0.0);
    if (COND_eq()) goto loc_12670;
    D[0] = D[15] / D[14];
    X[0] = (uint64_t)(SP + 72);
    fn_plt_modf();
    memcpy(&D[31], (void*)((SP + 72)), 8);
    D[15] = D[15] - D[31] * D[14];
    goto loc_12520;
loc_1265c:
    D[15] = 1.0;
    goto loc_12520;
loc_12664:
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 2616);
    fn_c6a0();
loc_12670:
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 2640);
    fn_c6a0();
    /* nop */
}

/* Function ipow at 0x12680 */
void fn_12680(void) {
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    if (COND_le()) goto loc_126d8;
    D[29] = D[0];
    X[1] = (uint32_t)(((uint32_t)X[0]));
    X[2] = (uint32_t)(((int32_t)(uint32_t)X[0]) >> 1);
    if (((uint32_t)X[2]) == 0) goto loc_126e8;
    X[3] = (uint32_t)(((int32_t)(uint32_t)X[0]) >> 2);
    D[31] = 1.0;
    if (((uint32_t)X[3]) == 0) goto loc_12700;
    X[0] = (uint32_t)(((int32_t)(uint32_t)X[0]) >> 3);
    if (((uint32_t)X[0]) == 0) goto loc_126f0;
    SP += -16;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    fn_ed40();
    if (((((uint32_t)X[3]) >> 0) & 1) != 0) goto loc_1272c;
    D[31] = D[0] * D[0];
loc_126c0:
    if (((((uint32_t)X[2]) >> 0) & 1) != 0) goto loc_12714;
    D[31] = D[31] * D[31];
loc_126c8:
    if (((((uint32_t)X[1]) >> 0) & 1) != 0) goto loc_12744;
    D[0] = D[31] * D[31];
loc_126d0:
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 16;
    return;
loc_126d8:
    D[0] = 1.0;
    return;
loc_126e0:
    D[0] = D[29] * D[31];
    D[29] = D[0] * D[31];
loc_126e8:
    D[0] = D[29];
    return;
loc_126f0:
    if (((((uint32_t)X[3]) >> 0) & 1) != 0) goto loc_12738;
    D[31] = D[31] * D[31];
    /* nop */
    /* nop */
loc_12700:
    if (((((uint32_t)X[2]) >> 0) & 1) != 0) goto loc_12720;
    D[31] = D[31] * D[31];
loc_12708:
    if (((((uint32_t)X[1]) >> 0) & 1) != 0) goto loc_126e0;
    D[0] = D[31] * D[31];
    return;
loc_12714:
    D[30] = D[29] * D[31];
    D[31] = D[30] * D[31];
    goto loc_126c8;
loc_12720:
    D[30] = D[29] * D[31];
    D[31] = D[30] * D[31];
    goto loc_12708;
loc_1272c:
    D[30] = D[29] * D[0];
    D[31] = D[30] * D[0];
    goto loc_126c0;
loc_12738:
    D[30] = D[0] * D[31];
    D[31] = D[30] * D[31];
    goto loc_12700;
loc_12744:
    D[0] = D[29] * D[31];
    D[29] = D[0] * D[31];
    D[0] = D[29];
    goto loc_126d0;
    /* nop */
    /* nop */
    /* nop */
}

/* Function incrdecr at 0x12760 */
void fn_12760(void) {
    SP += -48;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint32_t)(((uint32_t)X[1]));
    X[0] = *(uint64_t*)(X[0]);
    *(uint64_t*)((SP + 32)) = X[21];
    memcpy((void*)((SP + 40)), &D[15], 8);
    if (X[0] == 0) goto loc_12830;
    fn_f5c0();
    X[20] = (uint64_t)(X[0]);
loc_12788:
    X[0] = (uint64_t)(X[20]);
    fn_b4cc();
    X[0] = (uint32_t)(((uint32_t)X[19]) - 328);
    X[19] = (uint32_t)(((uint32_t)X[19]) & 4294967293);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    X[21] = (uint32_t)(1);
    D[15] = D[0];
    X[21] = (uint32_t)(COND_ls() ? ((uint32_t)X[21]) : ~0U);
    SET_FLAGS_SUB32(((uint32_t)X[19]), 329, ((uint32_t)X[19]) - (329));
    if (COND_eq()) goto loc_127f8;
    fn_102d0();
    D[0] = D[15];
    X[19] = (uint64_t)(X[0]);
    fn_ae40();
    D[0] = (double)(int32_t)X[21];
    X[0] = (uint64_t)(X[20]);
    D[0] = D[0] + D[15];
    fn_ae40();
    X[0] = *(uint8_t*)((X[20] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_12820;
    X[20] = (uint64_t)(X[19]);
loc_127e0:
    X[21] = *(uint64_t*)((SP + 32));
    X[0] = (uint64_t)(X[20]);
    memcpy(&D[15], (void*)((SP + 40)), 8);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_127f8:
    D[0] = (double)(int32_t)X[21];
    X[0] = (uint64_t)(X[20]);
    D[0] = D[0] + D[15];
    fn_ae40();
    X[21] = *(uint64_t*)((SP + 32));
    X[0] = (uint64_t)(X[20]);
    memcpy(&D[15], (void*)((SP + 40)), 8);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_12820:
    X[0] = (uint64_t)(X[20]);
    X[20] = (uint64_t)(X[19]);
    fn_f520();
    goto loc_127e0;
loc_12830:
    X[0] = (uint64_t)(0x40000);
    X[20] = *(uint64_t*)((X[0] + 1952));
    goto loc_12788;
    /* nop */
}

/* Function assign at 0x12840 */
void fn_12840(void) {
    SP += -96;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint64_t)(X[0]);
    X[20] = (uint32_t)(((uint32_t)X[1]));
    X[0] = *(uint64_t*)((X[0] + 8));
    *(uint64_t*)((SP + 32)) = X[21];
    if (X[0] == 0) goto loc_12a04;
    fn_f5c0();
    X[21] = (uint64_t)(X[0]);
    X[0] = *(uint64_t*)(X[19]);
    if (X[0] == 0) goto loc_12a20;
loc_12870:
    fn_f5c0();
    X[19] = (uint64_t)(X[0]);
loc_12878:
    SET_FLAGS_SUB32(((uint32_t)X[20]), 314, ((uint32_t)X[20]) - (314));
    if (COND_eq()) goto loc_1292c;
    X[0] = (uint64_t)(X[19]);
    memcpy((void*)((SP + 48)), &D[14], 8);
    memcpy((void*)(((SP + 48)) + 8), &D[15], 8);
    fn_b4cc();
    D[14] = D[0];
    X[0] = (uint64_t)(X[21]);
    fn_b4cc();
    D[15] = D[0];
    SET_FLAGS_SUB32(((uint32_t)X[20]), 319, ((uint32_t)X[20]) - (319));
    if (COND_eq()) goto loc_12a34;
    if (COND_gt()) goto loc_128f0;
    SET_FLAGS_SUB32(((uint32_t)X[20]), 317, ((uint32_t)X[20]) - (317));
    if (COND_eq()) goto loc_12a2c;
    SET_FLAGS_SUB32(((uint32_t)X[20]), 318, ((uint32_t)X[20]) - (318));
    if (COND_eq()) goto loc_1297c;
    SET_FLAGS_SUB32(((uint32_t)X[20]), 316, ((uint32_t)X[20]) - (316));
    if (COND_ne()) goto loc_12ac4;
    D[0] = D[14] + D[0];
loc_128c4:
    X[0] = *(uint8_t*)((X[21] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_1298c;
loc_128d0:
    X[0] = (uint64_t)(X[19]);
    fn_ae40();
    X[21] = *(uint64_t*)((SP + 32));
    X[0] = (uint64_t)(X[19]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    memcpy(&D[14], (void*)((SP + 48)), 8);
    memcpy(&D[15], (void*)(((SP + 48)) + 8), 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 96;
    return;
loc_128f0:
    SET_FLAGS_SUB32(((uint32_t)X[20]), 320, ((uint32_t)X[20]) - (320));
    if (COND_eq()) goto loc_129a0;
    SET_FLAGS_SUB32(((uint32_t)X[20]), 321, ((uint32_t)X[20]) - (321));
    if (COND_ne()) goto loc_12ac4;
    SET_FLAGS_FCMP(D[0], 0.0);
    if (COND_ge()) goto loc_129d8;
loc_12908:
    fn_plt___errno_location();
    D[1] = D[15];
    D[0] = D[14];
    *(uint64_t*)(X[0]) = 0ULL;
    fn_plt_pow();
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 2664);
    fn_d940();
    goto loc_128c4;
loc_1292c:
    SET_FLAGS_SUB64(X[19], X[21], X[19] - (X[21]));
    if (COND_eq()) goto loc_12a44;
loc_12934:
    X[0] = *(uint32_t*)((X[21] + 32));
    X[1] = (uint32_t)(((uint32_t)X[0]) & 3);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 3, ((uint32_t)X[1]) - (3));
    if (COND_eq()) goto loc_12a88;
    if (((((uint32_t)X[0]) >> 1) & 1) != 0) goto loc_129c0;
    if (((((uint32_t)X[0]) >> 0) & 1) == 0) goto loc_12a68;
    X[0] = (uint64_t)(X[21]);
    fn_b4cc();
    X[0] = (uint64_t)(X[19]);
    fn_ae40();
loc_1295c:
    X[0] = *(uint8_t*)((X[21] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_12a7c;
loc_12968:
    X[21] = *(uint64_t*)((SP + 32));
    X[0] = (uint64_t)(X[19]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 96;
    return;
loc_1297c:
    X[0] = *(uint8_t*)((X[21] + 1));
    D[0] = D[14] * D[0];
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_ne()) goto loc_128d0;
loc_1298c:
    X[0] = (uint64_t)(X[21]);
    memcpy((void*)((SP + 72)), &D[0], 8);
    fn_f520();
    memcpy(&D[0], (void*)((SP + 72)), 8);
    goto loc_128d0;
loc_129a0:
    SET_FLAGS_FCMP(D[0], 0.0);
    if (COND_eq()) goto loc_12ad4;
    D[0] = D[14] / D[0];
    X[0] = (uint64_t)(SP + 88);
    fn_plt_modf();
    memcpy(&D[31], (void*)((SP + 88)), 8);
    D[0] = D[14] - D[31] * D[15];
    goto loc_128c4;
loc_129c0:
    X[0] = (uint64_t)(X[21]);
    fn_b8e0();
    X[1] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[19]);
    fn_b5e8();
    goto loc_1295c;
loc_129d8:
    X[0] = (uint64_t)(SP + 88);
    fn_plt_modf();
    SET_FLAGS_FCMP(D[0], 0.0);
    if (COND_ne()) goto loc_12908;
    X[0] = (uint32_t)(int32_t)D[15];
    D[0] = 1.0;
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    if (COND_le()) goto loc_128c4;
    D[0] = D[14];
    fn_ed40();
    goto loc_128c4;
loc_12a04:
    X[0] = (uint64_t)(0x40000);
    X[21] = *(uint64_t*)((X[0] + 1952));
    X[0] = *(uint64_t*)(X[19]);
    if (X[0] != 0) goto loc_12870;
    /* nop */
    /* nop */
    /* nop */
loc_12a20:
    X[0] = (uint64_t)(0x40000);
    X[19] = *(uint64_t*)((X[0] + 1952));
    goto loc_12878;
loc_12a2c:
    D[0] = D[14] - D[0];
    goto loc_128c4;
loc_12a34:
    SET_FLAGS_FCMP(D[0], 0.0);
    if (COND_eq()) goto loc_12ae0;
    D[0] = D[14] / D[0];
    goto loc_128c4;
loc_12a44:
    X[0] = *(uint32_t*)((X[19] + 32));
    SET_FLAGS_LOGIC32(((uint32_t)X[0]) & (192));
    if (COND_ne()) goto loc_12934;
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3784));
    X[0] = *(uint64_t*)(X[0]);
    SET_FLAGS_SUB64(X[0], X[19], X[0] - (X[19]));
    if (COND_ne()) goto loc_1295c;
    goto loc_12934;
loc_12a68:
    X[0] = (uint64_t)(X[21]);
    X[1] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[1] + 3096);
    fn_ade8();
    goto loc_1295c;
loc_12a7c:
    X[0] = (uint64_t)(X[21]);
    fn_f520();
    goto loc_12968;
loc_12a88:
    X[0] = (uint64_t)(X[21]);
    memcpy((void*)((SP + 48)), &D[14], 8);
    memcpy((void*)(((SP + 48)) + 8), &D[15], 8);
    fn_b4cc();
    D[15] = D[0];
    X[0] = (uint64_t)(X[21]);
    fn_b8e0();
    X[1] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[19]);
    fn_b5e8();
    X[0] = *(uint32_t*)((X[19] + 32));
    memcpy((void*)((X[19] + 24)), &D[15], 8);
    X[0] = (uint32_t)(((uint32_t)X[0]) | 1);
    *(uint32_t*)((X[19] + 32)) = (uint32_t)X[0];
    memcpy(&D[14], (void*)((SP + 48)), 8);
    memcpy(&D[15], (void*)(((SP + 48)) + 8), 8);
    goto loc_1295c;
loc_12ac4:
    X[0] = (uint64_t)(0x18000);
    X[1] = (uint32_t)(((uint32_t)X[20]));
    X[0] = (uint64_t)(X[0] + 2752);
    fn_c6a0();
loc_12ad4:
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 2728);
    fn_c6a0();
loc_12ae0:
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 2704);
    fn_c6a0();
}

/* Function cat at 0x12aec */
void fn_12aec(void) {
    SP += -96;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[21] = (uint64_t)(X[0]);
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    X[0] = *(uint64_t*)(X[0]);
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)((SP + 84)) = 0ULL;
    *(uint64_t*)((SP + 88)) = 0ULL;
    if (X[0] == 0) goto loc_12c38;
    fn_f5c0();
    X[20] = (uint64_t)(X[0]);
loc_12b20:
    X[25] = (uint64_t)(0x3f000);
    X[25] = *(uint64_t*)((X[25] + 3696));
    X[0] = (uint64_t)(X[20]);
    fn_b8e0();
    X[24] = (uint64_t)(SP + 84);
    fn_plt_strlen();
    X[23] = (uint64_t)(SP + 88);
    X[3] = *(uint32_t*)(X[25]);
    X[19] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(X[24]);
    X[2] = (uint32_t)(((uint32_t)X[19]) + 1);
    X[4] = (uint64_t)(0);
    X[0] = (uint64_t)(X[23]);
    X[5] = (uint64_t)(0x18000);
    X[5] = (uint64_t)(X[5] + 2784);
    fn_ee30();
    X[22] = (int64_t)(int32_t)X[19];
    X[1] = *(uint64_t*)((X[20] + 16));
    X[2] = (uint64_t)(X[22]);
    X[0] = *(uint64_t*)((SP + 88));
    fn_plt_memcpy();
    X[0] = *(uint8_t*)((X[20] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_12c10;
    X[0] = *(uint64_t*)((X[21] + 8));
    if (X[0] == 0) goto loc_12c20;
loc_12b88:
    fn_f5c0();
    X[20] = (uint64_t)(X[0]);
loc_12b90:
    X[0] = (uint64_t)(X[20]);
    fn_b8e0();
    fn_plt_strlen();
    X[21] = (uint64_t)(X[0]);
    X[3] = *(uint32_t*)(X[25]);
    X[19] = (uint32_t)(((uint32_t)X[0]) + ((uint32_t)X[19]));
    X[1] = (uint64_t)(X[24]);
    X[2] = (uint32_t)(((uint32_t)X[19]) + 1);
    X[4] = (uint64_t)(0);
    X[0] = (uint64_t)(X[23]);
    X[5] = (uint64_t)(0x18000);
    X[5] = (uint64_t)(X[5] + 2792);
    fn_ee30();
    X[1] = *(uint64_t*)((X[20] + 16));
    X[2] = (int64_t)(int32_t)X[21];
    X[21] = *(uint64_t*)((SP + 88));
    X[0] = (uint64_t)(X[21] + X[22]);
    fn_plt_memcpy();
    *(uint8_t*)((X[21] + ((int64_t)(int32_t)((uint32_t)X[19])))) = 0;
    X[0] = *(uint8_t*)((X[20] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_12c2c;
loc_12be8:
    fn_102d0();
    X[25] = *(uint64_t*)((SP + 64));
    X[2] = (uint32_t)(2);
    *(uint64_t*)((X[0] + 16)) = X[21];
    *(uint32_t*)((X[0] + 32)) = (uint32_t)X[2];
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 96;
    return;
loc_12c10:
    X[0] = (uint64_t)(X[20]);
    fn_f520();
    X[0] = *(uint64_t*)((X[21] + 8));
    if (X[0] != 0) goto loc_12b88;
loc_12c20:
    X[0] = (uint64_t)(0x40000);
    X[20] = *(uint64_t*)((X[0] + 1952));
    goto loc_12b90;
loc_12c2c:
    X[0] = (uint64_t)(X[20]);
    fn_f520();
    goto loc_12be8;
loc_12c38:
    X[0] = (uint64_t)(0x40000);
    X[20] = *(uint64_t*)((X[0] + 1952));
    goto loc_12b20;
}

/* Function pastat at 0x12c44 */
void fn_12c44(void) {
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    X[19] = (uint64_t)(X[0]);
    X[0] = *(uint64_t*)(X[0]);
    if (X[0] == 0) goto loc_12c78;
    fn_f5c0();
    X[1] = *(uint8_t*)((X[0] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 11, ((uint32_t)X[1]) - (11));
    if (COND_eq()) goto loc_12c78;
    X[19] = *(uint64_t*)((SP + 16));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_12c78:
    X[0] = *(uint64_t*)((X[19] + 8));
    if (X[0] == 0) goto loc_12c8c;
    X[19] = *(uint64_t*)((SP + 16));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    fn_f5c0(); return;
loc_12c8c:
    X[0] = (uint64_t)(0x40000);
    X[19] = *(uint64_t*)((SP + 16));
    X[0] = *(uint64_t*)((X[0] + 1952));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
}

/* Function dopa2 at 0x12ca0 */
void fn_12ca0(void) {
    SP += -48;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint64_t)(X[0]);
    X[0] = *(uint64_t*)((X[0] + 24));
    *(uint64_t*)((SP + 32)) = X[21];
    X[21] = (uint64_t)(0x3f000);
    X[21] = *(uint64_t*)((X[21] + 3960));
    fn_a1f0();
    X[20] = (uint32_t)(((uint32_t)X[0]));
    X[0] = *(uint32_t*)((X[21] + (((int64_t)(int32_t)((uint32_t)X[0])) << 2)));
    if (((uint32_t)X[0]) != 0) goto loc_12cf4;
    X[0] = *(uint64_t*)(X[19]);
    if (X[0] == 0) goto loc_12d60;
    fn_f5c0();
loc_12cdc:
    X[1] = *(uint8_t*)((X[0] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 11, ((uint32_t)X[1]) - (11));
    if (COND_eq()) goto loc_12d14;
    SET_FLAGS_SUB32(((uint32_t)X[1]), 4, ((uint32_t)X[1]) - (4));
    if (COND_eq()) goto loc_12d54;
    X[0] = *(uint32_t*)((X[21] + (((int64_t)(int32_t)((uint32_t)X[20])) << 2)));
loc_12cf4:
    SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    if (COND_eq()) goto loc_12d1c;
    X[0] = (uint64_t)(0x40000);
    X[0] = *(uint64_t*)((X[0] + 2000));
loc_12d04:
    X[21] = *(uint64_t*)((SP + 32));
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_12d14:
    X[0] = (uint32_t)(1);
    *(uint32_t*)((X[21] + (((int64_t)(int32_t)((uint32_t)X[20])) << 2))) = (uint32_t)X[0];
loc_12d1c:
    X[0] = *(uint64_t*)((X[19] + 8));
    if (X[0] == 0) goto loc_12d74;
    fn_f5c0();
loc_12d28:
    X[1] = *(uint8_t*)((X[0] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 11, ((uint32_t)X[1]) - (11));
    if (COND_eq()) goto loc_12d6c;
    SET_FLAGS_SUB32(((uint32_t)X[1]), 4, ((uint32_t)X[1]) - (4));
    if (COND_eq()) goto loc_12d80;
loc_12d3c:
    X[0] = *(uint64_t*)((X[19] + 16));
    if (X[0] == 0) goto loc_12d88;
    X[21] = *(uint64_t*)((SP + 32));
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    fn_f5c0(); return;
loc_12d54:
    fn_f520();
    X[0] = *(uint32_t*)((X[21] + (((int64_t)(int32_t)((uint32_t)X[20])) << 2)));
    goto loc_12cf4;
loc_12d60:
    X[0] = (uint64_t)(0x40000);
    X[0] = *(uint64_t*)((X[0] + 1952));
    goto loc_12cdc;
loc_12d6c:
    *(uint64_t*)((X[21] + (((int64_t)(int32_t)((uint32_t)X[20])) << 2))) = 0ULL;
    goto loc_12d3c;
loc_12d74:
    X[0] = (uint64_t)(0x40000);
    X[0] = *(uint64_t*)((X[0] + 1952));
    goto loc_12d28;
loc_12d80:
    fn_f520();
    goto loc_12d3c;
loc_12d88:
    X[0] = (uint64_t)(0x40000);
    X[0] = *(uint64_t*)((X[0] + 1952));
    goto loc_12d04;
    /* nop */
    /* nop */
    /* nop */
}

/* Function split at 0x12da0 */
void fn_12da0(void) {
    SP += -224;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint64_t)(X[0]);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    *(uint64_t*)((SP + 80)) = X[27];
    *(uint64_t*)(((SP + 80)) + 8) = X[28];
    X[0] = *(uint64_t*)(X[0]);
    if (X[0] == 0) goto loc_13278;
    fn_f5c0();
    X[20] = (uint64_t)(X[0]);
loc_12dd0:
    X[0] = (uint64_t)(X[20]);
    fn_b8e0();
    fn_plt_strdup();
    X[25] = (uint64_t)(X[0]);
    X[1] = *(uint8_t*)((X[20] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 4, ((uint32_t)X[1]) - (4));
    if (COND_eq()) goto loc_131fc;
    X[0] = *(uint64_t*)((X[19] + 24));
    fn_a1f0();
    X[21] = (uint32_t)(((uint32_t)X[0]));
    X[28] = *(uint64_t*)((X[19] + 16));
    if (X[28] == 0) goto loc_13218;
loc_12e00:
    SET_FLAGS_SUB32(((uint32_t)X[0]), 337, ((uint32_t)X[0]) - (337));
    if (COND_eq()) goto loc_13284;
    SET_FLAGS_SUB32(((uint32_t)X[0]), 338, ((uint32_t)X[0]) - (338));
    if (COND_ne()) goto loc_13624;
    X[23] = (uint64_t)(0x18000);
    X[23] = (uint64_t)(X[23] + 2800);
    X[28] = (uint64_t)(0);
    X[27] = (uint32_t)(40);
loc_12e20:
    X[0] = *(uint64_t*)((X[19] + 8));
    if (X[0] == 0) goto loc_13240;
loc_12e28:
    fn_f5c0();
    X[20] = (uint64_t)(X[0]);
loc_12e30:
    X[0] = (uint64_t)(X[20]);
    fn_a2e0();
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) != 0) goto loc_12f54;
loc_12e48:
    X[1] = *(uint32_t*)((X[20] + 32));
    X[0] = (uint32_t)(50);
    X[1] = (uint32_t)(((uint32_t)X[1]) & 4294967293);
    X[1] = (uint32_t)(((uint32_t)X[1]) | 16);
    *(uint32_t*)((X[20] + 32)) = (uint32_t)X[1];
    fn_a280();
    *(uint64_t*)((X[20] + 16)) = X[0];
    X[22] = *(uint8_t*)(X[25]);
    SET_FLAGS_SUB32(((uint32_t)X[21]), 338, ((uint32_t)X[21]) - (338));
    if (COND_eq()) goto loc_130a0;
    if (((uint32_t)X[22]) != 0) goto loc_12f80;
loc_12e74:
    X[1] = *(uint64_t*)((X[19] + 16));
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3808));
    X[0] = *(uint8_t*)(X[0]);
    if (X[1] == 0) goto loc_132fc;
loc_12e88:
    SET_FLAGS_SUB32(((uint32_t)X[27]), 32, ((uint32_t)X[27]) - (32));
    X[0] = (uint32_t)(((uint32_t)X[0]) ^ 1);
    X[1] = (uint32_t)(COND_eq() ? 1 : 0);
    SET_FLAGS_LOGIC32(((uint32_t)X[1]) & (((uint32_t)X[0])));
    if (COND_ne()) goto loc_134e4;
    if (((uint32_t)X[27]) == 0) goto loc_130b0;
    X[23] = (uint32_t)(0);
    if (((uint32_t)X[22]) == 0) goto loc_13188;
    X[26] = (uint64_t)(X[25]);
    X[21] = (uint64_t)(SP + 168);
    X[19] = (uint64_t)(SP + 152);
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 3776);
    *(uint64_t*)((SP + 104)) = X[0];
loc_12ec0:
    X[23] = (uint32_t)(((uint32_t)X[23]) + 1);
    X[0] = (uint64_t)(X[26]);
    X[24] = (uint64_t)(X[26]);
    SET_FLAGS_SUB32(((uint32_t)X[22]), ((uint32_t)X[27]), ((uint32_t)X[22]) - (((uint32_t)X[27])));
    if (COND_ne()) goto loc_12ee8;
    goto loc_12ef8;
loc_12ed8:
    if (((uint32_t)X[22]) == 0) goto loc_12ef8;
    X[22] = *(uint8_t*)((X[24] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[22]), ((uint32_t)X[27]), ((uint32_t)X[22]) - (((uint32_t)X[27])));
    if (COND_eq()) goto loc_13270;
loc_12ee8:
    X[24] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[0] + 1);
    SET_FLAGS_SUB32(((uint32_t)X[22]), 10, ((uint32_t)X[22]) - (10));
    if (COND_ne()) goto loc_12ed8;
loc_12ef8:
    X[2] = *(uint64_t*)((SP + 104));
    *(uint8_t*)(X[24]) = 0;
    X[3] = (uint32_t)(((uint32_t)X[23]));
    X[1] = (uint64_t)(50);
    X[0] = (uint64_t)(X[21]);
    fn_plt_snprintf();
    X[3] = (uint64_t)(X[19]);
    X[0] = (uint64_t)(X[26]);
    X[2] = (uint64_t)(0);
    X[1] = (uint32_t)(0);
    fn_da60();
    X[3] = *(uint64_t*)((X[20] + 16));
    if (((((uint32_t)X[0]) >> 0) & 1) == 0) goto loc_13258;
    memcpy(&D[0], (void*)((SP + 152)), 8);
    X[1] = (uint64_t)(X[26]);
    X[0] = (uint64_t)(X[21]);
    X[2] = (uint32_t)(3);
    fn_a684();
loc_12f40:
    X[26] = (uint64_t)(X[24]);
    *(uint8_t*)(X[26]) = (uint8_t)X[22];
    X[26] += 1;
    if (((uint32_t)X[22]) == 0) goto loc_13188;
    X[22] = *(uint8_t*)((X[24] + 1));
    goto loc_12ec0;
loc_12f54:
    X[2] = *(uint64_t*)((X[20] + 8));
    X[1] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[1] + 2472);
    X[3] = (uint64_t)(X[23]);
    SET_FLAGS_SUB64(X[2], 0, X[2] - (0));
    X[0] = (uint64_t)(0x18000);
    X[2] = (uint64_t)(COND_eq() ? X[1] : X[2]);
    X[0] = (uint64_t)(X[0] + 2840);
    X[1] = (uint64_t)(X[25]);
    fn_plt_printf();
    goto loc_12e48;
loc_12f80:
    X[0] = (uint64_t)(X[23]);
    fn_plt_strlen();
    SET_FLAGS_SUB64(X[0], 1, X[0] - (1));
    if (COND_ls()) goto loc_12e74;
    X[0] = (uint64_t)(X[23]);
    X[1] = (uint32_t)(1);
    fn_8eb0();
    X[27] = (uint64_t)(X[0]);
loc_12fa0:
    X[1] = (uint64_t)(X[25]);
    X[0] = (uint64_t)(X[27]);
    fn_9308();
    if (((uint32_t)X[0]) == 0) goto loc_13468;
    X[0] = (uint64_t)(0x17000);
    *(uint64_t*)((SP + 128)) = X[0];
    X[0] = (uint64_t)(X[0] + 3776);
    *(uint64_t*)((SP + 112)) = X[0];
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3840));
    *(uint64_t*)((SP + 120)) = X[0];
    X[0] = *(uint32_t*)((X[27] + 44));
    X[22] = (uint64_t)(X[25]);
    X[24] = (uint64_t)(0x3f000);
    X[24] = *(uint64_t*)((X[24] + 3800));
    X[21] = (uint64_t)(SP + 168);
    X[19] = (uint64_t)(SP + 152);
    X[23] = (uint32_t)(0);
    *(uint32_t*)((SP + 140)) = (uint32_t)X[0];
    X[0] = (uint32_t)(2);
    *(uint32_t*)((X[27] + 44)) = (uint32_t)X[0];
    goto loc_13044;
loc_12ff8:
    memcpy(&D[0], (void*)((SP + 152)), 8);
    X[1] = (uint64_t)(X[22]);
    X[0] = (uint64_t)(X[21]);
    X[2] = (uint32_t)(3);
    fn_a684();
loc_1300c:
    X[0] = *(uint64_t*)(X[24]);
    *(uint8_t*)(X[0]) = (uint8_t)X[26];
    X[0] = *(uint64_t*)((SP + 120));
    X[1] = *(uint64_t*)(X[24]);
    X[0] = (int64_t)*(int32_t*)(X[0]);
    X[22] = (uint64_t)(X[1] + X[0]);
    X[2] = *(uint8_t*)((X[22] + -1));
    if (((uint32_t)X[2]) == 0) goto loc_132b4;
    X[0] = *(uint8_t*)((X[1] + X[0]));
    if (((uint32_t)X[0]) == 0) goto loc_132b4;
    X[1] = (uint64_t)(X[22]);
    X[0] = (uint64_t)(X[27]);
    fn_9308();
    if (((uint32_t)X[0]) == 0) goto loc_135d4;
loc_13044:
    X[2] = *(uint64_t*)((SP + 112));
    *(uint32_t*)((SP + 104)) = (uint32_t)X[23];
    X[23] = (uint32_t)(((uint32_t)X[23]) + 1);
    X[1] = (uint64_t)(50);
    X[3] = (uint32_t)(((uint32_t)X[23]));
    X[0] = (uint64_t)(X[21]);
    fn_plt_snprintf();
    X[4] = *(uint64_t*)(X[24]);
    X[3] = (uint64_t)(X[19]);
    X[0] = (uint64_t)(X[22]);
    X[2] = (uint64_t)(0);
    X[1] = (uint32_t)(0);
    X[26] = *(uint8_t*)(X[4]);
    *(uint8_t*)(X[4]) = 0;
    fn_da60();
    X[3] = *(uint64_t*)((X[20] + 16));
    if (((((uint32_t)X[0]) >> 0) & 1) != 0) goto loc_12ff8;
    D[0] = (double)0;
    X[1] = (uint64_t)(X[22]);
    X[0] = (uint64_t)(X[21]);
    X[2] = (uint32_t)(2);
    fn_a684();
    goto loc_1300c;
loc_130a0:
    X[27] = *(uint64_t*)((X[19] + 16));
    X[0] = *(uint64_t*)((X[27] + 16));
    X[0] = *(uint8_t*)(X[0]);
    if (((uint32_t)X[0]) != 0) goto loc_1324c;
loc_130b0:
    X[23] = (uint32_t)(0);
    if (((uint32_t)X[22]) == 0) goto loc_13188;
    X[0] = (uint64_t)(0x17000);
    X[22] = (uint64_t)(X[25]);
    X[24] = (uint64_t)(X[0] + 3776);
    X[21] = (uint64_t)(SP + 168);
    X[19] = (uint64_t)(SP + 152);
loc_130cc:
    X[23] = (uint32_t)(((uint32_t)X[23]) + 1);
    X[2] = (uint64_t)(X[24]);
    X[3] = (uint32_t)(((uint32_t)X[23]));
    X[1] = (uint64_t)(50);
    X[0] = (uint64_t)(X[21]);
    fn_plt_snprintf();
    X[0] = (uint64_t)(X[22]);
    X[26] = (uint64_t)(0);
    fn_f044();
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    X[0] = (uint32_t)(COND_gt() ? ((uint32_t)X[0]) : (0U + 1));
    X[27] = (uint64_t)(X[22] - 1);
    X[1] = (uint64_t)(X[26] + 1);
    SET_FLAGS_SUB32(((uint32_t)X[26]), ((uint32_t)X[0]), ((uint32_t)X[26]) - (((uint32_t)X[0])));
    if (COND_ge()) goto loc_13134;
loc_13108:
    X[0] = (uint64_t)(X[19] + X[1]);
    X[2] = *(uint8_t*)((X[27] + X[1]));
    X[26] = (uint64_t)(X[1]);
    *(uint8_t*)((X[0] + -1)) = (uint8_t)X[2];
    X[0] = (uint64_t)(X[22]);
    fn_f044();
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    X[0] = (uint32_t)(COND_gt() ? ((uint32_t)X[0]) : (0U + 1));
    X[1] = (uint64_t)(X[26] + 1);
    SET_FLAGS_SUB32(((uint32_t)X[26]), ((uint32_t)X[0]), ((uint32_t)X[26]) - (((uint32_t)X[0])));
    if (COND_lt()) goto loc_13108;
loc_13134:
    *(uint8_t*)((X[19] + ((int64_t)(int32_t)((uint32_t)X[26])))) = 0;
    fn_plt___ctype_b_loc();
    X[0] = *(uint64_t*)(X[0]);
    X[1] = *(uint8_t*)((SP + 152));
    X[0] = *(uint16_t*)((X[0] + (X[1] << 1)));
    if (((((uint32_t)X[0]) >> 11) & 1) == 0) goto loc_131d4;
    X[0] = (uint64_t)(X[19]);
    X[1] = (uint64_t)(0);
    fn_plt_strtod();
    X[3] = *(uint64_t*)((X[20] + 16));
    X[1] = (uint64_t)(X[19]);
    X[0] = (uint64_t)(X[21]);
    X[2] = (uint32_t)(3);
    fn_a684();
loc_1316c:
    X[0] = (uint64_t)(X[22]);
    fn_f044();
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    X[0] = (uint32_t)(COND_gt() ? ((uint32_t)X[0]) : (0U + 1));
    X[22] = (uint64_t)(X[22] + ((int64_t)(int32_t)((uint32_t)X[0])));
    X[0] = *(uint8_t*)(X[22]);
    if (((uint32_t)X[0]) != 0) goto loc_130cc;
loc_13188:
    X[0] = *(uint8_t*)((X[20] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_131f0;
loc_13194:
    X[0] = (uint64_t)(X[25]);
    fn_plt_free();
    X[0] = (uint64_t)(X[28]);
    fn_plt_free();
    fn_102d0();
    D[31] = (double)(int32_t)X[23];
    X[2] = (uint32_t)(1);
    *(uint32_t*)((X[0] + 32)) = (uint32_t)X[2];
    memcpy((void*)((X[0] + 24)), &D[31], 8);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    X[27] = *(uint64_t*)((SP + 80));
    X[28] = *(uint64_t*)(((SP + 80)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 224;
    return;
loc_131d4:
    X[3] = *(uint64_t*)((X[20] + 16));
    D[0] = (double)0;
    X[1] = (uint64_t)(X[19]);
    X[0] = (uint64_t)(X[21]);
    X[2] = (uint32_t)(2);
    fn_a684();
    goto loc_1316c;
loc_131f0:
    X[0] = (uint64_t)(X[20]);
    fn_f520();
    goto loc_13194;
loc_131fc:
    X[0] = (uint64_t)(X[20]);
    fn_f520();
    X[0] = *(uint64_t*)((X[19] + 24));
    fn_a1f0();
    X[21] = (uint32_t)(((uint32_t)X[0]));
    X[28] = *(uint64_t*)((X[19] + 16));
    if (X[28] != 0) goto loc_12e00;
loc_13218:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 4016));
    X[0] = *(uint64_t*)(X[0]);
    fn_b8e0();
    X[27] = *(uint8_t*)(X[0]);
    X[23] = (uint64_t)(X[0]);
    X[0] = *(uint64_t*)((X[19] + 8));
    if (X[0] != 0) goto loc_12e28;
    /* nop */
    /* nop */
loc_13240:
    X[0] = (uint64_t)(0x40000);
    X[20] = *(uint64_t*)((X[0] + 1952));
    goto loc_12e30;
loc_1324c:
    X[23] = (uint32_t)(0);
    if (((uint32_t)X[22]) == 0) goto loc_13188;
    goto loc_12fa0;
loc_13258:
    D[0] = (double)0;
    X[1] = (uint64_t)(X[26]);
    X[0] = (uint64_t)(X[21]);
    X[2] = (uint32_t)(2);
    fn_a684();
    goto loc_12f40;
loc_13270:
    X[24] = (uint64_t)(X[0]);
    goto loc_12ef8;
loc_13278:
    X[0] = (uint64_t)(0x40000);
    X[20] = *(uint64_t*)((X[0] + 1952));
    goto loc_12dd0;
loc_13284:
    X[0] = (uint64_t)(X[28]);
    fn_f5c0();
    X[20] = (uint64_t)(X[0]);
    fn_b8e0();
    fn_plt_strdup();
    X[23] = (uint64_t)(X[0]);
    X[1] = *(uint8_t*)((X[20] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 4, ((uint32_t)X[1]) - (4));
    if (COND_eq()) goto loc_13604;
    X[27] = *(uint8_t*)(X[0]);
    X[28] = (uint64_t)(X[0]);
    goto loc_12e20;
loc_132b4:
    X[0] = *(uint32_t*)((SP + 104));
    X[1] = (uint64_t)(50);
    X[23] = (uint32_t)(((uint32_t)X[0]) + 2);
    X[0] = *(uint64_t*)((SP + 128));
    X[3] = (uint32_t)(((uint32_t)X[23]));
    X[2] = (uint64_t)(X[0] + 3776);
    X[0] = (uint64_t)(X[21]);
    fn_plt_snprintf();
    X[3] = *(uint64_t*)((X[20] + 16));
    D[0] = (double)0;
    X[0] = (uint64_t)(X[21]);
    X[1] = (uint64_t)(0x17000);
    X[2] = (uint32_t)(2);
    X[1] = (uint64_t)(X[1] + 4088);
    fn_a684();
    X[0] = *(uint32_t*)((SP + 140));
    *(uint32_t*)((X[27] + 44)) = (uint32_t)X[0];
    goto loc_13188;
loc_132fc:
    if (((((uint32_t)X[0]) >> 0) & 1) == 0) goto loc_12e88;
    X[0] = (uint64_t)(X[25]);
    fn_plt_strlen();
    fn_plt_malloc();
    X[23] = (uint32_t)(0);
    X[24] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(X[25]);
    X[0] = (uint64_t)(0x17000);
    X[21] = (uint64_t)(SP + 168);
    X[19] = (uint64_t)(SP + 152);
    X[26] = (uint64_t)(X[0] + 3776);
    X[23] = (uint32_t)(((uint32_t)X[23]) + 1);
    SET_FLAGS_SUB32(((uint32_t)X[22]), 34, ((uint32_t)X[22]) - (34));
    if (COND_eq()) goto loc_133cc;
    /* nop */
    /* nop */
    /* nop */
loc_13340:
    SET_FLAGS_SUB32(((uint32_t)X[22]), 44, ((uint32_t)X[22]) - (44));
    X[0] = (uint64_t)(X[24]);
    if (COND_ne()) SET_FLAGS_SUB32(((uint32_t)X[22]), 0, ((uint32_t)X[22]) - (0));
    else { flag_N = (4 >> 3)&1; flag_Z = (4 >> 2)&1; flag_C = (4 >> 1)&1; flag_V = 4&1; }
    if (COND_eq()) goto loc_13364;
loc_13350:
    *(uint8_t*)(X[0]) = (uint8_t)X[22];
    X[0] += 1;
    X[1] += 1;
    X[22] = *(uint8_t*)(X[1]);
    SET_FLAGS_SUB32(((uint32_t)X[22]), 44, ((uint32_t)X[22]) - (44));
    if (COND_ne()) SET_FLAGS_SUB32(((uint32_t)X[22]), 0, ((uint32_t)X[22]) - (0));
    else { flag_N = (4 >> 3)&1; flag_Z = (4 >> 2)&1; flag_C = (4 >> 1)&1; flag_V = 4&1; }
    if (COND_ne()) goto loc_13350;
loc_13364:
    X[22] = (uint64_t)(X[1]);
    *(uint8_t*)(X[0]) = 0;
loc_1336c:
    X[3] = (uint32_t)(((uint32_t)X[23]));
    X[2] = (uint64_t)(X[26]);
    X[1] = (uint64_t)(50);
    X[0] = (uint64_t)(X[21]);
    fn_plt_snprintf();
    X[3] = (uint64_t)(X[19]);
    X[0] = (uint64_t)(X[24]);
    X[2] = (uint64_t)(0);
    X[1] = (uint32_t)(0);
    fn_da60();
    X[3] = *(uint64_t*)((X[20] + 16));
    if (((((uint32_t)X[0]) >> 0) & 1) == 0) goto loc_13450;
    memcpy(&D[0], (void*)((SP + 152)), 8);
    X[1] = (uint64_t)(X[24]);
    X[0] = (uint64_t)(X[21]);
    X[2] = (uint32_t)(3);
    fn_a684();
loc_133b0:
    X[1] = (uint64_t)(X[22]);
    X[0] = *(uint8_t*)(X[1]);
    X[1] += 1;
    if (((uint32_t)X[0]) == 0) goto loc_135e8;
    X[22] = *(uint8_t*)((X[22] + 1));
    X[23] = (uint32_t)(((uint32_t)X[23]) + 1);
    SET_FLAGS_SUB32(((uint32_t)X[22]), 34, ((uint32_t)X[22]) - (34));
    if (COND_ne()) goto loc_13340;
loc_133cc:
    X[0] = *(uint8_t*)((X[1] + 1));
    X[22] = (uint64_t)(X[1] + 1);
    if (((uint32_t)X[0]) == 0) goto loc_13618;
    X[1] = (uint64_t)(X[24] + 1);
    goto loc_1341c;
loc_133e0:
    SET_FLAGS_SUB32(((uint32_t)X[2]), 44, ((uint32_t)X[2]) - (44));
    if (COND_ne()) SET_FLAGS_SUB32(((uint32_t)X[2]), 0, ((uint32_t)X[2]) - (0));
    else { flag_N = (4 >> 3)&1; flag_Z = (4 >> 2)&1; flag_C = (4 >> 1)&1; flag_V = 4&1; }
    if (COND_eq()) goto loc_135f4;
    X[3] = *(uint8_t*)((X[22] + 2));
    X[1] = (uint64_t)(X[1] + 1);
    X[22] = (uint64_t)(X[22] + 1);
    *(uint8_t*)((X[1] + -2)) = (uint8_t)X[0];
    X[0] = (uint32_t)(((uint32_t)X[2]));
    X[2] = (uint32_t)(((uint32_t)X[3]));
loc_13404:
    *(uint8_t*)((X[1] + -1)) = (uint8_t)X[0];
    X[3] = (uint64_t)(X[1]);
    X[22] = (uint64_t)(X[22] + 1);
    X[0] = (uint32_t)(((uint32_t)X[2]));
    X[1] = (uint64_t)(X[1] + 1);
    if (((uint32_t)X[0]) == 0) goto loc_13448;
loc_1341c:
    X[2] = *(uint8_t*)((X[22] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 34, ((uint32_t)X[0]) - (34));
    if (COND_ne()) goto loc_13404;
    SET_FLAGS_SUB32(((uint32_t)X[2]), 34, ((uint32_t)X[2]) - (34));
    if (COND_ne()) goto loc_133e0;
    *(uint8_t*)((X[1] + -1)) = (uint8_t)X[0];
    X[3] = (uint64_t)(X[1]);
    X[0] = *(uint8_t*)((X[22] + 2));
    X[1] = (uint64_t)(X[1] + 1);
    X[22] = (uint64_t)(X[22] + 2);
    if (((uint32_t)X[0]) != 0) goto loc_1341c;
loc_13448:
    *(uint8_t*)(X[3]) = 0;
    goto loc_1336c;
loc_13450:
    D[0] = (double)0;
    X[1] = (uint64_t)(X[24]);
    X[0] = (uint64_t)(X[21]);
    X[2] = (uint32_t)(2);
    fn_a684();
    goto loc_133b0;
loc_13468:
    X[22] = (uint64_t)(X[25]);
    X[21] = (uint64_t)(SP + 168);
    X[19] = (uint64_t)(SP + 152);
    X[0] = (uint64_t)(0x17000);
    X[23] = (uint32_t)(1);
    *(uint64_t*)((SP + 128)) = X[0];
loc_13480:
    X[0] = *(uint64_t*)((SP + 128));
    X[3] = (uint32_t)(((uint32_t)X[23]));
    X[1] = (uint64_t)(50);
    X[2] = (uint64_t)(X[0] + 3776);
    X[0] = (uint64_t)(X[21]);
    fn_plt_snprintf();
    X[3] = (uint64_t)(X[19]);
    X[0] = (uint64_t)(X[22]);
    X[2] = (uint64_t)(0);
    X[1] = (uint32_t)(0);
    fn_da60();
    X[3] = *(uint64_t*)((X[20] + 16));
    if (((((uint32_t)X[0]) >> 0) & 1) == 0) goto loc_134cc;
    memcpy(&D[0], (void*)((SP + 152)), 8);
    X[1] = (uint64_t)(X[22]);
    X[0] = (uint64_t)(X[21]);
    X[2] = (uint32_t)(3);
    fn_a684();
    goto loc_13188;
loc_134cc:
    D[0] = (double)0;
    X[1] = (uint64_t)(X[22]);
    X[0] = (uint64_t)(X[21]);
    X[2] = (uint32_t)(2);
    fn_a684();
    goto loc_13188;
loc_134e4:
    X[26] = (uint64_t)(0x17000);
    X[27] = (uint64_t)(X[25]);
    X[26] = (uint64_t)(X[26] + 3776);
    X[24] = (uint64_t)(SP + 168);
    X[0] = (uint64_t)(SP + 152);
    X[23] = (uint32_t)(0);
    *(uint64_t*)((SP + 104)) = X[0];
loc_13500:
    X[0] = (uint32_t)(((uint32_t)X[22]) - 9);
    SET_FLAGS_SUB32(((uint32_t)X[22]), 32, ((uint32_t)X[22]) - (32));
    X[0] = (uint32_t)(((uint32_t)X[0]) & 255);
    if (COND_ne()) SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    else { flag_N = (0 >> 3)&1; flag_Z = (0 >> 2)&1; flag_C = (0 >> 1)&1; flag_V = 0&1; }
    if (COND_hi()) goto loc_13530;
loc_13514:
    X[22] = *(uint8_t*)((X[27] + 1));
    X[27] = (uint64_t)(X[27] + 1);
    X[0] = (uint32_t)(((uint32_t)X[22]) - 9);
    SET_FLAGS_SUB32(((uint32_t)X[22]), 32, ((uint32_t)X[22]) - (32));
    X[0] = (uint32_t)(((uint32_t)X[0]) & 255);
    if (COND_ne()) SET_FLAGS_SUB32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) - (1));
    else { flag_N = (0 >> 3)&1; flag_Z = (0 >> 2)&1; flag_C = (0 >> 1)&1; flag_V = 0&1; }
    if (COND_ls()) goto loc_13514;
loc_13530:
    if (((uint32_t)X[22]) == 0) goto loc_13188;
    X[23] = (uint32_t)(((uint32_t)X[23]) + 1);
    X[21] = (uint64_t)(X[27]);
    goto loc_13554;
loc_13540:
    SET_FLAGS_SUB32(((uint32_t)X[19]), 32, ((uint32_t)X[19]) - (32));
    if (COND_ne()) SET_FLAGS_SUB32(((uint32_t)X[19]), 9, ((uint32_t)X[19]) - (9));
    else { flag_N = (4 >> 3)&1; flag_Z = (4 >> 2)&1; flag_C = (4 >> 1)&1; flag_V = 4&1; }
    if (COND_eq()) goto loc_13560;
    SET_FLAGS_SUB32(((uint32_t)X[19]), 10, ((uint32_t)X[19]) - (10));
    if (COND_eq()) goto loc_13560;
loc_13554:
    X[22] = (uint64_t)(X[21]);
    X[21] += 1;
    X[19] = *(uint8_t*)(X[21]);
    if (((uint32_t)X[19]) != 0) goto loc_13540;
loc_13560:
    *(uint8_t*)(X[21]) = 0;
    X[3] = (uint32_t)(((uint32_t)X[23]));
    X[2] = (uint64_t)(X[26]);
    X[1] = (uint64_t)(50);
    X[0] = (uint64_t)(X[24]);
    fn_plt_snprintf();
    X[3] = *(uint64_t*)((SP + 104));
    X[0] = (uint64_t)(X[27]);
    X[2] = (uint64_t)(0);
    X[1] = (uint32_t)(0);
    fn_da60();
    X[3] = *(uint64_t*)((X[20] + 16));
    if (((((uint32_t)X[0]) >> 0) & 1) == 0) goto loc_135bc;
    memcpy(&D[0], (void*)((SP + 152)), 8);
    X[1] = (uint64_t)(X[27]);
    X[0] = (uint64_t)(X[24]);
    X[2] = (uint32_t)(3);
    fn_a684();
loc_135a8:
    *(uint8_t*)(X[21]) = (uint8_t)X[19];
    if (((uint32_t)X[19]) == 0) goto loc_13188;
    X[27] = (uint64_t)(X[22] + 2);
    X[22] = *(uint8_t*)((X[22] + 2));
    goto loc_13500;
loc_135bc:
    D[0] = (double)0;
    X[1] = (uint64_t)(X[27]);
    X[0] = (uint64_t)(X[24]);
    X[2] = (uint32_t)(2);
    fn_a684();
    goto loc_135a8;
loc_135d4:
    X[0] = *(uint32_t*)((SP + 104));
    X[23] = (uint32_t)(((uint32_t)X[0]) + 2);
    X[0] = *(uint32_t*)((SP + 140));
    *(uint32_t*)((X[27] + 44)) = (uint32_t)X[0];
    goto loc_13480;
loc_135e8:
    X[0] = (uint64_t)(X[24]);
    fn_plt_free();
    goto loc_13188;
loc_135f4:
    X[3] = (uint64_t)(X[1] - 1);
    X[22] = (uint64_t)(X[22] + 1);
    *(uint8_t*)(X[3]) = 0;
    goto loc_1336c;
loc_13604:
    X[0] = (uint64_t)(X[20]);
    X[28] = (uint64_t)(X[23]);
    fn_f520();
    X[27] = *(uint8_t*)(X[23]);
    goto loc_12e20;
loc_13618:
    X[3] = (uint64_t)(X[24]);
    *(uint8_t*)(X[3]) = 0;
    goto loc_1336c;
loc_13624:
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 2816);
    fn_c6a0();
}

/* Function condexpr at 0x13630 */
void fn_13630(void) {
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    X[19] = (uint64_t)(X[0]);
    X[0] = *(uint64_t*)(X[0]);
    if (X[0] == 0) goto loc_13690;
    fn_f5c0();
loc_1364c:
    X[1] = *(uint8_t*)((X[0] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 11, ((uint32_t)X[1]) - (11));
    if (COND_eq()) goto loc_13674;
    SET_FLAGS_SUB32(((uint32_t)X[1]), 4, ((uint32_t)X[1]) - (4));
    if (COND_eq()) goto loc_1369c;
loc_13660:
    X[0] = *(uint64_t*)((X[19] + 16));
    if (X[0] == 0) goto loc_1367c;
loc_13668:
    X[19] = *(uint64_t*)((SP + 16));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    fn_f5c0(); return;
loc_13674:
    X[0] = *(uint64_t*)((X[19] + 8));
    if (X[0] != 0) goto loc_13668;
loc_1367c:
    X[0] = (uint64_t)(0x40000);
    X[19] = *(uint64_t*)((SP + 16));
    X[0] = *(uint64_t*)((X[0] + 1952));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_13690:
    X[0] = (uint64_t)(0x40000);
    X[0] = *(uint64_t*)((X[0] + 1952));
    goto loc_1364c;
loc_1369c:
    fn_f520();
    goto loc_13660;
}

/* Function ifstat at 0x136a4 */
void fn_136a4(void) {
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    X[19] = (uint64_t)(X[0]);
    X[0] = *(uint64_t*)(X[0]);
    if (X[0] == 0) goto loc_13720;
    fn_f5c0();
loc_136c0:
    X[1] = *(uint8_t*)((X[0] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 11, ((uint32_t)X[1]) - (11));
    if (COND_eq()) goto loc_1370c;
    X[2] = *(uint64_t*)((X[19] + 16));
    if (X[2] == 0) goto loc_13700;
    SET_FLAGS_SUB32(((uint32_t)X[1]), 4, ((uint32_t)X[1]) - (4));
    if (COND_eq()) goto loc_136ec;
loc_136dc:
    X[19] = *(uint64_t*)((SP + 16));
    X[0] = (uint64_t)(X[2]);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    fn_f5c0(); return;
loc_136ec:
    fn_f520();
    X[2] = *(uint64_t*)((X[19] + 16));
    if (X[2] != 0) goto loc_136dc;
loc_136f8:
    X[0] = (uint64_t)(0x40000);
    X[0] = *(uint64_t*)((X[0] + 1952));
loc_13700:
    X[19] = *(uint64_t*)((SP + 16));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_1370c:
    X[0] = *(uint64_t*)((X[19] + 8));
    if (X[0] == 0) goto loc_136f8;
    X[19] = *(uint64_t*)((SP + 16));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    fn_f5c0(); return;
loc_13720:
    X[0] = (uint64_t)(0x40000);
    X[0] = *(uint64_t*)((X[0] + 1952));
    goto loc_136c0;
}

/* Function whilestat at 0x1372c */
void fn_1372c(void) {
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    X[19] = (uint64_t)(X[0]);
loc_1373c:
    X[0] = *(uint64_t*)(X[19]);
    if (X[0] == 0) goto loc_137a0;
loc_13744:
    fn_f5c0();
loc_13748:
    X[1] = *(uint8_t*)((X[0] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 11, ((uint32_t)X[1]) - (11));
    if (COND_ne()) goto loc_13788;
    X[0] = *(uint64_t*)((X[19] + 8));
    if (X[0] == 0) goto loc_137dc;
    fn_f5c0();
loc_13760:
    X[1] = *(uint8_t*)((X[0] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 23, ((uint32_t)X[1]) - (23));
    if (COND_eq()) goto loc_137c8;
    if (COND_hi()) goto loc_137ac;
    SET_FLAGS_SUB32(((uint32_t)X[1]), 4, ((uint32_t)X[1]) - (4));
    if (COND_eq()) goto loc_13794;
    X[1] = (uint32_t)(((uint32_t)X[1]) - 21);
    X[1] = (uint32_t)(((uint32_t)X[1]) & 255);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 1, ((uint32_t)X[1]) - (1));
    if (COND_hi()) goto loc_1373c;
loc_13788:
    X[19] = *(uint64_t*)((SP + 16));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_13794:
    fn_f520();
    X[0] = *(uint64_t*)(X[19]);
    if (X[0] != 0) goto loc_13744;
loc_137a0:
    X[0] = (uint64_t)(0x40000);
    X[0] = *(uint64_t*)((X[0] + 1952));
    goto loc_13748;
loc_137ac:
    X[1] = (uint32_t)(((uint32_t)X[1]) - 25);
    X[1] = (uint32_t)(((uint32_t)X[1]) & 255);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 1, ((uint32_t)X[1]) - (1));
    if (COND_hi()) goto loc_1373c;
    X[19] = *(uint64_t*)((SP + 16));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_137c8:
    X[0] = (uint64_t)(0x40000);
    X[19] = *(uint64_t*)((SP + 16));
    X[0] = *(uint64_t*)((X[0] + 1952));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_137dc:
    X[0] = (uint64_t)(0x40000);
    X[0] = *(uint64_t*)((X[0] + 1952));
    goto loc_13760;
}

/* Function dostat at 0x137e8 */
void fn_137e8(void) {
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    X[19] = (uint64_t)(X[0]);
    X[0] = *(uint64_t*)(X[19]);
    if (X[0] == 0) goto loc_13840;
loc_13800:
    fn_f5c0();
    X[1] = *(uint8_t*)((X[0] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 23, ((uint32_t)X[1]) - (23));
    if (COND_eq()) goto loc_13854;
loc_13810:
    if (COND_hi()) goto loc_13884;
    SET_FLAGS_SUB32(((uint32_t)X[1]), 4, ((uint32_t)X[1]) - (4));
    if (COND_ne()) goto loc_13868;
    fn_f520();
loc_13820:
    X[0] = *(uint64_t*)((X[19] + 8));
    if (X[0] == 0) goto loc_138a0;
    fn_f5c0();
loc_1382c:
    X[1] = *(uint8_t*)((X[0] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 11, ((uint32_t)X[1]) - (11));
    if (COND_ne()) goto loc_13878;
    X[0] = *(uint64_t*)(X[19]);
    if (X[0] != 0) goto loc_13800;
loc_13840:
    X[0] = (uint64_t)(0x40000);
    X[0] = *(uint64_t*)((X[0] + 1952));
    X[1] = *(uint8_t*)((X[0] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 23, ((uint32_t)X[1]) - (23));
    if (COND_ne()) goto loc_13810;
loc_13854:
    X[0] = (uint64_t)(0x40000);
    X[19] = *(uint64_t*)((SP + 16));
    X[0] = *(uint64_t*)((X[0] + 1952));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_13868:
    X[1] = (uint32_t)(((uint32_t)X[1]) - 21);
    X[1] = (uint32_t)(((uint32_t)X[1]) & 255);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 1, ((uint32_t)X[1]) - (1));
    if (COND_hi()) goto loc_13820;
loc_13878:
    X[19] = *(uint64_t*)((SP + 16));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_13884:
    X[1] = (uint32_t)(((uint32_t)X[1]) - 25);
    X[1] = (uint32_t)(((uint32_t)X[1]) & 255);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 1, ((uint32_t)X[1]) - (1));
    if (COND_hi()) goto loc_13820;
    X[19] = *(uint64_t*)((SP + 16));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_138a0:
    X[0] = (uint64_t)(0x40000);
    X[0] = *(uint64_t*)((X[0] + 1952));
    goto loc_1382c;
}

/* Function forstat at 0x138ac */
void fn_138ac(void) {
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    X[19] = (uint64_t)(X[0]);
    X[0] = *(uint64_t*)(X[0]);
    if (X[0] == 0) goto loc_1391c;
loc_138c4:
    fn_f5c0();
    X[1] = *(uint8_t*)((X[0] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 4, ((uint32_t)X[1]) - (4));
    if (COND_eq()) goto loc_13930;
loc_138d4:
    X[0] = *(uint64_t*)((X[19] + 8));
    if (X[0] == 0) goto loc_138ec;
    fn_f5c0();
    X[1] = *(uint8_t*)((X[0] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 11, ((uint32_t)X[1]) - (11));
    if (COND_ne()) goto loc_13940;
loc_138ec:
    X[0] = *(uint64_t*)((X[19] + 24));
    if (X[0] == 0) goto loc_13984;
    fn_f5c0();
loc_138f8:
    X[1] = *(uint8_t*)((X[0] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 23, ((uint32_t)X[1]) - (23));
    if (COND_eq()) goto loc_13938;
    if (COND_hi()) goto loc_13968;
    SET_FLAGS_SUB32(((uint32_t)X[1]), 4, ((uint32_t)X[1]) - (4));
    if (COND_ne()) goto loc_1394c;
    fn_f520();
loc_13914:
    X[0] = *(uint64_t*)((X[19] + 16));
    if (X[0] != 0) goto loc_138c4;
loc_1391c:
    X[0] = (uint64_t)(0x40000);
    X[0] = *(uint64_t*)((X[0] + 1952));
    X[1] = *(uint8_t*)((X[0] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 4, ((uint32_t)X[1]) - (4));
    if (COND_ne()) goto loc_138d4;
loc_13930:
    fn_f520();
    goto loc_138d4;
loc_13938:
    X[0] = (uint64_t)(0x40000);
    X[0] = *(uint64_t*)((X[0] + 1952));
loc_13940:
    X[19] = *(uint64_t*)((SP + 16));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_1394c:
    X[1] = (uint32_t)(((uint32_t)X[1]) - 21);
    X[1] = (uint32_t)(((uint32_t)X[1]) & 255);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 1, ((uint32_t)X[1]) - (1));
    if (COND_hi()) goto loc_13914;
    X[19] = *(uint64_t*)((SP + 16));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_13968:
    X[1] = (uint32_t)(((uint32_t)X[1]) - 25);
    X[1] = (uint32_t)(((uint32_t)X[1]) & 255);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 1, ((uint32_t)X[1]) - (1));
    if (COND_hi()) goto loc_13914;
    X[19] = *(uint64_t*)((SP + 16));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_13984:
    X[0] = (uint64_t)(0x40000);
    X[0] = *(uint64_t*)((X[0] + 1952));
    goto loc_138f8;
}

/* Function instat at 0x13990 */
void fn_13990(void) {
    SP += -64;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint64_t)(X[0]);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[0] = *(uint64_t*)(X[0]);
    if (X[0] == 0) goto loc_13af0;
    fn_f5c0();
    X[21] = (uint64_t)(X[0]);
    X[0] = *(uint64_t*)((X[20] + 8));
    if (X[0] == 0) goto loc_13b00;
loc_139bc:
    fn_f5c0();
loc_139c0:
    X[1] = *(uint32_t*)((X[0] + 32));
    if (((((uint32_t)X[1]) >> 4) & 1) == 0) goto loc_13a84;
    X[1] = *(uint8_t*)((X[0] + 1));
    X[22] = *(uint64_t*)((X[0] + 16));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 4, ((uint32_t)X[1]) - (4));
    if (COND_eq()) goto loc_13b0c;
loc_139d8:
    X[0] = *(uint32_t*)((X[22] + 4));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    if (COND_le()) goto loc_13a84;
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    X[23] = (uint64_t)(0);
loc_139ec:
    X[1] = *(uint64_t*)((X[22] + 8));
    X[24] = *(uint64_t*)((X[1] + (((uint64_t)(uint32_t)((uint32_t)X[23])) << 3)));
    if (X[24] == 0) goto loc_13a74;
loc_139f8:
    X[1] = *(uint64_t*)((X[24] + 8));
    X[0] = (uint64_t)(X[21]);
    fn_b5e8();
    X[0] = *(uint64_t*)((X[20] + 16));
    X[24] = *(uint64_t*)((X[24] + 48));
    if (X[0] == 0) goto loc_13ae4;
    fn_f5c0();
    X[19] = (uint64_t)(X[0]);
loc_13a18:
    X[1] = *(uint8_t*)((X[19] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 23, ((uint32_t)X[1]) - (23));
    if (COND_eq()) goto loc_13ab8;
    if (COND_hi()) goto loc_13aa0;
    SET_FLAGS_SUB32(((uint32_t)X[1]), 4, ((uint32_t)X[1]) - (4));
    if (COND_eq()) goto loc_13a64;
    X[1] = (uint32_t)(((uint32_t)X[1]) - 21);
    X[1] = (uint32_t)(((uint32_t)X[1]) & 255);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 1, ((uint32_t)X[1]) - (1));
    if (COND_hi()) goto loc_13a6c;
loc_13a40:
    X[0] = *(uint8_t*)((X[21] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_13b20;
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
loc_13a50:
    X[0] = (uint64_t)(X[19]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    return;
loc_13a64:
    X[0] = (uint64_t)(X[19]);
    fn_f520();
loc_13a6c:
    if (X[24] != 0) goto loc_139f8;
loc_13a70:
    X[0] = *(uint32_t*)((X[22] + 4));
loc_13a74:
    X[23] = (uint64_t)(X[23] + 1);
    SET_FLAGS_SUB32(((uint32_t)X[0]), ((uint32_t)X[23]), ((uint32_t)X[0]) - (((uint32_t)X[23])));
    if (COND_gt()) goto loc_139ec;
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
loc_13a84:
    X[0] = (uint64_t)(0x40000);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[19] = *(uint64_t*)((X[0] + 1952));
    X[0] = (uint64_t)(X[19]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    return;
loc_13aa0:
    X[1] = (uint32_t)(((uint32_t)X[1]) - 25);
    X[1] = (uint32_t)(((uint32_t)X[1]) & 255);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 1, ((uint32_t)X[1]) - (1));
    if (COND_ls()) goto loc_13a40;
    if (X[24] != 0) goto loc_139f8;
    goto loc_13a70;
loc_13ab8:
    X[0] = *(uint8_t*)((X[21] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_13b14;
loc_13ac4:
    X[0] = (uint64_t)(0x40000);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[19] = *(uint64_t*)((X[0] + 1952));
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[0] = (uint64_t)(X[19]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    return;
loc_13ae4:
    X[0] = (uint64_t)(0x40000);
    X[19] = *(uint64_t*)((X[0] + 1952));
    goto loc_13a18;
loc_13af0:
    X[0] = (uint64_t)(0x40000);
    X[21] = *(uint64_t*)((X[0] + 1952));
    X[0] = *(uint64_t*)((X[20] + 8));
    if (X[0] != 0) goto loc_139bc;
loc_13b00:
    X[0] = (uint64_t)(0x40000);
    X[0] = *(uint64_t*)((X[0] + 1952));
    goto loc_139c0;
loc_13b0c:
    fn_f520();
    goto loc_139d8;
loc_13b14:
    X[0] = (uint64_t)(X[21]);
    fn_f520();
    goto loc_13ac4;
loc_13b20:
    X[0] = (uint64_t)(X[21]);
    fn_f520();
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    goto loc_13a50;
}

/* Function bltin at 0x13b30 */
void fn_13b30(void) {
    SP += -96;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint64_t)(X[0]);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[0] = *(uint64_t*)(X[0]);
    fn_a1f0();
    X[21] = (uint32_t)(((uint32_t)X[0]));
    X[2] = *(uint64_t*)((X[19] + 8));
    if (X[2] == 0) goto loc_13ecc;
    X[0] = (uint64_t)(X[2]);
    fn_f5c0();
    X[2] = *(uint64_t*)((X[19] + 8));
    X[20] = (uint64_t)(X[0]);
loc_13b68:
    X[0] = (uint32_t)(((uint32_t)X[21]) - 1);
    X[19] = *(uint64_t*)((X[2] + 8));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 13, ((uint32_t)X[0]) - (13));
    if (COND_ls()) goto loc_13b90;
    X[0] = (uint64_t)(0x18000);
    X[1] = (uint32_t)(((uint32_t)X[21]));
    X[0] = (uint64_t)(X[0] + 2944);
    *(uint64_t*)((SP + 48)) = X[23];
    memcpy((void*)((SP + 64)), &D[14], 8);
    memcpy((void*)(((SP + 64)) + 8), &D[15], 8);
    fn_c6a0();
loc_13b90:
    X[1] = (uint64_t)(0x1e000);
    X[1] = (uint64_t)(X[1] + 1104);
    memcpy((void*)((SP + 64)), &D[14], 8);
    memcpy((void*)(((SP + 64)) + 8), &D[15], 8);
    X[1] = *(uint16_t*)((X[1] + (((uint64_t)(uint32_t)((uint32_t)X[0])) << 1)));
    X[0] = (uint64_t)(0x13bac);
    X[1] = (uint64_t)(X[0] + (((int64_t)(int16_t)((uint32_t)X[1])) << 2));
    switch ((uint32_t)X[0]) {
        case 0: goto loc_13cc4;
        case 1: goto loc_13ce0;
        case 2: goto loc_13d20;
        case 3: goto loc_13d50;
        case 4: goto loc_13d80;
        case 5: goto loc_13d98;
        case 6: goto loc_13e0c;
        case 7: goto loc_13e1c;
        case 8: goto loc_13e50;
        case 9: goto loc_13e68;
        case 10: goto loc_13e80;
        case 11: goto loc_13bac;
        case 12: goto loc_13bac;
        case 13: goto loc_13c10;
        default: return;
    }
loc_13bac:
    X[0] = (uint64_t)(X[20]);
    SET_FLAGS_SUB32(((uint32_t)X[21]), 12, ((uint32_t)X[21]) - (12));
    if (COND_eq()) goto loc_13f4c;
    fn_b8e0();
    X[2] = (uint64_t)(0x3f000);
    X[2] = *(uint64_t*)((X[2] + 4048));
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3992));
    fn_e8e8();
    X[19] = (uint64_t)(X[0]);
loc_13bd4:
    X[0] = *(uint8_t*)((X[20] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_13fb8;
loc_13be0:
    fn_102d0();
    X[20] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(X[19]);
    fn_b5e8();
    X[0] = (uint64_t)(X[19]);
    fn_plt_free();
loc_13bf8:
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[0] = (uint64_t)(X[20]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    memcpy(&D[14], (void*)((SP + 64)), 8);
    memcpy(&D[15], (void*)(((SP + 64)) + 8), 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 96;
    return;
loc_13c10:
    X[0] = *(uint32_t*)((X[20] + 32));
    if (((((uint32_t)X[0]) >> 7) & 1) == 0) goto loc_13ee8;
loc_13c18:
    X[0] = (uint64_t)(0x41000);
    *(uint64_t*)((SP + 48)) = X[23];
    X[23] = (uint64_t)(X[0] + 40);
    X[22] = (uint64_t)(0);
    X[0] = *(uint64_t*)((X[0] + 40));
    X[21] = (uint64_t)(0);
    if (X[0] == 0) goto loc_13c64;
    /* nop */
    /* nop */
    /* nop */
loc_13c40:
    X[0] = *(uint64_t*)((X[23] + 8));
    X[0] = *(uint64_t*)((X[0] + X[22]));
    if (X[0] == 0) goto loc_13c50;
    fn_plt_fflush();
loc_13c50:
    X[0] = *(uint64_t*)(X[23]);
    X[21] = (uint64_t)(X[21] + 1);
    X[22] = (uint64_t)(X[22] + 24);
    SET_FLAGS_SUB64(X[21], X[0], X[21] - (X[0]));
    if (COND_cc()) goto loc_13c40;
loc_13c64:
    X[23] = *(uint64_t*)((SP + 48));
    D[15] = (double)0;
    memcpy((void*)((SP + 88)), &D[15], 8);
loc_13c70:
    X[0] = *(uint8_t*)((X[20] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_13e00;
loc_13c7c:
    fn_102d0();
    D[0] = D[15];
    X[20] = (uint64_t)(X[0]);
    fn_ae40();
    if (X[19] == 0) goto loc_13bf8;
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 2976);
    fn_d86c();
    goto loc_13ca8;
loc_13ca0:
    X[19] = *(uint64_t*)((X[19] + 8));
    if (X[19] == 0) goto loc_13bf8;
loc_13ca8:
    X[0] = (uint64_t)(X[19]);
    fn_f5c0();
    X[1] = *(uint8_t*)((X[0] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 4, ((uint32_t)X[1]) - (4));
    if (COND_ne()) goto loc_13ca0;
    fn_f520();
    goto loc_13ca0;
loc_13cc4:
    X[0] = *(uint32_t*)((X[20] + 32));
    if (((((uint32_t)X[0]) >> 4) & 1) == 0) goto loc_13f6c;
    X[0] = *(uint64_t*)((X[20] + 16));
    X[0] = *(uint32_t*)(X[0]);
    D[15] = (double)(int32_t)X[0];
    memcpy((void*)((SP + 88)), &D[15], 8);
    goto loc_13c70;
loc_13ce0:
    fn_plt___errno_location();
    X[1] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[20]);
    *(uint64_t*)(X[1]) = 0ULL;
    fn_b4cc();
    SET_FLAGS_FCMP(D[0], 0.0);
    if (COND_pl()) goto loc_13d04;
    fn_plt_sqrt();
    goto loc_13d08;
loc_13d04:
    D[0] = sqrt(D[0]);
loc_13d08:
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 2888);
    fn_d940();
    D[15] = D[0];
    memcpy((void*)((SP + 88)), &D[0], 8);
    goto loc_13c70;
loc_13d20:
    fn_plt___errno_location();
    X[1] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[20]);
    *(uint64_t*)(X[1]) = 0ULL;
    fn_b4cc();
    fn_plt_exp();
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 2880);
    fn_d940();
    D[15] = D[0];
    memcpy((void*)((SP + 88)), &D[0], 8);
    goto loc_13c70;
loc_13d50:
    fn_plt___errno_location();
    X[1] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[20]);
    *(uint64_t*)(X[1]) = 0ULL;
    fn_b4cc();
    fn_plt_log();
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 2872);
    fn_d940();
    D[15] = D[0];
    memcpy((void*)((SP + 88)), &D[0], 8);
    goto loc_13c70;
loc_13d80:
    X[0] = (uint64_t)(X[20]);
    fn_b4cc();
    X[0] = (uint64_t)(SP + 88);
    fn_plt_modf();
    memcpy(&D[15], (void*)((SP + 88)), 8);
    goto loc_13c70;
loc_13d98:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3680));
    X[0] = *(uint64_t*)(X[0]);
    fn_plt_fflush();
    X[0] = (uint64_t)(X[20]);
    fn_b8e0();
    fn_plt_system();
    D[15] = -1.0;
    SET_FLAGS_ADD32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) + (1));
    if (COND_eq()) goto loc_13de8;
    tmp_res = ((uint32_t)X[0]) & (127);
    X[2] = (uint32_t)(tmp_res);
    SET_FLAGS_LOGIC32(tmp_res);
    if (COND_eq()) goto loc_13f2c;
    X[1] = (uint32_t)(((uint32_t)X[2]) + 1);
    D[15] = (double)0;
    X[1] = ((int64_t)X[1] << (64 - 1 - 7)) >> (64 - 7);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 0, ((uint32_t)X[1]) - (0));
    if (COND_le()) goto loc_13de8;
    if (((((uint32_t)X[0]) >> 7) & 1) != 0) goto loc_13fc4;
    X[2] = (uint32_t)(((uint32_t)X[2]) + 256);
    D[15] = (double)(int32_t)X[2];
loc_13de8:
    memcpy((void*)((SP + 88)), &D[15], 8);
loc_13dec:
    X[0] = *(uint8_t*)((X[20] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_ne()) goto loc_13c7c;
    /* nop */
    /* nop */
loc_13e00:
    X[0] = (uint64_t)(X[20]);
    fn_f520();
    goto loc_13c7c;
loc_13e0c:
    fn_plt_random();
    D[15] = (double)(int64_t)X[0];
    memcpy((void*)((SP + 88)), &D[15], 8);
    goto loc_13c70;
loc_13e1c:
    X[0] = *(uint32_t*)((X[20] + 32));
    if (((((uint32_t)X[0]) >> 7) & 1) != 0) goto loc_13ed8;
    X[0] = (uint64_t)(X[20]);
    fn_b4cc();
    D[14] = D[0];
loc_13e30:
    X[0] = (uint64_t)D[14];
    fn_plt_srandom();
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3952));
    memcpy(&D[15], (void*)(X[0]), 8);
    memcpy((void*)(X[0]), &D[14], 8);
    memcpy((void*)((SP + 88)), &D[15], 8);
    goto loc_13dec;
loc_13e50:
    X[0] = (uint64_t)(X[20]);
    fn_b4cc();
    fn_plt_sin();
    D[15] = D[0];
    memcpy((void*)((SP + 88)), &D[0], 8);
    goto loc_13c70;
loc_13e68:
    X[0] = (uint64_t)(X[20]);
    fn_b4cc();
    fn_plt_cos();
    D[15] = D[0];
    memcpy((void*)((SP + 88)), &D[0], 8);
    goto loc_13c70;
loc_13e80:
    if (X[19] == 0) goto loc_13f84;
    X[0] = (uint64_t)(X[19]);
    fn_f5c0();
    X[21] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[20]);
    fn_b4cc();
    D[15] = D[0];
    X[0] = (uint64_t)(X[21]);
    fn_b4cc();
    D[1] = D[0];
    D[0] = D[15];
    fn_plt_atan2();
    memcpy((void*)((SP + 88)), &D[0], 8);
    X[0] = *(uint8_t*)((X[21] + 1));
    D[15] = D[0];
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_13f3c;
    X[19] = *(uint64_t*)((X[19] + 8));
    goto loc_13c70;
loc_13ecc:
    X[0] = (uint64_t)(0x40000);
    X[20] = *(uint64_t*)((X[0] + 1952));
    goto loc_13b68;
loc_13ed8:
    X[0] = (uint64_t)(0);
    fn_plt_time();
    D[14] = (double)(int64_t)X[0];
    goto loc_13e30;
loc_13ee8:
    X[0] = (uint64_t)(X[20]);
    fn_b8e0();
    X[0] = *(uint8_t*)(X[0]);
    if (((uint32_t)X[0]) == 0) goto loc_13c18;
    X[0] = (uint64_t)(X[20]);
    fn_b8e0();
    X[1] = (uint64_t)(X[0]);
    X[0] = *(uint8_t*)(X[0]);
    if (((uint32_t)X[0]) == 0) goto loc_14000;
    X[2] = (uint64_t)(0);
    X[0] = (uint32_t)(14);
    fn_ea30();
    if (X[0] == 0) goto loc_13fd4;
    fn_plt_fflush();
    D[15] = (double)(int32_t)X[0];
    memcpy((void*)((SP + 88)), &D[15], 8);
    goto loc_13c70;
loc_13f2c:
    X[0] = (X[0] >> 8) & 0xffULL;
    D[15] = (double)(int32_t)X[0];
    memcpy((void*)((SP + 88)), &D[15], 8);
    goto loc_13dec;
loc_13f3c:
    X[0] = (uint64_t)(X[21]);
    fn_f520();
    X[19] = *(uint64_t*)((X[19] + 8));
    goto loc_13c70;
loc_13f4c:
    fn_b8e0();
    X[2] = (uint64_t)(0x3f000);
    X[2] = *(uint64_t*)((X[2] + 3984));
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3648));
    fn_e8e8();
    X[19] = (uint64_t)(X[0]);
    goto loc_13bd4;
loc_13f6c:
    X[0] = (uint64_t)(X[20]);
    fn_b8e0();
    fn_f2c0();
    D[15] = (double)(int32_t)X[0];
    memcpy((void*)((SP + 88)), &D[15], 8);
    goto loc_13c70;
loc_13f84:
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 2896);
    fn_d86c();
    D[15] = 1.0;
    X[0] = *(uint8_t*)((X[20] + 1));
    memcpy((void*)((SP + 88)), &D[15], 8);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_13fe4;
    fn_102d0();
    D[0] = D[15];
    X[20] = (uint64_t)(X[0]);
    fn_ae40();
    goto loc_13bf8;
loc_13fb8:
    X[0] = (uint64_t)(X[20]);
    fn_f520();
    goto loc_13be0;
loc_13fc4:
    X[2] = (uint32_t)(((uint32_t)X[2]) + 512);
    D[15] = (double)(int32_t)X[2];
    memcpy((void*)((SP + 88)), &D[15], 8);
    goto loc_13dec;
loc_13fd4:
    D[31] = -1.0;
    D[15] = D[31];
    memcpy((void*)((SP + 88)), &D[31], 8);
    goto loc_13c70;
loc_13fe4:
    X[0] = (uint64_t)(X[20]);
    fn_f520();
    fn_102d0();
    D[0] = D[15];
    X[20] = (uint64_t)(X[0]);
    fn_ae40();
    goto loc_13bf8;
loc_14000:
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 2016);
    *(uint64_t*)((SP + 48)) = X[23];
    fn_c6a0();
}

/* Function redirect at 0x14010 */
void fn_14010(void) {
    SP += -48;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint32_t)(((uint32_t)X[0]));
    *(uint64_t*)((SP + 32)) = X[21];
    if (X[1] == 0) goto loc_1409c;
    X[0] = (uint64_t)(X[1]);
    fn_f5c0();
    X[21] = (uint64_t)(X[0]);
loc_14034:
    X[0] = (uint64_t)(X[21]);
    fn_b8e0();
    X[19] = (uint64_t)(X[0]);
    X[0] = *(uint8_t*)(X[0]);
    if (((uint32_t)X[0]) == 0) goto loc_140a8;
    X[0] = (uint32_t)(((uint32_t)X[20]));
    X[1] = (uint64_t)(X[19]);
    X[2] = (uint64_t)(0);
    fn_ea30();
    X[20] = (uint64_t)(X[0]);
    if (X[0] == 0) goto loc_140b4;
    X[0] = *(uint8_t*)((X[21] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_14080;
    X[21] = *(uint64_t*)((SP + 32));
    X[0] = (uint64_t)(X[20]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_14080:
    X[0] = (uint64_t)(X[21]);
    fn_f520();
    X[21] = *(uint64_t*)((SP + 32));
    X[0] = (uint64_t)(X[20]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_1409c:
    X[0] = (uint64_t)(0x40000);
    X[21] = *(uint64_t*)((X[0] + 1952));
    goto loc_14034;
loc_140a8:
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 2016);
    fn_c6a0();
loc_140b4:
    X[0] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[19]);
    X[0] = (uint64_t)(X[0] + 1016);
    fn_c6a0();
}

/* Function openfile at 0x140c4 */
void fn_140c4(void) {
    X[3] = *(uint8_t*)(X[1]);
    if (((uint32_t)X[3]) == 0) goto loc_140d0;
    fn_ea30(); return;
loc_140d0:
    SP += -16;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 2016);
    X[29] = (uint64_t)(SP);
    fn_c6a0();
}

/* Function filename at 0x140e4 */
void fn_140e4(void) {
    X[1] = (uint64_t)(0x41000);
    X[2] = (uint64_t)(X[1] + 40);
    X[4] = *(uint64_t*)((X[1] + 40));
    if (X[4] == 0) goto loc_14124;
    X[1] = *(uint64_t*)((X[2] + 8));
    X[2] = (uint64_t)(0);
    goto loc_1410c;
loc_14100:
    X[1] = (uint64_t)(X[1] + 24);
    SET_FLAGS_SUB64(X[2], X[4], X[2] - (X[4]));
    if (COND_eq()) goto loc_14124;
loc_1410c:
    X[3] = *(uint64_t*)(X[1]);
    X[2] = (uint64_t)(X[2] + 1);
    SET_FLAGS_SUB64(X[3], X[0], X[3] - (X[0]));
    if (COND_ne()) goto loc_14100;
    X[0] = *(uint64_t*)((X[1] + 8));
    return;
loc_14124:
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 3024);
    return;
}

/* Function awkprintf at 0x14130 */
void fn_14130(void) {
    SP += -64;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3696));
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint64_t)(X[0]);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[1] = *(uint32_t*)(X[1]);
    X[1] = (uint32_t)(((uint32_t)X[1]) + (((uint32_t)X[1]) << 1));
    *(uint32_t*)((SP + 52)) = (uint32_t)X[1];
    X[0] = (int64_t)(int32_t)X[1];
    fn_plt_malloc();
    *(uint64_t*)((SP + 56)) = X[0];
    if (X[0] == 0) goto loc_14260;
    X[0] = *(uint64_t*)(X[20]);
    X[19] = *(uint64_t*)((X[0] + 8));
    fn_f5c0();
    X[21] = (uint64_t)(X[0]);
    fn_b8e0();
    X[3] = (uint64_t)(X[19]);
    X[2] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(SP + 52);
    X[0] = (uint64_t)(SP + 56);
    fn_11450();
    X[19] = (int64_t)(int32_t)X[0];
    X[22] = *(uint64_t*)((SP + 56));
    SET_FLAGS_ADD32(((uint32_t)X[19]), 1, ((uint32_t)X[19]) + (1));
    if (COND_eq()) goto loc_14250;
    X[0] = *(uint8_t*)((X[21] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_14244;
loc_141ac:
    X[0] = *(uint64_t*)((X[20] + 8));
    if (X[0] == 0) goto loc_1420c;
    fn_a1f0();
    X[1] = *(uint64_t*)((X[20] + 16));
    fn_14010();
    X[20] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(X[19]);
    X[3] = (uint64_t)(X[20]);
    X[2] = (uint64_t)(1);
    X[0] = (uint64_t)(X[22]);
    fn_plt_fwrite();
    X[0] = (uint64_t)(X[20]);
    fn_plt_fflush();
    X[0] = (uint64_t)(X[20]);
    fn_plt_ferror();
    if (((uint32_t)X[0]) != 0) goto loc_1426c;
loc_141ec:
    X[0] = (uint64_t)(X[22]);
    fn_plt_free();
    X[0] = (uint64_t)(0x40000);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[0] = *(uint64_t*)((X[0] + 1952));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    return;
loc_1420c:
    X[3] = (uint64_t)(0x3f000);
    X[3] = *(uint64_t*)((X[3] + 3680));
    X[1] = (uint64_t)(X[19]);
    X[0] = (uint64_t)(X[22]);
    X[2] = (uint64_t)(1);
    X[19] = (uint64_t)(X[3]);
    X[3] = *(uint64_t*)(X[3]);
    fn_plt_fwrite();
    X[0] = *(uint64_t*)(X[19]);
    fn_plt_ferror();
    if (((uint32_t)X[0]) == 0) goto loc_141ec;
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 3112);
    fn_c6a0();
loc_14244:
    X[0] = (uint64_t)(X[21]);
    fn_f520();
    goto loc_141ac;
loc_14250:
    X[0] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[22]);
    X[0] = (uint64_t)(X[0] + 3064);
    fn_c6a0();
loc_14260:
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 3032);
    fn_c6a0();
loc_1426c:
    X[0] = (uint64_t)(X[20]);
    fn_140e4();
    X[2] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[2] + 3136);
    fn_c6a0();
}

/* Function printstat at 0x14284 */
void fn_14284(void) {
    SP += -64;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    X[23] = (uint64_t)(X[0]);
    X[0] = *(uint64_t*)((X[0] + 8));
    if (X[0] == 0) goto loc_14370;
    fn_a1f0();
    X[1] = *(uint64_t*)((X[23] + 16));
    fn_14010();
    X[21] = (uint64_t)(X[0]);
    X[19] = *(uint64_t*)(X[23]);
    if (X[19] == 0) goto loc_1432c;
loc_142bc:
    X[22] = (uint64_t)(0x3f000);
    X[22] = *(uint64_t*)((X[22] + 3880));
    X[24] = (uint64_t)(0x3f000);
    X[24] = *(uint64_t*)((X[24] + 3736));
    goto loc_142e8;
loc_142d0:
    X[0] = *(uint64_t*)(X[22]);
    fn_b8e0();
    X[1] = (uint64_t)(X[21]);
    fn_plt_fputs();
    X[19] = *(uint64_t*)((X[19] + 8));
    if (X[19] == 0) goto loc_1432c;
loc_142e8:
    X[0] = (uint64_t)(X[19]);
    fn_f5c0();
    X[20] = (uint64_t)(X[0]);
    fn_b8ec();
    X[1] = (uint64_t)(X[21]);
    fn_plt_fputs();
    X[1] = *(uint8_t*)((X[20] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 4, ((uint32_t)X[1]) - (4));
    if (COND_eq()) goto loc_14364;
loc_1430c:
    X[1] = *(uint64_t*)((X[19] + 8));
    if (X[1] != 0) goto loc_142d0;
    X[0] = *(uint64_t*)(X[24]);
    fn_b8e0();
    X[1] = (uint64_t)(X[21]);
    fn_plt_fputs();
    X[19] = *(uint64_t*)((X[19] + 8));
    if (X[19] != 0) goto loc_142e8;
loc_1432c:
    X[0] = *(uint64_t*)((X[23] + 8));
    if (X[0] == 0) goto loc_1433c;
    X[0] = (uint64_t)(X[21]);
    fn_plt_fflush();
loc_1433c:
    X[0] = (uint64_t)(X[21]);
    fn_plt_ferror();
    if (((uint32_t)X[0]) != 0) goto loc_14388;
    X[0] = (uint64_t)(0x40000);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[0] = *(uint64_t*)((X[0] + 1952));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    return;
loc_14364:
    X[0] = (uint64_t)(X[20]);
    fn_f520();
    goto loc_1430c;
loc_14370:
    X[19] = *(uint64_t*)(X[23]);
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3680));
    X[21] = *(uint64_t*)(X[0]);
    if (X[19] != 0) goto loc_142bc;
    goto loc_1433c;
loc_14388:
    X[0] = (uint64_t)(X[21]);
    fn_140e4();
    X[2] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[2] + 3136);
    fn_c6a0();
}

/* Function closefile at 0x143a0 */
void fn_143a0(void) {
    SP += -80;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    X[0] = *(uint64_t*)(X[0]);
    if (X[0] == 0) goto loc_145f0;
    fn_f5c0();
    X[21] = (uint64_t)(X[0]);
loc_143c4:
    X[20] = (uint64_t)(0x41000);
    X[0] = (uint64_t)(X[21]);
    fn_b8e0();
    X[24] = *(uint64_t*)((X[20] + 40));
    X[0] = (uint64_t)(X[20] + 40);
    if (X[24] == 0) goto loc_14624;
    X[23] = *(uint64_t*)((X[0] + 8));
    *(uint64_t*)((SP + 64)) = X[25];
    X[19] = (uint64_t)(0);
    X[22] = (uint64_t)(0);
    X[25] = (uint64_t)(X[23] + 8);
loc_143f0:
    X[1] = *(uint64_t*)((X[25] + X[19]));
    if (X[1] == 0) goto loc_1456c;
    X[0] = *(uint64_t*)((X[21] + 16));
    fn_plt_strcmp();
    if (((uint32_t)X[0]) != 0) goto loc_1456c;
    X[0] = (uint64_t)(X[23] + X[19]);
    X[2] = (uint32_t)(124);
    X[1] = *(uint32_t*)((X[0] + 16));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 286, ((uint32_t)X[1]) - (286));
    if (COND_ne()) SET_FLAGS_SUB32(((uint32_t)X[1]), ((uint32_t)X[2]), ((uint32_t)X[1]) - (((uint32_t)X[2])));
    else { flag_N = (4 >> 3)&1; flag_Z = (4 >> 2)&1; flag_C = (4 >> 1)&1; flag_V = 4&1; }
    if (COND_eq()) goto loc_145b8;
loc_1441c:
    X[0] = *(uint64_t*)(X[0]);
    fn_plt_ferror();
    if (((uint32_t)X[0]) == 0) goto loc_14458;
    X[0] = (uint64_t)(X[20] + 40);
    X[2] = *(uint64_t*)((X[0] + 8));
    X[0] = (uint64_t)(X[2] + X[19]);
    X[1] = *(uint32_t*)((X[0] + 16));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 286, ((uint32_t)X[1]) - (286));
    if (COND_eq()) goto loc_145fc;
    SET_FLAGS_SUB32(((uint32_t)X[1]), 124, ((uint32_t)X[1]) - (124));
    if (COND_eq()) goto loc_14614;
loc_14448:
    X[1] = *(uint64_t*)((X[0] + 8));
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 3160);
    fn_d86c();
loc_14458:
    X[1] = (uint64_t)(X[20] + 40);
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3728));
    X[1] = *(uint64_t*)((X[1] + 8));
    X[0] = *(uint64_t*)(X[0]);
    X[3] = (uint64_t)(X[1] + X[19]);
    X[2] = *(uint64_t*)((X[1] + X[19]));
    SET_FLAGS_SUB64(X[2], X[0], X[2] - (X[0]));
    if (COND_eq()) goto loc_1454c;
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3680));
    X[0] = *(uint64_t*)(X[0]);
    SET_FLAGS_SUB64(X[2], X[0], X[2] - (X[0]));
    if (COND_eq()) goto loc_1454c;
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3600));
    X[0] = *(uint64_t*)(X[0]);
    SET_FLAGS_SUB64(X[2], X[0], X[2] - (X[0]));
    if (COND_eq()) goto loc_1454c;
    X[0] = *(uint32_t*)((X[3] + 16));
    X[1] = (uint32_t)(287);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 124, ((uint32_t)X[0]) - (124));
    if (COND_ne()) SET_FLAGS_SUB32(((uint32_t)X[0]), ((uint32_t)X[1]), ((uint32_t)X[0]) - (((uint32_t)X[1])));
    else { flag_N = (4 >> 3)&1; flag_Z = (4 >> 2)&1; flag_C = (4 >> 1)&1; flag_V = 4&1; }
    X[0] = (uint64_t)(X[2]);
    if (COND_ne()) goto loc_145d0;
    fn_plt_pclose();
    SET_FLAGS_ADD32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) + (1));
    X[0] = (uint32_t)(COND_eq() ? 1 : 0);
    if (((uint32_t)X[0]) == 0) goto loc_14564;
loc_144cc:
    X[1] = (uint64_t)(X[20] + 40);
    X[0] = (uint64_t)(0x18000);
    X[22] = (uint32_t)(1);
    X[0] = (uint64_t)(X[0] + 3216);
    X[1] = *(uint64_t*)((X[1] + 8));
    X[1] = (uint64_t)(X[1] + X[19]);
    X[1] = *(uint64_t*)((X[1] + 8));
    fn_d86c();
loc_144ec:
    X[20] = (uint64_t)(X[20] + 40);
    X[0] = *(uint64_t*)((X[20] + 8));
    X[0] = (uint64_t)(X[0] + X[19]);
    X[0] = *(uint64_t*)((X[0] + 8));
    fn_plt_free();
    X[0] = *(uint64_t*)((X[20] + 8));
    X[0] = (uint64_t)(X[0] + X[19]);
    *(uint64_t*)(X[0]) = 0;
    *(uint64_t*)((X[0]) + 8) = 0;
    X[0] = *(uint8_t*)((X[21] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_145e4;
loc_14518:
    fn_102d0();
    X[19] = (uint64_t)(X[0]);
    D[0] = (double)0;
    if (((uint32_t)X[22]) != 0) goto loc_14590;
    X[25] = *(uint64_t*)((SP + 64));
loc_1452c:
    X[0] = (uint64_t)(X[19]);
    fn_ae40();
    X[0] = (uint64_t)(X[19]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 80;
    return;
loc_1454c:
    X[1] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[1] + 3192);
    X[0] = (uint64_t)(X[0] + 3200);
    fn_plt_freopen();
    if (X[0] == 0) goto loc_144cc;
loc_14564:
    X[22] = (uint32_t)(0);
    goto loc_144ec;
loc_1456c:
    X[22] = (uint64_t)(X[22] + 1);
    X[19] = (uint64_t)(X[19] + 24);
    SET_FLAGS_SUB64(X[22], X[24], X[22] - (X[24]));
    if (COND_ne()) goto loc_143f0;
    X[0] = *(uint8_t*)((X[21] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_14658;
    fn_102d0();
    X[19] = (uint64_t)(X[0]);
loc_14590:
    D[0] = -1.0;
    X[0] = (uint64_t)(X[19]);
    X[25] = *(uint64_t*)((SP + 64));
    fn_ae40();
    X[0] = (uint64_t)(X[19]);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 80;
    return;
loc_145b8:
    X[0] = *(uint64_t*)((X[23] + X[19]));
    fn_plt_fflush();
    X[0] = (uint64_t)(X[20] + 40);
    X[0] = *(uint64_t*)((X[0] + 8));
    X[0] = (uint64_t)(X[0] + X[19]);
    goto loc_1441c;
loc_145d0:
    fn_plt_fclose();
    SET_FLAGS_ADD32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) + (1));
    X[0] = (uint32_t)(COND_eq() ? 1 : 0);
    if (((uint32_t)X[0]) != 0) goto loc_144cc;
    goto loc_14564;
loc_145e4:
    X[0] = (uint64_t)(X[21]);
    fn_f520();
    goto loc_14518;
loc_145f0:
    X[0] = (uint64_t)(0x40000);
    X[21] = *(uint64_t*)((X[0] + 1952));
    goto loc_143c4;
loc_145fc:
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3600));
    X[2] = *(uint64_t*)((X[2] + X[19]));
    X[1] = *(uint64_t*)(X[1]);
    SET_FLAGS_SUB64(X[2], X[1], X[2] - (X[1]));
    if (COND_eq()) goto loc_14448;
loc_14614:
    X[1] = *(uint64_t*)((X[0] + 8));
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 3136);
    fn_c6a0();
loc_14624:
    X[0] = *(uint8_t*)((X[21] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_14640;
    fn_102d0();
    X[19] = (uint64_t)(X[0]);
    D[0] = -1.0;
    goto loc_1452c;
loc_14640:
    X[0] = (uint64_t)(X[21]);
    fn_f520();
    fn_102d0();
    X[19] = (uint64_t)(X[0]);
    D[0] = -1.0;
    goto loc_1452c;
loc_14658:
    X[0] = (uint64_t)(X[21]);
    fn_f520();
    fn_102d0();
    X[19] = (uint64_t)(X[0]);
    goto loc_14590;
}

/* Function closeall at 0x1466c */
void fn_1466c(void) {
    SP += -80;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint64_t)(0x41000);
    X[0] = *(uint64_t*)((X[20] + 40));
    if (X[0] == 0) goto loc_147d8;
    X[19] = (uint64_t)(0);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[21] = (uint64_t)(0);
    X[22] = (uint64_t)(0x3f000);
    X[22] = *(uint64_t*)((X[22] + 3728));
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    X[24] = (uint64_t)(0x3f000);
    X[24] = *(uint64_t*)((X[24] + 3680));
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    X[25] = (uint64_t)(0x18000);
    X[23] = (uint64_t)(0x3f000);
    X[23] = *(uint64_t*)((X[23] + 3600));
    X[25] = (uint64_t)(X[25] + 3248);
    goto loc_1475c;
loc_146bc:
    fn_plt_ferror();
    if (((uint32_t)X[0]) == 0) goto loc_146f4;
    X[0] = (uint64_t)(X[20] + 40);
    X[2] = *(uint64_t*)((X[0] + 8));
    X[0] = (uint64_t)(X[2] + X[19]);
    X[1] = *(uint32_t*)((X[0] + 16));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 286, ((uint32_t)X[1]) - (286));
    if (COND_eq()) goto loc_147e4;
    SET_FLAGS_SUB32(((uint32_t)X[1]), 124, ((uint32_t)X[1]) - (124));
    if (COND_eq()) goto loc_147f4;
loc_146e4:
    X[1] = *(uint64_t*)((X[0] + 8));
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 3160);
    fn_d86c();
loc_146f4:
    X[0] = (uint64_t)(X[20] + 40);
    X[1] = *(uint64_t*)(X[22]);
    X[0] = *(uint64_t*)((X[0] + 8));
    X[2] = (uint64_t)(X[0] + X[19]);
    X[0] = *(uint64_t*)((X[0] + X[19]));
    SET_FLAGS_SUB64(X[0], X[1], X[0] - (X[1]));
    if (COND_eq()) goto loc_14748;
    X[1] = *(uint64_t*)(X[24]);
    SET_FLAGS_SUB64(X[0], X[1], X[0] - (X[1]));
    if (COND_eq()) goto loc_14748;
    X[1] = *(uint64_t*)(X[23]);
    SET_FLAGS_SUB64(X[0], X[1], X[0] - (X[1]));
    if (COND_eq()) goto loc_14748;
    X[1] = *(uint32_t*)((X[2] + 16));
    X[2] = (uint32_t)(287);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 124, ((uint32_t)X[1]) - (124));
    if (COND_ne()) SET_FLAGS_SUB32(((uint32_t)X[1]), ((uint32_t)X[2]), ((uint32_t)X[1]) - (((uint32_t)X[2])));
    else { flag_N = (4 >> 3)&1; flag_Z = (4 >> 2)&1; flag_C = (4 >> 1)&1; flag_V = 4&1; }
    if (COND_ne()) goto loc_14794;
    fn_plt_pclose();
    SET_FLAGS_ADD32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) + (1));
    if (COND_eq()) goto loc_147a0;
loc_14748:
    X[0] = *(uint64_t*)((X[20] + 40));
    X[21] = (uint64_t)(X[21] + 1);
    X[19] = (uint64_t)(X[19] + 24);
    SET_FLAGS_SUB64(X[0], X[21], X[0] - (X[21]));
    if (COND_ls()) goto loc_147cc;
loc_1475c:
    X[26] = (uint64_t)(X[20] + 40);
    X[0] = *(uint64_t*)((X[26] + 8));
    X[1] = (uint64_t)(X[0] + X[19]);
    X[0] = *(uint64_t*)((X[0] + X[19]));
    if (X[0] == 0) goto loc_14748;
    X[1] = *(uint32_t*)((X[1] + 16));
    X[2] = (uint32_t)(124);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 286, ((uint32_t)X[1]) - (286));
    if (COND_ne()) SET_FLAGS_SUB32(((uint32_t)X[1]), ((uint32_t)X[2]), ((uint32_t)X[1]) - (((uint32_t)X[2])));
    else { flag_N = (4 >> 3)&1; flag_Z = (4 >> 2)&1; flag_C = (4 >> 1)&1; flag_V = 4&1; }
    if (COND_ne()) goto loc_146bc;
    fn_plt_fflush();
    X[0] = *(uint64_t*)((X[26] + 8));
    X[0] = *(uint64_t*)((X[0] + X[19]));
    goto loc_146bc;
loc_14794:
    fn_plt_fclose();
    SET_FLAGS_ADD32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) + (1));
    if (COND_ne()) goto loc_14748;
loc_147a0:
    X[1] = (uint64_t)(X[20] + 40);
    X[0] = (uint64_t)(X[25]);
    X[21] = (uint64_t)(X[21] + 1);
    X[1] = *(uint64_t*)((X[1] + 8));
    X[1] = (uint64_t)(X[1] + X[19]);
    X[19] = (uint64_t)(X[19] + 24);
    X[1] = *(uint64_t*)((X[1] + 8));
    fn_d86c();
    X[0] = *(uint64_t*)((X[20] + 40));
    SET_FLAGS_SUB64(X[0], X[21], X[0] - (X[21]));
    if (COND_hi()) goto loc_1475c;
loc_147cc:
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
loc_147d8:
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 80;
    return;
loc_147e4:
    X[2] = *(uint64_t*)((X[2] + X[19]));
    X[1] = *(uint64_t*)(X[23]);
    SET_FLAGS_SUB64(X[2], X[1], X[2] - (X[1]));
    if (COND_eq()) goto loc_146e4;
loc_147f4:
    X[1] = *(uint64_t*)((X[0] + 8));
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 3136);
    fn_c6a0();
}

/* Function run at 0x14804 */
void fn_14804(void) {
    SP += -48;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[2] = (uint64_t)(0x41000);
    X[1] = (uint64_t)(24);
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint64_t)(X[2] + 40);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[22] = (uint64_t)(16);
    X[21] = (uint64_t)(X[0]);
    *(uint64_t*)((X[2] + 40)) = X[22];
    X[0] = (uint64_t)(X[22]);
    fn_plt_calloc();
    *(uint64_t*)((X[20] + 8)) = X[0];
    if (X[0] == 0) goto loc_148e4;
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3728));
    X[19] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 3336);
    X[1] = *(uint64_t*)(X[1]);
    *(uint64_t*)(X[19]) = X[1];
    fn_b900();
    *(uint64_t*)((X[19] + 8)) = X[0];
    X[2] = (uint64_t)(0x3f000);
    X[2] = *(uint64_t*)((X[2] + 3680));
    X[0] = (uint32_t)(288);
    X[1] = *(uint64_t*)((X[20] + 8));
    X[2] = *(uint64_t*)(X[2]);
    X[19] = (uint64_t)(X[1]);
    *(uint32_t*)((X[1] + 16)) = (uint32_t)X[0];
    X[0] = (uint64_t)(0x18000);
    *(uint64_t*)((X[1] + 24)) = X[2];
    X[0] = (uint64_t)(X[0] + 3352);
    fn_b900();
    *(uint64_t*)((X[19] + 32)) = X[0];
    X[2] = (uint64_t)(0x3f000);
    X[2] = *(uint64_t*)((X[2] + 3600));
    X[19] = (uint32_t)(286);
    X[1] = *(uint64_t*)((X[20] + 8));
    X[0] = (uint64_t)(0x18000);
    X[2] = *(uint64_t*)(X[2]);
    X[22] = (uint64_t)(X[1]);
    *(uint32_t*)((X[1] + 40)) = (uint32_t)X[19];
    X[0] = (uint64_t)(X[0] + 3368);
    *(uint64_t*)((X[1] + 48)) = X[2];
    fn_b900();
    *(uint64_t*)((X[22] + 56)) = X[0];
    X[1] = *(uint64_t*)((X[20] + 8));
    *(uint32_t*)((X[1] + 64)) = (uint32_t)X[19];
    if (X[21] == 0) goto loc_148d4;
    X[0] = (uint64_t)(X[21]);
    fn_f5c0();
loc_148d4:
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    fn_1466c(); return;
loc_148e4:
    X[0] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[22]);
    X[0] = (uint64_t)(X[0] + 3288);
    fn_c6a0();
    /* nop */
    /* nop */
    /* nop */
}

/* Function backsub at 0x14900 */
void fn_14900(void) {
    SP += -48;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[2] = (uint64_t)(0x40000);
    X[2] = (uint64_t)(X[2] + 1496);
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint64_t)(X[0]);
    X[19] = (uint64_t)(X[1]);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[0] = *(uint8_t*)((X[2] + 1));
    X[21] = *(uint64_t*)(X[1]);
    X[22] = *(uint64_t*)(X[20]);
    if (((((uint32_t)X[0]) >> 0) & 1) != 0) goto loc_149c0;
loc_14930:
    X[0] = *(uint8_t*)((X[21] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 92, ((uint32_t)X[0]) - (92));
    if (COND_eq()) goto loc_1498c;
    X[2] = (uint64_t)(X[22] + 1);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 38, ((uint32_t)X[0]) - (38));
    if (COND_eq()) goto loc_1496c;
    X[1] = (uint64_t)(X[21]);
    X[0] = *(uint8_t*)(X[1]);
    X[1] += 1;
    *(uint8_t*)(X[22]) = (uint8_t)X[0];
loc_14954:
    *(uint64_t*)(X[20]) = X[2];
    *(uint64_t*)(X[19]) = X[1];
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_1496c:
    *(uint8_t*)(X[22]) = (uint8_t)X[0];
    X[1] = (uint64_t)(X[21] + 2);
    *(uint64_t*)(X[20]) = X[2];
    *(uint64_t*)(X[19]) = X[1];
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_1498c:
    X[1] = *(uint8_t*)((X[21] + 2));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 92, ((uint32_t)X[1]) - (92));
    if (COND_eq()) goto loc_14a08;
    SET_FLAGS_SUB32(((uint32_t)X[1]), 38, ((uint32_t)X[1]) - (38));
    if (COND_eq()) goto loc_149e4;
loc_149a0:
    X[0] = (uint64_t)(0x41000);
    X[1] = (uint64_t)(X[21] + 2);
    X[2] = (uint64_t)(X[22]);
    X[0] = *(uint8_t*)((X[0] + 414));
    if (((((uint32_t)X[0]) >> 0) & 1) == 0) goto loc_14a28;
    X[0] = (uint32_t)(92);
    *(uint8_t*)(X[2]) = (uint8_t)X[0];
    X[2] += 1;
    goto loc_14954;
loc_149c0:
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 3384);
    *(uint8_t*)((X[2] + 1)) = 0;
    fn_plt_getenv();
    X[1] = (uint64_t)(0x41000);
    SET_FLAGS_SUB64(X[0], 0, X[0] - (0));
    X[0] = (uint32_t)(COND_ne() ? 1 : 0);
    *(uint8_t*)((X[1] + 414)) = (uint8_t)X[0];
    goto loc_14930;
loc_149e4:
    X[2] = (uint64_t)(X[22]);
    X[1] = (uint64_t)(X[21] + 2);
    *(uint8_t*)(X[2]) = (uint8_t)X[0];
    X[2] += 1;
    *(uint64_t*)(X[20]) = X[2];
    *(uint64_t*)(X[19]) = X[1];
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_14a08:
    X[0] = *(uint8_t*)((X[21] + 3));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 38, ((uint32_t)X[0]) - (38));
    if (COND_ne()) goto loc_149a0;
    X[2] = (uint64_t)(X[22]);
    X[0] = (uint32_t)(9820);
    X[1] = (uint64_t)(X[21] + 4);
    *(uint16_t*)(X[2]) = (uint16_t)X[0];
    X[2] += 2;
    goto loc_14954;
loc_14a28:
    X[0] = *(uint8_t*)(X[21]);
    *(uint8_t*)(X[2]) = (uint8_t)X[0];
    X[2] += 2;
    X[0] = *(uint8_t*)((X[21] + 1));
    *(uint8_t*)((X[22] + 1)) = (uint8_t)X[0];
    goto loc_14954;
    /* nop */
}

/* Function dosub at 0x14a40 */
void fn_14a40(void) {
    SP += -208;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[22] = (uint32_t)(((uint32_t)X[1]));
    X[21] = (uint64_t)(0x3f000);
    X[21] = *(uint64_t*)((X[21] + 3696));
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint64_t)(X[0]);
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    *(uint64_t*)((SP + 80)) = X[27];
    *(uint64_t*)(((SP + 80)) + 8) = X[28];
    X[0] = *(uint32_t*)(X[21]);
    *(uint32_t*)((SP + 180)) = (uint32_t)X[0];
    *(uint64_t*)((SP + 184)) = 0;
    *(uint64_t*)(((SP + 184)) + 8) = 0;
    X[0] = *(uint64_t*)(X[19]);
    X[1] = *(uint64_t*)((X[19]) + 8);
    *(uint64_t*)((SP + 104)) = X[1];
    if (X[0] == 0) goto loc_14ab4;
    if (X[1] == 0) goto loc_15054;
    X[0] = *(uint64_t*)((SP + 104));
    fn_f5c0();
    X[20] = (uint64_t)(X[0]);
loc_14a94:
    X[0] = (uint64_t)(X[20]);
    fn_b8e0();
    X[1] = (uint32_t)(1);
    fn_8eb0();
    X[1] = *(uint8_t*)((X[20] + 1));
    *(uint64_t*)((SP + 104)) = X[0];
    SET_FLAGS_SUB32(((uint32_t)X[1]), 4, ((uint32_t)X[1]) - (4));
    if (COND_eq()) goto loc_15048;
loc_14ab4:
    X[0] = *(uint64_t*)((X[19] + 16));
    if (X[0] == 0) goto loc_1503c;
    fn_f5c0();
    X[20] = (uint64_t)(X[0]);
loc_14ac4:
    X[0] = (uint64_t)(X[20]);
    fn_b8e0();
    fn_b900();
    *(uint64_t*)((SP + 144)) = X[0];
    X[1] = *(uint8_t*)((X[20] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 4, ((uint32_t)X[1]) - (4));
    if (COND_eq()) goto loc_15030;
loc_14ae0:
    SET_FLAGS_SUB32(((uint32_t)X[22]), 301, ((uint32_t)X[22]) - (301));
    if (COND_eq()) goto loc_14fd0;
    SET_FLAGS_SUB32(((uint32_t)X[22]), 302, ((uint32_t)X[22]) - (302));
    if (COND_ne()) goto loc_150b8;
    X[0] = *(uint64_t*)((X[19] + 24));
    if (X[0] == 0) goto loc_15060;
    fn_f5c0();
    *(uint64_t*)((SP + 112)) = 0ULL;
    X[1] = (uint32_t)(1);
    *(uint64_t*)((SP + 160)) = X[0];
    *(uint32_t*)((SP + 168)) = (uint32_t)X[1];
loc_14b0c:
    X[0] = *(uint64_t*)((SP + 160));
    X[26] = (uint64_t)(0);
    X[28] = (uint64_t)(0x3f000);
    X[28] = *(uint64_t*)((X[28] + 3800));
    X[25] = (uint64_t)(0);
    X[19] = (uint64_t)(0x3f000);
    X[19] = *(uint64_t*)((X[19] + 3840));
    fn_b8e0();
    X[24] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 3456);
    *(uint64_t*)((SP + 120)) = 0ULL;
    *(uint64_t*)((SP + 152)) = X[0];
loc_14b40:
    X[0] = *(uint64_t*)((SP + 104));
    X[1] = (uint64_t)(X[24]);
    fn_9170();
    if (((uint32_t)X[0]) == 0) goto loc_14c68;
    if (X[26] == 0) goto loc_14f4c;
loc_14b54:
    X[0] = *(uint64_t*)(X[28]);
    X[1] = *(uint64_t*)((SP + 120));
    SET_FLAGS_SUB64(X[0], X[1], X[0] - (X[1]));
    if (COND_eq()) goto loc_14dc0;
    X[1] = *(uint32_t*)((SP + 168));
    X[25] = (uint64_t)(X[25] + 1);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 0, ((uint32_t)X[1]) - (0));
    X[1] = *(uint64_t*)((SP + 112));
    if (COND_eq()) SET_FLAGS_SUB64(X[1], X[25], X[1] - (X[25]));
    else { flag_N = (4 >> 3)&1; flag_Z = (4 >> 2)&1; flag_C = (4 >> 1)&1; flag_V = 4&1; }
    if (COND_ne()) goto loc_14e3c;
    X[1] = *(uint32_t*)(X[19]);
    if (((uint32_t)X[1]) != 0) goto loc_14e0c;
    SET_FLAGS_SUB64(X[0], X[24], X[0] - (X[24]));
    if (COND_hi()) goto loc_14fac;
    X[2] = *(uint64_t*)((SP + 144));
    *(uint64_t*)((SP + 200)) = X[2];
    X[1] = *(uint8_t*)(X[2]);
    if (((uint32_t)X[1]) == 0) goto loc_14dd8;
    X[20] = (uint64_t)(SP + 192);
    X[22] = (uint64_t)(SP + 180);
    X[23] = (uint64_t)(SP + 184);
    X[0] = (uint32_t)(1);
    *(uint32_t*)((SP + 132)) = (uint32_t)X[0];
loc_14bb0:
    X[0] = (uint64_t)(0x18000);
    X[24] = (uint64_t)(X[0] + 3456);
    X[27] = *(uint64_t*)((SP + 144));
    X[0] = (uint64_t)(SP + 200);
    *(uint64_t*)((SP + 136)) = X[0];
    goto loc_14bf4;
loc_14bc8:
    X[7] = *(uint64_t*)((SP + 192));
    X[27] = (uint64_t)(X[27] + 1);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 38, ((uint32_t)X[0]) - (38));
    if (COND_eq()) goto loc_14ec8;
    X[1] = (uint64_t)(X[7] + 1);
    *(uint64_t*)((SP + 192)) = X[1];
    *(uint64_t*)(((SP + 192)) + 8) = X[27];
    *(uint8_t*)(X[7]) = (uint8_t)X[0];
loc_14be4:
    X[0] = *(uint8_t*)(X[27]);
    X[1] = *(uint64_t*)((SP + 184));
    X[26] = (uint64_t)(X[1]);
    if (((uint32_t)X[0]) == 0) goto loc_14c44;
loc_14bf4:
    X[7] = *(uint64_t*)((SP + 192));
    X[5] = (uint64_t)(X[24]);
    X[3] = *(uint32_t*)(X[21]);
    X[4] = (uint64_t)(X[20]);
    X[7] = (uint64_t)(X[7] + 5);
    X[1] = (uint64_t)(X[22]);
    X[0] = (uint64_t)(X[23]);
    X[2] = (uint32_t)(((uint32_t)X[7]) - ((uint32_t)X[26]));
    fn_ee30();
    X[0] = *(uint8_t*)(X[27]);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 92, ((uint32_t)X[0]) - (92));
    if (COND_ne()) goto loc_14bc8;
    X[1] = *(uint64_t*)((SP + 136));
    X[0] = (uint64_t)(X[20]);
    fn_14900();
    X[27] = *(uint64_t*)((SP + 200));
    X[1] = *(uint64_t*)((SP + 184));
    X[0] = *(uint8_t*)(X[27]);
    X[26] = (uint64_t)(X[1]);
    if (((uint32_t)X[0]) != 0) goto loc_14bf4;
loc_14c44:
    X[26] = (uint64_t)(X[1]);
    X[1] = *(uint32_t*)((SP + 132));
    X[0] = *(uint64_t*)(X[28]);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 2, ((uint32_t)X[1]) - (2));
    if (COND_eq()) goto loc_14f78;
loc_14c58:
    X[1] = *(uint8_t*)(X[0]);
    if (((uint32_t)X[1]) != 0) goto loc_14d28;
loc_14c60:
    X[24] = (int64_t)*(int32_t*)(X[19]);
    X[24] = (uint64_t)(X[0] + X[24]);
loc_14c68:
    X[0] = *(uint64_t*)((SP + 144));
    fn_plt_free();
    if (X[26] == 0) goto loc_14ce8;
loc_14c74:
    X[0] = *(uint64_t*)((SP + 104));
    X[1] = *(uint32_t*)((SP + 172));
    *(uint32_t*)((X[0] + 44)) = (uint32_t)X[1];
    X[0] = (uint64_t)(X[24]);
    fn_plt_strlen();
    X[0] = (uint64_t)(X[0] + 1);
    X[3] = *(uint64_t*)((SP + 192));
    X[4] = (uint64_t)(SP + 192);
    X[1] = (uint64_t)(SP + 180);
    X[5] = (uint64_t)(0x18000);
    X[3] = (uint64_t)(X[3] + X[0]);
    X[5] = (uint64_t)(X[5] + 3456);
    X[2] = (uint32_t)(((uint32_t)X[3]) - ((uint32_t)X[26]));
    X[0] = (uint64_t)(SP + 184);
    X[3] = (uint32_t)(0);
    fn_ee30();
    X[2] = *(uint64_t*)((SP + 192));
    X[0] = (uint64_t)(0);
    /* nop */
loc_14cc0:
    X[1] = *(uint8_t*)((X[24] + X[0]));
    *(uint8_t*)((X[2] + X[0])) = (uint8_t)X[1];
    X[0] = (uint64_t)(X[0] + 1);
    if (((uint32_t)X[1]) != 0) goto loc_14cc0;
    X[19] = *(uint64_t*)((SP + 184));
    X[0] = *(uint64_t*)((SP + 160));
    X[1] = (uint64_t)(X[19]);
    fn_b5e8();
    X[0] = (uint64_t)(X[19]);
    fn_plt_free();
loc_14ce8:
    X[0] = *(uint64_t*)((SP + 160));
    X[0] = *(uint8_t*)((X[0] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 4, ((uint32_t)X[0]) - (4));
    if (COND_eq()) goto loc_15024;
loc_14cf8:
    fn_102d0();
    D[31] = (double)X[25];
    X[2] = (uint32_t)(1);
    *(uint32_t*)((X[0] + 32)) = (uint32_t)X[2];
    memcpy((void*)((X[0] + 24)), &D[31], 8);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    X[27] = *(uint64_t*)((SP + 80));
    X[28] = *(uint64_t*)(((SP + 80)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 208;
    return;
loc_14d28:
    X[6] = *(uint32_t*)(X[19]);
    if (((uint32_t)X[6]) == 0) goto loc_14de0;
loc_14d30:
    X[5] = *(uint64_t*)((SP + 152));
    X[4] = (uint64_t)(SP + 192);
    X[0] = *(uint64_t*)((SP + 192));
    X[1] = (uint64_t)(SP + 180);
    X[3] = *(uint32_t*)(X[21]);
    X[2] = (uint64_t)(X[0] - X[26]);
    X[0] = (uint64_t)(SP + 184);
    X[2] = (uint32_t)(((uint32_t)X[6]) + ((uint32_t)X[2]));
    fn_ee30();
    X[24] = (int64_t)*(int32_t*)(X[19]);
    X[0] = *(uint64_t*)(X[28]);
    X[26] = *(uint64_t*)((SP + 184));
    X[24] = (uint64_t)(X[0] + X[24]);
    SET_FLAGS_SUB64(X[0], X[24], X[0] - (X[24]));
    if (COND_cs()) goto loc_14fb8;
    X[1] = *(uint64_t*)((SP + 192));
    X[1] = (uint64_t)(X[1] + 1);
    /* nop */
    /* nop */
    /* nop */
loc_14d80:
    X[3] = *(uint8_t*)(X[0]);
    X[0] += 1;
    X[4] = (uint64_t)(X[1]);
    *(uint8_t*)((X[1] + -1)) = (uint8_t)X[3];
    X[1] = (uint64_t)(X[1] + 1);
    X[3] = *(uint64_t*)(X[28]);
    X[24] = (int64_t)*(int32_t*)(X[19]);
    X[24] = (uint64_t)(X[3] + X[24]);
    SET_FLAGS_SUB64(X[24], X[0], X[24] - (X[0]));
    if (COND_hi()) goto loc_14d80;
    X[0] = *(uint64_t*)((SP + 112));
    *(uint64_t*)((SP + 192)) = X[4];
    SET_FLAGS_SUB64(X[0], X[25], X[0] - (X[25]));
    if (COND_eq()) goto loc_14c68;
    X[0] = *(uint8_t*)(X[3]);
    if (((uint32_t)X[0]) != 0) goto loc_14b40;
    goto loc_14c68;
loc_14dc0:
    X[1] = *(uint32_t*)(X[19]);
    *(uint32_t*)((SP + 132)) = (uint32_t)X[1];
    if (((uint32_t)X[1]) != 0) goto loc_14df4;
    X[1] = *(uint64_t*)((SP + 120));
    SET_FLAGS_SUB64(X[1], X[24], X[1] - (X[24]));
    if (COND_hi()) goto loc_14e48;
loc_14dd8:
    X[1] = *(uint8_t*)(X[0]);
    if (((uint32_t)X[1]) == 0) goto loc_14c60;
loc_14de0:
    fn_f044();
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    X[6] = (uint32_t)(COND_gt() ? ((uint32_t)X[0]) : (0U + 1));
    *(uint32_t*)(X[19]) = (uint32_t)X[6];
    goto loc_14d30;
loc_14df4:
    X[1] = *(uint32_t*)((SP + 168));
    X[25] = (uint64_t)(X[25] + 1);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 0, ((uint32_t)X[1]) - (0));
    X[1] = *(uint64_t*)((SP + 112));
    if (COND_eq()) SET_FLAGS_SUB64(X[1], X[25], X[1] - (X[25]));
    else { flag_N = (4 >> 3)&1; flag_Z = (4 >> 2)&1; flag_C = (4 >> 1)&1; flag_V = 4&1; }
    if (COND_ne()) goto loc_14e3c;
loc_14e0c:
    SET_FLAGS_SUB64(X[0], X[24], X[0] - (X[24]));
    if (COND_hi()) goto loc_14fa0;
    X[2] = *(uint64_t*)((SP + 144));
    *(uint64_t*)((SP + 200)) = X[2];
    X[1] = *(uint8_t*)(X[2]);
    if (((uint32_t)X[1]) == 0) goto loc_14ff0;
    X[0] = (uint32_t)(2);
    X[20] = (uint64_t)(SP + 192);
    X[22] = (uint64_t)(SP + 180);
    X[23] = (uint64_t)(SP + 184);
    *(uint32_t*)((SP + 132)) = (uint32_t)X[0];
    goto loc_14bb0;
loc_14e3c:
    SET_FLAGS_SUB64(X[0], X[24], X[0] - (X[24]));
    if (COND_ls()) goto loc_14c58;
    *(uint64_t*)((SP + 132)) = 0ULL;
loc_14e48:
    X[5] = *(uint64_t*)((SP + 152));
    X[0] = (uint64_t)(X[0] - X[24]);
    X[1] = *(uint64_t*)((SP + 192));
    X[20] = (uint64_t)(SP + 192);
    X[3] = *(uint32_t*)(X[21]);
    X[22] = (uint64_t)(SP + 180);
    X[2] = (uint64_t)(X[1] - X[26]);
    X[23] = (uint64_t)(SP + 184);
    X[2] = (uint32_t)(((uint32_t)X[2]) + ((uint32_t)X[0]));
    X[4] = (uint64_t)(X[20]);
    X[1] = (uint64_t)(X[22]);
    X[0] = (uint64_t)(X[23]);
    fn_ee30();
    X[0] = *(uint64_t*)(X[28]);
    SET_FLAGS_SUB64(X[0], X[24], X[0] - (X[24]));
    if (COND_ls()) goto loc_14eb0;
    X[0] = *(uint64_t*)((SP + 192));
    X[0] = (uint64_t)(X[0] + 1);
loc_14e90:
    X[1] = *(uint8_t*)(X[24]);
    X[24] += 1;
    X[2] = (uint64_t)(X[0]);
    *(uint8_t*)((X[0] + -1)) = (uint8_t)X[1];
    X[0] = (uint64_t)(X[0] + 1);
    X[1] = *(uint64_t*)(X[28]);
    SET_FLAGS_SUB64(X[1], X[24], X[1] - (X[24]));
    if (COND_hi()) goto loc_14e90;
    *(uint64_t*)((SP + 192)) = X[2];
loc_14eb0:
    X[0] = *(uint32_t*)((SP + 132));
    X[26] = *(uint64_t*)((SP + 184));
    X[1] = (uint64_t)(X[26]);
    if (((uint32_t)X[0]) != 0) goto loc_15098;
    X[0] = *(uint64_t*)(X[28]);
    goto loc_14c58;
loc_14ec8:
    X[2] = *(uint32_t*)(X[19]);
    X[5] = (uint64_t)(X[24]);
    X[9] = *(uint64_t*)((SP + 184));
    X[2] = (uint32_t)(((uint32_t)X[2]) + 1);
    X[3] = *(uint32_t*)(X[21]);
    X[4] = (uint64_t)(X[20]);
    X[2] = (uint64_t)(X[7] + ((int64_t)(int32_t)((uint32_t)X[2])));
    X[1] = (uint64_t)(X[22]);
    X[2] = (uint32_t)(((uint32_t)X[2]) - ((uint32_t)X[9]));
    X[0] = (uint64_t)(X[23]);
    *(uint64_t*)((SP + 200)) = X[27];
    fn_ee30();
    X[2] = *(uint64_t*)(X[28]);
    X[0] = (int64_t)*(int32_t*)(X[19]);
    X[0] = (uint64_t)(X[2] + X[0]);
    SET_FLAGS_SUB64(X[2], X[0], X[2] - (X[0]));
    if (COND_cs()) goto loc_14be4;
    X[0] = *(uint64_t*)((SP + 192));
    X[0] = (uint64_t)(X[0] + 1);
    /* nop */
    /* nop */
    /* nop */
loc_14f20:
    X[1] = *(uint8_t*)(X[2]);
    X[2] += 1;
    X[4] = (uint64_t)(X[0]);
    *(uint8_t*)((X[0] + -1)) = (uint8_t)X[1];
    X[0] = (uint64_t)(X[0] + 1);
    X[1] = *(uint64_t*)(X[28]);
    X[3] = (int64_t)*(int32_t*)(X[19]);
    X[1] = (uint64_t)(X[1] + X[3]);
    SET_FLAGS_SUB64(X[2], X[1], X[2] - (X[1]));
    if (COND_cc()) goto loc_14f20;
    *(uint64_t*)((SP + 192)) = X[4];
    goto loc_14be4;
loc_14f4c:
    X[0] = (int64_t)*(int32_t*)((SP + 180));
    fn_plt_malloc();
    *(uint64_t*)((SP + 184)) = X[0];
    *(uint64_t*)(((SP + 184)) + 8) = X[0];
    X[26] = (uint64_t)(X[0]);
    if (X[0] == 0) goto loc_150ac;
    X[0] = *(uint64_t*)((SP + 104));
    X[1] = *(uint32_t*)((X[0] + 44));
    *(uint32_t*)((SP + 172)) = (uint32_t)X[1];
    X[1] = (uint32_t)(2);
    *(uint32_t*)((X[0] + 44)) = (uint32_t)X[1];
    goto loc_14b54;
loc_14f78:
    X[1] = *(uint64_t*)((SP + 112));
    X[27] = (int64_t)*(int32_t*)(X[19]);
    X[24] = (uint64_t)(X[0] + X[27]);
    *(uint64_t*)((SP + 120)) = X[24];
    SET_FLAGS_SUB64(X[1], X[25], X[1] - (X[25]));
    if (COND_eq()) goto loc_14f98;
    X[0] = *(uint8_t*)(X[0]);
    if (((uint32_t)X[0]) != 0) goto loc_14b40;
loc_14f98:
    X[24] = *(uint64_t*)((SP + 120));
    goto loc_14c68;
loc_14fa0:
    X[1] = (uint32_t)(2);
    *(uint32_t*)((SP + 132)) = (uint32_t)X[1];
    goto loc_14e48;
loc_14fac:
    X[1] = (uint32_t)(1);
    *(uint32_t*)((SP + 132)) = (uint32_t)X[1];
    goto loc_14e48;
loc_14fb8:
    X[1] = *(uint64_t*)((SP + 112));
    SET_FLAGS_SUB64(X[1], X[25], X[1] - (X[25]));
    if (COND_eq()) goto loc_14c68;
    X[0] = *(uint8_t*)(X[0]);
    if (((uint32_t)X[0]) != 0) goto loc_14b40;
    goto loc_14c68;
loc_14fd0:
    X[0] = *(uint64_t*)((X[19] + 24));
    if (X[0] == 0) goto loc_1507c;
    fn_f5c0();
    *(uint64_t*)((SP + 160)) = X[0];
    X[0] = (uint64_t)(1);
    *(uint64_t*)((SP + 112)) = X[0];
    *(uint64_t*)((SP + 168)) = 0ULL;
    goto loc_14b0c;
loc_14ff0:
    X[1] = *(uint64_t*)((SP + 112));
    X[24] = (int64_t)*(int32_t*)(X[19]);
    X[24] = (uint64_t)(X[0] + X[24]);
    SET_FLAGS_SUB64(X[1], X[25], X[1] - (X[25]));
    if (COND_eq()) goto loc_150c8;
    X[0] = *(uint8_t*)(X[0]);
    if (((uint32_t)X[0]) == 0) goto loc_150c8;
    X[0] = *(uint64_t*)((SP + 104));
    X[1] = (uint64_t)(X[24]);
    fn_9170();
    if (((uint32_t)X[0]) == 0) goto loc_14c68;
    *(uint64_t*)((SP + 120)) = X[24];
    goto loc_14b54;
loc_15024:
    X[0] = *(uint64_t*)((SP + 160));
    fn_f520();
    goto loc_14cf8;
loc_15030:
    X[0] = (uint64_t)(X[20]);
    fn_f520();
    goto loc_14ae0;
loc_1503c:
    X[0] = (uint64_t)(0x40000);
    X[20] = *(uint64_t*)((X[0] + 1952));
    goto loc_14ac4;
loc_15048:
    X[0] = (uint64_t)(X[20]);
    fn_f520();
    goto loc_14ab4;
loc_15054:
    X[0] = (uint64_t)(0x40000);
    X[20] = *(uint64_t*)((X[0] + 1952));
    goto loc_14a94;
loc_15060:
    X[0] = (uint64_t)(0x40000);
    X[1] = (uint32_t)(1);
    *(uint64_t*)((SP + 112)) = 0ULL;
    X[0] = *(uint64_t*)((X[0] + 1952));
    *(uint64_t*)((SP + 160)) = X[0];
    *(uint32_t*)((SP + 168)) = (uint32_t)X[1];
    goto loc_14b0c;
loc_1507c:
    X[0] = (uint64_t)(0x40000);
    X[1] = (uint64_t)(1);
    *(uint64_t*)((SP + 112)) = X[1];
    X[0] = *(uint64_t*)((X[0] + 1952));
    *(uint64_t*)((SP + 160)) = X[0];
    *(uint64_t*)((SP + 168)) = 0ULL;
    goto loc_14b0c;
loc_15098:
    X[2] = *(uint64_t*)((SP + 144));
    *(uint64_t*)((SP + 200)) = X[2];
    X[0] = *(uint8_t*)(X[2]);
    if (((uint32_t)X[0]) != 0) goto loc_14bb0;
    goto loc_14c44;
loc_150ac:
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 3432);
    fn_c6a0();
loc_150b8:
    X[0] = (uint64_t)(0x18000);
    X[1] = (uint32_t)(((uint32_t)X[22]));
    X[0] = (uint64_t)(X[0] + 3400);
    fn_c6a0();
loc_150c8:
    X[0] = *(uint64_t*)((SP + 144));
    fn_plt_free();
    goto loc_14c74;
    /* nop */
    /* nop */
    /* nop */
}

/* Function startreg at 0x150e0 */
void fn_150e0(void) {
    X[0] = (uint64_t)(0x41000);
    X[1] = (uint32_t)(1);
    *(uint8_t*)((X[0] + 432)) = (uint8_t)X[1];
    return;
}

/* Function input at 0x150f0 */
void fn_150f0(void) {
    SP += -48;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[19] = (uint64_t)(0x40000);
    X[20] = (uint64_t)(0x41000);
    X[0] = *(uint64_t*)((X[19] + 2032));
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[21] = (uint64_t)(X[20] + 432);
    X[1] = (uint64_t)(X[21] + 320);
    SET_FLAGS_SUB64(X[0], X[1], X[0] - (X[1]));
    if (COND_ls()) goto loc_15170;
    X[1] = (uint64_t)(X[0] - 1);
    *(uint64_t*)((X[19] + 2032)) = X[1];
    X[2] = *(uint8_t*)((X[0] + -1));
    X[0] = (uint32_t)(((uint32_t)X[2]));
loc_1512c:
    X[3] = (uint64_t)(X[19] + 2032);
    X[20] = (uint64_t)(X[20] + 432);
    X[4] = (uint64_t)(X[20] + 316);
    X[20] = (uint64_t)(X[20] + 16);
    X[1] = *(uint64_t*)((X[3] + 8));
    SET_FLAGS_SUB64(X[1], X[4], X[1] - (X[4]));
    if (COND_cs()) goto loc_151c4;
loc_15148:
    *(uint8_t*)(X[1]) = (uint8_t)X[2];
    if (((uint32_t)X[0]) == 0) goto loc_151b0;
loc_15150:
    X[19] = (uint64_t)(X[19] + 2032);
    X[1] = *(uint64_t*)((X[19] + 8));
    X[1] = (uint64_t)(X[1] + 1);
    *(uint64_t*)((X[19] + 8)) = X[1];
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_15170:
    X[2] = (uint64_t)(0x3f000);
    X[2] = *(uint64_t*)((X[2] + 3928));
    X[22] = (uint64_t)(X[19] + 2032);
    X[1] = *(uint64_t*)(X[2]);
    if (X[1] == 0) goto loc_15208;
    X[0] = *(uint8_t*)(X[1]);
    X[3] = *(uint64_t*)((X[22] + 8));
    if (((uint32_t)X[0]) != 0) goto loc_151d0;
    X[21] = (uint64_t)(X[21] + 316);
    SET_FLAGS_SUB64(X[3], X[21], X[3] - (X[21]));
    if (COND_cc()) goto loc_151fc;
loc_1519c:
    X[20] = (uint64_t)(X[20] + 432);
    X[19] = (uint64_t)(X[19] + 2032);
    X[0] = (uint64_t)(X[20] + 16);
    *(uint64_t*)((X[19] + 8)) = X[0];
    *(uint8_t*)((X[20] + 16)) = 0;
loc_151b0:
    X[0] = (uint32_t)(0);
loc_151b4:
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 48;
    return;
loc_151c4:
    X[1] = (uint64_t)(X[20]);
    *(uint64_t*)((X[3] + 8)) = X[20];
    goto loc_15148;
loc_151d0:
    X[1] = (uint64_t)(X[1] + 1);
    X[4] = (uint64_t)(X[21] + 316);
    *(uint64_t*)(X[2]) = X[1];
    X[2] = (uint64_t)(X[21] + 16);
    SET_FLAGS_SUB64(X[3], X[4], X[3] - (X[4]));
    if (COND_cc()) goto loc_151f4;
    *(uint64_t*)((X[22] + 8)) = X[2];
    *(uint8_t*)((X[21] + 16)) = (uint8_t)X[0];
    goto loc_15150;
loc_151f4:
    *(uint8_t*)(X[3]) = (uint8_t)X[0];
    goto loc_15150;
loc_151fc:
    X[0] = (uint32_t)(0);
    *(uint8_t*)(X[3]) = 0;
    goto loc_151b4;
loc_15208:
    fn_9760();
    X[1] = *(uint64_t*)((X[22] + 8));
    SET_FLAGS_ADD32(((uint32_t)X[0]), 1, ((uint32_t)X[0]) + (1));
    if (COND_ne()) goto loc_15230;
    X[21] = (uint64_t)(X[21] + 316);
    SET_FLAGS_SUB64(X[1], X[21], X[1] - (X[21]));
    if (COND_cs()) goto loc_1519c;
    X[0] = (uint32_t)(0);
    *(uint8_t*)(X[1]) = 0;
    goto loc_151b4;
loc_15230:
    X[2] = (uint32_t)(((uint32_t)X[0]) & 255);
    goto loc_1512c;
    /* nop */
    /* nop */
}

/* Function unput at 0x15240 */
void fn_15240(void) {
    SET_FLAGS_SUB32(((uint32_t)X[0]), 10, ((uint32_t)X[0]) - (10));
    if (COND_ne()) goto loc_15258;
    X[2] = (uint64_t)(0x40000);
    X[1] = *(uint32_t*)((X[2] + 2016));
    X[1] = (uint32_t)(((uint32_t)X[1]) - 1);
    *(uint32_t*)((X[2] + 2016)) = (uint32_t)X[1];
loc_15258:
    X[3] = (uint64_t)(0x40000);
    X[2] = (uint64_t)(0x41000);
    X[2] = (uint64_t)(X[2] + 432);
    X[5] = (uint64_t)(X[3] + 2032);
    X[4] = *(uint64_t*)((X[3] + 2032));
    X[6] = (uint64_t)(X[2] + 420);
    X[1] = (uint64_t)(X[2] + 320);
    SET_FLAGS_SUB64(X[4], X[6], X[4] - (X[6]));
    if (COND_cs()) goto loc_152a8;
    X[1] = (uint64_t)(X[4] + 1);
    *(uint64_t*)((X[3] + 2032)) = X[1];
    *(uint8_t*)(X[4]) = (uint8_t)X[0];
    X[1] = (uint64_t)(X[2] + 16);
    X[2] = (uint64_t)(X[2] + 315);
    X[0] = *(uint64_t*)((X[5] + 8));
    X[0] = (uint64_t)(X[0] - 1);
    SET_FLAGS_SUB64(X[0], X[1], X[0] - (X[1]));
    X[0] = (uint64_t)(COND_cc() ? X[2] : X[0]);
    *(uint64_t*)((X[5] + 8)) = X[0];
    return;
loc_152a8:
    SP += -16;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 3464);
    X[29] = (uint64_t)(SP);
    fn_c6a0();
    /* nop */
}

/* Function word at 0x152c0 */
void fn_152c0(void) {
    SP += -64;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint32_t)(0);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[22] = (uint64_t)(0x3f000);
    X[21] = (uint32_t)(42);
    X[22] = (uint64_t)(X[22] + 1896);
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    X[23] = (uint64_t)(X[0]);
    goto loc_152fc;
loc_152ec:
    X[20] = (uint32_t)(((uint32_t)X[19]) + 1);
    if (COND_eq()) goto loc_1539c;
    SET_FLAGS_SUB32(((uint32_t)X[20]), ((uint32_t)X[21]), ((uint32_t)X[20]) - (((uint32_t)X[21])));
    if (COND_gt()) goto loc_15330;
loc_152fc:
    X[19] = (uint32_t)(((uint32_t)X[20]) + ((uint32_t)X[21]));
    X[0] = (uint64_t)(X[23]);
    X[19] = (uint32_t)(((uint32_t)X[19]) + (((uint32_t)X[19]) >> 31));
    X[19] = (uint32_t)(((int32_t)(uint32_t)X[19]) >> 1);
    X[1] = ((int64_t)(int32_t)(X[19] << (32 - 32)) >> (32 - 32)) << 4;
    X[24] = (uint64_t)(X[22] + X[1]);
    X[1] = *(uint64_t*)((X[22] + X[1]));
    fn_plt_strcmp();
    SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    if (COND_ge()) goto loc_152ec;
    X[21] = (uint32_t)(((uint32_t)X[19]) - 1);
    SET_FLAGS_SUB32(((uint32_t)X[20]), ((uint32_t)X[21]), ((uint32_t)X[20]) - (((uint32_t)X[21])));
    if (COND_le()) goto loc_152fc;
loc_15330:
    fn_150f0();
    X[19] = (uint32_t)(((uint32_t)X[0]));
    fn_15240();
    SET_FLAGS_SUB32(((uint32_t)X[19]), 40, ((uint32_t)X[19]) - (40));
    if (COND_eq()) goto loc_15478;
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3944));
    X[0] = *(uint8_t*)(X[0]);
    if (((((uint32_t)X[0]) >> 0) & 1) != 0) goto loc_15544;
loc_15354:
    X[3] = (uint64_t)(0x3f000);
    X[3] = *(uint64_t*)((X[3] + 3672));
    D[0] = (double)0;
    X[2] = (uint32_t)(7);
    X[0] = (uint64_t)(X[23]);
    X[1] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[1] + 4088);
    X[3] = *(uint64_t*)(X[3]);
    fn_a684();
    X[2] = (uint64_t)(0x3f000);
    X[2] = *(uint64_t*)((X[2] + 3712));
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3936));
    X[2] = *(uint32_t*)(X[2]);
    *(uint64_t*)(X[1]) = X[0];
    if (((uint32_t)X[2]) != 0) goto loc_15574;
    X[19] = (uint32_t)(332);
    goto loc_15400;
loc_1539c:
    SET_FLAGS_ADD32(((uint32_t)X[19]), 1, ((uint32_t)X[19]) + (1));
    if (COND_eq()) goto loc_15330;
    X[20] = (uint64_t)(0x3f000);
    X[20] = *(uint64_t*)((X[20] + 3936));
    X[0] = *(uint32_t*)((X[24] + 8));
    X[19] = *(uint32_t*)(((X[24] + 8)) + 4);
    *(uint32_t*)(X[20]) = (uint32_t)X[0];
    SET_FLAGS_SUB32(((uint32_t)X[19]), 334, ((uint32_t)X[19]) - (334));
    if (COND_eq()) goto loc_154c0;
    if (COND_gt()) goto loc_15418;
    SET_FLAGS_SUB32(((uint32_t)X[19]), 292, ((uint32_t)X[19]) - (292));
    if (COND_eq()) goto loc_15518;
    SET_FLAGS_SUB32(((uint32_t)X[19]), 300, ((uint32_t)X[19]) - (300));
    if (COND_ne()) goto loc_153f0;
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3944));
    X[0] = *(uint8_t*)(X[0]);
    if (((((uint32_t)X[0]) >> 0) & 1) == 0) goto loc_153f0;
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 3528);
    fn_c380();
    X[19] = *(uint32_t*)((X[24] + 12));
loc_153f0:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) != 0) goto loc_15444;
loc_15400:
    X[0] = (uint32_t)(((uint32_t)X[19]));
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    return;
loc_15418:
    SET_FLAGS_SUB32(((uint32_t)X[19]), 340, ((uint32_t)X[19]) - (340));
    if (COND_ne()) goto loc_153f0;
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3944));
    X[0] = *(uint8_t*)(X[0]);
    if (((((uint32_t)X[0]) >> 0) & 1) != 0) goto loc_153f0;
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 3552);
    fn_c380();
    X[19] = *(uint32_t*)((X[24] + 12));
    goto loc_153f0;
loc_15444:
    X[0] = (uint32_t)(((uint32_t)X[19]));
    fn_a220();
    X[2] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[2] + 3520);
    fn_plt_printf();
    X[19] = *(uint32_t*)((X[24] + 12));
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[0] = (uint32_t)(((uint32_t)X[19]));
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    return;
loc_15478:
    X[3] = (uint64_t)(0x3f000);
    X[3] = *(uint64_t*)((X[3] + 3672));
    D[0] = (double)0;
    X[2] = (uint32_t)(7);
    X[0] = (uint64_t)(X[23]);
    X[1] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[1] + 4088);
    X[3] = *(uint64_t*)(X[3]);
    fn_a684();
    X[2] = (uint64_t)(0x3f000);
    X[2] = *(uint64_t*)((X[2] + 3712));
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3936));
    X[2] = *(uint32_t*)(X[2]);
    *(uint64_t*)(X[1]) = X[0];
    if (((uint32_t)X[2]) != 0) goto loc_15594;
    X[19] = (uint32_t)(335);
    goto loc_15400;
loc_154c0:
    X[2] = (uint64_t)(0x3f000);
    X[2] = *(uint64_t*)((X[2] + 3672));
    D[0] = (double)0;
    X[1] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(0x17000);
    X[1] = (uint64_t)(X[1] + 4088);
    X[0] = (uint64_t)(X[0] + 2752);
    X[3] = *(uint64_t*)(X[2]);
    X[2] = (uint32_t)(1);
    fn_a684();
    *(uint64_t*)(X[20]) = X[0];
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3712));
    X[0] = *(uint32_t*)(X[1]);
    if (((uint32_t)X[0]) == 0) goto loc_15400;
    X[0] = (uint32_t)(((uint32_t)X[19]));
    fn_a220();
    X[2] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[2] + 3520);
    fn_plt_printf();
    goto loc_15400;
loc_15518:
    SET_FLAGS_SUB32(((uint32_t)X[0]), 6, ((uint32_t)X[0]) - (6));
    if (COND_ne()) goto loc_153f0;
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3664));
    X[0] = *(uint8_t*)(X[0]);
    if (((((uint32_t)X[0]) >> 0) & 1) == 0) goto loc_153f0;
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 3496);
    fn_c380();
    X[19] = *(uint32_t*)((X[24] + 12));
    goto loc_153f0;
loc_15544:
    X[0] = (uint64_t)(X[23]);
    fn_a170();
    if (((((uint32_t)X[0]) >> 31) & 1) != 0) goto loc_15354;
    X[2] = (uint64_t)(0x3f000);
    X[2] = *(uint64_t*)((X[2] + 3712));
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3936));
    X[2] = *(uint32_t*)(X[2]);
    *(uint32_t*)(X[1]) = (uint32_t)X[0];
    if (((uint32_t)X[2]) != 0) goto loc_155b4;
    X[19] = (uint32_t)(291);
    goto loc_15400;
loc_15574:
    X[0] = (uint32_t)(332);
    fn_a220();
    X[2] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[0]);
    X[19] = (uint32_t)(332);
    X[0] = (uint64_t)(X[2] + 3520);
    fn_plt_printf();
    goto loc_15400;
loc_15594:
    X[0] = (uint32_t)(335);
    fn_a220();
    X[2] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[0]);
    X[19] = (uint32_t)(335);
    X[0] = (uint64_t)(X[2] + 3520);
    fn_plt_printf();
    goto loc_15400;
loc_155b4:
    X[0] = (uint32_t)(291);
    fn_a220();
    X[2] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[0]);
    X[19] = (uint32_t)(291);
    X[0] = (uint64_t)(X[2] + 3520);
    fn_plt_printf();
    goto loc_15400;
    /* nop */
    /* nop */
    /* nop */
}

/* Function string at 0x155e0 */
void fn_155e0(void) {
    SP += -112;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[21] = (uint64_t)(0x41000);
    X[19] = (uint64_t)(X[21] + 432);
    X[0] = *(uint64_t*)((X[19] + 424));
    if (X[0] == 0) goto loc_15aa8;
loc_15600:
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    X[24] = (uint64_t)(0x40000);
    X[24] = (uint64_t)(X[24] + 2016);
    X[22] = (uint64_t)(0x18000);
    X[23] = (uint64_t)(X[24] + 4);
    X[22] = (uint64_t)(X[22] + 3608);
    *(uint64_t*)((SP + 104)) = X[0];
    /* nop */
loc_15620:
    fn_150f0();
    X[19] = (uint32_t)(((uint32_t)X[0]));
    X[2] = *(uint64_t*)((SP + 104));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 34, ((uint32_t)X[0]) - (34));
    if (COND_eq()) goto loc_156b4;
loc_15634:
    X[20] = (uint64_t)(X[21] + 432);
    X[5] = (uint64_t)(X[22]);
    X[0] = (uint64_t)(X[20] + 424);
    X[4] = (uint64_t)(SP + 104);
    X[1] = (uint64_t)(X[23]);
    X[3] = (uint32_t)(500);
    X[6] = *(uint64_t*)((X[20] + 424));
    X[2] = (uint64_t)(X[2] - X[6]);
    X[2] = (uint32_t)(((uint32_t)X[2]) + 2);
    fn_ee30();
    if (((uint32_t)X[0]) == 0) goto loc_15ae8;
    SET_FLAGS_SUB32(((uint32_t)X[19]), 13, ((uint32_t)X[19]) - (13));
    if (COND_gt()) goto loc_1574c;
    if (((((uint32_t)X[19]) >> 31) & 1) != 0) goto loc_157a0;
    X[0] = (uint64_t)(9217);
    X[0] = (uint64_t)(X[0] >> (X[19] & 63));
    if (((((uint32_t)X[0]) >> 0) & 1) == 0) goto loc_157a0;
    X[1] = *(uint64_t*)((SP + 104));
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 3656);
    *(uint8_t*)(X[1]) = 0;
    X[1] = *(uint64_t*)((X[20] + 424));
    fn_c380();
    if (((uint32_t)X[19]) == 0) goto loc_15b00;
    X[0] = *(uint32_t*)(X[24]);
    X[0] = (uint32_t)(((uint32_t)X[0]) + 1);
    *(uint32_t*)(X[24]) = (uint32_t)X[0];
    fn_150f0();
    X[19] = (uint32_t)(((uint32_t)X[0]));
    X[2] = *(uint64_t*)((SP + 104));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 34, ((uint32_t)X[0]) - (34));
    if (COND_ne()) goto loc_15634;
loc_156b4:
    X[21] = (uint64_t)(X[21] + 432);
    *(uint8_t*)(X[2]) = 0;
    X[0] = *(uint64_t*)((X[21] + 424));
    fn_b900();
    X[19] = (uint64_t)(X[0]);
    X[1] = *(uint64_t*)((SP + 104));
    X[2] = (uint32_t)(32);
    X[3] = (uint64_t)(0x3f000);
    X[3] = *(uint64_t*)((X[3] + 3672));
    X[4] = (uint64_t)(X[1] + 1);
    *(uint64_t*)((SP + 104)) = X[4];
    D[0] = (double)0;
    *(uint8_t*)(X[1]) = (uint8_t)X[2];
    X[1] = (uint64_t)(X[0]);
    X[2] = (uint32_t)(14);
    X[0] = *(uint64_t*)((SP + 104));
    X[4] = (uint64_t)(X[0] + 1);
    *(uint64_t*)((SP + 104)) = X[4];
    *(uint8_t*)(X[0]) = 0;
    X[3] = *(uint64_t*)(X[3]);
    X[0] = *(uint64_t*)((X[21] + 424));
    fn_a684();
    X[2] = (uint64_t)(X[0]);
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3936));
    X[0] = (uint64_t)(X[19]);
    *(uint64_t*)(X[1]) = X[2];
    fn_plt_free();
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) != 0) goto loc_15994;
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[0] = (uint32_t)(337);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 112;
    return;
loc_1574c:
    SET_FLAGS_SUB32(((uint32_t)X[19]), 92, ((uint32_t)X[19]) - (92));
    if (COND_ne()) goto loc_157a0;
    fn_150f0();
    X[1] = (uint32_t)(((uint32_t)X[0]) - 10);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 110, ((uint32_t)X[1]) - (110));
    if (COND_ls()) goto loc_157b4;
loc_15764:
    X[1] = *(uint64_t*)((SP + 104));
    X[2] = (uint64_t)(X[1] + 1);
    *(uint64_t*)((SP + 104)) = X[2];
    *(uint8_t*)(X[1]) = (uint8_t)X[0];
    goto loc_15620;
loc_15778:
    X[19] = (uint32_t)(((uint32_t)X[0]) - 48);
    fn_150f0();
    X[20] = (uint32_t)(((uint32_t)X[0]));
    fn_15240();
    X[20] = (uint32_t)(((uint32_t)X[20]) - 48);
    SET_FLAGS_SUB32(((uint32_t)X[20]), 7, ((uint32_t)X[20]) - (7));
    if (COND_ls()) goto loc_159d8;
    /* nop */
    /* nop */
    /* nop */
loc_157a0:
    X[0] = *(uint64_t*)((SP + 104));
    X[1] = (uint64_t)(X[0] + 1);
    *(uint64_t*)((SP + 104)) = X[1];
    *(uint8_t*)(X[0]) = (uint8_t)X[19];
    goto loc_15620;
loc_157b4:
    X[2] = (uint64_t)(0x1e000);
    X[2] = (uint64_t)(X[2] + 1168);
    X[2] = *(uint16_t*)((X[2] + (((uint64_t)(uint32_t)((uint32_t)X[1])) << 1)));
    X[1] = (uint64_t)(0x157cc);
    X[2] = (uint64_t)(X[1] + (((int64_t)(int16_t)((uint32_t)X[2])) << 2));
    switch ((uint32_t)X[1]) {
        case 0: goto loc_15620;
        case 1: goto loc_15764;
        case 2: goto loc_15764;
        case 3: goto loc_15764;
        case 4: goto loc_15764;
        case 5: goto loc_15764;
        case 6: goto loc_15764;
        case 7: goto loc_15764;
        case 8: goto loc_15764;
        case 9: goto loc_15764;
        case 10: goto loc_15764;
        case 11: goto loc_15764;
        case 12: goto loc_15764;
        case 13: goto loc_15764;
        case 14: goto loc_15764;
        case 15: goto loc_15764;
        case 16: goto loc_15764;
        case 17: goto loc_15764;
        case 18: goto loc_15764;
        case 19: goto loc_15764;
        case 20: goto loc_15764;
        case 21: goto loc_15764;
        case 22: goto loc_15764;
        case 23: goto loc_15764;
        case 24: goto loc_157cc;
        case 25: goto loc_15764;
        case 26: goto loc_15764;
        case 27: goto loc_15764;
        case 28: goto loc_15764;
        case 29: goto loc_15764;
        case 30: goto loc_15764;
        case 31: goto loc_15764;
        case 32: goto loc_15764;
        case 33: goto loc_15764;
        case 34: goto loc_15764;
        case 35: goto loc_15764;
        case 36: goto loc_15764;
        case 37: goto loc_15764;
        case 38: goto loc_15778;
        case 39: goto loc_15778;
        case 40: goto loc_15778;
        case 41: goto loc_15778;
        case 42: goto loc_15778;
        case 43: goto loc_15778;
        case 44: goto loc_15778;
        case 45: goto loc_15778;
        case 46: goto loc_15764;
        case 47: goto loc_15764;
        case 48: goto loc_15764;
        case 49: goto loc_15764;
        case 50: goto loc_15764;
        case 51: goto loc_15764;
        case 52: goto loc_15764;
        case 53: goto loc_15764;
        case 54: goto loc_15764;
        case 55: goto loc_15764;
        case 56: goto loc_15764;
        case 57: goto loc_15764;
        case 58: goto loc_15764;
        case 59: goto loc_15764;
        case 60: goto loc_15764;
        case 61: goto loc_15764;
        case 62: goto loc_15764;
        case 63: goto loc_15764;
        case 64: goto loc_15764;
        case 65: goto loc_15764;
        case 66: goto loc_15764;
        case 67: goto loc_15764;
        case 68: goto loc_15764;
        case 69: goto loc_15764;
        case 70: goto loc_15764;
        case 71: goto loc_15764;
        case 72: goto loc_15764;
        case 73: goto loc_15764;
        case 74: goto loc_15764;
        case 75: goto loc_15764;
        case 76: goto loc_15764;
        case 77: goto loc_15764;
        case 78: goto loc_15764;
        case 79: goto loc_15764;
        case 80: goto loc_15764;
        case 81: goto loc_15764;
        case 82: goto loc_15904;
        case 83: goto loc_15764;
        case 84: goto loc_15764;
        case 85: goto loc_15764;
        case 86: goto loc_15764;
        case 87: goto loc_158ec;
        case 88: goto loc_158d4;
        case 89: goto loc_15764;
        case 90: goto loc_15764;
        case 91: goto loc_15764;
        case 92: goto loc_158bc;
        case 93: goto loc_15764;
        case 94: goto loc_15764;
        case 95: goto loc_15764;
        case 96: goto loc_15764;
        case 97: goto loc_15764;
        case 98: goto loc_15764;
        case 99: goto loc_15764;
        case 100: goto loc_158a4;
        case 101: goto loc_15764;
        case 102: goto loc_15764;
        case 103: goto loc_15764;
        case 104: goto loc_1588c;
        case 105: goto loc_15764;
        case 106: goto loc_15874;
        case 107: goto loc_15a0c;
        case 108: goto loc_1585c;
        case 109: goto loc_15764;
        case 110: goto loc_157e4;
        default: return;
    }
loc_157cc:
    X[0] = *(uint64_t*)((SP + 104));
    X[1] = (uint32_t)(34);
    X[2] = (uint64_t)(X[0] + 1);
    *(uint64_t*)((SP + 104)) = X[2];
    *(uint8_t*)(X[0]) = (uint8_t)X[1];
    goto loc_15620;
loc_157e4:
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    fn_plt___ctype_b_loc();
    X[19] = (uint64_t)(X[0]);
    X[25] = *(uint64_t*)(X[0]);
    fn_150f0();
    X[20] = (uint32_t)(((uint32_t)X[0]));
    fn_15240();
    X[0] = *(uint16_t*)((X[25] + (((int64_t)(int32_t)((uint32_t)X[20])) << 1)));
    if (((((uint32_t)X[0]) >> 12) & 1) != 0) goto loc_1591c;
    X[3] = (uint64_t)(0x40000);
    X[0] = (uint64_t)(X[21] + 432);
    X[5] = (uint64_t)(X[0] + 420);
    X[4] = (uint64_t)(X[3] + 2032);
    X[2] = *(uint64_t*)((X[3] + 2032));
    X[1] = (uint64_t)(X[0] + 320);
    SET_FLAGS_SUB64(X[2], X[5], X[2] - (X[5]));
    if (COND_cs()) goto loc_15b14;
    X[1] = (uint64_t)(X[2] + 1);
    *(uint64_t*)((X[3] + 2032)) = X[1];
    X[1] = (uint32_t)(120);
    *(uint8_t*)(X[2]) = (uint8_t)X[1];
    X[2] = (uint64_t)(X[0] + 16);
    X[0] = (uint64_t)(X[0] + 315);
    X[1] = *(uint64_t*)((X[4] + 8));
    X[1] = (uint64_t)(X[1] - 1);
    SET_FLAGS_SUB64(X[1], X[2], X[1] - (X[2]));
    X[0] = (uint64_t)(COND_cc() ? X[0] : X[1]);
    *(uint64_t*)((X[4] + 8)) = X[0];
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    goto loc_15620;
loc_1585c:
    X[0] = *(uint64_t*)((SP + 104));
    X[1] = (uint32_t)(11);
    X[2] = (uint64_t)(X[0] + 1);
    *(uint64_t*)((SP + 104)) = X[2];
    *(uint8_t*)(X[0]) = (uint8_t)X[1];
    goto loc_15620;
loc_15874:
    X[0] = *(uint64_t*)((SP + 104));
    X[1] = (uint32_t)(9);
    X[2] = (uint64_t)(X[0] + 1);
    *(uint64_t*)((SP + 104)) = X[2];
    *(uint8_t*)(X[0]) = (uint8_t)X[1];
    goto loc_15620;
loc_1588c:
    X[0] = *(uint64_t*)((SP + 104));
    X[1] = (uint32_t)(13);
    X[2] = (uint64_t)(X[0] + 1);
    *(uint64_t*)((SP + 104)) = X[2];
    *(uint8_t*)(X[0]) = (uint8_t)X[1];
    goto loc_15620;
loc_158a4:
    X[0] = *(uint64_t*)((SP + 104));
    X[1] = (uint32_t)(10);
    X[2] = (uint64_t)(X[0] + 1);
    *(uint64_t*)((SP + 104)) = X[2];
    *(uint8_t*)(X[0]) = (uint8_t)X[1];
    goto loc_15620;
loc_158bc:
    X[0] = *(uint64_t*)((SP + 104));
    X[1] = (uint32_t)(12);
    X[2] = (uint64_t)(X[0] + 1);
    *(uint64_t*)((SP + 104)) = X[2];
    *(uint8_t*)(X[0]) = (uint8_t)X[1];
    goto loc_15620;
loc_158d4:
    X[0] = *(uint64_t*)((SP + 104));
    X[1] = (uint32_t)(8);
    X[2] = (uint64_t)(X[0] + 1);
    *(uint64_t*)((SP + 104)) = X[2];
    *(uint8_t*)(X[0]) = (uint8_t)X[1];
    goto loc_15620;
loc_158ec:
    X[0] = *(uint64_t*)((SP + 104));
    X[1] = (uint32_t)(7);
    X[2] = (uint64_t)(X[0] + 1);
    *(uint64_t*)((SP + 104)) = X[2];
    *(uint8_t*)(X[0]) = (uint8_t)X[1];
    goto loc_15620;
loc_15904:
    X[0] = *(uint64_t*)((SP + 104));
    X[1] = (uint32_t)(92);
    X[2] = (uint64_t)(X[0] + 1);
    *(uint64_t*)((SP + 104)) = X[2];
    *(uint8_t*)(X[0]) = (uint8_t)X[1];
    goto loc_15620;
loc_1591c:
    X[20] = (uint32_t)(0);
    X[25] = (uint32_t)(0);
    *(uint64_t*)((SP + 80)) = X[27];
loc_15928:
    fn_150f0();
    X[1] = (uint32_t)(((uint32_t)X[0]));
    if (((uint32_t)X[0]) == 0) goto loc_15ad8;
    X[26] = *(uint64_t*)(X[19]);
    X[27] = (int64_t)(int32_t)X[0];
    X[2] = *(uint16_t*)((X[26] + (((int64_t)(int32_t)((uint32_t)X[0])) << 1)));
    if (((((uint32_t)X[2]) >> 12) & 1) == 0) goto loc_15ad4;
    X[0] = (uint32_t)(((uint32_t)X[0]) + 128);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 383, ((uint32_t)X[0]) - (383));
    if (COND_ls()) goto loc_159c4;
loc_15950:
    X[0] = (uint32_t)(((uint32_t)X[1]) - 48);
    X[1] = (uint32_t)(((uint32_t)X[1]) - 87);
    SET_FLAGS_LOGIC64(X[2] & (2048));
    X[0] = (uint32_t)(((uint32_t)X[0]) + (((uint32_t)X[20]) << 4));
    X[2] = (uint32_t)(((uint32_t)X[25]) + 1);
    X[20] = (uint32_t)(((uint32_t)X[1]) + (((uint32_t)X[20]) << 4));
    X[20] = (uint32_t)(COND_eq() ? ((uint32_t)X[20]) : ((uint32_t)X[0]));
    X[25] = (uint32_t)(1);
    SET_FLAGS_SUB32(((uint32_t)X[2]), 2, ((uint32_t)X[2]) - (2));
    if (COND_ne()) goto loc_15928;
loc_15978:
    X[0] = *(uint64_t*)((SP + 104));
    X[1] = (uint64_t)(X[0] + 1);
    *(uint64_t*)((SP + 104)) = X[1];
    *(uint8_t*)(X[0]) = (uint8_t)X[20];
    X[27] = *(uint64_t*)((SP + 80));
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    goto loc_15620;
loc_15994:
    X[0] = (uint32_t)(337);
    fn_a220();
    X[2] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[2] + 3520);
    fn_plt_printf();
    X[0] = (uint32_t)(337);
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 112;
    return;
loc_159c4:
    fn_plt___ctype_tolower_loc();
    X[0] = *(uint64_t*)(X[0]);
    X[1] = *(uint32_t*)((X[0] + (X[27] << 2)));
    X[2] = *(uint16_t*)((X[26] + (((int64_t)(int32_t)((uint32_t)X[1])) << 1)));
    goto loc_15950;
loc_159d8:
    fn_150f0();
    X[0] = (uint32_t)(((uint32_t)X[0]) + (((uint32_t)X[19]) << 3));
    X[19] = (uint32_t)(((uint32_t)X[0]) - 48);
    fn_150f0();
    X[20] = (uint32_t)(((uint32_t)X[0]));
    X[20] = (uint32_t)(((uint32_t)X[20]) - 48);
    fn_15240();
    SET_FLAGS_SUB32(((uint32_t)X[20]), 7, ((uint32_t)X[20]) - (7));
    if (COND_hi()) goto loc_157a0;
    fn_150f0();
    X[0] = (uint32_t)(((uint32_t)X[0]) + (((uint32_t)X[19]) << 3));
    X[19] = (uint32_t)(((uint32_t)X[0]) - 48);
    goto loc_157a0;
loc_15a0c:
    X[20] = (uint32_t)(8);
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    X[25] = (uint32_t)(0);
    *(uint64_t*)((SP + 80)) = X[27];
    /* nop */
loc_15a20:
    fn_150f0();
    X[27] = (int64_t)(int32_t)X[0];
    fn_plt___ctype_b_loc();
    X[19] = (uint64_t)(X[27]);
    X[26] = *(uint64_t*)(X[0]);
    X[2] = *(uint16_t*)((X[26] + (((int64_t)(int32_t)((uint32_t)X[27])) << 1)));
    if (((((uint32_t)X[2]) >> 12) & 1) == 0) goto loc_15a7c;
    if (((uint32_t)X[27]) == 0) goto loc_15a7c;
    X[0] = (uint32_t)(((uint32_t)X[27]) + 128);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 383, ((uint32_t)X[0]) - (383));
    if (COND_hi()) goto loc_15a5c;
    fn_plt___ctype_tolower_loc();
    X[0] = *(uint64_t*)(X[0]);
    X[19] = *(uint32_t*)((X[0] + (X[27] << 2)));
    X[2] = *(uint16_t*)((X[26] + (((int64_t)(int32_t)((uint32_t)X[19])) << 1)));
loc_15a5c:
    X[0] = (uint32_t)(((uint32_t)X[19]) - 48);
    X[1] = (uint32_t)(((uint32_t)X[19]) - 87);
    SET_FLAGS_LOGIC64(X[2] & (2048));
    X[0] = (uint32_t)(((uint32_t)X[0]) + (((uint32_t)X[25]) << 4));
    X[25] = (uint32_t)(((uint32_t)X[1]) + (((uint32_t)X[25]) << 4));
    X[25] = (uint32_t)(COND_eq() ? ((uint32_t)X[25]) : ((uint32_t)X[0]));
    tmp_a = ((uint32_t)X[20]); tmp_b = 1;
    tmp_res = tmp_a - tmp_b;
    X[20] = (uint32_t)(tmp_res);
    SET_FLAGS_SUB32(tmp_a, tmp_b, tmp_res);
    if (COND_ne()) goto loc_15a20;
loc_15a7c:
    X[0] = (uint32_t)(((uint32_t)X[19]));
    fn_15240();
    X[0] = *(uint64_t*)((SP + 104));
    X[1] = (uint32_t)(((uint32_t)X[25]));
    fn_f460();
    X[1] = *(uint64_t*)((SP + 104));
    X[27] = *(uint64_t*)((SP + 80));
    X[0] = (uint64_t)(X[1] + ((int64_t)(int32_t)((uint32_t)X[0])));
    *(uint64_t*)((SP + 104)) = X[0];
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    goto loc_15620;
loc_15aa8:
    X[0] = (uint64_t)(0x40000);
    X[0] = (int64_t)*(int32_t*)((X[0] + 2020));
    fn_plt_malloc();
    *(uint64_t*)((X[19] + 424)) = X[0];
    if (X[0] != 0) goto loc_15600;
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 3576);
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    *(uint64_t*)((SP + 80)) = X[27];
    fn_c6a0();
loc_15ad4:
    fn_15240();
loc_15ad8:
    if (((uint32_t)X[25]) != 0) goto loc_15978;
    X[27] = *(uint64_t*)((SP + 80));
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    goto loc_15620;
loc_15ae8:
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 3616);
    X[1] = *(uint64_t*)((X[20] + 424));
    *(uint64_t*)((SP + 80)) = X[27];
    fn_c6a0();
loc_15b00:
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 3688);
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    *(uint64_t*)((SP + 80)) = X[27];
    fn_c6a0();
loc_15b14:
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 3464);
    *(uint64_t*)((SP + 80)) = X[27];
    fn_c6a0();
}

/* Function regexpr at 0x15b24 */
void fn_15b24(void) {
    SP += -80;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[21] = (uint64_t)(0x41000);
    X[19] = (uint64_t)(X[21] + 432);
    X[0] = *(uint64_t*)((X[19] + 432));
    *(uint64_t*)((SP + 48)) = X[23];
    if (X[0] == 0) goto loc_15cec;
loc_15b48:
    X[22] = (uint64_t)(0x40000);
    X[22] = (uint64_t)(X[22] + 2016);
    X[23] = (uint64_t)(0x18000);
    X[22] = (uint64_t)(X[22] + 8);
    X[23] = (uint64_t)(X[23] + 3736);
    *(uint64_t*)((SP + 72)) = X[0];
loc_15b60:
    fn_150f0();
    X[19] = (uint32_t)(((uint32_t)X[0]));
    X[2] = *(uint64_t*)((SP + 72));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 47, ((uint32_t)X[0]) - (47));
    if (COND_eq()) goto loc_15bec;
loc_15b74:
    if (((uint32_t)X[0]) == 0) goto loc_15c78;
    X[20] = (uint64_t)(X[21] + 432);
    X[5] = (uint64_t)(X[23]);
    X[0] = (uint64_t)(X[20] + 432);
    X[4] = (uint64_t)(SP + 72);
    X[1] = (uint64_t)(X[22]);
    X[3] = (uint32_t)(500);
    X[6] = *(uint64_t*)((X[20] + 432));
    X[2] = (uint64_t)(X[2] - X[6]);
    X[2] = (uint32_t)(((uint32_t)X[2]) + 3);
    fn_ee30();
    if (((uint32_t)X[0]) == 0) goto loc_15d0c;
    X[0] = *(uint64_t*)((SP + 72));
    SET_FLAGS_SUB32(((uint32_t)X[19]), 10, ((uint32_t)X[19]) - (10));
    if (COND_eq()) goto loc_15cc4;
    X[1] = (uint64_t)(X[0] + 1);
    *(uint64_t*)((SP + 72)) = X[1];
    *(uint8_t*)(X[0]) = (uint8_t)X[19];
    SET_FLAGS_SUB32(((uint32_t)X[19]), 92, ((uint32_t)X[19]) - (92));
    if (COND_ne()) goto loc_15b60;
    fn_150f0();
    X[1] = *(uint64_t*)((SP + 72));
    X[2] = (uint64_t)(X[1] + 1);
    *(uint64_t*)((SP + 72)) = X[2];
    *(uint8_t*)(X[1]) = (uint8_t)X[0];
    fn_150f0();
    X[19] = (uint32_t)(((uint32_t)X[0]));
    X[2] = *(uint64_t*)((SP + 72));
    SET_FLAGS_SUB32(((uint32_t)X[0]), 47, ((uint32_t)X[0]) - (47));
    if (COND_ne()) goto loc_15b74;
loc_15bec:
    *(uint8_t*)(X[2]) = 0;
loc_15bf0:
    X[21] = (uint64_t)(X[21] + 432);
    X[0] = *(uint64_t*)((X[21] + 432));
    fn_b900();
    X[4] = (uint64_t)(0x3f000);
    X[4] = *(uint64_t*)((X[4] + 3936));
    X[3] = (uint64_t)(0x40000);
    X[5] = (uint64_t)(X[21] + 420);
    X[1] = (uint64_t)(X[21] + 320);
    X[2] = *(uint64_t*)((X[3] + 2032));
    *(uint64_t*)(X[4]) = X[0];
    X[4] = (uint64_t)(X[3] + 2032);
    SET_FLAGS_SUB64(X[2], X[5], X[2] - (X[5]));
    if (COND_cs()) goto loc_15d1c;
    X[0] = (uint64_t)(X[2] + 1);
    *(uint64_t*)((X[3] + 2032)) = X[0];
    X[0] = (uint32_t)(47);
    *(uint8_t*)(X[2]) = (uint8_t)X[0];
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3712));
    X[2] = (uint64_t)(X[21] + 16);
    X[0] = *(uint64_t*)((X[4] + 8));
    X[21] = (uint64_t)(X[21] + 315);
    X[1] = *(uint32_t*)(X[1]);
    X[0] = (uint64_t)(X[0] - 1);
    SET_FLAGS_SUB64(X[0], X[2], X[0] - (X[2]));
    X[0] = (uint64_t)(COND_cc() ? X[21] : X[0]);
    *(uint64_t*)((X[4] + 8)) = X[0];
    if (((uint32_t)X[1]) != 0) goto loc_15c94;
    X[23] = *(uint64_t*)((SP + 48));
    X[0] = (uint32_t)(338);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 80;
    return;
loc_15c78:
    X[1] = (uint64_t)(X[21] + 432);
    *(uint8_t*)(X[2]) = 0;
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 3784);
    X[1] = *(uint64_t*)((X[1] + 432));
    fn_c380();
    goto loc_15bf0;
loc_15c94:
    X[0] = (uint32_t)(338);
    fn_a220();
    X[2] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[2] + 3520);
    fn_plt_printf();
    X[23] = *(uint64_t*)((SP + 48));
    X[0] = (uint32_t)(338);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 80;
    return;
loc_15cc4:
    *(uint8_t*)(X[0]) = 0;
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 3744);
    X[1] = *(uint64_t*)((X[20] + 432));
    fn_c380();
    X[0] = (uint32_t)(((uint32_t)X[19]));
    fn_15240();
    X[0] = *(uint64_t*)((SP + 72));
    *(uint8_t*)(X[0]) = 0;
    goto loc_15bf0;
loc_15cec:
    X[0] = (uint64_t)(0x40000);
    X[0] = (int64_t)*(int32_t*)((X[0] + 2024));
    fn_plt_malloc();
    *(uint64_t*)((X[19] + 432)) = X[0];
    if (X[0] != 0) goto loc_15b48;
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 3704);
    fn_c6a0();
loc_15d0c:
    X[1] = *(uint64_t*)((X[20] + 432));
    X[0] = (uint64_t)(0x17000);
    X[0] = (uint64_t)(X[0] + 24);
    fn_c6a0();
loc_15d1c:
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 3464);
    fn_c6a0();
}

/* Function unputstr at 0x15d28 */
void fn_15d28(void) {
    SP += -32;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    X[19] = (uint64_t)(X[0]);
    fn_plt_strlen();
    tmp_a = ((uint32_t)X[0]); tmp_b = 1;
    tmp_res = tmp_a - tmp_b;
    X[3] = (uint32_t)(tmp_res);
    SET_FLAGS_SUB32(tmp_a, tmp_b, tmp_res);
    if (COND_mi()) goto loc_15dbc;
    X[7] = (uint64_t)(0x41000);
    X[7] = (uint64_t)(X[7] + 432);
    X[1] = (uint64_t)(X[7] + 320);
    X[8] = (uint64_t)(X[7] + 420);
    X[9] = (uint64_t)(X[7] + 16);
    X[4] = (uint64_t)(0x40000);
    X[10] = (uint64_t)(0x40000);
    X[3] = (uint32_t)(((uint32_t)X[3]));
    X[7] = (uint64_t)(X[7] + 315);
    X[4] = (uint64_t)(X[4] + 2032);
    X[10] = (uint64_t)(X[10] + 2016);
loc_15d70:
    X[5] = *(uint8_t*)((X[19] + X[3]));
    SET_FLAGS_SUB32(((uint32_t)X[5]), 10, ((uint32_t)X[5]) - (10));
    if (COND_ne()) goto loc_15d88;
    X[0] = *(uint32_t*)(X[10]);
    X[0] = (uint32_t)(((uint32_t)X[0]) - 1);
    *(uint32_t*)(X[10]) = (uint32_t)X[0];
loc_15d88:
    X[2] = *(uint64_t*)(X[4]);
    SET_FLAGS_SUB64(X[2], X[8], X[2] - (X[8]));
    if (COND_cs()) goto loc_15dc8;
    X[6] = (uint64_t)(X[2] + 1);
    *(uint64_t*)(X[4]) = X[6];
    *(uint8_t*)(X[2]) = (uint8_t)X[5];
    X[3] = (uint64_t)(X[3] - 1);
    X[2] = *(uint64_t*)((X[4] + 8));
    X[2] = (uint64_t)(X[2] - 1);
    SET_FLAGS_SUB64(X[2], X[9], X[2] - (X[9]));
    X[2] = (uint64_t)(COND_cc() ? X[7] : X[2]);
    *(uint64_t*)((X[4] + 8)) = X[2];
    if (((((uint32_t)X[3]) >> 31) & 1) == 0) goto loc_15d70;
loc_15dbc:
    X[19] = *(uint64_t*)((SP + 16));
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 32;
    return;
loc_15dc8:
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 3464);
    fn_c6a0();
    /* nop */
    /* nop */
    /* nop */
}

/* Function gettok.constprop.0 at 0x15de0 */
void fn_15de0(void) {
    SP += -112;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    X[20] = (uint64_t)(0x41000);
    X[0] = (uint64_t)(X[20] + 432);
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[21] = (uint64_t)(0x40000);
    X[1] = (uint64_t)(X[21] + 2016);
    X[0] = *(uint64_t*)((X[0] + 440));
    X[1] = *(uint32_t*)((X[1] + 12));
    *(uint32_t*)((SP + 84)) = (uint32_t)X[1];
    *(uint64_t*)((SP + 88)) = X[0];
    *(uint64_t*)(((SP + 88)) + 8) = X[0];
    fn_150f0();
    X[19] = (uint32_t)(((uint32_t)X[0]));
    if (((uint32_t)X[0]) == 0) goto loc_15f60;
    X[22] = (uint32_t)(((uint32_t)X[0]) & 255);
    *(uint64_t*)((SP + 64)) = X[25];
    *(uint64_t*)(((SP + 64)) + 8) = X[26];
    X[0] = *(uint64_t*)((SP + 88));
    *(uint8_t*)(X[0]) = (uint8_t)X[22];
    X[0] = *(uint64_t*)((SP + 88));
    *(uint8_t*)((X[0] + 1)) = 0;
    fn_plt___ctype_b_loc();
    X[26] = (uint64_t)(X[0]);
    X[0] = ((int64_t)(int32_t)(X[19] << (32 - 32)) >> (32 - 32)) << 1;
    X[1] = *(uint64_t*)(X[26]);
    X[1] = *(uint16_t*)((X[1] + X[0]));
    if (((((uint32_t)X[1]) >> 3) & 1) != 0) goto loc_15e5c;
    SET_FLAGS_SUB32(((uint32_t)X[19]), 46, ((uint32_t)X[19]) - (46));
    X[1] = (uint32_t)(95);
    if (COND_ne()) SET_FLAGS_SUB32(((uint32_t)X[19]), ((uint32_t)X[1]), ((uint32_t)X[19]) - (((uint32_t)X[1])));
    else { flag_N = (4 >> 3)&1; flag_Z = (4 >> 2)&1; flag_C = (4 >> 1)&1; flag_V = 4&1; }
    if (COND_ne()) goto loc_16014;
loc_15e5c:
    X[1] = *(uint64_t*)((SP + 96));
    *(uint64_t*)((SP + 48)) = X[23];
    *(uint64_t*)(((SP + 48)) + 8) = X[24];
    SET_FLAGS_SUB32(((uint32_t)X[19]), 95, ((uint32_t)X[19]) - (95));
    X[2] = (uint64_t)(X[1] + 1);
    *(uint64_t*)((SP + 96)) = X[2];
    *(uint8_t*)(X[1]) = (uint8_t)X[22];
    X[1] = *(uint64_t*)(X[26]);
    X[0] = *(uint16_t*)((X[1] + X[0]));
    X[0] = (uint32_t)(((uint32_t)X[0]) & 1024);
    if (COND_ne()) SET_FLAGS_SUB32(((uint32_t)X[0]), 0, ((uint32_t)X[0]) - (0));
    else { flag_N = (0 >> 3)&1; flag_Z = (0 >> 2)&1; flag_C = (0 >> 1)&1; flag_V = 0&1; }
    if (COND_eq()) goto loc_15f74;
    X[22] = (uint64_t)(0x18000);
    X[25] = (uint64_t)(SP + 96);
    X[22] = (uint64_t)(X[22] + 3832);
    X[24] = (uint64_t)(SP + 84);
    X[23] = (uint64_t)(SP + 88);
    goto loc_15ec4;
loc_15ea0:
    X[0] = *(uint64_t*)(X[26]);
    SET_FLAGS_SUB32(((uint32_t)X[19]), 95, ((uint32_t)X[19]) - (95));
    X[2] = *(uint16_t*)((X[0] + (((int64_t)(int32_t)((uint32_t)X[19])) << 1)));
    X[2] = (uint32_t)(((uint32_t)X[2]) & 8);
    if (COND_ne()) SET_FLAGS_SUB32(((uint32_t)X[2]), 0, ((uint32_t)X[2]) - (0));
    else { flag_N = (0 >> 3)&1; flag_Z = (0 >> 2)&1; flag_C = (0 >> 1)&1; flag_V = 0&1; }
    if (COND_eq()) goto loc_15f28;
loc_15eb8:
    X[0] = (uint64_t)(X[1] + 1);
    *(uint64_t*)((SP + 96)) = X[0];
    *(uint8_t*)(X[1]) = (uint8_t)X[19];
loc_15ec4:
    fn_150f0();
    X[19] = (uint32_t)(((uint32_t)X[0]));
    X[1] = *(uint64_t*)((SP + 96));
    X[2] = (uint64_t)(X[1]);
    if (((uint32_t)X[0]) == 0) goto loc_15f38;
    X[2] = *(uint64_t*)((SP + 88));
    X[0] = (int64_t)*(int32_t*)((SP + 84));
    X[2] = (uint64_t)(X[1] - X[2]);
    SET_FLAGS_SUB64(X[2], X[0], X[2] - (X[0]));
    if (COND_lt()) goto loc_15ea0;
    X[2] = (uint32_t)(((uint32_t)X[2]) + 2);
    X[5] = (uint64_t)(X[22]);
    X[4] = (uint64_t)(X[25]);
    X[1] = (uint64_t)(X[24]);
    X[0] = (uint64_t)(X[23]);
    X[3] = (uint32_t)(100);
    fn_ee30();
    if (((uint32_t)X[0]) == 0) goto loc_16088;
    X[0] = *(uint64_t*)(X[26]);
    SET_FLAGS_SUB32(((uint32_t)X[19]), 95, ((uint32_t)X[19]) - (95));
    X[1] = *(uint64_t*)((SP + 96));
    X[2] = *(uint16_t*)((X[0] + (((int64_t)(int32_t)((uint32_t)X[19])) << 1)));
    X[2] = (uint32_t)(((uint32_t)X[2]) & 8);
    if (COND_ne()) SET_FLAGS_SUB32(((uint32_t)X[2]), 0, ((uint32_t)X[2]) - (0));
    else { flag_N = (0 >> 3)&1; flag_Z = (0 >> 2)&1; flag_C = (0 >> 1)&1; flag_V = 0&1; }
    if (COND_ne()) goto loc_15eb8;
loc_15f28:
    *(uint8_t*)(X[1]) = 0;
    X[0] = (uint32_t)(((uint32_t)X[19]));
    fn_15240();
    X[2] = *(uint64_t*)((SP + 96));
loc_15f38:
    X[19] = (uint32_t)(97);
    *(uint8_t*)(X[2]) = 0;
loc_15f40:
    X[20] = (uint64_t)(X[20] + 432);
    X[21] = (uint64_t)(X[21] + 2016);
    X[0] = *(uint64_t*)((SP + 88));
    X[1] = *(uint32_t*)((SP + 84));
    *(uint32_t*)((X[21] + 12)) = (uint32_t)X[1];
    *(uint64_t*)((X[20] + 440)) = X[0];
    X[23] = *(uint64_t*)((SP + 48));
    X[24] = *(uint64_t*)(((SP + 48)) + 8);
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
loc_15f60:
    X[0] = (uint32_t)(((uint32_t)X[19]));
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 112;
    return;
loc_15f74:
    X[22] = (uint64_t)(288230376218820608);
    X[23] = (uint64_t)(0x18000);
    X[25] = (uint64_t)(SP + 96);
    X[23] = (uint64_t)(X[23] + 3832);
    X[24] = (uint64_t)(SP + 84);
    X[22] = (X[22] & -0x10000ULL) | 0xdULL;
    goto loc_15fc0;
loc_15f90:
    X[0] = *(uint64_t*)(X[26]);
    X[0] = *(uint16_t*)((X[0] + (((int64_t)(int32_t)((uint32_t)X[19])) << 1)));
    if (((((uint32_t)X[0]) >> 11) & 1) != 0) goto loc_15fb0;
    X[0] = (uint32_t)(((uint32_t)X[19]) - 43);
    SET_FLAGS_SUB32(((uint32_t)X[0]), 58, ((uint32_t)X[0]) - (58));
    if (COND_hi()) goto loc_1602c;
    X[0] = (uint64_t)(X[22] >> (X[0] & 63));
    if (((((uint32_t)X[0]) >> 0) & 1) == 0) goto loc_1602c;
loc_15fb0:
    X[0] = *(uint64_t*)((SP + 96));
    X[1] = (uint64_t)(X[0] + 1);
    *(uint64_t*)((SP + 96)) = X[1];
    *(uint8_t*)(X[0]) = (uint8_t)X[19];
loc_15fc0:
    fn_150f0();
    X[19] = (uint32_t)(((uint32_t)X[0]));
    X[2] = *(uint64_t*)((SP + 96));
    if (((uint32_t)X[0]) == 0) goto loc_16038;
    X[1] = *(uint64_t*)((SP + 88));
    X[0] = (int64_t)*(int32_t*)((SP + 84));
    X[2] = (uint64_t)(X[2] - X[1]);
    SET_FLAGS_SUB64(X[2], X[0], X[2] - (X[0]));
    if (COND_lt()) goto loc_15f90;
    X[2] = (uint32_t)(((uint32_t)X[2]) + 2);
    X[5] = (uint64_t)(X[23]);
    X[4] = (uint64_t)(X[25]);
    X[1] = (uint64_t)(X[24]);
    X[0] = (uint64_t)(SP + 88);
    X[3] = (uint32_t)(100);
    fn_ee30();
    if (((uint32_t)X[0]) != 0) goto loc_15f90;
    X[1] = *(uint64_t*)((SP + 88));
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 3872);
    fn_c6a0();
loc_16014:
    X[25] = *(uint64_t*)((SP + 64));
    X[26] = *(uint64_t*)(((SP + 64)) + 8);
    X[0] = (uint32_t)(((uint32_t)X[19]));
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 112;
    return;
loc_1602c:
    X[0] = (uint32_t)(((uint32_t)X[19]));
    fn_15240();
    X[2] = *(uint64_t*)((SP + 96));
loc_16038:
    *(uint8_t*)(X[2]) = 0;
    X[1] = (uint64_t)(SP + 104);
    X[0] = *(uint64_t*)((SP + 88));
    fn_plt_strtod();
    X[1] = *(uint64_t*)((SP + 88));
    X[0] = *(uint64_t*)((SP + 104));
    SET_FLAGS_SUB64(X[0], X[1], X[0] - (X[1]));
    if (COND_eq()) goto loc_1606c;
    fn_15d28();
    X[19] = (uint32_t)(48);
    X[0] = *(uint64_t*)((SP + 104));
    *(uint8_t*)(X[0]) = 0;
    goto loc_15f40;
loc_1606c:
    *(uint8_t*)((X[0] + 1)) = 0;
    X[1] = *(uint64_t*)((SP + 88));
    X[0] = *(uint64_t*)((SP + 104));
    X[19] = *(uint8_t*)(X[1]);
    X[0] = (uint64_t)(X[0] + 1);
    fn_15d28();
    goto loc_15f40;
loc_16088:
    X[1] = *(uint64_t*)((SP + 88));
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 3840);
    fn_c6a0();
    /* nop */
    /* nop */
}

/* Function yylex at 0x160a0 */
void fn_160a0(void) {
    SP += -64;
    *(uint64_t*)(SP) = X[29];
    *(uint64_t*)((SP) + 8) = X[30];
    X[29] = (uint64_t)(SP);
    *(uint64_t*)((SP + 16)) = X[19];
    *(uint64_t*)(((SP + 16)) + 8) = X[20];
    *(uint64_t*)((SP + 32)) = X[21];
    *(uint64_t*)(((SP + 32)) + 8) = X[22];
    X[22] = (uint64_t)(0x41000);
    X[19] = (uint64_t)(X[22] + 432);
    X[0] = *(uint64_t*)((X[19] + 440));
    if (X[0] == 0) goto loc_161e4;
loc_160c0:
    X[0] = (uint64_t)(X[22] + 432);
    X[1] = *(uint8_t*)((X[0] + 448));
    if (((((uint32_t)X[1]) >> 0) & 1) != 0) goto loc_16198;
    X[0] = *(uint8_t*)((X[22] + 432));
    if (((((uint32_t)X[0]) >> 0) & 1) != 0) goto loc_16204;
    X[21] = (uint64_t)(0x3f000);
    X[21] = *(uint64_t*)((X[21] + 3936));
loc_160dc:
    fn_15de0();
    X[19] = (uint32_t)(((uint32_t)X[0]));
    if (((uint32_t)X[0]) == 0) goto loc_16144;
    fn_plt___ctype_b_loc();
    X[20] = (uint64_t)(X[0]);
    X[0] = *(uint64_t*)(X[0]);
    SET_FLAGS_SUB32(((uint32_t)X[19]), 95, ((uint32_t)X[19]) - (95));
    X[0] = *(uint16_t*)((X[0] + (((int64_t)(int32_t)((uint32_t)X[19])) << 1)));
    X[1] = (uint32_t)(((uint32_t)X[0]) & 1024);
    if (COND_ne()) SET_FLAGS_SUB32(((uint32_t)X[1]), 0, ((uint32_t)X[1]) - (0));
    else { flag_N = (0 >> 3)&1; flag_Z = (0 >> 2)&1; flag_C = (0 >> 1)&1; flag_V = 0&1; }
    if (COND_ne()) goto loc_1680c;
    if (((((uint32_t)X[0]) >> 11) & 1) != 0) goto loc_16824;
    X[0] = (uint32_t)(((uint32_t)X[19]) - 9);
    *(uint32_t*)(X[21]) = (uint32_t)X[19];
    SET_FLAGS_SUB32(((uint32_t)X[0]), 117, ((uint32_t)X[0]) - (117));
    if (COND_ls()) goto loc_16158;
loc_1611c:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) == 0) goto loc_16144;
    X[0] = (uint32_t)(((uint32_t)X[19]));
loc_16130:
    fn_a220();
    X[1] = (uint64_t)(X[0]);
    X[2] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[2] + 3520);
    fn_plt_printf();
loc_16144:
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[0] = (uint32_t)(((uint32_t)X[19]));
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    return;
loc_16158:
    X[1] = (uint64_t)(0x1e000);
    X[1] = (uint64_t)(X[1] + 1392);
    X[1] = *(uint16_t*)((X[1] + (((uint64_t)(uint32_t)((uint32_t)X[0])) << 1)));
    X[0] = (uint64_t)(0x16170);
    X[1] = (uint64_t)(X[0] + (((int64_t)(int16_t)((uint32_t)X[1])) << 2));
    switch ((uint32_t)X[0]) {
        case 0: goto loc_160dc;
        case 1: goto loc_16390;
        case 2: goto loc_1611c;
        case 3: goto loc_1611c;
        case 4: goto loc_160dc;
        case 5: goto loc_1611c;
        case 6: goto loc_1611c;
        case 7: goto loc_1611c;
        case 8: goto loc_1611c;
        case 9: goto loc_1611c;
        case 10: goto loc_1611c;
        case 11: goto loc_1611c;
        case 12: goto loc_1611c;
        case 13: goto loc_1611c;
        case 14: goto loc_1611c;
        case 15: goto loc_1611c;
        case 16: goto loc_1611c;
        case 17: goto loc_1611c;
        case 18: goto loc_1611c;
        case 19: goto loc_1611c;
        case 20: goto loc_1611c;
        case 21: goto loc_1611c;
        case 22: goto loc_1611c;
        case 23: goto loc_160dc;
        case 24: goto loc_1648c;
        case 25: goto loc_16330;
        case 26: goto loc_16174;
        case 27: goto loc_16430;
        case 28: goto loc_163d8;
        case 29: goto loc_16404;
        case 30: goto loc_1611c;
        case 31: goto loc_1633c;
        case 32: goto loc_16364;
        case 33: goto loc_16214;
        case 34: goto loc_166cc;
        case 35: goto loc_1611c;
        case 36: goto loc_1670c;
        case 37: goto loc_1611c;
        case 38: goto loc_1674c;
        case 39: goto loc_1611c;
        case 40: goto loc_1611c;
        case 41: goto loc_1611c;
        case 42: goto loc_1611c;
        case 43: goto loc_1611c;
        case 44: goto loc_1611c;
        case 45: goto loc_1611c;
        case 46: goto loc_1611c;
        case 47: goto loc_1611c;
        case 48: goto loc_1611c;
        case 49: goto loc_1611c;
        case 50: goto loc_1629c;
        case 51: goto loc_16574;
        case 52: goto loc_165c4;
        case 53: goto loc_16640;
        case 54: goto loc_1611c;
        case 55: goto loc_1611c;
        case 56: goto loc_1611c;
        case 57: goto loc_1611c;
        case 58: goto loc_1611c;
        case 59: goto loc_1611c;
        case 60: goto loc_1611c;
        case 61: goto loc_1611c;
        case 62: goto loc_1611c;
        case 63: goto loc_1611c;
        case 64: goto loc_1611c;
        case 65: goto loc_1611c;
        case 66: goto loc_1611c;
        case 67: goto loc_1611c;
        case 68: goto loc_1611c;
        case 69: goto loc_1611c;
        case 70: goto loc_1611c;
        case 71: goto loc_1611c;
        case 72: goto loc_1611c;
        case 73: goto loc_1611c;
        case 74: goto loc_1611c;
        case 75: goto loc_1611c;
        case 76: goto loc_1611c;
        case 77: goto loc_1611c;
        case 78: goto loc_1611c;
        case 79: goto loc_1611c;
        case 80: goto loc_1611c;
        case 81: goto loc_1611c;
        case 82: goto loc_166a4;
        case 83: goto loc_1678c;
        case 84: goto loc_16304;
        case 85: goto loc_16240;
        case 86: goto loc_1611c;
        case 87: goto loc_1611c;
        case 88: goto loc_1611c;
        case 89: goto loc_1611c;
        case 90: goto loc_1611c;
        case 91: goto loc_1611c;
        case 92: goto loc_1611c;
        case 93: goto loc_1611c;
        case 94: goto loc_1611c;
        case 95: goto loc_1611c;
        case 96: goto loc_1611c;
        case 97: goto loc_1611c;
        case 98: goto loc_1611c;
        case 99: goto loc_1611c;
        case 100: goto loc_1611c;
        case 101: goto loc_1611c;
        case 102: goto loc_1611c;
        case 103: goto loc_1611c;
        case 104: goto loc_1611c;
        case 105: goto loc_1611c;
        case 106: goto loc_1611c;
        case 107: goto loc_1611c;
        case 108: goto loc_1611c;
        case 109: goto loc_1611c;
        case 110: goto loc_1611c;
        case 111: goto loc_1611c;
        case 112: goto loc_1611c;
        case 113: goto loc_1611c;
        case 114: goto loc_16764;
        case 115: goto loc_16548;
        case 116: goto loc_162b4;
        case 117: goto loc_164ec;
        default: return;
    }
loc_16170:
    if (((uint32_t)X[0]) == 0) goto loc_16180;
loc_16174:
    fn_150f0();
    SET_FLAGS_SUB32(((uint32_t)X[0]), 10, ((uint32_t)X[0]) - (10));
    if (COND_ne()) goto loc_16170;
loc_16180:
    fn_15240();
    X[1] = (uint64_t)(0x40000);
    X[0] = *(uint32_t*)((X[1] + 2016));
    X[0] = (uint32_t)(((uint32_t)X[0]) + 1);
    *(uint32_t*)((X[1] + 2016)) = (uint32_t)X[0];
    goto loc_160dc;
loc_16198:
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3712));
    *(uint8_t*)((X[0] + 448)) = 0;
    X[0] = *(uint32_t*)(X[1]);
    if (((uint32_t)X[0]) != 0) goto loc_161c4;
    X[19] = (uint32_t)(125);
loc_161b0:
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[0] = (uint32_t)(((uint32_t)X[19]));
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    return;
loc_161c4:
    X[0] = (uint32_t)(125);
    fn_a220();
    X[2] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[0]);
    X[19] = (uint32_t)(125);
    X[0] = (uint64_t)(X[2] + 3520);
    fn_plt_printf();
    goto loc_161b0;
loc_161e4:
    X[0] = (uint64_t)(0x40000);
    X[0] = (int64_t)*(int32_t*)((X[0] + 2028));
    fn_plt_malloc();
    *(uint64_t*)((X[19] + 440)) = X[0];
    if (X[0] != 0) goto loc_160c0;
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 3912);
    fn_c6a0();
loc_16204:
    *(uint8_t*)((X[22] + 432)) = 0;
    X[19] = (uint32_t)(338);
    fn_15b24();
    goto loc_16144;
loc_16214:
    fn_150f0();
    X[20] = (uint32_t)(((uint32_t)X[0]));
    fn_15240();
    SET_FLAGS_SUB32(((uint32_t)X[20]), 61, ((uint32_t)X[20]) - (61));
    if (COND_eq()) goto loc_16c60;
    fn_150f0();
    X[20] = (uint32_t)(((uint32_t)X[0]));
    fn_15240();
    SET_FLAGS_SUB32(((uint32_t)X[20]), 42, ((uint32_t)X[20]) - (42));
    if (COND_ne()) goto loc_168bc;
    fn_150f0();
loc_16240:
    fn_150f0();
    X[19] = (uint32_t)(((uint32_t)X[0]));
    fn_15240();
    SET_FLAGS_SUB32(((uint32_t)X[19]), 61, ((uint32_t)X[19]) - (61));
    if (COND_eq()) goto loc_165f8;
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) != 0) goto loc_1626c;
    X[19] = (uint32_t)(348);
    goto loc_16144;
loc_1626c:
    X[0] = (uint32_t)(348);
    fn_a220();
    X[2] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[0]);
    X[19] = (uint32_t)(348);
    X[0] = (uint64_t)(X[2] + 3520);
    fn_plt_printf();
    goto loc_16144;
loc_1628c:
    if (((uint32_t)X[0]) != 0) goto loc_167d0;
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 3944);
    fn_c380();
loc_1629c:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) != 0) goto loc_162e4;
loc_162ac:
    X[19] = (uint32_t)(59);
    goto loc_16144;
loc_162b4:
    X[1] = (uint64_t)(X[22] + 432);
    X[0] = *(uint32_t*)((X[1] + 452));
    X[0] = (uint32_t)(((uint32_t)X[0]) - 1);
    *(uint32_t*)((X[1] + 452)) = (uint32_t)X[0];
    if (((((uint32_t)X[0]) >> 31) & 1) != 0) goto loc_1699c;
loc_162c8:
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3712));
    X[0] = (uint64_t)(X[22] + 432);
    X[2] = (uint32_t)(1);
    X[1] = *(uint32_t*)(X[1]);
    *(uint8_t*)((X[0] + 448)) = (uint8_t)X[2];
    if (((uint32_t)X[1]) == 0) goto loc_162ac;
loc_162e4:
    X[0] = (uint32_t)(59);
    fn_a220();
    X[2] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[0]);
    X[19] = (uint32_t)(59);
    X[0] = (uint64_t)(X[2] + 3520);
    fn_plt_printf();
    goto loc_16144;
loc_16304:
    X[0] = (uint64_t)(X[22] + 432);
    X[1] = *(uint32_t*)((X[0] + 456));
    X[1] = (uint32_t)(((uint32_t)X[1]) - 1);
    *(uint32_t*)((X[0] + 456)) = (uint32_t)X[1];
    if (((((uint32_t)X[1]) >> 31) & 1) != 0) goto loc_169ac;
loc_16318:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) == 0) goto loc_16144;
    X[0] = (uint32_t)(93);
    goto loc_16130;
loc_16330:
    X[19] = (uint32_t)(337);
    fn_155e0();
    goto loc_16144;
loc_1633c:
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3712));
    X[0] = (uint64_t)(X[22] + 432);
    X[2] = *(uint32_t*)(X[1]);
    X[1] = *(uint32_t*)((X[0] + 460));
    X[1] = (uint32_t)(((uint32_t)X[1]) + 1);
    *(uint32_t*)((X[0] + 460)) = (uint32_t)X[1];
    X[0] = (uint32_t)(40);
    if (((uint32_t)X[2]) == 0) goto loc_16144;
    goto loc_16130;
loc_16364:
    X[0] = (uint64_t)(X[22] + 432);
    X[1] = *(uint32_t*)((X[0] + 460));
    X[1] = (uint32_t)(((uint32_t)X[1]) - 1);
    *(uint32_t*)((X[0] + 460)) = (uint32_t)X[1];
    if (((((uint32_t)X[1]) >> 31) & 1) != 0) goto loc_1698c;
loc_16378:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) == 0) goto loc_16144;
    X[0] = (uint32_t)(41);
    goto loc_16130;
loc_16390:
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3712));
    X[2] = (uint64_t)(0x40000);
    X[0] = *(uint32_t*)((X[2] + 2016));
    X[1] = *(uint32_t*)(X[1]);
    X[0] = (uint32_t)(((uint32_t)X[0]) + 1);
    *(uint32_t*)((X[2] + 2016)) = (uint32_t)X[0];
    if (((uint32_t)X[1]) != 0) goto loc_163b8;
    X[19] = (uint32_t)(264);
    goto loc_16144;
loc_163b8:
    X[0] = (uint32_t)(264);
    fn_a220();
    X[2] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[0]);
    X[19] = (uint32_t)(264);
    X[0] = (uint64_t)(X[2] + 3520);
    fn_plt_printf();
    goto loc_16144;
loc_163d8:
    fn_150f0();
    X[20] = (uint32_t)(((uint32_t)X[0]));
    fn_15240();
    SET_FLAGS_SUB32(((uint32_t)X[20]), 61, ((uint32_t)X[20]) - (61));
    if (COND_eq()) goto loc_16a34;
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) == 0) goto loc_16144;
    X[0] = (uint32_t)(37);
    goto loc_16130;
loc_16404:
    fn_150f0();
    X[20] = (uint32_t)(((uint32_t)X[0]));
    fn_15240();
    SET_FLAGS_SUB32(((uint32_t)X[20]), 38, ((uint32_t)X[20]) - (38));
    if (COND_eq()) goto loc_169bc;
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) == 0) goto loc_16144;
    X[0] = (uint32_t)(38);
    goto loc_16130;
loc_16430:
    fn_15de0();
    X[1] = *(uint64_t*)(X[20]);
    X[1] = *(uint16_t*)((X[1] + (((int64_t)(int32_t)((uint32_t)X[0])) << 1)));
    if (((((uint32_t)X[1]) >> 10) & 1) == 0) goto loc_1628c;
    X[0] = (uint64_t)(X[22] + 432);
    X[0] = *(uint64_t*)((X[0] + 440));
    X[1] = *(uint8_t*)(X[0]);
    SET_FLAGS_SUB32(((uint32_t)X[1]), 78, ((uint32_t)X[1]) - (78));
    if (COND_ne()) goto loc_168d4;
    X[1] = *(uint8_t*)((X[0] + 1));
    SET_FLAGS_SUB32(((uint32_t)X[1]), 70, ((uint32_t)X[1]) - (70));
    if (COND_ne()) goto loc_168d4;
    X[0] = *(uint8_t*)((X[0] + 2));
    if (((uint32_t)X[0]) != 0) goto loc_168d4;
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 3936);
    fn_15d28();
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) != 0) goto loc_167ec;
loc_16484:
    X[19] = (uint32_t)(351);
    goto loc_16144;
loc_1648c:
    fn_150f0();
    X[19] = (uint32_t)(((uint32_t)X[0]));
    fn_15240();
    SET_FLAGS_SUB32(((uint32_t)X[19]), 61, ((uint32_t)X[19]) - (61));
    if (COND_eq()) goto loc_16ba0;
    fn_150f0();
    X[19] = (uint32_t)(((uint32_t)X[0]));
    fn_15240();
    SET_FLAGS_SUB32(((uint32_t)X[19]), 126, ((uint32_t)X[19]) - (126));
    if (COND_eq()) goto loc_1650c;
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) != 0) goto loc_164cc;
    X[19] = (uint32_t)(345);
    goto loc_16144;
loc_164cc:
    X[0] = (uint32_t)(345);
    fn_a220();
    X[2] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[0]);
    X[19] = (uint32_t)(345);
    X[0] = (uint64_t)(X[2] + 3520);
    fn_plt_printf();
    goto loc_16144;
loc_164ec:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[1] = (uint32_t)(266);
    *(uint32_t*)(X[21]) = (uint32_t)X[1];
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) != 0) goto loc_16528;
loc_16504:
    X[19] = (uint32_t)(268);
    goto loc_16144;
loc_1650c:
    fn_150f0();
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[1] = (uint32_t)(267);
    *(uint32_t*)(X[21]) = (uint32_t)X[1];
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) == 0) goto loc_16504;
loc_16528:
    X[0] = (uint32_t)(268);
    fn_a220();
    X[2] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[0]);
    X[19] = (uint32_t)(268);
    X[0] = (uint64_t)(X[2] + 3520);
    fn_plt_printf();
    goto loc_16144;
loc_16548:
    fn_150f0();
    X[20] = (uint32_t)(((uint32_t)X[0]));
    fn_15240();
    SET_FLAGS_SUB32(((uint32_t)X[20]), 124, ((uint32_t)X[20]) - (124));
    if (COND_eq()) goto loc_169f8;
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) == 0) goto loc_16144;
    X[0] = (uint32_t)(124);
    goto loc_16130;
loc_16574:
    fn_150f0();
    X[19] = (uint32_t)(((uint32_t)X[0]));
    fn_15240();
    SET_FLAGS_SUB32(((uint32_t)X[19]), 61, ((uint32_t)X[19]) - (61));
    if (COND_eq()) goto loc_16a98;
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3712));
    X[0] = (uint32_t)(288);
    *(uint32_t*)(X[21]) = (uint32_t)X[0];
    X[1] = *(uint32_t*)(X[1]);
    if (((uint32_t)X[1]) != 0) goto loc_165a8;
    X[19] = (uint32_t)(288);
    goto loc_16144;
loc_165a8:
    fn_a220();
    X[19] = (uint32_t)(288);
    X[2] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[2] + 3520);
    fn_plt_printf();
    goto loc_16144;
loc_165c4:
    fn_150f0();
    X[19] = (uint32_t)(((uint32_t)X[0]));
    fn_15240();
    SET_FLAGS_SUB32(((uint32_t)X[19]), 61, ((uint32_t)X[19]) - (61));
    if (COND_eq()) goto loc_16a58;
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[1] = (uint32_t)(314);
    *(uint32_t*)(X[21]) = (uint32_t)X[1];
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) != 0) goto loc_16620;
loc_165f0:
    X[19] = (uint32_t)(315);
    goto loc_16144;
loc_165f8:
    fn_150f0();
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[1] = (uint32_t)(321);
    *(uint32_t*)(X[21]) = (uint32_t)X[1];
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) == 0) goto loc_165f0;
    /* nop */
    /* nop */
    /* nop */
loc_16620:
    X[0] = (uint32_t)(315);
    fn_a220();
    X[2] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[0]);
    X[19] = (uint32_t)(315);
    X[0] = (uint64_t)(X[2] + 3520);
    fn_plt_printf();
    goto loc_16144;
loc_16640:
    fn_150f0();
    X[19] = (uint32_t)(((uint32_t)X[0]));
    fn_15240();
    SET_FLAGS_SUB32(((uint32_t)X[19]), 61, ((uint32_t)X[19]) - (61));
    if (COND_eq()) goto loc_16be0;
    fn_150f0();
    X[19] = (uint32_t)(((uint32_t)X[0]));
    fn_15240();
    SET_FLAGS_SUB32(((uint32_t)X[19]), 62, ((uint32_t)X[19]) - (62));
    if (COND_eq()) goto loc_16afc;
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3712));
    X[0] = (uint32_t)(286);
    *(uint32_t*)(X[21]) = (uint32_t)X[0];
    X[1] = *(uint32_t*)(X[1]);
    if (((uint32_t)X[1]) != 0) goto loc_16688;
    X[19] = (uint32_t)(286);
    goto loc_16144;
loc_16688:
    fn_a220();
    X[19] = (uint32_t)(286);
    X[2] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[2] + 3520);
    fn_plt_printf();
    goto loc_16144;
loc_166a4:
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3712));
    X[0] = (uint64_t)(X[22] + 432);
    X[2] = *(uint32_t*)(X[1]);
    X[1] = *(uint32_t*)((X[0] + 456));
    X[1] = (uint32_t)(((uint32_t)X[1]) + 1);
    *(uint32_t*)((X[0] + 456)) = (uint32_t)X[1];
    X[0] = (uint32_t)(91);
    if (((uint32_t)X[2]) == 0) goto loc_16144;
    goto loc_16130;
loc_166cc:
    fn_150f0();
    X[20] = (uint32_t)(((uint32_t)X[0]));
    fn_15240();
    SET_FLAGS_SUB32(((uint32_t)X[20]), 43, ((uint32_t)X[20]) - (43));
    if (COND_eq()) goto loc_16c20;
    fn_150f0();
    X[20] = (uint32_t)(((uint32_t)X[0]));
    fn_15240();
    SET_FLAGS_SUB32(((uint32_t)X[20]), 61, ((uint32_t)X[20]) - (61));
    if (COND_eq()) goto loc_16b3c;
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) == 0) goto loc_16144;
    X[0] = (uint32_t)(43);
    goto loc_16130;
loc_1670c:
    fn_150f0();
    X[20] = (uint32_t)(((uint32_t)X[0]));
    fn_15240();
    SET_FLAGS_SUB32(((uint32_t)X[20]), 45, ((uint32_t)X[20]) - (45));
    if (COND_eq()) goto loc_16b60;
    fn_150f0();
    X[20] = (uint32_t)(((uint32_t)X[0]));
    fn_15240();
    SET_FLAGS_SUB32(((uint32_t)X[20]), 61, ((uint32_t)X[20]) - (61));
    if (COND_eq()) goto loc_16ad8;
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) == 0) goto loc_16144;
    X[0] = (uint32_t)(45);
    goto loc_16130;
loc_1674c:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) == 0) goto loc_16144;
    X[0] = (uint32_t)(47);
    goto loc_16130;
loc_16764:
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3712));
    X[0] = (uint64_t)(X[22] + 432);
    X[2] = *(uint32_t*)(X[1]);
    X[1] = *(uint32_t*)((X[0] + 452));
    X[1] = (uint32_t)(((uint32_t)X[1]) + 1);
    *(uint32_t*)((X[0] + 452)) = (uint32_t)X[1];
    X[0] = (uint32_t)(123);
    if (((uint32_t)X[2]) == 0) goto loc_16144;
    goto loc_16130;
loc_1678c:
    fn_150f0();
    X[20] = (uint32_t)(((uint32_t)X[0]));
    fn_15240();
    SET_FLAGS_SUB32(((uint32_t)X[20]), 10, ((uint32_t)X[20]) - (10));
    if (COND_eq()) goto loc_167b8;
    fn_150f0();
    X[20] = (uint32_t)(((uint32_t)X[0]));
    fn_15240();
    SET_FLAGS_SUB32(((uint32_t)X[20]), 13, ((uint32_t)X[20]) - (13));
    if (COND_ne()) goto loc_16c84;
    fn_150f0();
loc_167b8:
    fn_150f0();
    X[1] = (uint64_t)(0x40000);
    X[0] = *(uint32_t*)((X[1] + 2016));
    X[0] = (uint32_t)(((uint32_t)X[0]) + 1);
    *(uint32_t*)((X[1] + 2016)) = (uint32_t)X[0];
    goto loc_160dc;
loc_167d0:
    X[0] = (uint64_t)(X[22] + 432);
    X[0] = *(uint64_t*)((X[0] + 440));
    fn_15d28();
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) == 0) goto loc_16484;
loc_167ec:
    X[0] = (uint32_t)(351);
    fn_a220();
    X[2] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[0]);
    X[19] = (uint32_t)(351);
    X[0] = (uint64_t)(X[2] + 3520);
    fn_plt_printf();
    goto loc_16144;
loc_1680c:
    X[0] = (uint64_t)(X[22] + 432);
    X[19] = *(uint64_t*)((SP + 16));
    X[20] = *(uint64_t*)(((SP + 16)) + 8);
    X[0] = *(uint64_t*)((X[0] + 440));
    X[21] = *(uint64_t*)((SP + 32));
    X[22] = *(uint64_t*)(((SP + 32)) + 8);
    X[29] = *(uint64_t*)(SP);
    X[30] = *(uint64_t*)((SP) + 8);
    SP += 64;
    fn_152c0(); return;
loc_16824:
    X[22] = (uint64_t)(X[22] + 432);
    X[0] = *(uint64_t*)((X[22] + 440));
    fn_b900();
    X[19] = (uint64_t)(X[0]);
    X[3] = (uint64_t)(SP + 56);
    X[2] = (uint64_t)(0);
    X[1] = (uint32_t)(0);
    fn_da60();
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3672));
    X[2] = (uint32_t)(((uint32_t)X[0]));
    X[0] = *(uint64_t*)((X[22] + 440));
    X[3] = *(uint64_t*)(X[1]);
    if (((((uint32_t)X[2]) >> 0) & 1) == 0) goto loc_16974;
    memcpy(&D[0], (void*)((SP + 56)), 8);
    X[2] = (uint32_t)(9);
    X[1] = (uint64_t)(X[19]);
    fn_a684();
    X[2] = (uint64_t)(X[0]);
loc_16870:
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3936));
    X[0] = (uint64_t)(X[19]);
    *(uint64_t*)(X[1]) = X[2];
    fn_plt_free();
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) != 0) goto loc_1689c;
    X[19] = (uint32_t)(336);
    goto loc_16144;
loc_1689c:
    X[0] = (uint32_t)(336);
    fn_a220();
    X[2] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[0]);
    X[19] = (uint32_t)(336);
    X[0] = (uint64_t)(X[2] + 3520);
    fn_plt_printf();
    goto loc_16144;
loc_168bc:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) == 0) goto loc_16144;
    X[0] = (uint32_t)(42);
    goto loc_16130;
loc_168d4:
    fn_150f0();
    X[19] = (uint32_t)(((uint32_t)X[0]));
    fn_15240();
    SET_FLAGS_SUB32(((uint32_t)X[19]), 40, ((uint32_t)X[19]) - (40));
    X[0] = (uint32_t)(91);
    if (COND_ne()) SET_FLAGS_SUB32(((uint32_t)X[19]), ((uint32_t)X[0]), ((uint32_t)X[19]) - (((uint32_t)X[0])));
    else { flag_N = (4 >> 3)&1; flag_Z = (4 >> 2)&1; flag_C = (4 >> 1)&1; flag_V = 4&1; }
    if (COND_eq()) goto loc_167d0;
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3944));
    X[0] = *(uint8_t*)(X[0]);
    if (((((uint32_t)X[0]) >> 0) & 1) == 0) goto loc_16910;
    X[0] = (uint64_t)(X[22] + 432);
    X[0] = *(uint64_t*)((X[0] + 440));
    fn_a170();
    if (((((uint32_t)X[0]) >> 31) & 1) == 0) goto loc_167d0;
loc_16910:
    X[3] = (uint64_t)(0x3f000);
    X[3] = *(uint64_t*)((X[3] + 3672));
    X[0] = (uint64_t)(X[22] + 432);
    D[0] = (double)0;
    X[1] = (uint64_t)(0x17000);
    X[2] = (uint32_t)(3);
    X[1] = (uint64_t)(X[1] + 4088);
    X[3] = *(uint64_t*)(X[3]);
    X[0] = *(uint64_t*)((X[0] + 440));
    fn_a684();
    *(uint64_t*)(X[21]) = X[0];
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3712));
    X[0] = *(uint32_t*)(X[1]);
    if (((uint32_t)X[0]) != 0) goto loc_16954;
    X[19] = (uint32_t)(333);
    goto loc_16144;
loc_16954:
    X[0] = (uint32_t)(333);
    fn_a220();
    X[2] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[0]);
    X[19] = (uint32_t)(333);
    X[0] = (uint64_t)(X[2] + 3520);
    fn_plt_printf();
    goto loc_16144;
loc_16974:
    D[0] = (double)0;
    X[2] = (uint32_t)(2);
    X[1] = (uint64_t)(X[19]);
    fn_a684();
    X[2] = (uint64_t)(X[0]);
    goto loc_16870;
loc_1698c:
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 3992);
    fn_c380();
    goto loc_16378;
loc_1699c:
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 3976);
    fn_c380();
    goto loc_162c8;
loc_169ac:
    X[0] = (uint64_t)(0x18000);
    X[0] = (uint64_t)(X[0] + 3984);
    fn_c380();
    goto loc_16318;
loc_169bc:
    fn_150f0();
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) != 0) goto loc_169d8;
    X[19] = (uint32_t)(281);
    goto loc_16144;
loc_169d8:
    X[0] = (uint32_t)(281);
    fn_a220();
    X[2] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[0]);
    X[19] = (uint32_t)(281);
    X[0] = (uint64_t)(X[2] + 3520);
    fn_plt_printf();
    goto loc_16144;
loc_169f8:
    fn_150f0();
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) != 0) goto loc_16a14;
    X[19] = (uint32_t)(282);
    goto loc_16144;
loc_16a14:
    X[0] = (uint32_t)(282);
    fn_a220();
    X[2] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[0]);
    X[19] = (uint32_t)(282);
    X[0] = (uint64_t)(X[2] + 3520);
    fn_plt_printf();
    goto loc_16144;
loc_16a34:
    fn_150f0();
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[1] = (uint32_t)(320);
    *(uint32_t*)(X[21]) = (uint32_t)X[1];
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) != 0) goto loc_16620;
    X[19] = (uint32_t)(315);
    goto loc_16144;
loc_16a58:
    fn_150f0();
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3712));
    X[0] = (uint32_t)(284);
    *(uint32_t*)(X[21]) = (uint32_t)X[0];
    X[1] = *(uint32_t*)(X[1]);
    if (((uint32_t)X[1]) != 0) goto loc_16a7c;
    X[19] = (uint32_t)(284);
    goto loc_16144;
loc_16a7c:
    fn_a220();
    X[19] = (uint32_t)(284);
    X[2] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[2] + 3520);
    fn_plt_printf();
    goto loc_16144;
loc_16a98:
    fn_150f0();
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3712));
    X[0] = (uint32_t)(287);
    *(uint32_t*)(X[21]) = (uint32_t)X[0];
    X[1] = *(uint32_t*)(X[1]);
    if (((uint32_t)X[1]) != 0) goto loc_16abc;
    X[19] = (uint32_t)(287);
    goto loc_16144;
loc_16abc:
    fn_a220();
    X[19] = (uint32_t)(287);
    X[2] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[2] + 3520);
    fn_plt_printf();
    goto loc_16144;
loc_16ad8:
    fn_150f0();
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[1] = (uint32_t)(317);
    *(uint32_t*)(X[21]) = (uint32_t)X[1];
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) != 0) goto loc_16620;
    X[19] = (uint32_t)(315);
    goto loc_16144;
loc_16afc:
    fn_150f0();
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3712));
    X[0] = (uint32_t)(283);
    *(uint32_t*)(X[21]) = (uint32_t)X[0];
    X[1] = *(uint32_t*)(X[1]);
    if (((uint32_t)X[1]) != 0) goto loc_16b20;
    X[19] = (uint32_t)(283);
    goto loc_16144;
loc_16b20:
    fn_a220();
    X[19] = (uint32_t)(283);
    X[2] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[2] + 3520);
    fn_plt_printf();
    goto loc_16144;
loc_16b3c:
    fn_150f0();
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[1] = (uint32_t)(316);
    *(uint32_t*)(X[21]) = (uint32_t)X[1];
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) != 0) goto loc_16620;
    X[19] = (uint32_t)(315);
    goto loc_16144;
loc_16b60:
    fn_150f0();
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3712));
    X[0] = (uint32_t)(349);
    *(uint32_t*)(X[21]) = (uint32_t)X[0];
    X[1] = *(uint32_t*)(X[1]);
    if (((uint32_t)X[1]) != 0) goto loc_16b84;
    X[19] = (uint32_t)(349);
    goto loc_16144;
loc_16b84:
    fn_a220();
    X[19] = (uint32_t)(349);
    X[2] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[2] + 3520);
    fn_plt_printf();
    goto loc_16144;
loc_16ba0:
    fn_150f0();
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3712));
    X[0] = (uint32_t)(289);
    *(uint32_t*)(X[21]) = (uint32_t)X[0];
    X[1] = *(uint32_t*)(X[1]);
    if (((uint32_t)X[1]) != 0) goto loc_16bc4;
    X[19] = (uint32_t)(289);
    goto loc_16144;
loc_16bc4:
    fn_a220();
    X[19] = (uint32_t)(289);
    X[2] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[2] + 3520);
    fn_plt_printf();
    goto loc_16144;
loc_16be0:
    fn_150f0();
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3712));
    X[0] = (uint32_t)(285);
    *(uint32_t*)(X[21]) = (uint32_t)X[0];
    X[1] = *(uint32_t*)(X[1]);
    if (((uint32_t)X[1]) != 0) goto loc_16c04;
    X[19] = (uint32_t)(285);
    goto loc_16144;
loc_16c04:
    fn_a220();
    X[19] = (uint32_t)(285);
    X[2] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[2] + 3520);
    fn_plt_printf();
    goto loc_16144;
loc_16c20:
    fn_150f0();
    X[1] = (uint64_t)(0x3f000);
    X[1] = *(uint64_t*)((X[1] + 3712));
    X[0] = (uint32_t)(350);
    *(uint32_t*)(X[21]) = (uint32_t)X[0];
    X[1] = *(uint32_t*)(X[1]);
    if (((uint32_t)X[1]) != 0) goto loc_16c44;
    X[19] = (uint32_t)(350);
    goto loc_16144;
loc_16c44:
    fn_a220();
    X[19] = (uint32_t)(350);
    X[2] = (uint64_t)(0x18000);
    X[1] = (uint64_t)(X[0]);
    X[0] = (uint64_t)(X[2] + 3520);
    fn_plt_printf();
    goto loc_16144;
loc_16c60:
    fn_150f0();
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[1] = (uint32_t)(318);
    *(uint32_t*)(X[21]) = (uint32_t)X[1];
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) != 0) goto loc_16620;
    X[19] = (uint32_t)(315);
    goto loc_16144;
loc_16c84:
    X[0] = (uint64_t)(0x3f000);
    X[0] = *(uint64_t*)((X[0] + 3712));
    X[0] = *(uint32_t*)(X[0]);
    if (((uint32_t)X[0]) == 0) goto loc_16144;
    X[0] = (uint32_t)(92);
    goto loc_16130;
}
