#!/usr/bin/env python3
"""Generate bomb_data.h (encoded constants for bomb.c) and answers.txt (the oracle's answers).

All answers are chosen here; every constant the bomb checks against is derived from them, so the
oracle answers are correct by construction. build.sh then compiles bomb.c and checks the binary
against answers.txt (full defuse) and against a set of wrong answers (must explode).

Usage: python3 gen.py   (writes bomb_data.h and answers.txt next to this file)
"""
from __future__ import annotations

import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
M32 = 0xFFFFFFFF
rng = random.Random(329)  # fixed seed -> reproducible bomb

# ------------------------------------------------------------------ phase 1: obfuscated string
ANSWER1 = "Every legacy system hides a second program."


def p1_key(i: int) -> int:
    return (0x5A + 7 * i) & 0xFF


P1_ENC = [ord(c) ^ p1_key(i) for i, c in enumerate(ANSWER1)]

# ------------------------------------------------------------------ phase 2: recurrence
a = [5]
for i in range(1, 6):
    a.append(a[-1] * 3 - i * i + 2)
ANSWER2 = " ".join(map(str, a))


# ------------------------------------------------------------------ phase 3: FNV-1a + jump table
def fnv1a(s: str) -> int:
    h = 0x811C9DC5
    for ch in s.encode():
        h ^= ch
        h = (h * 0x01000193) & M32
    return h


def rotl(x: int, r: int) -> int:
    r &= 31
    return ((x << r) | (x >> (32 - r))) & M32 if r else x


def p3_value(h: int) -> int:
    case = h & 7
    if case == 0:
        return (h ^ 0xDEADBEEF) & M32
    if case == 1:
        return (h * 7 + 13) & M32
    if case == 2:
        return rotl(h, 11)
    if case == 3:
        return (h >> 3) ^ (h << 5) & M32
    if case == 4:
        return (~h + 0x1337) & M32
    if case == 5:
        return (h * h) & M32
    if case == 6:
        return (h + (h >> 16)) & M32
    return (h ^ (h >> 13) ^ 0xC0FFEE) & M32


P3_WORD = "harbor"
ANSWER3 = f"{P3_WORD} {p3_value(fnv1a(P3_WORD))}"


# ------------------------------------------------------------------ phase 4: recursion
def f4(n: int) -> int:  # mirrors the C recursion (uint32 wrap-around)
    if n == 0:
        return 1
    if n == 1:
        return 3
    return (f4(n - 1) + 2 * f4(n - 2) + n % 5) & M32


P4_N = 21
P4_TARGET = f4(P4_N) % 1000003
assert [n for n in range(10, 26) if f4(n) % 1000003 == P4_TARGET] == [P4_N], "phase 4 answer not unique"
ANSWER4 = f"{P4_N} {(f4(P4_N) >> 7) ^ P4_N}"

# ------------------------------------------------------------------ phase 5: stack VM + hidden linear system (v6)
# A second, unrelated virtual machine (different from phase 6 in every respect):
#   * STACK machine: 32-bit operand stack (64 deep), 512-byte memory, 1-byte opcodes with randomly
#     permuted numbers; PUSH carries a 32-bit immediate, PUSHB an 8-bit one, JZ/JMP a 16-bit target.
#   * every code byte is XORed with p5_key(pc) = 0xA7 + 13*pc^2 + (pc >> 3)  (mod 256).
#   * the host copies the input line to mem[0..], an ENCRYPTED data table to mem[0x40..] and pushes the
#     input length; the VM program first decrypts the table itself (byte t ^= 73*t + 0x29), so the
#     coefficients never appear in clear in the binary.
# Check: 12 input bytes x_j; for each row k, sum_j A[k][j] * x_j mod 65521 == B[k] (A invertible
# mod the prime 65521, so the answer is unique); all 12 rows are OR-ed into one verdict.
P5_ANSWER = "st4ck-VM-two"
P5_N, P5_P = 12, 65521
assert len(P5_ANSWER) == P5_N


def _rank_mod(m: list[list[int]], p: int) -> int:
    m = [row[:] for row in m]
    rank = 0
    for c in range(len(m[0])):
        piv = next((r for r in range(rank, len(m)) if m[r][c] % p), None)
        if piv is None:
            continue
        m[rank], m[piv] = m[piv], m[rank]
        inv = pow(m[rank][c], -1, p)
        m[rank] = [v * inv % p for v in m[rank]]
        for r in range(len(m)):
            if r != rank and m[r][c]:
                f = m[r][c]
                m[r] = [(a - f * b) % p for a, b in zip(m[r], m[rank])]
        rank += 1
    return rank


while True:
    P5_A = [[rng.randrange(1, P5_P) for _ in range(P5_N)] for _ in range(P5_N)]
    if _rank_mod(P5_A, P5_P) == P5_N:
        break
P5_X = [ord(c) for c in P5_ANSWER]
P5_B = [sum(a * x for a, x in zip(row, P5_X)) % P5_P for row in P5_A]
P5_DATA_ADDR, P5_B_ADDR = 0x40, 0x40 + 2 * P5_N * P5_N
P5_RAW = b"".join(v.to_bytes(2, "little") for row in P5_A for v in row) + b"".join(
    v.to_bytes(2, "little") for v in P5_B)
P5_DATA = [b ^ ((73 * t + 0x29) & 0xFF) for t, b in enumerate(P5_RAW)]
VT, VV, VK, VJ, VACC = 0x1C0, 0x1C4, 0x1C8, 0x1CC, 0x1D0

