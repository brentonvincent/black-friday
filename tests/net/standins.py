#!/usr/bin/env python3
"""Small stand-ins for the public services, for tests on this PC only.

  standins.py stun   <address> <port>
  standins.py broker <address> <port> [share]  MQTT 3.1.1, QoS 0, no accounts; share: of the messages that get lost, 0 to 1
  standins.py router <lan ip> <wan ip> <lan interface> <wan interface> [upnp] [pmp] [nolease]
                                               UPnP-IGD and NAT-PMP of a home router; opens ports with nft in its own network namespace
"""
import asyncio, random, re, socket, struct, subprocess, sys, time

def stun(addr, port):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.bind((addr, port))
    while True:
        d, (ip, p) = s.recvfrom(2048)
        if len(d) < 20 or d[:2] != b"\0\1" or d[4:8] != b"\x21\x12\xa4\x42": continue
        xip = bytes(a ^ b for a, b in zip(socket.inet_aton(ip), d[4:8])); body = struct.pack(">HHBBH", 0x0020, 8, 0, 1, p ^ 0x2112) + xip
        s.sendto(struct.pack(">HH", 0x0101, len(body)) + d[4:20] + body, (ip, p))

class Broker:
    def __init__(self, drop=0.): self.subs = {}; self.seen = 0; self.drop = drop
    async def client(self, r, w):
        topics = set(); ready = False
        async def packet():
            head = (await r.readexactly(1))[0]; n = shift = 0
            while True:
                b = (await r.readexactly(1))[0]; n |= (b & 127) << shift; shift += 7
                if not b & 128: break
                if shift > 21: raise ValueError
            return head, await r.readexactly(n)
        try:
            while True:
                head, p = await asyncio.wait_for(packet(), 90)
                kind = head >> 4
                if kind == 1:
                    if p[:7] != b"\0\4MQTT\4": break
                    ready = True; w.write(b"\x20\2\0\0")
                elif not ready: break
                elif kind == 8:
                    k = 2; codes = b""
                    while k + 2 < len(p): n = struct.unpack(">H", p[k:k + 2])[0]; t = p[k + 2:k + 2 + n]; topics.add(t); self.subs.setdefault(t, set()).add(w); codes += b"\0"; k += 3 + n
                    w.write(b"\x90" + bytes([2 + len(codes)]) + p[:2] + codes)
                elif kind == 3:
                    n = struct.unpack(">H", p[:2])[0]; t = p[2:2 + n]; self.seen += 1; size = len(p); f = bytes([0x30])
                    while True:
                        b = size & 127; size >>= 7; f += bytes([b | (128 if size else 0)])
                        if not size: break
                    for o in list(self.subs.get(t, ())):
                        if not o.is_closing() and random.random() >= self.drop: o.write(f + p)
                elif kind == 10:
                    k = 2
                    while k + 1 < len(p): n = struct.unpack(">H", p[k:k + 2])[0]; t = p[k + 2:k + 2 + n]; topics.discard(t); self.subs.get(t, set()).discard(w); k += 2 + n
                    w.write(b"\xb0\2" + p[:2])
                elif kind == 12: w.write(b"\xd0\0")
                elif kind == 14: break
                await w.drain()
        except (asyncio.IncompleteReadError, asyncio.TimeoutError, ConnectionError, ValueError): pass
        for t in topics: self.subs[t].discard(w)
        try: w.close()
        except Exception: pass

async def broker(addr, port, drop):
    b = Broker(drop); s = await asyncio.start_server(b.client, addr, port)
    async with s: await s.serve_forever()

