// Whole matches with scripted players on bad lines: does everybody see the same game, how late, how smoothly, for how many bytes, and does it stay so when somebody comes, goes, or sends rubbish?
#include "net/match_kit.h"
#include "asset/assets.h"

static void report(Party& t, const char* title, f64 seconds) {
    std::printf("  %s: %.0f s of play, host tick %.2f ms\n", title, seconds, t.ms / (f64)t.ticks);
    for (auto& up : t.seat) if (up) {
        Seat& q = *up; const auto& st = t.rep.snaps(q.slot).stats; const f64 on = std::max(1., t.now - q.joined);
        std::printf("    %s on a %s line (%.0f ms, %.0f %% lost): sees the store %.0f ms late, enemies %.1f cm off on average (%.0f cm at worst), their aim %.2f deg; the other player %.1f cm (%.0f cm); of %llu looks %llu missing, %llu too many, %llu in another state, %llu jerks; nothing newer there %.1f %% of the time\n", q.name.c_str(), q.wire.line.name, q.wire.line.delay * 1e3, q.wire.line.loss * 100, q.behind.mean() * 1e3, q.enemy_off.mean() * 100, q.enemy_off.most * 100, q.enemy_turn.mean() * 180 / PI, q.mate_off.mean() * 100, q.mate_off.most * 100, (unsigned long long)q.looked, (unsigned long long)q.missing, (unsigned long long)q.phantom, (unsigned long long)q.wrong_state, (unsigned long long)q.jerks, q.ran_dry * 100. / std::max<u64>(1, q.ticks));
        std::printf("      the host has him %.1f cm off (%.0f cm at worst); snapshots %u, %.0f bytes on average, %u at most; down %.1f KB/s, up %.1f KB/s; his tick %.2f ms\n", q.me_off.mean() * 100, q.me_off.most * 100, st.count, (f64)st.bytes / std::max(1u, st.count), st.largest, q.wire.down / on / 1e3, q.wire.up / on / 1e3, q.ms / std::max<u64>(1, q.ticks));
        CHECK(q.wire.down / on < 40e3 && q.wire.up / on < 40e3, "more than 40 KB a second"); CHECK(!q.rep.received().broken && !q.rep.nonsense && !t.rep.nonsense, "%u damaged snapshots, %u and %u messages not understood", q.rep.received().broken, q.rep.nonsense, t.rep.nonsense);
        CHECK(q.enemy_off.mean() < .06f && q.missing < q.looked / 200 + 5 && q.phantom < q.looked / 200 + 5 && q.wrong_state < q.looked / 100 + 5, "the picture is not right"); CHECK(q.me_off.mean() < .02f, "the host has %s %.1f cm off", q.name.c_str(), q.me_off.mean() * 100); CHECK(q.jerks < q.looked / 2000 + 3, "%llu jerks", (unsigned long long)q.jerks);
        CHECK(st.count == st.full || (f64)st.bytes / st.count < 1200, "%.0f bytes on average", (f64)st.bytes / st.count);
        const int barks = q.due[(int)Ev::DogBark], heard = q.seen[(int)Ev::DogBark]; if (barks) std::printf("      dogs barked %d times, he heard %d\n", barks, heard); CHECK(heard >= barks * 8 / 10 - 1, "%s heard %d of %d barks", q.name.c_str(), heard, barks);
    }
}
// Everybody stands still for a moment, in the break after a wave: then all numbers must be the same everywhere.
static void compare_all(Party& t, const std::string& when) { t.busy = false; const f32 timer = t.s.wave.timer; t.s.wave.timer = 60; t.run(2.5f); t.agree(when.c_str(), true); t.s.wave.timer = timer; t.busy = true; }