S_OPS = ["PUSH", "PUSHB", "LOAD8", "LOAD16", "LOAD32", "STORE8", "STORE32", "ADD", "SUB", "MUL", "MOD",
         "XOR", "OR", "LT", "DUP", "SWAP", "DROP", "JZ", "JMP", "HALT"]
S_OPC = dict(zip(S_OPS, rng.sample(range(256), len(S_OPS))))
S_SIZE = {op: 1 for op in S_OPS} | {"PUSH": 5, "PUSHB": 2, "JZ": 3, "JMP": 3}
_s_dead: list[str] = []


def sjunk() -> str:
    """Stack-neutral filler; sometimes a jump over a dead block."""
    k = len(_s_dead)
    out = rng.choice([f"PUSH {rng.getrandbits(32)}\nDROP",
                      f"PUSH {rng.getrandbits(32)}\nDUP\nXOR\nDROP",
                      f"PUSHB {rng.randrange(256)}\nPUSH {rng.getrandbits(32)}\nMUL\nDROP"])
    if rng.random() < 0.5:
        out += f"\nJMP sk{k}\n" + "\n".join(
            rng.choice([f"PUSH {rng.getrandbits(32)}", "ADD", "SWAP", "STORE32", f"PUSHB {rng.randrange(256)}"])
            for _ in range(rng.randrange(3, 7))) + f"\nsk{k}:"
        _s_dead.append(f"sk{k}")
    return out


def var_inc(addr: int) -> str:
    return f"PUSH {addr}\nLOAD32\nPUSHB 1\nADD\nPUSH {addr}\nSTORE32"


P5_SRC = f"""
    PUSHB {P5_N}
    SUB
    JZ len_ok
    PUSHB 1
    HALT
len_ok:
{sjunk()}
    PUSHB 0
    PUSH {VT}
    STORE32
dec:
    PUSH {VT}
    LOAD32
    PUSH {len(P5_DATA)}
    LT
    JZ dec_done
    PUSH {VT}
    LOAD32
    PUSHB {P5_DATA_ADDR}
    ADD
    DUP
    LOAD8
    PUSH {VT}
    LOAD32
    PUSHB 73
    MUL
    PUSHB 41
    ADD
    XOR
    SWAP
    STORE8
{var_inc(VT)}
    JMP dec
dec_done:
{sjunk()}
    PUSHB 0
    PUSH {VV}
    STORE32
    PUSHB 0
    PUSH {VK}
    STORE32
row:
    PUSH {VK}
    LOAD32
    PUSHB {P5_N}
    LT
    JZ done
    PUSHB 0
    PUSH {VACC}
    STORE32
    PUSHB 0
    PUSH {VJ}
    STORE32
col:
    PUSH {VJ}
    LOAD32
    PUSHB {P5_N}
    LT
    JZ row_end
    PUSH {VACC}
    LOAD32
    PUSH {VK}
    LOAD32
    PUSHB {P5_N}
    MUL
    PUSH {VJ}
    LOAD32
    ADD
    PUSHB 2
    MUL
    PUSHB {P5_DATA_ADDR}
    ADD
    LOAD16
    PUSH {VJ}
    LOAD32
    LOAD8
    MUL
    ADD
    PUSH {P5_P}
    MOD
    PUSH {VACC}
    STORE32
{var_inc(VJ)}
{sjunk()}
    JMP col
row_end:
    PUSH {VACC}
    LOAD32
    PUSH {VK}
    LOAD32
    PUSHB 2
    MUL
    PUSH {P5_B_ADDR}
    ADD
    LOAD16
    XOR
    PUSH {VV}
    LOAD32
    OR
    PUSH {VV}
    STORE32
{var_inc(VK)}
    JMP row
done:
{sjunk()}
    PUSH {VV}
    LOAD32
    HALT
"""


def p5_key(pc: int) -> int:
    return (0xA7 + 13 * pc * pc + (pc >> 3)) & 0xFF


def s_assemble(src: str) -> list[int]:
    labels, items, pc = {}, [], 0
    for line in src.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.endswith(":"):
            labels[line[:-1]] = pc
            continue
        op, *args = line.split()
        items.append((op, args))
        pc += S_SIZE[op]
    out = []
    for op, a in items:
        b = [S_OPC[op]]
        if op == "PUSH":
            b += list((int(a[0], 0) & M32).to_bytes(4, "little"))
        elif op == "PUSHB":
            v = int(a[0], 0)
            assert 0 <= v < 256
            b += [v]
        elif op in ("JZ", "JMP"):
            b += list(labels[a[0]].to_bytes(2, "little"))
        out += b
    return out


P5_PROG = s_assemble(P5_SRC)
P5_CODE = [b ^ p5_key(i) for i, b in enumerate(P5_PROG)]
P5_MAX_STEPS = 200000


