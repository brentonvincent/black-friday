// Black Friday - what the terminal files share: shop.cpp (rules, frame), shop_guns.cpp (gun counter), shop_counters.cpp (pharmacy, customer service, tune-up bench), shop_machines.cpp (tech laptop, ATM, prize claw).
#pragma once
#include "ui/kit.h"
#include "ui/steer.h"
namespace bf {
struct ShopState {
    Gui g; bool open = false; ShopKind kind = ShopKind::Gun; int at = -1; f32 k = 0, money = -1; f64 time = 0;      // at: index into Sim::interacts; k: how far the screen has come up
    std::string note; bool good = false; f32 note_t = 99, wait = 0;                         // last answer of the terminal; wait: a request is on its way, so a second click does not buy twice
    int slot = -1; f32 notch_t = 99; int claw_slot = 0; WeaponId fresh = WeaponId::None; f32 fresh_t = 0;      // slot: which of the two guns everything here is about (keys 1 and 2, the wheel or a click), -1 before the first picture. fresh: a gun that was just bought, it is chosen as soon as it has arrived. claw_slot: the place the player had chosen when he pulled the claw
    int pick = 0, hover = 0, armed = 0; f32 hover_t = 0, armed_t = 0; u8 bought = 0; bool chosen = false;                                    // what the details show, what the mouse has been resting on, and the gun that was clicked once: the next click buys it, but not the second half of a double click (armed_t). bought: the places that got a new gun during this visit, chosen: since then the player has said himself which gun it is about
    // ATM
    bool sending = false; int to = -1; struct Slip { std::string what; i32 amount; }; std::vector<Slip> slip; f32 slip_t = 99; int cash_seen = 0;
    // bench and claw
    f32 tuned_t = 99, claw_t = 99; WeaponSlot prize; int ball = -1; bool pulled = false, partly = false;      // partly: the ammo that is being bought is only as much as the money allows
};
struct Shop {                                               // one frame at a terminal
    ShopState& st; const Sim& s; int me; const Player& p; const Settings& cfg; const WeaponSlot& gun; UiDrawList& d; Gui& g; f32 dt; Request& out; bool ask = false; std::vector<ShopItem> items, full;      // gun: the chosen one of the two, full: the same list without the flash sale discount
    const ShopItem* find(ItemKind k, int arg = -1) const { for (auto& i : items) if (i.kind == k && (arg < 0 || i.arg == arg)) return &i; return nullptr; }
    int before(const ShopItem& it) const { for (auto& i : full) if (i.kind == it.kind && i.arg == it.arg) return i.price > it.price ? i.price : 0; return 0; }      // price outside the flash sale, 0 when it is the same
    std::string refuse(const ShopItem& it) const;           // why it can't be bought right now, "" when it can
    bool partly(const ShopItem& it) const { return it.kind == ItemKind::AmmoAll && p.money < it.price && p.money >= AMMO_LEAST; } int cost(const ShopItem& it) const { return partly(it) ? (int)p.money : it.price; }      // too little money for all the ammo: he gets as much as it buys
    void buy(const ShopItem& it, int arg = -1, int target = -2);        // sends the request for the chosen gun, or says why not
    bool key(std::string_view action) const;                // a key or a button of the controller that the player uses for this in the game was pressed
    std::string cap(std::string_view action) const;         // what stands on its cap here, "" when nothing here answers to it: a long press of a button belongs to the game, at a counter only short ones count
    bool two() const { return p.weapons[0].id != WeaponId::None && p.weapons[1].id != WeaponId::None; } bool any() const { return p.weapons[0].id != WeaponId::None || p.weapons[1].id != WeaponId::None; }
    void say(std::string text, bool good) { st.note = std::move(text); st.good = good; st.note_t = 0; }
    bool rest(int id, bool on) { if (!on) return false; if (st.hover != id) { st.hover = id; st.hover_t = 0; } st.hover_t += dt; return st.g.key_mode || st.hover_t > (st.armed && st.armed != id ? .35f : .05f); }      // the mouse has to rest a moment, so crossing a card on the way to the button changes nothing
    void choose(int i) { if (st.slot != i) st.armed = 0; st.slot = i; st.chosen = true; }      // the player says which of his two guns it is about. What was clicked before was meant for the other one
    int mates() const { int n = 0; for (int i = 0; i < SIM_PLAYERS; i++) n += i != me && s.players[i].active; return n; }
};
inline TextStyle ts(Font f, f32 size, Color c = pal::white, int align = -1, f32 shadow = 0) { TextStyle t; t.font = f; t.size = size; t.color = c; t.align = align; t.shadow = shadow; return t; }
inline TextStyle tn(Font f, f32 size, Color c = pal::white, int align = -1, f32 shadow = 0) { TextStyle t = ts(f, size, c, align, shadow); t.tab = true; return t; }
// ---- shop.cpp ----
void shell(UiDrawList& d, Rect r, f32 radius, Color top, Color bottom);                    // housing of a machine: shaded, with a light upper edge and a shadow on the ground
void screw(UiDrawList& d, vec2 c, f32 r, f32 turn, Color metal = rgba(0x8B908C)); void led(UiDrawList& d, vec2 c, f32 r, Color k, f32 on = 1);
void glare(UiDrawList& d, Rect r, f32 k = 1);               // faint reflection and darker rim that make a rectangle look like a display
f32 price(Shop& c, const ShopItem& it, vec2 right_mid, f32 size, Color ok, Color no, Color old);        // right aligned, with the old price struck through during a sale; returns its width
void change_row(Shop& c, Rect r, std::string_view label, f32 now, f32 then, std::string_view shown_now, std::string_view shown_then, Color ink, Color quiet, Color track, Color fill);       // "Damage 36 > 54" with a bar
std::string gun_name(const WeaponSlot& w); std::string your_gun(const WeaponSlot& w); std::string purse(const Shop& c);
extern std::vector<ShopItem> (*shop_list)(ShopKind k, const WeaponSlot (&guns)[2], int slot, int wave, bool flash_sale);       // the game's shop_items(); tests put a longer list here to see the guns that are not on sale yet
void choose_gun(Shop& c);                                   // keys 1 and 2 and the wheel change ShopState::slot, call it before anything is drawn. A click on a gun sets it, too
f32 gun_key(UiDrawList& d, vec2 center, const Shop& c, int slot, f32 h = 27, bool on = false);      // the cap of the key that takes gun 1 or 2; returns its width. The controller has one button that changes over: it stands on the gun that is not chosen, the chosen one (on) has a tick
void note_line(Shop& c, vec2 center, f32 size, Color good, Color bad);                     // the terminal's last answer as one line
// ---- one function per machine ----
void gun_laptop(Shop& c); void tech_laptop(Shop& c); void pharmacy(Shop& c); void service_desk(Shop& c); void tune_bench(Shop& c); void atm(Shop& c); void prize_claw(Shop& c);
constexpr f32 CLAW_SHOW_S = 3.f;                            // the simulation hands the prize over after this time
} // namespace bf
