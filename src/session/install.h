// Black Friday - the folder of the game on this computer, and how a newer version gets into it. Everything an update does to files happens here, and nothing here knows about the network.
//
// What comes in is untrusted until the end. It goes into a new folder beside the game, under names from a fixed list of our own (net/sign.cpp), never under a name that somebody else has sent. Every file is
// compared with its check sum in the list that the maker has signed, and the new program has to say which version it is. Only then the two folders change places, in one step of the file system.
// A pack is another file as soon as one picture in it is new, but most of what is in it stands in our own packs already. Only the rest travels: the pack begins with a table of contents, with a check sum for every
// file in it (tools/bfpack.py), and our own packs give what they have. That table is a hint and no more. The new pack is compared as a whole, like everything else, and when it does not fit, the rest is fetched, too.
// The old game stays until the new one has shown its title screen. Whatever stops in between - power, disk, line, player - leaves the folder of the game as it was, or complete and new.
//
//   BlackFriday/             the game. With a file .first_start in it: this version has not shown its title screen yet
//   .BlackFriday.new/        a version on its way in, .first_start is in it from the beginning. For one moment after the exchange it is the old version
//   .BlackFriday.old/        the version before, until the title screen of the new one, with a file .replaced in it. tools/release/play.sh and --put-back bring it back when the new one does not start
// Folders without these two files belong to somebody else (tools/update_installed.sh uses the same names) and are never touched while the game starts.
#pragma once
#include "net/haul.h"
#include "net/sign.h"
#include <atomic>
#include <condition_variable>
#include <functional>
#include <mutex>
#include <thread>
namespace bf {
struct GameCopy {                                           // the copy of the game that is running, or another one (for tests)
    std::string folder, version, why; bool takes = false, gives = false; net::GameList list; std::string text;        // folder: without a slash at its end. takes: a newer version could be put in its place. gives: it has a signed list of its own files (text, list). why: one line for the log when one of them is false
};
GameCopy game_copy(const std::string& version);             // what is running now. A development copy (out of build/) neither takes nor gives
GameCopy game_copy(const std::string& folder, const std::string& version);
const net::Key& maker_key();                                // MAKER_KEY. In development builds the key of the tests when BF_UPDATE_TEST is set

struct UpdatePlan {
    net::GameList list; std::string text; std::vector<int> fetch; u64 bytes = 0;                    // fetch: places in list.files of what this computer does not have yet; bytes: all of that together, as it will lie on the disk
    struct Own { net::Key sum{}; u64 at = 0, size = 0; int pack = 0; }; std::vector<Own> own;      // what stands in those of our packs that do not stay as they are (pack: 0 blackfriday.pak, 1 blackfriday_update.pak)
    struct Part { u64 from = 0, to = 0, size = 0; int pack = 0, file = 0; }; std::vector<Part> parts;        // what our packs give to a new one: this many bytes, from there to there
    std::vector<net::HaulIn::File> ask; u64 travel = 0;     // what the host is asked for: `fetch` without the pieces that the parts fill; travel: bytes of that
};
// All of these give back "" or a sentence for the player.
std::string update_plan(const GameCopy& mine, std::string_view text, const net::Key& maker, const std::atomic<bool>& stop, UpdatePlan& out);          // is this list ours, newer than what is here, and what of it is missing? Reads all files of the game: up to some seconds, not for the frame
std::string update_room(const GameCopy& mine, const UpdatePlan& p);          // may the game change its folder, and is there enough space?
class PackHeads final : public net::HaulSink {              // the tables of contents of the new packs, in memory only: what of them is here already? Before the question, so that it names the right size
public:
    explicit PackHeads(const UpdatePlan& p);
    std::vector<net::HaulIn::File> ask() const;             // the first pieces of these packs. Empty: there is nothing to find out
    bool read(UpdatePlan& p);                               // they are here: fills in parts, ask and travel. false: a table is longer than that, ask() once more
    size_t room() override { return 4096; } bool put(int file, u32 piece, const u8* d, size_t n) override;
private:
    struct Entry { u64 at = 0, size = 0; net::Key sum{}; }; struct Head { int file; u64 size; bool done = false; std::vector<u8> d; std::vector<Entry> in; void longer(u64 bytes); }; std::vector<Head> heads; std::mutex mu;
    static u64 table(const u8* d, size_t n, u64 size, bool sums, std::vector<Entry>& out); friend struct PackTables;
};

class NewFolder final : public net::HaulSink {              // a version on its way in
public:
    ~NewFolder() override;                                  // takes away what is not finished
    std::string open(const GameCopy& mine, const UpdatePlan& p);
    size_t room() override; bool put(int file, u32 piece, const u8* d, size_t n) override;        // called by the network's thread, never waits: another thread writes
    std::string trouble();                                  // the disk is full, or gone
    std::string finish(const std::atomic<bool>& stop, const std::string& from);     // everything is here: compare, complete, try. "" = ready for update_swap(). from: who gave it, for the sentences
    f32 checked() const { return part; }                    // how far finish() is, 0..1
    bool again(UpdatePlan& p);                              // finish() has said no. true: it may lie at what came from our own packs, so p.ask is that part now; get it, then finish() once more
private:
    static constexpr size_t SLOTS = 7168; struct Slot { int file; u32 piece; u16 n; u8 d[net::PIECE]; };
    void write(); void stop_writer(); void fail(std::string t); std::string from_disk(int e) const;
    GameCopy game; UpdatePlan plan; int parent = -1, dir = -1; std::vector<int> fd; bool ready = false, lacks = false; std::atomic<f32> part{0};
    std::vector<Slot> ring; size_t head = 0, count = 0; bool closing = false; std::string bad; std::mutex mu; std::condition_variable cv; std::thread writer;
};
std::string update_swap(const GameCopy& mine);              // the exchange. Right before the restart: nothing of this program may read its packs afterwards
void update_tidy(const GameCopy& mine);                     // at every start: whatever an update has left behind that can go
bool update_fresh(const GameCopy& mine);                    // is this the first start of a new version?
void update_proven(const GameCopy& mine);                   // the title screen is there: the version before can go. In the background
int update_check_files(const std::string& version);         // --check-files, for tools/package.sh and tests: the signed list beside the program against every file and against the version of the program. Prints one line, 0 = all right
int update_put_back(const std::string& version);            // --put-back, started by play.sh out of the old folder: 0 = the old version is in its place again
extern void (*update_step)(const char* where);              // tests stop here, in the middle of everything
struct MapPack { int number = 0; std::string id, path; u64 bytes = 0; net::Key sum{}; };            // the pack of a map on this computer, compared with its card (session/map_pack.h)
std::shared_ptr<net::HaulSource> game_shelf(const GameCopy& mine, const std::vector<MapPack>& maps = {});           // shelf.cpp: the files of this copy and the packs of its maps for others, nullptr when there is neither
std::string disk_full(u64 need, u64 free);                 // the sentence for the player
bool file_sum(int fd, net::Key& sum, u64& size, const std::atomic<bool>* stop = nullptr, const std::function<void(size_t)>& told = {});         // SHA-256 of a whole file. told: so many bytes more
} // namespace bf
