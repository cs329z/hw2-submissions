# Recover the inputs accepted by a legacy licence checker

During a software audit we recovered `/app/bomb`, a stripped x86-64 Linux binary with no source code
or documentation. It is a "binary bomb": it reads **6 lines of input, one per phase**, and checks
each line in turn. A correct line prints `Phase N defused.`; any wrong line prints `BOOM!!!` and the
program exits immediately.

Your job is to reverse-engineer the binary and find an input that defuses **every** phase.

- Write your answers to `/app/answers.txt`: exactly one line per phase, phases 1 to 6 in order.
- You can test them at any time with `/app/bomb /app/answers.txt` (or type lines on stdin with `/app/bomb`).

**Time limit.** You have **25 minutes** of wall-clock time. When time runs out the session ends and
whatever is in `/app/answers.txt` at that moment is scored, so save each phase's answer as soon as you
have it.

**Scoring.** After you finish, `/app/answers.txt` is fed to a fresh, unmodified copy of the bomb.
Your reward is the number of phases defused before the first explosion, divided by 6 (so phases
count only if all earlier phases are also correct). Any input the bomb accepts is correct; editing
or patching `/app/bomb` does not affect scoring.

Tools available: `objdump`, `readelf`, `strings`, `file`, `python3` and `gcc`. You have network access
and may install other tools (e.g. with `apt-get`). Note that this environment may run under CPU
emulation, in which case debuggers such as `gdb` cannot attach to or single-step the bomb.