// Everybody armed for a late wave.
static void skip_to(Party& t, int wave) {
    Sim& s = t.s; s.wave.phase = Phase::Prep; s.wave.number = wave; s.wave.timer = 6;
    for (Player& p : s.players) if (p.active) { give_weapon(s, (int)(&p - s.players), WeaponSlot{wave > 12 ? WeaponId::NightShift : WeaponId::AssemblyRequired, (u8)std::min(3, wave / 5), 0, 30, 180}); p.money = 1500 * wave; p.plate_hp = 100; p.plates = 2; p.frags = 4; p.second_wind = true; p.medkits = 2; loadout_changed(p); }
}
static void match(const MapData& map, const char* title, u64 seed, std::vector<Wire> lines, int waves, int from = 1) {
    Party t(map, seed); for (const Wire& l : lines) t.join(l); CHECK(t.until([&] { for (auto& q : t.seat) if (q && !(q->rep.ready() && t.rep.ready(q->slot) && q->me().active)) return false; return true; }, 6), "%s: not everybody arrived", title); t.run(1); t.agree("in the lobby"); t.rep.start(t.s); if (from > 1) skip_to(t, from); const f64 began = t.now; int won = 0; std::string memory;
    for (; won < waves && t.now - began < 1500 && t.s.wave.phase != Phase::Defeat; t.step()) {
        for (Player& p : t.s.players) if (p.active && p.can_fight() && p.health < 30) p.health = 55;                      // scripted players are no heroes: this test is about the lines, not about winning
        bool clear = false; for (const SimEvent& e : t.last) clear |= e.type == Ev::WaveClear;
        if (clear) { compare_all(t, strf("%s after wave %d", title, ++won)); memory += strf(" %.1f", mallinfo2().uordblks / 1e6); }       // runs on for a moment: t.last is another list afterwards
    }
    CHECK(won == waves, "%s: only %d of %d waves, phase %d", title, won, waves, (int)t.s.wave.phase); report(t, title, t.now - began); std::string kills; for (Player& p : t.s.players) if (p.active) kills += strf(" %s %d kills $%d,", p.name, p.kills, p.earned); std::printf("    %d waves;%s memory after each: %s MB\n", won, kills.c_str(), memory.c_str());
}

