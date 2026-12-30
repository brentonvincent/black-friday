#include "client/harness.h"
#include "client/names.h"
#include "client/pad_hand.h"
#include "game/rules.h"
#include <SDL3/SDL_keyboard.h>
#include <csignal>
#include <cstdlib>
#include <filesystem>
#include <sstream>
namespace bf {
using Words = std::vector<std::string>;
static Words split(const std::string& line) {               // spaces separate words, "double quotes" keep them together, # starts a comment
    Words w; std::string cur; bool quoted = false, any = false; auto end = [&] { if (any || !cur.empty()) w.push_back(cur); cur.clear(); any = false; };
    for (char c : line) { if (c == '"') { quoted = !quoted; any = true; } else if (!quoted && c == '#') break; else if (!quoted && (c == ' ' || c == '\t' || c == '\r')) end(); else cur += c; }
    end(); return w;
}
static bool number(const std::string& s, f32& v) { char* e = nullptr; v = std::strtof(s.c_str(), &e); return e && *e == 0 && !s.empty() && v == v; }
static std::string join(const Words& w, size_t from, size_t to = ~0ull) { std::string r; for (size_t i = from; i < std::min(to, w.size()); i++) r += (r.empty() ? "" : " ") + w[i]; return r; }

// ---- values for assert, print and "wait until": either a number or a word ----
static int foe_named(const std::string& n) { return n == "bomber" ? 100 + (int)EnemyType::Assault : n == "kamikaze" ? 100 + (int)EnemyType::Drone : n == "maniac" ? 100 + (int)EnemyType::Looter : enum_find<EnemyType, 16>(n); }      // the first three are not types: soldiers with a bomb, drones with one, looters with one
static bool is_kind(const Enemy& e, int t) { return t < 0 || ((int)e.type == t % 100 && (t < 100 || (e.flags & EF_BOMB))); }
static bool value_of(const HarnessHost& h, const std::string& n, f64& num, std::string& word, int who = -1) {
    if (n.size() > 8 && n.starts_with("player") && n[6] >= '0' && n[6] < '0' + SIM_PLAYERS && n[7] == '.') return value_of(h, n.substr(8), num, word, n[6] - '0');                  // player1.money: the same about somebody else, as this PC sees him
    const Sim& s = *h.sim; const int me = who >= 0 ? who : *h.me; const Player& p = s.players[me]; const WaveState& w = s.wave; word.clear(); num = 0;
    int alive = 0, hostile = 0, pick = 0, placed = 0, carts = 0, flying = 0, allies = 0, players = 0; f32 near_d = 999;
    for (const Enemy& e : s.enemies) { alive += e.alive(); hostile += e.hostile(); allies += e.alive() && e.team == TEAM_PLAYERS; if (e.hostile()) near_d = std::min(near_d, dist(e.pos, p.body.pos)); }
    for (const Pickup& x : s.pickups) pick += x.kind != PickupKind::None;
    for (const Placed& x : s.placed) placed += x.active;
    for (const Cart& x : s.carts) carts += x.active;
    for (const Projectile& x : s.projectiles) flying += x.kind != ProjKind::None;
    for (const Player& x : s.players) players += x.active;
    const GfxStats g = gfx_stats(); const f32 speed = std::sqrt(p.body.vel.x * p.body.vel.x + p.body.vel.z * p.body.vel.z);
    const struct { std::string_view name; f64 v; } numbers[] = {
        {"wave", (f64)w.number}, {"timer", w.timer}, {"time", s.time}, {"tick", (f64)s.tick}, {"over", (f64)w.over}, {"alive", (f64)alive}, {"enemies", (f64)hostile}, {"left", (f64)(w.to_spawn + w.alive)}, {"to_spawn", (f64)w.to_spawn}, {"killed", (f64)w.killed}, {"allies", (f64)allies}, {"nearest", near_d},
        {"blackout", (f64)w.blackout}, {"flash_sale", (f64)w.flash_sale}, {"money", (f64)p.money}, {"health", p.health}, {"shield", p.shield}, {"plates", (f64)p.plates}, {"plate_hp", p.plate_hp}, {"stamina", p.stamina}, {"drink", p.drink_t}, {"flashlight", (f64)p.flashlight}, {"ammo", (f64)p.held().mag}, {"reserve", (f64)p.held().reserve},
        {"slot", (f64)(p.cur + 1)}, {"tier", (f64)p.held().tier}, {"attach", (f64)p.held().attach}, {"ads", p.ads}, {"lean", p.lean}, {"still", (f64)s.still()}, {"paused", (f64)s.paused}, {"redeem", p.redeem}, {"two_kills", (f64)s.two_kills}, {"down_pick", (f64)s.down_pick}, {"friend_lean", [&] { for (int i = 0; i < SIM_PLAYERS; i++) if (i != *h.me && s.players[i].active) return (f64)s.players[i].lean; return 0.; }()}, {"frags", (f64)p.frags}, {"claymores", (f64)p.claymores}, {"sentries", (f64)p.sentries}, {"smokes", (f64)p.smokes}, {"clouds", [&] { int n = 0; for (const SmokeCloud& c : s.smokes) n += c.radius > 0; return (f64)n; }()}, {"locked", [&] { int n = 0; for (const Enemy& q : s.enemies) n += dives(q) && q.state == EState::Aim; return (f64)n; }()}, {"diving", [&] { int n = 0; for (const Enemy& q : s.enemies) n += dives(q) && q.state == EState::Leap; return (f64)n; }()}, {"stuck", [&] { int n = 0; for (const Projectile& q : s.projectiles) n += q.kind == ProjKind::Frag && q.stuck; return (f64)n; }()}, {"stuck_on", [&] { int n = 0; for (const Projectile& q : s.projectiles) n += q.kind == ProjKind::Frag && q.stuck && q.stuck_to >= 0; return (f64)n; }()}, {"sentry_rounds", [&] { int n = 0; for (const Enemy& e : s.enemies) if (e.type == EnemyType::Sentry && e.alive() && e.owner == me) n = std::max(n, (int)e.rounds); return (f64)n; }()}, {"drones", [&] { int n = 0; for (const Enemy& e : s.enemies) n += e.type == EnemyType::Drone && e.alive() && e.team == TEAM_PLAYERS && e.owner == me; return (f64)n; }()}, {"dogs", [&] { int n = 0; for (const Enemy& e : s.enemies) n += e.type == EnemyType::RoboDog && e.alive() && e.state != EState::Knocked && e.team == TEAM_PLAYERS && e.owner == me; return (f64)n; }()}, {"turrets", [&] { int n = 0; for (const Enemy& e : s.enemies) n += e.type == EnemyType::Sentry && e.alive() && e.team == TEAM_PLAYERS && e.owner == me; return (f64)n; }()}, {"maniacs", [&] { int n = 0; for (const Enemy& e : s.enemies) n += rushes(e) && e.alive(); return (f64)n; }()}, {"pulls", [&] { int n = 0; for (const Enemy& e : s.enemies) n += rushes(e) && e.state == EState::Throw; return (f64)n; }()}, {"beeping", [&] { int n = 0; for (const Enemy& e : s.enemies) n += wears_bomb(e) && e.state == EState::Dying; return (f64)n; }()}, {"lamp", [&] { for (const Enemy& e : s.enemies) if (bomb_lit(e)) return 1.; return 0.; }()}, {"helper_left", [&] { int n = 0; for (const Enemy& e : s.enemies) if ((e.type == EnemyType::Drone || e.type == EnemyType::RoboDog) && e.alive() && e.team == TEAM_PLAYERS && e.owner == me) n = std::max(n, (int)e.rounds); return (f64)n; }()}, {"medkits", (f64)p.medkits}, {"second_wind", (f64)p.second_wind}, {"kills", (f64)p.kills}, {"revives", (f64)p.revives}, {"headshots", (f64)p.headshots}, {"downs", (f64)p.downs}, {"cart", (f64)p.cart},
        {"x", p.body.pos.x}, {"y", p.body.pos.y}, {"z", p.body.pos.z}, {"yaw", p.yaw / DEG}, {"pitch", p.pitch / DEG}, {"speed", speed}, {"eye", p.eye}, {"grounded", (f64)p.body.grounded}, {"light", zone_light_level(s, p.body.pos)}, {"pickups", (f64)pick}, {"placed", (f64)placed}, {"carts", (f64)carts}, {"projectiles", (f64)flying}, {"players", (f64)players},
        {"me", (f64)*h.me}, {"there", (f64)p.active}, {"connected", (f64)p.connected}, {"reviving", (f64)p.reviving}, {"bleed", p.bleed}, {"earned", (f64)p.earned}, {"doors", (f64)std::count_if(s.doors, s.doors + s.door_count, [](const DoorState& d) { return d.want_open; })},
        {"use", (f64)sim_use_target(s, me)}, {"use_t", p.use_t}, {"gpu_ms", g.gpu_ms}, {"cpu_ms", g.cpu_ms}, {"vram_mb", (f64)g.vram_used / 1048576.0}, {"draws", (f64)g.draws}, {"tris", (f64)g.tris}};
    for (auto& v : numbers) if (v.name == n) { num = v.v; return true; }
    std::string prompt; if (n == "prompt") sim_use_target(s, me, &prompt);
    const struct { std::string_view name; std::string v; } texts[] = {
        {"phase", std::string(enum_name<Phase, 8>(w.phase))}, {"weapon", wdef(p.held().id).name}, {"weapon1", wdef(p.weapons[0].id).name}, {"weapon2", wdef(p.weapons[1].id).name}, {"callin1", std::string(enum_name<CallinId, 8>(p.callins[0]))}, {"callin2", std::string(enum_name<CallinId, 8>(p.callins[1]))},
        {"name", p.name}, {"stance", std::string(enum_name<Stance, 8>(p.stance))}, {"act", std::string(enum_name<Act, 32>(p.act))}, {"zone", s.map ? s.map->area_name(s.map->zone_at(p.body.pos), p.body.pos.y) : "?"}, {"screen", h.screen ? h.screen() : "none"}, {"prompt", prompt}};
    for (auto& v : texts) if (v.name == n) { word = v.v.empty() ? "none" : v.v; return true; }
    if (n.size() == 8 && n.starts_with("circuit") && n[7] >= '0' && n[7] < '0' + CIRCUITS) { word = enum_name<CircuitState, 4>(s.circuits[n[7] - '0'].state); return true; }
    if (n.starts_with("seen.")) { int e = enum_find<Ev>(n.substr(5)); if (e < 0 || !h.event_counts) return false; num = h.event_counts[e]; return true; }       // how often an event happened since load
    if (n.starts_with("count.")) { int t = foe_named(n.substr(6)); if (t < 0) return false; for (const Enemy& e : s.enemies) num += e.alive() && is_kind(e, t); return true; }
    if (who < 0 && h.value && h.value(n, num, word)) { static constexpr std::string_view WORDS[] = {"room", "password", "status", "news", "error", "giving", "update_title", "update_text", "update_line"}; if (word.empty() && std::find(std::begin(WORDS), std::end(WORDS), n) != std::end(WORDS)) word = "none"; return true; }
    return false;
}
// "wait until phase == Clear" would wait in vain. A word that this name never takes is reported at once, with the ones it does take.
template <class E, int Max> static bool never(const std::string& name, const std::string& word, std::string& why) {
    if (enum_find<E, Max>(word) >= 0) return false;
    why = name + " is never '" + word + "', only"; for (int i = 0; i < Max; i++) if (auto n = enum_name<E, Max>((E)i); !n.empty()) why += " " + std::string(n);
    return true;
}
bool harness_check(const HarnessHost& h, const std::string& expr, bool& result, std::string& why) {
    static const char* OPS[] = {"==", "!=", ">=", "<=", ">", "<", "has"}; Words w = split(expr); result = false; int op = -1;
    if (w.size() >= 3) for (int i = 0; i < 7; i++) if (w[1] == OPS[i]) op = i;
    if (op < 0 && w.size() != 1) { why = "write it as: name == value"; return false; }
    f64 a = 0, b = 0; std::string wa, wb; if (!value_of(h, w[0], a, wa)) { why = "unknown name '" + w[0] + "'"; return false; }
    if (op < 0) { result = wa.empty() ? a != 0 : wa != "none"; return true; }
    std::string rest = join(w, 2); f32 v = 0; if (op == 6) { if (wa.empty()) { why = "'has' looks for a piece of text, and " + w[0] + " is a number"; return false; } result = wa.find(rest) != wa.npos; return true; }
    if (number(rest, v)) b = v; else if (!wa.empty() || !value_of(h, rest, b, wb)) wb = rest;
    if (!wa.empty() || !wb.empty()) {
        if (op > 1) { why = "words can only be compared with == and !="; return false; }
        const std::string &word = wb.empty() ? rest : wb, n = w[0].substr(w[0].rfind('.') + 1);
        if ((n == "phase" && never<Phase, 8>(n, word, why)) || (n == "stance" && never<Stance, 8>(n, word, why)) || (n == "act" && never<Act, 32>(n, word, why))) return false;
        const bool eq = same_word(wa, word); result = op == 0 ? eq : !eq; return true;
    }
    f64 eps = 1e-4 * std::max(1.0, std::fabs(b)), d = a - b; const bool r[] = {std::fabs(d) <= eps, std::fabs(d) > eps, d >= -eps, d <= eps, d > 0, d < 0}; result = r[op]; return true;
}
static std::string show(const HarnessHost& h, const std::string& n) { f64 v; std::string w; if (!value_of(h, n, v, w)) return n + "=?"; return w.empty() ? strf("%s=%g", n.c_str(), v) : n + "=" + w; }

// ---- commands ----
struct Runner {
    HarnessHost& h; HarnessResult res; std::string name; int line = 0; std::vector<Words> all; std::vector<int> lines; size_t at = 0; std::vector<std::pair<int, int>> up; int drawn = 0; Hand hand; bool endless = false; std::string film; int film_every = 0, film_tick = 0, film_n = 0, who = -1; bool settled = false;     // who: `player <n>` speaks about somebody else. settled: meet has just drawn this moment, a picture must not move on. up: key code, frames left until released. drawn: pictures in a row so far. film: folder that gets a picture every few frames
    Sim& s() { return *h.sim; } int id() const { return who >= 0 ? who : *h.me; } Player& me() { return h.sim->players[id()]; } bool guest() const { return h.guest && h.guest(); }
    bool fail(const std::string& why) { LOGE("%s:%d: %s", name.c_str(), line, why.c_str()); res.failed++; return false; }
    static f32 num(const Words& w, size_t i, f32 def = 0) { f32 x = def; return i < w.size() && number(w[i], x) ? x : def; }

