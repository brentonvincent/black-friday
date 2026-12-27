#include "asset/json.h"
#include <charconv>
namespace bf {
static const Json g_null;
const Json& Json::operator[](std::string_view key) const { if (type == Object) for (auto& [k, v] : o) if (k == key) return v; return g_null; }
const Json& Json::operator[](size_t i) const { return type == Array && i < a.size() ? a[i] : g_null; }

struct JsonReader {
    std::string_view t; size_t at = 0; int line = 1; std::string err;
    bool fail(const char* what) { if (err.empty()) err = strf("line %d: %s", line, what); return false; }
    void skip() {
        for (;;) {
            while (at < t.size() && (t[at] == ' ' || t[at] == '\t' || t[at] == '\r' || t[at] == '\n')) { line += t[at] == '\n'; at++; }
            if (at + 1 < t.size() && t[at] == '/' && t[at + 1] == '/') { while (at < t.size() && t[at] != '\n') at++; continue; }
            if (at + 1 < t.size() && t[at] == '/' && t[at + 1] == '*') { at += 2; while (at + 1 < t.size() && !(t[at] == '*' && t[at + 1] == '/')) { line += t[at] == '\n'; at++; } at = std::min(at + 2, t.size()); continue; }
            return;
        }
    }
    bool word(std::string_view w) { if (t.substr(at, w.size()) != w) return false; at += w.size(); return true; }
    static void utf8(std::string& s, u32 c) {
        if (c < 0x80) s += (char)c; else if (c < 0x800) { s += (char)(0xC0 | c >> 6); s += (char)(0x80 | (c & 63)); }
        else if (c < 0x10000) { s += (char)(0xE0 | c >> 12); s += (char)(0x80 | (c >> 6 & 63)); s += (char)(0x80 | (c & 63)); }
        else { s += (char)(0xF0 | c >> 18); s += (char)(0x80 | (c >> 12 & 63)); s += (char)(0x80 | (c >> 6 & 63)); s += (char)(0x80 | (c & 63)); }
    }
    bool hex4(u32& v) { if (at + 4 > t.size()) return false; auto r = std::from_chars(t.data() + at, t.data() + at + 4, v, 16); if (r.ptr != t.data() + at + 4) return false; at += 4; return true; }
    bool string(std::string& s) {
        at++; s.clear();
        while (at < t.size() && t[at] != '"') {
            char c = t[at++]; if (c == '\n') return fail("text runs over the end of the line");
            if (c != '\\') { s += c; continue; }
            if (at >= t.size()) break;
            c = t[at++];
            switch (c) {
                case 'n': s += '\n'; break; case 't': s += '\t'; break; case 'r': s += '\r'; break; case 'b': s += '\b'; break; case 'f': s += '\f'; break;
                case 'u': { u32 v = 0, w = 0; if (!hex4(v)) return fail("bad \\u code"); if (v >= 0xD800 && v < 0xDC00 && word("\\u")) { if (!hex4(w)) return fail("bad \\u code"); v = 0x10000 + ((v - 0xD800) << 10) + ((w - 0xDC00) & 0x3FF); } utf8(s, v); break; }
                default: s += c;
            }
        }
        if (at >= t.size()) return fail("text is not closed");
        at++; return true;
    }
    bool value(Json& v, int depth) {
        if (depth > 64) return fail("nested too deep");
        skip(); if (at >= t.size()) return fail("the file ends too early");
        char c = t[at];
        if (c == '{' || c == '[') {
            char end = c == '{' ? '}' : ']'; v.type = c == '{' ? Json::Object : Json::Array; at++;
            for (;;) {
                skip(); if (at >= t.size()) return fail(c == '{' ? "missing }" : "missing ]");
                if (t[at] == end) { at++; return true; }
                if (c == '{') {
                    if (t[at] != '"') return fail("expected a name in quotes");
                    std::string k; if (!string(k)) return false; skip(); if (at >= t.size() || t[at] != ':') return fail("expected ':'"); at++;
                    v.o.emplace_back(std::move(k), Json{}); if (!value(v.o.back().second, depth + 1)) return false;
                } else { v.a.emplace_back(); if (!value(v.a.back(), depth + 1)) return false; }
                skip(); if (at < t.size() && t[at] == ',') at++; else if (at >= t.size() || t[at] != end) return fail("expected ','");
            }
        }
        if (c == '"') { v.type = Json::String; return string(v.s); }
        if (word("true")) { v.type = Json::Bool; v.b = true; return true; }
        if (word("false")) { v.type = Json::Bool; return true; }
        if (word("null")) return true;
        if (c == '+') at++;
        auto r = std::from_chars(t.data() + at, t.data() + t.size(), v.n); if (r.ec != std::errc() || !std::isfinite(v.n)) return fail("expected a value");
        v.type = Json::Number; at = (size_t)(r.ptr - t.data()); return true;
    }
};
bool json_parse(std::string_view text, Json& out, std::string* error) {
    out = {}; JsonReader r; r.t = text; if (text.starts_with("\xEF\xBB\xBF")) r.at = 3;
    bool ok = r.value(out, 0); if (ok) { r.skip(); if (r.at < text.size()) ok = r.fail("extra text after the end"); }
    if (!ok) { out = {}; if (error) *error = r.err; }
    return ok;
}
bool json_load(std::string_view path, Json& out) {
    std::vector<u8> d; std::string p(path), e; out = {}; if (!vfs_read(p, d)) { LOGW("%s not found", p.c_str()); return false; }
    if (!json_parse({(const char*)d.data(), d.size()}, out, &e)) { LOGE("%s: %s", p.c_str(), e.c_str()); return false; }
    return true;
}
} // namespace bf