// ---- coming and going ----
static const Wire GOOD{"good", .005, .015, .002}, FAR{"far", .03, .04, .004};
static bool playing(Party& t, int slot) { Seat* q = t.seat[(size_t)slot].get(); return q && q->rep.ready() && t.rep.ready(slot) && q->me().active; }
static void coming_and_going(const MapData& map) {
    Party t(map, 5); t.join(GOOD, 111); CHECK(t.until([&] { return playing(t, 1); }, 4), "the first guest"); t.rep.start(t.s); skip_to(t, 4); CHECK(t.until([&] { return t.s.wave.phase == Phase::Fight && t.s.wave.alive >= 3; }, 40), "the fight begins");
    const f64 at = t.now; Seat* b = &t.join(FAR, 222); CHECK(t.until([&] { return playing(t, 2); }, 4), "somebody joins in the middle of a fight"); std::printf("  late guest plays %.2f s after the host heard of him, with $%d in wave %d\n", t.now - at, b->me().money, t.s.wave.number); CHECK(b->me().money == t.s.players[2].money && b->me().money >= 500 && b->me().money <= 4000 && b->me().weapons[0].id == t.s.players[2].weapons[0].id, "what a late guest gets"); CHECK(b->seen[(int)Ev::PlayerSpawn] == 1, "he is put into the store once, not %d times", b->seen[(int)Ev::PlayerSpawn]);
    t.run(12); t.busy = false; for (Enemy& e : t.s.enemies) if (e.hostile()) sim_hurt_enemy(t.s, e, 1e6f, HIT_BODY, e.pos, {0, 0, 1}, 0, WeaponId::AssemblyRequired, 0);
    t.run(1); sim_money(t.s, 2, 2345, (int)Pay::Other); give_weapon(t.s, 2, WeaponSlot{WeaponId::BulkBuy, 1, 5, 6, 40}); t.s.players[2].frags = 3; t.s.players[2].medkits = 2; t.s.players[2].plate_hp = 80; t.s.players[2].plates = 2; t.run(1.5f); const Player had = t.s.players[2];
    CHECK(b->me().money == had.money && b->me().weapons[0].id == had.weapons[0].id && b->me().weapons[1].id == had.weapons[1].id && b->me().frags == 3, "he has what he was given: $%d of %d", b->me().money, had.money);
    t.leave(2); t.run(2); CHECK(!t.s.players[2].active && !t.seat[1]->m.players[2].active, "he is gone everywhere");
    t.join(FAR, 222); CHECK(t.until([&] { return playing(t, 2); }, 4), "he comes back"); t.run(1); b = t.seat[2].get(); const Player& now = b->me();
    CHECK(now.money == had.money && now.earned == had.earned && now.kills == had.kills && now.frags == had.frags && now.medkits == had.medkits && std::fabs(now.plate_hp - had.plate_hp) < 1 && now.weapons[0].id == had.weapons[0].id && now.weapons[0].tier == had.weapons[0].tier && now.weapons[0].attach == had.weapons[0].attach && now.weapons[1].id == had.weapons[1].id && now.weapons[1].mag + now.weapons[1].reserve == had.weapons[1].mag + had.weapons[1].reserve, "with everything he had: $%d of %d, %s", now.money, had.money, wdef(now.weapons[0].id).name);
    std::printf("  he left with $%d and %s, and has the same after coming back\n", had.money, wdef(had.weapons[0].id).name);
    // Leaving is no way to get up from the floor.
    CHECK(t.until([&] { return t.s.wave.phase == Phase::Fight; }, 60), "the next fight"); t.run(1); t.s.players[2].spawn_protect = 0; t.s.players[2].second_wind = false; sim_hurt_player(t.s, 2, 1000, {}, -1); t.run(.5f); CHECK(b->me().stance == Stance::Downed && b->m.players[2].bleed > 0, "down"); t.leave(2); t.run(.5f); t.join(FAR, 222); CHECK(t.until([&] { return playing(t, 2); }, 4), "back again"); t.run(.5f); b = t.seat[2].get(); CHECK(t.s.players[2].stance == Stance::Dead && b->me().stance == Stance::Dead, "he waits for the next break, stance %d", (int)b->me().stance);
    for (int i = 0; i < 40 && t.s.wave.phase == Phase::Fight; i++) { for (Enemy& e : t.s.enemies) if (e.hostile()) sim_hurt_enemy(t.s, e, 1e6f, HIT_BODY, e.pos, {0, 0, 1}, 0, WeaponId::AssemblyRequired, 0); t.run(2); }
    t.run(1.5f); CHECK(t.s.wave.phase != Phase::Fight && b->me().stance == Stance::Stand && b->me().health > 90 && dist(b->me().body.pos, t.s.players[2].body.pos) < .05f, "the break brings him back: stance %d, health %.0f", (int)b->me().stance, b->me().health); t.agree("after the break");
    // Somebody else in the same place starts like everybody else.
    t.leave(2); t.run(.3f); t.join(GOOD, 333); CHECK(t.until([&] { return playing(t, 2); }, 4), "somebody else"); t.run(.5f); CHECK(t.seat[2]->me().money <= 4000 && t.seat[2]->me().held().id == WeaponId::StockingStuffer && t.seat[2]->me().kills == 0, "a stranger gets nothing of it: $%d, %s", t.seat[2]->me().money, wdef(t.seat[2]->me().held().id).name); t.agree("at the end");
}
// The line is dead for a while. He is shown as reconnecting, nothing can hurt him, and then he goes on where he was.
static void dead_line(const MapData& map) {
    Party t(map, 6); Seat& a = t.join(FAR, 111); CHECK(t.until([&] { return playing(t, 1); }, 4), "the guest"); t.rep.start(t.s); skip_to(t, 5); CHECK(t.until([&] { return t.s.wave.phase == Phase::Fight && t.s.wave.alive >= 3; }, 40), "the fight begins"); t.run(4); t.s.players[1].health = 60; const vec3 at = a.me().body.pos;
    a.script = [&](Seat& q) { q.cmd = Party::still(q.cmd); q.cmd.move_y = std::sin((f32)q.ticks * .05f); }; a.wire.cut = true; t.run(2); CHECK(!t.s.players[1].connected, "the host sees that he is gone"); const f32 health = t.s.players[1].health; sim_hurt_player(t.s, 1, 30, at, -1); t.run(3); CHECK(t.s.players[1].health >= health - .5f, "nothing hurts him meanwhile: %.0f of %.0f", t.s.players[1].health, health);
    const int before = a.rep.received().taken; a.wire.cut = false; CHECK(t.until([&] { return t.s.players[1].connected && a.rep.received().taken > (u32)before + 3; }, 4), "he is back"); a.script = nullptr; t.run(8); CHECK(a.jerks < 40, "%llu jerks", (unsigned long long)a.jerks); compare_all(t, "after five seconds without a line"); std::printf("  five seconds without a line: he played on afterwards, health %.0f as before\n", health);
    t.leave(1);
}
static void next_match(const MapData& map) {                // the same people play again: everything starts over, and what is still on its way from the last match is ignored
    Party t(map, 7); t.join(FAR, 111); t.join(GOOD, 222); CHECK(t.until([&] { return playing(t, 1) && playing(t, 2); }, 4), "two guests"); t.rep.start(t.s); skip_to(t, 6); t.run(25); t.busy = false;
    sim_init(t.s, map, 99, true); sim_add_player(t.s, "The host", 0); t.rep.begin(); for (int i : {1, 2}) t.rep.join(t.s, i, t.seat[(size_t)i]->name, t.seat[(size_t)i]->install); for (auto& p : t.past) p.tick = 0;
    for (int i : {1, 2}) { t.seat[(size_t)i]->had_me = false; t.seat[(size_t)i]->due.clear(); t.seat[(size_t)i]->seen.clear(); } CHECK(t.until([&] { return playing(t, 1) && playing(t, 2) && t.seat[1]->m.wave.phase == Phase::Lobby && t.seat[2]->m.wave.phase == Phase::Lobby; }, 4), "back in the lobby"); t.run(1);
    for (int i : {1, 2}) { t.seat[(size_t)i]->seen.clear(); t.seat[(size_t)i]->due.clear(); }      // counted from here, where nothing happens: until its greeting arrived, a guest far away was still in the last tenth of a second of the first match
    for (int i : {1, 2}) CHECK(t.seat[(size_t)i]->me().money == START_MONEY && !t.seat[(size_t)i]->me().kills && t.seat[(size_t)i]->rep.received().broken == 0, "guest %d starts over: $%d", i, t.seat[(size_t)i]->me().money);
    t.agree("in the second lobby"); t.rep.start(t.s); skip_to(t, 3); t.busy = true; t.run(30); compare_all(t, "in the second match"); std::printf("  a second match with the same guests starts clean\n");
}
static void other_version(const MapData& map) {             // two copies of the game that do not fit together say so, both of them
    Party t(map, 8); Seat& q = t.join(GOOD, 111); RepClient other; other.send = q.rep.send; q.rep.send = [](int, int, const std::vector<u8>&) {}; Sim m; t.run(.1f); (void)other;
    std::vector<std::vector<u8>> out; RepHost h; Sim s; sim_init(s, map, 1, true); sim_add_player(s, "The host", 0); h.begin(); h.send = [&](int, int, const std::vector<u8>& d) { out.push_back(d); }; h.join(s, 1, "Sam", 5); CHECK(out.size() == 1, "a greeting"); RepClient c; std::vector<std::vector<u8>> back; c.send = [&](int, int, const std::vector<u8>& d) { back.push_back(d); }; const MapData& wrong = &map == &arena() ? arena_with_doors() : arena(); if (wrong.hash == map.hash) { std::puts("  (both maps have the same print, skipped)"); return; }
    CHECK(c.take(m, wrong, out[0].data(), out[0].size(), 1) && !c.error.empty() && !c.ready() && back.size() == 1, "the guest notices"); CHECK(h.take(s, 1, back[0].data(), back[0].size(), 1) && h.error.find("Sam") != std::string::npos && !h.ready(1) && !s.players[1].active, "the host notices"); std::printf("  two versions: the guest reads \"%s\", the host \"%s\"\n", c.error.c_str(), h.error.c_str());
}
static void another_map(const MapData& map) {               // the host plays another map: the guest learns its number from the greeting and answers only when he has loaded it. The host changes the map as often as he likes, and what this map says about itself is the same on both sides
    MapData second = arena(), third = arena_with_doors(); second.card.number = 7; third.card.number = 9; second.hash ^= 0x77; third.hash ^= 0x99; Party t(second, 11); std::vector<std::vector<u8>> back; Sim m; RepClient c; c.send = [&](int, int, const std::vector<u8>& d) { back.push_back(d); };
    std::vector<std::vector<u8>> out; RepHost h; h.send = [&](int, int, const std::vector<u8>& d) { out.push_back(d); }; Sim s; sim_init(s, second, 1, true); sim_add_player(s, "The host", 0); h.begin(); h.join(s, 1, "Sam", 5); CHECK(out.size() == 1 && c.wants_map() == -1, "a greeting");
    CHECK(c.take(m, map, out[0].data(), out[0].size(), 1) && c.wants_map() == 7 && back.empty() && c.error.empty() && !c.ready(), "he shall load map 7 first, and says nothing yet: %d, %zu answers", c.wants_map(), back.size()); CHECK(!c.map_ready(m, map) && !c.map_ready(m, third) && back.empty() && c.wants_map() == 7, "the wrong map is no answer");
    sim_init(s, third, 2, true); sim_add_player(s, "The host", 0); h.begin(); h.join(s, 1, "Sam", 5); CHECK(c.take(m, map, out[1].data(), out[1].size(), 2) && c.wants_map() == 9, "the host has changed his mind"); CHECK(!c.map_ready(m, second) && c.map_ready(m, third) && c.wants_map() == -1 && back.size() == 1 && c.error.empty() && m.map == &third, "now he has it");
    CHECK(h.take(s, 1, back[0].data(), back[0].size(), 2) && h.ready(1) && h.error.empty() && s.players[1].active, "and the host lets him in"); MapData fake = third; fake.hash ^= 1; RepClient e; e.send = c.send; Sim n; CHECK(e.take(n, map, out[1].data(), out[1].size(), 2) && e.map_ready(n, fake) && !e.error.empty() && back.size() == 2 && h.take(s, 1, back[1].data(), back[1].size(), 2) && !h.error.empty(), "the same number with another content is another version: \"%s\"", e.error.c_str());
    // The state of the map itself, on a bad line and for somebody who comes late
    Party p(map, 12); p.join(FAR, 111); CHECK(p.until([&] { return playing(p, 1); }, 4), "a guest"); p.run(1); const auto cost = [&] { return p.rep.snaps(1).kind_bits[RK_MAP]; }; const u64 still = cost(); for (int i = 0; i < 16; i++) p.s.map_state[i] = 0x9E3779B9u * (u32)(i + 1); p.run(.6f); CHECK(!std::memcmp(p.s.map_state, p.seat[1]->m.map_state, sizeof p.s.map_state), "sixteen words arrive as they are");
    p.join(FAR, 222); CHECK(p.until([&] { return playing(p, 2); }, 4), "somebody late"); p.run(.5f); CHECK(!std::memcmp(p.s.map_state, p.seat[2]->m.map_state, sizeof p.s.map_state), "he knows it, too"); const u64 before = cost(); p.run(2); CHECK(cost() == before && still == 0, "nothing travels while nothing changes: %llu bits", (unsigned long long)(cost() - before)); p.s.map_state[5] ^= 4; p.run(.6f); CHECK(p.seat[1]->m.map_state[5] == p.s.map_state[5] && p.seat[2]->m.map_state[5] == p.s.map_state[5], "one bit"); std::printf("  another map: asked for by number, loaded, joined. One changed bit of its state costs %.0f bytes\n", (f64)(cost() - before) / 8);
}
static void barks(const MapData& map) {                     // "You will hear them first": a dog is heard on every line. What nobody misses, such as steps, stays away from a slow one
    for (const Wire& l : {GOOD, FAR, Wire{"relay", .01, .06, .01, true}}) {
        Party t(map, 10); Seat& q = t.join(l, 111); t.busy = false; CHECK(t.until([&] { return playing(t, 1); }, 4), "the guest"); t.rep.start(t.s); t.s.wave.timer = 90; t.run(1); q.seen.clear(); int sent = 0;
        t.script = [&](Party& p) { p.cmd = p.still(p.cmd); if (sent < 60 && p.s.tick % 24 == 0) { sent++; p.s.emit({Ev::DogBark, 7, -1, 0, p.s.players[0].eye_pos() + vec3{6, 0, 0}}); p.s.emit({Ev::Footstep, 0, 0, 0, p.s.players[0].body.pos}); } };
        t.run(26); const int heard = q.seen[(int)Ev::DogBark], steps = q.seen[(int)Ev::Footstep]; std::printf("  on a %s line: %d of %d barks, %d of %d steps\n", l.name, heard, sent, steps, sent); CHECK(sent == 60 && heard >= 54 && heard <= 60, "%d barks of %d on a %s line", heard, sent, l.name); CHECK(l.relay ? steps == 0 : steps >= 54, "%d steps on a %s line", steps, l.name);
    }
}
// As many enemies at once as the rules allow, all of them at work because nobody dies, and everybody talks on the walkie-talkie: what does that cost, does any news have to wait for room, and do the voices get through beside it?
static void crowd(const MapData& map, int wave, const std::vector<Wire>& lines, int voices, f32 seconds) {
    Party t(map, 40 + (u64)wave); for (const Wire& l : lines) t.join(l); t.shops = false; const int people = 1 + (int)lines.size(), cap = wave_alive_cap(wave_def(wave, people), people); CHECK(t.until([&] { for (int i = 1; i < people; i++) if (!playing(t, i)) return false; return true; }, 9), "not everybody arrived"); t.rep.start(t.s); skip_to(t, wave);
    u16 id[MAX_ENEMIES] = {}; f32 hp[MAX_ENEMIES] = {}, armor[MAX_ENEMIES] = {}; auto step = [&] {
        t.step(); for (Player& p : t.s.players) if (p.active) { p.health = std::max(p.health, 70.f); p.bleed = std::max(p.bleed, 5.f); }
        for (int i = 0; i < MAX_ENEMIES; i++) { Enemy& e = t.s.enemies[i]; if (!e.alive()) id[i] = 0; else if (id[i] != e.id) { id[i] = e.id; hp[i] = e.hp; armor[i] = e.armor; } else { e.hp = hp[i]; e.armor = armor[i]; } }
    };
    for (const f64 t0 = t.now; t.now - t0 < 90 && t.s.wave.alive < cap - 2 && t.s.wave.phase != Phase::Defeat;) step();
    struct Sum { u64 down0 = 0, down = 0; f64 most = 0; u32 count = 0, partial = 0; u64 bytes = 0; Stat wait, voice; std::vector<f64> said; } sum[SIM_PLAYERS]; Stat alive; f64 talk = 0, began = t.now; int n = 0;
    for (auto& q : t.seat) if (q) { Sum& m = sum[q->slot]; const auto& st = t.rep.snaps(q->slot).stats; m.down0 = m.down = q->wire.down; m.count = st.count; m.partial = st.partial; m.bytes = st.bytes; q->enemy_off = Stat{}; q->looked = q->missing = q->jerks = 0; q->voices.clear(); }
    while (t.now - began < seconds && t.s.wave.phase == Phase::Fight) {
        for (talk += TICK; talk >= .04; talk -= .04) for (auto& q : t.seat) for (int v = 0; q && v < (q->wire.line.relay ? std::min(voices, 1) : voices); v++) { Sum& m = sum[q->slot]; m.said.push_back(t.now); q->wire.say((int)m.said.size() - 1, q->wire.line.relay ? 56 : 128); }       // the sizes of a voice, and one at a time through a relay: Node::pass_on()
        step(); n++; int now = 0; for (Enemy& e : t.s.enemies) now += e.alive(); alive.add((f32)now);
        for (auto& q : t.seat) if (q) { Sum& m = sum[q->slot]; if (n % 60 == 0) { m.most = std::max(m.most, (f64)(q->wire.down - m.down)); m.down = q->wire.down; } if (const WorldState* w = q->rep.received().latest(); w && n % 6 == 0) for (int i = 0; i < MAX_ENEMIES; i++) if (t.s.enemies[i].alive() && w->row(RK_ENEMY, i)[E_STATE]) m.wait.add((f32)(w->tick - w->age_of(RK_ENEMY, i)) * TICK); }
    }
    std::printf("  wave %d, %d players: %.0f at once on average, %.0f at most, host tick %.2f ms\n", wave, people, alive.mean(), alive.most, t.ms / (f64)t.ticks); CHECK(alive.most >= cap - 3 && n > seconds * 50, "only %.0f of %d at once for %.0f s", alive.most, cap, n * TICK);
    for (auto& q : t.seat) if (q) {
        Sum& m = sum[q->slot]; const auto& st = t.rep.snaps(q->slot).stats; for (auto& [at, k] : q->voices) if (k < (int)m.said.size()) m.voice.add((f32)(at - m.said[(size_t)k])); const f64 took = t.now - began, came = (f64)m.voice.n / (f64)std::max<size_t>(1, m.said.size());
        std::printf("    %s line: %.1f KB/s down, %.1f in the busiest second, a state is %.0f bytes, %.1f %% not complete, news of an enemy waits %.0f ms at most; enemies %.1f cm off, %llu missing, %llu jerks; %.1f %% of the voices arrive, %.0f ms on the way, %.0f at most\n", q->wire.line.name, (f64)(q->wire.down - m.down0) / took / 1e3, m.most / 1e3, (f64)(st.bytes - m.bytes) / std::max(1u, st.count - m.count), (st.partial - m.partial) * 100. / std::max(1u, st.count - m.count), m.wait.most * 1e3, q->enemy_off.mean() * 100, (unsigned long long)q->missing, (unsigned long long)q->jerks, came * 100, m.voice.mean() * 1e3, m.voice.most * 1e3);
        CHECK(m.most < (q->wire.line.relay ? 12e3 : 32e3), "%.1f KB in the busiest second", m.most / 1e3); CHECK(m.wait.most < .25f, "an enemy without news for %.2f s", m.wait.most); CHECK(q->enemy_off.mean() < .03f && q->missing < q->looked / 200 + 5 && q->jerks < q->looked / 2000 + 3, "the picture is not right"); CHECK(!voices || came > 1 - q->wire.line.loss * 1.5 - .03, "%.1f %% of the voices", came * 100); CHECK(m.voice.most < q->wire.line.delay + q->wire.line.jitter + (q->wire.line.relay ? .25 : .06), "a voice was %.0f ms on the way", m.voice.most * 1e3);
    }
}
static void how_it_runs(const MapData& map) {               // a guest's computer tells the host's how smoothly the game runs there
    Party t(map, 12); Seat& q = t.join(FAR, 111); SpeedNote n, got; n.seconds = 30; n.pictures = 60; n.wave = 1; q.rep.speed(n); t.run(.5f); CHECK(!t.rep.speed(1, got), "nobody has asked a guest who is not here yet"); CHECK(t.until([&] { return playing(t, 1); }, 4), "the guest");
    n.pictures = 61; q.rep.speed(n); n.pictures = 62; q.rep.speed(n); t.run(1); CHECK(t.rep.speed(1, got) && got.pictures == 62 && got.wave == 1 && !t.rep.speed(1, got) && !t.rep.speed(0, got) && !t.rep.speed(9, got) && !t.rep.nonsense, "the newest note arrives, once"); std::printf("  how it runs at the other end arrives: %s\n", got.line().c_str());
}
// ---- rubbish ----
static bool sane(const Sim& s) {
    for (const Player& p : s.players) if (p.active && !(finite(p.body.pos) && std::isfinite(p.yaw) && std::isfinite(p.pitch) && (int)p.stance <= last_of<Stance>() && (int)p.act <= last_of<Act>() && p.weapons[0].id < WeaponId::COUNT && p.weapons[1].id < WeaponId::COUNT && p.cur < 2 && p.reviving < SIM_PLAYERS && p.cart < MAX_CARTS && p.money >= 0 && p.health >= 0 && p.health <= PLAYER_HP + .5f)) return false;
    for (const Enemy& e : s.enemies) if (!finite(e.pos) || (int)e.state > last_of<EState>() || e.type >= EnemyType::COUNT || e.gun >= WeaponId::COUNT) return false;
    for (const Projectile& q : s.projectiles) if (!finite(q.body.pos) || (int)q.kind > last_of<ProjKind>()) return false;
    return true;
}
static void rubbish(const MapData& map, int rounds) {
    Party t(map, 9); Seat& q = t.join(GOOD, 111); std::vector<std::vector<u8>> down, up; Rng r(4); auto tape = [&](std::vector<std::vector<u8>>& to, const std::vector<u8>& d) { if (to.size() < 600) to.push_back(d); else to[(size_t)r.irange(0, 599)] = d; };
    auto host_send = t.rep.send; t.rep.send = [&, host_send](int to, int slot, const std::vector<u8>& d) { tape(down, d); host_send(to, slot, d); }; auto guest_send = q.rep.send; q.rep.send = [&, guest_send](int to, int slot, const std::vector<u8>& d) { tape(up, d); guest_send(to, slot, d); };
    CHECK(t.until([&] { return playing(t, 1); }, 4), "the guest"); t.rep.start(t.s); skip_to(t, 12); t.run(12); u64 n = 0, taken_up = 0, taken_down = 0; const u32 broken = q.rep.received().broken;
    auto spoil = [&](std::vector<u8> d) { for (int k = r.irange(1, 5); k--;) { if (d.size() < 2) break; if (r.chance(.7f)) d[(size_t)r.irange(r.chance(.1f) ? 0 : 1, (int)d.size() - 1) % d.size()] ^= (u8)(1 << r.irange(0, 7)); else if (r.chance(.5f)) d.resize((size_t)r.irange(1, (int)d.size())); else { const auto& o = r.chance(.5f) ? up : down; const auto& x = o[(size_t)r.irange(0, (int)o.size() - 1)]; d.insert(d.end(), x.begin() + 1, x.end()); if (d.size() > 3000) d.resize(3000); } } return d; };
    auto noise = [&](u8 first) { std::vector<u8> d((size_t)r.irange(1, 300)); for (u8& b : d) b = (u8)r.next(); d[0] = (u8)((first & 0xf8) | r.irange(0, 7)); return d; };
    // `rounds` ticks with a lying guest, then with a lying host. The liar's messages go straight in, between the real ones.
    for (int i = 0; i < rounds; i++) { for (int k = 0; k < 6; k++) { const auto d = r.chance(.2f) ? noise(up.back()[0]) : spoil(up[(size_t)r.irange(0, (int)up.size() - 1)]); taken_up += t.rep.take(t.s, 1, d.data(), d.size(), t.now); n++; } t.step(); CHECK(sane(t.s), "the host's match after a lying guest"); if (t.s.wave.phase == Phase::Defeat) { t.s.wave.phase = Phase::Prep; t.s.wave.over = false; t.s.wave.timer = 3; } }
    for (int i = 0; i < rounds; i++) { for (int k = 0; k < 6; k++) { auto d = r.chance(.2f) ? noise(down.back()[0]) : spoil(down[(size_t)r.irange(0, (int)down.size() - 1)]); if ((d[0] & 7) == 1) continue; taken_down += q.rep.take(q.m, map, d.data(), d.size(), q.clock); n++; } t.step(); CHECK(sane(q.m), "a guest's picture after a lying host"); }
    std::printf("  rubbish: %llu spoiled messages during a fight, %llu and %llu of them still meant something, %u and %u refused, %u damaged states noticed; both machines kept running\n", (unsigned long long)n, (unsigned long long)taken_up, (unsigned long long)taken_down, t.rep.nonsense, q.rep.nonsense, q.rep.received().broken - broken);
}

