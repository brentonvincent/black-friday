// Black Friday - whole evenings with the real rules: scripted players fight, buy, fall and get up again, and all seven display styles draw every moment of it. It finds what scenes made by hand miss:
// a text on another text, letters outside the screen, a broken number, too many words at once.
//   test_ui_play                                                     checks only: ten evenings in the store and six on the floating base, on seven shapes of screen, some with a larger or a smaller display, about a minute and a half
//   test_ui_play <folder> [seconds] [seed] [wave] [players] [shape] [size] [map]   one evening, with a picture of everything it finds. size: "Size of the HUD", .75 to 1.3; map: store or carrier
#include "client/bot.cpp"                                   // the scripted player needs nothing but the rules
#include "game/rules.h"
#include "game/falls.h"
#include "ui/words.h"
#include "ui_raster.h"
#include "ui/hud_style.h"
#include <filesystem>
#include <map>
using namespace bf;

// ---- the few renderer functions the interface needs, on the CPU ----
static UiRaster R; static std::unordered_map<std::string, TexId> loaded; static const std::string ROOT = std::string(BF_DEV_DATA_DIR) + "/../"; static std::string loose(const std::string& n) { return ROOT + "art/out/tex/" + n + ".png"; }
namespace bf {
TexId gfx_upload_rgba8(const u8* px, int w, int h, bool) { Picture p(w, h); std::memcpy(p.px.data(), px, p.px.size()); return R.add(std::move(p)); }
TexId gfx_texture(std::string_view name) { std::string n(name); auto it = loaded.find(n); if (it != loaded.end()) return it->second; Picture p; TexId t = png_read(loose(n), p) ? R.add(std::move(p)) : 0; return loaded[n] = t; }
vec2 gfx_texture_size(TexId t) { return t && t < R.tex.size() ? vec2{(f32)R.tex[t].mip[0].w, (f32)R.tex[t].mip[0].h} : vec2{}; }
}
static int failed = 0, checks = 0; static std::string out_dir; static MapData MAP;
static std::string plain(std::string s) { for (char& c : s) if (c >= '0' && c <= '9') c = '#'; return s; }      // "Wave 6" and "Wave 7" are the same mistake

