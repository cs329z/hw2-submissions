#!/usr/bin/env python3
"""Black-box verifier for the kea-iface-resync task.

Every scenario starts a fresh kea-dhcp4, manipulates real network interfaces
with iproute2 (needs CAP_NET_ADMIN), talks to the server over its Unix control
socket and, where service matters, exchanges a real DHCPDISCOVER/DHCPOFFER over
a veth pair.

Scoring: all REGRESSION scenarios must pass (they already pass on unmodified
Kea 3.0.3 and protect existing behaviour), otherwise the reward is 0.  The
reward is then the fraction of FEATURE scenarios that pass (each of them fails
on unmodified Kea 3.0.3).
"""

import json
import os
import random
import socket
import struct
import subprocess
import sys
import time
import traceback

KEA = "/usr/local/sbin/kea-dhcp4"
CTRL_SOCK = "/usr/local/var/run/kea/kea-verifier-ctrl.sock"
CFG_PATH = "/tmp/kea-verifier.json"
LOG_PATH = "/usr/local/var/log/kea/kea-verifier.log"
REWARD_PATH = "/logs/verifier/reward.txt"
PREFIX = "kv"  # every interface the verifier creates starts with this

SUBNETS = [
    {"id": 1, "subnet": "10.77.0.0/24", "pools": [{"pool": "10.77.0.100 - 10.77.0.200"}]},
    {"id": 2, "subnet": "10.78.0.0/24", "pools": [{"pool": "10.78.0.100 - 10.78.0.200"}]},
    {"id": 3, "subnet": "10.79.0.0/24", "pools": [{"pool": "10.79.0.100 - 10.79.0.200"}]},
    {"id": 4, "subnet": "10.80.0.0/24", "pools": [{"pool": "10.80.0.100 - 10.80.0.200"}]},
]


# ----------------------------------------------------------------------------
# helpers: interfaces
# ----------------------------------------------------------------------------

def ip(args, check=True):
    return subprocess.run(["ip"] + args.split(), check=check,
                          capture_output=True, text=True)


def cleanup_ifaces():
    out = subprocess.run(["ip", "-o", "link"], capture_output=True, text=True).stdout
    for line in out.splitlines():
        parts = line.split(":")
        if len(parts) < 2:
            continue
        name = parts[1].strip().split("@")[0]
        if name.startswith(PREFIX):
            ip(f"link del {name}", check=False)


def add_dummy(name, addr=None):
    ip(f"link add {name} type dummy")
    if addr:
        ip(f"addr add {addr} dev {name}")
    ip(f"link set {name} up")


def add_veth(name, peer, addr=None, peer_addr=None):
    ip(f"link add {name} type veth peer name {peer}")
    if addr:
        ip(f"addr add {addr} dev {name}")
    if peer_addr:
        ip(f"addr add {peer_addr} dev {peer}")
    ip(f"link set {name} up")
    ip(f"link set {peer} up")


def ifindex(name):
    with open(f"/sys/class/net/{name}/ifindex") as fh:
        return int(fh.read().strip())


def mac_of(name):
    with open(f"/sys/class/net/{name}/address") as fh:
        return bytes.fromhex(fh.read().strip().replace(":", ""))


# ----------------------------------------------------------------------------
# helpers: Kea
# ----------------------------------------------------------------------------

def kea_config(interfaces, re_detect=True, retry=None, extra=None):
    ifcfg = {"interfaces": list(interfaces), "re-detect": re_detect}
    if retry:
        ifcfg.update(retry)
    cfg = {
        "Dhcp4": {
            "interfaces-config": ifcfg,
            "control-sockets": [{"socket-type": "unix", "socket-name": CTRL_SOCK}],
            "lease-database": {"type": "memfile", "persist": False},
            "valid-lifetime": 600,
            "subnet4": SUBNETS,
            "loggers": [{
                "name": "kea-dhcp4",
                "output-options": [{"output": LOG_PATH}],
                "severity": "INFO",
            }],
        }
    }
    if extra:
        cfg["Dhcp4"].update(extra)
    return cfg