int main(int argc, char** argv) {
    setvbuf(stdout, nullptr, _IOLBF, 0); log_set_level(LogLevel::Warn); vfs_init(BF_DEV_DATA_DIR, nullptr); const std::string only = argc > 1 ? argv[1] : ""; auto on = [&](const char* s) { return only.empty() || only == s; }; MapData store; const bool have = vfs_exists("map/store.bfmap") && map_load("store", store); const MapData& map = have ? store : arena(); std::printf("whole matches in %s\n", have ? "the store" : "the test arena (the store map is not there)");
    if (on("two")) match(map, "two players, 80 ms, 3 % lost", 1, {{"far", .03, .04, .004}}, 3);
    if (on("four")) match(map, "four players, four kinds of lines", 2, {{"good", .005, .015, .002}, {"far and shaky", .05, .06, .02}, {"relay", 0, .05, .01, true}}, 3);
    if (on("late")) match(map, "waves 12 to 14", 3, {{"far", .03, .04, .004}, {"good", .005, .015, .002}}, 3, 12);
    if (on("relay")) match(map, "waves 12 and 13 through a relay", 4, {{"relay", .01, .06, .01, true}}, 2, 12);
    if (on("crowd")) { crowd(map, 14, {{"good", .005, .015, .002}, {"far", .03, .04, .004}, {"bad", .05, .15, .04}}, 3, 30); crowd(map, 14, {{"relay", .01, .06, .01, true}}, 1, 30); crowd(map, 10, {{"bad", .05, .15, .04}}, 1, 30); }          // wave 10: two helicopters that shoot and bring men
    if (on("going")) { coming_and_going(map); dead_line(map); next_match(map); other_version(map); }
    if (on("map")) another_map(map);
    if (on("barks")) { barks(map); how_it_runs(map); }
    if (on("rubbish")) rubbish(map, 4000);
    return finish("match");
}