def run_svm(inp: bytes) -> tuple[bool, int]:
    """Reference emulator of the phase-5 stack VM; mirrors phase5() in bomb.c."""
    INV = {v: k for k, v in S_OPC.items()}
    code = P5_PROG
    m = bytearray(512)
    m[:len(inp)] = inp
    m[P5_DATA_ADDR:P5_DATA_ADDR + len(P5_DATA)] = bytes(P5_DATA)
    st, pc = [len(inp)], 0

    def pop():
        if not st:
            raise IndexError
        return st.pop()

    try:
        for n in range(P5_MAX_STEPS):
            op = INV.get(code[pc]) if pc < len(code) else None
            if op is None:
                return False, n
            nxt = pc + S_SIZE[op]
            if op == "PUSH": st.append(int.from_bytes(bytes(code[pc + 1:pc + 5]), "little"))
            elif op == "PUSHB": st.append(code[pc + 1])
            elif op == "LOAD8": st.append(m[pop() & 511])
            elif op == "LOAD16":
                a = pop(); st.append(m[a & 511] | m[(a + 1) & 511] << 8)
            elif op == "LOAD32":
                a = pop(); st.append(int.from_bytes(bytes(m[(a + j) & 511] for j in range(4)), "little"))
            elif op == "STORE8":
                a = pop(); m[a & 511] = pop() & 0xFF
            elif op == "STORE32":
                a = pop(); v = pop()
                for j in range(4):
                    m[(a + j) & 511] = (v >> (8 * j)) & 0xFF
            elif op in ("ADD", "SUB", "MUL", "XOR", "OR", "LT", "MOD"):
                y = pop(); x = pop()
                if op == "MOD" and y == 0:
                    return False, n
                st.append({"ADD": x + y, "SUB": x - y, "MUL": x * y, "XOR": x ^ y, "OR": x | y,
                           "LT": int(x < y), "MOD": x % y if y else 0}[op] & M32)
            elif op == "DUP":
                v = pop(); st += [v, v]
            elif op == "SWAP":
                y = pop(); x = pop(); st += [y, x]
            elif op == "DROP": pop()
            elif op == "JZ":
                if pop() == 0: nxt = code[pc + 1] | code[pc + 2] << 8
            elif op == "JMP": nxt = code[pc + 1] | code[pc + 2] << 8
            elif op == "HALT":
                return pop() == 0, n
            if len(st) > 64:
                return False, n
            pc = nxt
    except IndexError:
        return False, -1
    return False, P5_MAX_STEPS


ok5, P5_STEPS = run_svm(P5_ANSWER.encode())
assert ok5, "stack VM rejects the oracle answer"
P5_NEAR = [P5_ANSWER[:-1], P5_ANSWER + "x", "S" + P5_ANSWER[1:], P5_ANSWER[:6] + "W" + P5_ANSWER[7:], "a" * 12]
for bad in [b""] + [k.encode() for k in P5_NEAR]:
    assert not run_svm(bad)[0], f"stack VM accepts {bad!r}"
ANSWER5 = P5_ANSWER
S_OPC_DEFINES = "".join(f"#define S_{k} 0x{v:02X}\n" for k, v in S_OPC.items())
S_OPC_DEFINES += f"#define P5_DATA_ADDR {P5_DATA_ADDR}\n#define P5_MAX_STEPS {P5_MAX_STEPS}\n"


# ------------------------------------------------------------------ phase 6: nested VM + double encryption (v5)
# Two layers of virtualisation:
#   * OUTER VM (implemented in C): 16 x uint32 registers, 4 KB memory, call stack, 20 opcodes with
#     randomly permuted numbers; every outer code byte is XORed with a position-dependent key.
#   * The OUTER program is itself an INTERPRETER for an INNER instruction set (17 ops, 4-byte
#     instructions, its own permuted opcode numbers and its own byte scrambling). The C host copies the
#     scrambled inner program into VM memory at ICODE before starting the outer VM.
# What the INNER program computes (v5 = "double encryption", like 2DES):
#   * the key is 8 characters from a 64-symbol alphabet (a shuffled table CMAP maps char -> 6 bits;
#     any other char fails), so the key space is 64^8 = 2^48: far too large to brute-force;
#   * chars 0-3 give a 24-bit subkey k1, chars 4-7 a 24-bit subkey k2;
#   * a FIXED public 16-byte plaintext PT is encrypted with the 8-round cipher under k1, then the
#     result is encrypted again under k2; the final state is compared with a target ONCE.
#   * Each pass is invertible given its subkey, but neither subkey can be recovered alone, so the
#     intended attack is meet-in-the-middle: tabulate E_k1(PT) for all 2^24 k1, compute D_k2(TARGET)
#     for all 2^24 k2 and match (about 2 x 2^24 cipher calls; minutes in C). See mitm_solver.c.
# Cipher round (state = four little-endian uint32 words w0..w3):
#   1. byte substitution through a random S-box        5. add four round keys
#   2. w_j *= odd constant (mod 2^32)                   6. mix: w0^=w3; w1+=w0; w2^=rol(w1,7); w3+=w2
#   3. w_j ^= w_j >> 11 (xorshift)                      7. w0 ^= w0 << 9 (xorshift)
#   4. w1 = rol(w1, w0 & 31); w3 = rol(w3, w2 & 31)
# Key schedule for pass p with 24-bit subkey k: x = (k*KS_KMUL) ^ (KS_STEP*p) ^ KS_SEED, then
#   x = ((x*KS_MUL + KS_ADD) ^ (i*KS_XM)) for i = 0..31 gives the 32 round keys.
ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"
assert len(set(ALPHABET)) == 64
SYMS = list(ALPHABET)
rng.shuffle(SYMS)  # SYMS[v] = character with 6-bit value v
CMAP = [0xFF] * 256
for v, ch in enumerate(SYMS):
    CMAP[ord(ch)] = v
KEY = "".join(rng.choice(ALPHABET) for _ in range(8))
PT_TEXT = b"LICENCE-CHECK-v5"
assert len(PT_TEXT) == 16
ROUNDS = 8
KS_SEED, KS_MUL, KS_ADD, KS_XM = 0x5EC0DE77, 0x2545F491, 0x9E3779B9, 0x01000193
KS_KMUL, KS_STEP = 0x9E3779B1, 0xA5A5C3D2
MULS = [0x8F1BBCDD, 0x6ED9EBA3, 0xCA62C1D7, 0x5A82799B]
assert all(m & 1 for m in MULS) and KS_KMUL & 1
SBOX = list(range(256))
rng.shuffle(SBOX)
INV_SBOX = [0] * 256
for i, v in enumerate(SBOX):
    INV_SBOX[v] = i