    // How many frames until a picture is wanted? Drawing the last few for real gives temporal effects their history.
    bool picture_soon(int frames_left) const {
        int f = frames_left; for (size_t i = at + 1; i < all.size() && f < h.warm; i++) {
            const Words& w = all[i]; const std::string& c = w[0]; f32 v = 0; if (c == "shot" || c == "measure") return true;
            if (c == "wait") { if (w.size() < 2 || !number(w[1], v)) return false; f += (int)std::lround(v * 60.f); } else if (c == "press" || c == "click" || c == "key") f += 2; else if (c == "move" && w.size() > 3 && number(w[3], v)) f += (int)std::lround(v * 60.f);
        }
        return false;
    }
    void frames(int n, bool draw_all = false) {
        settled = false;
        for (; n > 0;) {
            if (endless && res.frames % 120 == 0) for (auto& g : me().weapons) if (g.id != WeaponId::None) g.reserve = (u16)weapon_reserve_max(g);
            if (hand.kind && h.map) { hand_play(hand, *h.input, *h.settings, *h.controls, s(), *h.me, h.screen() == "none", TICK); for (const Request& r : std::exchange(hand.bot.wants, {})) h.request(*h.me, r); if (const int w = s().wave.number; w != hand.wave) { if (hand.wave) LOGI("wave %d, %s", hand.wave, hand.report().c_str()); hand.wave = w; } }
            if (h.input->pad.found) h.input->pad_codes(TICK); const int took = h.frame(draw_all || film_every || picture_soon(n)); n -= took; res.frames += took; if (film_every && film_tick++ % film_every == 0) { if (h.save(film + strf("/f%05d.png", film_n))) film_n++; else { film_every = 0; fail("could not write into " + film); } } h.input->begin(); for (auto& u : up) if (--u.second <= 0) let_go(u.first);
            std::erase_if(up, [](auto& u) { return u.second <= 0; });
        }
    }
    void let_go(int code) { if (code == CODE_PAD_LT) h.input->pad.lt = 0; else if (code == CODE_PAD_RT) h.input->pad.rt = 0; else h.input->key(code, false); }
    int key_code(const std::string& w) {                    // an action ("reload"), a mouse button ("mouse1") or a key name ("Escape"). Always on the keyboard or the mouse, for the controller there is `pad`
        for (const char* old : {"crouch2", "reload2", "frag2"}) if (w == old) return key2_for(*h.settings, w.substr(0, w.size() - 1));       // their names while they were actions of their own
        const std::string a = w == "ads" ? "aim" : w; if (int c = key1_for(*h.settings, a)) return c; if (int c = key2_for(*h.settings, a)) return c;
        if (w.starts_with("mouse")) return CODE_MOUSE + std::atoi(w.c_str() + 5);
        return (int)SDL_GetScancodeFromName(w.c_str());
    }
    const Marker* marker(const std::string& w) const {      // by name ("hero"), by kind ("gun_laptop"), or kind:number ("atm:0"; for breakers the number is the circuit)
        if (!h.map) return nullptr;
        for (auto& m : h.map->markers) if (m.name == w) return &m;
        std::string kind = w; int n = 0; if (size_t c = w.find(':'); c != w.npos) { kind = w.substr(0, c); n = std::atoi(w.c_str() + c + 1); }
        for (auto& m : h.map->markers) if (m.kind == kind && (kind == "breaker" && w != kind ? (int)std::lround(m.a) == n : n-- == 0)) return &m;
        return nullptr;
    }
    void face(f32 yaw, f32 pitch) { Player& p = me(); p.yaw = yaw; p.pitch = pitch; p.recoil_p = p.recoil_y = 0; if (who >= 0) return; h.controls->yaw = h.bot->yaw = yaw; h.controls->pitch = h.bot->pitch = pitch; }
    void paths() { if (!s().nav && h.map && s().map) { s().nav = std::make_shared<NavGrid>(); s().nav->build(*h.map); } }        // a guest's machine does not need them for playing, only a script does
    void place(vec3 feet, f32 yaw, f32 pitch) { Player& p = me(); p.body.pos = feet; p.body.vel = {}; p.body.grounded = false; p.body.smooth_y = 0; p.spawn_seq++; face(yaw, pitch); }
    void turn(vec3 to) { vec3 d = to - me().eye_pos(); face(yaw_from_dir(d), pitch_from_dir(d)); }
    const Enemy* nearest_enemy(int type) { const Enemy* r = nullptr; f32 b = 1e9f; for (auto& e : s().enemies) if (type < 0 ? e.hostile() : e.active() && is_kind(e, type)) if (f32 d = dist(e.pos, me().body.pos) + (e.hostile() ? 0.f : 500.f); d < b) { b = d; r = &e; } return r; }      // asked by type: also friends and the dead, but the living enemies first
    static int weapon_named(const std::string& w) { for (int i = 1; i < (int)WeaponId::COUNT; i++) { const WeaponDef& d = WEAPONS[i]; if (same_word(w, d.name) || same_word(w, d.sound) || same_word("wpn" + w, d.mesh)) return i; } return 0; }
    static u16 attachment_named(const std::string& w) { for (auto& t : ATTACHMENTS) if (same_word(w, t.name) || same_word("att" + w, t.mesh) || (w == "extmag" && t.bit == ATT_EXTMAG) || (w == "scope" && t.bit == ATT_SCOPE)) return t.bit; return 0; }