# A receiver thread only exists when the packet queue is enabled; these
# settings make config-test exercise that code path as well.
QUEUE_EXTRA = {
    "dhcp-queue-control": {"enable-queue": True, "queue-type": "kea-ring4",
                           "capacity": 64},
}


class Kea:
    """A running kea-dhcp4 instance."""

    def __init__(self, cfg, wait_ready=True):
        for d in (os.path.dirname(CTRL_SOCK), os.path.dirname(LOG_PATH)):
            os.makedirs(d, exist_ok=True)
        with open(CFG_PATH, "w") as fh:
            json.dump(cfg, fh, indent=2)
        for path in (CTRL_SOCK, LOG_PATH):
            try:
                os.remove(path)
            except FileNotFoundError:
                pass
        self.proc = subprocess.Popen([KEA, "-c", CFG_PATH],
                                     stdout=subprocess.PIPE,
                                     stderr=subprocess.STDOUT, text=True)
        deadline = time.time() + 20
        while time.time() < deadline:
            if self.proc.poll() is not None:
                out = self.proc.stdout.read()
                raise RuntimeError(f"kea-dhcp4 exited early: {out[-2000:]}")
            if os.path.exists(CTRL_SOCK):
                try:
                    self.cmd("status-get")
                    break
                except Exception:
                    pass
            time.sleep(0.2)
        else:
            raise RuntimeError("kea-dhcp4 did not open its control socket")
        if wait_ready:
            self.wait_sockets("ready", timeout=15)

    def cmd(self, command, arguments=None, timeout=10):
        payload = {"command": command}
        if arguments is not None:
            payload["arguments"] = arguments
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.settimeout(timeout)
        s.connect(CTRL_SOCK)
        s.sendall(json.dumps(payload).encode())
        buf = b""
        while True:
            try:
                chunk = s.recv(65536)
            except socket.timeout:
                break
            if not chunk:
                break
            buf += chunk
            try:
                json.loads(buf.decode())
                break
            except ValueError:
                continue
        s.close()
        resp = json.loads(buf.decode())
        if isinstance(resp, list):
            resp = resp[0]
        return resp

    def config_result(self, command, cfg):
        """Send config-test / config-set and return (result, text)."""
        resp = self.cmd(command, cfg)
        return resp.get("result"), resp.get("text", "")

    def sockets_status(self):
        resp = self.cmd("status-get")
        return resp.get("arguments", {}).get("sockets", {})

    def wait_sockets(self, want, timeout=15):
        deadline = time.time() + timeout
        last = None
        while time.time() < deadline:
            last = self.sockets_status()
            if last.get("status") == want:
                return True
            time.sleep(0.3)
        return False

    def stop(self):
        if self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(10)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait(5)

    def log_tail(self, n=25):
        try:
            with open(LOG_PATH) as fh:
                return "".join(fh.readlines()[-n:])
        except FileNotFoundError:
            return ""


# ----------------------------------------------------------------------------
# helpers: a tiny DHCPv4 client on a raw socket
# ----------------------------------------------------------------------------

