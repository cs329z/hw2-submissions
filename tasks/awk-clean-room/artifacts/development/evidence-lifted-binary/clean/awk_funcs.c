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
