#!/usr/bin/env python3
"""Two real homes on this PC: the real program, real Linux routers, Omarchy's firewall on both PCs, delay and loss on both lines.

Everything lives in private network namespaces (no rights needed, nothing on the real network or in the system's settings is touched) and disappears
with the processes.    usage: lab.py <test_net_peer> [--quick] [--jobs N] [--only "upnp / normal; same home"] [--seconds S]

    pcA -- routerA --+                    +-- routerB -- pcB         home:     192.168.1.0/24 on both sides, as in real life
                     +-- "the internet" --+                         internet: 3 MQTT brokers, 2 STUN servers (tests/net/standins.py)
"""
import argparse, json, os, signal, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); STAND = os.path.join(HERE, "standins.py")
BROKERS = ["198.51.100.10", "198.51.100.11", "198.51.100.12"]; STUNS = ["198.51.100.30", "198.51.100.31"]

# name -> how the home router rewrites addresses. Linux keeps the port when it can, so plain masquerade is the normal home router; fully-random gives every destination another port.
ROUTERS = {
    "normal":    dict(nat="masquerade"),
    "upnp":      dict(nat="masquerade", helper=["upnp"]),
    "nat-pmp":   dict(nat="masquerade", helper=["pmp"]),
    "open":      dict(nat="masquerade", dmz=True),
    "difficult": dict(nat="masquerade fully-random"),
    "diff+upnp": dict(nat="masquerade fully-random", helper=["upnp", "nolease"]),
    "provider":  dict(nat="masquerade", isp="masquerade fully-random"),      # an easy router behind a difficult one of the internet provider (CGNAT)
    "public":    dict(none=True),                                           # the PC itself has the public address
}
SPECIAL = {                                                 # not with every other kind, only in cases of their own
    "strict, old entry": dict(nat="masquerade", helper=["upnp", "strict", "nolease", "left"]),      # renews nothing, and still has the entry of a game that crashed
    "port taken":        dict(nat="masquerade", helper=["upnp", "taken"]),                          # another PC in the house has our port
}
# What Omarchy's ufw does by default, as nft rules: only answers come in, plus ping, mDNS, the UPnP group and LocalSend.
UFW = """table inet ufw {
 chain input { type filter hook input priority 0; policy drop;
  iifname "lo" accept; ct state established,related accept; ct state invalid drop; meta l4proto { icmp, ipv6-icmp } accept;
  ip daddr 224.0.0.251 udp dport 5353 accept; ip daddr 239.255.255.250 udp dport 1900 accept; ip6 daddr ff02::fb udp dport 5353 accept; ip6 daddr ff02::f udp dport 1900 accept; meta l4proto { tcp, udp } th dport 53317 accept; }
}
"""

def sh(cmd, **k):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, **k)
    if r.returncode: raise RuntimeError(cmd + "\n" + r.stderr)
    return r.stdout

