// Black Friday - the words of a map: tr() and the theme file.
#include "ui/words.h"
#include "asset/json.h"
#include <algorithm>
#include <cstdarg>
namespace bf {
static Theme now; static u32 turn = 1;
const Theme& theme() { return now; } u32 theme_turn() { return turn; }
std::string_view tr(std::string_view s) { return Theme::other(now.words, s); }
const char* trf(const char* f) { if (now.words.empty()) return f; const auto i = now.words.find(std::string_view(f)); return i == now.words.end() ? f : i->second.c_str(); }
std::string says(const char* f, ...) { char b[512]; va_list a; va_start(a, f); std::vsnprintf(b, sizeof b, trf(f), a); va_end(a); return b; }

// "%d of %s" -> "ds": what a sentence wants to be told, so that no translation can ask for something else
static std::string wants(std::string_view s) {
    std::string o; for (size_t i = 0; i < s.size(); i++) if (s[i] == '%') { size_t k = i + 1; if (k < s.size() && s[k] == '%') { i = k; continue; } while (k < s.size() && std::string_view("0123456789.+-# lz").find(s[k]) != std::string_view::npos) k++; if (k < s.size() && std::isalpha((unsigned char)s[k])) o += s[k]; i = k; } return o;
}
bool theme_read(const Json& j, Theme& t, std::string* wrong) {
    std::string bad; auto pairs = [&](const char* key, Theme::Words& w) { for (auto& [from, to] : j[key].o) if (to.type != Json::String || from.empty() || to.s.empty()) bad += std::string(key) + ": \"" + from + "\" has no other name\n"; else w[from] = to.s; };
    pairs("words", t.words); pairs("models", t.models); pairs("sounds", t.sounds);
    for (auto i = t.words.begin(); i != t.words.end();) if (wants(i->first) != wants(i->second)) { bad += "words: \"" + i->second + "\" needs the same place holders as \"" + i->first + "\"\n"; i = t.words.erase(i); } else ++i;
    for (int g : {14, 15}) if (const Json& q = j["glow"][g == 14 ? "14" : "15"]; q.type == Json::Object) { Theme::Glow& o = t.glow[g - 14]; o.circuit = std::clamp(q["circuit"].integer(-1), -1, 3); o.low = clampf((f32)q["low"].num(.2), 0.f, 1.f); o.breath = clampf((f32)q["breath"].num(7), 1.f, 60.f); o.tint = q["tint"].type == Json::Array ? q["tint"].v3() : vec3{1, 1, 1}; }
    auto list = [&](const char* key, std::vector<std::string>& v) { for (auto& q : j[key].a) if (q.type == Json::String && !q.s.empty()) v.push_back(q.s); }; list("tips", t.tips); list("lines", t.lines); list("tips_not_here", t.not_here); list("machines", t.machines);
    static constexpr std::string_view KEYS[] = {"words", "models", "sounds", "glow", "machines", "tips", "lines", "tips_not_here", "floors", "looks"}; for (auto& [k, v] : j.o) if (std::find(std::begin(KEYS), std::end(KEYS), k) == std::end(KEYS)) bad += "nobody reads \"" + k + "\"\n";
    for (auto& q : j["floors"].a) t.floors.push_back(q.str()); t.looks = j["looks"].str(); if (wrong) *wrong = bad; return bad.empty();
}
std::string_view theme_tip(u32 n, const char* const* tips, int count) {
    if (count <= 0) return ""; if (now.tips.empty() && now.not_here.empty()) return tr(tips[n % (u32)count]);
    if (!now.tips.empty()) { if (n % 2 == 0) return now.tips[n / 2 % now.tips.size()]; n /= 2; }
    for (int i = 0; i < count; i++) { const char* t = tips[(n + (u32)i) % (u32)count]; if (std::find(now.not_here.begin(), now.not_here.end(), t) == now.not_here.end()) return tr(t); } return "";
}
void theme_use(std::string_view map) {
    if (map == now.id) return; now = Theme{}; now.id = map; turn++; const std::string file = "map/" + now.id + "_theme.json"; if (map.empty() || !vfs_exists(file)) return;
    Json j; std::string bad; if (!json_load(file, j)) return; if (!theme_read(j, now, &bad)) LOGW("%s: %s", file.c_str(), bad.c_str());
}
} // namespace bf
