// Black Friday - the keys on the screen (a wish of the players: "everybody's a little bit confused about what their buttons do").
// In a break: a quiet list at the right edge with every key that is good for something right now. In a fight: only a key that helps this second, two at most, at the same place.
// Whoever has just used a key is left alone with it for a minute, and a key somebody used five times without being told (Settings::used) is never shown in a fight again.
// Settings::show_hints: 0 never, 1 like this, 2 the whole list in the fight as well, and the line that helps lights up.
#include "ui/hud_style.h"
namespace bf {
namespace {
constexpr f32 EDGE = 40, REST_USED = 60, REST_IGNORED = 20, PATIENCE = 8, SEEN = .12f;      // seconds without a hint after he used the key, after he did not want it, and how long one stays. SEEN: from here on a line that comes or goes can be seen
enum Id { SPRINT, AIM, LIGHT, KNIFE, GRENADE, SMOKE, SENTRY, CROUCH, MEDKIT, TALK, CALLINS, HELP, SLIDE, LETGO, LEAN, ALL, ROWS }; static_assert(ROWS == HudState::KEY_ROWS);
constexpr struct { const char *keys, *rest, *fight; KeyHint hint; } ROW[ROWS] = {          // rest: what the line says in a break, fight: what it says when it helps. The order never changes
    {"sprint", nullptr, "Sprint", KeyHint::Sprint}, {"aim", nullptr, "Aim", KeyHint::Aim}, {"light", "Flashlight", "Flashlight", KeyHint::Light}, {"aim*2 melee", "Knife", "Knife", KeyHint::Knife}, {"frag", "Grenade", "Grenade", KeyHint::Grenade}, {"smoke", "Smoke bomb", nullptr, KeyHint::COUNT}, {"sentry", "Sentry gun", nullptr, KeyHint::COUNT}, {"crouch", "Crouch", "Shield up", KeyHint::Shield},
    {"medkit", "Medkit", nullptr, KeyHint::Heal}, {"radio", "Talk", nullptr, KeyHint::COUNT}, {"callin_q callin_e", "Call-ins", nullptr, KeyHint::COUNT}, {"use", nullptr, "Hold to help", KeyHint::Help}, {"crouch", nullptr, "Hold to slide down", KeyHint::Ladder}, {"jump", nullptr, "Let go", KeyHint::Ladder}, {"callin_q callin_e", nullptr, "Lean", KeyHint::Lean}, {"hints", "All keys", nullptr, KeyHint::COUNT}};
constexpr int FIRST[] = {KNIFE, CROUCH, HELP, LEAN, GRENADE, LIGHT, AIM, SPRINT};               // what matters most when more than two would help

bool knows(const Ctx& c, KeyHint k) { return k == KeyHint::COUNT || c.cfg.used[(int)k] + c.h.fresh[(int)k] >= HINT_ENOUGH; }
int row_of(KeyHint k) { for (int i = 0; i < ROWS; i++) if (ROW[i].hint == k) return i; return 0; }
const char* keys_of(const Player& p, int i) { return i == CALLINS && p.callins[1] == CallinId::None ? "callin_q" : i == CALLINS && p.callins[0] == CallinId::None ? "callin_e" : ROW[i].keys; }

// A corner he could look round: something right in front of his nose that ends within reach of his head.
bool at_corner(const Ctx& c) {
    const Player& p = c.p; if (!p.can_fight() || !p.body.grounded) return false; const vec3 eye = p.body.pos + vec3{0, p.eye, 0}, ahead{-std::sin(p.yaw), 0, -std::cos(p.yaw)}, right{std::cos(p.yaw), 0, -std::sin(p.yaw)}; if (!c.s.world.ray(eye, ahead, 1.8f).hit) return false;
    for (const f32 side : {-1.f, 1.f}) if (!c.s.world.ray(eye, right * side, LEAN_M + .17f, COL_BLOCKS_MOVE).hit && !c.s.world.ray(eye + right * (side * LEAN_M), ahead, 6.f).hit) return true;
    return false;
}
struct Around { f32 foe = 1e9f; int bunch = 0, seen = 0; };                                // the nearest enemy he could reach with the knife, and how many stand close together where a grenade can get
Around look_around(const Ctx& c) {
    Around o; const Player& p = c.p; const vec3 me = p.body.pos, ahead{-std::sin(p.yaw), 0, -std::cos(p.yaw)}; vec3 at[MAX_ENEMIES]; int n = 0;
    for (auto& e : c.s.enemies) if (e.hostile() && e.flags & EF_SEEN) { const vec3 to = e.pos - me; const f32 d = std::sqrt(to.x * to.x + to.z * to.z), front = d > .3f ? (to.x * ahead.x + to.z * ahead.z) / d : 1.f; o.seen++; if (std::fabs(to.y) < 2.f && front > .25f) o.foe = std::min(o.foe, d); if (d > 6 && d < 28 && front > .7f) at[n++] = e.pos; }
    for (int i = 0; i < n; i++) { int k = 0; for (int j = 0; j < n; j++) k += dist_xz(at[i], at[j]) < 4.f; o.bunch = std::max(o.bunch, k); }
    return o;
}
}
void keys_event(HudState& h, const SimEvent& e, const Sim& s, int me) {
    const Player& p = s.players[me]; const vec3 ahead{-std::sin(p.yaw), 0, -std::cos(p.yaw)}, eye = p.eye_pos(); auto from_front = [&](vec3 q) { const vec3 to = q - eye; const f32 d = std::sqrt(to.x * to.x + to.z * to.z); return d > .5f && (to.x * ahead.x + to.z * ahead.z) / d > .5f; };
    if (e.type == Ev::DogBite && e.b == me) h.bite_t = 0;
    if (e.type == Ev::PlayerHurt && e.a == me && from_front(e.pos)) h.front_t = 0;
    if (e.type == Ev::EnemyShot) { const f32 t = dot(eye - e.pos, e.dir); if (t > 1 && t < e.f + 2 && length2(e.pos + e.dir * t - eye) < 1.2f * 1.2f && from_front(e.pos)) h.front_t = 0; }      // it only just missed him
}
bool key_helps(const Ctx& c, KeyHint k) { return c.cfg.show_hints && (c.cfg.show_hints > 1 || !knows(c, k)) && c.h.key[row_of(k)].rest <= 0; }

void keys(Ctx& c, bool prompt) {
    HudState& h = c.h; const Player& p = c.p; const WaveState& w = c.s.wave; const int mode = c.cfg.show_hints; const bool fight = w.phase == Phase::Fight, up = p.can_fight(); h.bite_t += c.dt; h.front_t += c.dt;
    // what he does by himself. The flashlight counts when he presses the key, not when it comes on by itself in the dark
    const f32 speed = std::sqrt(p.body.vel.x * p.body.vel.x + p.body.vel.z * p.body.vel.z); const UiRadio& air = ui_env().radio;
    const bool uses[ROWS] = {speed > 5.4f, p.ads > .8f, h.light_key, p.act == Act::Melee, p.act == Act::Throw, p.act == Act::ThrowSmoke, p.act == Act::PlaceSentry, p.shield > 0 ? shield_up(p) : p.stance == Stance::Crouch, p.act == Act::Medkit, air.mine, p.marking, p.reviving >= 0, false, false, std::fabs(p.lean) > .6f, h.hints};
    // what would help this second
    h.dark_s = zone_light_level(c.s, p.body.pos) < .30f ? h.dark_s + c.dt : 0; bool helps[ROWS] = {};
    if (fight && up && p.reviving < 0 && !p.marking) {
        const Around o = look_around(c); const bool novice = best_anywhere(c.cfg) < 4 && w.number <= 4;
        helps[KNIFE] = o.foe < 2.6f || h.bite_t < 1.5f; helps[GRENADE] = p.frags > 0 && o.bunch >= 4; helps[CROUCH] = p.shield > 0 && !shield_up(p) && h.front_t < 1.2f; helps[LIGHT] = h.dark_s > 1.2f && !p.flashlight; helps[MEDKIT] = p.medkits > 0 && p.health <= 60; helps[AIM] = novice && o.seen > 0 && o.foe > 6; helps[SPRINT] = novice; helps[LEAN] = p.ads > .6f && !knows(c, KeyHint::Lean) && at_corner(c);
        for (int i = 0; i < SIM_PLAYERS; i++) { const Player& q = c.s.players[i]; bool held = false; for (auto& r : c.s.players) held |= r.active && r.reviving == i; if (i != c.me && q.active && q.stance == Stance::Downed && !held && dist(q.body.pos, p.body.pos) < 10) helps[HELP] = true; } }
    // on a ladder: how to slide down and how to let go, the first few times, and nothing else. A ladder counts when he gets on it
    const bool climbs = up && p.stance == Stance::Climb; if (climbs && !h.climbs) { h.ladder_told = mode && (mode > 1 || !knows(c, KeyHint::Ladder)); h.fresh[(int)KeyHint::Ladder] = (u8)std::min(250, h.fresh[(int)KeyHint::Ladder] + 1); } h.climbs = climbs; const bool ladder = climbs && h.ladder_told; if (climbs) for (int i = 0; i < ROWS; i++) helps[i] = helps[i] && i == LIGHT && !ladder; if (ladder) helps[SLIDE] = helps[LETGO] = true;      // both hands are busy up there: no knife, no grenade, no medkit
    // hints come one after the other: two at most, the important ones first, and none changes places
    int on = 0; for (int i = 0; i < ROWS; i++) { auto& r = h.key[i]; const int k = (int)ROW[i].hint; r.fit = helps[i] ? 0 : r.fit + c.dt; r.rest = std::max(0.f, r.rest - c.dt);
        if (uses[i] && !r.was) { if (r.k < .1f && fight && k < (int)KeyHint::COUNT) h.fresh[k] = (u8)std::min(250, h.fresh[k] + 1); if (r.on || helps[i] || i == LIGHT) r.rest = i == AIM || i == SPRINT ? 600.f : REST_USED; r.on = false; } r.was = uses[i];
        if (i == SLIDE || i == LETGO) { r.on = ladder; r.seen = r.rest = 0; } else if (ladder || (climbs && i != LIGHT)) r.on = false;
        else if (r.on) { r.seen += c.dt; if (r.seen > PATIENCE) { r.on = false; r.rest = REST_IGNORED; } else if (!fight || !up || r.fit > 1.2f) r.on = false; } on += r.on; }
    for (int i : FIRST) if (auto& r = h.key[i]; on < 2 && !r.on && helps[i] && r.rest <= 0 && mode && (mode > 1 || !knows(c, ROW[i].hint))) { r.on = true; r.seen = 0; on++; }
    // the lines: a break and a fight look different, so everything fades out before one becomes the other. full: the screen says enough already, a hint would be one thing too many. "Everything" always does, but on a ladder nobody can guess the keys
    const bool list = mode && !ladder && (w.phase == Phase::Prep || (mode > 1 && fight)), full = fight && mode < 2 && !(ladder && c.cfg.hud_style >= HUD_CALM) && (h.groups > 8 || ui_words > 20), free = mode && up && !prompt && !h.hints && !h.tab && !full && (list || fight || ladder); f32 most = 0; for (auto& r : h.key) most = std::max(most, r.k); if (most < .04f) h.listing = list;
    const bool calm = h.listing, same = calm == list; const bool there[ROWS] = {false, false, true, true, p.frags > 0, p.smokes > 0, p.sentries > 0, true, p.medkits > 0, c.cfg.radio && air.here, p.callins[0] != CallinId::None || p.callins[1] != CallinId::None, calm && h.key[HELP].on, false, false, false, true};
    const f32 cap = calm ? 26.f : 31.f, pitch = calm ? 39.f : 46.f; const TextStyle t = tx(Font::Medium, calm ? 24.f : 29.f, pal::white, -1, .8f); const bool long_use = key_for(c.cfg, "use") >= PAD_LONG; auto label = [&](int i) { return i == HELP && long_use ? "Help up" : i == CROUCH && p.shield > 0 && calm ? "Crouch, shield up" : calm && ROW[i].rest ? ROW[i].rest : ROW[i].fight; };
    bool want[ROWS]; int n = 0; f32 tw = 0; for (int i = 0; i < ROWS; i++) { want[i] = free && same && (calm ? there[i] : h.key[i].on); n += want[i]; if ((want[i] || h.key[i].k > .05f) && (calm ? ROW[i].rest || i == HELP : ROW[i].fight != nullptr)) tw = std::max(tw, text_w(t, label(i))); }      /* a longer line that is just fading out still needs its room */
    if (n) { const f32 to = c.W - EDGE - tw; h.key_x = most < .04f ? to : damp(h.key_x, to, 14, c.dt); } f32 y = c.H * .5f - (n - 1) * pitch * .5f + (ladder && c.cfg.hud_style == 3 ? c.cfg.hud_info ? 128.f : 82.f : 0.f), to_y[ROWS] = {}; most = 0;      /* "Around the crosshair": a wide key like Space would reach the rounds, so these two lines stand below them, and below the gun on his back where the style shows it, too */
    // a new line comes in when its place is empty: the one that stood there goes first, quickly
    bool held = false;                                      // a line moves up into a place only after the one that was there is gone, and the lines below it wait with it
    for (int i = 0; i < ROWS; i++) if (want[i]) { auto& r = h.key[i]; to_y[i] = y; y += pitch; for (int j = 0; j < ROWS && !held; j++) held = !want[j] && h.key[j].k > .15f && r.k >= SEEN && std::fabs(h.key[j].y - to_y[i]) < pitch * .7f && std::fabs(r.y - to_y[i]) > 2.f; r.y = r.k < SEEN ? to_y[i] : held ? r.y : damp(r.y, to_y[i], 14, c.dt); }
    const bool off = c.cfg.hud_style == 3 && !ladder && std::max(h.key[SLIDE].k, h.key[LETGO].k) > .05f;            // "Around the crosshair": the long lines of the ladder go first, or the next one would begin over the rounds
    for (int i = 0; i < ROWS; i++) { auto& r = h.key[i]; bool go = want[i] && !off, hurry = false; for (int j = 0; j < ROWS; j++) if (const auto& q = h.key[j]; j != i) { if (want[i] && r.k < SEEN && q.k >= SEEN && std::fabs(q.y - r.y) < pitch * .7f) go = false; hurry |= !want[i] && want[j] && std::fabs(to_y[j] - r.y) < pitch * .7f; } r.k = damp(r.k, go ? 1.f : 0.f, go ? calm ? 7.f : 16.f : hurry ? 18.f : 7.f, c.dt); if (!want[i] && r.k < .015f) r.k = 0; r.lit = damp(r.lit, r.on ? 1.f : 0.f, 12, c.dt); most = std::max(most, r.k); }
    if (most < .02f) { h.keys_box = {}; return; }
    f32 x0 = c.W, x1 = 0, y0 = c.H, y1 = 0; for (int i = 0; i < ROWS; i++) if (const auto& r = h.key[i]; r.k > 0 && (calm ? ROW[i].rest || i == HELP : ROW[i].fight != nullptr)) { x0 = std::min(x0, h.key_x - 12 - key_row(nullptr, {}, keys_of(p, i), c.cfg, cap)); x1 = std::max(x1, h.key_x + text_w(t, label(i))); y0 = std::min(y0, r.y - cap * .5f); y1 = std::max(y1, r.y + cap * .5f); }
    h.keys_box = {x0, y0, x1 - x0, y1 - y0}; shade(c.d, h.keys_box, most * (calm ? .8f : 1.f), 46); group(c, most);
    for (int i = 0; i < ROWS; i++) if (const auto& r = h.key[i]; r.k > .02f && (calm ? ROW[i].rest || i == HELP : ROW[i].fight != nullptr)) {
        const f32 a = r.k * (!calm ? 1.f : fight ? lerpf(.55f, 1.f, r.lit) : .86f), in = std::min(calm ? 0.f : 26 * (1 - r.k), c.W - 14 - text_w(t, label(i)) - h.key_x) /* a line longer than the ones before it stands where the column is going to */, kw = key_row(nullptr, {}, keys_of(p, i), c.cfg, cap); if (calm && fight && r.lit > .02f) grad_h(c.d, {x0 - 34, r.y - pitch * .5f, x1 - x0 + 34 + EDGE, pitch}, rgba(0xffffff, 0), rgba(0xffffff, .16f * r.lit * r.k));
        key_row(&c.d, {h.key_x - 12 - kw + in, r.y}, keys_of(p, i), c.cfg, cap, a); text_mid(c.d, t.c(fade(pal::white, a)), {h.key_x + in, r.y}, label(i)); }
}
bool hud_learned(HudState* h, Settings& cfg) {
    bool news = false; if (h) for (int i = 0; i < (int)KeyHint::COUNT; i++) if (h->fresh[i]) { news |= cfg.used[i] < HINT_ENOUGH; cfg.used[i] = (u8)std::min(HINT_ENOUGH, cfg.used[i] + h->fresh[i]); h->fresh[i] = 0; }
    return news;
}
} // namespace bf
