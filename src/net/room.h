// Black Friday - what a room is made of: names and passwords as people type them, and the keys that follow from them.
// Everything here may have been typed in a hurry or come from a stranger: it is made harmless before anybody shows or uses it.
#pragma once
#include "net/crypto.h"
#include "net/net.h"
namespace bf::net {
constexpr size_t ROOM_NAME_MAX = 24, PASSWORD_MAX = 40;     // letters, not bytes
// ---- text ----
std::string clean_text(std::string_view s, size_t letters, size_t bytes);         // for the screen: whole UTF-8 letters only, no control characters, no marks that turn the direction of writing or cannot be seen, one space at a time
std::string clean_name(std::string_view s);                 // a player: at most 23 bytes, never cut inside a letter
std::string room_name(std::string_view s);                  // a room: at most 24 letters
std::string room_fold(std::string_view s);                  // for the keys: capitals, spaces, dashes, underscores and apostrophes do not matter
int count_letters(std::string_view s);                      // letters of UTF-8, not bytes
inline std::string quoted(std::string s) { for (const char* mark : {"\u201c", "\u201d"}) for (size_t i; (i = s.find(mark)) != s.npos;) s.replace(i, 3, "'"); return "\u201c" + s + "\u201d"; }       // names of people and rooms always stand between these marks in a sentence, and cannot end them: a stranger may well call himself "The host left."
inline std::string who(const std::string& name) { return quoted(name.empty() ? "Player" : name); }
// ---- keys ----
// Everything both sides need follows from the room. Getting there takes about a third of a second and 128 MB on purpose: somebody who sees our messages
// at a public broker would have to spend that for every single password he wants to try.
struct Secrets { std::string topic; Key signal{}, psk{}; };                       // topic: meeting place at the brokers (32 hex digits); signal: seals the address lists; psk: goes into the keys of every connection
std::string room_key_text(std::string_view name, std::string_view password);      // what the keys of a private room are made of
std::string room_key_text(u64 bits);                        // the same for a public room: 40 random bits, which its announcement tells everybody
bool secrets_from_text(std::string_view text, Secrets& out);                      // slow, run it on its own thread. false: not enough memory
const Secrets& list_secrets();                              // for the list of open rooms: the same in every copy of the game, so it hides nothing from anybody who has it
// ---- passwords ----
extern const char WORDS[1024][8];                           // words.cpp: short, clean, easy to spell and to say, no two of them sound alike
bool password_is_common(std::string_view folded);           // one of those that everybody tries first
} // namespace bf::net
