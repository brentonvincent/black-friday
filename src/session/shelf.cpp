// The files of this copy of the game and the packs of its maps, for somebody who gets them from us. The network's thread asks for pieces and never waits: a thread of its own reads ahead from the disk. The files stay open, so it is always this
// version that goes out, even when somebody replaces the folder meanwhile. There is no way to ask for anything but the pieces of the files in the signed list and of the packs that fit the cards of our maps.
#include "session/install.h"
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>
namespace bf {
namespace {
constexpr u32 IN_BLOCK = 224; constexpr size_t BLOCK = IN_BLOCK * net::PIECE; constexpr int BLOCKS = 40, AHEAD = 6;       // 258 KB each, 10 MB together
struct Block { int file = -1; u32 at = 0; u64 used = 0; enum : u8 { Empty, Wanted, Reading, Here } state = Empty; int size = 0; std::vector<u8> d; };
class Shelf final : public net::HaulSource {
public:
    std::string text, map_text; std::vector<int> fd; std::vector<u64> size;       // by the number of the file (haul.h): the signed ones from 0 on, maps from MAP_FILE on
    ~Shelf() override { { std::lock_guard lk(mu); stop = true; } cv.notify_all(); if (reader.joinable()) reader.join(); for (int k : fd) if (k >= 0) ::close(k); }
    const std::string& list() const override { return text; }
    const std::string& maps() const override { return map_text; }
    int read(int file, u32 piece, u8* o) override {
        if (file < 0 || (size_t)file >= fd.size() || (u64)piece * net::PIECE >= size[(size_t)file]) return -1;
        std::unique_lock lk(mu, std::try_to_lock); if (!lk) return 0;
        const u32 at = piece / IN_BLOCK; clock++; Block* b = find(file, at); const bool here = b && b->state == Block::Here; int n = 0;
        if (here) { b->used = clock; const size_t from = (size_t)(piece % IN_BLOCK) * net::PIECE; n = std::min((int)net::PIECE, b->size - (int)from); if (n <= 0) return -1; std::memcpy(o, &b->d[from], (size_t)n); }
        bool news = false; if (!here || piece % IN_BLOCK == 0) for (u32 k = 0; k < AHEAD; k++) if ((u64)(at + k) * BLOCK < size[(size_t)file]) news |= order(file, at + k);
        if (news) { if (!reader.joinable()) { try { reader = std::thread([this] { run(); }); } catch (...) { return n; } } lk.unlock(); cv.notify_one(); }
        return n;
    }
private:
    Block* find(int file, u32 at) { for (Block& b : blocks) if (b.state != Block::Empty && b.file == file && b.at == at) return &b; return nullptr; }
    bool order(int file, u32 at) {
        if (Block* b = find(file, at)) { if (b->state != Block::Here) return false; b->used = std::max(b->used, clock); return false; }
        Block* w = nullptr; for (Block& b : blocks) if (b.state == Block::Empty || (b.state == Block::Here && b.used + 2 < clock)) if (!w || (b.state == Block::Empty ? 0 : b.used) < (w->state == Block::Empty ? 0 : w->used)) w = &b;
        if (!w) return false;
        w->file = file; w->at = at; w->used = clock; w->state = Block::Wanted; return true;
    }
    void run() {
        std::unique_lock lk(mu); std::vector<u8> d(BLOCK);
        for (;;) {
            Block* b = nullptr; for (Block& x : blocks) if (x.state == Block::Wanted && (!b || x.used < b->used || (x.used == b->used && x.at < b->at))) b = &x;
            if (!b) { if (stop) return; cv.wait(lk); if (stop) return; continue; }
            b->state = Block::Reading; const int k = fd[(size_t)b->file]; const off_t from = (off_t)b->at * (off_t)BLOCK; lk.unlock(); size_t have = 0; while (have < BLOCK) { const ssize_t n = pread(k, d.data() + have, BLOCK - have, from + (off_t)have); if (n < 0 && errno == EINTR) continue; if (n <= 0) break; have += (size_t)n; }
            lk.lock(); b->d.resize(BLOCK); std::memcpy(b->d.data(), d.data(), have); b->size = (int)have; b->state = Block::Here; if (stop) return;              // cannot be read: size 0, so the pieces "do not exist", and the guest hears nothing
        }
    }
    Block blocks[BLOCKS]; u64 clock = 10; std::mutex mu; std::condition_variable cv; std::thread reader; bool stop = false;
};
} // namespace
std::shared_ptr<net::HaulSource> game_shelf(const GameCopy& mine, const std::vector<MapPack>& maps) {
    if (!mine.gives && maps.empty()) return nullptr;
    auto s = std::make_shared<Shelf>(); auto size_of = [](int k) { struct stat st{}; return k < 0 || fstat(k, &st) || !S_ISREG(st.st_mode) ? ~0ull : (u64)st.st_size; };
    for (const MapPack& m : maps) {
        const size_t at = (size_t)(net::MAP_FILE + m.number); const int k = m.number > 0 && at < net::JUNK_FILE ? ::open(m.path.c_str(), O_RDONLY | O_NOFOLLOW | O_CLOEXEC) : -1; if (size_of(k) != m.bytes) { if (k >= 0) ::close(k); continue; }
        if (s->fd.size() <= at) { s->fd.resize(at + 1, -1); s->size.resize(at + 1, 0); } if (s->fd[at] >= 0) ::close(s->fd[at]); s->fd[at] = k; s->size[at] = m.bytes; s->map_text += strf("%d %llu ", m.number, (unsigned long long)m.bytes) + net::hex_of(m.sum) + "\n";
    }
    if (mine.gives) {
        const size_t n = std::min(mine.list.files.size(), (size_t)net::HAUL_FILES); if (s->fd.size() < n) { s->fd.resize(n, -1); s->size.resize(n, 0); } bool all = true;
        for (size_t i = 0; i < n; i++) { const net::GameFile& f = mine.list.files[i]; s->fd[i] = ::open((mine.folder + "/" + f.name).c_str(), O_RDONLY | O_NOFOLLOW | O_CLOEXEC); s->size[i] = f.size; all &= size_of(s->fd[i]) == f.size; }
        if (all) s->text = mine.text; else for (size_t i = 0; i < n; i++) { if (s->fd[i] >= 0) ::close(s->fd[i]); s->fd[i] = -1; s->size[i] = 0; }              // one of them is not what we have signed: then only maps
    }
    return s->text.empty() && s->map_text.empty() ? nullptr : s;
}
} // namespace bf