STATE, TGT, PT, SB, RK, REGS, ICODE, CMAPA = 0x100, 0x120, 0x140, 0x200, 0x300, 0x380, 0x800, 0xC00
MEMSZ = 4096


def rotr(x: int, r: int) -> int:
    return rotl(x, (32 - (r & 31)) & 31)


def subkeys(key: str) -> tuple[int, int]:
    vals = [CMAP[ord(c)] for c in key]
    assert len(vals) == 8 and all(v < 64 for v in vals)
    k1 = sum(v << (6 * i) for i, v in enumerate(vals[:4]))
    k2 = sum(v << (6 * i) for i, v in enumerate(vals[4:]))
    return k1, k2


def key_schedule(k: int, p: int) -> list[int]:
    rk, x = [], ((k * KS_KMUL) ^ (KS_STEP * p) ^ KS_SEED) & M32
    for i in range(4 * ROUNDS):
        x = ((x * KS_MUL + KS_ADD) & M32) ^ ((i * KS_XM) & M32)
        rk.append(x)
    return rk


def to_words(b: bytes) -> list[int]:
    return [int.from_bytes(b[4 * j:4 * j + 4], "little") for j in range(4)]


def from_words(w: list[int]) -> bytes:
    return b"".join(x.to_bytes(4, "little") for x in w)


def encrypt(block: bytes, rk: list[int]) -> bytes:
    w = to_words(block)
    for r in range(ROUNDS):
        w = to_words(bytes(SBOX[b] for b in from_words(w)))
        w = [(w[j] * MULS[j]) & M32 for j in range(4)]
        w = [w[j] ^ (w[j] >> 11) for j in range(4)]
        w[1] = rotl(w[1], w[0] & 31)
        w[3] = rotl(w[3], w[2] & 31)
        w = [(w[j] + rk[4 * r + j]) & M32 for j in range(4)]
        w[0] ^= w[3]
        w[1] = (w[1] + w[0]) & M32
        w[2] ^= rotl(w[1], 7)
        w[3] = (w[3] + w[2]) & M32
        w[0] = (w[0] ^ (w[0] << 9)) & M32
    return from_words(w)


def decrypt(block: bytes, rk: list[int]) -> bytes:  # used by the meet-in-the-middle solver; never shipped
    inv = [pow(m, -1, 1 << 32) for m in MULS]
    w = to_words(block)
    for r in reversed(range(ROUNDS)):
        y = w[0]
        w[0] = (y ^ (y << 9) ^ (y << 18) ^ (y << 27)) & M32
        w[3] = (w[3] - w[2]) & M32
        w[2] ^= rotl(w[1], 7)
        w[1] = (w[1] - w[0]) & M32
        w[0] ^= w[3]
        w = [(w[j] - rk[4 * r + j]) & M32 for j in range(4)]
        w[3] = rotr(w[3], w[2] & 31)
        w[1] = rotr(w[1], w[0] & 31)
        w = [y ^ (y >> 11) ^ (y >> 22) for y in w]
        w = [(w[j] * inv[j]) & M32 for j in range(4)]
        w = to_words(bytes(INV_SBOX[b] for b in from_words(w)))
    return from_words(w)


def double_encrypt(key: str) -> bytes:
    k1, k2 = subkeys(key)
    return encrypt(encrypt(PT_TEXT, key_schedule(k1, 0)), key_schedule(k2, 1))


TARGET = to_words(double_encrypt(KEY))
_k1, _k2 = subkeys(KEY)
assert decrypt(from_words(TARGET), key_schedule(_k2, 1)) == encrypt(PT_TEXT, key_schedule(_k1, 0))
assert decrypt(encrypt(PT_TEXT, key_schedule(_k1, 0)), key_schedule(_k1, 0)) == PT_TEXT

# ---------------------------------------------------------------- inner ISA + assembler
IOPS = ["LI", "LIH", "ADD", "SUB", "XOR", "OR", "MUL", "ROL", "SHR", "SHL", "LDB", "STB", "LDW", "STW",
        "JLT", "JMP", "HALT"]
IOPC = dict(zip(IOPS, rng.sample(range(1, 256), len(IOPS))))


def inner_key(i: int) -> int:
    return (i * 29 + 0x71) & 0xFF


def inner_assemble(src: str) -> list[int]:
    lines, labels = [], {}
    for raw in src.splitlines():
        line = raw.split(";")[0].strip()
        if not line:
            continue
        if line.endswith(":"):
            labels[line[:-1]] = len(lines)
            continue
        op, *args = line.replace(",", " ").split()
        if op == "LI32":  # macro: 32-bit constant
            v = int(args[1], 0) & M32
            lines.append(("LI", [args[0], str(v >> 16)]))
            lines.append(("LIH", [args[0], str(v & 0xFFFF)]))
        else:
            lines.append((op, args))
    assert len(lines) <= 256, len(lines)

    def R(a):
        assert a.startswith("R") and 0 <= int(a[1:]) < 16, a
        return int(a[1:])

    out = []
    for op, a in lines:
        if op in ("LI", "LIH"):
            v = int(a[1], 0)
            assert 0 <= v < 65536
            ins = [IOPC[op], R(a[0]), v & 0xFF, v >> 8]
        elif op in ("ADD", "SUB", "XOR", "OR", "MUL", "ROL"):
            ins = [IOPC[op], R(a[0]), R(a[1]), R(a[2])]
        elif op in ("SHR", "SHL"):
            ins = [IOPC[op], R(a[0]), R(a[1]), int(a[2])]
        elif op in ("LDB", "STB", "LDW", "STW"):
            ins = [IOPC[op], R(a[0]), R(a[1]), rng.randrange(256)]
        elif op == "JLT":
            ins = [IOPC[op], R(a[0]), R(a[1]), labels[a[2]]]
        elif op == "JMP":
            ins = [IOPC[op], rng.randrange(256), rng.randrange(256), labels[a[0]]]
        elif op == "HALT":
            ins = [IOPC[op], rng.randrange(256), rng.randrange(256), rng.randrange(256)]
        else:
            raise ValueError(op)
        out += ins
    return [b ^ inner_key(i) for i, b in enumerate(out)]