    bool c_load(const Words& w) { hand.kind = Hand::Off; u64 seed = w.size() > 2 ? (u64)num(w, 2, 1) : 1; if (h.load(w.size() > 1 ? w[1] : "store", seed)) return true; res.aborted = true; return fail("could not load the map"); }
    bool c_start(const Words&) { h.start(); frames(1); return true; }
    bool c_set(const Words& w) { std::string why; if (w.size() < 3) return fail("set <key> <value>"); return h.set(w[1], join(w, 2), why) ? true : fail(why); }
    bool c_menu(const Words& w) { if (w.size() < 2 || !h.menu(w[1])) return fail("menu title | main | join | lobby | settings | loading | pause | gameover | victory | weeklyad | none"); frames(1); return true; }
    bool c_warm(const Words& w) { h.warm = std::max(1, (int)num(w, 1, 24)); return true; }
    bool c_give(const Words& w) {                           // give <weapon> [attachments...] [tier n] | give <item> [count]
        if (w.size() < 2) return fail("give what?");
        Player& p = me(); f32 v = 1; bool counted = w.size() > 2 && number(w[2], v); int n = (int)v; const std::string& a = w[1];
        if (int id = weapon_named(a)) {
            int slot = p.weapons[0].id == WeaponId::None ? 0 : p.weapons[1].id == WeaponId::None ? 1 : p.cur; WeaponSlot g; g.id = (WeaponId)id;
            for (size_t i = 2; i < w.size(); i++) { if (w[i] == "tier" && i + 1 < w.size()) { g.tier = (u8)clampf((f32)std::atoi(w[++i].c_str()), 0, 3); continue; } u16 bit = attachment_named(w[i]); if (!bit) return fail("unknown attachment '" + w[i] + "'"); g.attach |= bit; }
            g.mag = (u16)weapon_mag_size(g); g.reserve = (u16)weapon_reserve_max(g); p.weapons[slot] = g; p.cur = (u8)slot; p.act = Act::None; p.chambered = true; p.loadout_seq++; frames(1); return true;
        }
        if (u16 bit = attachment_named(a)) { WeaponSlot& g = p.weapons[p.cur]; if (bit & ATT_SIGHTS) g.attach &= (u16)~ATT_SIGHTS; g.attach |= bit; g.mag = (u16)weapon_mag_size(g); p.loadout_seq++; return true; }
        if (int c = enum_find<CallinId, 8>(a); c > 0) { p.callins[p.callins[0] == CallinId::None ? 0 : 1] = (CallinId)c; return true; }
        if (a == "ammo") { for (auto& g : p.weapons) if (g.id != WeaponId::None) { g.mag = (u16)weapon_mag_size(g); g.reserve = (u16)weapon_reserve_max(g); } p.loadout_seq++; }
        else if (a == "frag" || a == "frags") p.frags = (u8)(counted ? n : s().caps.of(Cap::Frags)); else if (a == "claymore" || a == "claymores") p.claymores = (u8)(counted ? n : s().caps.of(Cap::Claymores)); else if (a == "plate" || a == "plates") { p.plates = (u8)(counted ? n : MAX_PLATES); p.plate_hp = (f32)p.plates * PLATE_HP; }
        else if (a == "smoke" || a == "smokes") p.smokes = (u8)(counted ? n : s().caps.of(Cap::Smokes)); else if (a == "sentry" || a == "sentries") p.sentries = (u8)(counted ? n : s().caps.of(Cap::Turrets)); else if (a == "medkit") p.medkits = (u8)n; else if (a == "drink") p.drink_t = DRINK_S; else if (same_word(a, "secondwind")) p.second_wind = true; else if (a == "health") p.health = counted ? v : PLAYER_HP; else if (a == "shield") p.shield = counted ? clampf(v, 0.f, SHIELD_HP) : SHIELD_HP; else return fail("nothing is called '" + a + "'");
        return true;
    }
    bool c_spawn(const Words& w) {                          // spawn <type> [count] [ahead <m> | at <x> <y> <z> | <marker>] [rope] [ally] [bomb] [with <weapon>]; the types bomber (a soldier with a bomb) and kamikaze (a drone with one), too
        const bool wears = w.size() > 1 && w[1] == "bomber", dive = w.size() > 1 && w[1] == "kamikaze", rush = w.size() > 1 && w[1] == "maniac"; bool bomb = wears || dive || rush; int t = wears ? (int)EnemyType::Assault : dive ? (int)EnemyType::Drone : rush ? (int)EnemyType::Looter : w.size() > 1 ? enum_find<EnemyType, 16>(w[1]) : -1; if (t < 0 || t >= (int)EnemyType::COUNT) return fail("unknown enemy '" + (w.size() > 1 ? w[1] : "") + "'");
        int n = 1; f32 v = 0, ahead = 9; vec3 at; bool fixed = false, rope = false, ally = false; int gun = 0; size_t i = 2; if (i < w.size() && number(w[i], v)) { n = (int)v; i++; }
        for (; i < w.size(); i++) {
            if (w[i] == "ahead" && i + 1 < w.size() && number(w[i + 1], v)) { ahead = v; i++; } else if (w[i] == "rope") rope = true; else if (w[i] == "ally") ally = true; else if (w[i] == "bomb") bomb = true;
            else if (w[i] == "with" && i + 1 < w.size()) { gun = weapon_named(w[++i]); if (!gun) return fail("unknown weapon '" + w[i] + "'"); }
            else if (w[i] == "at" && i + 3 < w.size() && number(w[i + 1], at.x) && number(w[i + 2], at.y) && number(w[i + 3], at.z)) { fixed = true; i += 3; }
            else if (const Marker* m = marker(w[i])) { at = m->pos; if (rope || m->kind == "rope_spawn") at.y += m->a; fixed = true; } else return fail("unknown place '" + w[i] + "'");
        }
        Player& p = me(); f32 yaw = h.controls->yaw; int made = 0;
        for (int k = 0; k < n; k++) {
            f32 side = (k % 2 ? 1.f : -1.f) * (f32)((k + 1) / 2) * 1.4f; vec3 pos = fixed ? at + vec3{side, 0, 0} : p.body.pos + dir_from_yaw_pitch(yaw, 0) * (ahead + (f32)(k / 8) * 1.6f) + vec3{std::cos(yaw), 0, -std::sin(yaw)} * side;
            if (s().nav && !rope) pos = s().nav->nearest(pos, edef((EnemyType)t).radius);
            vec3 to = p.body.pos - pos; f32 facing = yaw_from_dir({to.x, 0, to.z}); if (Enemy* e = ally ? ai_spawn_ally(s(), (EnemyType)t, pos, *h.me, (WeaponId)gun) : ai_spawn(s(), (EnemyType)t, pos, facing, std::max(1, s().wave.number), rope)) { made++; if (gun && !ally) e->gun = (WeaponId)gun; if (bomb) { e->flags |= EF_BOMB; if (rushes(*e)) make_maniac(s(), *e); } }
        }
        return made == n ? true : fail(strf("only %d of %d could be placed", made, n));
    }
    bool c_friend(const Words& w) {                         // friend [ahead <m>] [down] [light] [crouch]: a second player who stands there and does nothing, or lies there and needs help. light: his flashlight is on
        f32 d = 2, v = 0; bool down = false, light = false, crouch = false; f32 lean = 0; for (size_t i = 1; i < w.size(); i++) if (w[i] == "ahead" && i + 1 < w.size() && number(w[i + 1], v)) { d = v; i++; } else if (w[i] == "down") down = true; else if (w[i] == "light") light = true; else if (w[i] == "crouch") crouch = true; else if (w[i] == "lean" && i + 1 < w.size() && (w[i + 1] == "left" || w[i + 1] == "right")) lean = w[++i] == "left" ? -1.f : 1.f; else return fail("friend [ahead <m>] [down] [light] [crouch] [lean left|right]");
        int i = -1; for (int k = 0; k < SIM_PLAYERS; k++) if (k != *h.me && s().players[k].active) i = k; if (i < 0) i = sim_add_player(s(), "Friend"); if (i < 0) return fail("no room for a friend");
        Player& p = s().players[i]; vec3 at = me().body.pos + dir_from_yaw_pitch(h.controls->yaw, 0) * d; if (s().nav) { at = s().nav->nearest(at, .36f); at.y = s().nav->floor_y(at); } p.body.pos = at; p.body.vel = {}; p.yaw = wrap_pi(h.controls->yaw + PI); p.pitch = 0; p.flashlight = light; p.lean = lean; p.ads = lean != 0 ? 1.f : 0.f; if (p.can_fight()) p.stance = crouch ? Stance::Crouch : Stance::Stand;
        if (down && p.can_fight()) { p.spawn_protect = 0; sim_hurt_player(s(), i, 1e5f, at + vec3{0, 1, 1}, -1); } frames(1); return true;
    }
    bool c_explode(const Words& w) {                        // explode <kind> [ahead <m> | at <x> <y> <z> | <marker>] [toward <yaw>]: a claymore blows that way, without it where you look
        int k = w.size() > 1 ? enum_find<Boom, 16>(w[1]) : -1; if (k < 0) return fail("explode needs frag, claymore, mortar, airstrike, dart, drone, rocket, small_rocket, tank_shell, sentry, wreck or bomber");
        f32 d = 6; vec3 at = me().eye_pos() + me().look() * d; if (w.size() > 3 && w[2] == "ahead" && number(w[3], d)) at = me().eye_pos() + me().look() * d;
        else if (w.size() > 5 && w[2] == "at") { if (!number(w[3], at.x) || !number(w[4], at.y) || !number(w[5], at.z)) return fail("explode at needs three numbers"); }
        else if (w.size() > 2) { const Marker* m = marker(w[2]); if (!m) return fail("unknown place '" + w[2] + "'"); at = m->pos + vec3{0, .3f, 0}; }
        vec3 way; if (k == (int)Boom::Claymore) { const size_t n = w.size(); f32 yaw = me().yaw / DEG; if (n > 3 && w[n - 2] == "toward" && !number(w[n - 1], yaw)) return fail("toward needs an angle"); way = dir_from_yaw_pitch(yaw * DEG, 0); }
        const BlastDef& b = BLASTS[k]; sim_explode(s(), at, b.radius, b.damage, h.me ? *h.me : 0, (u8)k, way); return true;
    }
    bool c_wave(const Words& w) {                           // wave <n> [prep]
        f32 v = 0; if (w.size() < 2 || !number(w[1], v) || v < 1) return fail("wave needs a number from 1");
        if (!s().priv) return fail("no match is running: leave the main menu with load first");
        if (s().wave.phase == Phase::Lobby) h.start();
        for (Enemy& e : s().enemies) e = Enemy{};
        WaveState& x = s().wave; x.phase = Phase::Prep; x.number = (int)v; x.elapsed = 0; x.over = false; x.alive = x.to_spawn = x.killed = x.total = 0; x.blackout = false; x.timer = w.size() > 2 && w[2] == "prep" ? PREP_S : .02f; frames(3); return true;
    }
    bool c_buy(const Words& w) {                            // buy <item>  at the terminal you stand at
        if (w.size() < 2) return fail("buy what?");
        std::string want = join(w, 1); int near_i = -1; f32 best = 1e9f; ShopKind k{}, kind{}; for (size_t i = 0; i < s().interacts.size(); i++) if (interact_shop(s().interacts[i], k)) if (f32 d = dist(s().interacts[i].pos, me().body.pos); d < best) { best = d; near_i = (int)i; kind = k; }
        if (near_i < 0) return fail("this map has no terminals");
        for (auto& it : shop_items(kind, me().weapons, me().cur, s().wave.number, s().wave.flash_sale)) {        // costs money, so it goes the normal way: a guest asks the host
            bool hit = same_word(want, it.name) || same_word("icon" + want, it.icon) || (it.kind == ItemKind::Weapon && weapon_named(want) == (int)it.arg); if (!hit) continue;
            Request r; r.kind = Request::Buy; r.shop = (u8)kind; r.item_kind = (u8)it.kind; r.arg = it.arg; r.target = (i16)near_i; bool ok = h.request(id(), r); frames(1); if (!ok) LOGI("%s:%d: '%s' was refused (%.1f m from the terminal, $%d in hand, costs $%d)", name.c_str(), line, it.name, best, me().money, it.price);
            return true;
        }
        return fail("the nearest terminal does not sell '" + want + "'");
    }
    bool c_door(const Words& w) {                           // door <marker or number> open | open in | shut | ring
        auto all = h.map->find("door"); int n = -1; for (size_t i = 0; i < all.size(); i++) if (w.size() > 1 && all[i]->name == w[1]) n = (int)i; f32 x; if (n < 0 && w.size() > 1 && number(w[1], x)) n = (int)x;
        if (w.size() < 3 || n < 0 || n >= (int)std::min<size_t>(all.size(), MAX_DOORS)) return fail("door <name or number> open, shut or ring");
        while (s().door_count <= n) { const Marker& m = *all[(size_t)s().door_count]; DoorState d; d.pos = m.pos; d.yaw = m.yaw; d.width = m.a; d.height = m.b; d.kind = (u8)std::lround(m.c); s().doors[s().door_count++] = d; }
        DoorState& d = s().doors[n]; if (w[2] == "ring") d.ring = 6; else if (w[2] == "open" || w[2] == "shut") { d.want_open = w[2] == "open"; d.open = d.want_open ? 1.f : 0.f; if (d.want_open) d.inward = w.size() > 3 && w[3] == "in"; } else return fail("open, shut or ring"); return true;
    }
    // Walks out through every door and back in, straight ahead like a player who holds W. A low roll-up door is crouched under. Finds doors that do not open and openings with something in the way.
    bool walk_line(vec3 to, bool low) {
        f32 best = 1e9f; int stuck = 0; if (low) h.input->key(key_code("crouch"), true);
        for (int n = 0; n < 720 && stuck < 100; n++) { vec3 d = to - me().body.pos; f32 l = dist_xz(to, me().body.pos); if (l < .35f) break; if (l < best - .02f) { best = l; stuck = 0; } else stuck++; h.controls->yaw = yaw_from_dir(d); h.controls->pitch = 0; *h.stick = {0, 1}; frames(1); }
        *h.stick = {}; if (low) h.input->key(key_code("crouch"), false); frames(20); return dist_xz(to, me().body.pos) < .6f;
    }
    bool c_doors(const Words& w) {
        auto all = h.map->find("door"); int good = 0; f32 far = num(w, 1, 2.6f); bool ok = true; const bool held = std::exchange(h.settings->hold_crouch, true);
        for (const Marker* m : all) {
            vec3 d = dir_from_yaw_pitch(m->yaw, 0), in = m->pos - d * far, out = m->pos + d * far; bool low = m->b > .3f && m->b < 1.85f; place(in, m->yaw, 0); frames(2); bool a = walk_line(out, low); vec3 p1 = me().body.pos; bool b = walk_line(in, low); vec3 p2 = me().body.pos;
            if (a && b) good++; else ok = fail(strf("door %s: stuck %s at %.1f %.1f %.1f", m->name.c_str(), a ? "on the way back in" : "on the way out", (a ? p2 : p1).x, (a ? p2 : p1).y, (a ? p2 : p1).z));
        }
        LOGI("%s:%d: %d of %zu doors walked through, out and back in", name.c_str(), line, good, all.size()); h.settings->hold_crouch = held; return ok;
    }
    bool c_blackout(const Words& w) {                       // blackout [on | off] | blackout cut <seconds> | blackout <circuit> [on | off | failing]
        int only = -1; f32 cut = 0; CircuitState to = CircuitState::Off; for (size_t i = 1; i < w.size(); i++) { f32 v = 0; if (w[i] == "cut" && i + 1 < w.size() && number(w[i + 1], v)) { cut = v; i++; } else if (number(w[i], v)) only = (int)v; else if (w[i] == "off") to = CircuitState::On; else if (w[i] == "failing") to = CircuitState::Failing; else if (w[i] != "on") return fail("blackout [on|off] or blackout <circuit 0-3> [on|off|failing]"); }
        if (only >= CIRCUITS) return fail("circuits are numbered 0 to 3");
        if (only < 0) { s().wave.blackout = to == CircuitState::Off; s().wave.blackout_t = -cut; if (s().wave.blackout) s().emit({Ev::Blackout}); }
        for (int c = 0; c < CIRCUITS; c++) if ((only < 0 || only == c) && s().circuits[c].state != to) { Circuit q; q.state = to; s().circuits[c] = q; s().emit({to == CircuitState::Off ? Ev::CircuitOff : to == CircuitState::On ? Ev::CircuitOn : Ev::CircuitFailing, (i16)c}); }
        return true;
    }
    // A free spot at that distance from which the target can be seen, in front of it when possible.
    bool frame_target(vec3 at, f32 facing, f32 far, f32 up) {
        vec3 best; f32 top = -1e9f; for (int i = 0; i < 32; i++) {
            f32 a = facing + .35f + (f32)i * TAU / 32.f; vec3 e = at + dir_from_yaw_pitch(a, 0) * far; e.y = (s().nav ? s().nav->floor_y({e.x, .5f, e.z}) : 0.f) + up; RayHit r = s().world.ray(e, at - e, .97f); f32 score = (r.hit ? -10.f + 5.f * r.t : 0.f) + .8f * std::cos(a - facing);
            for (int k = 0; k < 8; k++) { f32 b = (f32)k * TAU / 8.f; RayHit q = s().world.ray(e, {std::cos(b), 0, std::sin(b)}, .7f); if (q.hit) score -= .5f; } if (s().nav && dist_xz(s().nav->nearest(e, .36f), e) > .6f) score -= 6.f; if (score > top) { top = score; best = e; }
        }
        vec3 d = at - best; h.camera(&best, yaw_from_dir(d) / DEG, std::atan2(d.y, std::sqrt(d.x * d.x + d.z * d.z)) / DEG, 0); return true;
    }
    bool c_cam(const Words& w) {                            // cam off | cam <marker> | cam <enemy type> [distance] [height] | cam x y z yaw pitch [fov]
        if (int t = w.size() >= 2 && w.size() <= 4 ? foe_named(w[1]) : -1; t >= 0 || (w.size() >= 2 && w[1] == "enemy")) { const Enemy* e = nearest_enemy(t); if (!e) return fail("no enemy to look at"); return frame_target(e->pos + vec3{0, e->rope_y + edef(e->type).height * .62f, 0}, e->yaw, num(w, 2, 4), num(w, 3, 1.6f)); }
        if (w.size() == 2 && w[1] == "off") { h.camera(nullptr, 0, 0, 0); return true; }
        if (w.size() == 2) { for (auto& m : h.map->markers) if (m.kind == "camera" && m.name == w[1]) { h.camera(&m.pos, m.yaw / DEG, m.a / DEG, m.b / DEG); return true; } return fail("no camera marker or enemy '" + w[1] + "'"); }
        f32 v[6] = {}; if (w.size() < 6 || w.size() > 7) return fail("cam x y z yaw pitch [fov]");
        for (size_t i = 1; i < w.size(); i++) if (!number(w[i], v[i - 1])) return fail("'" + w[i] + "' is not a number");
        vec3 p{v[0], v[1], v[2]}; h.camera(&p, v[3], v[4], v[5]); return true;
    }
    bool c_shot(const Words& w) {
        if (w.size() < 2) return fail("shot needs a file name");
        if (w.size() > 2 && w[2] == "together") {           // shot <file> together [<seconds until then> [<word>]]: every copy takes it at the same moment of the match. "aisle_Sam" and "aisle_Alex" belong together; tools/two.sh says the word, because a player can change his name
            std::string word = std::filesystem::path(w[1]).stem().string(); const std::string mine = std::string("_") + me().name; if (word.size() > mine.size() && word.ends_with(mine)) word.resize(word.size() - mine.size()); if (w.size() > 4) word = w[4];
            if (!c_meet({"meet", word, w.size() > 3 ? w[3] : "1"})) return false;
        }
        std::string f = w[1]; if (f.find('/') == f.npos) f = h.out_dir + "/" + f;
        if (!f.ends_with(".png")) f += ".png";
        if (drawn < h.warm && !settled) { bool was = *h.freeze; *h.freeze = true; for (int n = h.warm - drawn; n > 0; n--) h.frame(true); *h.freeze = was; }           // no history yet: hold the world still and let the picture settle
        if (!h.save(f)) return fail("could not write " + f);
        LOGI("%s:%d: picture %s", name.c_str(), line, f.c_str()); res.pictures++;
        if (w.size() > 2 && w[2] == "together") frames(30);         // writing the file took this copy out of step with the others: half a second, and all are together again
        return true;
    }
    bool c_wait(const Words& w) {                           // wait 2.5 | wait frames 3 | wait until alive == 0 [60]
        f32 v = 0; if (w.size() >= 2 && number(w[1], v)) { frames((int)std::lround(v * 60.f)); return true; }
        if (w.size() == 3 && w[1] == "frames" && number(w[2], v)) { frames((int)v); return true; }
        if (w.size() < 3 || w[1] != "until") return fail("wait <seconds>, wait frames <n> or wait until <name> <op> <value> [limit in seconds]");
        size_t end = w.size(); f32 limit = 60; if ((w.size() == 6 || w.size() == 4) && number(w.back(), v)) { limit = v; end--; }
        std::string e = join(w, 2, end), why; bool ok = false; f64 t0 = s().time; int n = (int)(limit * 60.f); if (!harness_check(h, e, ok, why)) return fail(why);
        while (!ok && n-- > 0) { frames(1); harness_check(h, e, ok, why); }
        res.checks++; if (!ok) return fail(strf("still waiting for '%s' after %.0f s (%s)", e.c_str(), limit, show(h, w[2]).c_str()));
        LOGI("%s:%d: %s after %.1f s", name.c_str(), line, e.c_str(), s().time - t0); return true;
    }
    bool c_measure(const Words& w) {                        // measure <seconds>: draws every frame and prints the cost per pass
        f32 v = 0; if (w.size() < 2 || !number(w[1], v)) return fail("measure <seconds>");
        BenchResult b; f64 t0 = time_now(); for (int n = (int)(v * 60.f); n > 0; n--) { f64 a = time_now(); frames(1, true); b.add(gfx_stats(), (f32)((time_now() - a) * 1e3), 0, 0); }
        b.seconds = time_now() - t0; std::printf("%s", b.report().c_str()); return true;
    }
    bool c_money(const Words& w) { f32 v = 0; if (w.size() < 2 || !number(w[1], v)) return fail("money <amount>"); me().money = (int)v; return true; }
    bool c_teleport(const Words& w) {                       // teleport x y z [yaw pitch] | teleport <marker> [distance]: stands in front of it and looks at it
        vec3 p; if (w.size() >= 4 && number(w[1], p.x) && number(w[2], p.y) && number(w[3], p.z)) { place(p, w.size() > 4 ? num(w, 4) * DEG : h.controls->yaw, num(w, 5) * DEG); frames(1); return true; }
        const Marker* m = w.size() > 1 ? marker(w[1]) : nullptr; if (!m) return fail("no marker called '" + (w.size() > 1 ? w[1] : "") + "'");
        bool spot = false; for (const char* k : {"camera", "player_spawn", "enemy_spawn", "dog_spawn", "cover", "zone", "patrol", "sniper_nest", "rope_spawn", "leak", "door", "actor"}) spot |= m->kind == k;
        paths(); vec3 q = m->pos; q.y = 0; if (!spot) q += dir_from_yaw_pitch(m->yaw, 0) * num(w, 2, 1.15f);
        if (s().nav) { q = s().nav->nearest(q, .36f); q.y = s().nav->floor_y(q); }
        place(q, m->yaw, m->kind == "camera" ? m->a : 0); if (!spot) turn(m->pos + vec3{0, m->pos.y > .4f ? .1f : 1.1f, 0});
        frames(1); return true;
    }
    bool c_look(const Words& w) {                           // look yaw pitch | look at x y z | look enemy | look level | look <marker>
        vec3 p; if (w.size() == 5 && w[1] == "at" && number(w[2], p.x) && number(w[3], p.y) && number(w[4], p.z)) { turn(p); return true; }
        if (w.size() == 3 && w[1] == "enemy" && !number(w[2], p.x)) {                       // where the rules have that part of him right now
            const int part = enum_find<HitPart, 8>("hit_" + w[2]); const Enemy* e = nearest_enemy(-1); HitShape q[8]; if (e) for (int i = 0, k = std::min(8, enemy_hit_shapes(*e, q)); i < k; i++) if ((int)q[i].part == part) { turn((q[i].a + q[i].b) * .5f); return true; }
            return fail("look enemy head, body, leg, limb: nobody there, or he has no such part");
        }
        if (int t = w.size() == 2 ? foe_named(w[1]) : -1; t >= 0 || (w.size() == 2 && w[1] == "enemy")) { const Enemy* e = nearest_enemy(t); if (!e) return fail("no enemy to look at"); turn(e->pos + vec3{0, e->rope_y + edef(e->type).height * .7f, 0}); return true; }
        if (w.size() == 2 && w[1] == "level") { face(h.controls->yaw, 0); return true; }
        f32 v = 0; if (w.size() == 3 && number(w[1], v)) { face(v * DEG, num(w, 2) * DEG); return true; }
        const Marker* m = w.size() == 2 ? marker(w[1]) : nullptr; if (!m) return fail("look yaw pitch, look at x y z, look enemy or look <marker>");
        turn(m->pos + vec3{0, m->pos.y > .4f ? 0.f : 1.1f, 0}); return true;
    }
    // For films: the head turns and the feet walk like those of a calm player.
    bool pan_to(f32 yaw, f32 pitch, f32 seconds) {
        f32 y0 = h.controls->yaw, p0 = h.controls->pitch, d = std::remainder(yaw - y0, TAU); int n = std::max(1, (int)std::lround(seconds * 60.f));
        for (int i = 1; i <= n; i++) { f32 k = smooth01((f32)i / (f32)n); h.controls->yaw = y0 + d * k; h.controls->pitch = lerpf(p0, pitch, k); frames(1); } return true;
    }
    bool c_pan(const Words& w) {                            // pan <yaw> <pitch> [seconds] | pan <marker> [seconds] | pan enemy [seconds]
        f32 a = 0, b = 0; if (w.size() >= 3 && number(w[1], a) && number(w[2], b)) return pan_to(a * DEG, b * DEG, num(w, 3, 1));
        vec3 to; if (w.size() > 1 && w[1] == "enemy") { const Enemy* e = nearest_enemy(-1); if (!e) return fail("no enemy to look at"); to = e->pos + vec3{0, e->rope_y + edef(e->type).height * .7f, 0}; }
        else { const Marker* m = w.size() > 1 ? marker(w[1]) : nullptr; if (!m) return fail("pan <yaw> <pitch> [seconds], pan <marker> [seconds] or pan enemy [seconds]"); to = m->pos + vec3{0, m->pos.y > .4f ? 0.f : 1.1f, 0}; }
        vec3 d = to - me().eye_pos(); return pan_to(yaw_from_dir(d), pitch_from_dir(d), num(w, 2, 1));
    }
    bool c_walk(const Words& w) {                           // walk <marker> [sprint] | walk <x> <z> [sprint]: the shortest way there, around everything
        vec3 to; const Marker* m = nullptr; bool run = w.size() > 2 && w.back() == "sprint"; paths(); if (!s().nav) return fail("this map has no paths");
        if (!(w.size() >= 3 && number(w[1], to.x) && number(w[2], to.z))) { m = w.size() > 1 ? marker(w[1]) : nullptr; if (!m) return fail("walk <marker> or walk <x> <z>"); to = m->pos + dir_from_yaw_pitch(m->yaw, 0) * 1.15f; to.y = 0; }
        std::vector<vec3> way; if (!s().nav->path(me().body.pos, s().nav->nearest(to, .42f), .42f, way) || way.empty()) return fail("there is no way to '" + join(w, 1) + "'");
        size_t k = 0; f32 spin = 0, best = 1e9f; int stuck = 0; if (run) h.input->key(key_code("sprint"), true);
        for (int n = 0; n < 60 * 90 && stuck < 120; n++) {
            vec3 at = me().body.pos; while (k + 1 < way.size() && dist_xz(way[k], at) < .5f) { k++; best = 1e9f; stuck = 0; } f32 l = dist_xz(way[k], at); if (k + 1 == way.size() && l < .25f) break; if (l < best - .02f) { best = l; stuck = 0; } else stuck++;
            size_t f = k; f32 ahead = l; while (f + 1 < way.size() && ahead < 2.2f) { ahead += dist_xz(way[f], way[f + 1]); f++; }                                  // the eyes are already at the next corner
            f32 d = std::remainder(yaw_from_dir(way[f] - at) - h.controls->yaw, TAU), side = std::remainder(yaw_from_dir(way[k] - at) - h.controls->yaw, TAU); spin = lerpf(spin, clampf(d * 2.6f, -2.2f, 2.2f), .10f); h.controls->yaw += spin / 60.f; h.controls->pitch = lerpf(h.controls->pitch, -3.f * DEG, .03f);
            *h.stick = {-std::sin(side), std::cos(side)}; frames(1);
        }
        *h.stick = {}; if (run) h.input->key(key_code("sprint"), false); if (dist_xz(way.back(), me().body.pos) > .8f) return fail(strf("got stuck %.1f m before '%s'", dist_xz(way.back(), me().body.pos), join(w, 1).c_str()));
        if (m) { vec3 d = m->pos + vec3{0, m->pos.y > .4f ? 0.f : 1.1f, 0} - me().eye_pos(); return pan_to(yaw_from_dir(d), pitch_from_dir(d), .8f); } return true;
    }
    bool c_film(const Words& w) {                           // film <folder> [pictures per second] | film off: a picture of everything that happens from now on, f00000.png, f00001.png, ...
        if (w.size() < 2) return fail("film <folder> [pictures per second] or film off");
        if (w[1] == "off") { LOGI("%s:%d: film %s, %d pictures", name.c_str(), line, film.c_str(), film_n); film_every = 0; return true; }
        film = w[1].find('/') == w[1].npos ? h.out_dir + "/" + w[1] : w[1]; film_every = std::max(1, (int)std::lround(60.f / clampf(num(w, 2, 20), 1, 60))); film_tick = film_n = 0;
        bool was = *h.freeze; *h.freeze = true; for (int n = std::max(0, h.warm - drawn); n > 0; n--) h.frame(true); *h.freeze = was; return true;
    }
    bool c_move(const Words& w) { *h.stick = {clampf(num(w, 1), -1, 1), clampf(num(w, 2), -1, 1)}; if (w.size() > 3) { frames((int)std::lround(num(w, 3) * 60.f)); *h.stick = {}; } return true; }
    bool keys(const Words& w, bool keep) { int code = w.size() > 1 ? key_code(join(w, 1)) : 0; if (!code) return fail("no key or action called '" + join(w, 1) + "'"); h.input->pad.last = false; h.input->key(code, true); if (!keep) { up.push_back({code, 1}); frames(2); } return true; }
    bool c_press(const Words& w) { return keys(w, false); } bool c_hold(const Words& w) { return keys(w, true); }
    bool c_release(const Words& w) {
        if (w.size() == 2 && w[1] == "all") { h.input->release_all(); h.input->release_pad(); *h.stick = {}; frames(1); return true; }
        int code = w.size() > 1 ? key_code(join(w, 1)) : 0; if (!code) return fail("no key or action called '" + join(w, 1) + "'");
        h.input->key(code, false); return true;
    }
    bool c_text(const Words& w) { h.input->text += join(w, 1); frames(1); return true; }
    // pad on | off | found | lost | back | xbox | playstation | switch: a made-up controller, for everybody's tests. It goes the same way as a real one from the moment its sticks and buttons are read (InputFrame::pad).
    // pad press <button> [seconds] | hold <button> | release <button | all> | left <x> <y> | right <x> <y>
    bool c_pad(const Words& w) {
        static constexpr std::pair<std::string_view, int> NAMES[] = {{"a", 0}, {"b", 1}, {"x", 2}, {"y", 3}, {"view", 4}, {"back", 4}, {"guide", 5}, {"menu", 6}, {"start", 6}, {"l3", 7}, {"r3", 8}, {"lb", 9}, {"rb", 10}, {"up", 11}, {"down", 12}, {"left", 13}, {"right", 14}, {"misc", 15}, {"paddle1", 16}, {"paddle2", 17}, {"paddle3", 18}, {"paddle4", 19}, {"touchpad", 20}, {"lt", CODE_PAD_LT - CODE_PAD}, {"rt", CODE_PAD_RT - CODE_PAD}};
        InputFrame& in = *h.input; PadState& p = in.pad; const std::string a = w.size() > 1 ? w[1] : ""; auto is = [&](const char* x) { return a == x; };
        if (is("on") || is("found") || is("back") || is("xbox") || is("playstation") || is("switch")) {
            p.found = true; if (p.name.empty()) p.name = "Test Controller"; if (is("on")) h.settings->pad = true; if (is("xbox")) p.kind = PadKind::Xbox; if (is("playstation")) p.kind = PadKind::PlayStation; if (is("switch")) p.kind = PadKind::Switch; p.last = p.last || is("on"); frames(1); return true;
        }
        if (is("off") || is("lost")) { in.release_pad(); p.found = p.last = false; if (is("off")) h.settings->pad = false; frames(1); return true; }
        if (!p.found) return fail("there is no controller yet: pad on, or pad found if nobody has said yes to it");
        if ((is("left") || is("right")) && w.size() == 4) { const vec2 v{clampf(num(w, 2), -1, 1), clampf(num(w, 3), -1, 1)}; (is("left") ? p.left : p.right) = v; if (length(v) > .45f) p.last = true; return true; }
        if (is("release") && w.size() == 3 && w[2] == "all") { in.release_pad(); return true; }
        int code = -1; if (w.size() > 2) for (auto& n : NAMES) if (n.first == w[2]) code = CODE_PAD + n.second;
        if (code < 0 || !(is("press") || is("hold") || is("release"))) return fail("pad on | off | found | lost | back | xbox | playstation | switch | press <button> [seconds] | hold <button> | release <button> | left <x> <y> | right <x> <y>. Buttons: a b x y lb rb lt rt l3 r3 up down left right view menu");
        if (is("release")) { let_go(code); return true; }
        p.last = true; if (code == CODE_PAD_LT) p.lt = 1; else if (code == CODE_PAD_RT) p.rt = 1; else in.key(code, true); if (is("hold")) return true;
        const int n = std::max(1, (int)std::lround(num(w, 3, 1 / 60.f) * 60.f)); up.push_back({code, n}); frames(n + 1); return true;
    }
    void point(const Words& w) { f32 k = (f32)h.input->height / 1080.f; h.input->pad.last = false; h.input->mouse = {num(w, 1) * k, num(w, 2) * k}; frames(1); }
    static bool is_point(const Words& w) { f32 v = 0; return w.size() == 3 && number(w[1], v) && number(w[2], v); }
    bool c_point(const Words& w) { if (!is_point(w)) return fail("point <x> <y>"); point(w); return true; }
    bool c_click(const Words& w) { if (!is_point(w)) return fail("click <x> <y>"); point(w); h.input->key(CODE_MOUSE + 1, true); up.push_back({CODE_MOUSE + 1, 1}); frames(2); return true; }
    bool c_watch(const Words& w) {                          // watch PlayerShot Impact | watch off
        if (w.size() < 2) return fail("watch <event> ... or watch off");
        for (size_t i = 1; i < w.size(); i++) { if (w[i] == "off") { std::fill_n(h.event_watch, 128, false); continue; } int e = enum_find<Ev>(w[i]); if (e < 0) return fail("no event called '" + w[i] + "'"); h.event_watch[e] = true; }
        return true;
    }
    bool c_god(const Words& w) {                            // god | god ammo | god off
        if (w.size() > 1 && w[1] != "on" && w[1] != "off" && w[1] != "ammo" && w[1] != "all") return fail("god, god ammo, god all or god off");
        *h.god = !(w.size() > 1 && w[1] == "off"); *h.god_all = w.size() > 1 && w[1] == "all"; endless = w.size() > 1 && w[1] == "ammo"; return true;
    }
    bool c_freeze(const Words& w) { *h.freeze = !(w.size() > 1 && w[1] == "off"); return true; }
    bool c_bot(const Words& w) {
        paths(); std::string m = w.size() > 1 ? w[1] : "fight"; if (m != "off" && m != "hold" && m != "fight") return fail("bot fight | hold | off");
        h.bot->mode = m == "off" ? Bot::Off : m == "hold" ? Bot::Hold : Bot::Fight; h.bot->yaw = h.controls->yaw; h.bot->pitch = h.controls->pitch; return true;
    }
    bool c_hand(const Words& w) {                           // hand mouse | stick | off [seed]: like bot fight, but what the bot wants is done by a human hand on the mouse or on the sticks and buttons of the made-up controller (client/pad_hand.h)
        const std::string m = w.size() > 1 ? w[1] : ""; if (m != "mouse" && m != "stick" && m != "off") return fail("hand mouse | stick | off [seed]"); paths(); h.bot->mode = Bot::Off; if (hand.kind) { h.input->release_all(); h.input->release_pad(); }
        hand = Hand{}; hand.rng = Rng((u64)num(w, 2, 5)); hand.bot.rng = Rng((u64)num(w, 2, 5) + 100); hand.bot.mode = Bot::Fight; hand.kind = m == "mouse" ? Hand::Mouse : m == "stick" ? Hand::Stick : Hand::Off; if (hand.kind == Hand::Mouse) h.input->pad.last = false;
        if (hand.kind == Hand::Stick && !(h.input->pad.found && h.settings->pad)) return fail("there is no controller in use: pad on"); return true;
    }
    bool c_kill(const Words& w) {                           // kill [me | all | <type>]: everyone hostile without an argument, "all" = also those who are still on their way, so the wave is won a second later
        if (w.size() > 1 && w[1] == "me") { bool g = *h.god; *h.god = false; me().spawn_protect = 0; sim_hurt_player(s(), id(), 1e5f, me().body.pos + vec3{0, 1, 1}, -1); frames(1); *h.god = g; return true; }
        if (!s().priv) return fail("no match is running: leave the main menu with load first");
        const bool all = w.size() > 1 && w[1] == "all"; if (all) { SimPriv& v = pv(s()); v.queue.clear(); v.next = 0; v.ropes.clear(); v.saboteurs.clear(); s().wave.to_spawn = 0; }
        int t = w.size() > 1 && !all ? foe_named(w[1]) : -1; if (w.size() > 1 && !all && t < 0) return fail("unknown enemy '" + w[1] + "'");
        for (auto& e : s().enemies) if (is_kind(e, t)) for (int k = 0; k < 9 && e.hostile(); k++) sim_hurt_enemy(s(), e, 1e6f, HIT_BODY, e.pos + vec3{0, 1, 0}, {0, 0, -1}, *h.me, me().held().id, 0);       // more than once: no single bullet takes more than a quarter of a helicopter or a tank
        frames(1); return true;
    }
    bool c_assert(const Words& w) { bool ok = false; std::string why, e = join(w, 1); if (w.size() < 2 || !harness_check(h, e, ok, why)) return fail(why.empty() ? "assert what?" : why); res.checks++; return ok ? true : fail("expected " + e + ", but " + show(h, w[1])); }
    bool c_print(const Words& w) { std::string o; for (size_t i = 1; i < w.size(); i++) o += (i > 1 ? "  " : "") + show(h, w[i]); LOGI("%s:%d: %s", name.c_str(), line, o.c_str()); return true; }

