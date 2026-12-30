// Black Friday - two copies of the game that are not the same version, and how the older one becomes the newer one: from the host of a room, inside the game, after one question.
//   net/haul.h, net/visit.h   the bytes on their way, beside a running match
//   net/sign.h                which versions are really ours
//   session/install.h         the folder of the game: what is taken, and how it gets into its place
//   session/update.cpp        this: one after the other, and every word the player reads (ui/menu_update.cpp draws it)
// Nothing is taken without a click on "Get it", nothing from a public room, nothing that we have not signed ourselves, nothing older, and never by a development copy.
#pragma once
#include "net/net.h"
namespace bf {
std::string version_text(const NetOther& o, const std::string& mine, bool gives = false);      // what the player reads when a room has another version of the game and nothing can be done about it here. gives: this copy could be handed to them. Empty when there is no such trouble, or when nobody knows which one is newer
std::string size_text(u64 bytes);                           // "38 MB", "1.5 GB"
std::string time_text(f64 seconds);                         // "10 seconds", "2 minutes"

// Look: asking the host what they have. Offer: the question. Get: on its way. Check: compared and put together. Ready: everything lies beside the game, call update_restart(). Failed: `why` says it in a sentence
enum class UpdateStep : u8 { None, Look, Offer, Get, Check, Ready, Failed };
struct UpdateView { UpdateStep step = UpdateStep::None; std::string host, mine, theirs, why; u64 bytes = 0, got = 0, here = 0; f64 seconds = 0, since = 0; f32 speed = 0, part = 0; bool quiet = false; };        // here: so much of the new version is in the packs of this computer already and need not travel. seconds: how long it takes, or how long it still takes, 0 = not known. since: seconds in this step. part: 0..1 of the bar. quiet: the line is gone, we are looking for it
struct UpdateText { std::string title, text, line; f32 bar = -1; bool busy = false, warn = false; const char *yes = nullptr, *no = nullptr; };                     // the page. bar below 0: none. busy: something turns beside `line`. warn: title is a whole message, its first sentence says what, the rest what to do. yes, no: the buttons
UpdateText update_text(const UpdateView& v);

void update_start(const std::string& version);              // once, at the start: which copy is this, what has the last update left behind
bool update_gives(), update_takes();                        // could this copy be handed on; could it become a newer one
bool update_can(const NetOther& o);                         // is there something to ask the player?
inline constexpr const char* HOME_PAGE = "github.com/brentonvincent/black-friday";      // where everybody can get the newest version
void update_look(const NetConfig& c, const NetOther& o);    // the page opens: ask the host
void update_yes();                                          // the click on "Get it", or on "Try again"
void update_no();                                           // "Not now", "Cancel", "Close"
const UpdateView& update_frame();                           // every frame
void update_shown();                                        // the game has been on the screen for a moment: a new version has proven itself
void update_offer(bool on);                                 // host: whoever has an older version and knows our password can get this one, and whoever lacks one of our maps can get that (map_pack.h)
std::string update_giving();                                // host: "“Alex” is getting your version, 40 %.", empty = nobody is
bool update_counts(std::string_view before, std::string_view now);                           // only that number has moved on, and no new quarter is full: no reason to say it again in the middle of a fight

struct Rejoin { bool yes = false; NetRoom room; std::string at, host, trouble; };             // where to go on after the restart: from a file that only this user can read, and that is gone once it was read. trouble: the exchange did not work, this is still the old version
Rejoin update_rejoin();
[[noreturn]] void update_restart(const std::vector<std::string>& args);                       // after the engine has stopped: the new version takes its place and starts. args: the options it gets, "--rejoin" comes along by itself
int update_check_files(const std::string& version);         // --check-files (session/install.h)
int update_put_back(const std::string& version);            // --put-back (install.cpp)
} // namespace bf