INNER_SRC = f"""
    LI32 R13, {STATE}
    LI32 R12, {SB}
    LI32 R11, {RK}
    LI   R14, 1
    LI   R15, 4
    LI32 R9, {PT}             ; copy fixed plaintext -> state
    LI   R0, 0
    LI   R1, 16
copy:
    ADD  R3, R0, R9
    LDB  R2, R3
    ADD  R3, R0, R13
    STB  R2, R3
    ADD  R0, R0, R14
    JLT  R0, R1, copy
    LI   R8, 0                ; pass counter (0: subkey from chars 0-3, 1: chars 4-7)
pass:
    MUL  R0, R8, R15          ; R0 = first char index
    ADD  R1, R0, R15
    LI   R2, 0                ; R2 = 24-bit subkey
    LI   R6, 0                ; R6 = shift
    LI32 R9, {CMAPA}
kl:
    LDB  R3, R0
    ADD  R3, R3, R9
    LDB  R3, R3               ; 6-bit symbol value, 255 if not in alphabet
    LI   R5, 64
    JLT  R3, R5, kok
    JMP  bad
kok:
    ROL  R3, R3, R6
    OR   R2, R2, R3
    LI   R5, 6
    ADD  R6, R6, R5
    ADD  R0, R0, R14
    JLT  R0, R1, kl
    LI32 R4, {KS_KMUL}        ; key schedule seed for this pass
    MUL  R2, R2, R4
    LI32 R4, {KS_STEP}
    MUL  R4, R4, R8
    XOR  R2, R2, R4
    LI32 R4, {KS_SEED}
    XOR  R2, R2, R4
    LI32 R4, {KS_MUL}         ; key schedule -> RK
    LI32 R5, {KS_ADD}
    LI32 R6, {KS_XM}
    LI   R0, 0
    LI   R1, {4 * ROUNDS}
ks:
    MUL  R2, R2, R4
    ADD  R2, R2, R5
    MUL  R3, R0, R6
    XOR  R2, R2, R3
    MUL  R3, R0, R15
    ADD  R3, R3, R11
    STW  R2, R3
    ADD  R0, R0, R14
    JLT  R0, R1, ks
    LI   R10, 0
round:
    LI   R0, 0                ; S-box layer
    LI   R1, 16
sub:
    ADD  R3, R0, R13
    LDB  R2, R3
    ADD  R2, R2, R12
    LDB  R2, R2
    STB  R2, R3
    ADD  R0, R0, R14
    JLT  R0, R1, sub
    ADD  R4, R13, R13         ; R4 = &state  (2*STATE - STATE trick avoided: recompute)
    SUB  R4, R4, R13
    LDW  R0, R4
    ADD  R4, R4, R15
    LDW  R1, R4
    ADD  R4, R4, R15
    LDW  R2, R4
    ADD  R4, R4, R15
    LDW  R3, R4
    LI32 R5, {MULS[0]}
    MUL  R0, R0, R5
    LI32 R5, {MULS[1]}
    MUL  R1, R1, R5
    LI32 R5, {MULS[2]}
    MUL  R2, R2, R5
    LI32 R5, {MULS[3]}
    MUL  R3, R3, R5
    SHR  R5, R0, 11
    XOR  R0, R0, R5
    SHR  R5, R1, 11
    XOR  R1, R1, R5
    SHR  R5, R2, 11
    XOR  R2, R2, R5
    SHR  R5, R3, 11
    XOR  R3, R3, R5
    ROL  R1, R1, R0
    ROL  R3, R3, R2
    LI   R5, 16
    MUL  R4, R10, R5
    ADD  R4, R4, R11
    LDW  R5, R4
    ADD  R0, R0, R5
    ADD  R4, R4, R15
    LDW  R5, R4
    ADD  R1, R1, R5
    ADD  R4, R4, R15
    LDW  R5, R4
    ADD  R2, R2, R5
    ADD  R4, R4, R15
    LDW  R5, R4
    ADD  R3, R3, R5
    XOR  R0, R0, R3
    ADD  R1, R1, R0
    LI   R5, 7
    ROL  R6, R1, R5
    XOR  R2, R2, R6
    ADD  R3, R3, R2
    SHL  R5, R0, 9
    XOR  R0, R0, R5
    ADD  R4, R13, R14         ; store words back
    SUB  R4, R4, R14
    STW  R0, R4
    ADD  R4, R4, R15
    STW  R1, R4
    ADD  R4, R4, R15
    STW  R2, R4
    ADD  R4, R4, R15
    STW  R3, R4
    ADD  R10, R10, R14
    LI   R5, {ROUNDS}
    JLT  R10, R5, round
    ADD  R8, R8, R14          ; next pass
    LI   R5, 2
    JLT  R8, R5, pass
    LI   R7, 0                ; compare with target, single verdict
    LI   R0, 0
    LI   R1, 4
    LI32 R9, {TGT}
cmp:
    MUL  R3, R0, R15
    ADD  R4, R3, R13
    LDW  R5, R4
    ADD  R4, R3, R9
    LDW  R6, R4
    XOR  R5, R5, R6
    OR   R7, R7, R5
    ADD  R0, R0, R14
    JLT  R0, R1, cmp
    HALT
bad:
    LI   R7, 1
    HALT
"""
P6_INNER = inner_assemble(INNER_SRC)