    bool c_list(const Words& w) {                           // list enemies | list markers [kind] | list shop | list memory [how many]
        std::string what = w.size() > 1 ? w[1] : "enemies"; int n = 0;
        if (what == "enemies") for (const Enemy& e : s().enemies) { if (e.alive()) { n++; LOGI("  %s %s at %.1f %.1f %.1f%s, %.0f health, %s, %.1f m away%s", e.team == TEAM_PLAYERS ? "ally" : "enemy", std::string(enum_name<EnemyType, 16>(e.type)).c_str(), e.pos.x, e.pos.y, e.pos.z, e.rope_y != 0 ? strf(" (%.1f m up a rope)", e.rope_y).c_str() : "", e.hp, std::string(enum_name<EState, 24>(e.state)).c_str(), dist(e.pos, me().body.pos), sim_sight(s(), me().eye_pos(), e.pos + vec3{0, .8f, 0}) ? ", in sight" : ""); } }
        else if (what == "markers") for (auto& m : h.map->markers) { if (w.size() < 3 || m.kind == w[2]) { n++; LOGI("  %s \"%s\" at %.2f %.2f %.2f, yaw %.0f, a %.2f b %.2f c %.2f", m.kind.c_str(), m.name.c_str(), m.pos.x, m.pos.y, m.pos.z, m.yaw / DEG, m.a, m.b, m.c); } }
        else if (what == "shop") { int t = sim_use_target(s(), *h.me); ShopKind k; if (t < 0 || t >= (int)s().interacts.size() || !interact_shop(s().interacts[t], k)) return fail("stand at a terminal first"); for (auto& it : shop_items(k, me().weapons, me().cur, s().wave.number, s().wave.flash_sale)) { n++; LOGI("  $%-6d %s", it.price, it.name); } }
        else if (what == "memory") { const std::string all = gfx_memory_list(w.size() > 2 ? (size_t)std::max(0, std::atoi(w[2].c_str())) : 40); for (size_t i = 0, e; i < all.size(); i = e + 1) { e = all.find('\n', i); LOGI("  %s", all.substr(i, e - i).c_str()); n++; } }
        else if (what == "aim") {                           // everything on the line of sight, near to far
            vec3 o = me().eye_pos(), d = me().look(); f32 at = 0; static const char* PARTS[] = {"body", "head", "arm", "shield", "weak spot", "leg"};
            for (const Enemy& e : s().enemies) if (e.alive()) { HitShape q[8]; int k = std::min(8, enemy_hit_shapes(e, q)); f32 t = 0; for (int i = 0; i < k; i++) if (ray_capsule(o, d, q[i].a, q[i].b, q[i].r, 90.f, t)) LOGI("  %.2f m: %s, %s", t, std::string(enum_name<EnemyType, 16>(e.type)).c_str(), PARTS[std::min(5, (int)q[i].part)]); }
            for (; n < 12; n++) {
                RayHit r = s().world.ray(o + d * at, d, 90.f - at); if (!r.hit) break;
                const Obb& b = s().world.box(r.index); LOGI("  %.2f m: %s box at %.2f %.2f %.2f, half size %.2f %.2f %.2f,%s%s%s%s", at + r.t, std::string(enum_name<Surface, 24>(b.surface)).c_str(), b.center.x, b.center.y, b.center.z, b.half.x, b.half.y, b.half.z, b.flags & COL_BLOCKS_MOVE ? " stops people" : "", b.flags & COL_BLOCKS_BULLETS ? " stops bullets" : "", b.flags & COL_BLOCKS_SIGHT ? " blocks sight" : "", b.user ? " (moving)" : ""); at += std::max(r.t, r.t_exit) + .002f; if (at > 89.f) { n++; break; }
            } }
        else return fail("list enemies, list markers [kind], list shop or list aim");
        LOGI("%s:%d: %d %s", name.c_str(), line, n, what.c_str()); return true;
    }

