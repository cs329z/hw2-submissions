// Library-level checks of IfaceMgr's interface table.
//
// Links against the installed libkea-dhcp++ and drives IfaceMgr directly
// (no kea-dhcp4 process), so it can look at things the black-box scenarios
// cannot: lookups by a stale interface index, leaked socket descriptors,
// addresses and MAC of an interface whose kernel state drifted.  Needs root
// and CAP_NET_ADMIN (creates kvt* interfaces with iproute2).
//
// Only the public IfaceMgr/Iface API that exists in unmodified Kea 3.0.3 is
// used, so it compiles against any solution that keeps that API.

#include <dhcp/iface_mgr.h>
#include <asiolink/io_address.h>
#include <exceptions/exceptions.h>

#include <errno.h>
#include <fcntl.h>
#include <unistd.h>

#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <set>
#include <sstream>
#include <string>
#include <vector>

using namespace isc::dhcp;
using isc::asiolink::IOAddress;

namespace {

int sh(const std::string& cmd) {
    return std::system((cmd + " >/dev/null 2>&1").c_str());
}

std::string readFile(const std::string& path) {
    std::ifstream in(path);
    std::string s;
    std::getline(in, s);
    return s;
}

unsigned kernelIndex(const std::string& name) {
    return static_cast<unsigned>(std::atoi(readFile("/sys/class/net/" + name + "/ifindex").c_str()));
}

std::string kernelMac(const std::string& name) {
    return readFile("/sys/class/net/" + name + "/address");
}

std::set<std::string> kernelV4(const std::string& name) {
    std::set<std::string> out;
    FILE* p = popen(("ip -o -4 addr show dev " + name).c_str(), "r");
    if (!p) {
        return out;
    }
    char buf[512];
    while (fgets(buf, sizeof(buf), p)) {
        std::istringstream line(buf);
        std::string tok;
        while (line >> tok) {
            if (tok == "inet") {
                line >> tok;
                out.insert(tok.substr(0, tok.find('/')));
            }
        }
    }
    pclose(p);
    return out;
}

std::set<std::string> tableV4(const IfacePtr& iface) {
    std::set<std::string> out;
    if (iface) {
        for (auto const& a : iface->getAddresses()) {
            if (a.get().isV4()) {
                out.insert(a.get().toText());
            }
        }
    }
    return out;
}

std::string tableMac(const IfacePtr& iface) {
    if (!iface || iface->getMacLen() == 0) {
        return "";
    }
    char buf[64];
    std::string s;
    for (size_t i = 0; i < iface->getMacLen(); ++i) {
        snprintf(buf, sizeof(buf), "%s%02x", i ? ":" : "", iface->getMac()[i]);
        s += buf;
    }
    return s;
}

std::string join(const std::set<std::string>& s) {
    std::string out = "{";
    for (auto const& x : s) {
        out += (out.size() > 1 ? "," : "") + x;
    }
    return out + "}";
}

size_t countByName(IfaceMgr& mgr, const std::string& name) {
    size_t n = 0;
    for (auto const& iface : mgr.getIfaces()) {
        if (iface->getName() == name) {
            ++n;
        }
    }
    return n;
}

int passed = 0, total = 0;

void check(const std::string& what, bool ok, const std::string& detail = "") {
    ++total;
    passed += ok ? 1 : 0;
    std::cout << (ok ? "  ok   " : "  FAIL ") << what;
    if (!detail.empty()) {
        std::cout << " [" << detail << "]";
    }
    std::cout << std::endl;
}

void cleanup() {
    sh("for i in $(ip -o link | awk -F': ' '{print $2}' | cut -d@ -f1 | grep '^kvt'); do ip link del $i; done");
}

// T1: an interface deleted and re-created gets a new kernel index.  The table
// must hold exactly one object for the name, with the new index and the new
// address, and a lookup by the old index must find nothing.
void t1_replaced_interface(IfaceMgr& mgr) {
    std::cout << "T1 replaced interface (new index, new address)" << std::endl;
    sh("ip link add kvt1 type dummy && ip addr add 10.91.0.1/24 dev kvt1 && ip link set kvt1 up");
    mgr.clearIfaces();
    mgr.detectIfaces();                 // what the server does at startup
    unsigned old_idx = kernelIndex("kvt1");
    IfacePtr before = mgr.getIface("kvt1");
    check("kvt1 detected at startup", before && before->getIndex() == old_idx);

    sh("ip link del kvt1");
    sh("ip link add kvt1 type dummy && ip addr add 10.92.0.1/24 dev kvt1 && ip link set kvt1 up");
    unsigned new_idx = kernelIndex("kvt1");
    mgr.detectIfaces(true);             // what the server does at runtime
    IfacePtr after = mgr.getIface("kvt1");
    check("lookup by name gives the new index", after && after->getIndex() == new_idx,
          "kernel " + std::to_string(new_idx) + " table " +
          std::to_string(after ? after->getIndex() : 0));
    check("lookup by the old index finds nothing", !mgr.getIface(old_idx),
          "old index " + std::to_string(old_idx));
    check("exactly one entry named kvt1", countByName(mgr, "kvt1") == 1,
          std::to_string(countByName(mgr, "kvt1")) + " entries");
    check("addresses match the kernel", tableV4(after) == kernelV4("kvt1"),
          "table " + join(tableV4(after)) + " kernel " + join(kernelV4("kvt1")));
}

// T2: a deleted interface disappears from the table, by name and by index.
void t2_deleted_interface(IfaceMgr& mgr) {
    std::cout << "T2 deleted interface" << std::endl;
    sh("ip link add kvt2 type dummy && ip addr add 10.93.0.1/24 dev kvt2 && ip link set kvt2 up");
    mgr.detectIfaces(true);
    unsigned idx = kernelIndex("kvt2");
    check("kvt2 added by update", mgr.getIface("kvt2") && mgr.getIface(idx));
    sh("ip link del kvt2");
    mgr.detectIfaces(true);
    check("deleted kvt2 gone by name", !mgr.getIface("kvt2"));
    check("deleted kvt2 gone by index", !mgr.getIface(idx));
}

// T3: same name, same index, but the cached state drifted from the kernel
// (addresses replaced, MAC different).  After an update the table must show
// what the kernel has, nothing more.  This also stands in for "the index was
// reused by a different device", which cannot be produced from user space.
void t3_drifted_state(IfaceMgr& mgr) {
    std::cout << "T3 unchanged index, drifted addresses and MAC" << std::endl;
    sh("ip link add kvt3 type dummy && ip addr add 10.94.0.1/24 dev kvt3 && ip link set kvt3 up");
    mgr.detectIfaces(true);
    IfacePtr iface = mgr.getIface("kvt3");
    check("kvt3 present", bool(iface));
    if (!iface) {
        return;
    }
    unsigned idx = iface->getIndex();
    iface->addAddress(IOAddress("10.99.0.1"));          // never on the kernel device
    const uint8_t fake[6] = {0x02, 0xde, 0xad, 0xbe, 0xef, 0x01};
    iface->setMac(fake, sizeof(fake));
    sh("ip addr del 10.94.0.1/24 dev kvt3 && ip addr add 10.95.0.1/24 dev kvt3");

    mgr.detectIfaces(true);
    iface = mgr.getIface("kvt3");
    check("still one entry with the same index", iface && iface->getIndex() == idx &&
          countByName(mgr, "kvt3") == 1);
    check("addresses match the kernel (stale ones dropped)",
          tableV4(iface) == kernelV4("kvt3"),
          "table " + join(tableV4(iface)) + " kernel " + join(kernelV4("kvt3")));
    check("MAC matches the kernel", tableMac(iface) == kernelMac("kvt3"),
          "table " + tableMac(iface) + " kernel " + kernelMac("kvt3"));
}

// T4: a socket opened on an interface that is then deleted and re-created
// belongs to a dead device.  The replacement must not inherit it, and the
// descriptor must be closed (no leak).
void t4_sockets_of_replaced_interface(IfaceMgr& mgr) {
    std::cout << "T4 sockets of a replaced interface" << std::endl;
    sh("ip link add kvt4 type veth peer name kvt4p && ip addr add 10.96.0.1/24 dev kvt4 && "
       "ip link set kvt4 up && ip link set kvt4p up");
    mgr.detectIfaces(true);
    int fd = -1;
    try {
        fd = mgr.openSocket("kvt4", IOAddress("10.96.0.1"), 10067);
    } catch (const std::exception& ex) {
        check("open a socket on kvt4", false, ex.what());
        return;
    }
    IfacePtr before = mgr.getIface("kvt4");
    check("socket registered on kvt4", fd >= 0 && before && before->getSockets().size() == 1);

    sh("ip link del kvt4");
    sh("ip link add kvt4 type veth peer name kvt4p && ip addr add 10.96.0.1/24 dev kvt4 && "
       "ip link set kvt4 up && ip link set kvt4p up");
    mgr.detectIfaces(true);
    IfacePtr after = mgr.getIface("kvt4");
    check("replacement has the new index", after && after->getIndex() == kernelIndex("kvt4"));
    check("replacement did not inherit the dead socket",
          after && after->getSockets().empty(),
          std::to_string(after ? after->getSockets().size() : 0) + " sockets");
    bool closed = (fcntl(fd, F_GETFD) == -1) && (errno == EBADF);
    check("old descriptor was closed (no fd leak)", closed, "fd " + std::to_string(fd));
    if (!closed) {
        close(fd);
    }
    // openSockets4(..., skip_opened=true), which the retry logic uses, asks
    // hasOpenSocket(addr) before opening; a stale answer here means the
    // replacement never gets a socket.
    check("manager no longer believes a socket is open on 10.96.0.1",
          !mgr.hasOpenSocket(IOAddress("10.96.0.1")));
}

} // namespace

int main() {
    cleanup();
    IfaceMgr& mgr = IfaceMgr::instance();
    try {
        t1_replaced_interface(mgr);
        t2_deleted_interface(mgr);
        t3_drifted_state(mgr);
        t4_sockets_of_replaced_interface(mgr);
    } catch (const std::exception& ex) {
        check("no exception escaped", false, ex.what());
    }
    mgr.closeSockets();
    cleanup();
    std::cout << "SUMMARY " << passed << "/" << total << std::endl;
    return (passed == total) ? 0 : 1;
}