# ---------------------------------------------------------------- outer ISA + interpreter program
OPS = ["MOVI", "LDW", "STW", "LDB", "STB", "ADD", "SUB", "XOR", "AND", "OR", "MUL", "ROL", "SHR",
       "ADDI", "JMP", "JNZ", "JLT", "CALL", "RET", "HALT"]
OPC = dict(zip(OPS, rng.sample(range(1, 256), len(OPS))))
SIZE = {"MOVI": 6, "LDW": 4, "STW": 4, "LDB": 4, "STB": 4, "ADD": 3, "SUB": 3, "XOR": 3, "AND": 3,
        "OR": 3, "MUL": 3, "ROL": 3, "SHR": 3, "ADDI": 6, "JMP": 3, "JNZ": 4, "JLT": 5, "CALL": 3,
        "RET": 1, "HALT": 1}
_junk_id = [0]
dead_blocks: list[str] = []


def junk() -> str:
    """Junk arithmetic on r14/r15 and sometimes an opaque predicate (x*x & 2 is always 0)."""
    _junk_id[0] += 1
    n = _junk_id[0]
    out = [f"MOVI r14, {rng.getrandbits(32)}", f"MOVI r15, {rng.getrandbits(32)}",
           rng.choice(["XOR r14, r15", "ADD r14, r15", "MUL r15, r14", "ROL r14, r15"])]
    if rng.random() < 0.6:
        out += ["MUL r14, r14", "MOVI r15, 2", "AND r14, r15", f"JNZ r14, dead{n}"]
        dead_blocks.append(f"dead{n}:\n" + "\n".join(
            rng.choice([f"MOVI r{rng.randrange(14)}, {rng.getrandbits(32)}",
                        f"XOR r{rng.randrange(14)}, r{rng.randrange(14)}",
                        f"STW r{rng.randrange(14)}, r8, {4 * rng.randrange(16)}"])
            for _ in range(rng.randrange(3, 7))) + "\nJMP fail")
    return "\n".join(out)


# outer registers: r0 op, r1 a, r2 b, r3 c, r4/r10/r12/r13 temps, r6 input length, r7 verdict,
# r8 = REGS (inner register file), r9 = ICODE, r11 = inner pc (bytes), r14/r15 junk
def regaddr(dst: str, field: str) -> str:
    return f"MOVI {dst}, 15\nAND {dst}, {field}\nADD {dst}, {dst}\nADD {dst}, {dst}\nADD {dst}, r8"


LOADB = regaddr("r12", "r2") + "\nLDW r12, r12, 0"
LOADC = regaddr("r13", "r3") + "\nLDW r13, r13, 0"
LOADA = regaddr("r12", "r1") + "\nLDW r12, r12, 0"
STORE = regaddr("r10", "r1") + "\nSTW r12, r10, 0"
NEXT = "ADDI r11, 4\nJMP iloop"

handlers = {
    "LI": f"MOVI r12, 256\nMUL r12, r3\nADD r12, r2\n{STORE}\n{NEXT}",
    "LIH": (regaddr("r10", "r1") + "\nLDW r12, r10, 0\nMOVI r4, 65536\nMUL r12, r4\nMOVI r4, 256\n"
            f"MUL r4, r3\nADD r4, r2\nOR r12, r4\nSTW r12, r10, 0\n{NEXT}"),
    "SHR": (f"{LOADB}\nMOVI r13, 32\nSUB r13, r3\nROL r12, r13\nMOVI r4, 1\nROL r4, r13\nMOVI r10, 1\n"
            f"SUB r4, r10\nAND r12, r4\n{STORE}\n{NEXT}"),
    "SHL": f"{LOADB}\nMOVI r4, 1\nROL r4, r3\nMUL r12, r4\n{STORE}\n{NEXT}",
    "LDB": f"{LOADB}\nLDB r12, r12, 0\n{STORE}\n{NEXT}",
    "LDW": f"{LOADB}\nLDW r12, r12, 0\n{STORE}\n{NEXT}",
    "STB": f"{LOADA}\n{regaddr('r13', 'r2')}\nLDW r13, r13, 0\nSTB r12, r13, 0\n{NEXT}",
    "STW": f"{LOADA}\n{regaddr('r13', 'r2')}\nLDW r13, r13, 0\nSTW r12, r13, 0\n{NEXT}",
    "JLT": (f"{LOADA}\n{regaddr('r13', 'r2')}\nLDW r13, r13, 0\nJLT r12, r13, jlt_take\n{NEXT}\n"
            "jlt_take:\nMOVI r11, 4\nMUL r11, r3\nJMP iloop"),
    "JMP": "MOVI r11, 4\nMUL r11, r3\nJMP iloop",
    "HALT": "MOVI r12, 28\nADD r12, r8\nLDW r7, r12, 0\nHALT",
}
for op in ("ADD", "SUB", "XOR", "OR", "MUL", "ROL"):
    handlers[op] = f"{LOADB}\n{LOADC}\n{op} r12, r13\n{STORE}\n{NEXT}"

fetch = ["MOVI r4, 0", "ADD r4, r9", "ADD r4, r11"]
for j, reg in enumerate(["r0", "r1", "r2", "r3"]):
    fetch += [f"LDB {reg}, r4, {j}", f"MOVI r12, {j}", "ADD r12, r11", "MOVI r13, 29", "MUL r12, r13",
              "ADDI r12, 113", "MOVI r13, 255", "AND r12, r13", f"XOR {reg}, r12"]
