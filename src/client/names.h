// Black Friday - names of enum values for scripts and logs ("Explosion", "RoboDog"), taken from the compiler so new values never need a second list.
#pragma once
#include <string_view>
#include <utility>
namespace bf {
template <auto V> constexpr std::string_view enum_text() {
    std::string_view s = __PRETTY_FUNCTION__; size_t a = s.find("V = ") + 4, e = s.find_first_of(";]", a); s = s.substr(a, e - a); size_t c = s.rfind(':'); return s[0] == '(' ? std::string_view{} : c == s.npos ? s : s.substr(c + 1);
}
template <class E, int... I> std::string_view enum_name_at(int v, std::integer_sequence<int, I...>) { static constexpr std::string_view n[] = {enum_text<(E)I>()...}; return v >= 0 && v < (int)sizeof...(I) ? n[v] : std::string_view{}; }
template <class E, int Max = 96> std::string_view enum_name(E v) { return enum_name_at<E>((int)v, std::make_integer_sequence<int, Max>{}); }
inline bool same_word(std::string_view a, std::string_view b) {     // ignores case, spaces, dashes and underscores: "robo_dog" == "RoboDog"
    size_t i = 0, j = 0; auto skip = [](std::string_view s, size_t& k) { while (k < s.size() && (s[k] == ' ' || s[k] == '-' || s[k] == '_' || s[k] == '\'')) k++; }; auto low = [](char c) { return c >= 'A' && c <= 'Z' ? (char)(c + 32) : c; };
    for (;;) { skip(a, i); skip(b, j); if (i >= a.size() || j >= b.size()) return i >= a.size() && j >= b.size(); if (low(a[i++]) != low(b[j++])) return false; }
}
template <class E, int Max = 96> int enum_find(std::string_view word) { for (int i = 0; i < Max; i++) if (auto n = enum_name<E, Max>((E)i); !n.empty() && same_word(n, word)) return i; return -1; }
} // namespace bf
