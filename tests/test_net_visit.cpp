// A guest with an older version fetches the newer one from the host of a private room: two and more machines on the small internet of tests/net/simnet.h, beside a running match.
#include "net/simnet.h"

using namespace simnet;
namespace {
u8 byte_of(int file, u64 at) { return (u8)((at * 2654435761u >> 13) + at * 7 + (u64)file * 91); }
struct Shelf final : HaulSource {
    std::string text = "blackfriday 1 1.3\nthe list as it is"; std::vector<u64> size; u64 reads = 0; explicit Shelf(std::vector<u64> s) : size(std::move(s)) {}
    const std::string& list() const override { return text; }
    int read(int f, u32 piece, u8* o) override { if (f < 0 || f >= (int)size.size() || (u64)piece * PIECE >= size[(size_t)f]) return -1; const u64 at = (u64)piece * PIECE; const size_t n = (size_t)std::min<u64>(PIECE, size[(size_t)f] - at); for (size_t i = 0; i < n; i++) o[i] = byte_of(f, at + i); reads++; return (int)n; }
};
struct Box final : HaulSink {
    std::map<int, std::vector<u8>> files; std::map<int, std::vector<u8>> seen; size_t room() override { return 7000; } void expect(int f, u64 size) { files[f].assign(size, 0); seen[f].assign((size + PIECE - 1) / PIECE, 0); }
    bool put(int f, u32 piece, const u8* d, size_t n) override { auto& v = files[f]; BF_ASSERT((u64)piece * PIECE + n <= v.size() && !seen[f][piece]++); std::memcpy(&v[(size_t)piece * PIECE], d, n); return true; }
    bool right() const { for (auto& [f, v] : files) for (size_t i = 0; i < v.size(); i++) if (v[i] != byte_of(f, i)) return false; return true; }
};
struct Guest { Machine* m; HaulIn in; Box box; };
NetConfig copy_of(World& w, const char* name, const char* version, u32 build) { NetConfig c = config(w, name); c.version = version; c.build = build; c.takes = true; return c; }
void start(Machine& m, const NetConfig& c, u64 install) { m.node = std::make_unique<Node>(m, c, install); m.got.clear(); m.next_step = 0; }
void host(Machine& m, const NetRoom& r, std::shared_ptr<HaulSource> gift, const char* version = "1.3", u32 build = 13) { start(m, copy_of(m.w, "Sam", version, build), 11); m.node->gift = std::move(gift); m.node->host(r); }
void play(Machine& m, const char* name, u64 install) { start(m, copy_of(m.w, name, "1.3", 13), install); m.node->join(TYPED); }
void knock(Machine& m, const char* version = "1.2", u32 build = 12, const NetRoom& r = TYPED) { start(m, copy_of(m.w, "Alex", version, build), 22); m.node->join(r); }
void visit(Guest& g, const char* name = "Alex", u64 install = 22, const std::string& address = {}, const NetRoom& r = TYPED, const char* version = "1.2", u32 build = 12) { start(*g.m, copy_of(g.m->w, name, version, build), install); g.m->node->visit(r, address, &g.in); }
void begin(Guest& g, std::vector<u64> sizes) { std::vector<HaulIn::File> f; for (size_t i = 0; i < sizes.size(); i++) if (sizes[i]) { f.push_back({(int)i, sizes[i]}); if (!g.box.files.count((int)i)) g.box.expect((int)i, sizes[i]); } g.m->node->want(f, &g.box); }
bool over(const Machine& m) { return m.node->state == NetState::Failed; }

void the_whole_way(const char* name, bool home, bool match, f64 rate, f64 most) {
    World w(home ? 3 : 5); Router &a = w.home(KEEP, 1), &b = w.home(KEEP, 2), &c = w.home(FULL, 3); a.out_rate = rate; a.in_rate = rate; Machine &h = w.pc(&a, 20), &g = w.pc(home ? &a : &b, 21), &k = w.pc(&c, 22);
    auto shelf = std::make_shared<Shelf>(std::vector<u64>{4000000, 1500000000, 0, 12000000}); host(h, STORE, shelf); w.run(4);
    if (match) { play(k, "Kim", 33); w.run(10, [&] { return ended(k); }); BF_ASSERT(k.node->state == NetState::Connected); h.node->tell(2, 5); w.run(1); }
    knock(g); f64 t = w.t; w.run(20, [&] { return ended(g); }); const NetOther o = g.node->other;
    BF_ASSERT(over(g) && o.yes && o.newer && !o.older && o.gives && !o.takes && o.host == "Sam" && o.version == "1.3" && g.node->status == OTHER_VERSION); const f64 told = w.t - t;
    h.got.clear(); k.got.clear(); Guest v{&g, {}, {}}; t = w.t; visit(v); w.run(20, [&] { return over(g) || (!g.node->gift_list.empty() && v.in.measured()); });
    if (over(g)) printf("    %s / %s\n    %s\n", g.node->status.c_str(), g.node->diagnosis().c_str(), h.node->diagnosis().c_str());
    BF_ASSERT(g.node->gift_list == shelf->text); const f64 looked = w.t - t; const f32 line = v.in.line(); w.run(3); BF_ASSERT(!shelf->reads && h.node->giving.empty() && h.node->guests_now() == (match ? 1 : 0));       // nothing travels before the click, and the host is not told either
    // the table of contents of a pack may be read before the click: some pieces, and the host is still not told
    Box head; head.expect(3, 12000000); t = w.t; g.node->want({{3, 12000000, {{128, 20000}}}}, &head, true); BF_ASSERT(v.in.total() == 128 * PIECE); w.run(5, [&] { return v.in.complete(); }); BF_ASSERT(v.in.complete() && shelf->reads < 160); for (u32 k = 0; k < 10417; k++) BF_ASSERT(head.seen[3][k] == (k < 128)); const f64 contents = w.t - t; w.run(3); BF_ASSERT(h.node->giving.empty() && v.in.line() > line * .5f);
    begin(v, {4000000, 0, 0, 12000000}); BF_ASSERT(!v.in.got()); t = w.t; int ticks = 0, came = 0; f64 worst = 0, sum = 0; std::vector<f64> sent; std::string said_first, said_last; f64 next = w.t;
    while (!v.in.complete() && !over(g) && w.t - t < most * 3) {
        if (match && w.t >= next) { next += .04; u8 snap[700] = {}; std::memcpy(snap + 1, &ticks, 4); snap[0] = 5; h.node->send(1, NetChannel::Unreliable, snap, sizeof snap, 0); sent.push_back(w.t); ticks++; }
        w.run(match ? std::min(.04, next - w.t + .00001) : .04); for (NetEvent& e : k.got) if (e.type == NetEvent::Message) { int n; std::memcpy(&n, e.data.data() + 1, 4); const f64 d = w.t - sent[(size_t)n]; worst = std::max(worst, d); sum += d; came++; } k.got.clear();
        if (!h.node->giving.empty()) { if (said_first.empty()) said_first = h.node->giving; said_last = h.node->giving; BF_ASSERT(h.node->status == h.node->giving); }
    }
    const f64 took = w.t - t; BF_ASSERT(v.in.complete() && v.box.right()); g.node->have_it(); w.run(.5); const std::string thanks = h.node->giving; g.node->shut(); w.run(1); BF_ASSERT(g.node->finished());
    printf("  %-34s told in %.1f s, list and speed (%5.2f MB/s) in %.1f s, a table of contents in %.2f s, 16 MB in %.1f s = %5.2f MB/s", name, told, line / 1e6, looked, contents, took, 16 / took); if (match) printf("; the match: %d of %d snapshots, %.0f ms on average, %.0f at worst", came, ticks, sum / std::max(1, came) * 1e3, worst * 1e3);
    printf("\n    host reads: %s ... %s ... %s\n", said_first.c_str(), said_last.c_str(), thanks.c_str());
    BF_ASSERT(took < most && said_last.find("Alex") != std::string::npos && thanks == who("Alex") + " has your version now."); w.run(7); BF_ASSERT(h.node->giving.empty());
    for (NetEvent& e : h.got) BF_ASSERT(e.type != NetEvent::PeerJoined && e.type != NetEvent::PeerLeft && e.type != NetEvent::Message);        // the match knows nothing of all this
    if (match) BF_ASSERT(came >= ticks * 98 / 100 && worst < .2 && sum / came < .075);
    // and with the new version in place: one click, and they are in
    start(g, copy_of(w, "Alex", "1.3", 13), 22); g.node->join(TYPED); w.run(10, [&] { return ended(g); }); BF_ASSERT(g.node->state == NetState::Connected);
}
void back_at_once() {                                       // whoever is back in the room is not announced any longer as somebody who has got the version
    World w(6); Router& r = w.home(KEEP, 1); Machine &h = w.pc(&r, 20), &g = w.pc(&r, 21), &k = w.pc(&r, 22); host(h, STORE, std::make_shared<Shelf>(std::vector<u64>{3000000})); w.run(4); Guest v{&g, {}, {}}; visit(v); w.run(20, [&] { return !g.node->gift_list.empty() && v.in.measured(); }); begin(v, {3000000}); w.run(20, [&] { return v.in.complete(); });
    g.node->have_it(); w.run(.3); g.node->shut(); const std::string thanks = who("Alex") + " has your version now."; BF_ASSERT(h.node->giving == thanks); play(k, "Kim", 33); w.run(4, [&] { return ended(k); }); BF_ASSERT(k.node->state == NetState::Connected && h.node->giving == thanks);
    const f64 t = w.t; start(g, copy_of(w, "Alex", "1.3", 13), 22); g.node->join(TYPED); w.run(4, [&] { return ended(g); }); w.run(.3); BF_ASSERT(g.node->state == NetState::Connected && w.t - t < 4 && h.node->giving.empty()); printf("  back in the room after %.1f s: the host does not read \"%s\" any longer\n", w.t - t, thanks.c_str());
}
void refusals() {
    { World w(7); Machine &h = w.pc(&w.home(RANDOM, 1), 20), &g = w.pc(&w.home(RANDOM, 2), 21); auto s = std::make_shared<Shelf>(std::vector<u64>{100000}); host(h, STORE, s); w.run(4); Guest v{&g, {}, {}}; visit(v); const f64 t = w.t; w.run(60, [&] { return over(g); }); printf("  only a relay between them: after %.0f s: %s\n", w.t - t, g.node->status.c_str()); BF_ASSERT(over(g) && g.node->status.starts_with("The two routers let no direct line through") && !s->reads); }
    { World w(8); Router& r = w.home(KEEP, 1); Machine &h = w.pc(&r, 20), &g = w.pc(&r, 21); auto s = std::make_shared<Shelf>(std::vector<u64>{100000}); host(h, OPEN, s); w.run(4); knock(g, "1.2", 12, OPEN); w.run(20, [&] { return ended(g); }); BF_ASSERT(over(g) && g.node->other.newer && g.node->other.gives);
      for (const NetRoom& room : {OPEN, NetRoom{"Sam's store", "", false}, NetRoom{"Sam's store", "guess", false}}) { Guest v{&g, {}, {}}; visit(v, "Alex", 22, {}, room); w.run(45, [&] { return over(g) || !g.node->gift_list.empty(); }); BF_ASSERT(room.open_to_all ? !over(g) && g.node->gift_list == s->text : over(g) && g.node->gift_list.empty()); if (room.open_to_all) { g.node->shut(); w.run(2); } printf("  a public room, asked as %s: %s\n", room.open_to_all ? "a public one" : room.password.empty() ? "one without a password" : "one with a password", g.node->status.c_str()); }
      Guest v{&g, {}, {}}; visit(v, "Alex", 22, "192.168.1.20:27500"); w.run(45, [&] { return ended(g); }); BF_ASSERT(over(g) && g.node->gift_list.empty() && !s->reads); }
    { World w(9); Router& r = w.home(KEEP, 1); Machine &h = w.pc(&r, 20), &g = w.pc(&r, 21); auto s = std::make_shared<Shelf>(std::vector<u64>{100000}); host(h, STORE, s); w.run(4);
      for (auto [ver, build] : {std::pair<const char*, u32>{"1.3", 13}, {"1.4", 14}, {"", 12}, {"1.3", 12}}) { Guest v{&g, {}, {}}; visit(v, "Alex", 22, {}, TYPED, ver, build); w.run(45, [&] { return ended(g); }); BF_ASSERT(over(g) && g.node->gift_list.empty() && !h.node->guests_now()); }
      printf("  the same version, a newer one, or one that does not say which it is: nothing for them\n");
      h.node->gift = nullptr; knock(g); w.run(20, [&] { return ended(g); }); BF_ASSERT(over(g) && g.node->other.newer && !g.node->other.gives); Guest v{&g, {}, {}}; visit(v); w.run(45, [&] { return ended(g); }); printf("  a host that cannot hand on their copy: %s\n", g.node->status.c_str()); BF_ASSERT(over(g) && g.node->status == NOT_GIVING && g.node->final); BF_ASSERT(!s->reads); }
    { World w(10); Router& r = w.home(KEEP, 1); Machine &h = w.pc(&r, 20), &g = w.pc(&r, 21); host(h, STORE, std::make_shared<Shelf>(std::vector<u64>{100000}), "1.2", 12); w.run(4); knock(g, "1.3", 13); w.run(20, [&] { return ended(g); }); const NetOther& o = g.node->other; BF_ASSERT(over(g) && o.older && !o.newer && !o.gives && o.takes && o.version == "1.2"); }
}
// Somebody with our version who has no pack for a map: he is a player already and comes a second time, for that. He hears which maps there are, never the list of the game, and the match goes on beside it.
struct MapShelf final : HaulSource {
    Shelf s; std::string packs = "1 3000000 " + std::string(64, 'a') + "\n"; explicit MapShelf(bool game) : s(std::vector<u64>(18, 0)) { s.size[0] = 100000; s.size[17] = 3000000; if (!game) s.text.clear(); }
    const std::string& list() const override { return s.text; } const std::string& maps() const override { return packs; } int read(int f, u32 piece, u8* o) override { return s.read(f, piece, o); }
};
void a_map() {
    World w(14); Router &a = w.home(KEEP, 1), &b = w.home(KEEP, 2); Machine &h = w.pc(&a, 20), &p = w.pc(&b, 21), &g = w.pc(&b, 22), &o = w.pc(&b, 23); auto shelf = std::make_shared<MapShelf>(true); host(h, STORE, shelf); w.run(4);
    play(p, "Alex", 22); w.run(10, [&] { return ended(p); }); BF_ASSERT(p.node->state == NetState::Connected); h.got.clear(); p.got.clear();
    Guest v{&g, {}, {}}; visit(v, "Alex", 22, {}, TYPED, "1.3", 13); w.run(20, [&] { return over(g) || (!g.node->gift_list.empty() && v.in.measured()); }); BF_ASSERT(!over(g) && g.node->gift_list == shelf->packs && h.node->giving.empty() && h.node->guests_now() == 1);
    std::vector<u64> sizes(18, 0); sizes[17] = 3000000; begin(v, sizes); const f64 t = w.t; std::string said; w.run(30, [&] { if (!h.node->giving.empty()) said = h.node->giving; return v.in.complete(); }); BF_ASSERT(v.in.complete() && v.box.right() && said.starts_with(who("Alex") + " is getting the map from you, ")); const f64 took = w.t - t;
    g.node->have_it(); w.run(.5); const std::string thanks = h.node->giving; BF_ASSERT(thanks == who("Alex") + " has the map now."); g.node->shut(); w.run(2);
    for (Machine* m : {&h, &p}) for (NetEvent& e : m->got) BF_ASSERT(e.type != NetEvent::PeerJoined && e.type != NetEvent::PeerLeft); BF_ASSERT(p.node->state == NetState::Connected && h.node->guests_now() == 1);                                   // the player was there all the time
    printf("  a map of 3 MB beside the match: %.1f s. The host reads: %s ... %s\n", took, said.c_str(), thanks.c_str());
    Guest older{&o, {}, {}}; visit(older, "Kim", 33); w.run(20, [&] { return over(o) || !o.node->gift_list.empty(); }); BF_ASSERT(o.node->gift_list == shelf->s.text); o.node->shut(); w.run(2);                                                // an older version hears of the game, not of maps
    { World x(15); Router& r = x.home(KEEP, 1); Machine &q = x.pc(&r, 20), &k = x.pc(&r, 21); auto maps = std::make_shared<MapShelf>(true); host(q, OPEN, maps); x.run(4); Guest u{&k, {}, {}}; visit(u, "Alex", 22, {}, OPEN, "1.3", 13); x.run(45, [&] { return over(k) || !k.node->gift_list.empty(); }); BF_ASSERT(!over(k) && k.node->gift_list == maps->maps()); }           // in a public room as well
    { World x(16); Router& r = x.home(KEEP, 1); Machine &q = x.pc(&r, 20), &k = x.pc(&r, 21); host(q, STORE, std::make_shared<MapShelf>(false)); x.run(4); knock(k); x.run(20, [&] { return ended(k); }); BF_ASSERT(over(k) && k.node->other.newer && !k.node->other.gives);                                           // a copy that cannot hand itself on still has maps to give
      Guest u{&k, {}, {}}; visit(u); x.run(45, [&] { return ended(k); }); BF_ASSERT(over(k) && k.node->status == NOT_GIVING); visit(u, "Alex", 22, {}, TYPED, "1.3", 13); x.run(20, [&] { return over(k) || !k.node->gift_list.empty(); }); BF_ASSERT(!over(k) && k.node->gift_list.starts_with("1 3000000 ")); }
}
void several() {
    World w(11); Router& r = w.home(KEEP, 1); Machine& h = w.pc(&r, 20); auto s = std::make_shared<Shelf>(std::vector<u64>{6000000}); host(h, STORE, s); w.run(4); std::vector<std::unique_ptr<Guest>> v; const char* names[] = {"Alex", "Kim", "Jo"};
    for (int i = 0; i < 3; i++) { v.push_back(std::make_unique<Guest>()); v.back()->m = &w.pc(&r, (u8)(30 + i)); visit(*v.back(), names[i], (u64)(100 + i)); w.run(10, [&] { return ended(*v.back()->m); }); }
    BF_ASSERT(v[0]->m->node->state == NetState::Connected && v[1]->m->node->state == NetState::Connected && over(*v[2]->m) && v[2]->m->node->status == BUSY && v[2]->m->node->final);
    for (int i = 0; i < 2; i++) begin(*v[(size_t)i], {6000000});
    Machine& k = w.pc(&r, 40); play(k, "Lee", 77); w.run(10, [&] { return ended(k); }); BF_ASSERT(k.node->state == NetState::Connected && k.node->my_slot() == 1);        // visitors take no place in the game
    w.run(20, [&] { return v[0]->in.complete() && v[1]->in.complete(); }); BF_ASSERT(v[0]->box.right() && v[1]->box.right() && v[0]->in.complete() && v[1]->in.complete()); v[0]->m->node->shut(); w.run(4);
    visit(*v[2], "Jo", 102); w.run(10, [&] { return ended(*v[2]->m); }); BF_ASSERT(v[2]->m->node->state == NetState::Connected); printf("  three at once: two get it, the third one reads: %s\n", BUSY);
    // two are here, one of them leaves, the PC of the other one dies, and they are back at once: they get their own old place, whichever of the two it is, so there is still room for somebody else
    for (int left = 0; left < 2; left++) {
        World x(12); Router& q = x.home(KEEP, 1); Machine& o = x.pc(&q, 20); host(o, STORE, s); x.run(4); Guest g[2] = {{&x.pc(&q, 30), {}, {}}, {&x.pc(&q, 31), {}, {}}}; const char* who[] = {"Alex", "Kim"};
        auto come = [&](int k) { visit(g[k], who[k], (u64)(100 + k)); x.run(10, [&] { return ended(*g[k].m); }); BF_ASSERT(g[k].m->node->state == NetState::Connected); x.run(.5); };
        come(0); come(1); g[left].m->node->shut(); x.run(4); come(1 - left); come(1 - left); come(left); BF_ASSERT(g[1 - left].m->node->state == NetState::Connected);
    }
    printf("  somebody whose PC dies and who comes back at once keeps one place, not two\n");
    // the same copy once more, while the old connection still looks alive: it gets its own place back
    v[2]->m->unplugged = true; w.run(3); v[2]->m->node.reset(); v[2]->m->unplugged = false; visit(*v[2], "Jo", 102); w.run(10, [&] { return ended(*v[2]->m); }); BF_ASSERT(v[2]->m->node->state == NetState::Connected);
    // who only reads the question for a long time goes, and may come again
    w.run(1000, [&] { return over(*v[2]->m); }); BF_ASSERT(over(*v[2]->m) && v[2]->m->node->status == IDLE); visit(*v[2], "Jo", 102); w.run(10, [&] { return ended(*v[2]->m); }); BF_ASSERT(v[2]->m->node->state == NetState::Connected);
}
void trouble() {
    {   // the host closes the room in the middle
        World w(12); Router& r = w.home(KEEP, 1); r.out_rate = 0; Machine &h = w.pc(&r, 20), &g = w.pc(&r, 21); host(h, STORE, std::make_shared<Shelf>(std::vector<u64>{300000000})); w.run(4); Guest v{&g, {}, {}}; visit(v); w.run(10, [&] { return v.in.measured() && !g.node->gift_list.empty(); }); begin(v, {300000000}); w.run(1); BF_ASSERT(v.in.got() > 1000000 && !v.in.complete());
        h.node->shut(); w.run(2, [&] { return over(g); }); printf("  the host closes the room at %d %%: %s\n", v.in.percent(), g.node->status.c_str()); BF_ASSERT(over(g) && g.node->final && g.node->status == who("Sam") + " has closed the room."); const u64 had = v.in.got();
        // and opens it again: it goes on where it was
        w.run(1); h.node.reset(); auto s = std::make_shared<Shelf>(std::vector<u64>{300000000}); host(h, STORE, s); w.run(4); visit(v); begin(v, {300000000}); BF_ASSERT(v.in.got() == had); w.run(40, [&] { return v.in.complete(); }); BF_ASSERT(v.in.complete() && v.box.right() && s->reads < (300000000 - had) / PIECE * 11 / 10);
    }
    for (f64 dead : {6., 12., 40.}) {                           // the line is dead for a while
        World w(13); Router &a = w.home(KEEP, 1), &b = w.home(KEEP, 2); a.out_rate = 5e6; Machine &h = w.pc(&a, 20), &g = w.pc(&b, 21); auto s = std::make_shared<Shelf>(std::vector<u64>{20000000}); host(h, STORE, s); w.run(4); Guest v{&g, {}, {}}; visit(v); w.run(10, [&] { return v.in.measured() && !g.node->gift_list.empty(); }); begin(v, {20000000}); w.run(1.5); const u64 had = v.in.got(); BF_ASSERT(had > 2000000 && !v.in.complete());
        a.dead = true; const f64 t = w.t; w.run(dead); a.dead = false; int again = 0; while (!v.in.complete() && w.t - t < dead + 60) { if (over(g)) { BF_ASSERT(!g.node->final); again++; visit(v); begin(v, {20000000}); } w.run(.1); }
        printf("  a dead line for %.0f s at %.0f %%: everything is here %.1f s after it is back, %d new visits, %.1f %% travelled twice\n", dead, 100. * had / 20e6, w.t - t - dead, again, 100. * ((f64)s->reads * PIECE / 20e6 - 1)); BF_ASSERT(v.in.complete() && v.box.right() && (dead > 9) == (again > 0));
    }
    {   // only one direction is dead: the host hears nothing from the visitor any more and gives up, but the visitor must never read that they have closed the room
        World w(15); Router &a = w.home(KEEP, 1), &b = w.home(KEEP, 2); a.out_rate = 5e6; Machine &h = w.pc(&a, 20), &g = w.pc(&b, 21); auto s = std::make_shared<Shelf>(std::vector<u64>{20000000}); host(h, STORE, s); w.run(4); Guest v{&g, {}, {}}; visit(v); w.run(10, [&] { return v.in.measured() && !g.node->gift_list.empty(); }); begin(v, {20000000}); w.run(1.5);
        const f64 t = w.t; g.mute = true; int again = 0; while (!v.in.complete() && w.t - t < 90) { if (w.t - t > 25) g.mute = false; if (over(g)) { BF_ASSERT(!g.node->final); again++; visit(v); begin(v, {20000000}); } w.run(.1); }
        printf("  the visitor is not heard for 25 s: everything is here %.1f s after that, %d new visits\n", w.t - t - 25, again); BF_ASSERT(v.in.complete() && v.box.right() && w.t - t < 60);
    }
    {   // who only reads the question keeps the place until somebody else needs it
        World w(16); Router& r = w.home(KEEP, 1); Machine& h = w.pc(&r, 20); host(h, STORE, std::make_shared<Shelf>(std::vector<u64>{100000})); w.run(4); Guest a{&w.pc(&r, 30), {}, {}}, b{&w.pc(&r, 31), {}, {}}, c{&w.pc(&r, 32), {}, {}};
        visit(a, "Alex", 100); w.run(10, [&] { return ended(*a.m); }); w.run(300); BF_ASSERT(a.m->node->state == NetState::Connected); visit(b, "Kim", 101); w.run(10, [&] { return ended(*b.m); }); BF_ASSERT(b.m->node->state == NetState::Connected && a.m->node->state == NetState::Connected);
        visit(c, "Jo", 102); w.run(10, [&] { return ended(*c.m); }); BF_ASSERT(c.m->node->state == NetState::Connected && b.m->node->state == NetState::Connected); w.run(12); BF_ASSERT(over(*a.m) && !a.m->node->final && !over(*b.m) && !over(*c.m)); printf("  five minutes in front of the question, and still there. When a third one comes, the place goes to them\n");
    }
    {   // a visitor who tries to be more than that
        World w(14); Router& r = w.home(KEEP, 1); Machine &h = w.pc(&r, 20), &g = w.pc(&r, 21), &k = w.pc(&r, 22); auto s = std::make_shared<Shelf>(std::vector<u64>{100000}); host(h, STORE, s); w.run(4); play(k, "Kim", 33); w.run(10, [&] { return ended(k); }); h.got.clear(); k.got.clear();
        Guest v{&g, {}, {}}; visit(v); w.run(10, [&] { return ended(g); }); Rng x(5); g.node->voice_on = h.node->voice_on = k.node->voice_on = true;
        for (int i = 0; i < 3000; i++) { u8 b[300]; const size_t n = 1 + x.next() % 299; for (size_t j = 0; j < n; j++) b[j] = (u8)x.next(); b[0] = x.chance(.5f) ? (u8)(x.next() % 6) : b[0]; g.node->send(0, x.chance(.5f) ? NetChannel::Reliable : NetChannel::Unreliable, b, n); g.node->talk(b, std::min<size_t>(n, 100)); if (i % 10 == 0) w.run(.01); }
        w.run(2); for (const Machine* m : {&h, &k}) { for (const NetEvent& e : m->got) BF_ASSERT(e.type != NetEvent::Message && e.type != NetEvent::PeerJoined && e.type != NetEvent::PeerLeft); BF_ASSERT(m->node->voices.empty()); } BF_ASSERT(k.node->state == NetState::Connected && !s->reads && !h.node->info(2).connected && !h.node->info(3).connected);
        printf("  a visitor who sends 3000 messages and voices: nothing of it reaches the match\n");
        // thrown out of the match once, and back as a visitor: no
        h.node->kick(1, ""); w.run(2); Guest u{&k, {}, {}}; visit(u, "Kim", 33); w.run(20, [&] { return ended(k); }); BF_ASSERT(over(k) && k.node->status == REMOVED);
    }
    {   // notes of yesterday, played back by somebody who listens at the meeting point: no place, no answer that costs anything
        World w(15); Machine &h = w.pc(&w.home(KEEP, 1), 20), &g = w.pc(&w.home(KEEP, 2), 21); host(h, STORE, std::make_shared<Shelf>(std::vector<u64>{100000})); w.run(4); Guest v{&g, {}, {}}; visit(v); w.run(10, [&] { return ended(g); }); BF_ASSERT(g.node->state == NetState::Connected); g.node->shut(); w.run(3); const auto tape = w.brokers[0].tape; BF_ASSERT(tape.size() > 2);
        h.node->shut(); w.run(2); h.node.reset(); host(h, STORE, std::make_shared<Shelf>(std::vector<u64>{100000})); w.run(4); for (int k = 0; k < 20; k++) for (auto& [topic, d] : tape) h.node->play_back(topic, std::vector<u8>(d.begin(), d.end())); w.run(2); BF_ASSERT(h.node->visitors() == 0); g.node.reset(); visit(v); w.run(10, [&] { return ended(g); }); BF_ASSERT(g.node->state == NetState::Connected && h.node->visitors() == 1); printf("  recorded notes played back 20 times: they take nobody's place\n");
    }
}
} // namespace
int main(int argc, char** argv) {
    setvbuf(stdout, nullptr, _IOLBF, 0); const std::string only = argc > 1 ? argv[1] : ""; auto run = [&](const char* n, auto f) { if (only.empty() || only == n) f(); };
    run("way", [] { the_whole_way("in the same home", true, false, 0, 3); the_whole_way("the same beside a match", true, true, 0, 4); the_whole_way("across town, 40 Mbit/s up", false, false, 5e6, 6); the_whole_way("the same beside a match", false, true, 5e6, 10); the_whole_way("10 Mbit/s up beside a match", false, true, 1.25e6, 36); });
    run("back", [] { back_at_once(); }); run("no", [] { refusals(); }); run("map", [] { a_map(); }); run("several", [] { several(); }); run("trouble", [] { trouble(); }); puts("visit ok"); return 0;
}
