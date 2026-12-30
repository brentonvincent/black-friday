// Black Friday - the columns of the replicated world: how each is coded, filled in on the host, and read on the other machines.
#include "game/replication_rows.h"
#include <bit>
namespace bf {
namespace rep {
namespace {
// ---- shorthands for the tables. g = group ----
constexpr Col bit(int g) { return {BIT, (u8)g, 0, 0, 1, 0, 1}; }
constexpr Col pick(int g, int last) { return {RAW, (u8)g, 0, 0, (u8)bits_for((u32)last), 0, (u32)last}; }                       // one of 0..last
constexpr Col raw(int g, int n) { return {RAW, (u8)g, 0, 0, (u8)n, 0, n < 32 ? (1u << n) - 1 : ~0u}; }
constexpr Col num(int g, int a, int b, int n) { return {NUM, (u8)g, (u8)a, (u8)b, (u8)n, 0, 0}; }
constexpr Col ring(int g, int a, int b, int n) { return {RING, (u8)g, (u8)a, (u8)b, (u8)n, 0, 0}; }
constexpr Col tick(int g, int slack = 2) { return {CLOCK, (u8)g, 4, 14, 32, (u8)slack, 0}; }
constexpr Col place(int g) { return num(g, 8, 11, POS_BITS); } constexpr Col still(int g) { return num(g, 4, 9, POS_BITS); }     // still: things that lie or stand most of the time

template <int N> using Table = std::array<Col, N>;
constexpr Table<W_COLS> world_table() {
    Table<W_COLS> c{}; c[W_PHASE] = pick(0, last_of<Phase>()); c[W_NUMBER] = num(0, 2, 6, 17); c[W_TIMER] = tick(0); c[W_BEGAN] = tick(0); c[W_SPAWN] = num(1, 2, 6, 17); c[W_ALIVE] = num(1, 2, 6, 17); c[W_KILLED] = num(1, 2, 6, 17); c[W_TOTAL] = num(1, 2, 6, 17);
    c[W_DARK] = bit(2); c[W_DARK_AT] = tick(2); c[W_SALE] = bit(2); c[W_SALE_NEXT] = bit(2); c[W_STAY] = pick(2, 7); c[W_LEAVE] = pick(2, 7); c[W_OVER] = bit(2); c[W_IN_STORE] = num(2, 2, 6, 17); c[W_SCAN] = tick(2); c[W_RAIN] = num(3, 2, 5, 8); c[W_SKY0] = raw(3, 32); c[W_SKY1] = raw(3, 32); for (int i = W_PANE0; i <= W_PANE3; i++) c[(size_t)i] = raw(4, 32); c[W_PAUSED] = raw(1, SIM_PLAYERS); c[W_BACK_IN] = tick(1); c[W_GUESTS_PAUSE] = bit(2); c[W_DOWN] = raw(2, 8); c[W_TWO] = bit(2); c[W_CAPS] = raw(2, 24);      /* how many everybody may have, four bits each */
    return c;
}
constexpr Table<P_COLS> player_table() {
    Table<P_COLS> c{}; c[P_ACTIVE] = bit(0); c[P_CONNECTED] = bit(0); c[P_SKIN] = raw(0, 8); for (int i = P_NAME; i <= P_NAME_END; i++) c[(size_t)i] = raw(0, 32);
    c[P_HEALTH] = num(1, 4, 7, 10); c[P_PLATE] = num(1, 4, 7, 10); c[P_SHIELD] = num(1, 4, 7, 10); c[P_BLEED] = tick(1); c[P_REDEEM] = num(1, 2, 4, 7); c[P_FALLS] = raw(2, 3); c[P_REVIVE] = num(1, 3, 5, 8); c[P_HURT] = tick(1); c[P_PROTECT] = tick(1); c[P_DRINK] = tick(1);
    c[P_MONEY] = num(2, 8, 13, 21); c[P_EARNED] = num(2, 8, 13, 28); for (int i : {P_KILLS, P_HEADS, P_DOWNS, P_REVIVES}) c[(size_t)i] = num(2, 1, 4, 17);
    c[P_MEDKITS] = raw(2, 3); c[P_WIND] = bit(2); c[P_FRAGS] = raw(2, 4); c[P_CLAYS] = raw(2, 4); c[P_SENTRIES] = raw(2, 4); c[P_SMOKES] = raw(2, 4); c[P_CALL0] = c[P_CALL1] = pick(2, (int)CallinId::COUNT - 1); c[P_CART] = pick(2, MAX_CARTS); c[P_READY] = bit(2);
    for (int k : {P_GUN0, P_GUN1}) { const size_t i = (size_t)k; c[i] = pick(3, (int)WeaponId::COUNT - 1); c[i + 1] = raw(3, 2); c[i + 2] = raw(3, 8); c[i + 3] = num(3, 3, 6, 11); c[i + 4] = num(3, 5, 8, 13); }
    c[P_LOADOUT] = raw(4, 8); c[P_SPAWN] = raw(4, 8); c[P_BASE] = raw(4, 32); c[P_PUT_X] = c[P_PUT_Y] = c[P_PUT_Z] = still(4); c[P_PUT_YAW] = ring(4, 5, 9, 12);
    c[P_X] = c[P_Z] = place(5); c[P_YAW] = ring(5, 7, 9, 12); c[P_PITCH] = num(5, 5, 8, 11); c[P_STEP] = ring(5, 5, 7, 8);
    c[P_Y] = num(6, 6, 9, POS_BITS); c[P_EYE] = num(6, 4, 6, 9); c[P_STANCE] = pick(6, last_of<Stance>()); c[P_GROUNDED] = bit(6); c[P_GROUND] = pick(6, (int)Surface::COUNT - 1); c[P_LEAN] = num(6, 2, 4, 6);
    c[P_SHOTS] = ring(7, 3, 6, 16); c[P_ADS] = num(7, 3, 5, 7); c[P_SPIN] = num(7, 3, 5, 6); c[P_ACT] = pick(7, last_of<Act>()); c[P_ACT_AT] = tick(7, 3); c[P_ACT_LEN] = num(7, 4, 7, 12); c[P_CUR] = bit(7); c[P_CHAMBER] = bit(7);
    c[P_LIGHT] = bit(8); c[P_COOK] = tick(8, 3); c[P_REVIVING] = pick(8, SIM_PLAYERS); c[P_USE] = num(8, 4, 8, 16); c[P_USE_T] = num(8, 3, 5, 8); c[P_MARK] = bit(8); c[P_MARK_X] = c[P_MARK_Z] = place(8); c[P_MARK_Y] = still(8); return c;
}
constexpr Table<V_COLS> map_table() { Table<V_COLS> c{}; for (int i = 0; i < V_COLS; i++) c[(size_t)i] = raw(i / 4, 32); return c; }
constexpr Table<Q_COLS> circuit_table() { Table<Q_COLS> c{}; c[Q_STATE] = pick(0, last_of<CircuitState>()); c[Q_SINCE] = tick(0); c[Q_CUT] = num(0, 2, 5, 8); return c; }
constexpr Table<D_COLS> door_table() { Table<D_COLS> c{}; c[D_OPEN] = bit(0); c[D_RING] = tick(0); return c; }
constexpr Table<L_COLS> callin_table() { Table<L_COLS> c{}; c[L_ID] = pick(0, (int)CallinId::COUNT - 1); c[L_OWNER] = pick(0, SIM_PLAYERS); c[L_X] = c[L_Y] = c[L_Z] = num(1, 9, 12, POS_BITS); c[L_YAW] = ring(1, 5, 8, 10); c[L_SINCE] = tick(0); c[L_STEP] = raw(0, 4); return c; }
constexpr Table<G_COLS> smoke_table() { Table<G_COLS> c{}; c[G_RADIUS] = raw(0, 8); c[G_X] = c[G_Y] = c[G_Z] = still(0); c[G_SINCE] = tick(0); c[G_LIFE] = raw(0, 8); c[G_GAS] = bit(0); return c; }
constexpr Table<E_COLS> enemy_table() {
    Table<E_COLS> c{}; c[E_X] = c[E_Z] = place(0); c[E_YAW] = ring(0, 5, 8, 10); c[E_AIM] = ring(0, 6, 9, 11);
    c[E_Y] = num(1, 6, 9, POS_BITS); c[E_PITCH] = num(1, 5, 8, 11); c[E_STATE] = pick(1, last_of<EState>()); c[E_SINCE] = tick(1); c[E_FLAGS] = raw(1, 8); c[E_SHOTS] = ring(1, 3, 6, 16);
    c[E_HP] = num(2, 6, 10, 24); c[E_ARMOR] = num(2, 6, 10, 24); c[E_HIT] = ring(2, 3, 5, 8); c[E_PART] = pick(2, last_of<HitPart>()); c[E_DIR] = raw(2, 12);
    c[E_ID] = raw(3, 16); c[E_TYPE] = pick(3, (int)EnemyType::COUNT - 1); c[E_TEAM] = bit(3); c[E_LOOK] = raw(3, 8); c[E_GUN] = pick(3, (int)WeaponId::COUNT - 1); c[E_HP_MAX] = num(3, 6, 10, 24); c[E_OWNER] = pick(3, SIM_PLAYERS); c[E_GOAL] = pick(3, CIRCUITS); c[E_ROPE] = num(3, 6, 9, 14); c[E_ROUNDS] = num(2, 5, 8, 11); return c;
}
constexpr Table<S_COLS> shot_table() { Table<S_COLS> c{}; c[S_X] = c[S_Y] = c[S_Z] = num(0, 9, 13, POS_BITS); c[S_VX] = c[S_VY] = c[S_VZ] = num(1, 5, 8, 12); c[S_KIND] = pick(2, last_of<ProjKind>()); c[S_ID] = raw(2, 16); c[S_OWNER] = pick(2, SIM_PLAYERS); c[S_FUSE] = tick(2); c[S_STUCK] = bit(2); c[S_TO] = pick(2, MAX_ENEMIES); c[S_REST] = bit(2); return c; }
constexpr Table<C_COLS> cart_table() { Table<C_COLS> c{}; c[C_X] = c[C_Z] = place(0); c[C_YAW] = ring(0, 5, 8, 10); c[C_Y] = num(1, 5, 9, POS_BITS); c[C_ON] = bit(1); c[C_BY] = pick(1, SIM_PLAYERS); c[C_CARGO] = raw(1, 8); c[C_CLAYS] = raw(1, 3); c[C_HP] = raw(1, 7); return c; }
constexpr Table<M_COLS> placed_table() { Table<M_COLS> c{}; c[M_ON] = bit(0); c[M_ID] = raw(0, 16); c[M_OWNER] = pick(0, SIM_PLAYERS); c[M_X] = c[M_Y] = c[M_Z] = still(0); c[M_YAW] = ring(0, 5, 8, 10); c[M_CART] = pick(0, MAX_CARTS); c[M_ARM] = tick(0); return c; }
constexpr Table<K_COLS> pickup_table() { Table<K_COLS> c{}; c[K_KIND] = pick(0, last_of<PickupKind>()); c[K_ID] = raw(0, 16); c[K_AMOUNT] = num(0, 3, 9, 17); c[K_X] = c[K_Y] = c[K_Z] = still(0); c[K_END] = tick(0); c[K_GUN] = pick(1, (int)WeaponId::COUNT - 1); c[K_TIER] = raw(1, 2); c[K_PARTS] = raw(1, 8); c[K_MAG] = num(1, 3, 6, 11); c[K_SPARE] = num(1, 5, 8, 13); return c; }
constexpr Table<I_COLS> interact_table() { Table<I_COLS> c{}; c[I_ON] = bit(0); c[I_END] = tick(0); return c; }
template <size_t N> constexpr bool described(const std::array<Col, N>& t) { for (const Col& c : t) if (!c.n || c.n > 32 || (c.type == RING && c.n > 24)) return false; return true; }
template <size_t N> constexpr int groups(const std::array<Col, N>& t) { int g = 0; for (const Col& c : t) g = std::max(g, (int)c.group + 1); return g; }
constexpr auto WORLD = world_table(); constexpr auto MAP = map_table(); constexpr auto PLAYER = player_table(); constexpr auto CIRCUIT = circuit_table(); constexpr auto DOOR = door_table(); constexpr auto CALLIN = callin_table(); constexpr auto SMOKE = smoke_table(); constexpr auto ENEMY = enemy_table(); constexpr auto SHOT = shot_table(); constexpr auto CART = cart_table(); constexpr auto PLACED = placed_table(); constexpr auto PICKUP = pickup_table(); constexpr auto INTERACT = interact_table();
static_assert(described(WORLD) && described(MAP) && described(PLAYER) && described(CIRCUIT) && described(DOOR) && described(CALLIN) && described(SMOKE) && described(ENEMY) && described(SHOT) && described(CART) && described(PLACED) && described(PICKUP) && described(INTERACT), "a column has no description");
template <size_t N> constexpr Kind kind(const std::array<Col, N>& t, int count, int exists = -1, int id = -1) { return {t.data(), (int)N, groups(t), count, exists, id}; }
constexpr std::array<Kind, RK_COUNT> all_kinds() {
    std::array<Kind, RK_COUNT> k{}; k[RK_WORLD] = kind(WORLD, 1); k[RK_MAP] = kind(MAP, 1); k[RK_PLAYER] = kind(PLAYER, SIM_PLAYERS, P_ACTIVE); k[RK_CIRCUIT] = kind(CIRCUIT, CIRCUITS); k[RK_DOOR] = kind(DOOR, MAX_DOORS); k[RK_CALLIN] = kind(CALLIN, 4, L_ID); k[RK_SMOKE] = kind(SMOKE, 12, G_RADIUS); k[RK_ENEMY] = kind(ENEMY, MAX_ENEMIES, E_STATE, E_ID);
    k[RK_SHOT] = kind(SHOT, MAX_PROJECTILES, S_KIND, S_ID); k[RK_CART] = kind(CART, MAX_CARTS, C_ON); k[RK_PLACED] = kind(PLACED, MAX_PLACED, M_ON, M_ID); k[RK_PICKUP] = kind(PICKUP, MAX_PICKUPS, K_KIND, K_ID); k[RK_INTERACT] = kind(INTERACT, MAX_INTERACTS);
    int at = 0, first = 0; for (Kind& q : k) { q.at = at; q.first = first; at += q.n * q.count; first += q.count; } return k;
}
constexpr int total(const std::array<Kind, RK_COUNT>& k, bool rows) { int n = 0; for (const Kind& q : k) n += q.count * (rows ? 1 : q.n); return n; }
static_assert(total(all_kinds(), true) == ROWS && total(all_kinds(), false) == VALUES);
f32 on_grid(i32 v) { return (f32)v / POS; }
vec3 spot(const i32* r, int x, int y, int z) { return {on_grid(r[x]), on_grid(r[y]), on_grid(r[z])}; }
void put_spot(i32* r, int x, int y, int z, vec3 p) { r[x] = whole(p.x, POS, POS_BITS); r[y] = whole(p.y, POS, POS_BITS); r[z] = whole(p.z, POS, POS_BITS); }
template <class F> void each_pane(const Sim& s, F&& f) { int n = 0; for (size_t i = 0; i < s.world.statics.size() && n < MAX_PANES; i++) if (s.world.statics[i].surface == Surface::Glass) f(n++, (i32)i); }      // number of the pane, its collision box
i32 who(int pid) { return pid >= 0 && pid < SIM_PLAYERS ? pid + 1 : 0; }
}
constexpr std::array<Kind, RK_COUNT> KINDS = all_kinds();

// ================================================================ reading ================================================================
void world_from(const i32* r, f64 t, Sim& m) {
    WaveState& w = m.wave; w.phase = (Phase)r[W_PHASE]; w.number = r[W_NUMBER]; w.timer = remains(r[W_TIMER], t); w.elapsed = std::max(0.f, age(r[W_BEGAN], t)); w.to_spawn = r[W_SPAWN]; w.alive = r[W_ALIVE]; w.killed = r[W_KILLED]; w.total = r[W_TOTAL];
    w.blackout = r[W_DARK]; w.blackout_t = r[W_DARK_AT] ? age(r[W_DARK_AT], t) : 0.f; w.flash_sale = r[W_SALE]; w.flash_sale_next = r[W_SALE_NEXT]; w.votes_stay = (u8)r[W_STAY]; w.votes_leave = (u8)r[W_LEAVE]; w.over = r[W_OVER]; w.in_store = (f32)r[W_IN_STORE]; m.scan_t = remains(r[W_SCAN], t); m.paused = (u8)r[W_PAUSED]; m.back_in = remains(r[W_BACK_IN], t); m.guests_pause = r[W_GUESTS_PAUSE]; m.down_pick = (u8)r[W_DOWN]; m.two_kills = r[W_TWO]; for (int i = 0; i < (int)Cap::COUNT; i++) m.caps.n[i] = (u8)(r[W_CAPS] >> (4 * i) & 15); m.rain = (f32)r[W_RAIN] / 100.f;
    u32 gone[2] = {}; for (const u8 n : m.skylights_broken) if (n < 64) gone[n / 32] |= 1u << (n % 32);
    if (gone[0] != (u32)r[W_SKY0] || gone[1] != (u32)r[W_SKY1]) { m.skylights_broken.clear(); for (int i = 0; i < 64; i++) if ((u32)r[W_SKY0 + i / 32] >> (i % 32) & 1) m.skylights_broken.push_back((u8)i); }
}
void map_from(const i32* r, Sim& m) { for (int i = 0; i < MAP_STATE; i++) m.map_state[i] = (u32)r[V_FIRST + i]; }
// Which windows have burst, also for somebody who joins late: his bullets shall not burst them a second time. One that is whole again means that a new match has begun, then only the host's list counts.
// Otherwise a window that only this machine knows about stays: my own bullet burst it and the host is about to hear of it.
void panes_from(const i32* r, u32 (&seen)[4], Sim& m) {
    bool news = false, mended = false; int burst = 0; for (int i = 0; i < 4; i++) { const u32 b = (u32)r[W_PANE0 + i]; news |= b != seen[i]; mended |= (seen[i] & ~b) != 0; burst += std::popcount(b); seen[i] = b; }
    if (!m.priv) return;
    auto& gone = pv(m).glass_shot; if (mended) gone.clear();
    if (news || burst > (int)gone.size()) each_pane(m, [&](int n, i32 box) { if (seen[n / 32] >> (n % 32) & 1) sim_pane_gone(m, box); });
}
void circuit_from(const i32* r, f64 t, Circuit& c) { c.state = (CircuitState)r[Q_STATE]; c.t = r[Q_SINCE] ? std::max(0.f, age(r[Q_SINCE], t)) : 0.f; c.cut = (f32)r[Q_CUT] / 100.f; }
void door_from(const i32* r, f64 t, DoorState& d) { d.want_open = r[D_OPEN]; d.ring = remains(r[D_RING], t); }
void callin_from(const i32* r, f64 t, ActiveCallin& c) { c = ActiveCallin{}; if (!r[L_ID]) return; c.id = (CallinId)r[L_ID]; c.owner = (i8)(r[L_OWNER] - 1); c.pos = spot(r, L_X, L_Y, L_Z); c.yaw = unturn(r[L_YAW], 10); c.t = std::max(0.f, age(r[L_SINCE], t)); c.step = (u8)r[L_STEP]; }
void smoke_from(const i32* r, f64 t, SmokeCloud& c) { c = SmokeCloud{}; if (!r[G_RADIUS]) return; c.radius = (f32)r[G_RADIUS] / 16.f; c.pos = spot(r, G_X, G_Y, G_Z); c.t = std::max(0.f, age(r[G_SINCE], t)); c.life = (f32)r[G_LIFE] / 4.f; c.gas = r[G_GAS]; }
void enemy_from(const i32* r, f64 t, Enemy& e) {
    if (!r[E_STATE]) { if (e.active() || e.id) e = Enemy{}; return; }
    if (e.id != (u16)r[E_ID]) e = Enemy{};
    e.id = (u16)r[E_ID]; e.type = (EnemyType)r[E_TYPE]; e.team = (u8)r[E_TEAM]; e.look = (u8)r[E_LOOK]; e.gun = (WeaponId)r[E_GUN]; e.hp_max = (f32)r[E_HP_MAX]; e.owner = (i8)(r[E_OWNER] - 1); e.goal = (i8)(r[E_GOAL] - 1); e.rope_y = (f32)r[E_ROPE] / ROPE; e.rounds = (u16)std::max(0, r[E_ROUNDS]);
    e.pos = spot(r, E_X, E_Y, E_Z); e.yaw = unturn(r[E_YAW], 10); e.aim_yaw = unturn(r[E_AIM], 11); e.aim_pitch = (f32)r[E_PITCH] / PITCH; e.state = (EState)r[E_STATE]; e.state_t = age(r[E_SINCE], t); e.flags = (u8)r[E_FLAGS]; e.shot_seq = (u16)r[E_SHOTS];
    e.hp = (f32)r[E_HP]; e.armor = (f32)r[E_ARMOR]; e.hit_seq = (u8)r[E_HIT]; e.hit_part = (u8)r[E_PART]; e.hit_dir = e.hit_seq ? dir_from(r[E_DIR], 6) : vec3{};
}
void shot_from(const i32* r, f64 t, Projectile& q) {
    if (!r[S_KIND]) { if (q.kind != ProjKind::None) q = Projectile{}; return; }
    if (q.id != (u16)r[S_ID]) q = Projectile{};
    q.kind = (ProjKind)r[S_KIND]; q.id = (u16)r[S_ID]; q.owner = (i8)(r[S_OWNER] - 1); q.body.pos = spot(r, S_X, S_Y, S_Z); q.body.vel = vec3{(f32)r[S_VX], (f32)r[S_VY], (f32)r[S_VZ]} / SPEED; q.fuse = r[S_FUSE] ? (f32)((r[S_FUSE] - t) / 60.) : 0.f; q.stuck = r[S_STUCK]; q.stuck_to = (i16)(r[S_TO] - 1); q.body.resting = r[S_REST];
    q.body.radius = q.kind == ProjKind::SmokeCan ? .035f : q.kind == ProjKind::Frag ? .045f : .02f;
}
void cart_from(const i32* r, int index, Cart& c) { if (!r[C_ON]) { if (c.active) c = Cart{}; return; } c.active = true; c.body.pos = spot(r, C_X, C_Y, C_Z); c.body.yaw = unturn(r[C_YAW], 10); c.body.user = cart_tag(index); c.pushed_by = (i8)(r[C_BY] - 1); c.cargo = (u8)r[C_CARGO]; c.claymores = (u8)r[C_CLAYS]; c.hp = (f32)r[C_HP]; }
void placed_from(const i32* r, f64 t, const Sim& m, Placed& q) {
    q = Placed{}; if (!r[M_ON]) return;
    q.active = true; q.id = (u16)r[M_ID]; q.owner = (i8)(r[M_OWNER] - 1); q.cart = (i8)(r[M_CART] - 1); q.pos = spot(r, M_X, M_Y, M_Z); q.yaw = unturn(r[M_YAW], 10); q.arm = remains(r[M_ARM], t);
    if (q.cart >= 0 && m.carts[q.cart].active) { const CartBody& c = m.carts[q.cart].body; q.pos = c.pos + vec3{0, .55f, 0}; q.yaw = c.yaw; }
}
void pickup_from(const i32* r, f64 t, Pickup& q) { q = Pickup{}; if (!r[K_KIND]) return; q.kind = (PickupKind)r[K_KIND]; q.id = (u16)r[K_ID]; q.amount = (u16)r[K_AMOUNT]; q.pos = spot(r, K_X, K_Y, K_Z); q.ttl = r[K_END] ? remains(r[K_END], t) : 1e6f; if (q.kind == PickupKind::Gun) q.gun = {(WeaponId)r[K_GUN], (u8)r[K_TIER], (u16)r[K_PARTS], (u16)std::max(0, r[K_MAG]), (u16)std::max(0, r[K_SPARE])}; }
void interact_from(const i32* r, f64 t, Interact& i) { i.available = r[I_ON]; i.cooldown = remains(r[I_END], t); }
void guns_from(const i32* r, WeaponSlot (&g)[2]) { for (int k = 0; k < 2; k++) { const i32* q = r + (k ? P_GUN1 : P_GUN0); g[k] = {(WeaponId)q[0], (u8)q[1], (u16)q[2], (u16)std::max(0, q[3]), (u16)std::max(0, q[4])}; } }
static void who_from(const i32* r, Player& p) { p.connected = r[P_CONNECTED]; p.skin = (u8)r[P_SKIN]; std::memcpy(p.name, r + P_NAME, sizeof p.name); p.name[sizeof p.name - 1] = 0; static_assert(sizeof p.name == 4 * (P_NAME_END - P_NAME + 1)); }
static void life_from(const i32* r, f64 t, Player& p) { p.health = (f32)r[P_HEALTH] / HP; p.plate_hp = (f32)r[P_PLATE] / HP; p.plates = (u8)std::ceil(p.plate_hp / PLATE_HP - 1e-4f); p.shield = (f32)r[P_SHIELD]; p.redeem = (f32)r[P_REDEEM] / 60.f; p.falls = (u8)r[P_FALLS]; p.bleed = r[P_BLEED] ? std::max(.01f, remains(r[P_BLEED], t)) : 0.f; p.since_hurt = std::max(0.f, age(r[P_HURT], t)); p.spawn_protect = remains(r[P_PROTECT], t); }
static void bag_from(const i32* r, f64 t, Player& p) {
    p.money = r[P_MONEY]; p.earned = r[P_EARNED]; p.kills = (u16)r[P_KILLS]; p.headshots = (u16)r[P_HEADS]; p.downs = (u16)r[P_DOWNS]; p.revives = (u16)r[P_REVIVES]; p.medkits = (u8)r[P_MEDKITS]; p.second_wind = r[P_WIND]; p.frags = (u8)r[P_FRAGS]; p.claymores = (u8)r[P_CLAYS]; p.sentries = (u8)r[P_SENTRIES]; p.smokes = (u8)r[P_SMOKES]; p.callins[0] = (CallinId)r[P_CALL0]; p.callins[1] = (CallinId)r[P_CALL1];
    p.cart = (i8)(r[P_CART] - 1); p.ready = r[P_READY]; p.drink_t = remains(r[P_DRINK], t);
}
void own_from(const i32* a, const i32* n, f64 t, Player& p) {
    p.active = a[P_ACTIVE] && n[P_ACTIVE]; if (!p.active) return;
    who_from(n, p); life_from(a, t, p); bag_from(n, t, p); if (p.reviving < 0) p.revive_t = p.bleed > 0 ? (f32)a[P_REVIVE] / 127.f : 0.f;
}
void player_from(const i32* r, f64 t, Player& p) {
    if (!r[P_ACTIVE]) { if (p.active) p = Player{}; return; }
    p.active = true; who_from(r, p); life_from(r, t, p); bag_from(r, t, p); guns_from(r, p.weapons);
    p.body.pos = spot(r, P_X, P_Y, P_Z); p.yaw = unturn(r[P_YAW], 12); p.pitch = (f32)r[P_PITCH] / PITCH; p.step_phase = (f32)r[P_STEP] / 128.f; p.eye = (f32)r[P_EYE] / 100.f; p.stance = (Stance)r[P_STANCE]; p.body.height = height_of(p.stance); p.body.grounded = r[P_GROUNDED]; p.body.ground = (Surface)r[P_GROUND]; p.lean = clampf((f32)r[P_LEAN] / 31.f, -1.f, 1.f);
    p.shot_seq = (u16)r[P_SHOTS]; p.ads = (f32)r[P_ADS] / 63.f; p.spin = (f32)r[P_SPIN] / 31.f; p.act = (Act)r[P_ACT]; p.act_t = p.act == Act::None ? 0.f : std::max(0.f, age(r[P_ACT_AT], t)); p.act_len = (f32)r[P_ACT_LEN] / 100.f; p.cur = (u8)r[P_CUR]; p.chambered = r[P_CHAMBER];
    p.flashlight = r[P_LIGHT]; p.cook = r[P_COOK] ? std::max(.01f, age(r[P_COOK], t)) : 0.f; p.reviving = (i8)(r[P_REVIVING] - 1); p.revive_t = (f32)r[P_REVIVE] / 127.f; p.use_target = (i16)r[P_USE]; p.use_t = (f32)r[P_USE_T] / 100.f; p.marking = r[P_MARK]; p.mark_pos = spot(r, P_MARK_X, P_MARK_Y, P_MARK_Z);
}
void place_from(const i32* r, Player& p) {                                                  // the same as place_player() on the host
    const f32 radius = p.body.radius; p.body = CharBody{}; p.body.radius = radius; p.body.pos = spot(r, P_PUT_X, P_PUT_Y, P_PUT_Z); p.body.grounded = true; p.yaw = unturn(r[P_PUT_YAW], 12); p.pitch = 0; p.recoil_p = p.recoil_y = 0; p.stance = Stance::Stand; p.eye = EYE_STAND; p.stamina = 1;
}
} // namespace rep
using namespace rep;

// ================================================================ filling in ================================================================
void world_pack(const Sim& s, int me, const OwnNote* own, WorldState& out) {
    out.tick = s.tick; out.v.assign(VALUES, 0); const u32 now = s.tick; auto row = [&](RowKind k, int i) { return out.row(k, i); };
    { i32* r = row(RK_WORLD, 0); const WaveState& w = s.wave; auto n16 = [](int v) { return std::clamp(v, -65535, 65535); };
      r[W_PHASE] = (i32)w.phase; r[W_NUMBER] = n16(w.number); r[W_TIMER] = until(now, w.timer); r[W_BEGAN] = since(now, w.elapsed); r[W_SPAWN] = n16(w.to_spawn); r[W_ALIVE] = n16(w.alive); r[W_KILLED] = n16(w.killed); r[W_TOTAL] = n16(w.total); r[W_DARK] = w.blackout; r[W_DARK_AT] = w.blackout ? since(now, w.blackout_t) : 0;
      r[W_SALE] = w.flash_sale; r[W_SALE_NEXT] = w.flash_sale_next; r[W_STAY] = std::min<int>(w.votes_stay, 7); r[W_LEAVE] = std::min<int>(w.votes_leave, 7); r[W_OVER] = w.over; r[W_IN_STORE] = (i32)w.in_store; r[W_SCAN] = until(now, s.scan_t); r[W_PAUSED] = s.paused; r[W_BACK_IN] = until(now, s.back_in); r[W_GUESTS_PAUSE] = s.guests_pause; r[W_DOWN] = s.down_pick; r[W_TWO] = s.two_kills; for (int i = 0; i < (int)Cap::COUNT; i++) r[W_CAPS] |= std::min<int>(s.caps.n[i], 15) << (4 * i); r[W_RAIN] = whole(sat(s.rain), 100, 8); for (const u8 n : s.skylights_broken) if (n < 64) r[W_SKY0 + n / 32] = (i32)((u32)r[W_SKY0 + n / 32] | 1u << (n % 32));
      if (s.priv && !pv(s).glass_shot.empty()) { const auto& gone = pv(s).glass_shot; each_pane(s, [&](int n, i32 box) { if (std::find(gone.begin(), gone.end(), box) != gone.end()) r[W_PANE0 + n / 32] = (i32)((u32)r[W_PANE0 + n / 32] | 1u << (n % 32)); }); } }
    for (int i = 0; i < SIM_PLAYERS; i++) if (const Player& p = s.players[i]; p.active) {
        i32* r = row(RK_PLAYER, i); r[P_ACTIVE] = 1; r[P_CONNECTED] = p.connected; r[P_SKIN] = p.skin; std::memcpy(r + P_NAME, p.name, sizeof p.name);
        r[P_HEALTH] = round_up(p.health, HP, 511); r[P_PLATE] = round_up(p.plate_hp, HP, 511); r[P_SHIELD] = round_up(p.shield, 1, 511); r[P_BLEED] = until(now, p.bleed); r[P_REDEEM] = (i32)std::lround(sat(p.redeem) * 60.f); r[P_FALLS] = std::min<int>(p.falls, 7); r[P_HURT] = since(now, std::min(p.since_hurt, 60.f)); if (p.since_hurt > 60.f) r[P_HURT] = 1 - 3600;           // long ago: a constant, so that it does not run
        r[P_PROTECT] = until(now, p.spawn_protect); r[P_DRINK] = until(now, p.drink_t); r[P_REVIVE] = whole(sat(p.revive_t), 127, 8);
        r[P_MONEY] = std::clamp(p.money, 0, 999999); r[P_EARNED] = std::clamp(p.earned, 0, 99999999); r[P_KILLS] = p.kills; r[P_HEADS] = p.headshots; r[P_DOWNS] = p.downs; r[P_REVIVES] = p.revives; r[P_MEDKITS] = std::min<int>(p.medkits, 7); r[P_WIND] = p.second_wind; r[P_FRAGS] = std::min<int>(p.frags, 15); r[P_CLAYS] = std::min<int>(p.claymores, 15); r[P_SENTRIES] = std::min<int>(p.sentries, 15); r[P_SMOKES] = std::min<int>(p.smokes, 15);
        r[P_CALL0] = (i32)p.callins[0]; r[P_CALL1] = (i32)p.callins[1]; r[P_CART] = p.cart >= 0 && p.cart < MAX_CARTS ? p.cart + 1 : 0; r[P_READY] = p.ready;
        const bool mine = i == me; const WeaponSlot* guns = mine && own ? own->guns : p.weapons; for (int k = 0; k < 2; k++) { i32* q = r + (k ? P_GUN1 : P_GUN0); const WeaponSlot& g = guns[k]; q[0] = (i32)g.id; if (g.id == WeaponId::None) continue; q[1] = g.tier & 3; q[2] = g.attach & 255; q[3] = std::min<int>(g.mag, 1023); q[4] = std::min<int>(g.reserve, 4095); }
        if (mine) { r[P_LOADOUT] = p.loadout_seq; r[P_SPAWN] = p.spawn_seq; r[P_BASE] = own ? (i32)own->base : 0; r[P_CUR] = (own ? own->cur : p.cur) & 1; const vec3 at = own ? own->put : p.body.pos; r[P_PUT_X] = whole(at.x, POS, POS_BITS); r[P_PUT_Y] = whole(at.y, POS, POS_BITS); r[P_PUT_Z] = whole(at.z, POS, POS_BITS); r[P_PUT_YAW] = turn(own ? own->put_yaw : p.yaw, 12); continue; }
        put_spot(r, P_X, P_Y, P_Z, p.body.pos); r[P_YAW] = turn(p.yaw, 12); r[P_PITCH] = whole(p.pitch, PITCH, 11); r[P_STEP] = (i32)std::lround(p.step_phase * 128.f) & 255; r[P_EYE] = whole(p.eye, 100, 9); r[P_STANCE] = (i32)p.stance; r[P_GROUNDED] = p.body.grounded; r[P_GROUND] = std::min((i32)p.body.ground, (i32)Surface::COUNT - 1); r[P_LEAN] = whole(clampf(p.lean, -1.f, 1.f), 31, 6);
        r[P_SHOTS] = p.shot_seq; r[P_ADS] = whole(sat(p.ads), 63, 7); r[P_SPIN] = whole(sat(p.spin), 31, 6); r[P_ACT] = (i32)p.act; if (p.act != Act::None) { r[P_ACT_AT] = since(now, p.act_t); r[P_ACT_LEN] = whole(p.act_len, 100, 12); } r[P_CUR] = p.cur & 1; r[P_CHAMBER] = p.chambered; r[P_LIGHT] = p.flashlight; r[P_COOK] = p.cook > 0 ? since(now, p.cook) : 0;
        r[P_REVIVING] = who(p.reviving); r[P_USE] = std::max<int>(p.use_target, -1); r[P_USE_T] = whole(sat(p.use_t), 100, 8); r[P_MARK] = p.marking; if (p.marking) put_spot(r, P_MARK_X, P_MARK_Y, P_MARK_Z, p.mark_pos);
    }
    { i32* r = row(RK_MAP, 0); for (int i = 0; i < MAP_STATE; i++) r[V_FIRST + i] = (i32)s.map_state[i]; }
    for (int i = 0; i < CIRCUITS; i++) { i32* r = row(RK_CIRCUIT, i); const Circuit& c = s.circuits[i]; r[Q_STATE] = (i32)c.state; r[Q_SINCE] = since(now, std::min(c.t, 60.f)); if (c.t > 60.f) r[Q_SINCE] = 1 - 3600; r[Q_CUT] = whole(sat(c.cut), 100, 8); }
    for (int i = 0; i < std::min(s.door_count, MAX_DOORS); i++) { i32* r = row(RK_DOOR, i); r[D_OPEN] = s.doors[i].want_open; r[D_RING] = until(now, s.doors[i].ring); }
    for (int i = 0; i < 4; i++) if (const ActiveCallin& c = s.callins[i]; c.id != CallinId::None) { i32* r = row(RK_CALLIN, i); r[L_ID] = (i32)c.id; r[L_OWNER] = who(c.owner); put_spot(r, L_X, L_Y, L_Z, c.pos); r[L_YAW] = turn(c.yaw, 10); r[L_SINCE] = since(now, c.t); r[L_STEP] = std::min<int>(c.step, 15); }
    for (int i = 0; i < 12; i++) if (const SmokeCloud& c = s.smokes[i]; c.radius > 0) { i32* r = row(RK_SMOKE, i); r[G_RADIUS] = round_up(c.radius, 16, 255); put_spot(r, G_X, G_Y, G_Z, c.pos); r[G_SINCE] = since(now, c.t); r[G_LIFE] = round_up(c.life, 4, 255); r[G_GAS] = c.gas; }
    for (int i = 0; i < MAX_ENEMIES; i++) if (const Enemy& e = s.enemies[i]; e.active()) {
        i32* r = row(RK_ENEMY, i); put_spot(r, E_X, E_Y, E_Z, e.pos); r[E_YAW] = turn(e.yaw, 10); r[E_AIM] = turn(e.aim_yaw, 11); r[E_PITCH] = whole(e.aim_pitch, PITCH, 11); r[E_STATE] = (i32)e.state; r[E_SINCE] = since(now, std::min(e.state_t, 60.f)); if (e.state_t > 60.f) r[E_SINCE] = 1 - 3600; r[E_FLAGS] = e.flags; r[E_SHOTS] = e.shot_seq;
        r[E_HP] = round_up(e.hp, 1, 8000000); r[E_ARMOR] = round_up(e.armor, 1, 8000000); r[E_HP_MAX] = round_up(e.hp_max, 1, 8000000); r[E_HIT] = e.hit_seq; if (e.hit_seq) { r[E_PART] = std::min<int>(e.hit_part, last_of<HitPart>()); r[E_DIR] = dir_code(e.hit_dir, 6); }
        r[E_ID] = e.id; r[E_TYPE] = (i32)e.type; r[E_TEAM] = e.team & 1; r[E_LOOK] = e.look; r[E_GUN] = (i32)e.gun; r[E_OWNER] = who(e.owner); r[E_GOAL] = e.goal >= 0 && e.goal < CIRCUITS ? e.goal + 1 : 0; r[E_ROPE] = whole(e.rope_y, ROPE, 14); r[E_ROUNDS] = std::min<int>(e.rounds, 1023);
    }
    for (int i = 0; i < MAX_PROJECTILES; i++) if (const Projectile& q = s.projectiles[i]; q.kind != ProjKind::None) {
        i32* r = row(RK_SHOT, i); put_spot(r, S_X, S_Y, S_Z, q.body.pos); if (!q.stuck && !q.body.resting) { r[S_VX] = whole(q.body.vel.x, SPEED, 12); r[S_VY] = whole(q.body.vel.y, SPEED, 12); r[S_VZ] = whole(q.body.vel.z, SPEED, 12); }
        r[S_KIND] = (i32)q.kind; r[S_ID] = q.id; r[S_OWNER] = who(q.owner); r[S_FUSE] = since(now, -std::max(q.fuse, -100.f)); r[S_STUCK] = q.stuck; r[S_TO] = q.stuck_to >= 0 && q.stuck_to < MAX_ENEMIES ? q.stuck_to + 1 : 0; r[S_REST] = q.body.resting;
    }
    for (int i = 0; i < MAX_CARTS; i++) if (const Cart& c = s.carts[i]; c.active) { i32* r = row(RK_CART, i); r[C_ON] = 1; put_spot(r, C_X, C_Y, C_Z, c.body.pos); r[C_YAW] = turn(c.body.yaw, 10); r[C_BY] = who(c.pushed_by); r[C_CARGO] = c.cargo; r[C_CLAYS] = std::min<int>(c.claymores, 7); r[C_HP] = round_up(c.hp, 1, 127); }
    for (int i = 0; i < MAX_PLACED; i++) if (const Placed& q = s.placed[i]; q.active) { i32* r = row(RK_PLACED, i); r[M_ON] = 1; r[M_ID] = q.id; r[M_OWNER] = who(q.owner); r[M_CART] = q.cart >= 0 && q.cart < MAX_CARTS ? q.cart + 1 : 0; r[M_ARM] = until(now, q.arm); if (!r[M_CART]) { put_spot(r, M_X, M_Y, M_Z, q.pos); r[M_YAW] = turn(q.yaw, 10); } }       // riding in a cart: the cart says where
    for (int i = 0; i < MAX_PICKUPS; i++) if (const Pickup& q = s.pickups[i]; q.kind != PickupKind::None) { i32* r = row(RK_PICKUP, i); r[K_KIND] = (i32)q.kind; r[K_ID] = q.id; r[K_AMOUNT] = q.amount; put_spot(r, K_X, K_Y, K_Z, q.pos); r[K_END] = q.ttl > 600 ? 0 : until(now, std::max(q.ttl, .02f)); if (q.kind == PickupKind::Gun) { r[K_GUN] = (i32)q.gun.id; r[K_TIER] = q.gun.tier & 3; r[K_PARTS] = q.gun.attach & 255; r[K_MAG] = std::min<int>(q.gun.mag, 1023); r[K_SPARE] = std::min<int>(q.gun.reserve, 4095); } }
    for (int i = 0; i < std::min(MAX_INTERACTS, (int)s.interacts.size()); i++) { i32* r = row(RK_INTERACT, i); r[I_ON] = s.interacts[(size_t)i].available; r[I_END] = until(now, s.interacts[(size_t)i].cooldown); }
}
} // namespace bf