struct Found { std::string what; f32 at, s; int style, wave; }; static std::map<std::string, Found> found;
struct Watcher {                                               // one display that watches the match
    HudState* h = hud_create(); Settings cfg; UiDrawList d; std::vector<UiText> texts; std::string last; std::string all; int row = 0, words = 0, groups = 0, recent[5] = {}; f32 words_at = 0, sum = 0; int frames = 0; Watcher() = default; Watcher(const Watcher&) = delete; ~Watcher() { hud_destroy(h); }
};
static void keep(const std::string& kind, const std::string& what, Watcher& l, const Sim& s, int style, f32 seconds) {
    checks++; auto [it, fresh] = found.try_emplace(kind); if (!fresh) { it->second.s = std::max(it->second.s, seconds); return; } it->second = {what, (f32)s.time, seconds, style, s.wave.number}; failed++; std::printf("FAILED %-22s wave %d, %3.0f s, %.0fx1080: %s\n", hud_style_name(style), s.wave.number, s.time, (f64)l.d.width, what.c_str());
    if (out_dir.empty() || found.size() > 60) return; Picture p((int)l.d.width, 1080); for (int y = 0; y < p.h; y++) for (int x = 0; x < p.w; x++) { u8* o = p.at(x, y); o[0] = 34; o[1] = 38; o[2] = 42; } R.draw(l.d, p); png_write(strf("%s/play_%02d_%d.png", out_dir.c_str(), (int)found.size(), style), p);
}
// A place in the air close beside a floor, with nothing under it: whoever is put there falls out of the map. False when none was found, and always in the store.
static bool beside_the_floor(const Sim& s, Rng& rng, vec3& at) {
    if (!falls_on(s) || !s.nav) return false; const auto b = s.map->bounds; const auto& floors = s.map->card.floors;
    for (int go = 0; go < 300; go++) { const vec3 q{rng.range(b.lo.x, b.hi.x), floors.empty() ? 0.f : floors[rng.next() % floors.size()], rng.range(b.lo.z, b.hi.z)}, p = s.nav->nearest(q, .4f); vec3 out = vec3{q.x - p.x, 0, q.z - p.z}; const f32 l = length(out); if (l < .8f || l > 9 || std::fabs(p.y - q.y) > 1) continue; out = p + out * (1.4f / l) + vec3{0, .1f, 0}; if (s.world.blocked(p + vec3{0, .9f, 0}, out + vec3{0, .9f, 0}, COL_BLOCKS_MOVE)) continue; const RayHit h = s.world.ray(out, {0, -1, 0}, 80, COL_BLOCKS_MOVE); if (h.hit && h.pos.y > lost_height(s)) continue; at = out; return true; }
    return false;
}
static void evening(u64 seed, int players, int wave, f32 seconds, f32 shape, f32 size, const std::string& map = "store") {
    static std::string on = "store"; if (map != on) { MapData m; if (!vfs_exists("map/" + map + ".bfmap") || !map_load(map.c_str(), m)) { std::printf("the map %s is not here\n", map.c_str()); return; } MAP = std::move(m); on = map; theme_use(map); }
    auto s = std::make_unique<Sim>(); sim_init(*s, MAP, seed, true); static const char* N[4] = {"Marcus", "Dana", "Maximilian Østergård", "Theo"}; for (int i = 0; i < players; i++) sim_add_player(*s, N[i]); sim_start(*s);
    Bot bot[SIM_PLAYERS]; PlayerCmd cmd[SIM_PLAYERS]; Rng rng{seed * 977 + 5}; Watcher look[HUD_STYLES]; View v; for (int k = 0; k < HUD_STYLES; k++) { look[k].cfg.hud_style = (u8)k; look[k].cfg.best_wave = 9; look[k].cfg.hud_scale = size; look[k].d.height = 1080; look[k].d.width = 1080 * shape; }
    auto begin = [&](int n) { for (Enemy& e : s->enemies) e = Enemy{}; WaveState& w = s->wave; w.phase = Phase::Prep; w.number = n; w.elapsed = 0; w.over = w.blackout = false; w.alive = w.to_spawn = w.killed = w.total = 0; w.timer = 14; }; if (wave > 1) begin(wave);
    for (int i = 0; i < players; i++) { bot[i].mode = Bot::Fight; bot[i].rng = Rng{seed * 31 + (u64)i}; Player& p = s->players[i]; if (wave > 3) { p.money += 1500 * wave; WeaponSlot w{WeaponId::AssemblyRequired, 1, 0}; w.mag = (u16)weapon_mag_size(w); w.reserve = (u16)weapon_reserve_max(w); p.weapons[1] = w; p.cur = 1; p.frags = 3; p.sentries = 1; } }
    UiRadio& air = ui_env().radio; air = {}; air.here = players > 1; f32 tab = 0, hints = 0, talk = 0, said = 0, lost = 0, helped = 0; std::string news; const int steps = (int)(seconds * 60);
    // both floors: every twenty seconds somebody is upstairs all of a sudden, and in between the watched one goes over a ladder, up, or out over the edge and down, sliding every other time
    int rung = -1, climbed = 0, fell = 0; bool top = false, slides = false; f32 climb = 0, upstairs = 0; const FloorPlan& plan = look[0].h->map.plan;
    for (int n = 0; n < steps; n++) {
        if (n % 1200 == 700 && !plan.decks.empty()) if (Player& p = s->players[rng.next() % (u32)players]; p.can_fight() && p.reviving < 0) { const FloorPlan::Deck& q = plan.decks[rng.next() % plan.decks.size()]; vec3 at{lerpf(q.x0, q.x1, rng.range(.2f, .8f)), q.y + .05f, lerpf(q.z0, q.z1, rng.range(.2f, .8f))}; if (s->nav) at = s->nav->nearest(at, .4f); p.body.pos = at; p.body.vel = {}; }
        // a map with whole floors: every twenty seconds somebody stands on the other one, and now and then somebody is in the air beside the floor
        if (n % 1200 == 700 && plan.whole()) if (Player& p = s->players[rng.next() % (u32)players]; p.can_fight() && p.reviving < 0) { const f32 y = plan.floors[rng.next() % plan.floors.size()]; p.body.pos = s->nav->nearest({p.body.pos.x, y, p.body.pos.z}, .4f); p.body.vel = {}; }
        if (n % 1500 == 1100) { const int who = n % 3000 == 1100 ? 0 : (int)(rng.next() % (u32)players); Player& p = s->players[who]; vec3 at; if (p.can_fight() && p.reviving < 0 && beside_the_floor(*s, rng, at)) { p.body.pos = at; p.body.vel = {}; fell++; } }
        if (n % 1200 == 100 && !s->ladders.empty() && s->players[0].can_fight()) { rung = (int)(rng.next() % s->ladders.size()); top = rng.chance(.5f); slides = rng.chance(.5f); climb = 4.5f; const Ladder& q = s->ladders[(size_t)rung]; const vec3 to{-std::sin(q.yaw), 0, -std::cos(q.yaw)}; Player& p = s->players[0]; p.body.pos = top ? q.foot + to * .75f + vec3{0, q.height + .02f, 0} : q.foot - to * .75f + vec3{0, .02f, 0}; p.body.vel = {}; }
        for (int i = 0; i < players; i++) { Player& p = s->players[i]; cmd[i] = bot_think(bot[i], *s, i, TICK); for (const Request& r : bot[i].wants) sim_request(*s, i, r); bot[i].wants.clear();
            auto press = [&](u32 b) { cmd[i].down |= b; cmd[i].pressed |= b; }; if (s->wave.phase == Phase::Prep && s->wave.timer < 24 && rng.chance(.0009f)) press(BTN_READY); if (rng.chance(.0011f)) press(BTN_PING); if (rng.chance(.0006f)) press(BTN_LIGHT); if (rng.chance(.0004f)) press(BTN_CLAYMORE); if (rng.chance(.0005f)) press(BTN_WEAPON_NEXT); if (p.sentries && rng.chance(.0008f)) press(BTN_SENTRY); if (rng.chance(.0008f)) press(BTN_CALLIN_Q);
            for (int j = 0; j < players; j++) if (const Player& q = s->players[j]; j != i && p.can_fight() && q.stance == Stance::Downed && q.since_hurt > 3 && (i + 1) % players == j) {      // the next one in the circle helps: he stands beside him and holds the key
                if (dist_xz(p.body.pos, q.body.pos) > 1.3f) { vec3 at = q.body.pos + vec3{.8f, 0, 0}; if (s->nav) at = s->nav->nearest(at, .4f); p.body.pos = at; p.body.vel = {}; } const vec3 to = q.body.pos + vec3{0, .3f, 0} - p.eye_pos(); cmd[i] = {}; cmd[i].yaw = bot[i].yaw = yaw_from_dir(to); cmd[i].pitch = bot[i].pitch = pitch_from_dir(to); cmd[i].down = BTN_USE; helped += TICK; }
            if (i == 0 && climb > 0 && p.can_fight()) { climb -= TICK; const Ladder& q = s->ladders[(size_t)rung]; cmd[0] = {}; cmd[0].yaw = bot[0].yaw = top ? wrap_pi(q.yaw + PI) : q.yaw; cmd[0].pitch = bot[0].pitch = top ? -.3f : .1f; if (climb < 3.6f) cmd[0].move_y = 1; if (p.stance == Stance::Climb) { climbed++; if (top && slides) cmd[0].down |= BTN_CROUCH; } }
            player_tick(*s, i, cmd[i], TICK); if (i == 0) upstairs += look[0].h->floor_k > .5f ? TICK : 0; }
        std::vector<HitClaim> c; c.swap(s->claims); sim_apply_claims(*s, c); std::vector<OutRequest> o; o.swap(sim_outbox(*s)); for (auto& q : o) sim_request(*s, q.pid, q.r); sim_tick(*s, TICK); std::vector<SimEvent> events; events.swap(s->events);
        if (s->wave.phase == Phase::Defeat && (lost += TICK) > 6) { lost = 0; for (int i = 0; i < players; i++) { Player& p = s->players[i]; p.stance = Stance::Stand; p.health = PLAYER_HP; p.bleed = 0; } begin(s->wave.number); }
        if (n % 900 == 450 && s->players[0].can_fight()) {      // every 15 seconds the watched one carries something else: any gun of the game, a shield, call-ins, less health
            Player& p = s->players[0]; WeaponSlot w; do w.id = (WeaponId)(1 + rng.next() % ((u32)WeaponId::COUNT - 1)); while (!weapon_ready(w.id) || w.id == WeaponId::BoxCutter); w.tier = (u8)(rng.next() % 4); w.mag = (u16)weapon_mag_size(w); w.reserve = (u16)weapon_reserve_max(w); p.weapons[p.cur] = w; p.act = Act::None;
            if (rng.chance(.4f)) p.shield = SHIELD_HP * rng.range(.2f, 1.f); if (rng.chance(.4f)) p.callins[rng.next() % 2] = (CallinId)(1 + rng.next() % ((u32)CallinId::COUNT - 1)); if (rng.chance(.3f)) { p.medkits = 1; p.health = std::min(p.health, rng.range(20.f, 60.f)); } if (rng.chance(.3f)) p.sentries = 2; if (rng.chance(.3f)) { p.plates = MAX_PLATES; p.plate_hp = MAX_PLATES * PLATE_HP; } }
        // what a person does to the display: looks at the board, asks for the keys, talks; and what the program says by itself
        auto now_and_then = [&](f32& t, f32 chance, f32 least, f32 most) { t = std::max(0.f, t - TICK); if (t <= 0 && rng.chance(chance)) t = rng.range(least, most); return t > 0; }; const bool board = now_and_then(tab, .0006f, .4f, 3), keys = now_and_then(hints, .0004f, .5f, 3);
        if (now_and_then(talk, .002f, .5f, 4)) { if (!air.talking) air.talking = (u8)(1 + rng.next() % ((1u << players) - 1)); } else air.talking = 0; air.mine = air.talking & 1; for (int i = 0; i < SIM_PLAYERS; i++) air.level[i] = air.talking >> i & 1 ? .3f + .6f * std::fabs(std::sin(n * .13f + i)) : 0; if (n % 3600 == 1800) air.open ^= true;
        if (now_and_then(said, .0004f, 1, 3)) { if (news.empty()) news = rng.chance(.5f) ? "Dana joined the match" : "Theo lost the connection"; } else news.clear();
        const Player& me = s->players[0]; v.me = 0; v.eye = me.eye_pos(); v.rot = quat_yaw_pitch_roll(me.yaw, me.pitch, 0); v.fov_y = lerpf(1.1f, .8f, me.ads); v.alpha = 1; const bool check = n % 6 == 5;
        for (int k = 0; k < HUD_STYLES; k++) { Watcher& l = look[k]; for (const SimEvent& e : events) hud_event(l.h, e, *s, 0); if (!news.empty()) hud_say(l.h, news); hud_keys(l.h, board, keys); l.d.clear(); l.texts.clear(); ui_texts = check ? &l.texts : nullptr; hud_draw(l.h, *s, 0, &v, l.cfg, TICK, l.d); ui_texts = nullptr; if (!check) continue;
            checks++; const std::string pair = l.h->hints_k > .02f && l.h->hints_k < .98f ? "" : crossed(l.d, l.texts);      // (the list of keys comes and goes over everything, the sign of a friend needs a moment to get out from under it)
            bool way = false; for (int i = 0; i < SIM_PLAYERS; i++) way |= l.h->sign_set[i] && s->players[i].stance == Stance::Downed && (l.h->sign_far[i] > 14 || l.h->shield_ask);          // the sign of a friend is on its way to another place and faint: it may cross something for half a second
            l.row = pair.empty() ? 0 : l.row + 1; if (l.row >= (l.h->hints_k > .02f || way ? 5 : 3)) keep(strf("%d ", k) + plain(l.last.substr(0, l.last.rfind(" at "))), l.last + strf(" for %.1f s", l.row * .1), l, *s, k, l.row * .1f); if (!pair.empty()) l.last = pair;
            for (int a = 0; a < HudState::KEY_ROWS; a++) for (int b = 0; b < a; b++) if (const auto &p = l.h->key[a], &q = l.h->key[b]; p.k > .2f && q.k > .2f && std::fabs(p.y - q.y) < 20) keep(strf("%d keys", k), strf("two lines of keys on one spot (%d and %d)", a, b), l, *s, k, 0);      // here not even for a moment
            int out = 0; bool finite = true; for (const UiText& t : l.texts) if (t.d == &l.d) for (u32 i = t.v0; i + 3 < t.v1; i += 4) { const vec2 a = l.d.verts[i].pos, b = l.d.verts[i + 2].pos; const f32 w = b.x - a.x, y = b.y - a.y; if (l.d.verts[i].color.a > 40 && t.clip.w <= 0 && (a.x + w * .24f < 0 || a.y + y * .24f < 0 || b.x - w * .24f > l.d.width || b.y - y * .24f > l.d.height) && std::none_of(s->players, s->players + SIM_PLAYERS, [&](const Player& q) { return t.s == q.name; }) /* a name over a head leaves the picture with the head */ && !out++) keep(strf("%d out ", k) + plain(t.s), "'" + t.s + "' reaches over the edge", l, *s, k, 0); } for (const UiVertex& q : l.d.verts) finite &= std::isfinite(q.pos.x) && std::isfinite(q.pos.y); if (!finite) keep(strf("%d broken", k), "a broken number", l, *s, k, 0);
            if (!board && l.h->tab_k < .02f && l.h->hints_k < .02f && (!l.h->listing || l.h->keys_box.w <= 0) && s->wave.phase == Phase::Fight) { l.frames++; l.sum += (f32)l.h->words; for (int i = 4; i; i--) l.recent[i] = l.recent[i - 1]; l.recent[0] = l.h->words; const int lasting = *std::min_element(l.recent, l.recent + 5);      // half a second long: while one thing fades into another nobody reads both
                if (lasting > l.words) { l.words = lasting; l.words_at = (f32)s->time; l.all.clear(); for (const UiText& t : l.texts) l.all += t.s + " | "; } l.groups = std::max(l.groups, l.h->groups); } else std::fill(l.recent, l.recent + 5, 0); }
    }
    std::printf("%s, seed %llu, %d player%s, %.0fx1080 at %.0f %%: waves %d to %d in %.0f s, %d kills, %d times down, helped %.0f s, upstairs %.0f s, on ladders %.0f s, fell %d times | words in a fight, usual and most:", map.c_str(), (unsigned long long)seed, players, players > 1 ? "s" : "", 1080 * shape, 100 * size, wave, s->wave.number, s->time, s->players[0].kills, s->players[0].downs, helped, upstairs, climbed * TICK, fell); for (int k = 0; k < HUD_STYLES; k++) std::printf(" %.0f/%d", look[k].sum / std::max(1, look[k].frames), look[k].words); std::printf("\n");
    for (int k = 0; k < HUD_CALM; k++) { checks++;      // "left in store" and "more in the back" belong to the look of "Price tags"
        if (look[k].words > (k == 4 ? 37 : 34)) { failed++; std::printf("FAILED %-22s %d words at once after %.0f s: %s\n", hud_style_name(k), look[k].words, look[k].words_at, look[k].all.c_str()); } }
}
int main(int argc, char** argv) {
    jobs_init(4); log_set_level(LogLevel::Error); if (!vfs_init(BF_DEV_DATA_DIR, nullptr)) return 1; ui_tex_exists = [](const std::string& n) { return std::filesystem::exists(loose(n)); }; if (!ui_init()) return 1; if (!map_load("store", MAP) && !map_make_test(MAP)) return 1;
    if (argc > 1 && *argv[1]) { out_dir = argv[1]; std::filesystem::create_directories(out_dir); }
    auto arg = [&](int i, f64 other) { return argc > i ? std::atof(argv[i]) : other; };
    if (argc > 2) evening((u64)arg(3, 1), (int)arg(5, 2), (int)arg(4, 1), (f32)arg(2, 120), (f32)arg(6, 16.0 / 9), (f32)arg(7, 1), argc > 8 ? argv[8] : "store");
    else { struct E { int players, wave; f32 shape, size = 1; const char* map = "store"; }; const E e[] = {{2, 1, 16 / 9.f}, {2, 5, 16 / 10.f}, {3, 7, 4 / 3.f}, {2, 9, 21 / 9.f}, {4, 10, 16 / 9.f}, {1, 14, 32 / 9.f}, {2, 15, 5 / 4.f}, {2, 6, 16 / 9.f, 1.3f}, {3, 12, 16 / 10.f, 1.2f}, {2, 3, 16 / 9.f, .75f},
        {2, 1, 16 / 9.f, 1, "carrier"}, {2, 6, 5 / 4.f, 1, "carrier"}, {3, 9, 21 / 9.f, 1, "carrier"}, {4, 12, 16 / 10.f, 1.3f, "carrier"}, {2, 15, 32 / 9.f, 1, "carrier"}, {2, 4, 16 / 9.f, .75f, "carrier"}}; u64 seed = 3; for (const E& q : e) evening(seed++, q.players, q.wave, 120, q.shape, q.size, q.map); }
    for (auto& s : ui_cut) std::printf("cut: '%s'\n", s.c_str());
    std::printf("%d checks, %d failed\n", checks, failed); jobs_shutdown(); return failed ? 1 : 0;
}
