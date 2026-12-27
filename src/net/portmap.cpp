#include "net/portmap.h"
namespace bf::net {
constexpr u32 LIFE = 3600;                                  // seconds the router should keep the entry; renewed at half time
constexpr size_t PAGE_LIMIT = 128 * 1024;
static std::string lower(std::string_view s) { std::string r(s); for (char& c : r) if (c >= 'A' && c <= 'Z') c = (char)(c + 32); return r; }
static bool header(std::string_view head, std::string_view name, std::string_view& value) {
    for (size_t at = 0; at < head.size();) {
        const size_t e = std::min(head.find('\n', at), head.size()); std::string_view line = head.substr(at, e - at); at = e + 1; if (!line.empty() && line.back() == '\r') line.remove_suffix(1);
        const size_t c = line.find(':'); if (c == std::string_view::npos || lower(line.substr(0, c)) != name) continue;
        value = line.substr(c + 1); while (!value.empty() && (value.front() == ' ' || value.front() == '\t')) value.remove_prefix(1);
        while (!value.empty() && (value.back() == ' ' || value.back() == '\t')) value.remove_suffix(1);
        return true;
    }
    return false;
}
static bool split_url(std::string_view url, const Addr& base, Addr& host, std::string& path) {          // absolute, or relative to base
    if (lower(url.substr(0, 7)) == "http://") {
        url.remove_prefix(7); const size_t slash = std::min(url.find('/'), url.size()); if (!addr_parse(url.substr(0, slash), host)) return false;
        if (!host.port) host.port = 80;
        path = slash < url.size() ? std::string(url.substr(slash)) : "/"; return path.size() < 512;
    }
    if (url.empty() || url.size() >= 512 || url.find("://") != std::string_view::npos) return false;
    host = base; path = url[0] == '/' ? std::string(url) : "/" + std::string(url); return true;
}
bool ssdp_location(std::string_view reply, const Addr& from, Addr& host, std::string& path) {
    if (reply.substr(0, 5) != "HTTP/" || reply.size() > 4096) return false;
    std::string_view url; if (!header(reply, "location", url) || !split_url(url, from, host, path)) return false;
    for (char c : path) if ((u8)c <= ' ' || (u8)c >= 127) return false;
    return addr_same_ip(host, from) && addr_near(addr_reach(host));                                        // never let a stranger's answer send us to some other machine
}
bool http_parse(const std::string& got, bool closed, int& status, std::string& body) {
    status = -1; body.clear(); const size_t e = got.find("\r\n\r\n"); if (e == std::string::npos) return closed || got.size() > 16384;
    const std::string_view head = std::string_view(got).substr(0, e + 2), rest = std::string_view(got).substr(e + 4); if (head.size() < 12 || head.substr(0, 5) != "HTTP/") return true;
    const size_t sp = head.find(' '); if (sp == std::string_view::npos || sp + 4 > head.size()) return true;
    int code = 0; for (size_t i = sp + 1; i < sp + 4; i++) { if (head[i] < '0' || head[i] > '9') return true; code = code * 10 + (head[i] - '0'); }
    std::string_view v;
    if (header(head, "transfer-encoding", v) && lower(v).find("chunked") != std::string::npos) {
        for (size_t at = 0;;) {
            const size_t nl = rest.find("\r\n", at); if (nl == std::string_view::npos) return closed || rest.size() - at > 64; size_t len = 0, digits = 0;
            for (size_t i = at; i < nl; i++) { const char c = rest[i]; const int d = c >= '0' && c <= '9' ? c - '0' : c >= 'a' && c <= 'f' ? c - 'a' + 10 : c >= 'A' && c <= 'F' ? c - 'A' + 10 : -1; if (d < 0) break; if (++digits > 6) return true; len = len * 16 + (size_t)d; }
            if (!digits) return true;
            if (!len) { status = code; return true; }
            if (rest.size() - nl - 2 < len + 2) return closed;
            body.append(rest.substr(nl + 2, len)); if (body.size() > PAGE_LIMIT) return true; at = nl + 2 + len + 2;
        }
    }
    if (header(head, "content-length", v)) { size_t len = 0; for (char c : v) { if (c < '0' || c > '9') return true; len = len * 10 + (size_t)(c - '0'); if (len > PAGE_LIMIT) return true; } if (rest.size() < len) return closed; body = std::string(rest.substr(0, len)); status = code; return true; }
    if (!closed) return false;
    body = std::string(rest); status = code; return true;
}
std::string xml_value(std::string_view xml, std::string_view tag) {
    const std::string a = "<" + std::string(tag), b = "</" + std::string(tag) + ">"; size_t s = xml.find(a); if (s == std::string_view::npos) return {};
    s = xml.find('>', s); if (s == std::string_view::npos) return {};
    const size_t e = xml.find(b, s); if (e == std::string_view::npos) return {};
    std::string_view v = xml.substr(s + 1, e - s - 1); while (!v.empty() && (u8)v.front() <= ' ') v.remove_prefix(1); while (!v.empty() && (u8)v.back() <= ' ') v.remove_suffix(1);
    return v.size() < 512 ? std::string(v) : std::string{};
}
bool igd_service(std::string_view xml, std::string& type, std::string& control_url) {
    for (const char* want : {"urn:schemas-upnp-org:service:WANIPConnection:", "urn:schemas-upnp-org:service:WANPPPConnection:"})
        for (size_t at = 0; (at = xml.find("<service>", at)) != std::string_view::npos;) {
            const size_t e = std::min(xml.find("</service>", at), xml.size()); const std::string_view s = xml.substr(at, e - at); at = e; const std::string t = xml_value(s, "serviceType"), u = xml_value(s, "controlURL");
            if (!t.starts_with(want) || u.empty() || t.size() > 80) continue;
            bool ok = true; for (char c : t + u) ok = ok && (u8)c > ' ' && (u8)c < 127 && c != '"' && c != '<'; if (!ok) continue;
            type = t; control_url = u; return true;
        }
    return false;
}

void PortMapper::start(Io& io, u16 inside_port) {
    *this = PortMapper{}; on = true; inside = want = inside_port; began = io.now(); io.gateway(router); pmp = io.udp_open(4, 0, false); ssdp = io.udp_open(4, 0, false); router.port = 0;
    if (router) io.source_for(with_port(router, 1900), me);
}
void PortMapper::again(Io& io) {
    if (!on || closing) return;
    if (at >= Step::Map) { renew_at = io.now() + 1; return; }                                            // he is just making an entry: hear him first
    if (http.sock >= 0) io.close(http.sock);
    http = Http{}; at = Step::Idle; found.clear(); next = 0; searches = pmp_tries = conflicts = 0; search_at = pmp_at = 0; mapped = pmp_ok = upnp_ok = behind_another = replaced = false; pmp_ip = upnp_ip = Addr{}; io.gateway(router); router.port = 0; if (router) io.source_for(with_port(router, 1900), me);
    renew_at = had ? io.now() + 300 : 1e30;                 // a router that has opened a port before is asked until he does it again
}
void PortMapper::drop(Io& io) { if (http.sock >= 0) io.close(http.sock); if (pmp >= 0) io.close(pmp); if (ssdp >= 0) io.close(ssdp); http = Http{}; pmp = ssdp = -1; at = Step::Idle; on = false; }
void PortMapper::upnp_ask(Io& io, Step s, const char* action) { at = s; soap(io, action, strf("<NewRemoteHost></NewRemoteHost><NewExternalPort>%u</NewExternalPort><NewProtocol>UDP</NewProtocol>", entry)); }
void PortMapper::forget(Io& io) { upnp_ask(io, Step::Unmap, "DeletePortMapping"); }
f64 PortMapper::stop(Io& io) {
    if (!on) return 0;
    if (closing) { drop(io); return 0; }
    closing = true; mapped = false;
    if (router && pmp_tries) { const u8 q[12] = {0, 1, 0, 0, (u8)(inside >> 8), (u8)inside}; for (int i = 0; i < 2; i++) io.udp_send(pmp, with_port(router, 5351), q, 12); }       // life 0 = remove. It can only ever concern an entry of this PC, so it does no harm when there is none
    if (at == Step::Map || at == Step::Whose) return .4;    // his answer says whether there is something to remove. It could be the port of somebody else in the house
    if (ours) { forget(io); return .4; }
    if (unsure) { upnp_ask(io, Step::Whose, "GetSpecificPortMappingEntry"); return .4; }
    drop(io); return 0;
}
void PortMapper::got_it(Io& io, const Addr& ip, u16 port, const char* by) {
    if (addr_reach(ip) != Reach::Global) { behind_another = ip.fam != 0; return; }
    if (!mapped) LOGI("net: the router opened a port for us (%s)", by);
    outside = with_port(ip, port); how = by; mapped = had = true; renew_at = io.now() + std::max(60u, (upnp_ok ? (lease ? lease : 7200) : pmp_life) / 2);
}
void PortMapper::pmp_ask(Io& io) { const u8 a[2] = {0, 0}, b[12] = {0, 1, 0, 0, (u8)(inside >> 8), (u8)inside, (u8)(want >> 8), (u8)want, 0, 0, (u8)(LIFE >> 8), (u8)(LIFE & 255)}; if (!pmp_ip) io.udp_send(pmp, with_port(router, 5351), a, 2); io.udp_send(pmp, with_port(router, 5351), b, 12); }
void PortMapper::search(Io& io) {
    // Asking the router directly matters: a PC firewall lets the answer in only when it comes from an address we wrote to, which a multicast question does not count as.
    auto ask = [&](const Addr& to, int iface, const char* what) { const std::string q = strf("M-SEARCH * HTTP/1.1\r\nHOST: %s\r\nMAN: \"ssdp:discover\"\r\nMX: 1\r\nST: %s\r\n\r\n", addr_text(to).c_str(), what); io.udp_send(ssdp, to, q.data(), q.size(), iface); };
    std::vector<Iface> ifs; io.interfaces(ifs);
    for (const char* what : {"urn:schemas-upnp-org:device:InternetGatewayDevice:1", "urn:schemas-upnp-org:service:WANIPConnection:1", "urn:schemas-upnp-org:device:InternetGatewayDevice:2"}) {
        if (router) ask(with_port(router, 1900), 0, what);
        for (const Iface& f : ifs) if (f.addr.fam == 4 && f.multicast && !f.loopback && !f.container) ask(addr4(239, 255, 255, 250, 1900), f.index, what);
    }
}
bool PortMapper::take(int sock, const Addr& from, const u8* d, size_t n, Io& io) {
    if (!on || sock < 0 || (sock != pmp && sock != ssdp)) return false;
    if (closing) return true;
    if (sock == pmp) {
        if (!addr_same_ip(from, router) || from.port != 5351 || n < 12 || d[0] != 0) return true;
        const bool ok = d[2] == 0 && d[3] == 0;
        if (d[1] == 128 && ok) { pmp_ip = Addr{}; pmp_ip.fam = 4; std::memcpy(pmp_ip.ip.data(), d + 8, 4); }
        if (d[1] == 129 && n >= 16) { if (!ok) { pmp_tries = 99; return true; } if ((d[8] << 8 | d[9]) != inside) return true; const u16 got = (u16)(d[10] << 8 | d[11]); pmp_life = std::max(120u, (u32)d[12] << 24 | (u32)d[13] << 16 | (u32)d[14] << 8 | d[15]); if (got) { pmp_ok = true; want = got; } }
        if (pmp_ok && pmp_ip) got_it(io, pmp_ip, want, "NAT-PMP");
        return true;
    }
    Addr host; std::string path; if (!ssdp_location({(const char*)d, n}, from, host, path)) return true;
    for (auto& f : found) if (f.first == host && f.second == path) return true;
    if (found.size() < 6) found.emplace_back(host, path);
    return true;
}
void PortMapper::request(Io& io, const Addr& to, const std::string& method, const std::string& path, const std::string& action, const std::string& body) {
    if (http.sock >= 0) io.close(http.sock);
    http = Http{}; http.since = io.now(); http.sock = io.tcp_open(to); http.failed = http.sock < 0;
    http.send = method + " " + path + " HTTP/1.1\r\nHost: " + addr_text(to) + "\r\nConnection: close\r\n"; if (!action.empty()) http.send += "Content-Type: text/xml; charset=\"utf-8\"\r\nSOAPAction: \"" + action + "\"\r\n";
    if (method == "POST") http.send += strf("Content-Length: %zu\r\n", body.size());
    http.send += "\r\n" + body;
}
void PortMapper::soap(Io& io, const char* action, const std::string& args) {
    request(io, control, "POST", control_path, service + "#" + action, strf("<?xml version=\"1.0\"?>\r\n<s:Envelope xmlns:s=\"http://schemas.xmlsoap.org/soap/envelope/\" s:encodingStyle=\"http://schemas.xmlsoap.org/soap/encoding/\"><s:Body><u:%s xmlns:u=\"%s\">%s</u:%s></s:Body></s:Envelope>\r\n", action, service.c_str(), args.c_str(), action));
}
void PortMapper::http_step(Io& io) {
    if (http.sock < 0 || http.done || http.failed) return;
    bool closed = io.tcp_state(http.sock) == TcpState::Closed; if (io.now() - http.since > 4) { http.failed = true; return; }
    while (!closed && http.sent < http.send.size()) { const int k = io.tcp_send(http.sock, http.send.data() + http.sent, http.send.size() - http.sent); if (k < 0) closed = true; if (k <= 0) break; http.sent += (size_t)k; }
    u8 b[4096]; for (int k; (k = io.tcp_recv(http.sock, b, sizeof b)) != 0;) { if (k < 0) { closed = true; break; } http.got.append((const char*)b, (size_t)k); if (http.got.size() > PAGE_LIMIT * 2) { http.failed = true; return; } }
    if (http_parse(http.got, closed, http.status, http.body)) { http.done = http.status > 0; http.failed = !http.done; io.close(http.sock); http.sock = -1; }
}
void PortMapper::upnp_next(Io& io) { if (next >= found.size()) { at = Step::Idle; return; } auto& f = found[next++]; at = Step::Describe; request(io, f.first, "GET", f.second, "", ""); }
void PortMapper::upnp_map(Io& io) {
    at = Step::Map; entry = want; soap(io, "AddPortMapping", strf("<NewRemoteHost></NewRemoteHost><NewExternalPort>%u</NewExternalPort><NewProtocol>UDP</NewProtocol><NewInternalPort>%u</NewInternalPort><NewInternalClient>%s</NewInternalClient><NewEnabled>1</NewEnabled><NewPortMappingDescription>udp session</NewPortMappingDescription><NewLeaseDuration>%u</NewLeaseDuration>", entry, inside, addr_text(me, false).c_str(), lease));
}
void PortMapper::other_port(Io& io) { if (conflicts++ >= 3) return upnp_next(io); u16 r; io.random(&r, 2); want = (u16)(20000 + r % 40000); ours = unsure = false; upnp_map(io); }              // that one belongs to somebody else in the house
void PortMapper::upnp_result(Io& io) {
    const bool good = http.done && http.status == 200; const std::string body = http.body;
    const std::string code = good ? "" : xml_value(body, "errorCode"); const bool taken = code == "718";
    if (at == Step::Map) { ours = good || (ours && !taken); unsure = taken || (!good && !http.done); }
    if (at == Step::Whose) { ours = good && xml_value(body, "NewInternalClient") == addr_text(me, false) && xml_value(body, "NewInternalPort") == std::to_string(inside); unsure = false; }
    if (closing) { if (at == Step::Unmap) drop(io); else if (ours) forget(io); else if (unsure) upnp_ask(io, Step::Whose, "GetSpecificPortMappingEntry"); else drop(io); return; }
    if (at == Step::Whose) { if (!ours) return other_port(io); replaced = true; return forget(io); }
    if (at == Step::Unmap) { ours = false; return upnp_map(io); }
    if (at == Step::Describe) {
        const Addr base = found[next - 1].first; std::string url, type; Addr host; if (!good || !igd_service(body, type, url) || !split_url(url, base, host, control_path) || !addr_same_ip(host, base)) return upnp_next(io);
        control = host; service = type; if (!io.source_for(control, me)) return upnp_next(io);
        at = Step::Address; soap(io, "GetExternalIPAddress", ""); return;
    }
    if (at == Step::Address) { if (!good || !addr_parse(xml_value(body, "NewExternalIPAddress"), upnp_ip) || upnp_ip.fam != 4) return upnp_next(io); if (addr_reach(upnp_ip) != Reach::Global) { behind_another = true; return upnp_next(io); } return upnp_map(io); }
    if (at == Step::Map) {
        if (good) { upnp_ok = true; at = Step::Idle; got_it(io, upnp_ip, entry, "UPnP"); return; }
        if (code == "725" && lease) { lease = 0; return upnp_map(io); }                              // this router only knows entries that stay; we remove ours ourselves
        if (taken && !replaced) return upnp_ask(io, Step::Whose, "GetSpecificPortMappingEntry");         // an old one of ours, perhaps from a game that crashed? Most routers renew it, some insist that it has to go first
        if (taken || code == "501") return other_port(io);
        return upnp_next(io);
    }
}
void PortMapper::step(Io& io) {
    if (!on) return;
    const f64 now = io.now();
    if (!closing) {
        if (router && !pmp_ok && pmp_tries < 5 && now >= pmp_at) { pmp_ask(io); pmp_at = now + .25 * (1 << pmp_tries++); }
        if (searches < 3 && now >= search_at && !upnp_ok) { search(io); search_at = now + .8 * (1 << searches++); }
        if (at == Step::Idle && !upnp_ok && !mapped && next < found.size()) upnp_next(io);
        if (now >= renew_at) again(io);
    }
    if (at != Step::Idle) { http_step(io); if (http.done || http.failed) upnp_result(io); }
}
} // namespace bf::net
