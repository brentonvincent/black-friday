// How an English word sounds, roughly: letters to sounds by rule, and how easily two words are mixed up on the phone. Only good enough to compare words
// with each other; tests/test_net_words.cpp checks the list of password words with it.
#pragma once
#include <algorithm>
#include <cstring>
#include <string>
#include <string_view>
#include <vector>
namespace sound {
// consonants: p b t d k g f v T(th) s z S(sh) C(ch) J(j) m n N(ng) l r w y h.  vowels: a e i o u short, A E I O U long, V(ow) Y(oi), @ weak
inline bool vowel(char c) { return std::strchr("aeiouAEIOUVY@", c) && c; }
inline std::string of(std::string_view w) {
    auto at = [&](size_t i) { return i < w.size() ? w[i] : '\0'; };
    auto v = [&](size_t i) { const char c = at(i); return c && std::strchr("aeiou", c); };
    auto is = [&](size_t i, std::string_view s) { return w.substr(std::min(i, w.size()), s.size()) == s; };
    auto one_of = [&](std::initializer_list<const char*> l) { for (const char* x : l) if (w == x) return true; return false; };
    const bool hard_ch = one_of({"anchor", "chorus", "mocha", "monarch", "orchid", "scholar", "school"}), soft_ch = one_of({"chef", "machine"}), hard_g = one_of({"bagel", "burger", "buggy", "gear", "gecko", "geyser", "gherkin", "gift", "giggle", "tiger", "finger", "bugle", "eggnog", "gibbon", "gizmo", "luggage"});
    std::string r; bool first = true;                       // first: the vowel that carries the word
    for (size_t i = 0; i < w.size();) {
        const char c = w[i]; const size_t left = w.size() - i;
        if (v(i) || (c == 'y' && i)) {
            size_t n = 1; char s = 0;
            static constexpr struct { const char* t; char s; } groups[] = {{"eigh", 'A'}, {"ough", 'O'}, {"augh", 'o'}, {"igh", 'I'}, {"eau", 'O'}, {"ai", 'A'}, {"ay", 'A'}, {"au", 'o'}, {"aw", 'o'}, {"ea", 'E'}, {"ee", 'E'}, {"ei", 'E'}, {"ey", 'E'}, {"ew", 'U'}, {"oa", 'O'}, {"oe", 'O'}, {"oi", 'Y'}, {"oy", 'Y'}, {"oo", 'U'}, {"ou", 'V'}, {"ow", 'V'}, {"ue", 'U'}, {"ui", 'U'}, {"uy", 'I'}, {"ie", 'E'}};
            for (const auto& g : groups) if (is(i, g.t)) { n = std::strlen(g.t); s = g.s; break; }
            if (is(i, "ea") && (is(i, "eath") || is(i, "eather") || is(i, "ealth") || is(i, "eado") || is(i, "easel") || is(i, "east"))) s = is(i, "eas") ? 'E' : 'e';
            if (is(i, "ow") && left == 2) s = i > 2 && !first ? 'O' : (one_of({"crow", "snow", "slow"}) ? 'O' : 'V');
            if (is(i, "ie") && left <= 2 && first) s = 'I';
            if (is(i, "oo") && is(i, "ook")) s = 'u';
            if ((is(i, "ia") || is(i, "io") || is(i, "eo") || is(i, "iu") || is(i, "ea")) && !s) { r += first ? 'I' : 'E'; first = false; i++; continue; }
            const bool end = i + n >= w.size();
            if (!s) {
                if (c == 'e' && end && !first) break;       // silent
                const bool after_one = i + 2 < w.size() && !v(i + 1) && at(i + 1) != 'y' && at(i + 1) != 'x' && (v(i + 2) || at(i + 2) == 'y'), magic = after_one && i + 3 == w.size() && at(i + 2) == 'e';       // cake, tiger, lady
                const char lower = c == 'y' ? 'i' : c, longer = c == 'a' ? 'A' : c == 'e' ? 'E' : c == 'i' ? 'I' : c == 'o' ? 'O' : c == 'u' ? 'U' : first ? 'I' : 'E';
                if (first) s = magic || (after_one && !is(i + 1, "v")) || end ? longer : lower; else s = end ? (c == 'a' ? '@' : c == 'i' ? 'E' : longer) : magic ? longer : '@';
                if (at(i + 1) == 'r' && !v(i + 2) && at(i + 2) != 'r') s = first ? (c == 'a' ? 'o' : c == 'o' ? 'O' : 'u') : '@';
            }
            r += s; first = false; i += n; continue;
        }
        char s = c; size_t n = 1;
        if (!i && (is(0, "kn") || is(0, "gn"))) { s = 'n'; n = 2; } else if (!i && is(0, "wr")) { s = 'r'; n = 2; } else if (is(i, "wh")) { s = 'w'; n = 2; }
        else if (is(i, "sch")) { r += 's'; s = 'k'; n = 3; } else if (is(i, "tch")) { s = 'C'; n = 3; } else if (is(i, "ch")) { s = hard_ch ? 'k' : soft_ch ? 'S' : 'C'; n = 2; }
        else if (is(i, "sh")) { s = 'S'; n = 2; } else if (is(i, "ph")) { s = 'f'; n = 2; } else if (is(i, "th")) { s = 'T'; n = 2; } else if (is(i, "ck")) { s = 'k'; n = 2; }
        else if (is(i, "que") && left == 3) { s = 'k'; n = 3; } else if (is(i, "qu")) { r += 'k'; s = 'w'; n = 2; } else if (is(i, "gh")) { n = 2; if (i) { i += 2; continue; } s = 'g'; }
        else if (is(i, "dge")) { s = 'J'; n = left == 3 ? 3 : 2; } else if (is(i, "ture") && left == 4) { r += 'C'; r += '@'; s = 'r'; n = 4; } else if (is(i, "tion") || is(i, "sion") || is(i, "cion")) { r += 'S'; r += '@'; s = 'n'; n = 4; } else if (is(i, "gion")) { r += 'J'; r += '@'; s = 'n'; n = 4; }
        else if (is(i, "stle") || is(i, "sten")) { s = 's'; n = 2; } else if (is(i, "ng") && left == 2) { s = 'N'; n = 2; } else if (is(i, "nk")) { r += 'N'; s = 'k'; n = 2; } else if (is(i, "ng")) { r += 'N'; s = at(i + 2) == 'e' && left == 3 ? 'J' : 'g'; n = 2; } else if (is(i, "mb") && left == 2) { s = 'm'; n = 2; }
        else if (c == 'c') { s = std::strchr("eiy", at(i + 1)) && at(i + 1) ? 's' : 'k'; if (at(i + 1) == 'c') { n = 2; s = 'k'; } }
        else if (c == 'g') { s = !hard_g && at(i + 1) && std::strchr("eiy", at(i + 1)) ? 'J' : 'g'; if (at(i + 1) == 'g') { n = 2; s = 'g'; } }
        else if (c == 'j') s = 'J'; else if (c == 'x') { r += 'k'; s = 's'; } else if (c == 's' && i && v(i - 1) && v(i + 1)) s = 'z'; else if (c == 's' && left == 1 && i && !std::strchr("sfkptu", w[i - 1])) s = 'z';
        if (n == 1 && at(i + 1) == c && c != 'c' && c != 'g') n = 2;
        if (left > n && is(i + n, "le") && i + n + 2 == w.size()) { r += s; r += '@'; r += 'l'; break; }          // table, puzzle
        r += s; i += n; if (is(i, "es") && w.size() - i == 2) { r += 'z'; break; }
    }
    return r;
}
inline float mixed_up(char a, char b) {                     // 0 the same, 1 nobody mixes these up
    if (a == b) return 0;
    auto pair = [&](const char* list) { for (const char* p = list; *p; p += p[2] ? 3 : 2) if ((p[0] == a && p[1] == b) || (p[0] == b && p[1] == a)) return true; return false; };
    if (vowel(a) != vowel(b)) return 1.5f;
    if (vowel(a)) return a == '@' || b == '@' ? (std::strchr("aeiou", a) || std::strchr("aeiou", b) ? .2f : .5f) : pair("ae ei iE ou") ? .3f : pair("au Oo Ae") ? .4f : pair("ai ao uU Vo VO") ? .5f : pair("Aa Ia OU IA EA VU eu") ? .6f : .8f;
    if (pair("pb td kg fv sz SC SJ CJ mn nN Tf Ts Tt Td Tv")) return .3f;
    if (pair("fs vz lr sS zJ")) return .4f;
    if (pair("pt pk tk bd dg bg vb lw rw nl pf hf Cs mN tC dJ ml mb nd wv")) return .5f;
    return 1;
}
inline float missing(char c, bool last) { return c == '@' ? .3f : c == 'r' || c == 'h' || c == 'y' ? .4f : last && std::strchr("sztdnm", c) ? .5f : c == 'w' || c == 'l' ? .6f : vowel(c) ? .8f : 1; }
inline float apart(const std::string& a, const std::string& b) {                             // how clearly two words can be told apart: the cheapest way from one to the other
    const size_t n = a.size(), m = b.size(); std::vector<float> row(m + 1), up(m + 1);
    for (size_t j = 1; j <= m; j++) row[j] = row[j - 1] + missing(b[j - 1], j == m);
    for (size_t i = 1; i <= n; i++) { up.swap(row); row[0] = up[0] + missing(a[i - 1], i == n); for (size_t j = 1; j <= m; j++) row[j] = std::min({up[j - 1] + mixed_up(a[i - 1], b[j - 1]), up[j] + missing(a[i - 1], i == n), row[j - 1] + missing(b[j - 1], j == m)}); }
    return row[m];
}
} // namespace sound
