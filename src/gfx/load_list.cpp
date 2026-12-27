// Which models and images a map needs on the card. data/shared.txt names what every map needs and what belongs to one map alone.
// The store takes everything that is not another map's own, as before there was a list. Every other map takes what is shared, its own things and what its map file places.
#include "gfx/internal.h"
namespace bf {
namespace {
struct Section { std::string map; std::vector<std::string> names; };
// Sections in [brackets], names between spaces, "begin*" = everything that begins like this, # starts a remark.
std::vector<Section> sections() {
    std::vector<Section> all; std::vector<u8> d; if (!vfs_exists("shared.txt") || !vfs_read("shared.txt", d)) return all;      // no list: one set for all maps
    std::string word; bool remark = false; auto done = [&] { if (word.empty()) return; if (word.front() == '[' && word.back() == ']') all.push_back({word.substr(1, word.size() - 2), {}}); else if (!all.empty()) all.back().names.push_back(word); else LOGW("data/shared.txt: \"%s\" stands before the first [section]", word.c_str()); word.clear(); };
    for (const u8 b : d) { const char c = (char)b; if (c == '\n' || c == '\r') { done(); remark = false; } else if (remark) continue; else if (c == '#') { done(); remark = true; } else if (c == ' ' || c == '\t' || c == ',') done(); else word += c; }
    done(); return all;
}
bool fits(const std::vector<std::string>& list, std::string_view n) { for (const std::string& p : list) if (p.back() == '*' ? n.starts_with(std::string_view(p).substr(0, p.size() - 1)) : n == p) return true; return false; }
}
std::string LoadList::name_of(std::string_view map) { for (const Section& s : sections()) if (s.map == map && map != "shared") return s.map; return "store"; }
LoadList::LoadList(std::string_view name) : map(name_of(name)), store(map == "store") {
    for (const Section& s : sections()) { std::vector<std::string>& to = s.map == "store" ? kept : s.map == "shared" || s.map == map ? wanted : others; to.insert(to.end(), s.names.begin(), s.names.end()); if (!store && s.map == map) mine = s.names; }
    MapFile f; const std::string path = "map/" + map + ".bfmap"; std::vector<u8> d; std::string err; if (!vfs_exists(path) || !vfs_read(path, d) || !mapfile_read(d, f, err)) return;      // the map may not be there yet: then only what the lists say
    placed = std::move(f.meshes); std::sort(placed.begin(), placed.end());
}
bool LoadList::is_placed(std::string_view n) const { return std::binary_search(placed.begin(), placed.end(), n); }
bool LoadList::own(std::string_view n) const { return fits(mine, n) && !fits(kept, n); }      // walls and floors of a map that is not the store
// Not a word for the store: a thing of another map alone.
bool LoadList::foreign(std::string_view n) const { return !fits(kept, n) && !is_placed(n) && fits(others, n); }
bool LoadList::mesh(std::string_view n) const {
    if (store) return !foreign(n);
    if (is_placed(n) || (fits(wanted, n) && !fits(kept, n))) return true;
    for (size_t at = n.rfind('_'); at != std::string_view::npos && at; at = n.rfind('_', at - 1)) if (is_placed(n.substr(0, at))) return true;      // what a thing on the map can turn into: its broken panes, its open door
    return false;
}
} // namespace bf