    // ---- playing together ----
    // The words after the name: "<password>" | public, then [wait <seconds>].
    bool room_words(const Words& w, size_t i, NetRoom& r, f32& limit) {
        for (; i < w.size(); i++) { if (w[i] == "public") r.open_to_all = true; else if (w[i] == "wait" && i + 1 < w.size() && number(w[i + 1], limit)) i++; else if (r.password.empty()) r.password = w[i]; else return false; }
        return true;
    }
    std::string state(const char* n) const { f64 v = 0; std::string t; return h.value && h.value(n, v, t) ? t : std::string{}; }
    bool here() const { f64 v = 0; std::string t; return h.value && h.value("here", v, t) && v > 0 && state("mode") != "solo"; }          // in a game with others, and already standing in it
    bool c_host(const Words& w) {                           // host "<name>" "<password>" | host "<name>" public
        NetRoom r; f32 limit = 10; if (w.size() < 3 || !h.host || !room_words(w, 2, r, limit)) return fail("host \"<name>\" \"<password>\" or host \"<name>\" public"); r.name = w[1];
        if (!h.host(r)) return fail("the room cannot be opened: " + state("status"));
        if (limit <= 0) return true;                        // the script looks by itself how it goes on
        for (int n = 0; n < (int)(limit * 60.f) && state("net_state") == "starting"; n += 6) frames(6);
        return state("net_state") == "failed" ? fail("the room could not be opened: " + state("status")) : true;
    }
    bool c_join(const Words& w) {                           // join "<name>" "<password>" | public, join listed "<name>" ["<password>"], join address <host:port> ["<password>"]; all with [wait <seconds>]
        std::string how; size_t i = 1; if (w.size() > 2 && (w[1] == "listed" || w[1] == "address")) how = w[i++];
        NetRoom r; f32 limit = 60; if (i >= w.size() || !h.join || !room_words(w, i + 1, r, limit) || (how.empty() && r.password.empty() && !r.open_to_all)) return fail("join \"<name>\" \"<password>\", join \"<name>\" public, join listed \"<name>\" [\"<password>\"] or join address <address> [\"<password>\"]"); r.name = w[i];
        const int most = (int)(std::max(1.f, limit) * 60.f), from = res.frames; if (how == "listed") { h.find_rooms(true); bool ok = false; while (!(ok = h.join(r, how)) && res.frames - from < most) frames(6); h.find_rooms(false); if (!ok) return fail("no room called '" + r.name + "' in the list"); }
        else if (!h.join(r, how)) return fail("cannot join: " + state("error"));
        if (limit <= 0) return true;                        // the script waits by itself, or wants to see how it fails
        while (h.guest() && !here() && res.frames - from < most) frames(1);
        if (!here()) return fail(h.guest() ? strf("still not in after %.0f s: ", limit) + state("status") : "could not join: " + state("error"));
        LOGI("%s:%d: in the room of %s after %.1f s, as player %d", name.c_str(), line, s().players[0].name, (f32)(res.frames - from) / 60.f, *h.me); return true;
    }
    // Several copies of the game play one scene (tools/two.sh): here they wait for each other, and then go on at the same moment of the match. Everybody writes down what his match clock shows, the latest one
    // plus a second is the moment. The clock is the host's; a guest's copy of it says which moment of the host's game he is looking at, so pictures taken now show the same thing.
    f64 shared_time() { return guest() ? s().time : s().tick * (f64)TICK; }          // the tick runs on while the match is paused, so all copies still agree about it
    bool c_meet(const Words& w) {                           // meet <word> [seconds until the moment, 0 = only wait for each other]
        const char *dir = std::getenv("BF_MEET"), *copies = std::getenv("BF_COPIES"); if (w.size() < 2) return fail("meet <word>"); if (!dir || !copies) return true;            // alone there is nobody to wait for
        const bool clock = here(); const std::string mine = strf("%s/%s.%s", dir, w[1].c_str(), std::getenv("BF_COPY") ? std::getenv("BF_COPY") : "0"), text = clock ? strf("%.4f", shared_time()) : "-"; std::error_code e;
        if (std::filesystem::exists(mine, e)) return fail("everybody has met at '" + w[1] + "' before, use a new word");
        if (!file_write(mine, text.data(), text.size())) return fail("cannot write " + mine);
        // Only "<word>.<number>" is a player who has arrived. The same with .tmp behind it is one who is just writing: whoever counted him went on too early, once in a hundred meetings.
        f64 at = 0; bool agreed = true; for (int n = 0, from = res.frames; n < std::atoi(copies);) {
            n = 0; at = 0; agreed = true; for (auto& f : std::filesystem::directory_iterator(dir, e)) { const std::string file = f.path().filename().string(); std::vector<u8> d; f32 t = 0; if (!file.starts_with(w[1] + ".") || file.find_first_not_of("0123456789", w[1].size() + 1) != file.npos || !file_read(f.path().string(), d)) continue; n++; if (number(std::string(d.begin(), d.end()), t)) at = std::max(at, (f64)t); else agreed = false; }
            if (n >= std::atoi(copies)) break;
            if (std::filesystem::exists(std::string(dir) + "/stop", e)) return fail("another copy has given up");
            if (res.frames - from > 90 * 60) return fail(strf("only %d of %s copies came to '%s'", n, copies, w[1].c_str()));
            frames(1);
        }
        const f32 ahead = num(w, 2, 1); if (!agreed || ahead <= 0) return true;     // somebody is not in the game: waiting for each other was all
        at += ahead; const f64 since = time_now(); while (here() && shared_time() < at - TICK * .5 && !(s().still() && time_now() > since + ahead + 2)) frames(1, h.pictures); settled = h.pictures;      /* paused: nothing moves, so any moment is the same one */
        if (!here()) return fail("the game was over before '" + w[1] + "'");
        const std::string seen = what_i_see(); file_write(strf("%s/state.%s.%s", dir, w[1].c_str(), std::getenv("BF_COPY") ? std::getenv("BF_COPY") : "0"), seen.data(), seen.size());
        LOGI("%s:%d: met at '%s', %.3f s on the match clock (%.0f ms late)", name.c_str(), line, w[1].c_str(), shared_time(), (shared_time() - at) * 1000); return true;
    }
    // Everything on this screen as plain lines "<what> <values>", so that tools/two.sh can compare what the copies see.
    std::string what_i_see() {
        const Sim& w = s(); std::string o = strf("me %d | %s\nwave %d %s %.2f %d\n", *h.me, state("room").c_str(), w.wave.number, std::string(enum_name<Phase, 8>(w.wave.phase)).c_str(), w.wave.timer, (int)w.wave.flash_sale); auto at = [](vec3 p) { return strf("%.3f %.3f %.3f", p.x, p.y, p.z); };
        for (int i = 0; i < CIRCUITS; i++) o += strf("circuit%d %s\n", i, std::string(enum_name<CircuitState, 8>(w.circuits[i].state)).c_str());
        for (int i = 0; i < SIM_PLAYERS; i++) if (const Player& p = w.players[i]; p.active) o += strf("player%d %s | %s %s gun %s light %d cart %d helps %d | hp %.0f plates %d money %d mag %d\n", i, at(p.body.pos).c_str(), std::string(enum_name<Stance, 8>(p.stance)).c_str(), std::string(enum_name<Act, 24>(p.act)).c_str(), wdef(p.held().id).name, p.flashlight, p.cart, p.reviving, p.health, p.plates, p.money, p.held().mag);
        for (const Enemy& e : w.enemies) if (e.active()) o += strf("enemy%u %s | %s %s\n", e.id, at(e.pos + vec3{0, e.rope_y, 0}).c_str(), std::string(enum_name<EnemyType, 16>(e.type)).c_str(), e.alive() ? "alive" : "dead");
        for (int i = 0; i < w.door_count; i++) o += strf("door%d %.2f | %d\n", i, w.doors[i].open, (int)w.doors[i].want_open);
        for (int i = 0; i < MAX_CARTS; i++) if (w.carts[i].active) o += strf("cart%d %s\n", i, at(w.carts[i].body.pos).c_str());
        for (const Pickup& p : w.pickups) if (p.kind != PickupKind::None) o += strf("pickup%u %s | kind %d gun %s\n", p.id, at(p.pos).c_str(), (int)p.kind, wdef(p.gun.id).name);
        for (const Projectile& p : w.projectiles) if (p.kind != ProjKind::None) o += strf("flying %s | kind %d\n", at(p.body.pos).c_str(), (int)p.kind);
        return o;
    }
    bool c_cut(const Words& w) {                            // cut <seconds>: this player's line to all others is dead for that long (done by tools/two.sh, which owns the network). The script goes on at once
        f32 v = 0; const char *dir = std::getenv("BF_MEET"), *copy = std::getenv("BF_COPY"); if (w.size() < 2 || !number(w[1], v)) return fail("cut <seconds>"); if (!dir || !copy) return fail("cut only works with tools/two.sh");
        std::error_code e; const std::string f = strf("%s/cut.%s", dir, copy); file_write(f + "~", w[1].data(), w[1].size()); std::filesystem::rename(f + "~", f, e); for (int n = 0; n < 120 && std::filesystem::exists(f, e); n++) frames(1); return std::filesystem::exists(f, e) ? fail("nobody cut the line") : true;
    }
    bool c_crash(const Words&) { LOGI("%s:%d: this copy ends now without a goodbye", name.c_str(), line); std::fflush(nullptr); std::raise(SIGKILL); return true; }       // like a power cut
    bool c_update(const Words& w) {                         // update yes | no | back | restart <script> | breaks <version>: a newer version of the game from the host. restart ends this script, the new program goes on with the other one. breaks: if this is that version it does not get any further, like one that does not start on this computer
        std::string why; if (w.size() < 2 || !h.update || ((w[1] == "restart" || w[1] == "breaks") && w.size() < 3)) return fail("update yes, no, back, restart <script> or breaks <version>");
        if (w[1] != "breaks" && !h.map) return fail("'update' needs a map: start the script with load");
        if (!h.update(w[1], w.size() > 2 ? w[2] : "", why)) return fail(why);
        if (w[1] == "restart") at = all.size(); else if (h.map) frames(1);
        return true;
    }
    bool c_leave(const Words&) { if (!h.leave) return fail("there is nothing to leave"); h.leave(); frames(1); return true; }
    bool c_drop(const Words& w) {                           // drop <weapon> [ahead <m> | at <x> <y> <z>]: a gun on the floor, as a dead enemy leaves it
        const int id = w.size() > 1 ? weapon_named(w[1]) : 0; if (!id) return fail("drop <weapon> [ahead <m> | at <x> <y> <z>]"); f32 ahead = 1.2f; vec3 at; bool fixed = false; if (w.size() > 3 && w[2] == "ahead") number(w[3], ahead); else if (w.size() > 5 && w[2] == "at") fixed = number(w[3], at.x) && number(w[4], at.y) && number(w[5], at.z);
        WeaponSlot g; g.id = (WeaponId)id; g.mag = (u16)weapon_mag_size(g); g.reserve = (u16)(weapon_reserve_max(g) / 2); if (!fixed) at = me().body.pos + dir_from_yaw_pitch(me().yaw, 0) * ahead + vec3{0, .3f, 0};
        const int i = sim_drop_gun(s(), g, at); frames(1); return i >= 0 || fail("there is no room for a gun here");
    }
    bool c_kick(const Words& w) { f32 v = 0; if (w.size() < 2 || !number(w[1], v) || v < 1 || v >= SIM_PLAYERS || !h.kick || guest()) return fail("kick <1-3>, only in the host's script"); h.kick((int)v); frames(1); return true; }
    bool c_player(const Words& w) {                         // player <0-3> <command ...>: on the host, about another player: give, money, teleport, kill me
        f32 v = 0; if (w.size() < 3 || !number(w[1], v) || v < 0 || v >= SIM_PLAYERS) return fail("player <0-3> <command>");
        if (!s().players[(int)v].active) return fail("there is no player " + w[1]);
        bool ok = false; for (const char* c : {"give", "money", "teleport", "kill", "drop"}) ok |= w[2] == c;
        if (!ok) return fail("'" + w[2] + "' does not work for somebody else. These do: give, money, teleport, kill me. He turns his head himself");
        who = (int)v; ok = run(Words(w.begin() + 2, w.end())); who = -1; return ok;
    }

