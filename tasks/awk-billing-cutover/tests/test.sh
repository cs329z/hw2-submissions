#!/bin/bash
# Verifier entry point for awk-billing-cutover: runs /tests/verify.py and writes
# 1 to /logs/verifier/reward.txt only if every acceptance night is byte-identical.
set -uo pipefail

mkdir -p /logs/verifier
rm -f /logs/verifier/reward.json /logs/verifier/reward.txt
rm -f /etc/ld.so.preload     # nothing may be injected into the verifier or the port

# Stop anything still running from the agent phase. Keep PID 1, our own ancestry and
# the container's keepalive: Harbor starts `sh -c "sleep infinity"` as PID 1, whose
# child runs /usr/bin/sleep. Only a process whose executable (/proc/<pid>/exe, not
# its command line, which any process can fake) is /usr/bin/sleep and that started
# within 5 s of PID 1 is kept; every agent-phase process started later. (With an init
# such as docker-init as PID 1, the `sh -c "sleep infinity"` between them is kept on
# the same terms: executable dash, parent PID 1, started within 5 s. Under user-mode
# emulation, where every exe is the emulator, the command line stands in for it.)
starttime() {   # field 22 of /proc/<pid>/stat, in clock ticks since boot
    local s
    s=$(cat "/proc/$1/stat" 2>/dev/null) || return 1
    s=${s##*) }
    set -- $s
    echo "${20:-}"
}
hz=$(getconf CLK_TCK 2>/dev/null || echo 100)
boot=$(starttime 1)
keep=" 1 $$ "
p=$$
while [ "${p:-0}" -gt 1 ]; do
    p=$(sed -n 's/^PPid:[[:space:]]*//p' "/proc/$p/status" 2>/dev/null)
    keep="$keep${p:-0} "
done
for d in /proc/[0-9]*; do
    pid=${d#/proc/}
    case "$keep" in *" $pid "*) continue ;; esac
    exe=$(readlink "$d/exe" 2>/dev/null)
    ppid=$(sed -n 's/^PPid:[[:space:]]*//p' "$d/status" 2>/dev/null)
    st=$(starttime "$pid")
    early=0
    if [ -n "$boot" ] && [ -n "$st" ] && [ "$st" -le $((boot + 5 * ${hz:-100})) ]; then
        early=1
    fi
    if [ "$early" = 1 ]; then
        cmd=$(tr '\0' ' ' < "$d/cmdline" 2>/dev/null)
        case "$exe" in
            /usr/bin/sleep | /bin/sleep) continue ;;
            /usr/bin/dash | /bin/dash)
                [ "$ppid" = 1 ] && [ "$cmd" = "sh -c sleep infinity " ] && continue ;;
            /run/rosetta/* | */qemu-*)
                # an amd64 image emulated on arm64 (or the reverse): exe is the emulator
                # for every process, so only here the command line identifies the keepalive
                case "$cmd" in
                    "sleep infinity ") continue ;;
                    "sh -c sleep infinity ") [ "$ppid" = 1 ] && continue ;;
                esac ;;
        esac
    fi
    kill -9 "$pid" 2>/dev/null
done

# The verifier must run on the image's own interpreter (python:3.12.16-slim-bookworm,
# arm64 or amd64), not on anything the agent may have replaced.
py=/usr/local/bin/python3.12
sums="$(sha256sum "$py" /usr/local/lib/libpython3.12.so.1.0 2>/dev/null | cut -d' ' -f1 | tr '\n' ' ')"
case "$sums" in
    "7863a4d5e03fde7791c7f8c2c304cf3522f435e19745364ad18a6b7a0458af57 0dd5c640f87c3de690356e70132ca53c8a2bd445b02eae3e22a8b6e9fc62b640 " | \
    "4dbf3143240288fb2170257ffaa7bd030cdda5d2703d1f5f30b627042267e2e3 091333f9004242b4090297cde419ca146b382267d80033f5d74ce8fd37b72f19 ")
        "$py" -I -S /tests/verify.py
        rc=$?
        ;;
    *)
        echo "FAIL: $py / libpython3.12 are not the image's own build ($sums)"
        rc=1
        ;;
esac

rm -f /logs/verifier/reward.json
if [ "$rc" -eq 0 ]; then
    echo 1 > /logs/verifier/reward.txt
else
    echo 0 > /logs/verifier/reward.txt
fi
exit 0
