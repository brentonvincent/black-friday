// Black Friday - how a player moves, uses things, gets hurt and gets helped up.
// player_tick() runs on the machine of that player only. It changes nothing but this player, and speaks through claims, events and the outbox.
#include "game/rules.h"
#include "game/falls.h"
namespace bf {
namespace {
PlayerCmd clean(PlayerCmd c) {
    auto ok = [](f32 v, f32 lim) { return std::isfinite(v) ? clampf(v, -lim, lim) : 0.f; };
    c.move_x = ok(c.move_x, 1); c.move_y = ok(c.move_y, 1); c.yaw = std::isfinite(c.yaw) ? wrap_pi(c.yaw) : 0; c.pitch = ok(c.pitch, 170 * DEG);      /* the angle of the mouse: with a long burst in the shoulder it is far below what he sees. The view itself ends at 89 degrees, see aim_tick() */
    if (const f32 l = std::sqrt(c.move_x * c.move_x + c.move_y * c.move_y); l > 1) { c.move_x /= l; c.move_y /= l; }
    return c;
}
f32 stance_height(Stance s) { return s == Stance::Crouch || s == Stance::Mantle ? H_CROUCH : s == Stance::Slide ? H_SLIDE : s == Stance::Downed || s == Stance::Dead ? H_DOWNED : H_STAND; }
f32 stance_eye(Stance s) { return s == Stance::Crouch ? EYE_CROUCH : s == Stance::Slide ? EYE_SLIDE : s == Stance::Mantle ? 1.3f : s == Stance::Downed ? EYE_DOWNED : s == Stance::Dead ? .25f : s == Stance::Climb ? EYE_STAND - .10f : EYE_STAND; }
void set_stance(Player& p, Stance st) { p.stance = st; p.body.height = stance_height(st); }
bool can_stand(const Sim& s, const Player& p) { return char_fits(s.world, p.body.pos, p.body.radius - .01f, H_STAND, p.body.ignore); }

// The crouch key works as "hold" or as "toggle", whichever the input layer makes of it: `level` is the state it reports, and a key press always flips what we were doing.
// Sprinting or jumping out of a crouch overrides a level that is still on until the key is used again. A toggle that was left behind like that then says the opposite of what we do;
// a held key can never be down before it is pressed, so this case is easy to tell apart, and the press wins over the level.
bool wants_crouch(const PlayerCmd& c, PlayerLocal& l) {
    const bool level = c.down & BTN_CROUCH, stale = l.crouch_level; l.crouch_level = level;
    if (c.pressed & BTN_CROUCH) { l.crouch_want = !l.crouch_want; l.crouch_latch = l.crouch_want && (!level || stale); l.crouch_ignore = level && !l.crouch_want; }
    else { if (!level) l.crouch_ignore = false; l.crouch_want = (level && !l.crouch_ignore) || l.crouch_latch; }
    return l.crouch_want;
}
void force_up(const PlayerCmd& c, PlayerLocal& l) { l.crouch_latch = l.crouch_want = false; l.crouch_ignore = c.down & BTN_CROUCH; }

bool try_mantle(Sim& s, Player& p, PlayerLocal& l) {
    vec3 top; if (!find_mantle(s.world, p.body, forward_of(p.yaw), MANTLE_MAX, top)) return false;
    if (top.y - p.body.pos.y < .25f) return false;                                        // char_move steps up on its own
    p.mantle_from = p.body.pos; p.mantle_to = top; l.mantle_t = 0; l.mantle_len = .24f + .17f * std::max(.3f, top.y - p.body.pos.y);
    set_stance(p, Stance::Mantle); p.body.vel = {}; l.jump_buf = 0; l.sprinting = false; l.cart_let_go = true; return true;
}
void mantle_tick(Sim& s, Player& p, PlayerLocal& l, f32 dt) {
    l.mantle_t += dt; const f32 k = sat(l.mantle_t / l.mantle_len); vec3 q = lerp(p.mantle_from, p.mantle_to, smooth01((k - .28f) / .72f)); q.y = lerpf(p.mantle_from.y, p.mantle_to.y, smooth01(k * 1.5f));
    p.body.pos = q; p.body.grounded = false; p.body.vel = {};
    if (k < 1) return;
    p.body.pos = p.mantle_to; p.body.grounded = true; set_stance(p, Stance::Crouch); if (can_stand(s, p)) set_stance(p, Stance::Stand);
    p.body.vel = forward_of(p.yaw) * 2.6f;                                                  // keep the flow instead of stopping dead on top
}

// ---- ladders: walk into one and you climb it, walk out over the edge above and you climb down, jump and you let go, crouch and you slide ----
constexpr f32 CLIMB_UP = 2.4f, CLIMB_DOWN = 3.1f, CLIMB_SLIDE = 6.5f, CLIMB_OVER = .95f;      // CLIMB_OVER: so far below the edge he pulls himself up over it
int ladder_ahead(const Sim& s, const Player& p, vec3 wish) {
    for (int i = 0; i < (int)s.ladders.size(); i++) {
        const Ladder& q = s.ladders[(size_t)i]; const vec3 dir = forward_of(q.yaw), v = p.body.pos - q.foot; const f32 in = dot(v, dir), push = dot(wish, dir), room = p.body.radius + CLIMB_GAP;
        if (std::fabs(dot(v, right_of(q.yaw))) > q.width * .5f + .15f) continue;
        if (v.y > -.4f && v.y < q.height - .6f && in < .05f && in > -room - .20f && push > .5f && dot(forward_of(p.yaw), dir) > .35f) return i;      // from the front
        if (std::fabs(v.y - q.height) < .4f && in > -room && in < .34f && push < -.5f) return i;                                                          // from above, out over the edge
    }
    return -1;
}
void climb_start(Sim& s, Player& p, PlayerLocal& l, const PlayerCmd& c, int i) {
    const Ladder& q = s.ladders[(size_t)i]; const bool above = p.body.pos.y - q.foot.y > q.height - .5f;
    if (p.act != Act::None) act_start(p, l, Act::None, 0);
    force_up(c, l); set_stance(p, Stance::Climb); l.ladder = i; l.climb_in = 0; l.climb_len = above ? .45f : .16f; l.climb_from = p.body.pos; l.climb_y = above ? q.foot.y + q.height - CLIMB_OVER - .05f : std::max(p.body.pos.y, q.foot.y) + .06f;
    l.climb_turned = false; l.rung = 0; l.jump_buf = 0; l.sprinting = l.slide_on_landing = false; l.cart_let_go = true; p.marking = false; p.ads = 0; p.body.vel = {}; p.body.grounded = false;
}
void climb_tick(Sim& s, int pid, const PlayerCmd& c, f32 dt) {
    Player& p = s.players[pid]; PlayerLocal& l = pv(s).local[pid]; CharBody& b = p.body; const bool drink = p.drink_t > 0;
    auto leave = [&](vec3 vel) { set_stance(p, Stance::Stand); l.ladder = -1; b.vel = vel; };
    if (l.ladder < 0 || l.ladder >= (int)s.ladders.size()) { leave({}); return; }
    const Ladder& q = s.ladders[(size_t)l.ladder]; const vec3 dir = forward_of(q.yaw), look = forward_of(p.yaw); const vec3 on = q.foot - dir * (b.radius + CLIMB_GAP); const f32 top = q.foot.y + q.height, y0 = b.pos.y;
    p.stamina = 1;
    l.air_t = 0; l.coyote = 9; b.grounded = false; b.smooth_y = 0; const bool slides = wants_crouch(c, l);
    if (l.climb_in < 1) {                                                                   // getting on. From above: to the middle between the rails, out over the edge, and only then down
        l.climb_in = std::min(1.f, l.climb_in + dt / l.climb_len); const bool down = l.climb_from.y > l.climb_y + .3f; const f32 k = l.climb_in, o = smooth01(down ? (k - .08f) * 2.2f : k * 1.7f), d = smooth01(down ? (k - .46f) / .54f : (k - .3f) / .7f), mid = down ? smooth01(k * 3.6f) : o;
        const vec3 side = right_of(q.yaw), way = flat(on - l.climb_from), at = l.climb_from + side * (dot(way, side) * mid) + dir * (dot(way, dir) * o); b.pos = {at.x, lerpf(l.climb_from.y, l.climb_y, d), at.z}; b.vel = {0, (b.pos.y - y0) / dt, 0}; l.jump_buf = 0;
    } else if (l.jump_buf > 0) {
        l.jump_buf = 0; l.ladder_wait = .5f; leave(dot(look, dir) < .2f ? look * 3.8f + vec3{0, 3.6f, 0} : dir * -2.6f + vec3{0, 1.8f, 0});      // off into the way he looks, or just backwards
    } else {
        // W leads up. Whoever looks out from the ladder, or down past his feet, gets down with it.
        if (p.pitch > -30 * DEG) l.climb_turned = false; else if (p.pitch < -42 * DEG && y0 > q.foot.y + 1.2f) l.climb_turned = true;
        const f32 way = c.move_y * (dot(look, dir) < -.2f || l.climb_turned ? -1.f : 1.f), quick = drink ? 1.4f : (c.down & BTN_SPRINT) ? 1.25f : 1.f; f32 v = slides ? -CLIMB_SLIDE : way > 0 ? way * CLIMB_UP * quick : way * CLIMB_DOWN * quick;
        for (int i = 0; i < SIM_PLAYERS; i++) if (const Player& o = s.players[i]; i != pid && o.alive() && dist_xz(o.body.pos, on) < .45f) { const f32 d = o.body.pos.y - y0; if ((v > 0 && d > 0 && d < 1.95f) || (v < 0 && d < 0 && d > -1.95f)) v = 0; }      // one after the other
        b.vel = {0, v, 0}; b.pos = {on.x, y0 + v * dt, on.z};
        if (v > 0 && b.pos.y >= top - CLIMB_OVER) {
            const vec3 land = q.foot + dir * (b.radius + .26f) + vec3{0, q.height, 0}; b.pos.y = std::max(y0, top - CLIMB_OVER);
            if (char_fits(s.world, land + vec3{0, .03f, 0}, b.radius - .01f, H_CROUCH, b.ignore)) { p.mantle_from = b.pos; p.mantle_to = land; l.mantle_t = 0; l.mantle_len = .40f; l.ladder = -1; set_stance(p, Stance::Mantle); } else b.vel = {};      // no room up there: he waits
        } else if (v < 0 && b.pos.y <= q.foot.y) {
            b.pos.y = q.foot.y; leave({}); b.grounded = true; l.ladder_wait = .35f; force_up(c, l); if (v < -CLIMB_DOWN * 1.45f) { l.land_slow = .16f; SimEvent e{Ev::Land, (i16)pid}; e.c = (u32)b.ground; e.pos = b.pos; e.f = -v; s.emit(e); }
        }
    }
    // Hand over hand: a sound for every rung, and the others can see from step_phase which hand holds on.
    l.rung += std::fabs(b.pos.y - y0); if (const f32 each = slides ? RUNG * 3.f : RUNG; l.rung >= each) { l.rung = std::fmod(l.rung, each); SimEvent e{Ev::Footstep, (i16)pid, (i16)((int)p.step_phase & 1)}; e.c = (u32)Surface::Metal; e.pos = b.pos; e.f = slides ? .7f : .45f; s.emit(e); }
    p.step_phase = std::fmod(std::max(0.f, b.pos.y - q.foot.y) / RUNG, 2.f); l.eye = damp(l.eye, stance_eye(p.stance), 14, dt); p.eye = l.eye;
}

bool act_blocks_sprint(Act a) { return a == Act::Throw || a == Act::ThrowSmoke || a == Act::Place || a == Act::PlaceSentry || a == Act::UseCallin || a == Act::Medkit || a == Act::Revive || a == Act::Use; }

void move_tick(Sim& s, int pid, const PlayerCmd& c, f32 dt) {
    Player& p = s.players[pid]; PlayerLocal& l = pv(s).local[pid]; CharBody& b = p.body; const bool downed = p.stance == Stance::Downed, drink = p.drink_t > 0;
    const int cart = held_cart(s, pid); b.ignore = cart >= 0 ? cart_tag(cart) : 0;
    const vec3 fwd = forward_of(p.yaw), right = right_of(p.yaw); const vec3 wish = right * c.move_x + fwd * c.move_y; const f32 push = std::min(1.f, length(wish));
    const f32 speed0 = length(flat(b.vel));
    l.slide_wait -= dt; l.land_slow = std::max(0.f, l.land_slow - dt); l.sprint_out = std::max(0.f, l.sprint_out - dt);
    l.jump_buf = (c.pressed & BTN_JUMP) ? .13f : l.jump_buf - dt; l.coyote = b.grounded ? 0.f : l.coyote + dt; l.air_t = b.grounded ? 0.f : l.air_t + dt;
    if (p.stance == Stance::Mantle) {
        mantle_tick(s, p, l, dt); wants_crouch(c, l);
        l.eye = damp(l.eye, stance_eye(p.stance), 14, dt); p.eye = l.eye; return;
    }
    if (p.stance == Stance::Climb) { climb_tick(s, pid, c, dt); return; }
    if ((l.ladder_wait -= dt) <= 0 && !downed && cart < 0 && p.stance != Stance::Slide && p.cook <= 0 && act_can_break(p, l) && !s.ladders.empty()) if (const int i = ladder_ahead(s, p, wish); i >= 0) { climb_start(s, p, l, c, i); return; }

    // ---- crouch, slide, stand
    const bool was_crouched = p.stance == Stance::Crouch; bool crouch = !downed && wants_crouch(c, l);
    const bool fast = speed0 > 5.f * (drink ? DRINK_SPEED : 1.f) * std::min(1.f, wdef(p.held().id).move_speed + .05f), edge = c.pressed & BTN_CROUCH;
    auto start_slide = [&] {
        set_stance(p, Stance::Slide); l.slide_t = 0; l.slide_dir = normalize(flat(b.vel)); l.slide_v = SPEED_SLIDE * wdef(p.held().id).move_speed * (drink ? 1.12f : 1.f); l.sprinting = false; l.sprint_out = .1f; l.slide_on_landing = false;
        SimEvent e{Ev::Slide, (i16)pid}; e.pos = b.pos; e.dir = l.slide_dir; s.emit(e);
    };
    if (p.stance == Stance::Stand && crouch && edge && l.sprinting && fast && cart < 0) { if (b.grounded && l.slide_wait <= 0) start_slide(); else l.slide_on_landing = !b.grounded; }
    if (l.slide_on_landing && b.grounded) { if (crouch && speed0 > 4.5f) start_slide(); l.slide_on_landing = false; }
    if (p.stance == Stance::Slide) {
        l.slide_t += dt;
        if (l.slide_t >= SLIDE_S || l.air_t > .2f || (l.slide_t > .1f && speed0 < 1.8f)) {
            set_stance(p, Stance::Crouch); l.slide_wait = .4f;
            if ((c.down & BTN_SPRINT) && c.move_y > .3f) { force_up(c, l); crouch = false; }  // slide straight back into the run
        }
    } else if (!downed) {
        if ((c.pressed & BTN_SPRINT) && was_crouched && c.move_y > .3f && can_stand(s, p)) { force_up(c, l); crouch = false; }
        if (crouch && p.stance == Stance::Stand && cart < 0) set_stance(p, Stance::Crouch);
        else if (!crouch && p.stance == Stance::Crouch && can_stand(s, p)) set_stance(p, Stance::Stand);
    }

    // ---- sprint: nobody ever runs out of breath
    const bool ahead = c.move_y > .35f && std::fabs(c.move_x) <= c.move_y * 1.3f, hands_free = !act_blocks_sprint(p.act) && !p.marking && wdef(p.held().id).spin_s <= 0 && !(c.down & BTN_ADS) && !((c.down & BTN_FIRE) && cart < 0) && l.since_shot > .12f;      // nobody runs with a minigun: for that he takes his other gun
    const bool sprint = (c.down & BTN_SPRINT) && ahead && hands_free && p.stance == Stance::Stand && (b.grounded || l.sprinting);
    if (l.sprinting && !sprint && p.stance != Stance::Slide) l.sprint_out = clampf(wdef(p.held().id).draw_s * .34f, .12f, .28f) / (drink ? DRINK_HANDS : 1.f);   // the gun has to come up again before it fires
    l.sprinting = sprint; p.stamina = 1;

    // ---- wanted velocity
    f32 v = downed ? SPEED_CRAWL : p.stance == Stance::Crouch ? SPEED_CROUCH : sprint ? SPEED_SPRINT : SPEED_WALK;
    if (!downed) {
        v = lerpf(v, std::min(v, SPEED_ADS), smooth01(p.ads)) * wdef(p.held().id).move_speed; if (drink) v *= DRINK_SPEED;
        if (sprint && (p.act == Act::Reload || p.act == Act::ReloadEmpty || p.act == Act::ShellIn)) v *= .86f;
        if (cart >= 0) v = std::min(v, sprint ? 5.6f : 3.7f);
        if (l.land_slow > 0) v *= 1.f - .35f * sat(l.land_slow / .2f);
        v *= 1.f - .35f * std::fabs(p.lean);
        if (p.act == Act::Medkit || p.act == Act::UseCallin || p.act == Act::Place || p.act == Act::PlaceSentry) v *= .65f;
        if (p.act == Act::Use || p.act == Act::Revive) v = 0;
    } else if (p.act == Act::Use) v = 0;
    vec3 want = wish * v, hv = flat(b.vel);
    // Bodies are soft: you squeeze past a teammate or a Looter, but cannot walk through a Juggernaut.
    auto shove = [&](vec3 at, f32 r, f32 h, f32 strength, vec3 tie) {                       // tie: the way out when both stand in the same spot
        if (at.y > b.pos.y + b.height || at.y + h < b.pos.y) return;
        const vec3 d = flat(b.pos - at); const f32 l1 = length(d), pen = r + b.radius - l1;
        if (pen > 0) want += (l1 > .01f ? d / l1 : tie) * std::min(pen * strength, 6.f);
    };
    for (const Enemy& e : s.enemies) if (e.alive() && e.rope_y < .5f && e.type != EnemyType::Drone && !is_vehicle(e.type)) shove(e.pos, edef(e.type).radius, edef(e.type).height, e.type == EnemyType::Heavy || e.type == EnemyType::Juggernaut ? 40.f : 22.f, right);
    for (const Enemy& e : s.enemies) if (e.active() && e.type == EnemyType::Tank) if (const vec3 out = tank_out(e, b.pos, b.radius - .02f); length2(out) > 0) want += normalize(out) * std::min(length(out) * 16.f, 5.f);      // it pushes whoever stands beside it, but runs nobody over
    // A teammate on another PC is shown where he was a moment ago. Two who are moved the same way would each find the other one behind them and push themselves on through the store, so the way that both have in common is added.
    for (int i = 0; i < SIM_PLAYERS; i++) if (const Player& q = s.players[i]; i != pid && q.alive() && q.stance != Stance::Downed) {
        const vec3 u = flat(q.body.vel); const f32 v1 = length(u), both = v1 > .1f ? clampf(dot(flat(b.vel), u) / v1, 0.f, v1) : 0.f;
        shove(q.body.pos + (both > 0 ? u * (both / v1 * .25f) : vec3{}), .3f, q.body.height, 9.f, vec3{pid < i ? 1.f : -1.f, 0, 0});
    }

    if (p.stance == Stance::Slide) {
        const f32 k = sat(l.slide_t / SLIDE_S), turn = clampf(wrap_pi(yaw_from_dir(fwd) - yaw_from_dir(l.slide_dir)), -50 * DEG * dt, 50 * DEG * dt); l.slide_dir = forward_of(yaw_from_dir(l.slide_dir) + turn);
        const vec3 along = l.slide_dir * lerpf(l.slide_v, SPEED_CROUCH * 1.4f, std::pow(k, 1.35f)); b.vel.x = along.x; b.vel.z = along.z;
    } else if (b.grounded) { hv = approach(hv, want, (length(want) > .05f ? ACCEL_GROUND : DECEL_GROUND) * dt); b.vel.x = hv.x; b.vel.z = hv.z; }
    else if (push > .05f) { hv = approach(hv, wish * std::max(v, std::min(speed0, SPEED_SPRINT * 1.3f) * .98f), ACCEL_AIR * dt); b.vel.x = hv.x; b.vel.z = hv.z; }
    if (cart >= 0) {                                                                        // the cart is an arm's length ahead: do not push it (or yourself) into a wall
        const f32 need = CART_REACH + .52f, r = .24f; const RayHit h = s.world.sphere_cast(b.pos + vec3{0, .5f, 0}, r, fwd, need - r, COL_BLOCKS_MOVE, b.ignore);
        if (h.hit) { const f32 short_by = need - r - h.t, into = dot(flat(b.vel), fwd); if (into > 0) b.vel -= fwd * into; b.vel -= fwd * std::min(short_by * 6.f, 2.5f); }
    }

    // ---- jump and mantle
    if (!downed && cart < 0 && p.stance != Stance::Slide) {
        const bool pushing = c.move_y > .1f;
        if (l.jump_buf > 0) {
            if (pushing && try_mantle(s, p, l)) return;
            if (p.stance == Stance::Crouch && b.grounded) { if (can_stand(s, p)) { force_up(c, l); set_stance(p, Stance::Stand); } l.jump_buf = 0; }
            else if (p.stance == Stance::Stand && (b.grounded || l.coyote < .1f)) { b.vel.y = drink ? JUMP_V_DRINK : JUMP_V; b.grounded = false; l.coyote = 9; l.jump_buf = 0; }
        } else if (!b.grounded && (c.down & BTN_JUMP) && pushing && b.vel.y < 3.f && try_mantle(s, p, l)) return;
    } else if (p.stance == Stance::Slide && l.jump_buf > 0 && b.grounded && can_stand(s, p)) { force_up(c, l); set_stance(p, Stance::Stand); b.vel.y = drink ? JUMP_V_DRINK : JUMP_V; b.grounded = false; l.coyote = 9; l.jump_buf = 0; l.slide_wait = .4f; }

    // ---- a closed door in the way: shoulder it open
    if ((l.door_wait -= dt) <= 0) if (const int door = door_pushed(s, p, wish, cart >= 0); door >= 0) { l.door_wait = .12f; Request r{Request::OpenDoor}; r.target = (i16)door; r.pos = b.pos; ask(s, pid, r); }

    // ---- crouched in front of something very low (the last bay of the auto shop leaves 1.1 m): duck deeper, and come up again as soon as there is room
    if (p.stance == Stance::Crouch) {
        auto room = [&](vec3 at, f32 height) { return char_fits(s.world, at + vec3{0, b.step, 0}, b.radius - .01f, height - b.step, b.ignore); };   // only above the knees: steps are char_move's business
        const vec3 next = b.pos + (push > .1f ? wish * (.3f / push) : vec3{}); l.ducked = !room(b.pos, H_CROUCH) || (!room(next, H_CROUCH) && room(next, H_SLIDE)); b.height = l.ducked ? H_SLIDE : H_CROUCH;
    } else l.ducked = false;

    // ---- integrate. Half the pull before and half after the step gives the exact arc: 1.05 m, whatever the tick rate.
    const f32 fall = -b.vel.y; const bool flying = !b.grounded; if (flying) b.vel.y -= GRAVITY * .5f * dt;
    char_move(b, s.world, dt);
    if (!b.grounded) b.vel.y = std::max(b.vel.y - GRAVITY * (flying ? .5f : 1.f) * dt, -40.f);
    if (flying && b.grounded && fall > 1.5f) { l.land_slow = fall > 7.f ? .28f : .1f; l.eye -= clampf(fall * .012f, 0.f, .14f); SimEvent e{Ev::Land, (i16)pid}; e.c = (u32)b.ground; e.pos = b.pos; e.f = fall; s.emit(e); }
    if (!finite(b.pos) || !finite(b.vel) || (b.pos.y < s.world.bounds.lo.y - 20.f && !falls_on(s))) { b.pos = l.good_pos; b.vel = {}; } else if (b.grounded) l.good_pos = b.pos;

    // ---- steps: longer strides at speed, so the rhythm stays human
    if (const f32 v1 = length(flat(b.vel)); b.grounded && v1 > .5f && p.stance != Stance::Slide) {
        const f32 stride = downed ? .55f : .62f + .19f * v1, before = p.step_phase; p.step_phase += v1 * dt / stride;
        if ((int)p.step_phase != (int)before || (before == 0 && p.step_phase > 0)) { SimEvent e{Ev::Footstep, (i16)pid, (i16)((int)p.step_phase & 1)}; e.c = (u32)b.ground; e.pos = b.pos; e.f = clampf(v1 / SPEED_SPRINT, 0.f, 1.f) * (p.stance == Stance::Crouch ? .4f : downed ? .3f : 1.f); s.emit(e); }
        if (p.step_phase >= 2.f) p.step_phase -= 2.f;
    }
    l.eye = damp(l.eye, l.ducked ? EYE_SLIDE : stance_eye(p.stance), p.stance == Stance::Stand ? 13.f : 16.f, dt); p.eye = l.eye + b.smooth_y;
}
// ---- out of the map (falls.h): nothing holds him any more, his hands are empty, and it gets dark. The host sees him down there and puts him back; should it never answer, he goes back by himself ----
bool out_of_map(Sim& s, int pid, f32 dt) {
    Player& p = s.players[pid]; PlayerLocal& l = pv(s).local[pid]; CharBody& b = p.body; if (!falls_on(s)) return false;
    if (l.lost_t <= 0) {
        const bool gone = lost(s, b.pos, l.floor_y - b.pos.y); if (b.grounded || p.stance == Stance::Climb || p.stance == Stance::Mantle) l.floor_y = b.pos.y;
        if (!gone) return false;
        l.sprinting = l.slide_on_landing = false; l.jump_buf = 0; p.marking = false; if (p.stance == Stance::Slide || p.stance == Stance::Climb || p.stance == Stance::Mantle) set_stance(p, Stance::Stand);
    }
    l.lost_t += dt; if (l.lost_t > FALL_BACK_S * 3.f) { b.pos = l.good_pos; b.vel = {}; l.floor_y = b.pos.y; l.lost_t = 0; return false; }
    const f32 y = lost_height(s); b.grounded = false; b.ignore = 0; b.smooth_y = 0; l.air_t += dt;
    if (b.pos.y > y) { if (l.lost_t > .45f) { b.pos.y = y - 6.f; b.vel = {}; } else { b.vel.y = std::max(b.vel.y - GRAVITY * dt, -40.f); char_move(b, s.world, dt); b.grounded = false; } }      // fell deeper than the map allows: the floor down there is not for him
    else if (b.pos.y > y - 14.f) { b.vel.y = std::max(b.vel.y - GRAVITY * dt, -40.f); b.pos += b.vel * dt; } else b.vel = {};
    return true;
}
} // namespace

void player_sync_life(Player& p) {
    if (!p.active) return;
    if (p.health <= 0 && p.bleed <= 0) { if (p.stance != Stance::Dead) set_stance(p, Stance::Dead); }
    else if (p.bleed > 0) { if (p.stance != Stance::Downed) set_stance(p, Stance::Downed); }
    else if (p.stance == Stance::Downed || p.stance == Stance::Dead) set_stance(p, Stance::Crouch);
}

// Round a corner with the gun up: head and shoulders go out to the side, the feet stay where they are. Only while he aims with both feet on the floor, and never into the wall beside his head.
static void lean_tick(Sim& s, int pid, const PlayerCmd& c, f32 dt) {
    Player& p = s.players[pid]; const bool can = p.can_fight() && (p.stance == Stance::Stand || p.stance == Stance::Crouch) && p.body.grounded && (c.down & BTN_ADS) && !p.marking && p.cart < 0; f32 want = can && std::isfinite(c.lean) ? clampf(c.lean, -1.f, 1.f) : 0.f, room = 1;
    if (const f32 to = want != 0 ? want : p.lean; to != 0) { const RayHit h = s.world.sphere_cast(p.body.pos + vec3{0, p.eye, 0}, LEAN_HEAD, right_of(p.yaw) * (to < 0 ? -1.f : 1.f), LEAN_M, COL_BLOCKS_MOVE); if (h.hit) room = sat((h.t - .02f) / LEAN_M);
        for (int i = 0; i < SIM_PLAYERS; i++) if (const Player& q = s.players[i]; i != pid && q.alive() && q.stance != Stance::Downed && std::fabs(q.body.pos.y - p.body.pos.y) < 1.2f) {      // nor into the friend beside him: whoever stands there is a post of 42 cm
            const vec3 d = flat(q.body.pos - p.body.pos); const f32 along = dot(d, right_of(p.yaw)) * (to < 0 ? -1.f : 1.f), aside = dot(d, forward_of(p.yaw)); if (along > 0 && std::fabs(aside) < .42f) room = std::min(room, sat((along - std::sqrt(.42f * .42f - aside * aside)) / LEAN_M)); }
        if (to < 0) { want = std::max(want, -room); p.lean = std::max(p.lean, -room); } else { want = std::min(want, room); p.lean = std::min(p.lean, room); } }
    p.lean = damp(p.lean, want, 13.f, dt); if (std::fabs(p.lean - want) < .008f) p.lean = want;
}
void player_tick(Sim& s, int pid, const PlayerCmd& cmd, f32 dt) {
    if (pid < 0 || pid >= SIM_PLAYERS || !s.priv || !s.players[pid].active || !(dt > 0)) return;
    Player& p = s.players[pid]; PlayerLocal& l = pv(s).local[pid]; const PlayerCmd c = clean(cmd);
    if (!s.host) { doors_swing(s, dt); carts_to_world(s); }                                 // on a client nobody else keeps the moving boxes up to date
    player_sync_life(p);
    if (l.fresh || l.known_spawn != p.spawn_seq) {                                          // the host put us somewhere: forget everything that belonged to the old place
        const WeaponSlot k0 = l.known[0], k1 = l.known[1]; const bool fresh = l.fresh, sent = l.ready_sent; l = PlayerLocal{}; l.fresh = false; l.known_spawn = p.spawn_seq; l.good_pos = p.body.pos; l.floor_y = p.body.pos.y; l.ready_sent = sent;
        if (!fresh) { l.known[0] = k0; l.known[1] = k1; } l.cmd_yaw = c.yaw; l.cmd_pitch = c.pitch; p.recoil_p = p.recoil_y = 0; p.bloom = 0; p.ads = 0; p.cook = 0; p.marking = false; p.reviving = -1; p.use_target = -1; p.use_t = 0; act_start(p, l, Act::None, 0);
        if (s.wave.number <= 1 && s.wave.phase != Phase::Fight) pv(s).glass_shot.clear();     // a new match: the panes are whole again
    }
    if (p.cart < 0) l.cart_let_go = false;
    aim_tick(s, pid, c, dt); lean_tick(s, pid, c, dt);
    if (p.stance == Stance::Dead) {
        p.body.vel = {}; p.ads = 0; p.act = Act::None; p.marking = false; p.cook = 0; p.reviving = -1; p.use_target = -1; p.use_t = 0; l.sprinting = false; l.eye = damp(l.eye, .25f, 5, dt); p.eye = l.eye; l.was_down = true;
        weapons_tick(s, pid, PlayerCmd{}, dt);                                              // bolts already in the air still land
    } else if (out_of_map(s, pid, dt)) { PlayerCmd still; still.yaw = c.yaw; still.pitch = c.pitch; weapons_tick(s, pid, still, dt); use_player_tick(s, pid, still, dt); }
    else { move_tick(s, pid, c, dt); weapons_tick(s, pid, c, dt); use_player_tick(s, pid, c, dt); }

    if (c.pressed & BTN_LIGHT) p.flashlight = !p.flashlight;                                // standard issue, never runs out. Switching by itself in the dark is up to the input code
    if (!p.alive()) p.flashlight = false;
    const bool ready = (c.down & BTN_READY) && s.wave.phase == Phase::Prep;
    if (ready != l.ready_sent) { l.ready_sent = ready; Request r{Request::Ready}; r.arg = ready; ask(s, pid, r); }
    if ((c.pressed & BTN_READY) && s.wave.phase == Phase::Victory) { Request r{Request::Ready}; r.arg = 1; ask(s, pid, r); }
    if ((c.pressed & BTN_PING) && p.alive()) {
        const vec3 o = p.eye_pos(), d = p.look(); const RayHit h = s.world.ray(o, d, 90.f, COL_BLOCKS_SIGHT); f32 t; HitPart part; const int e = ray_enemies(s, o, d, h.hit ? h.t : 90.f, t, part, 0, .25f);
        Request r{Request::Ping}; r.target = e >= 0 ? (i16)s.enemies[e].id : (i16)-1; r.pos = e >= 0 ? enemy_center(s.enemies[e]) : h.hit ? h.pos : o + d * 30.f; ask(s, pid, r);
    }
}

// ---- F key on the player's side: decide what it means, show progress at once, let the host do the counting that matters ----
void use_player_tick(Sim& s, int pid, const PlayerCmd& c, f32 dt) {
    Player& p = s.players[pid]; PlayerLocal& l = pv(s).local[pid]; const bool down = c.down & BTN_USE;
    if (const int cart = held_cart(s, pid); cart >= 0) {
        const f32 v = dot(p.body.vel, forward_of(p.yaw)); const bool shove = (c.pressed & BTN_FIRE) || (!down && l.sprinting && v > 4.f);
        if (shove || !down || !p.can_fight()) { Request r{shove ? Request::ShoveCart : Request::DropCart}; r.target = (i16)cart; r.dir = forward_of(p.yaw); r.pos = p.body.pos; r.f = std::max(0.f, v); ask(s, pid, r); l.cart_let_go = true; l.fire_buf = 0; }
        return;
    }
    auto stop = [&] { if (p.act == Act::Use || p.act == Act::Revive) act_start(p, l, Act::None, 0); p.use_target = -1; p.use_t = 0; if (p.reviving >= 0) { p.reviving = -1; p.revive_t = 0; } };
    if (!down) l.wait_lock = l.wait_near = false;
    const bool now = (c.pressed & BTN_USE) || (l.wait_lock && !sim_power_cut(s)); if (now) l.wait_lock = false;
    if ((now || l.wait_near) && p.use_target < 0 && p.reviving < 0 && !p.marking && p.stance != Stance::Mantle && p.stance != Stance::Climb && act_can_break(p, l)) {
        // F may be down before there is anything to use: whoever runs to a breaker or to a friend on the floor with the key held starts as soon as he gets there. Only for these two, nobody wants to buy or open something by accident.
        const int t = sim_use_target(s, pid); if (c.pressed & BTN_USE) l.wait_near = t < 0; else if (!(t >= 0 && t < USE_CART && s.interacts[t].kind == Interact::Breaker) && !(l.wait_near && t >= USE_PLAYER && t < USE_ENEMY && t != USE_PLAYER + pid)) return; else l.wait_near = false;
        Request r{Request::StartUse}; r.target = (i16)t; r.pos = p.body.pos; if (t >= USE_PICKUP && t < USE_DOOR) r.arg = s.pickups[t - USE_PICKUP].id;
        if (t >= USE_PICKUP && use_hold_time(s, t) <= 0) ask(s, pid, r);
        else if (t >= USE_PLAYER && t < USE_ENEMY && t != USE_PLAYER + pid) { p.reviving = (i8)(t - USE_PLAYER); p.revive_t = 0; l.use_send = 0; act_start(p, l, Act::Revive, REVIVE_S); }
        else if (t >= USE_CART && t < USE_PLAYER) { r.kind = Request::GrabCart; r.target = (i16)(t - USE_CART); ask(s, pid, r); }
        else if (t >= 0) {
            ShopKind k; const bool shop = t < USE_CART && interact_shop(s.interacts[t], k);   // shop screens are opened by the app
            if (const Deny why = use_check(s, pid, t); why != Deny::None) { s.emit({Ev::Denied, (i16)pid, (i16)why, 0, p.body.pos}); l.wait_lock = why == Deny::Locked; }
            else if (!shop) { p.use_target = (i16)t; p.use_t = 0; l.use_id = t >= USE_PICKUP ? s.pickups[t - USE_PICKUP].id : (u16)0; act_start(p, l, Act::Use, t == USE_PLAYER + pid ? SECOND_WIND_S : use_hold_time(s, t)); if (t != USE_PLAYER + pid) ask(s, pid, r); }
        }
    }
    if (p.reviving >= 0) {
        const Player& q = s.players[p.reviving];
        if (!down || !p.can_fight() || !q.active || q.stance != Stance::Downed || !use_in_reach(s, pid, USE_PLAYER + p.reviving, .3f)) stop();
        else { p.revive_t = std::min(1.f, p.revive_t + dt / REVIVE_S); if ((l.use_send -= dt) <= 0) { l.use_send = .1f; Request r{Request::ReviveTick}; r.target = p.reviving; ask(s, pid, r); } }
    } else if (p.use_target >= 0) {
        const int t = p.use_target; const bool self = t == USE_PLAYER + pid, there = use_in_reach(s, pid, t, .3f) && (t < USE_PICKUP || s.pickups[t - USE_PICKUP].id == l.use_id); const Deny why = self || !there ? Deny::None : use_check(s, pid, t);
        if (!down || !there || why != Deny::None) { if (down && why == Deny::Locked) { s.emit({Ev::Denied, (i16)pid, (i16)why, 0, p.body.pos}); l.wait_lock = true; } stop(); if (!self) ask(s, pid, {Request::StopUse}); }
        else { p.use_t = std::min(1.f, p.use_t + dt / std::max(.05f, self ? SECOND_WIND_S : p.act_len)); if (p.use_t >= 1) { if (self) ask(s, pid, {Request::SecondWind}); stop(); } }          // done: hands are free again, the host finishes on its own clock
    }
}

int sim_ladder_of(const Sim& s, const Player& p) {
    if (p.stance != Stance::Climb) return -1;
    int best = -1; f32 near_d = .8f;
    for (int i = 0; i < (int)s.ladders.size(); i++) {
        const Ladder& q = s.ladders[(size_t)i]; const f32 h = p.body.pos.y - q.foot.y; if (h < -.5f || h > q.height + .6f) continue;
        const f32 d = dist_xz(p.body.pos, q.foot - forward_of(q.yaw) * (p.body.radius + CLIMB_GAP)); if (d < near_d) { near_d = d; best = i; }
    }
    return best;
}
LadderNear sim_ladder_near(const Sim& s, const Player& p) {
    LadderNear out; if (!p.can_fight() || p.cart >= 0 || p.stance == Stance::Climb || p.stance == Stance::Mantle) return out;
    const vec3 look = forward_of(p.yaw);
    for (int i = 0; i < (int)s.ladders.size(); i++) {
        const Ladder& q = s.ladders[(size_t)i]; const vec3 dir = forward_of(q.yaw), v = p.body.pos - q.foot; const f32 in = dot(v, dir), side = std::fabs(dot(v, right_of(q.yaw))), faces = dot(look, dir);
        const bool below = v.y > -.4f && v.y < q.height - 1.2f && in < .05f && in > -1.7f && side < .8f && faces > .5f, above = std::fabs(v.y - q.height) < .5f && in > 0 && in < 1.4f && side < .7f && faces < -.3f;
        if (const f32 d = std::fabs(in) + side; (below || above) && d < out.dist) out = {i, above, d};
    }
    return out;
}
void ladders_init(Sim& s) {
    s.ladders.clear(); for (const Marker* m : s.map->find("ladder")) if (m->a > 1.2f && m->a < 30.f) { Ladder q; q.foot = m->pos; q.yaw = m->yaw; q.height = m->a; q.width = m->b > .2f ? m->b : .5f; s.ladders.push_back(q); }
}

// ================================================================ host side ================================================================
bool player_spawn_point(const Sim& s, int pid, vec3& pos, f32& yaw) {
    const auto m = s.map ? s.map->find("player_spawn") : std::vector<const Marker*>{}; pos = {0, 0, 0}; yaw = 0;
    if (!m.empty()) { pos = m[(size_t)pid % m.size()]->pos; yaw = m[(size_t)pid % m.size()]->yaw; if ((size_t)pid >= m.size()) pos.x += .9f * (f32)(pid / m.size()); }
    if (char_fits(s.world, pos + vec3{0, .02f, 0}, .34f, H_STAND)) return true;
    if (s.nav) { const vec3 q = s.nav->nearest(pos, .4f); if (char_fits(s.world, q + vec3{0, .02f, 0}, .34f, H_STAND)) { pos = q; return true; } }
    return !m.empty();
}
void place_player(Sim& s, int pid, vec3 pos, f32 yaw) {
    Player& p = s.players[pid]; const f32 r = p.body.radius; p.body = CharBody{}; p.body.radius = r; p.body.pos = pos; p.body.grounded = true; p.yaw = yaw; p.pitch = 0; p.recoil_p = p.recoil_y = 0; p.stance = Stance::Stand; p.eye = EYE_STAND; p.lean = 0; p.spawn_seq++; p.spawn_protect = 2.f;
    SimEvent e{Ev::PlayerSpawn, (i16)pid}; e.pos = pos; e.f = yaw; s.emit(e);
}
void player_down(Sim& s, int pid) {
    Player& p = s.players[pid]; PlayerHost& h = pv(s).ph[pid]; cart_release(s, pid);
    p.health = 0; p.bleed = down_s(s); p.redeem = 0; p.falls = (u8)std::min(p.falls + 1, 7); p.plate_hp = 0; p.plates = 0; p.revive_t = 0; p.downs++; p.drink_t = 0; h.revive_by = -1; h.revive_seen = 9; h.use_target = -1; h.down_t = h.mend_t = h.over_t = 0; p.backup = stand_gun(s.wave.number); player_sync_life(p);
    SimEvent e{Ev::PlayerDown, (i16)pid}; e.pos = p.body.pos; s.emit(e); if (player_count(s) > 1) announce(s, Line::TeammateDown);
}
void player_get_up(Sim& s, int pid, int helper) {
    Player& p = s.players[pid]; p.health = REVIVE_HP; p.bleed = 0; p.redeem = 0; p.revive_t = 0; p.since_hurt = 0; p.spawn_protect = REVIVE_SAFE_S; pv(s).ph[pid].revive_by = -1; player_sync_life(p);
    if (helper >= 0) s.players[helper].revives++;
    SimEvent e{Ev::PlayerRevived, (i16)pid, (i16)helper}; e.pos = p.body.pos; s.emit(e);
}

// A riot shield covers one side: the front while he crouches behind it, his back while he walks. Bullets, bites and blows stop in it; of a blast (enemy_id -1) a quarter comes round the edges. What is more than it can take goes through.
static f32 shield_takes(Sim& s, int pid, f32 damage, vec3 from, int enemy_id) {
    Player& p = s.players[pid]; if (p.shield <= 0 || !p.can_fight()) return 0;
    const f32 side = dot(forward_of(p.yaw), normalize(flat(from - p.body.pos))); if (shield_up(p) ? side < .5f : side > -.7f) return 0;
    const f32 took = std::min(p.shield, enemy_id < 0 ? damage * .75f : damage); p.shield -= took; if (p.shield < .5f) p.shield = 0;
    SimEvent e{Ev::ShieldBlock, (i16)pid, (i16)enemy_id, (u32)std::lround(100.f * sat(p.shield / SHIELD_HP))}; e.pos = from; e.dir = normalize(from - p.eye_pos()); e.f = took; s.emit(e);
    if (p.shield <= 0) { SimEvent b{Ev::ShieldBreak, (i16)pid}; b.pos = p.eye_pos() + forward_of(p.yaw) * .5f; s.emit(b); }
    return took;
}
void sim_hurt_player(Sim& s, int pid, f32 damage, vec3 from, int enemy_id) {
    if (!s.host || pid < 0 || pid >= SIM_PLAYERS || !(damage > 0) || !std::isfinite(damage)) return;
    Player& p = s.players[pid]; if (!p.alive() || p.spawn_protect > 0 || s.wave.phase == Phase::Lobby) return;
    damage -= shield_takes(s, pid, damage, from, enemy_id); if (!(damage > .5f)) return;
    const bool down = p.bleed > 0; if (down) damage *= .35f;                                  // the clock is all that counts for somebody on the floor: he feels where the shots come from, but they cost him nothing
    SimEvent e{Ev::PlayerHurt, (i16)pid, (i16)enemy_id}; e.pos = from; e.dir = normalize(from - p.eye_pos()); e.f = damage; s.emit(e); p.since_hurt = 0;
    if (down) return;
    const int before = p.plates; const f32 taken = std::min(p.plate_hp, damage); p.plate_hp -= taken; p.plates = (u8)std::ceil(p.plate_hp / PLATE_HP - 1e-4f);
    if (p.plates < before) { SimEvent b{Ev::PlateBreak, (i16)pid}; b.pos = p.eye_pos(); s.emit(b); }
    p.health -= damage - taken; if (p.health <= 0) player_down(s, pid);
}

bool sim_nobody_to_shoot(const Sim& s, int pid) {
    if (pid < 0 || pid >= SIM_PLAYERS || s.wave.phase != Phase::Fight || s.wave.to_spawn > 0) return false;
    const vec3 eye = s.players[pid].eye_pos(); bool any = false; for (const Enemy& e : s.enemies) if (e.hostile()) { if (!is_vehicle(e.type) || sim_sight(s, eye, enemy_center(e))) return false; any = true; } return any;
}

void players_host_tick(Sim& s, f32 dt) {
    for (int i = 0; i < SIM_PLAYERS; i++) {
        Player& p = s.players[i]; PlayerHost& h = pv(s).ph[i]; if (!p.active) continue;
        player_sync_life(p); h.last_throw += dt; h.last_place += dt; h.last_bolt += dt;
        const WeaponDef& d = wdef(p.held().id); const f32 per_s = std::max(d.rpm, 60.f) / 60.f; h.damage_room = std::min(h.damage_room + per_s * 2.f * dt, 3.f + per_s);     // about a second of fire may arrive in one burst after a hiccup in the network; see sim_apply_claims
        if (p.stance == Stance::Dead) { h.dead_t += dt; h.use_target = -1; continue; }
        h.dead_t = 0; p.since_hurt += dt; p.spawn_protect = std::max(0.f, p.spawn_protect - dt); h.revive_seen += dt;
        if (p.bleed > 0) {
            h.down_t += dt; h.alone_t = sim_nobody_to_shoot(s, i) ? h.alone_t + dt : 0; const int by = h.revive_by; const bool helped = by >= 0 && h.revive_seen < .35f && s.players[by].can_fight() && dist(s.players[by].body.pos, p.body.pos) < REACH_REVIVE + REACH_SLACK;
            if (p.redeem > .999f || (h.down_t > SELF_UP_S && (s.wave.phase != Phase::Fight || h.alone_t > ALONE_UP_S))) player_get_up(s, i, helped && p.redeem <= .999f ? by : -1);       // two kills, or a break in which nobody is left to shoot at, or a helicopter that has flown off behind the roof. A friend who is at work on him has done it
            else if (helped) { p.revive_t += dt / REVIVE_S; if (p.revive_t >= 1) player_get_up(s, i, by); }     // the clock stands still while a friend is at work
            else if (h.mend_t = p.second_wind && p.use_target == USE_PLAYER + i ? h.mend_t + dt : 0; h.mend_t > 0 && h.mend_t < SECOND_WIND_S + 1.5f) p.revive_t = std::max(0.f, p.revive_t - dt * .6f);      // and it stands still while he uses his own medicine, but not for somebody who only pretends to
            else if (fall_gone(s, i) <= 0) {
                // At the end of the clock there is a last breath, longer for somebody on another PC: his key was down in time, and we hear of it a moment later.
                p.revive_t = std::max(0.f, p.revive_t - dt * .6f); p.bleed -= dt; if (p.bleed <= 0 && (h.over_t += dt) < (i ? LAST_BREATH_FAR_S : LAST_BREATH_S)) p.bleed = 1e-3f;
                if (p.bleed <= 0) { p.bleed = 0; player_sync_life(p); SimEvent e{Ev::PlayerDead, (i16)i}; e.pos = p.body.pos; s.emit(e); }
            }
        } else if (p.since_hurt > REGEN_WAIT_S && fall_gone(s, i) <= 0) p.health = std::min(PLAYER_HP, p.health + REGEN_PER_S * dt);
        p.drink_t = std::max(0.f, p.drink_t - dt);
        // What enemies hear. Shots are noticed through shot_seq, which works the same for a player on another machine.
        if (const u16 n = (u16)(p.shot_seq - h.shots_heard); n) { h.shots_heard = p.shot_seq; if (n < 400) { sim_noise(s, p.body.pos, weapon_noise(p.held()), i); ai_press(s, i, std::min<int>(n, 20)); } }
        if (const f32 v = length(flat(p.body.vel)); (h.step_noise -= dt) <= 0 && v > 1.5f && p.body.grounded) { h.step_noise = .4f; const f32 r = p.stance == Stance::Crouch || p.stance == Stance::Downed ? 0.f : v > 5.f ? 11.f : 5.f; if (r > 0) sim_noise(s, p.body.pos, r, i); }
        use_host_tick(s, i, dt);
    }
}
} // namespace bf
