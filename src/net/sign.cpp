#include "net/sign.h"
#include <cstdio>
namespace bf::net {
const Key MAKER_KEY = {0x49, 0x3d, 0x76, 0xa2, 0x73, 0xe6, 0xb1, 0xa4, 0x32, 0x63, 0x3b, 0xa4, 0xea, 0xbf, 0x04, 0x33, 0x3f, 0x4b, 0xf9, 0xb7, 0x80, 0x67, 0x98, 0xe1, 0x06, 0xb6, 0xcd, 0x92, 0x11, 0x4c, 0x90, 0x1e};       // private/maker_key.pem holds the other half

static constexpr std::string_view FIRST = "Black Friday files 1\n", SIGNED = "signed "; static constexpr size_t TAIL = 7 + 128 + 1;       // "signed ", the signature, the end of the line
static constexpr std::string_view NAMES[] = {"blackfriday", "blackfriday.pak", "blackfriday_update.pak", "play.sh", "blackfriday.png", "blackfriday.desktop", "README.txt", "LICENSES.txt"};      // and no others, ever
static constexpr u64 LARGEST = 4ull << 30;                  // no file of ours is bigger than this, and all of them together are not either
std::string hex_of(const Key& k) { std::string t; for (const u8 b : k) t += strf("%02x", b); return t; }
static bool from_hex(std::string_view s, u8* out) { for (size_t i = 0; i < s.size(); i++) { const char c = s[i]; const int v = c >= '0' && c <= '9' ? c - '0' : c >= 'a' && c <= 'f' ? c - 'a' + 10 : -1; if (v < 0) return false; out[i / 2] = (u8)(i % 2 ? out[i / 2] | v : v << 4); } return true; }
static bool version_fine(std::string_view v) {              // two to four numbers of up to four digits: 1.2, 1.1.1
    int parts = 1, digits = 0; if (v.empty() || v.size() > 19) return false;
    for (char c : v) { if (c == '.') { if (!digits) return false; parts++; digits = 0; } else if (c >= '0' && c <= '9') { if (++digits > 4) return false; } else return false; }
    return digits && parts >= 2 && parts <= 4;
}
const GameFile* GameList::find(std::string_view name) const { for (const GameFile& f : files) if (f.name == name) return &f; return nullptr; }
u64 GameList::bytes() const { u64 n = 0; for (const GameFile& f : files) n += f.size; return n; }

static bool read_body(std::string_view text, GameList& out) {              // only for a text whose signature was right. Everything can be written in one way only
    if (!text.starts_with(FIRST)) return false;
    text.remove_prefix(FIRST.size());
    auto line = [&](std::string_view& l) { const size_t e = text.find('\n'); if (e == text.npos) return false; l = text.substr(0, e); text.remove_prefix(e + 1); return true; };
    std::string_view l; if (!line(l) || !l.starts_with("version ") || !version_fine(l.substr(8))) return false;
    out.version = l.substr(8);
    while (!text.empty()) {
        if (!line(l) || !l.starts_with("file ")) return false;
        l.remove_prefix(5); const size_t a = l.find(' '), b = a == l.npos ? l.npos : l.find(' ', a + 1); if (b == l.npos) return false;
        const std::string_view name = l.substr(0, a), size = l.substr(a + 1, b - a - 1), sum = l.substr(b + 1); GameFile f;
        if (std::find(std::begin(NAMES), std::end(NAMES), name) == std::end(NAMES) || out.find(name)) return false;
        if (size.empty() || size.size() > 10 || size[0] == '0') return false;
        for (char c : size) { if (c < '0' || c > '9') return false; f.size = f.size * 10 + (u64)(c - '0'); }
        if (sum.size() != 64 || !from_hex(sum, f.sum.data())) return false;
        f.name = name; out.files.push_back(std::move(f)); if (out.bytes() > LARGEST) return false;
    }
    return out.find("blackfriday") && out.find("blackfriday.pak") && out.find("play.sh");
}
bool game_list_read(std::string_view text, GameList& out, const Key& maker) {
    out = {}; if (text.size() > LIST_MAX || text.size() <= TAIL) return false;
    const std::string_view body = text.substr(0, text.size() - TAIL), end = text.substr(text.size() - TAIL); u8 sig[64];
    if (!end.starts_with(SIGNED) || end.back() != '\n' || !from_hex(end.substr(SIGNED.size(), 128), sig) || !ed25519_ok(sig, body.data(), body.size(), maker.data())) return false;
    if (read_body(body, out)) return true;
    out = {}; return false;
}
std::string game_list_write(const GameList& list, const u8 seed[32]) {
    std::string t(FIRST); t += "version " + list.version + "\n"; auto hex = [&](const u8* p, size_t n) { for (size_t i = 0; i < n; i++) t += strf("%02x", p[i]); };
    for (const GameFile& f : list.files) { t += strf("file %s %llu ", f.name.c_str(), (unsigned long long)f.size); hex(f.sum.data(), 32); t += '\n'; }
    u8 sig[64]; ed25519_sign(sig, t.data(), t.size(), seed); t += SIGNED; hex(sig, 64); return t + '\n';
}
int version_order(std::string_view a, std::string_view b) {
    while (!a.empty() || !b.empty()) {
        auto next = [](std::string_view& v) { u32 n = 0; size_t i = 0; for (; i < v.size() && v[i] != '.'; i++) if (v[i] >= '0' && v[i] <= '9' && n < 100000) n = n * 10 + (u32)(v[i] - '0'); v.remove_prefix(std::min(v.size(), i + 1)); return n; };
        const u32 x = next(a), y = next(b); if (x != y) return x < y ? -1 : 1;
    }
    return 0;
}
bool file_sum(const std::string& path, Key& sum, u64& size) {
    FILE* f = std::fopen(path.c_str(), "rb"); if (!f) return false;
    Sha256 s; std::vector<u8> buf(1 << 18); size_t n; while ((n = std::fread(buf.data(), 1, buf.size(), f)) > 0) s.add(buf.data(), n);
    const bool fine = !std::ferror(f); std::fclose(f); size = s.total; sum = s.done(); return fine;
}
std::string game_folder_check(const std::string& folder, GameList& out, const Key& maker) {
    out = {}; std::string text(LIST_MAX + 1, '\0'); FILE* f = std::fopen((folder + "/" + LIST_NAME).c_str(), "rb"); if (!f) return strf("there is no %s", LIST_NAME);
    text.resize(std::fread(text.data(), 1, text.size(), f)); std::fclose(f); if (!game_list_read(text, out, maker)) return strf("%s is not signed by us", LIST_NAME);
    for (const GameFile& g : out.files) { Key sum{}; u64 size = 0; if (!file_sum(folder + "/" + g.name, sum, size)) return g.name + " cannot be read"; if (size != g.size || sum != g.sum) return g.name + " is not the file of version " + out.version; }
    return "";
}
} // namespace bf::net