def router(lan, wan, lan_if, wan_if, opts):
    def nft(*a): return subprocess.run(["nft", *a], capture_output=True, text=True)
    nft("add", "table", "ip", "igd"); nft("add", "map", "ip", "igd", "ports", "{ type inet_service : ipv4_addr . inet_service ; }")
    nft("add", "chain", "ip", "igd", "pre", "{ type nat hook prerouting priority -110 ; }"); nft("add", "rule", "ip", "igd", "pre", "iifname", wan_if, "meta", "l4proto", "udp", "dnat", "to", "udp", "dport", "map", "@ports")
    table = {}
    def add(ext, ip, inner, word="opened"):
        if ext in table: nft("delete", "element", "ip", "igd", "ports", "{ %d }" % ext)
        table[ext] = (ip, inner); e = nft("add", "element", "ip", "igd", "ports", "{ %d : %s . %d }" % (ext, ip, inner)); print(word, ext, "->", ip, inner, e.stderr.strip(), flush=True)
    def remove(ext):
        if ext in table: del table[ext]; nft("delete", "element", "ip", "igd", "ports", "{ %d }" % ext); print("closed", ext, flush=True)
    if "left" in opts: add(27500, "192.168.1.20", 27500, "old")                  # a hosted game that crashed has left its entry behind
    if "taken" in opts: table[27500] = ("192.168.1.99", 27500); print("foreign", 27500, flush=True)       # another PC in the house uses this port
    async def http(r, w):
        try:
            head = await asyncio.wait_for(r.readuntil(b"\r\n\r\n"), 5); m = re.search(rb"content-length: *(\d+)", head, re.I); body = (await r.readexactly(int(m.group(1)))).decode() if m else ""
            line = head.split(b"\r\n")[0].decode(); code, out = 404, ""
            val = lambda t: (re.search("<%s>([^<]*)</%s>" % (t, t), body) or [None, ""])[1]
            if line.startswith("GET /root.xml"): code, out = 200, '<?xml version="1.0"?><root xmlns="urn:schemas-upnp-org:device-1-0"><device><deviceList><device><deviceList><device><serviceList><service><serviceType>urn:schemas-upnp-org:service:WANIPConnection:1</serviceType><serviceId>x</serviceId><controlURL>/ctl/wan</controlURL><eventSubURL>/evt</eventSubURL></service></serviceList></device></deviceList></device></deviceList></device></root>'
            elif line.startswith("POST /ctl/wan") and "GetExternalIPAddress" in body: code, out = 200, "<s:Envelope><s:Body><u:R><NewExternalIPAddress>%s</NewExternalIPAddress></u:R></s:Body></s:Envelope>" % wan
            elif line.startswith("POST /ctl/wan") and "AddPortMapping" in body:
                ext, to = int(val("NewExternalPort")), (val("NewInternalClient"), int(val("NewInternalPort")))
                if "nolease" in opts and val("NewLeaseDuration") != "0": code, out = 500, "<errorCode>725</errorCode>"
                elif ext in table and ("strict" in opts or table[ext] != to): code, out = 500, "<errorCode>718</errorCode>"
                else: add(ext, *to); code, out = 200, "<ok/>"
            elif line.startswith("POST /ctl/wan") and "GetSpecificPortMappingEntry" in body:
                to = table.get(int(val("NewExternalPort"))); code, out = (200, "<e><NewInternalPort>%d</NewInternalPort><NewInternalClient>%s</NewInternalClient></e>" % (to[1], to[0])) if to else (500, "<errorCode>714</errorCode>")
            elif line.startswith("POST /ctl/wan") and "DeletePortMapping" in body: remove(int(val("NewExternalPort"))); code, out = 200, "<ok/>"
            w.write(("HTTP/1.1 %d X\r\nContent-Type: text/xml\r\nContent-Length: %d\r\nConnection: close\r\n\r\n%s" % (code, len(out), out)).encode()); await w.drain()
        except Exception as e: print("http:", repr(e), flush=True)
        w.close()
    class Ssdp(asyncio.DatagramProtocol):
        def connection_made(self, t): self.t = t
        def datagram_received(self, d, a):
            if d.startswith(b"M-SEARCH") and b"InternetGatewayDevice:1" in d: self.t.sendto(("HTTP/1.1 200 OK\r\nCACHE-CONTROL: max-age=120\r\nST: urn:schemas-upnp-org:device:InternetGatewayDevice:1\r\nLOCATION: http://%s:5431/root.xml\r\n\r\n" % lan).encode(), a)
    class Pmp(asyncio.DatagramProtocol):
        def connection_made(self, t): self.t = t
        def datagram_received(self, d, a):
            now = int(time.monotonic())
            if d == b"\0\0": self.t.sendto(struct.pack(">BBHI", 0, 128, 0, now) + socket.inet_aton(wan), a)
            elif len(d) >= 12 and d[0] == 0 and d[1] == 1:
                inner, ext, life = struct.unpack(">HHI", d[4:12])
                if life: add(ext or inner, a[0], inner)
                else:
                    for e in [e for e, v in table.items() if v == (a[0], inner)]: remove(e)
                self.t.sendto(struct.pack(">BBHIHHI", 0, 129, 0, now, inner, ext or inner, life), a)
    async def run():
        loop = asyncio.get_running_loop()
        if "upnp" in opts:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(("0.0.0.0", 1900)); s.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, socket.inet_aton("239.255.255.250") + socket.inet_aton(lan))
            await loop.create_datagram_endpoint(Ssdp, sock=s); await asyncio.start_server(http, lan, 5431)
        if "pmp" in opts: await loop.create_datagram_endpoint(Pmp, local_addr=(lan, 5351))
        await asyncio.Event().wait()
    asyncio.run(run())

if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) >= 3 and a[0] == "stun": stun(a[1], int(a[2]))
    elif len(a) >= 3 and a[0] == "broker": asyncio.run(broker(a[1], int(a[2]), float(a[3]) if len(a) > 3 else 0.))
    elif len(a) >= 5 and a[0] == "router": router(a[1], a[2], a[3], a[4], a[5:])
    else: sys.exit(__doc__)
