#include "net/room.h"
#include "net/os.h"
namespace bf::net {
// ---- letters ----
static bool letter(std::string_view s, size_t& i, u32& cp) {   // the next letter of UTF-8, strictly: no overlong forms, no halves, nothing outside Unicode. false: a broken byte, skipped
    const u8 c = (u8)s[i]; const size_t n = c < 0x80 ? 1 : c >= 0xC2 && c < 0xE0 ? 2 : (c & 0xF0) == 0xE0 ? 3 : c >= 0xF0 && c < 0xF5 ? 4 : 0;
    cp = n == 1 ? c : n == 2 ? c & 31u : n == 3 ? c & 15u : c & 7u; bool ok = n && i + n <= s.size();
    for (size_t k = 1; ok && k < n; k++) { const u8 x = (u8)s[i + k]; ok = (x & 0xC0) == 0x80; cp = cp << 6 | (x & 63u); }
    ok = ok && !(n == 3 && (cp < 0x800 || (cp >= 0xD800 && cp < 0xE000))) && !(n == 4 && (cp < 0x10000 || cp > 0x10FFFF));
    i += ok ? n : 1; return ok;
}
static bool in(u32 c, u32 a, u32 b) { return c >= a && c <= b; }
static bool is_space(u32 c) { return c == ' ' || c == 0xA0 || c == 0x1680 || in(c, 0x2000, 0x200A) || c == 0x202F || c == 0x205F || c == 0x3000; }
static bool is_mark(u32 c) { return in(c, 0x300, 0x36F) || in(c, 0x483, 0x489) || in(c, 0x1AB0, 0x1AFF) || in(c, 0x1DC0, 0x1DFF) || in(c, 0x20D0, 0x20FF) || in(c, 0xFE20, 0xFE2F); }       // accents that sit on the letter before
static bool is_hidden(u32 c) {                              // control characters, marks that turn the direction of writing, fillers, letters of private fonts (the game's own icons)
    return c < 0x20 || in(c, 0x7F, 0x9F) || c == 0xAD || c == 0x34F || c == 0x61C || in(c, 0x115F, 0x1160) || in(c, 0x17B4, 0x17B5) || in(c, 0x180B, 0x180F) || in(c, 0x200B, 0x200F) || in(c, 0x2028, 0x202E) || in(c, 0x2060, 0x206F) || c == 0x2800 || c == 0x3164
        || in(c, 0xE000, 0xF8FF) || in(c, 0xFDD0, 0xFDEF) || in(c, 0xFE00, 0xFE0F) || c == 0xFEFF || c == 0xFFA0 || in(c, 0xFFF0, 0xFFFF) || in(c, 0x1BCA0, 0x1BCA3) || in(c, 0x1D173, 0x1D17A) || (c & 0xFFFE) == 0xFFFE || c >= 0xE0000;
}
static bool is_apostrophe(u32 c) { return c == '\'' || c == '`' || c == 0xB4 || in(c, 0x2018, 0x201B) || c == 0x2BC || c == 0x2B9 || c == 0x2BB || c == 0x2032 || c == 0xFF07; }       // phones and chat programs put other ones in by themselves
static bool is_dash(u32 c) { return c == '-' || c == '_' || c == 0xAD || in(c, 0x2010, 0x2015) || c == 0x2212 || c == 0xFE58 || c == 0xFE63 || c == 0xFF0D; }
std::string clean_text(std::string_view s, size_t letters, size_t bytes) {
    std::string r; size_t n = 0; bool space = false, marked = true;                          // space: one is due before the next letter; marked: no further accent on this letter
    for (size_t i = 0; i < s.size();) {
        const size_t from = i; u32 c; if (!letter(s, i, c) || is_hidden(c)) continue;
        if (is_space(c)) { space = !r.empty(); continue; }
        if (is_mark(c)) { if (marked || space) continue; marked = true; } else marked = false;
        const size_t gap = space ? 1 : 0; if (n + gap + 1 > letters || r.size() + gap + (i - from) > bytes) break;
        if (gap) r += ' ';
        r.append(s.substr(from, i - from)); n += gap + 1; space = false;
    }
    return r;
}
std::string clean_name(std::string_view s) { return clean_text(s, 23, 23); }
std::string room_name(std::string_view s) { return clean_text(s, ROOM_NAME_MAX, ROOM_NAME_MAX * 4); }
std::string room_fold(std::string_view s) {
    std::string r;
    for (size_t i = 0; i < s.size();) {
        const size_t from = i; u32 c; if (!letter(s, i, c) || is_hidden(c) || is_space(c) || is_dash(c) || is_apostrophe(c)) continue;
        if (in(c, 'A', 'Z')) r += (char)(c + 32); else if (in(c, 0xC0, 0xDE) && c != 0xD7) { r += s[from]; r += (char)(s[from + 1] + 32); } else r.append(s.substr(from, i - from));      // the second: letters like E with an accent
    }
    return r;
}
int count_letters(std::string_view s) { int n = 0; for (size_t i = 0; i < s.size();) { u32 c; n += letter(s, i, c); } return n; }
static int count_letters_or_digits(std::string_view s) { int n = 0; for (size_t i = 0; i < s.size();) { u32 c; if (letter(s, i, c)) n += in(c, '0', '9') || in(c, 'a', 'z') || in(c, 'A', 'Z') || (c >= 0xAA && !is_mark(c) && !is_dash(c) && !is_apostrophe(c) && !is_space(c) && !is_hidden(c)); } return n; }

std::string room_key_text(std::string_view name, std::string_view password) { return "room v1" + std::string(1, '\0') + room_fold(name.substr(0, 1000)) + std::string(1, '\0') + room_fold(password.substr(0, 1000)); }
std::string room_key_text(u64 bits) { return "public room v1" + std::string(1, '\0') + strf("%010llx", (unsigned long long)(bits & 0xFFFFFFFFFFull)); }
static Secrets split(const Key& master) {
    Secrets s; u8 topic[16]; hkdf_expand(master, "topic", topic, 16); hkdf_expand(master, "signal", s.signal.data(), 32); hkdf_expand(master, "psk", s.psk.data(), 32);
    for (u8 b : topic) s.topic += strf("%02x", b);
    return s;
}
bool secrets_from_text(std::string_view text, Secrets& out) { Key master; if (!scrypt(text.data(), text.size(), "meeting v1", 10, 1u << 17, 8, 1, master.data(), 32)) return false; out = split(master); wipe(master.data(), 32); return true; }
const Secrets& list_secrets() { static const Secrets s = split(sha256("room list v1", 12)); return s; }

// ---- passwords ----
bool password_is_common(std::string_view p) {               // the ones at the top of every list of stolen passwords, and what people think of first in this game
    static constexpr const char* LIST[] = {"password", "passwort", "pass", "passw0rd", "p@ssw0rd", "password1", "password12", "password123", "letmein", "welcome", "admin", "login", "master", "hello", "hello123", "secret", "qwerty", "qwerty123", "qwertyuiop", "qwertz", "azerty", "asdf", "asdfgh", "asdfghjkl", "zxcvbn", "zxcvbnm", "qazwsx", "1q2w3e", "1q2w3e4r", "1q2w3e4r5t", "1qaz2wsx", "q1w2e3r4", "abc123", "abcd1234", "a1b2c3", "a1b2c3d4", "test", "test123", "test1234", "iloveyou", "monkey", "dragon", "shadow", "sunshine", "princess", "football", "baseball", "basketball", "soccer", "hockey", "whatever", "trustno1", "freedom", "michael", "jordan", "jordan23", "jennifer", "jessica", "ashley", "daniel", "charlie", "thomas", "robert", "matthew", "andrew", "joshua", "george", "hunter", "hunter2", "ranger", "killer", "buster", "ginger", "pepper", "summer", "winter", "spring", "autumn", "flower", "cookie", "cheese", "banana", "orange", "purple", "internet", "computer", "access", "changeme", "default", "guest", "root", "user", "blackfriday", "friday", "game", "gamer", "player", "zombie", "zombies", "store", "room", "brother", "brothers", "bro", "family", "friend", "friends"};
    for (const char* w : LIST) if (p == w) return true;
    if (p.size() < 40) for (const char* row : {"01234567890123456789", "98765432109876543210", "abcdefghijklmnopqrstuvwxyz", "qwertyuiop", "asdfghjkl", "zxcvbnm"}) if (std::string_view(row).find(p) != std::string_view::npos) return true;
    bool same = true; for (char c : p) same = same && c == p[0]; if (same) return true;     // aaaa, 1111
    for (size_t k = 1; k <= 3; k++) if (p.size() >= 2 * k && p.size() % k == 0) { bool again = true; for (size_t i = k; i < p.size(); i++) again = again && p[i] == p[i - k]; if (again) return true; }     // 1212, abcabc
    return false;
}
} // namespace bf::net

