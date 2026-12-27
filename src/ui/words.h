// Black Friday - what a map brings along for eyes and ears: its own words, looks, machines and sounds (data/map/<id>_theme.json).
// The store has an empty file: everything stays as it is. The rules never read this, so the tables both computers compare stay equal.
//   theme_use("carrier");                          // once per frame is fine, it only reads when the map changes
//   text(d, t, p, "Attack Dog");                   // the text functions call tr() by themselves: "Fetcher"
//   Str("Wave %d", n);  says("%s breaker", w);     // lines with numbers: the map's sentence needs the same place holders in the same order
#pragma once
#include "core/core.h"
#include "core/math.h"
#include <unordered_map>
namespace bf {
struct Json;
std::string_view tr(std::string_view s);                    // the map's sentence for a sentence of the store, or the same one. Harmless when called twice
const char* trf(const char* format) __attribute__((format_arg(1)));      // the same for a format; one whose place holders differ is not used
std::string says(const char* format, ...) __attribute__((format(printf, 1, 2)));      // strf() in the words of the map
struct Theme {
    struct Hash { using is_transparent = void; size_t operator()(std::string_view s) const { return std::hash<std::string_view>{}(s); } };
    using Words = std::unordered_map<std::string, std::string, Hash, std::equal_to<>>;
    struct Glow { int circuit = -2; f32 low = .2f, breath = 7; vec3 tint{1, 1, 1}; } glow[2];      // what light group 14 and 15 do on this map: bright while the circuit has power (-1: always), without it they sink to `low` in the color `tint` and breathe, one breath in so many seconds. -2: nothing said
    std::string id, looks; Words words, models, sounds; std::vector<std::string> tips, floors, lines, not_here, machines;      // tips: for the loading page; lines: what the announcer adds in a break, one each time; not_here: tips of the store that are not true on this map; floors: what the levels are called, the lowest first; machines: animals of the store that are machines here (sparks and cardboard instead of blood); looks: file with a second list of outfits; models, sounds: name in the store -> name on this map. A model for an animal hangs on the same bones
    std::string_view model(std::string_view name) const { return other(models, name); } std::string_view sound(std::string_view name) const { return other(sounds, name); }
    bool machine(std::string_view who) const { for (const std::string& m : machines) if (m == who) return true; return false; }
    static std::string_view other(const Words& w, std::string_view k) { if (w.empty()) return k; const auto i = w.find(k); return i == w.end() ? k : std::string_view(i->second); }
};
const Theme& theme(); u32 theme_turn();                     // turn: grows with every change, for those who keep something from it
std::string_view theme_tip(u32 n, const char* const* tips, int count);      // tip number n for the loading page: in the store simply that one, elsewhere every second is the map's own, and those of the store come in the map's words
void theme_use(std::string_view map);                       // the id of the map being played
bool theme_read(const Json& j, Theme& out, std::string* wrong = nullptr);      // wrong: what is not right in the file, for the test
} // namespace bf