class Lab:
    """Runs inside `unshare -Urnm`: we are root of a network that contains only us."""
    def __init__(self, rate=0): self.more = f" rate {rate}mbit" if rate else ""; self.procs = []; sh("mount -t tmpfs none /run && ip link set lo up")
    def ns(self, n): sh(f"ip netns add {n} && ip -n {n} link set lo up"); sh(f"ip netns exec {n} sysctl -qw net.ipv4.ip_forward=1 net.ipv6.conf.all.disable_ipv6={0 if self.v6 else 1} net.ipv4.conf.all.rp_filter=0")
    def spawn(self, ns, cmd, **k): p = subprocess.Popen((["ip", "netns", "exec", ns] if ns else []) + cmd, preexec_fn=lambda: __import__("ctypes").CDLL(None).prctl(1, signal.SIGKILL), **k); self.procs.append(p); return p
    def build(self, a, b, same_home=False, delay=20, loss=1.0, jitter=3, firewall=True, v6=False, drop=(0, 0, 0)):
        self.v6 = v6; self.ns("inet"); sh("ip -n inet link add core type bridge && ip -n inet link set core up && ip -n inet addr add 203.0.113.254/24 dev core")
        for ip in BROKERS + STUNS: sh(f"ip -n inet addr add {ip}/32 dev lo")
        for ip, share in zip(BROKERS, drop): self.spawn("inet", [sys.executable, STAND, "broker", ip, "1883", str(share)])
        for ip in STUNS: self.spawn("inet", [sys.executable, STAND, "stun", ip, "3478"])
        for side, kind, n in (("A", a, 1), ("B", b, 2)):
            if same_home and side == "B": self.pc("B", "rA", 21, firewall); continue
            self.home(side, (ROUTERS | SPECIAL)[kind], n, delay, loss, jitter, firewall)
        time.sleep(.6)
    def wire(self, ns, dev, peer_ns, peer, addr, gw, bad):
        sh(f"ip -n {ns} link add {dev} type veth peer name {peer} netns {peer_ns} && ip -n {ns} link set {dev} up && ip -n {peer_ns} link set {peer} up && ip -n {ns} addr add {addr} dev {dev}" + (f" && ip -n {ns} route add default via {gw}" if gw else ""))
        if bad: sh(f"ip netns exec {ns} tc qdisc add dev {dev} root netem {bad}{self.more}"); sh(f"ip netns exec {peer_ns} tc qdisc add dev {peer} root netem {bad}{self.more}")
    def home(self, side, kind, n, delay, loss, jitter, firewall):
        bad = f"delay {delay / 2}ms {jitter / 2}ms loss {loss / 2}%"; r = "r" + side; up, wan_ip, gw = "inet", f"203.0.113.{n}", "203.0.113.254"
        if kind.get("none"):
            pc = "pc" + side; self.ns(pc); self.wire(pc, "eth0", "inet", "to" + side, wan_ip + "/24", gw, bad); sh(f"ip -n inet link set to{side} master core")
            if firewall: self.nft(pc, UFW)
            return
        self.ns(r)
        if kind.get("isp"):
            isp = "isp" + side; self.ns(isp); self.wire(isp, "wan", "inet", "to" + side, wan_ip + "/24", gw, bad); sh(f"ip -n inet link set to{side} master core"); self.nft(isp, "table ip nat {\n chain post { type nat hook postrouting priority 100; oifname \"wan\" %s; }\n}\n" % kind["isp"])
            self.wire(r, "wan", isp, "cust", f"100.64.{n}.2/24", f"100.64.{n}.1", None); sh(f"ip -n {isp} addr add 100.64.{n}.1/24 dev cust"); wan_ip = f"100.64.{n}.2"
        else: self.wire(r, "wan", "inet", "to" + side, wan_ip + "/24", gw, bad); sh(f"ip -n inet link set to{side} master core")
        sh(f"ip -n {r} link add lan type bridge && ip -n {r} link set lan up && ip -n {r} addr add 192.168.1.1/24 dev lan"); dmz = "chain pre { type nat hook prerouting priority -100; iifname \"wan\" udp dport 1024-65535 dnat to 192.168.1.20; }\n" if kind.get("dmz") else ""
        self.nft(r, "table ip nat {\n chain post { type nat hook postrouting priority 100; oifname \"wan\" %s; }\n%s}\n" % (kind["nat"], dmz))
        self.nft(r, "table inet guard {\n chain through { type filter hook forward priority 0; policy drop; iifname \"lan\" accept; ct state established,related accept; ct status dnat accept; }\n chain inside { type filter hook input priority 0; policy drop; iifname { \"lan\", \"lo\" } accept; ct state established,related accept; meta l4proto icmp accept; }\n}\n")
        if kind.get("helper"): self.spawn(r, [sys.executable, STAND, "router", "192.168.1.1", wan_ip, "lan", "wan"] + kind["helper"], stdout=open(f"/run/router{side}.log", "w"))
        self.pc(side, r, 20, firewall)
    def pc(self, side, r, host, firewall):
        pc = "pc" + side; self.ns(pc); self.wire(pc, "eth0", r, "p" + side, f"192.168.1.{host}/24", "192.168.1.1", None); sh(f"ip -n {r} link set p{side} master lan")
        if firewall: self.nft(pc, UFW)
    def nft(self, ns, rules): subprocess.run(["ip", "netns", "exec", ns, "nft", "-f", "-"], input=rules, text=True, check=True)
    def play(self, peer, seconds, host_args=(), join_args=(), during=None):
        common = ["--brokers", ",".join(b + ":1883" for b in BROKERS), "--stuns", ",".join(s + ":3478" for s in STUNS), "--seconds", str(seconds)]
        h = self.spawn("pcA", [peer, "host", "--room", "Sam's store", "--password", "mop-bucket-27", *common, *host_args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True); time.sleep(2.5)
        j = self.spawn("pcB", [peer, "join", "--room", "SAMS STORE", "--password", "Mop Bucket 27", *common, *join_args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if during: during(self)
        out = []
        for p in (h, j):
            try: o, e = p.communicate(timeout=seconds + 70)
            except subprocess.TimeoutExpired: p.kill(); o, e = p.communicate()
            line = [l for l in o.splitlines() if l.startswith("{")]; out.append((json.loads(line[-1]) if line else {}, e))
        return out
    def close(self):
        for p in self.procs:
            if p.poll() is None: p.kill()

def one(spec):                                              # the inner side: a network of its own per case
    lab = Lab(); s = json.loads(spec); during = None
    try:
        lab.build(s["a"], s["b"], **s.get("build", {}))
        if s.get("cut"):                                    # after some seconds of play no UDP passes between the two homes any more
            def during(l): time.sleep(s["cut"]); l.nft("inet", "table bridge cut {\n chain f { type filter hook forward priority 0; ether type ip ip protocol udp drop; }\n}\n")
        r = lab.play(s["peer"], s["seconds"], s.get("host", []), s.get("join", []), during=during)
        time.sleep(.4)                                      # a router notes the removal of its port a moment after the game has ended
        logs = {k: open(f"/run/router{k}.log").read() for k in "AB" if os.path.exists(f"/run/router{k}.log")}
        print(json.dumps(dict(host=r[0][0], join=r[1][0], host_log=r[0][1][-3000:], join_log=r[1][1][-3000:], routers=logs)))
    finally: lab.close()

def run(spec):
    p = subprocess.run(["unshare", "-Urnm", "--kill-child", "--fork", sys.executable, os.path.abspath(__file__), "--one", json.dumps(spec)], capture_output=True, text=True, timeout=200)
    try: return json.loads(p.stdout.splitlines()[-1])
    except Exception: return dict(host={}, join={}, host_log=p.stderr[-2000:], join_log="", routers={})

def judge(r, want, least=0):
    h, j = r["host"], r["join"]; bad = []
    if not (h.get("joined") and j.get("joined")): return ["did not connect: host '%s' / joiner '%s'" % (h.get("status"), j.get("status"))]
    if j["path"] not in want: bad.append("path " + j["path"])
    for a, b in ((h, j), (j, h)):
        if b["loose_in"] < least: bad.append("only %d snapshots" % b["loose_in"])
        if b["rel_in"] != a["rel_out"] or not b["in_order"]: bad.append("reliable %d of %d%s" % (b["rel_in"], a["rel_out"], "" if b["in_order"] else ", wrong order"))
    for side, log in r["routers"].items():                  # a port that a router opened for us must be closed again when the game ends
        open_ports = set(); foreign = set()
        for l in log.splitlines():
            w = l.split()
            if w[:1] == ["opened"]: open_ports.add(w[1])
            if w[:1] == ["old"] and side == "A": open_ports.add(w[1])                  # the host takes it over, and removes it at the end. A joiner has another port and leaves it alone
            if w[:1] == ["foreign"]: foreign.add(w[1])
            if w[:1] == ["closed"] and w[1] in foreign: bad.append("closed the port of another PC: " + w[1])
            if w[:1] == ["closed"]: open_ports.discard(w[1])
        if open_ports: bad.append("port left open: " + ", ".join(sorted(open_ports)))
    return bad

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("peer", nargs="?"); ap.add_argument("--one"); ap.add_argument("--quick", action="store_true"); ap.add_argument("--jobs", type=int, default=4); ap.add_argument("--only"); ap.add_argument("--seconds", type=float, default=6); a = ap.parse_args()
    if a.one: return one(a.one)
    peer = os.path.abspath(a.peer); easy = ["normal", "upnp", "nat-pmp", "open", "public"]; cases = []; add = lambda name, x, y, want, **k: cases.append((name, dict(a=x, b=y, peer=peer, seconds=a.seconds, **k), want))
    kinds = ["normal", "open", "difficult"] if a.quick else list(ROUTERS)
    for x in kinds:
        for y in kinds:
            hard = [k in ("difficult", "provider") for k in (x, y)]; add(f"{x} / {y}", x, y, ["relay"] if all(hard) else ["direct", "relay"] if "diff+upnp" in (x, y) and any(hard) else ["direct"])
    add("same home", "normal", "normal", ["home"], build=dict(same_home=True)); add("same home, typed address", "normal", "normal", ["home"], build=dict(same_home=True), join=["--address", "192.168.1.20"])
    name = ["--room", "Sam's store"]                        # from the list the joiner takes exactly this one
    add("public room, by its name", "normal", "normal", ["direct"], host=["--public"], join=["--public"]); add("public room, from the list", "normal", "upnp", ["direct"], host=["--public"], join=["--public", "--list", *name]); add("public room, relay", "difficult", "provider", ["relay"], host=["--public"], join=["--public", "--list", *name])
    add("same home, public, list", "normal", "normal", ["home"], build=dict(same_home=True), host=["--public"], join=["--public", "--list", *name]); add("same home, locked, list", "normal", "normal", ["home"], build=dict(same_home=True), join=["--list", *name])
    add("80 ms, 3 % loss", "normal", "normal", ["direct"], build=dict(delay=40, loss=1.5, jitter=6)); add("80 ms, 3 % loss, relay", "difficult", "difficult", ["relay"], build=dict(delay=40, loss=1.5, jitter=6)); add("no firewalls", "normal", "difficult", ["direct"], build=dict(firewall=False))
    for kind in SPECIAL: add(f"{kind} / difficult", kind, "difficult", ["direct"]); add(f"difficult / {kind}", "difficult", kind, ["direct"])
    for i in range(3): add(f"relay {i + 1} loses a third", "difficult", "difficult", ["relay"], build=dict(drop=[.33 if k == i else 0 for k in range(3)]), least=150); cases[-1][1]["seconds"] = 20           # a relay carries ten a second; whoever stays on the bad one gets 130
    add("direct way cut after 9 s", "normal", "normal", ["relay"], cut=9); cases[-1][1]["seconds"] = 26
    if a.only:
        names = [c[0] for c in cases]; only = [n.strip() for n in a.only.split(";")]; wrong = [n for n in only if n not in names]; cases = [c for c in cases if c[0] in only]
        if wrong: sys.exit("no such case: %s\nthere are: %s" % ("; ".join(wrong), " | ".join(names)))
    print("%-28s %-7s %7s %7s  %-26s %-26s %s" % ("host / joiner", "way", "connect", "ping", "snapshots: got, delay", "reliable: got, delay", "host sends")); failed = 0; worst = 0
    with ThreadPoolExecutor(a.jobs) as ex:
        for (name, spec, want), r in zip(cases, ex.map(run, [c[1] for c in cases])):
            bad = judge(r, want, spec.get("least", 0)); h, j = r["host"], r["join"]
            if h.get("joined") and j.get("joined"): worst = max(worst, j["seconds"]); print("%-28s %-7s %5.1f s %4.0f ms  %3d of %3d %4.0f/%4.0f ms     %3d of %3d %4.0f/%4.0f ms     %3.0f kbit/s   %s" % (name, j["path"], j["seconds"], j["rtt_ms"], j["loose_in"], h["loose_out"], j["loose_ms"][0], j["loose_ms"][1], j["rel_in"], h["rel_out"], j["rel_ms"][0], j["rel_ms"][2], h["kbps_out"], "; ".join(bad) or "ok"))
            else: print("%-28s FAILED  %s" % (name, "; ".join(bad)))
            if bad: failed += 1; print("   host:   " + str(h.get("facts")) + "\n   joiner: " + str(j.get("facts"))); print("\n".join("      " + l for l in (r["host_log"][-1200:] + r["join_log"][-1200:]).splitlines()))
            for k, l in r["routers"].items():
                if l.strip(): print("   router %s: %s" % (k, "; ".join(l.split("\n")[:4])[:150]))
            sys.stdout.flush()
    print("%d cases, %d failed, slowest connection %.1f s" % (len(cases), failed, worst)); sys.exit(1 if failed else 0)
if __name__ == "__main__": main()
