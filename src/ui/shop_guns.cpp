// Black Friday - the gun counter: a rugged field computer that is always about both guns of the player.
// Top left the two guns as cards, joined with the parts that fit the chosen one; below them the stock list, one line for every kind of gun. Top right what everybody comes for: fill up all ammo, grenades, claymores.
// Below that, what the highlighted thing is good for. Nobody has to leave the counter: 1 and 2, the wheel or a click choose a gun, R fills all ammo, the keys for grenades and claymores buy one.
#include "ui/shop.h"
namespace bf {
namespace {
constexpr Color FIELD = rgba(0x0B110F), LINE = rgba(0x9CC8B4, .20f), MINT = rgba(0xB6E3CE), GO = rgba(0x9FE05A), NO = rgba(0xF0786C), CARD = rgba(0xffffff, .045f), LIT = rgba(0xF6CE46, .085f);
constexpr const char* PART_ICON[7] = {"att_reddot", "att_holo", "att_scope", "att_suppressor", "att_grip", "att_mag", "laser"};
constexpr struct { ItemKind kind; const char *act, *name, *ic; Cap cap; } GOODS[4] = {{ItemKind::Frag, "frag", "Grenade", "icon_frag", Cap::Frags}, {ItemKind::Smoke, "smoke", "Smoke bomb", "icon_smoke", Cap::Smokes}, {ItemKind::Claymore, "claymore", "Claymore", "icon_claymore", Cap::Claymores}, {ItemKind::Sentry, "sentry", "Sentry gun", "icon_sentry", Cap::Turrets}};
int most(const Shop& c, int i) { return std::max(1, c.s.caps.of(GOODS[i].cap)); }      // the host decides
int carried(const Player& p, int i) { return i == 0 ? p.frags : i == 1 ? p.smokes : i == 2 ? p.claymores : p.sentries; }
std::string goods_key(const Shop& c, int i) { return GOODS[i].kind == ItemKind::Sentry && !ui_env().pad && !key_for(c.cfg, "sentry") ? std::string("5") : c.cap(GOODS[i].act); }
bool goods_pressed(const Shop& c, int i) { const auto& in = c.g.in.keys_pressed; return GOODS[i].kind == ItemKind::Sentry && !key_for(c.cfg, "sentry") ? std::find(in.begin(), in.end(), 34) != in.end() : c.key(GOODS[i].act); }
int part_index(int bit) { for (int i = 0; i < 7; i++) if (ATTACHMENTS[i].bit == bit) return i; return 0; }
int full_rounds(const WeaponSlot& w) { return weapon_mag_size(w) + weapon_reserve_max(w); }
Color rounds_color(const WeaponSlot& w) { const f32 k = (f32)(w.mag + w.reserve) / std::max(1, full_rounds(w)); return k < .02f ? NO : k < .34f ? pal::amber : pal::white; }

Rect housing(Shop& c) {                                     // rubber corners, screws, grip ribs, status lamps, and the title bar. Returns what is left of the display
    UiDrawList& d = c.d; const f32 X = d.width * .5f; Rect box = around({X, 541}, 1640, 926); shell(d, box, 30, rgba(0x4A5046), rgba(0x262A25));
    for (int i = 0; i < 4; i++) { vec2 q{i & 1 ? box.x + box.w - 58 : box.x - 8, i & 2 ? box.y + box.h - 58 : box.y - 8}; ui_round(d, {q.x, q.y, 66, 66}, 22, rgba(0x15181A)); ui_round(d, {q.x + 2, q.y + 2, 62, 62}, 20, rgba(0x202426)); screw(d, {q.x + 33 + (i & 1 ? 8.f : -8.f), q.y + 33 + (i & 2 ? 8.f : -8.f)}, 8, .5f + i * 1.3f); }
    Rect scr{box.x + 42, box.y + 40, box.w - 84, box.h - 104}; ui_round(d, inset(scr, -13), 12, rgba(0x0A0C0C)); frame(d, inset(scr, -13), 12, 1.5f, rgba(0xffffff, .09f)); f32 by = box.y + box.h - 30; text_mid(d, ts(Font::Display, 17, rgba(0x9AA296, .75f), 0), {X, by}, "HARDCASE 7");
    const Color lamp[3] = {rgba(0x6BE08A), rgba(0x6BE08A), rgba(0xF6CE46)}; const char* sign[3] = {"power", "battery", "signal"}; for (int i = 0; i < 3; i++) { icon(d, sign[i], around({scr.x + 24 + i * 72.f, by}, 17, 17), rgba(0x9AA296, .8f)); led(d, {scr.x + 48 + i * 72.f, by}, 4.5f, lamp[i], i == 2 ? .35f + .65f * (pulse(c.st.time * 2.3, 1.7f) > .4f) : 1); } for (int i = 0; i < 9; i++) ui_round(d, {scr.x + scr.w - 150 + i * 14.f, by - 9, 6, 18}, 3, rgba(0x101211, .8f));
    ui_rect(d, scr, FIELD); { ClipTo clip(d, scr); for (f32 x = scr.x; x < scr.x + scr.w; x += 40) ui_rect(d, {x, scr.y, 1, scr.h}, rgba(0x9CC8B4, .025f)); for (f32 y = scr.y; y < scr.y + scr.h; y += 40) ui_rect(d, {scr.x, y, scr.w, 1}, rgba(0x9CC8B4, .025f)); }
    Rect bar{scr.x, scr.y, scr.w, 62}; const f32 my = bar.y + 31; ui_rect(d, bar, rgba(0x0E5A4A)); grad_v(d, bar, rgba(0xffffff, .07f), rgba(0, .12f)); value_center_logo(d, {bar.x + 22, my}, 40); const f32 lx = bar.x + 22 + value_center_logo_w(40) + 22; ui_rect(d, {lx, bar.y + 15, 1.5f, 32}, rgba(0xffffff, .28f)); text_mid(d, ts(Font::Medium, 25), {lx + 20, my}, "Hunting Counter");
    const f32 pw = text_mid(d, tn(Font::Bold, 34, pal::money, 1), {bar.x + bar.w - 24, my}, purse(c)); if (c.s.wave.flash_sale) text_mid(d, ts(Font::Bold, 22, pal::amber, 1), {bar.x + bar.w - 56 - pw, my}, "25% off everything");
    note_line(c, {X + 40, my}, 25, rgba(0xC6F58F), rgba(0xFFB0A4)); return {scr.x, bar.y + bar.h, scr.w, scr.h - bar.h};
}

// One of the two guns: picture, what it is, rounds, parts. `goes`: the gun that is highlighted in the list would replace it.
void gun_card(Shop& c, Rect r, int i, bool goes) {
    UiDrawList& d = c.d; const WeaponSlot& w = c.p.weapons[i]; const bool on = c.st.slot == i, have = w.id != WeaponId::None; auto h = c.g.item(ID("mine", i), r); const bool walks = h.focus && c.g.key_mode; if (h.clicked || (walks && c.g.focus != c.g.last_focus)) c.choose(i); if (h.clicked || walks) c.st.pick = c.st.armed = 0;      /* with the arrow keys the gun he steps on is the one it is about, and the details show it */
    ui_rect(d, r, on ? LIT : mix(CARD, rgba(0xffffff, .11f), h.heat)); if (!on) frame(d, r, 0, 1 + h.heat, mix(LINE, pal::white, .7f * h.heat)); else if (c.g.key_mode && h.heat > .01f) frame(d, inset(r, 5), 0, 2, fade(pal::white, h.heat)); const f32 kw = gun_key(d, {r.x + 34, r.y + 32}, c, i, 32, on); (void)kw;
    if (!have) { text_mid(d, ts(Font::Bold, 25, on ? pal::white : pal::soft), {r.x + 70, r.y + 32}, "Free place"); text_block(d, ts(Font::Regular, 20, pal::dim), {r.x + 70, r.y + 60}, r.w - 90, "Room for one more gun. The next one you buy goes here."); return; }
    const f32 tx = r.x + 262, tw = r.x + r.w - 18 - tx; weapon_icon(d, w.id, {r.x + 66, r.y + 14, 178, 84}, pal::white, .4f); f32 px = r.x + 66; for (int k = 0; k < 7 && !goes; k++) if (w.attach & ATTACHMENTS[k].bit) { icon(d, PART_ICON[k], around({px + 12, r.y + 122}, 23, 23), pal::amber); px += 34; } if (px == r.x + 66 && !goes) text_mid(d, ts(Font::Regular, 17, pal::dim), {px, r.y + 122}, "No parts yet");
    text_fit(d, ts(Font::Bold, 27), {tx, r.y + 32}, tw, weapon_kind(w.id)); { f32 lw = text_fit(d, ts(Font::Regular, 17, pal::dim), {tx, r.y + 59}, tw - 100, wdef(w.id).name); if (w.tier) text_mid(d, ts(Font::Medium, 17, pal::amber), {tx + lw + 14, r.y + 59}, Str("Tune-Up %s", tier_name(w.tier))); }
    if (goes) { const TextStyle t = ts(Font::Bold, 17, pal::ink); const f32 gw = text_w(t, "Goes when you buy") + 22; Rect q{r.x + 66 + (178 - gw) * .5f, r.y + 108, gw, 27}; ui_round(d, q, 3, pal::amber); text_mid(d, t, {q.x + 11, q.y + 14}, "Goes when you buy"); }
    if (wdef(w.id).mag <= 0) return;
    auto count = [&](f32 x, int n, int of, const char* what, Color k) { const f32 a = text_mid(d, tn(Font::Bold, 28, k), {x, r.y + 97}, Str("%d", n)); text_mid(d, tn(Font::Regular, 19, pal::dim), {x + a + 7, r.y + 99}, Str("/ %d", of)); text_mid(d, ts(Font::Regular, 16, pal::dim), {x, r.y + 122}, what); };
    count(tx, w.mag, weapon_mag_size(w), "in the gun", w.mag == 0 ? NO : w.mag * 4 < weapon_mag_size(w) ? pal::amber : pal::white); count(tx + 118, w.reserve, weapon_reserve_max(w), "spare rounds", rounds_color(w));
}

static bool launcher(const WeaponSlot& w) { return w.id != WeaponId::None && wdef(w.id).cls == WeaponClass::Launcher; }
void five_bars(Shop& c, f32 x, f32 y, f32 w, const WeaponSlot& now, const WeaponSlot* old) {       // against the gun it would replace: green is what gets better, red what gets lost, the white line is the old gun
    static const char *GUN[5] = {"Damage a shot", "Fire rate", "Range", "Against armor", "Handling"}, *TUBE[5] = {"Damage", "Blast", "Rockets", "Loading", "Handling"}; const bool tube = launcher(now); if (old && launcher(*old) != tube) old = nullptr;      // a launcher is about other things than a gun: how far the blast goes, how many rockets are in it, how fast it is loaded again
    auto rate = [](const WeaponSlot& g, f32 (&v)[5]) { const GunRatings r = weapon_ratings(g); if (!launcher(g)) { v[0] = r.damage; v[1] = r.rate; v[2] = r.range; v[3] = r.armor; v[4] = r.handling; return; } const int n = weapon_mag_size(g); const BlastDef& b = BLASTS[(int)(n > 1 ? Boom::SmallRocket : Boom::Rocket)]; v[0] = r.damage; v[1] = sat(b.radius / 8); v[2] = sat(n / 5.f); v[3] = sat(1.12f - wdef(g.id).reload_empty_s / 5); v[4] = r.handling; };
    const char* const* NAME = tube ? TUBE : GUN; f32 A[5], B[5] = {}; rate(now, A); if (old) rate(*old, B);
    for (int i = 0; i < 5; i++, y += 27) {
        const f32 v = c.g.soft(ID("bar", i), A[i], 12), o = B[i]; const bool up = old && A[i] > o + .012f, down = old && A[i] < o - .012f; text_mid(c.d, ts(Font::Medium, 18, pal::soft), {x, y}, NAME[i]); const Rect m{x + 130, y - 4, w - 130, 8}; ui_rect(c.d, m, rgba(0xffffff, .10f)); ui_rect(c.d, {m.x, m.y, m.w * (up ? std::min(o, v) : v), m.h}, MINT);
        if (up) ui_rect(c.d, {m.x + m.w * std::min(o, v), m.y, m.w * std::max(0.f, v - o), m.h}, GO); if (down) ui_rect(c.d, {m.x + m.w * v, m.y, m.w * std::max(0.f, o - v), m.h}, fade(NO, .6f)); if (old) ui_rect(c.d, {m.x + m.w * o - 1.5f, m.y - 5, 3, m.h + 10}, pal::white); }
}
bool buy_button(Shop& c, Rect b, std::string_view word, int cost, const std::string& why) {
    UiDrawList& d = c.d; const bool can = why.empty(); const f32 shake = !c.st.good && c.st.note == why ? std::sin(c.st.note_t * 46) * 8 * std::exp(-c.st.note_t * 9) : 0.f; auto h = c.g.item(ID("buy"), b, can); ui_round(d, b, 4, can ? mix(rgba(0x2F7D3B), rgba(0x46A855), h.heat) : rgba(0xffffff, .06f)); frame(d, b, 4, 1.2f, can ? mix(rgba(0x9FE05A, .5f), pal::white, h.heat) : rgba(0xffffff, .12f));
    if (!can) { text_fit(d, ts(Font::Medium, 22, NO, 0), mid(b) + vec2{shake, 0}, b.w - 20, why); return false; }
    TextStyle t = ts(Font::Bold, 26, pal::white, -1, .4f); const std::string pr = money_text(cost); const f32 a = text_w(t, word), w = a + 14 + text_w(t, pr), l = b.x + (b.w - w) * .5f; text_mid(d, t, {l, b.y + b.h * .5f}, word); text_mid(d, t, {l + a + 14, b.y + b.h * .5f}, pr); return h.clicked;
}

// What one gun is good for. With `it` it is one from the list, with the choice of what it replaces and the button that buys it; without it is the player's own.
void about_gun(Shop& c, Rect q, const WeaponSlot& w, const ShopItem* it) {
    UiDrawList& d = c.d; const Player& p = c.p; const f32 x = q.x + 20, wd = q.w - 40; f32 y = q.y + 98; grad_v(d, {q.x + 1, q.y + 1, q.w - 2, 88}, rgba(0xB6E3CE, .10f), rgba(0xB6E3CE, .02f)); weapon_icon(d, w.id, {q.x + 34, q.y + 9, q.w - 68, 74}, pal::white, .5f);
    y += 14; text_fit(d, ts(Font::Bold, 31), {x, y}, wd, weapon_kind(w.id)); y += 29; { const f32 a = text_mid(d, ts(Font::Medium, 19, MINT), {x, y}, weapon_fires(w.id)); const std::string tag = strf("\"%s\"", wdef(w.id).name); if (a + 16 + text_w(ts(Font::Regular, 17), tag) < wd) text_mid(d, ts(Font::Regular, 17, pal::dim, 1), {x + wd, y}, tag); }
    y += 32; icon(d, "check", around({x + 8, y}, 15, 15), GO); text_fit(d, ts(Font::Medium, 19), {x + 26, y}, wd - 26, weapon_good_for(w.id)); y += 26; icon(d, "cross", around({x + 8, y}, 14, 14), NO); text_fit(d, ts(Font::Medium, 19, pal::soft), {x + 26, y}, wd - 26, weapon_bad_at(w.id)); y += 32;
    const bool two = c.two(); const WeaponSlot& other = two ? c.gun : p.weapons[p.weapons[0].id == WeaponId::None ? 1 : 0]; const bool cmp = it && other.id != WeaponId::None && other.id != w.id && launcher(other) == launcher(w);
    if (cmp) { ui_rect(d, {x, y - 7, 3, 14}, pal::white); text_fit(d, ts(Font::Regular, 17, pal::dim), {x + 12, y}, wd - 12, "Your " + your_gun(other)); y += 26; } five_bars(c, x, y, wd, w, cmp ? &other : nullptr);
    if (!it) { if (const int v = weapon_sell_value(w); v > 0 && two) text_mid(d, ts(Font::Regular, 18, pal::dim, 0), {q.x + q.w * .5f, q.y + q.h - 30}, Str("The ATM pays you %s for it.", money_text(v).c_str())); return; }
    const Rect b{x, q.y + q.h - 72, wd, 54}; const std::string why = c.refuse(*it); const bool mine = p.weapons[0].id == w.id || p.weapons[1].id == w.id;
    if (mine) {} else if (!two) text_mid(d, ts(Font::Medium, 19, pal::soft, 0), {q.x + q.w * .5f, b.y - 24}, "Goes into your free place.");
    else {                                                  // both places are taken: this is where you see, and say, which gun goes
        const f32 a = text_mid(d, ts(Font::Medium, 20), {x, b.y - 66}, "Replaces your"); text_fit(d, ts(Font::Bold, 20, pal::amber), {x + a + 6, b.y - 66}, wd - a - 6, your_gun(c.gun));
        for (int i = 0; i < 2; i++) { const Rect r{x + i * (wd + 10) * .5f, b.y - 50, (wd - 10) * .5f, 38}; const bool on = c.st.slot == i; auto h = c.g.item(ID("swap", i), r); if (h.clicked) c.choose(i); ui_round(d, r, 4, on ? rgba(0xF6CE46, .16f) : rgba(0xffffff, .05f + .08f * h.heat)); frame(d, r, 4, on ? 2.f : 1.f + h.heat, on ? pal::amber : mix(rgba(0xffffff, .22f), pal::white, h.heat)); const f32 k = gun_key(d, {r.x + 21, r.y + 19}, c, i, 23, on); text_fit(d, ts(Font::Medium, 18, on ? pal::white : pal::soft), {r.x + 21 + k * .5f + 9, r.y + 19}, r.w - 42 - k * .5f, weapon_kind(p.weapons[i].id)); } }
    if (mine) { ui_round(d, b, 4, rgba(0xF6CE46, .10f)); text_mid(d, ts(Font::Medium, 22, pal::amber, 0), mid(b), "You have this gun"); } else if (buy_button(c, b, "Buy", it->price, why)) { c.buy(*it); if (ui_env().pad) c.g.focus_on(ID("gun", it->arg)); }      // the button goes with the purchase, the highlight stays with the gun
}
// A part, or something from the shelf on the right: what it does and what changes.
void about_thing(Shop& c, Rect q, const char* name, const char* ic, const char* text, const ShopItem* it, int part) {
    UiDrawList& d = c.d; const Player& p = c.p; const WeaponSlot& gun = c.gun; const f32 x = q.x + 20, wd = q.w - 40; f32 y = q.y + 98; grad_v(d, {q.x + 1, q.y + 1, q.w - 2, 88}, rgba(0xB6E3CE, .10f), rgba(0xB6E3CE, .02f)); icon(d, ic, around({q.x + q.w * .5f, q.y + 46}, 68, 68), pal::white, .5f);
    y += 14; text_fit(d, ts(Font::Bold, 31), {x, y}, wd, name); y += 24; y += text_block(d, ts(Font::Regular, 20, pal::soft), {x, y}, wd, text) + 24; const bool on = part && (gun.attach & part);
    auto row = [&](std::string_view l, f32 v0, f32 v1, std::string a, std::string b) { change_row(c, {x, y, wd, 48}, l, v0, v1, a, b, pal::white, pal::soft, rgba(0xffffff, .10f), MINT); y += 62; };
    if (part) { const WeaponDef& w = wdef(gun.id); const int mag = weapon_mag_size(gun); switch (part) {
        case ATT_SUPPRESSOR: row("Enemies hear you from", w.noise_m / 70, w.noise_m * .28f / 70, on ? "" : strf("%.0f m", w.noise_m), strf("%.0f m", w.noise_m * .28f)); break; case ATT_GRIP: row("Kick", w.kick_pitch / 6, w.kick_pitch * .72f / 6, on ? "" : "100%", "72%"); break;
        case ATT_EXTMAG: { const int m2 = on ? mag : mag + std::max(1, w.mag / 2); row("Rounds in the magazine", mag / 150.f, m2 / 150.f, on ? "" : strf("%d", mag), strf("%d", m2)); break; }
        default: if ((gun.attach & ATT_SIGHTS) && (part & ATT_SIGHTS) && !on) text_block(d, ts(Font::Medium, 20, pal::amber), {x, y}, wd, "Replaces the sight on this gun."); break; }
        const f32 gy = q.y + q.h - 72 - 30; const f32 a = text_mid(d, ts(Font::Regular, 19, pal::dim), {x, gy}, on ? "Mounted on your" : "Goes on your"); text_fit(d, ts(Font::Medium, 19, pal::white), {x + a + 7, gy}, wd - a - 7, your_gun(gun)); }
    else if (it && it->kind == ItemKind::AmmoAll) { for (const WeaponSlot& w : p.weapons) if (w.id != WeaponId::None && wdef(w.id).mag > 0) { const int have = w.mag + w.reserve, most = full_rounds(w), then = c.partly(*it) ? have + (int)((f32)(most - have) * p.money / it->price + .5f) : most; row(weapon_kind(w.id), (f32)have / most, (f32)then / most, strf("%d", have), strf("%d", then)); } }
    else for (int i = 0; i < (int)std::size(GOODS); i++) if (it && it->kind == GOODS[i].kind) { const int have = carried(p, i), then = std::min(have + 1, most(c, i)); row("You carry", (f32)have / most(c, i), (f32)then / most(c, i), strf("%d", have), strf("%d", then)); }
    const Rect b{x, q.y + q.h - 72, wd, 54}; if (on) { ui_round(d, b, 4, rgba(0xF6CE46, .10f)); text_mid(d, ts(Font::Medium, 22, pal::amber, 0), mid(b), "Mounted"); } else if (it && buy_button(c, b, "Buy", c.cost(*it), c.refuse(*it))) c.buy(*it);
}
// What the next level brings, in the same rows as on the bench in the auto shop.
void about_tuning(Shop& c, Rect q, const ShopItem* it) {
    UiDrawList& d = c.d; const WeaponSlot& gun = c.gun; const f32 x = q.x + 20, wd = q.w - 40; f32 y = q.y + 112; grad_v(d, {q.x + 1, q.y + 1, q.w - 2, 88}, rgba(0xF6CE46, .13f), rgba(0xF6CE46, .02f)); icon(d, "icon_tuneup", around({q.x + q.w * .5f, q.y + 46}, 68, 68), pal::amber, .5f); WeaponSlot up = gun, best = gun; if (it) up.tier++; best.tier = 3; WeaponSlot plain = gun; plain.tier = 0;
    text_fit(d, ts(Font::Bold, 31), {x, y}, wd, it ? it->name : "Tune-Up III"); y += 24; y += text_block(d, ts(Font::Regular, 20, pal::soft), {x, y}, wd, it ? it->desc : "There is nothing left to improve on it.") + 24;
    auto row = [&](std::string_view l, f32 a, f32 b, f32 most, const std::string& was, const std::string& then) { change_row(c, {x, y, wd, 48}, l, a / std::max(1.f, most), b / std::max(1.f, most), it ? was : "", then, pal::white, pal::soft, rgba(0xffffff, .10f), MINT); y += 62; };
    const f32 one = std::max(.01f, weapon_damage(plain, 0)), now = weapon_damage(gun, 0) / one, then = weapon_damage(up, 0) / one; row("Damage a shot", now, then, weapon_damage(best, 0) / one, strf("%.0f%%", now * 100), strf("%.0f%%", then * 100)); if (const int a = weapon_reserve_max(gun), b = weapon_reserve_max(up); a > 0) row("Spare rounds", (f32)a, (f32)b, (f32)weapon_reserve_max(best), strf("%d", a), strf("%d", b));
    const f32 gy = q.y + q.h - 72 - 30, a = text_mid(d, ts(Font::Regular, 19, pal::dim), {x, gy}, "For your"); text_fit(d, ts(Font::Medium, 19, pal::white), {x + a + 7, gy}, wd - a - 7, your_gun(gun));
    const Rect b{x, q.y + q.h - 72, wd, 54}; if (!it) { ui_round(d, b, 4, rgba(0xF6CE46, .10f)); text_mid(d, ts(Font::Medium, 22, pal::amber, 0), mid(b), "Fully tuned"); } else if (buy_button(c, b, "Tune up", c.cost(*it), c.refuse(*it))) c.buy(*it);
}
// On the shelf for pistols a "Heavy pistol" is just "Heavy": the shelf says the rest. A name that would lose its meaning stays whole ("Machine pistol" stands with the submachine guns).
std::string short_kind(WeaponId w) {
    static constexpr std::string_view TAIL[(int)GunGroup::COUNT][2] = {{" pistol"}, {" submachine gun"}, {" rifle"}, {" machine gun"}, {" shotgun"}, {" sniper rifle", " rifle"}, {}};
    std::string s = weapon_kind(w); for (std::string_view t : TAIL[(int)weapon_group(w)]) if (!t.empty() && s.size() > t.size() && s.ends_with(t)) { s.resize(s.size() - t.size()); break; } return s;
}
}

void gun_laptop(Shop& c) {
    UiDrawList& d = c.d; Gui& g = c.g; ShopState& st = c.st; const Player& p = c.p; const WeaponSlot& gun = c.gun; const Rect s = housing(c); constexpr f32 M = 24, LW = 1084; const f32 gx = s.x + M, rx = gx + LW + M, rw = s.x + s.w - M - rx, top = s.y + 18, bottom = s.y + s.h - 18; const bool two = c.two();
    const ShopItem* chosen = nullptr; const ShopItem* new_gun = nullptr; int part = 0; for (auto& it : c.items) if (it.kind == ItemKind::Weapon && st.pick == ID("gun", it.arg)) new_gun = &it;
    if (!g.focus) g.focus_on(ID("fill"));                   // whoever walks up and presses Enter has full guns

    // ---- your two guns, and the parts for the chosen one right below it like the inside of a folder
    const f32 cw = (LW - 14) * .5f, ch = 142; const bool goes = new_gun && two && p.weapons[0].id != (WeaponId)new_gun->arg && p.weapons[1].id != (WeaponId)new_gun->arg; for (int i = 0; i < 2; i++) gun_card(c, {gx + i * (cw + 14), top, cw, ch}, i, goes && st.slot == i);
    const Rect pan{gx, top + ch, LW, 92}; ui_rect(d, pan, LIT); { const f32 a = gx + st.slot * (cw + 14), b = a + cw, y0 = top, y1 = pan.y, y2 = pan.y + pan.h, l = gx, r = gx + LW; const vec2 q[9] = {{a, y0}, {b, y0}, {b, y1}, {r, y1}, {r, y2}, {l, y2}, {l, y1}, {a, y1}, {a, y0}}; for (int i = 0; i < 8; i++) if (length(q[i + 1] - q[i]) > 1) ui_line(d, q[i], q[i + 1], 2, pal::amber); }
    const u16 fits = gun.id != WeaponId::None ? wdef(gun.id).allowed_attach : 0; const bool tunes = gun.id != WeaponId::None && gun.id != WeaponId::BoxCutter; int cells = tunes; for (int i = 0; i < 7; i++) cells += (fits & ATTACHMENTS[i].bit) != 0;
    const bool eight = cells > 7; const f32 pw = eight ? (LW - 32 - 7 * 8) / 8 : (LW - 32 - 6 * 8) / 7, ix = eight ? 18 : 22, nx = eight ? 35 : 42, nw = pw - nx - (eight ? 7 : 10); f32 x = gx + 16; int shown = 0; bool tune = false;
    if (tunes) {       // souping it up comes first: nothing else makes a gun that much better. The bench in the auto shop is at the other end of the store
        const ShopItem* it = c.find(ItemKind::TuneUp); const Rect r{x, pan.y + 13, pw, 66}; const int id = ID("tuneup"); auto h = g.item(id, r); shown++; x += pw + 8; if (c.rest(id, h.focus)) { st.pick = id; st.armed = 0; } if (st.pick == id) { tune = true; chosen = it; }
        const bool can = it && c.refuse(*it).empty(); const Color ink = !it ? pal::amber : can ? pal::white : pal::soft; ui_round(d, r, 4, can ? mix(rgba(0xF6CE46, .10f), rgba(0xF6CE46, .20f), h.heat) : rgba(0xffffff, .05f + .08f * h.heat)); frame(d, r, 4, 1 + h.heat, can ? mix(rgba(0xF6CE46, .45f), pal::amber, h.heat) : mix(LINE, pal::amber, h.heat)); icon(d, "icon_tuneup", around({r.x + ix, r.y + 33}, 28, 28), can ? pal::amber : ink);
        text_fit(d, ts(Font::Medium, 17.5f, ink), {r.x + nx, r.y + 22}, nw, it ? it->name : "Tune-Up III"); if (!it) text_mid(d, ts(Font::Medium, 17, pal::amber), {r.x + nx, r.y + 46}, "Done"); else text_mid(d, tn(Font::Bold, 20, can ? GO : NO), {r.x + nx, r.y + 46}, money_text(it->price)); if (h.clicked && it) c.buy(*it); else if (h.clicked) c.say("This gun is fully tuned", false); }
    for (int i = 0; i < 7; i++) if (const AttachDef& a = ATTACHMENTS[i]; fits & a.bit) {
        const bool on = gun.attach & a.bit; const ShopItem* it = c.find(ItemKind::Attachment, a.bit); const Rect r{x, pan.y + 13, pw, 66}; const int id = ID("part", i); auto h = g.item(id, r); shown++; x += pw + 8; if (c.rest(id, h.focus)) { st.pick = id; st.armed = 0; } if (st.pick == id) { part = a.bit; chosen = it; }
        const bool can = it && c.refuse(*it).empty(); const Color ink = on ? pal::amber : can ? pal::white : pal::soft; ui_round(d, r, 4, rgba(0xffffff, .05f + .08f * h.heat)); frame(d, r, 4, 1 + h.heat, mix(LINE, pal::amber, h.heat)); icon(d, PART_ICON[i], around({r.x + ix, r.y + 33}, 28, 28), ink); text_fit(d, ts(Font::Medium, 17.5f, ink), {r.x + nx, r.y + 22}, nw, eight && a.bit == ATT_EXTMAG ? "Ext. Mag" : a.name);
        if (on) text_mid(d, ts(Font::Medium, 17, pal::amber), {r.x + nx, r.y + 46}, "Mounted"); else if (it) text_mid(d, tn(Font::Bold, 20, can ? GO : NO), {r.x + nx, r.y + 46}, money_text(it->price)); if (h.clicked && it) c.buy(*it); else if (h.clicked) c.say("Already on your gun", false); }
    if (!shown) text_mid(d, ts(Font::Medium, 21, pal::dim, 0), mid(pan), gun.id == WeaponId::None ? "Buy a gun first, then you see here what fits." : "Nothing can be mounted on this gun.");

    // ---- the list: one line for every kind
    f32 y = pan.y + pan.h + 28; { const f32 a = text_mid(d, ts(Font::Bold, 23, MINT), {gx, y}, "New guns"); const TextStyle t = ts(Font::Regular, 20, pal::soft); if (!two) text_mid(d, t, {gx + a + 16, y}, "You have a free place, a new gun goes there."); else { const f32 b = text_mid(d, t, {gx + a + 16, y}, "A new gun replaces your"); text_mid(d, ts(Font::Bold, 20, pal::amber), {gx + a + 22 + b, y}, your_gun({gun.id}) + "."); } } y += 20;
    int in_group[(int)GunGroup::COUNT] = {}, groups = 0, cols = 2; for (auto& it : c.items) if (it.kind == ItemKind::Weapon) in_group[(int)weapon_group((WeaponId)it.arg)]++; for (int n : in_group) { groups += n > 0; cols = std::max(cols, n); }
    // Up to three guns on a shelf have their full names. With more of them the cells get narrower, the names shorter, and from six on a shelf with up to three guns takes double places, so that all edges stay in line.
    constexpr f32 GAP = 7; const bool many = cols > 3, wide = cols < 3; const f32 LABEL = many ? 126 : 172, rh = std::min(78.f, (bottom - y + GAP) / std::max(1, groups)), one = (LW - LABEL - (cols - 1) * 8) / cols;
    for (int k = 0; k < (int)GunGroup::COUNT; k++) if (in_group[k]) {
        const f32 gw = many && cols >= 6 && in_group[k] <= 3 ? 2 * one + 8 : one, iw = wide ? 126.f : many ? clampf(gw * .37f, 58, 96) : 80.f, in = iw + (wide ? 30.f : gw < 180 ? 13.f : 17.f), room = gw - 6 - in; const std::string shelf = gun_group_name((GunGroup)k); const TextStyle st0 = ts(Font::Medium, many ? 18.f : 19.f, MINT);
        if (many && text_w(st0, shelf) > LABEL - 12) { const auto rows = text_wrap(st0, LABEL - 12, shelf); f32 ly = y + (rh - GAP) * .5f - (rows.size() - 1) * 11.f; for (auto& q : rows) { text_mid(d, st0, {gx + 2, ly}, q); ly += 22; } } else text_fit(d, st0, {gx + 2, y + (rh - GAP) * .5f}, LABEL - 14, shelf);
        TextStyle nt = ts(Font::Bold, many && gw < 200 ? 18.f : 19.f); bool brief = false; f32 longest = 0; if (many) { for (auto& it : c.items) if (it.kind == ItemKind::Weapon && (int)weapon_group((WeaponId)it.arg) == k) brief |= text_w(nt, weapon_kind((WeaponId)it.arg)) * .88f > room; for (auto& it : c.items) if (it.kind == ItemKind::Weapon && (int)weapon_group((WeaponId)it.arg) == k) longest = std::max(longest, text_w(nt, brief ? short_kind((WeaponId)it.arg) : weapon_kind((WeaponId)it.arg))); nt.size *= clampf(room / std::max(1.f, longest) * .98f, .8f, 1);
            for (int i = 0; i < 6; i++) { f32 now = 0; for (auto& it : c.items) if (it.kind == ItemKind::Weapon && (int)weapon_group((WeaponId)it.arg) == k) now = std::max(now, text_w(nt, brief ? short_kind((WeaponId)it.arg) : weapon_kind((WeaponId)it.arg))); if (now <= room) break; nt.size *= .97f; } } int n = 0;      // one size for the whole shelf. Small letters are a little wider than their size says, so it is measured again
        for (auto& it : c.items) if (it.kind == ItemKind::Weapon && (int)weapon_group((WeaponId)it.arg) == k) {
            const WeaponId w = (WeaponId)it.arg; const Rect r{gx + LABEL + n * (gw + 8), y, gw, rh - GAP}; const int id = ID("gun", it.arg); const bool mine = p.weapons[0].id == w || p.weapons[1].id == w, can = p.money >= it.price; auto h = g.item(id, r); n++;
            if (c.rest(id, h.focus)) { if (st.armed != id) st.armed = 0; st.pick = id; } const bool lit = st.pick == id, armed = st.armed == id; if (lit) new_gun = &it;
            ui_round(d, r, 4, lit ? rgba(0xffffff, .13f) : mix(CARD, rgba(0xffffff, .11f), h.heat)); frame(d, r, 4, lit ? 2.f : 1.f, lit ? pal::amber : mix(LINE, pal::amber, h.heat)); const f32 m = r.y + r.h * .5f, tx = r.x + in;
            weapon_icon(d, w, {r.x + (wide ? 14.f : gw < 180 ? 7.f : 9.f), r.y + 6, iw, r.h - 12}, mine ? pal::amber : can ? pal::white : rgba(0xffffff, .42f), 0);
            const char* second = armed ? "Press again to buy" : weapon_fires(w); const Color sc = armed ? pal::amber : can || mine ? MINT : pal::dim;
            if (wide) { const f32 pr = mine ? 74.f : 92.f; text_fit(d, ts(Font::Bold, 22, can || mine ? pal::white : pal::dim), {tx, m - 11}, r.x + r.w - 14 - pr - tx, weapon_kind(w)); text_fit(d, ts(armed ? Font::Bold : Font::Regular, 17, sc), {tx, m + 13}, r.x + r.w - 14 - pr - tx, second); }
            else text_fit(d, nt.c(can || mine ? pal::white : pal::dim), {tx, m - 11}, room, brief ? short_kind(w) : weapon_kind(w));
            const vec2 at{wide ? r.x + r.w - 16 : tx, wide ? m : m + 12}; const int al = wide ? 1 : -1; const f32 ps = wide ? 24.f : many && gw < 200 ? 18.f : 19.f;
            if (mine) { const f32 a = text_mid(d, ts(Font::Medium, wide ? 20.f : 18.f, pal::amber, al), at, "Yours"); icon(d, "check", around({wide ? at.x - a - 16 : at.x + a + 14, at.y}, 15, 15), pal::amber); }
            else if (wide) { const int was = c.before(it); const f32 yy = was ? m + 9 : m; text_mid(d, tn(Font::Bold, ps, can ? GO : NO, 1), {at.x, yy}, money_text(it.price)); if (was) { const f32 a = text_mid(d, tn(Font::Regular, 16, pal::dim, 1), {at.x, m - 14}, money_text(was)); ui_line(d, {at.x - a - 2, m - 13}, {at.x + 2, m - 16}, 1.6f, pal::dim); } }
            else if (many && armed && room < 150) text_fit(d, ts(Font::Bold, 16, pal::amber), at, room, "Press again");
            else { const f32 a = text_mid(d, tn(Font::Bold, ps, can ? GO : NO), at, money_text(it.price)); if (armed) text_fit(d, ts(Font::Bold, 16, pal::amber, 1), {r.x + r.w - 10, at.y}, r.w - iw - a - 40, "Press again"); else if (const int was = c.before(it); was && a + 9 + text_w(tn(Font::Regular, 15), money_text(was)) < room) { const f32 o = text_mid(d, tn(Font::Regular, 15, pal::dim), {at.x + a + 9, at.y + 1}, money_text(was)); ui_line(d, {at.x + a + 7, at.y + 2}, {at.x + a + 11 + o, at.y - 1}, 1.5f, pal::dim); } }
            if (h.clicked) { st.pick = id; new_gun = &it; if (mine) { c.choose(p.weapons[1].id == w); st.pick = 0; }
                else if (two && st.armed != id && c.refuse(it).empty()) { if (!st.chosen && st.bought == 1 << st.slot) st.slot ^= 1; st.armed = id; st.armed_t = 0; }      // a second gun in the same visit does not throw away the one he has just paid for, unless he says so
                else if (st.armed != id || st.armed_t > .25f) { c.buy(it); if (c.ask) st.armed = 0; } } }      // nothing is lost with a free place: one click buys. Otherwise the first click shows what goes, the second one buys
        y += rh; }

    // ---- what is always in reach, whatever gun is chosen
    const ShopItem* ammo = c.find(ItemKind::AmmoAll); { const Rect f{rx, top, rw, 60}; const bool missing = ammo && ammo->price > 0, can = missing && c.refuse(*ammo).empty(), some = missing && c.partly(*ammo); const int id = ID("fill"); auto h = g.item(id, f); if (c.rest(id, h.focus)) { st.pick = id; st.armed = 0; }
        ui_round(d, f, 5, can ? mix(rgba(0x24613A), rgba(0x35894F), h.heat) : rgba(0xffffff, .05f + .05f * h.heat)); frame(d, f, 5, 1.4f + .8f * h.heat, can ? mix(rgba(0x9FE05A, .65f), pal::white, h.heat) : mix(LINE, pal::white, .6f * h.heat)); const std::string k = c.cap("reload"); const f32 kw = k.empty() ? 0 : key_cap_w(k, 33); if (kw > 0) key_cap(d, {f.x + 18 + kw * .5f, f.y + 30}, k, 33, can ? rgba(0xE9ECEA) : rgba(0xE9ECEA, .45f)); const f32 tx = f.x + 18 + kw + (kw > 0 ? 15.f : 4.f);
        if (!missing) { text_mid(d, ts(Font::Medium, 24, pal::soft), {tx, f.y + 30}, ammo ? "All ammo is full" : "No gun to fill up"); if (ammo) icon(d, "check", around({f.x + f.w - 30, f.y + 30}, 21, 21), GO); }
        else if (some) { text_fit(d, tn(Font::Bold, 25, pal::white), {tx, f.y + 20}, f.x + f.w - 18 - tx, Str("Fill up for %s", money_text(p.money).c_str())); text_fit(d, tn(Font::Regular, 16, rgba(0xDDF3DF)), {tx, f.y + 44}, f.x + f.w - 18 - tx, Str("All you have. Full costs %s.", money_text(ammo->price).c_str())); }
        else { const f32 a = price(c, *ammo, {f.x + f.w - 18, f.y + 30}, 27, pal::white, NO, rgba(0xffffff, .5f)); text_fit(d, ts(Font::Bold, 25, can ? pal::white : pal::soft, -1, .3f), {tx, f.y + 30}, f.x + f.w - 18 - a - 12 - tx, "Fill up all ammo"); }
        if (h.clicked || c.key("reload")) { if (ammo) c.buy(*ammo); else c.say("You have no gun to fill up", false); } if (st.pick == id) chosen = ammo; }
    const f32 tw = (rw - 8) * .5f, ty = top + 68; int at = 0;
    for (int i = 0; i < (int)std::size(GOODS); i++) if (const ShopItem* it = c.find(GOODS[i].kind)) {       // two and two
        const Rect r{rx + (at & 1) * (tw + 8), ty + (at / 2) * 52.f, tw, 46}; at++; const int id = ID("goods", i), have = carried(p, i); auto h = g.item(id, r); if (c.rest(id, h.focus)) { st.pick = id; st.armed = 0; } if (st.pick == id) chosen = it; const bool full = have >= most(c, i), can = !full && p.money >= it->price; const Color ink = can ? pal::white : pal::dim; ui_round(d, r, 4, rgba(0xffffff, .05f + .08f * h.heat)); frame(d, r, 4, 1 + h.heat, mix(LINE, pal::amber, h.heat));
        icon(d, GOODS[i].ic, around({r.x + 23, r.y + 23}, 30, 30), ink); const std::string k = goods_key(c, i); f32 kw = 0; if (!k.empty()) { kw = key_cap_w(k, 20); key_cap(d, {r.x + r.w - 7 - kw * .5f, r.y + 15}, k, 20, can ? rgba(0xE9ECEA) : rgba(0xE9ECEA, .45f)); }
        text_fit(d, ts(Font::Medium, 17, ink), {r.x + 45, r.y + 15}, r.w - 45 - kw - 13, GOODS[i].name); text_mid(d, tn(Font::Regular, 15, pal::dim, 1), {r.x + r.w - 8, r.y + 35}, Str("%d of %d", have, most(c, i)));
        if (full) text_mid(d, ts(Font::Medium, 16, pal::dim), {r.x + 45, r.y + 34}, "Full"); else text_mid(d, tn(Font::Bold, 18, can ? GO : NO), {r.x + 45, r.y + 34}, money_text(it->price));
        if (h.clicked || goods_pressed(c, i)) c.buy(*it); }

    // ---- what the highlighted thing is good for. With nothing highlighted: the chosen gun
    const Rect q{rx, ty + 110, rw, bottom - ty - 110}; ui_round(d, q, 5, rgba(0xffffff, .04f)); frame(d, q, 5, 1, LINE);
    if (new_gun && st.pick == ID("gun", new_gun->arg)) { WeaponSlot w{(WeaponId)new_gun->arg}; w.mag = (u16)weapon_mag_size(w); about_gun(c, q, w, new_gun); }
    else if (tune) about_tuning(c, q, chosen);
    else if (part) { const int i = part_index(part); about_thing(c, q, ATTACHMENTS[i].name, PART_ICON[i], ATTACHMENTS[i].desc, chosen, part); }
    else if (chosen && chosen->kind == ItemKind::AmmoAll) about_thing(c, q, c.partly(*chosen) ? "Fill up some ammo" : "Fill up all ammo", "icon_ammo", c.partly(*chosen) ? "Not enough money for everything. You get as many rounds as it buys, the empty magazines first." : "Both guns, magazine and spare rounds. You only pay for what is missing.", chosen, 0);
    else if (chosen) about_thing(c, q, chosen->name, chosen->icon, chosen->desc, chosen, 0);
    else if (gun.id != WeaponId::None) about_gun(c, q, gun, nullptr);
    else { icon(d, "icon_ammo", around({q.x + q.w * .5f, q.y + 170}, 74, 74), rgba(0xffffff, .16f)); text_block(d, ts(Font::Medium, 23, pal::soft), {q.x + 40, q.y + 240}, q.w - 80, "This place is free. Choose a gun from the list on the left."); }
    glare(d, {s.x, s.y - 62, s.w, s.h + 62});
}
} // namespace bf
