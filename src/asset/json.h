// Black Friday - small tolerant JSON reader for data files. Accepts // and /* */ comments and trailing commas.
//   Json j; if (json_load("fx_atlas.json", j)) for (auto& [name, v] : j.o) use(name, v["x"].num(), v["rect"][2].num());
// Looking up something that is not there gives a null value, so chains never crash.
#pragma once
#include "core/math.h"
namespace bf {
struct Json {
    enum Type : u8 { Null, Bool, Number, String, Array, Object } type = Null;
    bool b = false; f64 n = 0; std::string s; std::vector<Json> a; std::vector<std::pair<std::string, Json>> o;      // o keeps the order of the file
    const Json& operator[](std::string_view key) const; const Json& operator[](size_t i) const;
    bool has(std::string_view key) const { return (*this)[key].type != Null; }
    size_t size() const { return type == Array ? a.size() : type == Object ? o.size() : 0; }
    explicit operator bool() const { return type != Null; }
    f32 num(f32 def = 0) const { return type == Number ? (f32)n : type == Bool ? (f32)b : def; }
    int integer(int def = 0) const { return type == Number ? (int)clampf((f32)n, -2.1e9f, 2.1e9f) : def; }
    bool boolean(bool def = false) const { return type == Bool ? b : type == Number ? n != 0 : def; }
    std::string str(std::string_view def = {}) const { return type == String ? s : std::string(def); }
    vec3 v3(vec3 def = {}) const { return type == Array && a.size() >= 3 ? vec3{a[0].num(), a[1].num(), a[2].num()} : def; }
};
bool json_parse(std::string_view text, Json& out, std::string* error = nullptr);      // error: "line 12: expected ':'"
bool json_load(std::string_view vfs_path, Json& out);                                 // false and one log line when missing or broken
} // namespace bf