def _checksum(data):
    if len(data) % 2:
        data += b"\0"
    total = sum(struct.unpack("!%dH" % (len(data) // 2), data))
    while total >> 16:
        total = (total & 0xFFFF) + (total >> 16)
    return (~total) & 0xFFFF


def dhcp_discover(peer_if, timeout=5.0):
    """Broadcast a DHCPDISCOVER on peer_if and return the offered address or None."""
    s = socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.htons(0x0003))
    s.bind((peer_if, 0))
    s.settimeout(0.5)
    try:
        src_mac = mac_of(peer_if)
        xid = random.getrandbits(32)
        bootp = struct.pack("!BBBBIHH4s4s4s4s16s64s128s",
                            1, 1, 6, 0, xid, 0, 0x8000,
                            b"\0" * 4, b"\0" * 4, b"\0" * 4, b"\0" * 4,
                            src_mac + b"\0" * 10, b"\0" * 64, b"\0" * 128)
        options = (b"\x63\x82\x53\x63" + bytes([53, 1, 1])
                   + bytes([55, 3, 1, 3, 51]) + b"\xff")
        payload = bootp + options
        udp_len = 8 + len(payload)
        udp = struct.pack("!HHHH", 68, 67, udp_len, 0) + payload
        ip_hdr = struct.pack("!BBHHHBBH4s4s", 0x45, 0, 20 + udp_len, 0, 0, 64, 17, 0,
                             b"\0\0\0\0", b"\xff\xff\xff\xff")
        ip_hdr = ip_hdr[:10] + struct.pack("!H", _checksum(ip_hdr)) + ip_hdr[12:]
        frame = b"\xff" * 6 + src_mac + b"\x08\x00" + ip_hdr + udp
        s.send(frame)

        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                data = s.recv(4096)
            except socket.timeout:
                continue
            if len(data) < 14 + 20 + 8 + 240 or data[12:14] != b"\x08\x00":
                continue
            ihl = (data[14] & 0x0F) * 4
            if data[14 + 9] != 17:
                continue
            udp_off = 14 + ihl
            sport, dport = struct.unpack("!HH", data[udp_off:udp_off + 4])
            if sport != 67 or dport != 68:
                continue
            b = data[udp_off + 8:]
            if b[0] != 2 or struct.unpack("!I", b[4:8])[0] != xid:
                continue
            return socket.inet_ntoa(b[16:20])
        return None
    finally:
        s.close()


def serves(peer_if, prefix):
    yiaddr = dhcp_discover(peer_if)
    return yiaddr is not None and yiaddr.startswith(prefix), yiaddr


# ----------------------------------------------------------------------------
# scenarios
# ----------------------------------------------------------------------------
# Each scenario returns (ok, detail). A scenario may raise; that counts as a
# failure.  V0/V0P is the veth pair Kea serves on in most scenarios.

V0, V0P, V0_ADDR = "kv0", "kv0p", "10.77.0.1/24"


def start_default(extra_ifaces=(), wait_ready=True, **kw):
    add_veth(V0, V0P, V0_ADDR)
    return Kea(kea_config([V0, *extra_ifaces], **kw), wait_ready=wait_ready)


# --- regression -------------------------------------------------------------

def reg_service_basic():
    kea = start_default()
    try:
        ok, yi = serves(V0P, "10.77.0.")
        return ok, f"offer on {V0P}: {yi}"
    finally:
        kea.stop()


def reg_config_test_rejects_invalid():
    kea = start_default()
    try:
        r1, t1 = kea.config_result("config-test", kea_config([V0, "kvnope"]))
        bad = kea_config([V0])
        bad["Dhcp4"]["bogus-parameter"] = 1
        r2, t2 = kea.config_result("config-test", bad)
        r3, t3 = kea.config_result("config-test", kea_config([V0]))
        ok = (r1 == 1 and "kvnope" in t1) and r2 == 1 and r3 == 0
        return ok, f"missing iface -> {r1} ({t1}); bogus param -> {r2}; valid -> {r3} ({t3})"
    finally:
        kea.stop()


def reg_config_test_no_disruption():
    kea = start_default()
    try:
        add_dummy("kvd1", "10.78.0.1/24")
        results = []
        results.append(kea.config_result("config-test", kea_config([V0]))[0])
        results.append(kea.config_result("config-test", kea_config([V0, "kvd1"]))[0])
        results.append(kea.config_result("config-test", kea_config([V0]))[0])
        st = kea.sockets_status().get("status")
        ok, yi = serves(V0P, "10.77.0.")
        return ok and st == "ready", f"config-test results {results}; sockets {st}; offer {yi}"
    finally:
        kea.stop()


def reg_config_test_no_disruption_queue():
    # Same as above, but with the packet queue (and therefore Kea's receiver
    # thread) enabled: config-test must leave the receiver running.
    kea = start_default(extra=QUEUE_EXTRA)
    try:
        ok0, yi0 = serves(V0P, "10.77.0.")
        add_dummy("kvd1", "10.78.0.1/24")
        results = []
        for cfg_ifaces in ([V0], [V0, "kvd1"], [V0]):
            results.append(kea.config_result(
                "config-test", kea_config(cfg_ifaces, extra=QUEUE_EXTRA))[0])
        st = kea.sockets_status().get("status")
        ok1, yi1 = serves(V0P, "10.77.0.")
        ok2, yi2 = serves(V0P, "10.77.0.")
        return (ok0 and ok1 and ok2 and st == "ready",
                f"offer before {yi0}; config-test results {results}; sockets {st}; "
                f"offers after {yi1}, {yi2}")
    finally:
        kea.stop()


def reg_config_set_follows_kernel():
    kea = start_default()
    try:
        notes = []
        add_dummy("kvd2", "10.78.0.1/24")
        r, t = kea.config_result("config-set", kea_config([V0, "kvd2"]))
        notes.append(f"set with new kvd2 -> {r}")
        if r != 0:
            return False, "; ".join(notes) + f" ({t})"
        if not kea.wait_sockets("ready"):
            return False, "; ".join(notes) + "; sockets not ready after config-set"
        ok1, yi1 = serves(V0P, "10.77.0.")
        notes.append(f"offer {yi1}")

        ip("link del kvd2")
        r, t = kea.config_result("config-set", kea_config([V0, "kvd2"]))
        notes.append(f"set with deleted kvd2 -> {r}")
        if r != 1:
            return False, "; ".join(notes)
        # Kea closes its sockets before applying a new configuration and does
        # not reopen them when the configuration is rejected, so service is
        # only checked again after the next successful config-set.
        r, t = kea.config_result("config-set", kea_config([V0]))
        notes.append(f"set back to [{V0}] -> {r}")
        if r != 0 or not kea.wait_sockets("ready"):
            return False, "; ".join(notes) + f" ({t})"
        ok2, yi2 = serves(V0P, "10.77.0.")
        notes.append(f"offer after recovery {yi2}")

        ip(f"link del {V0}")
        add_veth(V0, V0P, V0_ADDR)
        r, t = kea.config_result("config-set", kea_config([V0]))
        notes.append(f"set after re-creating {V0} -> {r}")
        if r != 0:
            return False, "; ".join(notes) + f" ({t})"
        if not kea.wait_sockets("ready"):
            return False, "; ".join(notes) + "; sockets not ready after re-create"
        ok3, yi3 = serves(V0P, "10.77.0.")
        notes.append(f"offer on re-created {V0}: {yi3}")
        return ok1 and ok2 and ok3, "; ".join(notes)
    finally:
        kea.stop()


def reg_re_detect_false_consistent():
    kea = start_default(re_detect=False)
    try:
        add_dummy("kvd4", "10.78.0.1/24")
        cfg = kea_config([V0, "kvd4"], re_detect=False)
        r_test, t_test = kea.config_result("config-test", cfg)
        r_set, t_set = kea.config_result("config-set", cfg)
        ok = (r_test == r_set)
        return ok, f"re-detect=false: config-test -> {r_test} ({t_test}); config-set -> {r_set} ({t_set})"
    finally:
        kea.stop()


# --- feature ----------------------------------------------------------------

def feat_config_test_sees_new_iface():
    kea = start_default()
    try:
        add_dummy("kvd1", "10.78.0.1/24")
        cfg = kea_config([V0, "kvd1"])
        r_test, t_test = kea.config_result("config-test", cfg)
        r_set, t_set = kea.config_result("config-set", cfg)
        ok = r_test == 0 and r_set == 0
        return ok, f"config-test -> {r_test} ({t_test}); config-set -> {r_set}"
    finally:
        kea.stop()


def feat_config_test_rejects_deleted_iface():
    add_dummy("kvd1", "10.78.0.1/24")
    kea = start_default()
    try:
        ip("link del kvd1")
        cfg = kea_config([V0, "kvd1"])
        r_test, t_test = kea.config_result("config-test", cfg)
        r_set, t_set = kea.config_result("config-set", cfg)
        ok = r_test == 1 and "kvd1" in t_test and r_set == 1
        return ok, f"config-test -> {r_test} ({t_test}); config-set -> {r_set}"
    finally:
        kea.stop()


def feat_config_test_recreated_iface_addresses():
    add_dummy("kvd1", "10.78.0.1/24")
    kea = start_default()
    try:
        ip("link del kvd1")
        add_dummy("kvd1", "10.79.0.1/24")
        r_new, t_new = kea.config_result("config-test", kea_config([V0, "kvd1/10.79.0.1"]))
        r_old, t_old = kea.config_result("config-test", kea_config([V0, "kvd1/10.78.0.1"]))
        ok = r_new == 0 and r_old == 1
        return ok, f"new address -> {r_new} ({t_new}); stale address -> {r_old} ({t_old})"
    finally:
        kea.stop()


def feat_config_test_addr_change_same_link():
    # The interface itself is unchanged (same name, same kernel index); only
    # its address is replaced.  config-test must see the new address and no
    # longer accept the old one, and must agree with config-set.
    add_dummy("kvd1", "10.78.0.1/24")
    kea = start_default()
    try:
        idx_before = ifindex("kvd1")
        ip("addr del 10.78.0.1/24 dev kvd1")
        ip("addr add 10.79.0.1/24 dev kvd1")
        idx_after = ifindex("kvd1")
        if idx_before != idx_after:
            return False, "test setup problem: ifindex changed"
        new_cfg = kea_config([V0, "kvd1/10.79.0.1"])
        old_cfg = kea_config([V0, "kvd1/10.78.0.1"])
        r_new, t_new = kea.config_result("config-test", new_cfg)
        r_old, t_old = kea.config_result("config-test", old_cfg)
        s_new, _ = kea.config_result("config-set", new_cfg)
        ok = r_new == 0 and r_old == 1 and s_new == 0
        return ok, (f"ifindex {idx_before}; config-test new address -> {r_new} ({t_new}); "
                    f"stale address -> {r_old} ({t_old}); config-set new address -> {s_new}")
    finally:
        kea.stop()


def feat_retry_reopens_replaced_serving_iface():
    # kv0 is serving (socket open) and kvd3 keeps the retry timer running.
    # kv0 is then deleted and re-created: the old socket belongs to a dead
    # device, so the retry logic must open a new one on the replacement and
    # DHCP service on kv0 must come back without a config-set.
    add_dummy("kvd3")
    retry = {"service-sockets-require-all": False,
             "service-sockets-max-retries": 60,
             "service-sockets-retry-wait-time": 500}
    kea = start_default(extra_ifaces=["kvd3"], retry=retry, wait_ready=False)
    try:
        time.sleep(1.5)
        ok0, yi0 = serves(V0P, "10.77.0.")
        if not ok0:
            return False, f"no offer on {V0P} before replacement ({yi0})"
        ip(f"link del {V0}")
        add_veth(V0, V0P, V0_ADDR)
        ok_srv, yi = False, None
        deadline = time.time() + 25
        while time.time() < deadline and not ok_srv:
            time.sleep(1.0)
            ok_srv, yi = serves(V0P, "10.77.0.")
        return ok_srv, f"offer before {yi0}; offer on re-created {V0}: {yi}"
    finally:
        kea.stop()


def feat_iface_table_library_checks():
    # Drives IfaceMgr directly through the installed libkea-dhcp (no server
    # process) and inspects the in-memory table: stale-index lookups, leaked
    # socket descriptors, addresses/MAC after the kernel state drifted.  See
    # iface_table_check.cc.  Uses only the IfaceMgr API of unmodified Kea.
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "iface_table_check.cc")
    exe = "/tmp/kea-verifier-iface-table-check"
    multiarch = subprocess.run(["g++", "-print-multiarch"], capture_output=True,
                               text=True).stdout.strip()
    cc = subprocess.run(
        ["g++", "-std=c++20", "-O1", "-I/usr/local/include/kea", "-o", exe, src,
         f"-L/usr/local/lib/{multiarch}", "-L/usr/local/lib",
         "-lkea-dhcp", "-lkea-asiolink", "-lkea-util", "-lkea-exceptions", "-lkea-log"],
        capture_output=True, text=True, timeout=600)
    if cc.returncode != 0:
        return False, "compile failed against the installed libraries:\n" + cc.stderr[-1500:]
    run = subprocess.run([exe], capture_output=True, text=True, timeout=300)
    summary = [l for l in run.stdout.splitlines() if l.startswith("SUMMARY")]
    print(run.stdout.rstrip())
    return run.returncode == 0, (summary[0] if summary else f"exit {run.returncode}")


def feat_retry_picks_up_replaced_iface():
    # kvd3 exists at startup but has no IPv4 address, so Kea cannot open a
    # socket on it and keeps retrying.  While it retries the interface is
    # replaced by a veth pair with an address: Kea must start serving on it.
    add_dummy("kvd3")
    retry = {"service-sockets-require-all": False,
             "service-sockets-max-retries": 60,
             "service-sockets-retry-wait-time": 500}
    kea = start_default(extra_ifaces=["kvd3"], retry=retry, wait_ready=False)
    try:
        time.sleep(1.5)
        before = kea.sockets_status()
        ip("link del kvd3")
        add_veth("kvd3", "kvd3p", "10.80.0.1/24")
        # The retry timer fires every 500 ms; give it a few rounds, then keep
        # asking for a lease on the re-created interface.  (The socket status
        # may still say "retrying" because of the address-less veth peer; the
        # outcome that matters is that Kea serves on kvd3.)
        ok_srv, yi = False, None
        deadline = time.time() + 25
        while time.time() < deadline and not ok_srv:
            time.sleep(1.0)
            ok_srv, yi = serves("kvd3p", "10.80.0.")
        after = kea.sockets_status()
        return ok_srv, (f"before replace: {before.get('status')}; after: {after.get('status')}; "
                        f"offer on kvd3p: {yi}")
    finally:
        kea.stop()


REGRESSION = [
    reg_service_basic,
    reg_config_test_rejects_invalid,
    reg_config_test_no_disruption,
    reg_config_test_no_disruption_queue,
    reg_config_set_follows_kernel,
    reg_re_detect_false_consistent,
]
FEATURE = [
    feat_config_test_sees_new_iface,
    feat_config_test_rejects_deleted_iface,
    feat_config_test_recreated_iface_addresses,
    feat_config_test_addr_change_same_link,
    feat_retry_picks_up_replaced_iface,
    feat_retry_reopens_replaced_serving_iface,
    feat_iface_table_library_checks,
]


def run(fn):
    cleanup_ifaces()
    try:
        ok, detail = fn()
    except Exception as exc:  # noqa: BLE001
        ok, detail = False, f"exception: {exc!r}\n{traceback.format_exc(limit=3)}"
    finally:
        subprocess.run(["pkill", "-x", "kea-dhcp4"], check=False)
        cleanup_ifaces()
    print(f"[{'PASS' if ok else 'FAIL'}] {fn.__name__}: {detail}")
    return ok


def main():
    subprocess.run(["pkill", "-x", "kea-dhcp4"], check=False)
    print("== regression scenarios (must all pass) ==")
    reg = [run(fn) for fn in REGRESSION]
    print("== feature scenarios (fail on unmodified Kea 3.0.3) ==")
    feat = [run(fn) for fn in FEATURE]

    if all(reg):
        reward = sum(feat) / len(feat)
    else:
        reward = 0.0
    print(json.dumps({
        "regression_passed": sum(reg), "regression_total": len(reg),
        "feature_passed": sum(feat), "feature_total": len(feat),
        "reward": reward,
    }))
    os.makedirs(os.path.dirname(REWARD_PATH), exist_ok=True)
    with open(REWARD_PATH, "w") as fh:
        fh.write(f"{reward}\n")


if __name__ == "__main__":
    main()