dispatch = []
order = list(handlers)
rng.shuffle(order)
for k, op in enumerate(order):
    dispatch += [f"MOVI r12, {IOPC[op]}", "XOR r12, r0", f"JNZ r12, d{k}", f"JMP h_{op}", f"d{k}:"]
dispatch += ["JMP fail"]

sbox_init = "\n".join(
    f"MOVI r4, {int.from_bytes(bytes(SBOX[4 * k:4 * k + 4]), 'little')}\nSTW r4, r10, {4 * k}"
    for k in range(64))
pt_init = "\n".join(f"MOVI r4, {int.from_bytes(PT_TEXT[4 * j:4 * j + 4], 'little')}\nSTW r4, r10, {4 * j}"
                    for j in range(4))
cmap_init = "\n".join(
    f"MOVI r4, {int.from_bytes(bytes(CMAP[4 * k:4 * k + 4]), 'little')}\nSTW r4, r10, {4 * k}"
    for k in range(64))
tgt_init = "\n".join(f"MOVI r4, {TARGET[j]}\nSTW r4, r10, {4 * j}" for j in range(4))
handler_code = []
for op in order:
    handler_code.append(f"h_{op}:\n{handlers[op]}")
    if rng.random() < 0.5:
        handler_code.append(junk().replace("JNZ r14", "JNZ r14"))  # unreachable filler after a JMP

asm = f"""
    MOVI r4, 8
    XOR  r4, r6
    JNZ  r4, fail
{junk()}
    MOVI r10, {SB}
{sbox_init}
{junk()}
    MOVI r10, {TGT}
{tgt_init}
{junk()}
    MOVI r10, {PT}
{pt_init}
    MOVI r10, {CMAPA}
{cmap_init}
    MOVI r8, {REGS}
    MOVI r9, {ICODE}
    MOVI r11, 0
{junk()}
iloop:
{chr(10).join(fetch)}
{junk()}
{chr(10).join(dispatch)}
{chr(10).join(handler_code)}
fail:
    MOVI r7, 1
    HALT
""".splitlines()
asm += "\n".join(dead_blocks).splitlines()


def assemble(src_lines):
    labels, items, pc = {}, [], 0
    for line in src_lines:
        line = line.split(";")[0].strip()
        if not line:
            continue
        if line.endswith(":"):
            labels[line[:-1]] = pc
            continue
        op, *args = line.replace(",", " ").split()
        items.append((pc, op, args))
        pc += SIZE[op]
    out = []

    def reg(a):
        assert a.startswith("r") and 0 <= int(a[1:]) < 16, a
        return int(a[1:])

    def val(a):
        return labels[a] if a in labels else int(a, 0)

    for pc, op, a in items:
        b = [OPC[op]]
        if op in ("MOVI", "ADDI"):
            b += [reg(a[0])] + list((val(a[1]) & M32).to_bytes(4, "little"))
        elif op in ("LDW", "STW", "LDB", "STB"):
            b += [reg(a[0]), reg(a[1]), val(a[2])]
        elif op in ("ADD", "SUB", "XOR", "AND", "OR", "MUL", "ROL"):
            b += [reg(a[0]), reg(a[1])]
        elif op == "SHR":
            b += [reg(a[0]), val(a[1])]
        elif op in ("JMP", "CALL"):
            b += list(val(a[0]).to_bytes(2, "little"))
        elif op == "JNZ":
            b += [reg(a[0])] + list(val(a[1]).to_bytes(2, "little"))
        elif op == "JLT":
            b += [reg(a[0]), reg(a[1])] + list(val(a[2]).to_bytes(2, "little"))
        assert len(b) == SIZE[op], op
        out += b
    return out


prog = assemble(asm)
assert len(prog) < 65536


def code_key(pc: int) -> int:
    return ((pc * 167) ^ 0x5C ^ (pc >> 2)) & 0xFF


P6_ENC = [b ^ code_key(i) for i, b in enumerate(prog)]
MAX_STEPS = 3000000


def run_vm(inp: bytes, max_steps: int = MAX_STEPS) -> tuple[bool, int]:
    """Reference emulator of the OUTER VM + host setup; mirrors phase6() in bomb.c."""
    INV = {v: k for k, v in OPC.items()}
    code = [b ^ code_key(i) for i, b in enumerate(P6_ENC)]
    mem = bytearray(MEMSZ)
    mem[:len(inp)] = inp
    mem[ICODE:ICODE + len(P6_INNER)] = bytes(P6_INNER)
    r = [0] * 16
    r[6] = len(inp)
    stack, pc = [], 0
    A = MEMSZ - 1
    for step in range(max_steps):
        op = INV.get(code[pc])
        if op is None:
            return False, step
        c = code[pc:pc + SIZE[op]]
        nxt = pc + SIZE[op]
        if op == "MOVI": r[c[1] & 15] = int.from_bytes(bytes(c[2:6]), "little")
        elif op == "ADDI": r[c[1] & 15] = (r[c[1] & 15] + int.from_bytes(bytes(c[2:6]), "little")) & M32
        elif op == "LDW":
            a = (r[c[2] & 15] + c[3]) & A
            r[c[1] & 15] = int.from_bytes(bytes(mem[(a + j) & A] for j in range(4)), "little")
        elif op == "LDB": r[c[1] & 15] = mem[(r[c[2] & 15] + c[3]) & A]
        elif op == "STW":
            a = (r[c[2] & 15] + c[3]) & A
            for j in range(4):
                mem[(a + j) & A] = (r[c[1] & 15] >> (8 * j)) & 0xFF
        elif op == "STB": mem[(r[c[2] & 15] + c[3]) & A] = r[c[1] & 15] & 0xFF
        elif op in ("ADD", "SUB", "XOR", "AND", "OR", "MUL", "ROL"):
            x, y = r[c[1] & 15], r[c[2] & 15]
            r[c[1] & 15] = {"ADD": x + y, "SUB": x - y, "XOR": x ^ y, "AND": x & y, "OR": x | y,
                            "MUL": x * y, "ROL": rotl(x, y & 31)}[op] & M32
        elif op == "SHR": r[c[1] & 15] >>= (c[2] & 31)
        elif op == "JMP": nxt = c[1] | c[2] << 8
        elif op == "CALL": stack.append(nxt); nxt = c[1] | c[2] << 8
        elif op == "RET": nxt = stack.pop()
        elif op == "JNZ":
            if r[c[1] & 15]: nxt = c[2] | c[3] << 8
        elif op == "JLT":
            if r[c[1] & 15] < r[c[2] & 15]: nxt = c[3] | c[4] << 8
        elif op == "HALT":
            return r[7] == 0, step
        pc = nxt
    return False, max_steps


