// Black Friday - the terminals in the store: rules, what they have in common, and the frame around every screen.
// The host decides about every purchase. The screens only ask, and say beforehand why something would be refused.
#include "ui/shop.h"
#include "ui/places.h"
#include "ui/words.h"
namespace bf {
std::vector<ShopItem> (*shop_list)(ShopKind, const WeaponSlot (&)[2], int, int, bool) = shop_items;
ShopState* shop_create() { return new ShopState; }
void shop_destroy(ShopState* st) { delete st; }
void shop_open(ShopState* st, ShopKind k, int index) {
    if (!st) return;
    *st = ShopState{}; st->open = true; st->kind = k; st->at = index;
}
void shop_close(ShopState* st) { if (!st || !st->open) return; st->open = false; ui_env().backs++; }
bool shop_is_open(const ShopState* st) { return st && st->open; }

// ---- answers of the simulation ----
void shop_event(ShopState* st, const SimEvent& e, int me) {
    if (!st || !st->open || e.a != me) return;
    auto say = [&](std::string t, bool good) { st->note = std::move(t); st->good = good; st->note_t = 0; st->wait = 0; };
    switch (e.type) {
    case Ev::Denied: st->pulled = false; if (*deny_text((Deny)e.b)) say(deny_text((Deny)e.b), false); break;
    case Ev::Purchase: switch ((ItemKind)e.b) {
        case ItemKind::Weapon: if (e.c < (u32)WeaponId::COUNT) { say(strf("%s bought", weapon_kind((WeaponId)e.c)), true); st->fresh = (WeaponId)e.c; st->fresh_t = 0; st->pick = st->armed = 0; } break;
        case ItemKind::Ammo: case ItemKind::AmmoAll: say(st->partly ? strf("Ammo for %s", money_text((i64)e.f).c_str()) : std::string("All ammo filled up"), true); break; case ItemKind::Smoke: say("Smoke bomb added. Press {smoke} to throw it", true); break; case ItemKind::Sentry: say("Sentry gun added. Press {sentry} to place it", true); break;
        case ItemKind::Attachment: for (auto& a : ATTACHMENTS) if (a.bit == e.c) say(strf("%s mounted", a.name), true); break;
        case ItemKind::Frag: say("Sticky grenade added", true); break; case ItemKind::Claymore: say("Claymore added", true); break; case ItemKind::Plate: say("Armor plate added", true); break; case ItemKind::Medkit: say("Medkit added", true); break; case ItemKind::SelfRevive: say("Second Wind is ready", true); break;
        case ItemKind::Callin: if (e.c < (u32)CallinId::COUNT) say(strf("%s is ready", CALLINS[e.c].name), true); break;
        case ItemKind::SendCash: say(strf("%s sent", money_text(e.c).c_str()), true); st->slip.push_back({"Money sent", -(i32)e.c}); st->slip_t = 0; break;
        default: break; } break;
    case Ev::Sold: if (e.b >= 0 && e.b < (int)WeaponId::COUNT) { say(strf("Sold for %s", money_text(e.c).c_str()), true); st->slip.push_back({weapon_kind((WeaponId)e.b), (i32)e.c}); st->slip_t = 0; } break;
    case Ev::Money: if ((Pay)e.b == Pay::Gift && (i32)e.c > 0) { st->slip.push_back({"Money received", (i32)e.c}); st->slip_t = 0; } break;
    case Ev::Tuned: st->tuned_t = 0; say(strf("Tune-Up %s done", tier_name((int)e.c)), true); break;
    case Ev::ClawResult: st->prize = {(WeaponId)std::clamp<int>(e.b, 0, (int)WeaponId::COUNT - 1), (u8)(e.c >> 16), (u16)(e.c & 0xffff)}; st->claw_t = 0; st->pulled = false; st->wait = 0; break;
    default: break;
    }
}

// ---- rules, in the order the simulation checks them ----
std::string Shop::refuse(const ShopItem& it) const {
    auto has = [&](int id) { return (int)p.weapons[0].id == id || (int)p.weapons[1].id == id; };
    switch (it.kind) {
    case ItemKind::Weapon: if (has(it.arg)) return "You have this gun"; break;
    case ItemKind::Ammo: if (gun.mag >= weapon_mag_size(gun) && gun.reserve >= weapon_reserve_max(gun)) return "Ammo is full"; break;
    case ItemKind::AmmoAll: if (it.price <= 0) return "Ammo is full"; break; case ItemKind::Sentry: if (p.sentries >= s.caps.of(Cap::Turrets)) return "You can't carry more"; break; case ItemKind::Smoke: if (p.smokes >= s.caps.of(Cap::Smokes)) return "You can't carry more"; break;
    case ItemKind::Attachment: if (gun.attach & it.arg) return "Already on your gun"; break;
    case ItemKind::Frag: if (p.frags >= s.caps.of(Cap::Frags)) return "You can't carry more"; break;
    case ItemKind::Claymore: if (p.claymores >= s.caps.of(Cap::Claymores)) return "You can't carry more"; break;
    case ItemKind::Plate: if (p.plate_hp >= PLATE_HP * MAX_PLATES) return "Your armor is full"; break;
    case ItemKind::Medkit: if (p.medkits >= MAX_MEDKITS) return "You can't carry more"; break;
    case ItemKind::Callin: if (p.callins[0] != CallinId::None && p.callins[1] != CallinId::None) return "Both slots are full"; break;
    case ItemKind::SelfRevive: if (p.second_wind) return "You have it already"; break;
    case ItemKind::TuneUp: if (gun.tier >= 3) return "This gun is fully tuned"; break;
    case ItemKind::SellWeapon: if (p.weapons[0].id == WeaponId::None || p.weapons[1].id == WeaponId::None) return "It's your only gun"; return "";
    case ItemKind::SendCash: if (!mates()) return "Nobody else is here"; break;
    case ItemKind::ClawPull: if (st.pulled || st.claw_t < CLAW_SHOW_S) return "Wait for your prize"; break;
    default: break;
    }
    const int due = it.kind == ItemKind::AmmoAll ? std::min(it.price, AMMO_LEAST) : it.price; return p.money < due ? strf("You need %s more", money_text((i64)due - p.money).c_str()) : std::string{};
}
void Shop::buy(const ShopItem& it, int arg, int target) {
    if (st.wait > 0 || ask) return;
    if (auto why = refuse(it); !why.empty()) { say(why, false); return; }
    out = Request{}; out.kind = Request::Buy; out.shop = (u8)st.kind; out.item_kind = (u8)it.kind; out.arg = (u16)(arg >= 0 ? arg : it.arg); out.target = (i16)(target > -2 ? target : st.at); out.slot = (u8)st.slot; ask = true; st.wait = .35f; st.partly = partly(it); if (it.kind == ItemKind::ClawPull) st.pulled = true;
}


// ---- both guns at one counter ----
bool Shop::key(std::string_view action) const { return std::any_of(g.in.keys_pressed.begin(), g.in.keys_pressed.end(), [&](int k) { return (k < KEY_MOUSE || (code_is_pad(k) && ui_env().pad)) && key_is(cfg, action, k); }); }
std::string Shop::cap(std::string_view action) const { const int k = key_for(cfg, action); return !k || k >= PAD_LONG ? std::string{} : key_label(k); }
void choose_gun(Shop& c) {
    ShopState& st = c.st; const auto& in = c.g.in.keys_pressed; auto typed = [&](int k) { return std::find(in.begin(), in.end(), k) != in.end(); }; const int was = st.slot;
    if (typed(30) || c.key("weapon1")) c.choose(0); else if (typed(31) || c.key("weapon2")) c.choose(1); else if (ui_env().pad && c.key("weapon_next")) c.choose(st.slot ^ 1);      // the figures always work, whatever the player has put his guns on
    st.notch_t += c.dt; if (c.g.in.wheel != 0 && !ui_env().pad) { if (st.notch_t > .12f) c.choose(st.slot ^ 1); st.notch_t = 0; }       // a quick turn of the wheel is one step, not five. The right stick of the controller is no wheel here
    if (st.slot != was) ui_env().moves++;
}
f32 gun_key(UiDrawList& d, vec2 at, const Shop& c, int slot, f32 h, bool on) {
    if (ui_env().pad) { if (on) { icon(d, "check", around(at, h * .8f, h * .8f), pal::amber); return h; } if (const std::string k = c.cap("weapon_next"); !k.empty()) return key_cap(d, at, k, h); return h; }
    const std::string k = key_label(key_for(c.cfg, slot ? "weapon2" : "weapon1")); return key_cap(d, at, k, h, on ? pal::amber : rgba(0xE9ECEA));
}

// ---- pieces shared by the machines ----
void shell(UiDrawList& d, Rect r, f32 radius, Color top, Color bottom) {
    soft_box(d, {r.x + 10, r.y + 26, r.w - 20, r.h - 16}, 90, rgba(0x000000, .75f)); ui_round(d, inset(r, -2), radius + 2, rgba(0x050606)); f32 h = r.h * .5f + radius;
    ui_round(d, {r.x, r.y, r.w, h}, radius, top); ui_round(d, {r.x, r.y + r.h - h, r.w, h}, radius, bottom); grad_v(d, {r.x, r.y + radius, r.w, r.h - 2 * radius}, top, bottom);
    ui_rect(d, {r.x + radius, r.y + 1, r.w - 2 * radius, 1.5f}, rgba(0xffffff, .22f)); ui_rect(d, {r.x + radius, r.y + r.h - 3, r.w - 2 * radius, 2}, rgba(0x000000, .35f)); 
    auto side = [&](f32 x0, f32 x1, Color k) { const f32 y0 = r.y + radius * .7f, y1 = r.y + r.h - radius * .7f, y[4] = {y0, y0 + 70, y1 - 70, y1}; vec2 a[4], b[4]; Color ca[4], cb[4]; for (int i = 0; i < 4; i++) { a[i] = {x0, y[i]}; b[i] = {x1, y[i]}; ca[i] = fade(k, i == 1 || i == 2 ? 1.f : 0.f); cb[i] = fade(k, 0); } strip(d, a, b, ca, cb); }; side(r.x, r.x + 9, rgba(0xffffff, .10f)); side(r.x + r.w, r.x + r.w - 12, rgba(0, .20f));
}
void screw(UiDrawList& d, vec2 c, f32 r, f32 turn, Color metal) {
    ui_round(d, around(c, 2 * r + 4, 2 * r + 4), r + 2, rgba(0x000000, .45f)); ui_round(d, around(c, 2 * r, 2 * r), r, metal); soft_dot(d, c - vec2{r * .3f, r * .35f}, r * .8f, rgba(0xffffff, .35f));
    for (int i = 0; i < 2; i++) { vec2 v{std::cos(turn + i * PI * .5f), std::sin(turn + i * PI * .5f)}; ui_line(d, c - v * (r * .62f), c + v * (r * .62f), r * .30f, rgba(0x1A1D1C, .9f)); }
}
void led(UiDrawList& d, vec2 c, f32 r, Color k, f32 on) { if (on > .05f) soft_dot(d, c, r * 4.2f, fade(k, .45f * on)); ui_round(d, around(c, 2 * r + 3, 2 * r + 3), r + 1.5f, rgba(0, .55f)); ui_round(d, around(c, 2 * r, 2 * r), r, mix(rgba(0x262A28), k, .15f + .85f * on)); ui_round(d, around(c - vec2{r * .25f, r * .3f}, r * .6f, r * .6f), r * .3f, rgba(0xffffff, .25f + .45f * on)); }
void glare(UiDrawList& d, Rect r, f32 k) {
    ClipTo clip(d, r); const f32 e = 46; grad_v(d, {r.x, r.y, r.w, e}, rgba(0, .34f * k), rgba(0, 0)); grad_v(d, {r.x, r.y + r.h - e, r.w, e}, rgba(0, 0), rgba(0, .34f * k)); grad_h(d, {r.x, r.y, e, r.h}, rgba(0, .26f * k), rgba(0, 0)); grad_h(d, {r.x + r.w - e, r.y, e, r.h}, rgba(0, 0), rgba(0, .26f * k));
    const vec2 a[2] = {{r.x + r.w * .66f, r.y}, {r.x + r.w * .40f, r.y + r.h}}, b[2] = {{r.x + r.w * .93f, r.y}, {r.x + r.w * .67f, r.y + r.h}}; const Color ca[2] = {rgba(0xffffff, .050f * k), rgba(0xffffff, 0)}, cb[2] = {rgba(0xffffff, .016f * k), rgba(0xffffff, 0)}; strip(d, a, b, ca, cb);
}
f32 price(Shop& c, const ShopItem& it, vec2 at, f32 size, Color ok, Color no, Color old) {
    bool free = it.price < 0; std::string s = free ? "+" + money_text(-it.price) : money_text(it.price); bool can = free || c.p.money >= it.price; f32 w = text_mid(c.d, tn(Font::Bold, size, can ? ok : no, 1), at, s);
    if (int was = c.before(it)) { TextStyle t = tn(Font::Regular, size * .70f, old, 1); std::string q = money_text(was); f32 x = at.x - w - size * .5f, l = text_mid(c.d, t, {x, at.y + size * .05f}, q); ui_line(c.d, {x - l - 2, at.y + size * .12f}, {x + 2, at.y - size * .02f}, 1.8f, old); w += l + size * .5f; }
    return w;
}
// What a gun is comes first everywhere ("Assault rifle"), the joke name on its price tag only where there is room: nobody could tell from "Express Lane" that it is a submachine gun.
std::string gun_name(const WeaponSlot& w) { std::string s = weapon_kind(w.id); if (w.tier) s += std::string(" ") + tier_name(w.tier); return s; }
std::string your_gun(const WeaponSlot& w) { std::string s = gun_name(w); if (!s.empty()) s[0] = (char)std::tolower((unsigned char)s[0]); return s; }      // in the middle of a sentence
std::string purse(const Shop& c) { return money_text(c.st.money == (f32)c.p.money ? c.p.money : (int)std::lround(c.st.money / 10.f) * 10); }
void change_row(Shop& c, Rect r, std::string_view label, f32 now, f32 then, std::string_view a, std::string_view b, Color ink, Color quiet, Color track, Color fill) {
    f32 y = r.y + r.h * .36f; text_mid(c.d, ts(Font::Medium, 22, quiet), {r.x, y}, label); TextStyle t = tn(Font::Bold, 24, ink, 1); f32 w = text_mid(c.d, t, {r.x + r.w, y}, b); f32 x = r.x + r.w - w - 34; if (!a.empty()) { icon(c.d, "chevron", around({x + 16, y}, 15, 15), quiet, 0, PI * .5f); text_mid(c.d, t.c(quiet), {x, y}, a); }
    Rect m{r.x, r.y + r.h - 8, r.w, 6}; ui_rect(c.d, m, track); ui_rect(c.d, {m.x, m.y, m.w * sat(then), m.h}, fade(fill, .55f)); ui_rect(c.d, {m.x, m.y, m.w * sat(now), m.h}, fill);
}
void note_line(Shop& c, vec2 center, f32 size, Color good, Color bad) {
    f32 a = smooth01(c.st.note_t / .1f) * (1 - smooth01((c.st.note_t - 2.4f) / .5f)); if (a < .02f || c.st.note.empty()) return;
    f32 shake = c.st.good ? 0.f : std::sin(c.st.note_t * 46) * 7 * std::exp(-c.st.note_t * 9); TextStyle t = ts(Font::Medium, size, fade(c.st.good ? good : bad, a), 0); f32 w = text_w(t, c.st.note) + size * 1.4f; icon(c.d, c.st.good ? "check" : "cross", around({center.x - w * .5f + size * .4f + shake, center.y}, size * .85f, size * .85f), t.color); text_mid(c.d, t, {center.x + size * .7f + shake, center.y}, c.st.note);
}

// ---- the frame of a visit: power, clock, keys, and closing ----
static void no_power(Shop& c) {                             // the screen went dark while somebody was standing in front of it
    UiDrawList& d = c.d; f32 X = d.width * .5f; Rect r = around({X, 530}, 820, 300); shell(d, r, 14, rgba(0x2A2E30), rgba(0x15181A)); Rect q = inset(r, 26); ui_rect(d, q, rgba(0x050607)); int z = c.st.at >= 0 && c.st.at < (int)c.s.interacts.size() ? c.s.interacts[c.st.at].zone : -1, k = z >= 0 ? area_circuit(c.s, (Zone)z, c.s.interacts[c.st.at].pos.y) : NO_CIRCUIT;
    icon(d, "bolt", around({X, 460}, 58, 58), pal::amber); text_mid(d, ts(Font::Bold, 36, pal::white, 0), {X, 530}, "No power here"); text_mid(d, ts(Font::Medium, 24, pal::soft, 0), {X, 578}, k < CIRCUITS ? Str("Reset the %s breaker first.", places(c.s).panel[k].c_str()) : Str("Try again in a moment.")); glare(d, q);
}
bool shop_draw(ShopState* st, const Sim& s, int me, const UiInput& input, f32 dt, UiDrawList& d, Request& out, const Settings* cfg) {
    if (!st || !st->open || me < 0 || me >= SIM_PLAYERS) return false;
    const Player& p = s.players[me]; if (!p.can_fight()) { shop_close(st); return false; }      // no shopping on the floor
    if (cfg && st->note.find('{') != std::string::npos) st->note = with_keys(st->note.c_str(), *cfg);
    f32 step = clampf(dt, 0, .1f); st->time += step; st->note_t += step; st->wait -= step; st->tuned_t += step; st->claw_t += step; st->slip_t += step; st->fresh_t += step; st->armed_t += step; st->k = damp(st->k, 1, 16, step); if (st->money < 0) st->money = (f32)p.money; st->money += ((f32)p.money - st->money) * (1.f - std::exp(-11.f * step)); if (std::fabs(st->money - (f32)p.money) < 1.f) st->money = (f32)p.money;
    // which of the two guns this is about: the one in the hands first, then the one the player chooses, and a new one as soon as it has arrived
    if (st->slot < 0) st->slot = p.weapons[p.cur & 1].id == WeaponId::None && p.weapons[(p.cur & 1) ^ 1].id != WeaponId::None ? (p.cur & 1) ^ 1 : p.cur & 1;
    if (st->fresh != WeaponId::None) { for (int i = 0; i < 2; i++) if (p.weapons[i].id == st->fresh) { st->slot = i; st->fresh = WeaponId::None; st->bought |= (u8)(1 << i); st->chosen = false; } if (st->fresh_t > 2) st->fresh = WeaponId::None; }
    static const Settings USUAL; const Settings& keys = cfg ? *cfg : USUAL; set_scale(d); d.px = std::max(.25f, d.px); dim_screen(d, .74f * st->k); const f32 X = d.width * .5f;
    static constexpr f32 WIDE[7] = {1640, 1520, 1460, 1500, 1160, 1240, 1440}; static_assert((int)ShopKind::Gun == 0 && (int)ShopKind::Tech == 1 && (int)ShopKind::Armor == 2 && (int)ShopKind::TuneUp == 3 && (int)ShopKind::Atm == 4 && (int)ShopKind::Claw == 5 && (int)ShopKind::Service == 6);
    const f32 fit = std::min(1.f, d.width / (WIDE[(int)st->kind] + 48)); UiInput in = input; in.mouse = vec2{X, 540} + (in.mouse - vec2{X, 540}) * (1 / fit);      // on a narrow screen the whole machine gets smaller
    Group all(d); gui_begin(st->g, d, in, step);
    { Shop c{*st, s, me, p, keys, p.weapons[st->slot], d, st->g, step, out, false, {}, {}}; choose_gun(c); }
    Shop c{*st, s, me, p, keys, p.weapons[st->slot], d, st->g, step, out, false, shop_list(st->kind, p.weapons, st->slot, s.wave.number, s.wave.flash_sale), shop_list(st->kind, p.weapons, st->slot, s.wave.number, false)};
    const bool power = st->at < 0 || st->at >= (int)s.interacts.size() || s.interacts[st->at].available;
    if (!power) no_power(c);
    else switch (st->kind) { case ShopKind::Gun: gun_laptop(c); break; case ShopKind::Tech: tech_laptop(c); break; case ShopKind::Armor: pharmacy(c); break; case ShopKind::Service: service_desk(c); break; case ShopKind::TuneUp: tune_bench(c); break; case ShopKind::Atm: atm(c); break; case ShopKind::Claw: prize_claw(c); break; }
    // how much time is left, because the HUD is out of sight here
    TextStyle a = tn(Font::Medium, 30, pal::white, -1, .8f), b = ts(Font::Medium, 24, pal::soft, -1, .8f); std::string t0, t1; if (s.wave.phase == Phase::Prep) { t0 = clock_text(s.wave.timer); t1 = says("until wave %d", s.wave.number); if (s.wave.timer <= 10) a.color = pal::amber; } else if (s.wave.phase == Phase::Fight) { t0 = says("Wave %d", s.wave.number); t1 = says("%d left", s.wave.to_spawn + s.wave.alive); a.color = pal::wave; }
    if (!t0.empty()) { f32 w = text_w(a, t0) + 14 + text_w(b, t1); text_mid(d, a, {X - w * .5f, 44}, t0); text_mid(d, b, {X + w * .5f - text_w(b, t1), 45}, t1); }
    // keys: what to press here
    struct Hint { std::string key; const char* text; }; std::vector<Hint> hint{{"Arrows", "Choose"}, {"Enter", "Select"}, {"Esc", ui_env().pad && st->sending ? "Back" : "Close"}}; if (const std::string k = ui_env().pad ? c.cap("weapon_next") : "Middle mouse"; power && !k.empty() && (st->kind == ShopKind::Gun || st->kind == ShopKind::TuneUp || (ui_env().pad && (st->kind == ShopKind::Atm || st->kind == ShopKind::Claw) && c.two()))) hint.insert(hint.begin(), {k, "Change gun"});
    TextStyle t = ts(Font::Medium, 21, pal::soft, -1, .8f); f32 w = -34; for (auto& h : hint) w += hint_cap(nullptr, {}, h.key, 25) + 10 + text_w(t, h.text) + 34; f32 x = X - w * .5f, y = 1046; for (auto& h : hint) { f32 kw = hint_cap(&d, {x, y}, h.key, 25); text_mid(d, t, {x + kw + 10, y}, h.text); x += kw + 44 + text_w(t, h.text); }
    ui_cover = st->k; gui_ring(st->g); st->g.end(); all.end({X, 540}, (.97f + .03f * st->k) * fit, {0, 18 * (1 - st->k)}, st->k); if (in.back && ui_env().pad && st->sending) { st->sending = false; st->g.focus_on(ID("right", 0)); ui_env().backs++; } else if (in.back) shop_close(st); return c.ask;
}
} // namespace bf
