// Black Friday - buying and selling. The host works out every price itself; a client only says which item it wants.
#include "game/rules.h"
namespace bf {
int ammo_deficit(const WeaponSlot& w) { return w.id == WeaponId::None || wdef(w.id).mag <= 0 ? 0 : std::max(0, weapon_mag_size(w) - (int)w.mag) + std::max(0, weapon_reserve_max(w) - (int)w.reserve); }
static WeaponSlot factory_new(WeaponId id, u8 tier = 0, u16 attach = 0) { WeaponSlot w{id, tier, attach}; w.mag = (u16)weapon_mag_size(w); w.reserve = (u16)weapon_reserve_max(w); return w; }
static void refill(WeaponSlot& w) { w.mag = (u16)std::max<int>(w.mag, weapon_mag_size(w)); w.reserve = (u16)std::max<int>(w.reserve, weapon_reserve_max(w)); }
void give_weapon(Sim& s, int pid, const WeaponSlot& w, int slot) {                          // into the empty place; with two guns it replaces the one in `slot` (-1 = the one in the hands)
    Player& p = s.players[pid]; const int into = p.weapons[0].id == WeaponId::None ? 0 : p.weapons[1].id == WeaponId::None ? 1 : slot == 0 || slot == 1 ? slot : p.cur; p.weapons[into] = w; loadout_changed(p);
}
static bool add_plate(Player& p) { if (p.plate_hp >= PLATE_HP * MAX_PLATES) return false; p.plate_hp = std::min(p.plate_hp + PLATE_HP, PLATE_HP * MAX_PLATES); p.plates = (u8)std::ceil(p.plate_hp / PLATE_HP - 1e-4f); return true; }

// What falls out of the claw: ordinary guns by weight, now and then with something screwed on, and one chance in twenty-five for the Dart Blaster.
static WeaponSlot claw_prize(Sim& s, const Player& p) {
    static const std::pair<WeaponId, f32> PRIZES[] = {{WeaponId::ImpulseBuy, 16}, {WeaponId::PriceCheck, 14}, {WeaponId::ExpressLane, 18}, {WeaponId::AssemblyRequired, 14}, {WeaponId::NightShift, 10}, {WeaponId::Doorbuster, 15}, {WeaponId::BulkBuy, 5}, {WeaponId::Layaway, 8}, {WeaponId::RainCheck, 9}, {WeaponId::Clearance, 4}, {WeaponId::FreeDelivery, 3},
        {WeaponId::TwoForOne, 10}, {WeaponId::ThreeForTwo, 14}, {WeaponId::SpecialOrder, 8}, {WeaponId::Stampede, 4}, {WeaponId::SpinCycle, 2}, {WeaponId::RestockingFee, 12}, {WeaponId::CarryOut, 12}, {WeaponId::Overstock, 6}, {WeaponId::OldStock, 12}, {WeaponId::FinalSale, 2},
        {WeaponId::SelfCheckout, 13}, {WeaponId::FamilySize, 11}, {WeaponId::TriplePoints, 7}, {WeaponId::SeasonalItem, 11}, {WeaponId::NextDay, 4}, {WeaponId::Wholesale, 2}};
    auto has = [&](WeaponId id) { return p.weapons[0].id == id || p.weapons[1].id == id || !weapon_ready(id); };
    if (s.rng.chance(.04f) && !has(WeaponId::DartBlaster)) return factory_new(WeaponId::DartBlaster);
    f32 sum = 0; for (auto& [id, w] : PRIZES) if (!has(id)) sum += w;
    f32 r = s.rng.f01() * sum; WeaponId id = WeaponId::ExpressLane; for (auto& [k, w] : PRIZES) if (!has(k)) { id = k; if ((r -= w) <= 0) break; }
    u16 extra = 0; for (const AttachDef& a : ATTACHMENTS) if ((wdef(id).allowed_attach & a.bit) && !((a.bit & ATT_SIGHTS) && (extra & ATT_SIGHTS)) && s.rng.chance(.22f)) extra |= a.bit;
    return factory_new(id, s.rng.chance(.12f) ? 1 : 0, extra | ATT_FOUND);
}

bool shop_buy(Sim& s, int pid, const Request& r) {
    Player& p = s.players[pid]; PlayerHost& h = pv(s).ph[pid]; auto no = [&](Deny why) { deny(s, pid, why); return false; };
    if (s.wave.phase == Phase::Lobby || s.wave.phase == Phase::Defeat || !p.can_fight()) return no(Deny::NotNow);
    if (r.shop > (u8)ShopKind::Service || r.item_kind > (u8)ItemKind::Smoke) return false;
    const ShopKind shop = (ShopKind)r.shop; const ItemKind item = (ItemKind)r.item_kind;
    // ---- at a terminal of this kind, in reach, with power
    int term = -1; f32 best = 1e9f; ShopKind k; const bool named = item != ItemKind::SendCash && r.target >= 0;      // SendCash uses `target` for the teammate
    for (int i = 0; i < (int)s.interacts.size(); i++) if (interact_shop(s.interacts[i], k) && k == shop && (!named || r.target == i)) if (const f32 d = dist_xz(s.interacts[i].pos, p.body.pos); d < best) { best = d; term = i; }
    if (term < 0 || !use_in_reach(s, pid, term, REACH_SLACK)) return no(Deny::TooFar);
    if (!s.interacts[term].available) return no(Deny::NoPower);
    // ---- on the list right now?
    const int slot = r.slot <= 1 ? r.slot : p.cur; WeaponSlot& gun = p.weapons[slot]; const auto list = shop_items(shop, p.weapons, slot, s.wave.number, s.wave.flash_sale); const ShopItem* it = nullptr;
    for (const ShopItem& q : list) if (q.kind == item && (q.arg == r.arg || item == ItemKind::SendCash || item == ItemKind::AmmoAll || item == ItemKind::SellWeapon || item == ItemKind::ClawPull)) { it = &q; break; }
    if (!it) return no(item == ItemKind::Attachment ? Deny::WrongGun : item == ItemKind::TuneUp ? Deny::Full : item == ItemKind::SellWeapon ? Deny::LastGun : Deny::NotNow);
    const int price = it->price; auto poor = [&] { return p.money < price; };
    auto pay = [&] { if (price > 0) sim_money(s, pid, -price, (int)Pay::Spent); s.emit({Ev::Purchase, (i16)pid, (i16)item, (u32)it->arg, s.interacts[term].pos, {}, (f32)price}); return true; };
    switch (item) {
    case ItemKind::Weapon: {
        const WeaponId id = (WeaponId)it->arg; if (p.weapons[0].id == id || p.weapons[1].id == id) return no(Deny::Owned);
        if (poor()) return no(Deny::Money);
        give_weapon(s, pid, factory_new(id), slot); return pay(); }
    case ItemKind::Ammo: return false;                                                       // since 1.2 one button fills both guns
    case ItemKind::AmmoAll: if (!ammo_deficit(p.weapons[0]) && !ammo_deficit(p.weapons[1])) return no(Deny::Full); 
        if (poor()) {                                                                       // whoever has less gets as many rounds as the money buys, the empty magazines first
            if (p.money < AMMO_LEAST) return no(Deny::Money); const int spent = p.money; const f32 part = (f32)spent / (f32)price;
            for (WeaponSlot& w : p.weapons) if (w.id != WeaponId::None && ammo_deficit(w)) { int n = (int)((f32)(std::max(0, weapon_mag_size(w) - (int)w.mag) + std::max(0, weapon_reserve_max(w) - (int)w.reserve)) * part + .5f); const int in = std::min(n, std::max(0, weapon_mag_size(w) - (int)w.mag)); w.mag = (u16)(w.mag + in); w.reserve = (u16)std::min(weapon_reserve_max(w), (int)w.reserve + n - in); }
            loadout_changed(p); sim_money(s, pid, -spent, (int)Pay::Spent); s.emit({Ev::Purchase, (i16)pid, (i16)item, (u32)it->arg, s.interacts[term].pos, {}, (f32)spent}); return true;
        }
        for (WeaponSlot& w : p.weapons) if (ammo_deficit(w)) refill(w); loadout_changed(p); return pay();
    case ItemKind::Smoke: if (p.smokes >= s.caps.of(Cap::Smokes)) return no(Deny::Full); if (poor()) return no(Deny::Money); p.smokes++; return pay();
    case ItemKind::Sentry: if (p.sentries >= s.caps.of(Cap::Turrets)) return no(Deny::Full); if (poor()) return no(Deny::Money); p.sentries++; return pay();
    case ItemKind::Attachment: {
        const u16 bit = it->arg; if (gun.attach & bit) return no(Deny::Owned);
        if (poor()) return no(Deny::Money);
        if (bit & ATT_SIGHTS) gun.attach &= (u16)~ATT_SIGHTS;                               // one sight at a time
        gun.attach |= bit; loadout_changed(p); return pay(); }
    case ItemKind::Frag: if (p.frags >= s.caps.of(Cap::Frags)) return no(Deny::Full); if (poor()) return no(Deny::Money); p.frags++; return pay();
    case ItemKind::Claymore: if (p.claymores >= s.caps.of(Cap::Claymores)) return no(Deny::Full); if (poor()) return no(Deny::Money); p.claymores++; return pay();
    case ItemKind::Plate: if (p.plate_hp >= PLATE_HP * MAX_PLATES) return no(Deny::Full); if (poor()) return no(Deny::Money); add_plate(p); return pay();
    case ItemKind::Medkit: if (p.medkits >= MAX_MEDKITS) return no(Deny::Full); if (poor()) return no(Deny::Money); p.medkits++; return pay();
    case ItemKind::Callin: { int slot = p.callins[0] == CallinId::None ? 0 : p.callins[1] == CallinId::None ? 1 : -1; if (slot < 0) return no(Deny::SlotsFull); if (poor()) return no(Deny::Money); p.callins[slot] = (CallinId)it->arg; return pay(); }
    case ItemKind::SelfRevive: if (p.second_wind) return no(Deny::Owned); if (poor()) return no(Deny::Money); p.second_wind = true; return pay();
    case ItemKind::TuneUp: if (gun.tier >= 3) return no(Deny::Full); if (poor()) return no(Deny::Money); gun.tier++; refill(gun); loadout_changed(p); pay(); s.emit({Ev::Tuned, (i16)pid, (i16)gun.id, gun.tier, s.interacts[term].pos}); return true;
    case ItemKind::SellWeapon: {
        if (p.weapons[0].id == WeaponId::None || p.weapons[1].id == WeaponId::None) return no(Deny::LastGun);
        const WeaponId id = gun.id; const int value = -price; if (value <= 0) return no(Deny::WrongGun);
        gun = WeaponSlot{}; loadout_changed(p); sim_money(s, pid, value, (int)Pay::Sale); s.emit({Ev::Sold, (i16)pid, (i16)id, (u32)value, s.interacts[term].pos}); return true; }
    case ItemKind::SendCash: {
        const int amount = std::clamp<int>(r.arg ? r.arg : 500, 50, 60000); int to = r.target; if (to < 0) { f32 near = 1e9f; for (int i = 0; i < SIM_PLAYERS; i++) if (i != pid && s.players[i].active) if (const f32 d = dist(s.players[i].body.pos, p.body.pos); d < near) { near = d; to = i; } }
        if (to < 0 || to >= SIM_PLAYERS || to == pid || !s.players[to].active) return no(Deny::NoTarget);
        if (p.money < amount) return no(Deny::Money);
        sim_money(s, pid, -amount, (int)Pay::Gift); sim_money(s, to, amount, (int)Pay::Gift); s.emit({Ev::Purchase, (i16)pid, (i16)item, (u32)amount, s.interacts[term].pos, {}, (f32)amount}); return true; }
    case ItemKind::Battery: return false;                                                    // no longer sold: flashlights never run out
    case ItemKind::ClawPull: if (h.claw_t > 0 || h.claw.id != WeaponId::None) return no(Deny::NotNow); if (poor()) return no(Deny::Money); pay(); h.claw = claw_prize(s, p); h.claw_slot = slot; h.claw_t = CLAW_S; s.emit({Ev::ClawResult, (i16)pid, (i16)h.claw.id, (u32)h.claw.attach | (u32)h.claw.tier << 16, s.interacts[term].pos}); return true;
    }
    return false;
}
void shop_tick(Sim& s, f32 dt) {
    for (int i = 0; i < SIM_PLAYERS; i++) {                                                  // the claw swings, the prize drops, and then it is yours - unless you are on the floor just then
        PlayerHost& h = pv(s).ph[i]; if (h.claw.id == WeaponId::None) continue;
        h.claw_t -= dt; if (h.claw_t <= 0 && s.players[i].can_fight()) { give_weapon(s, i, h.claw, h.claw_slot); h.claw = WeaponSlot{}; h.claw_t = 0; }
    }
}
} // namespace bf