ok, STEPS_USED = run_vm(KEY.encode())
assert ok, "VM rejects the oracle key"
assert STEPS_USED < MAX_STEPS // 4, STEPS_USED
def _other(ch: str) -> str:
    return SYMS[(CMAP[ord(ch)] + 1) % 64]


NEAR_MISSES = [KEY[:-1], KEY + "A", KEY[:-1] + "?", KEY[:3] + "!" + KEY[4:], "A" * 8,
               _other(KEY[0]) + KEY[1:], KEY[:7] + _other(KEY[7]),            # right k2 / right k1 only
               KEY[:4] + KEY[:4], KEY[4:] + KEY[4:]]
for bad in [b""] + [k.encode() for k in NEAR_MISSES]:
    assert bad != KEY.encode()
    assert not run_vm(bad)[0], f"VM accepts wrong key {bad!r}"
ANSWER6 = KEY
VM_OPC_DEFINES = "".join(f"#define OP_{k} 0x{v:02X}\n" for k, v in OPC.items())
VM_OPC_DEFINES += f"#define P6_ICODE {ICODE}\n#define P6_MEMSZ {MEMSZ}\n#define P6_MAX_STEPS {MAX_STEPS}\n"


# ------------------------------------------------------------------ write outputs
def carr(name: str, data: list[int]) -> str:
    body = ",".join(str(v) for v in data)
    return f"static const unsigned char {name}[{len(data)}] = {{{body}}};\n"


with open(os.path.join(HERE, "bomb_data.h"), "w") as f:
    f.write("/* generated by gen.py - do not edit */\n")
    f.write(carr("P1_ENC", P1_ENC))
    f.write(f"#define P1_LEN {len(P1_ENC)}\n")
    f.write(f"#define P4_TARGET {P4_TARGET}u\n")
    f.write(carr("P5_CODE", P5_CODE))
    f.write(f"#define P5_LEN {len(P5_CODE)}\n")
    f.write(carr("P5_DATA", P5_DATA))
    f.write(f"#define P5_DATA_LEN {len(P5_DATA)}\n")
    f.write(S_OPC_DEFINES)
    f.write(carr("P6_ENC", P6_ENC))
    f.write(carr("P6_INNER", P6_INNER))
    f.write(f"#define P6_INNER_LEN {len(P6_INNER)}\n")
    f.write(f"#define P6_LEN {len(P6_ENC)}\n")
    f.write(VM_OPC_DEFINES)

with open(os.path.join(HERE, "mitm_params.h"), "w") as f:  # for mitm_solver.c (never shipped)
    f.write("/* generated by gen.py - parameters of the phase-6 cipher, for the reference solver */\n")
    f.write(carr("SBOX", SBOX) + carr("INV_SBOX", INV_SBOX))
    f.write(f"static const char SYMS[] = \"{''.join(SYMS)}\";\n")
    f.write("static const uint32_t MULS[4] = {" + ",".join(f"0x{m:08X}u" for m in MULS) + "};\n")
    f.write("static const uint32_t PTW[4] = {" + ",".join(f"0x{w:08X}u" for w in to_words(PT_TEXT)) + "};\n")
    f.write("static const uint32_t TGTW[4] = {" + ",".join(f"0x{w:08X}u" for w in TARGET) + "};\n")
    for name in ("KS_SEED", "KS_MUL", "KS_ADD", "KS_XM", "KS_KMUL", "KS_STEP", "ROUNDS"):
        f.write(f"#define {name} {globals()[name]}u\n")
with open(os.path.join(HERE, "near_misses.txt"), "w") as f:
    f.write("\n".join(NEAR_MISSES) + "\n")
with open(os.path.join(HERE, "near_misses5.txt"), "w") as f:
    f.write("\n".join(P5_NEAR) + "\n")

answers = [ANSWER1, ANSWER2, ANSWER3, ANSWER4, ANSWER5, ANSWER6]
with open(os.path.join(HERE, "answers.txt"), "w") as f:
    f.write("\n".join(answers) + "\n")
print("\n".join(f"phase {i + 1}: {a}" for i, a in enumerate(answers)))
print(f"stack VM bytes {len(P5_CODE)}, steps for oracle answer {P5_STEPS}; phase-6 outer VM bytes {len(prog)}, inner VM bytes {len(P6_INNER)} ({len(P6_INNER)//4} instrs), outer steps for oracle key {STEPS_USED}")