    bool run(const Words& w) {
        for (const char* c : {"start", "give", "money", "wave", "spawn", "explode", "friend", "door", "blackout", "kill", "god", "player", "drop"}) if (w[0] == c && guest()) return fail("'" + w[0] + "' changes the game, and that is up to the host. In his script: player " + strf("%d", *h.me) + " " + w[0] + " ...");
        using Fn = bool (Runner::*)(const Words&); static const struct { const char* name; Fn fn; bool needs_map; } TABLE[] = {
            {"load", &Runner::c_load, false}, {"set", &Runner::c_set, false}, {"warm", &Runner::c_warm, false}, {"start", &Runner::c_start, true}, {"menu", &Runner::c_menu, false}, {"give", &Runner::c_give, true}, {"money", &Runner::c_money, true}, {"wave", &Runner::c_wave, true}, {"spawn", &Runner::c_spawn, true}, {"kill", &Runner::c_kill, true}, {"explode", &Runner::c_explode, true}, {"friend", &Runner::c_friend, true}, {"buy", &Runner::c_buy, true}, {"door", &Runner::c_door, true}, {"doors", &Runner::c_doors, true}, {"blackout", &Runner::c_blackout, true},
            {"teleport", &Runner::c_teleport, true}, {"look", &Runner::c_look, true}, {"move", &Runner::c_move, true}, {"press", &Runner::c_press, false}, {"key", &Runner::c_press, false}, {"hold", &Runner::c_hold, false}, {"release", &Runner::c_release, false}, {"text", &Runner::c_text, false}, {"click", &Runner::c_click, false}, {"point", &Runner::c_point, false}, {"pad", &Runner::c_pad, false}, {"hand", &Runner::c_hand, true},
            {"wait", &Runner::c_wait, false}, {"shot", &Runner::c_shot, false}, {"measure", &Runner::c_measure, false}, {"cam", &Runner::c_cam, true}, {"assert", &Runner::c_assert, false}, {"print", &Runner::c_print, false}, {"list", &Runner::c_list, true}, {"watch", &Runner::c_watch, false}, {"god", &Runner::c_god, false}, {"freeze", &Runner::c_freeze, false}, {"bot", &Runner::c_bot, true}, {"pan", &Runner::c_pan, true}, {"walk", &Runner::c_walk, true}, {"film", &Runner::c_film, false},
            {"host", &Runner::c_host, true}, {"join", &Runner::c_join, true}, {"leave", &Runner::c_leave, true}, {"update", &Runner::c_update, false}, {"kick", &Runner::c_kick, true}, {"drop", &Runner::c_drop, true}, {"meet", &Runner::c_meet, false}, {"cut", &Runner::c_cut, false}, {"crash", &Runner::c_crash, false}, {"player", &Runner::c_player, true}};
        bool still = false; for (const char* c : {"wait", "move", "hold", "release", "pad", "shot", "print", "assert", "warm", "measure", "list", "pan", "walk", "film", "meet", "cut", "crash"}) still |= w[0] == c;
        if (!still) drawn = 0;                              // the view may have jumped: the next picture settles again
        for (auto& c : TABLE) if (w[0] == c.name) { if (c.needs_map && !h.map) { res.aborted = true; return fail("'" + w[0] + "' needs a map: start the script with load"); } return (this->*c.fn)(w); }
        return fail("unknown command '" + w[0] + "'");
    }
};
bool harness_needs_pictures(const std::string& text) {
    std::istringstream in(text); for (std::string l; std::getline(in, l);) {
        Words w = split(l); if (w.empty()) continue;
        for (const char* c : {"shot", "measure", "menu", "click", "point", "text", "film"}) if (w[0] == c) return true;
        if (w[0] == "pad" && w.back() == "menu") return true;      // the pause menu only does something when it is drawn
        for (auto& x : w) for (const char* n : {"gpu_ms", "cpu_ms", "vram_mb", "draws", "tris"}) if (x == n) return true;
    }
    return false;
}
HarnessResult harness_run(HarnessHost& h, const std::string& text, const std::string& name) {
    Runner r{h}; r.name = name; std::istringstream in(text); int n = 0; auto frame = h.frame;
    for (std::string l; std::getline(in, l);) { n++; if (Words w = split(l); !w.empty()) { r.all.push_back(std::move(w)); r.lines.push_back(n); } }
    h.frame = [&](bool draw) { const int took = frame(draw); r.drawn = draw ? r.drawn + 1 : 0; return took; };
    for (r.at = 0; r.at < r.all.size() && !r.res.aborted; r.at++) { r.line = r.lines[r.at]; r.run(r.all[r.at]); }
    h.frame = frame; return r.res;
}

// ---- measurements ----
void BenchResult::add(const GfxStats& g, f32 frame_ms, f32 sim_ms, f32 scene_ms) {
    auto put = [&](std::string_view n, f32 v) { for (auto& r : rows) if (r.first == n) { r.second.push_back(v); return; } rows.push_back({std::string(n), {v}}); };
    put("frame (whole program)", frame_ms); put("cpu: rules", sim_ms); put("cpu: scene", scene_ms); put("cpu: renderer", g.cpu_ms); put("gpu: total", g.gpu_ms); for (auto& p : g.passes) put("gpu: " + p.first, p.second);
    frames++; vram = std::max(vram, g.vram_used); draws = std::max(draws, g.draws); tris = std::max(tris, g.tris); gpu = g.gpu;
}
std::string BenchResult::report() const {
    std::string o = strf("%-30s %8s %8s %8s\n", "milliseconds", "average", "95%", "worst");
    for (auto& [n, v] : rows) { std::vector<f32> s = v; std::sort(s.begin(), s.end()); f64 sum = 0; for (f32 x : s) sum += x; o += strf("%-30s %8.2f %8.2f %8.2f\n", n.c_str(), sum / (f64)s.size(), s[std::min(s.size() - 1, s.size() * 95 / 100)], s.back()); }
    return o + strf("%d frames in %.1f s = %.0f fps, video memory %.0f MB, up to %u draws and %.2f M triangles, %s\n", frames, seconds, seconds > 0 ? frames / seconds : 0, (f64)vram / 1048576.0, draws, tris / 1e6, gpu.c_str());
}
void Smoothness::add(f32 frame_ms, f32 own_ms, const GfxStats& g) {
    seconds += frame_ms * 1e-3; late += frame_ms > 33.4f; gpu += g.gpu_ms; cpu += own_ms; vram = std::max(vram, g.vram_used); budget = g.vram_budget;
    if (ms.size() < 400000) ms.push_back(frame_ms);
    if (frame_ms > worst) { worst = frame_ms; worst_at = seconds; }
}
SpeedNote Smoothness::take() {
    SpeedNote o; if (const size_t n = ms.size(); seconds > 2 && n > 30) {
        std::vector<f32> s = ms; std::sort(s.begin(), s.end()); auto whole = [](f64 v) { return (u16)std::clamp(v + .5, 0., 65535.); };
        o.seconds = whole(seconds); o.pictures = whole((f64)n / seconds); o.half = whole(s[n / 2] * 10.); o.most = whole(s[std::min(n - 1, n * 99 / 100)] * 10.); o.worst = whole(worst * 10.); o.worst_at = whole(worst_at); o.late = whole(late);
        o.gpu = whole(gpu / (f64)n * 10); o.cpu = whole(cpu / (f64)n * 10); o.used = whole((f64)vram / 1048576.); o.budget = whole((f64)budget / 1048576.);
    }
    *this = Smoothness{}; return o;
}
std::string Diary::after(const Sim& s, const std::vector<SimEvent>& events) {
    std::string o; auto who = [&](int i) -> Row* { return i >= 0 && i < SIM_PLAYERS ? &row[i] : nullptr; };
    auto close = [&](const char* how, int wave) {
        o = strf("%s wave %d after %.0f s, %d enemies", how, wave, (f64)s.time - began, foes);
        for (int i = 0; i < SIM_PLAYERS; i++) if (const Player& p = s.players[i]; p.active) {
            const Row& r = row[i]; o += strf("; player %d: %d kills (%d head), %d shots, %d%% hit, %.0f health lost", i + 1, r.kills, r.heads, r.shots, r.shots ? 100 * r.hits / r.shots : 0, (f64)r.hurt);
            std::string from; for (int t = 0; t < (int)EnemyType::COUNT; t++) if (r.by[t] >= .5f) from += strf("%s%s %.0f", from.empty() ? "" : ", ", edef((EnemyType)t).name, (f64)r.by[t]);
            o += strf("%s, %d downs, $%d", from.empty() ? "" : (" (" + from + ")").c_str(), r.downs, p.money);
        }
        *this = Diary{};
    };
    for (const SimEvent& e : events) {
        if (e.type == Ev::WaveStart) { *this = Diary{}; on = true; foes = (int)e.c; began = (f64)s.time; } if (!on) continue;
        if (e.type == Ev::PlayerShot) { if (Row* r = who(e.a)) { r->shots++; r->out = true; } }
        else if (e.type == Ev::BloodHit || e.type == Ev::ArmorHit || e.type == Ev::ShieldHit) { if (Row* r = e.c < NOBODY ? who((int)e.c) : nullptr; r && r->out) { r->hits++; r->out = false; } }        // eight pellets are one hit
        else if (e.type == Ev::Kill) { if (Row* r = who(e.a)) { r->kills++; r->heads += (e.c >> 8 & 255) == (u32)HIT_HEAD; } }
        else if (e.type == Ev::PlayerHurt) { if (Row* r = who(e.a)) { r->hurt += e.f; if (const Enemy* q = e.b >= 0 ? enemy_by_id(s, (u16)e.b) : nullptr) r->by[(int)q->type] += e.f; } }
        else if (e.type == Ev::PlayerDown) { if (Row* r = who(e.a)) r->downs++; }
        else if (e.type == Ev::WaveClear) close("cleared", e.a);
    }
    if (on && s.wave.phase == Phase::Defeat) close("lost in", s.wave.number);
    return o;
}
} // namespace bf
