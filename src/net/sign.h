// Black Friday - which versions of the game are really ours. Every package carries a list of its files (blackfriday.list), signed on the computer where the game is made.
// A copy of the game takes a new version from another player only when that signature is right, whoever hands it over. tools/package.sh writes and signs the list; the secret half of the key never leaves private/.
#pragma once
#include "net/crypto.h"
namespace bf::net {
extern const Key MAKER_KEY;                                 // the public half
constexpr const char* LIST_NAME = "blackfriday.list"; constexpr size_t LIST_MAX = 2048;
std::string hex_of(const Key& k);                           // 64 small hex digits
struct GameFile { std::string name; u64 size = 0; Key sum{}; };            // sum: SHA-256 of the whole file
struct GameList { std::string version; std::vector<GameFile> files; const GameFile* find(std::string_view name) const; u64 bytes() const; };
// The text of a list, exactly as it lies in the package. True only when the maker has signed it and all of it makes sense: names of our own files, each once, sizes within reason, the program, its pack and the start script among them.
// The signature is looked at first; when this says false, `out` is empty, and nothing of the text may be shown, stored or asked for.
bool game_list_read(std::string_view text, GameList& out, const Key& maker = MAKER_KEY);
int version_order(std::string_view a, std::string_view b);  // -1: a is older than b, 0: the same, 1: newer. "1.10" is newer than "1.9", "1.2" and "1.2.0" are the same
// The files of the game in a folder against its list there. "" when all is well, otherwise one short line about what is not (for the log, not for players). Reads everything: seconds, not for the frame.
std::string game_folder_check(const std::string& folder, GameList& out, const Key& maker = MAKER_KEY);
bool file_sum(const std::string& path, Key& sum, u64& size);               // SHA-256 of a file, false when it cannot be read
std::string game_list_write(const GameList& list, const u8 seed[32]);      // for tests, which have a key of their own
} // namespace bf::net