namespace bf {
using namespace net;
static bool ends_in_port(std::string_view t) { const size_t c = t.rfind(':'); if (c == std::string_view::npos || c + 1 >= t.size() || t.size() - c > 6 || t.substr(0, c).find('.') == std::string_view::npos) return false; for (char ch : t.substr(c + 1)) if (ch < '0' || ch > '9') return false; for (char ch : t.substr(0, c)) if (!((ch >= 'a' && ch <= 'z') || (ch >= 'A' && ch <= 'Z') || (ch >= '0' && ch <= '9') || ch == '.' || ch == '-')) return false; return true; }
bool net_is_address(std::string_view t) {
    while (!t.empty() && (u8)t.front() <= ' ') t.remove_prefix(1);
    t = t.substr(0, t.find_first_of(" \t\r\n")); Addr a; return (addr_parse(t, a) && addr_reach(a) != Reach::Bad) || ends_in_port(t);
}
bool net_room_check(const NetRoom& r, std::string* why) {
    std::string dummy; std::string& w = why ? *why : dummy; w.clear();
    if (clean_text(r.name, 1000, 4000).empty()) { w = "Give the room a name."; return false; }
    if (room_fold(r.name).empty()) { w = "The room name needs at least one letter or number."; return false; }
    auto cut = [](std::string_view s, size_t letters) { return clean_text(s, letters, letters * 4) != clean_text(s, 2000, 8000); };      // never cut off silently: the other player would type the whole text
    if (cut(r.name, ROOM_NAME_MAX)) { w = "The room name can have at most 24 characters."; return false; }
    if (net_is_address(r.name)) { w = "That is an address, not a name. Give the room a name."; return false; }
    if (r.open_to_all) return true;
    const std::string p = room_fold(r.password);
    if (count_letters_or_digits(p) < 4) { w = "The password needs at least four letters or numbers."; return false; }
    if (cut(r.password, PASSWORD_MAX)) { w = "The password can have at most 40 characters."; return false; }
    bool digits = true; for (char c : p) digits = digits && c >= '0' && c <= '9';
    if (password_is_common(p) || p == room_fold(r.name)) w = "That password is easy to guess. Two words and a number are better.";
    else if (count_letters(p) < 8 || (digits && p.size() < 12)) w = "Short passwords are easy to guess. Two words and a number are better.";
    return true;
}
std::string net_password_make() {                                              // 1024 x 1023 x 88 = 92 million different ones
    for (;;) { const u64 r = os_random_u64(); const int a = (int)(r & 1023), b = (int)(r >> 10 & 1023), n = 10 + (int)((r >> 32) % 90); if (a != b && n != 69 && n != 88) return strf("%s-%s-%d", WORDS[a], WORDS[b], n); }
}
std::string net_room_text(const NetRoom& r) { const std::string n = room_name(r.name); return "Black Friday room: " + n + (r.open_to_all ? " (public)" : ", password: " + clean_text(r.password, PASSWORD_MAX, PASSWORD_MAX * 4)); }
bool net_room_parse(std::string_view text, NetRoom& out) {
    text = text.substr(0, 20000); std::string low(text); for (char& c : low) if (c >= 'A' && c <= 'Z') c = (char)(c + 32);
    const size_t at = low.find("black friday room:"); if (at == std::string::npos) return false;
    const size_t from = at + 18, end = std::min(low.find_first_of("\r\n", from), low.size()), pw = low.rfind(", password:", end); NetRoom r;
    if (pw != std::string::npos && pw >= from && pw + 11 <= end) { r.name = room_name(text.substr(from, pw - from)); r.password = clean_text(text.substr(pw + 11, end - pw - 11), PASSWORD_MAX, PASSWORD_MAX * 4); if (r.password.empty()) return false; }
    else { const size_t open = low.rfind("(public)", end); if (open == std::string::npos || open < from) return false; r.name = room_name(text.substr(from, open - from)); r.open_to_all = true; }
    if (room_fold(r.name).empty()) return false;
    out = std::move(r); return true;
}
} // namespace bf
