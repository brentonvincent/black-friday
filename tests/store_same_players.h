// The two scripted players of test_game_store_same. A copy of the test player and of climber.h as they were on 27 December, 08:40, and it must stay as it is: the recording in tests/store_same.txt was played with it.
// Whoever wants to teach the scripted players something does it in tests/test_game_sim_kit.h and src/game/climber.h, never here.
#pragma once
#include "game/sim.h"
#include "game/rules.h"
#include <algorithm>
using namespace bf;
struct StoreGame {
    Sim s; PlayerCmd cmd[SIM_PLAYERS];
    // The same order a session uses: every player's own machine first, then the host.
    void tick() {
        for (int i = 0; i < SIM_PLAYERS; i++) if (s.players[i].active) player_tick(s, i, cmd[i], TICK);
        std::vector<HitClaim> c; c.swap(s.claims); sim_apply_claims(s, c); std::vector<OutRequest> o; o.swap(sim_outbox(s)); for (auto& q : o) sim_request(s, q.pid, q.r);
        sim_tick(s, TICK); for (auto& k : cmd) k.pressed = 0;
    }
};
struct StoreClimber {
    enum Do : u8 { Walk, Push, Stick } act = Walk;          // Walk: on foot over the map to `goal`. Push: straight on along `push`. Stick: he is on the ladder and holds `stick`
    enum Way : u8 { Backwards, Slides, LooksOut, LetsGo } way = Backwards;      // how he comes down
    int ladder = -1, stage = 0; bool up = false, was_on = false; f32 t = 0, still = 0; vec3 goal, push, look; f32 stick = 0, tilt = 0; u32 keys = 0;
    bool busy() const { return ladder >= 0; }
    bool on(const Player& p) const { return p.stance == Stance::Climb || (was_on && p.stance == Stance::Mantle); }
    static vec3 below(const Ladder& q) { return q.foot - dir_from_yaw_pitch(q.yaw, 0) * .95f; }
    static vec3 above(const Ladder& q) { return q.foot + dir_from_yaw_pitch(q.yaw, 0) * .75f + vec3{0, q.height, 0}; }
    // stairs: how long his way over the stairs would be.
    void choose(const Sim& s, const Player& p, vec3 to, f32 stairs, Rng& r) {
        if (busy() || std::fabs(to.y - p.body.pos.y) < 1.5f) return;
        const bool rise = to.y > p.body.pos.y; f32 best = stairs - 2.f; int pick = -1;
        for (int i = 0; i < (int)s.ladders.size(); i++) {
            const Ladder& q = s.ladders[(size_t)i]; const vec3 a = rise ? below(q) : above(q), b = rise ? above(q) : below(q); if (std::fabs(a.y - p.body.pos.y) > 1.2f || std::fabs(b.y - to.y) > 1.6f) continue;
            if (const f32 l = 1.2f * (dist_xz(p.body.pos, a) + dist_xz(b, to)) + 1.5f * q.height; l < best) { best = l; pick = i; }
        }
        if (pick >= 0) { ladder = pick; up = rise; way = (Way)r.irange(0, 3); stage = 0; t = still = 0; was_on = false; }
    }
    // view: where he looks now. false: he has done it, or it does not work.
    bool go(const Sim& s, const Player& p, f32 view, f32 dt) {
        if (!busy() || ladder >= (int)s.ladders.size() || p.stance == Stance::Downed || !p.alive() || (was_on && !on(p))) { ladder = -1; return false; }
        const Ladder& q = s.ladders[(size_t)ladder]; const vec3 dir = dir_from_yaw_pitch(q.yaw, 0); const f32 faces = dot(dir_from_yaw_pitch(view, 0), dir), h = p.body.pos.y - q.foot.y; t += dt; keys = 0; stick = tilt = 0; push = {};
        if (p.stance == Stance::Climb) {
            if (!was_on) { was_on = true; t = still = 0; } act = Stick; still = std::fabs(p.body.vel.y) < .1f ? still + dt : 0.f; if (still > 4.f || t > 15.f) { keys = BTN_JUMP; return true; }      // somebody else is in the way
            const bool out = !up && way == LooksOut; look = out ? dir * -1.f : dir; tilt = up ? .3f : -.25f;
            if (up) { stick = faces > .2f ? 1.f : 0.f; if (way == Slides) keys |= BTN_SPRINT; }
            else if (way == Slides) keys |= BTN_CROUCH; else if (out) stick = faces < -.3f ? 1.f : 0.f; else { stick = faces > .2f ? -1.f : 0.f; if (way == LetsGo && h < 1.5f) keys |= BTN_JUMP; }
            return true;
        }
        if (was_on) { act = Stick; look = dir; return true; }                                   // over the edge
        const vec3 at = up ? below(q) : above(q); look = up ? dir : dir * -1.f; if (t > 30.f || std::fabs(p.body.pos.y - at.y) > 1.6f) { ladder = -1; return false; }
        if (stage == 0) { act = Walk; goal = at; if (dist_xz(p.body.pos, at) < .9f) { stage = 1; t = 0; } return true; }
        act = Push; if (stage == 1) { push = normalize(vec3{at.x - p.body.pos.x, 0, at.z - p.body.pos.z}); if (dist_xz(p.body.pos, at) < .14f) { stage = 2; t = 0; } }
        if (stage == 2 && dot(dir_from_yaw_pitch(view, 0), look) > .93f) push = look;
        if (t > 2.6f) { ladder = -1; return false; }
        return true;
    }
};
// A person of medium skill: turns at a limited speed, waits for the sights, reloads behind the fight, keeps moving, fixes breakers, spends money between waves.
struct StoreBot {
    f32 yaw = 0, pitch = 0, view_yaw = 0, view_pitch = 0;  // what the hand does, and where the gun points with its recoil, which is what the eyes see
    int target = -1; f32 seen_t = 0, burst = 0, rest = 0, side_t = 0, side = 1, path_t = 0, stuck = 0, wander = 0; bool click = false, shopping = true, fresh = true; vec3 before; std::vector<vec3> path; Rng r{7}; int bought = 0; f32 skill = 1, off = 0, may = 0; std::string log;
    // human: he sees what is in front of him and needs a moment to notice it. What is behind him he only finds by its shots or its steps.
    // camps: he holds one place, does not go more than `leash` meters away from it to fight, and comes back to it after every errand.
    bool camps = false; vec3 post; f32 leash = 4;
    static bool same_floor(const Sim& s, vec3 q, vec3 at, f32 r) { return s.nav->walkable({q.x, at.y + .1f, q.z}, r) && std::fabs(s.nav->floor_y({q.x, at.y + .1f, q.z}) - at.y) < .9f; }      // room to stand there, without stairs in between
    bool human = false; f32 aware[MAX_ENEMIES] = {}; u16 aware_id[MAX_ENEMIES] = {};
    bool notices(int i, const Enemy& e, vec3 eye, bool open, f32 dt) {
        if (!human) return open;
        if (aware_id[i] != e.id) { aware_id[i] = e.id; aware[i] = 0; }
        open = open || dist(chest(e), eye) < 1.7f;          // so close that he feels him, also through the strips of a curtain
        f32 way = -.35f; if (open) { const f32 far = dist(chest(e), eye), side = std::fabs(wrap_pi(yaw_from_dir(chest(e) - eye) - view_yaw)); const bool loud = e.state == EState::Fire || is_vehicle(e.type); way = (side < .35f ? 1.f / (.12f + .012f * far) : side < .85f ? 1.f / (.3f + .022f * far) : loud ? 1.3f : far < 5.f ? .9f : 0.f) * (.6f + .5f * skill); }
        aware[i] = clampf(aware[i] + way * dt, 0.f, 1.2f); return open && aware[i] >= 1.f;
    }
    // Hurt, he runs to the nearest place where the fewest can see him, and comes back when he feels better.
    bool hiding = false; f32 hide_t = 0, hide_for = 0; vec3 hide;
    void find_cover(const Sim& s, const Player& p) {
        f32 least = 1e9f; hide = p.body.pos; for (int k = 0; k < 49; k++) {
            const f32 a = (f32)(k % 16) * PI / 8.f, r = k == 48 ? 0.f : k < 16 ? 3.f : k < 32 ? 6.5f : 11.f; const vec3 q = p.body.pos + vec3{std::sin(a), 0, std::cos(a)} * r; if (!same_floor(s, q, p.body.pos, .4f) || (camps && dist_xz(q, post) > leash + 2.f)) continue;
            int seen = 0; for (const Enemy& e : s.enemies) if (e.hostile() && dist_xz(e.pos, q) < 45 && sim_sight(s, q + vec3{0, 1.5f, 0}, chest(e))) seen += is_vehicle(e.type) ? 3 : 1;
            if (const f32 cost = 3.f * (f32)seen + .2f * r; cost < least) { least = cost; hide = q; }
        }
    }
    f32 view_t = 0; vec3 view;
    static bool behind(const Enemy& e, vec3 at) { return dot(normalize(flat(at - e.pos)), forward_of(e.yaw)) < -.45f; }
    static vec3 view_of(const Sim& s, const Player& p, const Enemy& e) {      // the nearest place on foot from where a helicopter can be hit, or the grill of a tank
        if (e.type == EnemyType::Tank) { vec3 best = p.body.pos; f32 least = 1e9f; for (int k = 0; k < 60; k++) { const f32 a = e.yaw + ((f32)(k % 12) - 5.5f) * .17f, r = 5.5f + 2.f * (f32)(k / 12); const vec3 q = vec3{e.pos.x, 0, e.pos.z} + vec3{std::sin(a), 0, std::cos(a)} * r; if (!behind(e, q) || !s.nav->walkable(q, .4f) || !clear(s, q + vec3{0, 1.6f, 0}, chest(e))) continue; if (const f32 cost = dist_xz(q, p.body.pos) + .5f * std::fabs(r - 8.f); cost < least) { least = cost; best = q; } } return best; }
        vec3 best = e.pos; best.y = 0; std::vector<std::pair<f32, vec3>> all; for (int k = 0; k < 64; k++) {
            const f32 a = (f32)(k % 16) * PI / 8.f, r = 9.f + 6.f * (f32)(k / 16); const vec3 q = vec3{e.pos.x, 0, e.pos.z} + vec3{std::sin(a), 0, std::cos(a)} * r; if (!s.nav->walkable(q, .4f) || !sim_sight(s, q + vec3{0, 1.6f, 0}, chest(e))) continue;
            all.push_back({dist_xz(q, p.body.pos) + .3f * std::fabs(r - 21.f), q});
        }
        // Only a place he can walk to: between two trailers behind the store there is room to stand, but no way in.
        std::sort(all.begin(), all.end(), [](auto& a, auto& b) { return a.first < b.first; }); std::vector<vec3> way; for (auto& [cost, q] : all) if (s.nav->path(p.body.pos, q, .4f, way) && !way.empty() && dist_xz(way.back(), q) < 1.f) return q;
        return best;
    }
    static vec3 chest(const Enemy& e) { const EnemyDef& d = edef(e.type); if (e.type == EnemyType::Tank) return e.pos + vec3{0, 1.25f, 0} - forward_of(e.yaw) * 2.8f; if (is_vehicle(e.type)) return enemy_center(e); return e.pos + vec3{0, e.rope_y + (e.type == EnemyType::Drone ? .15f : e.type == EnemyType::Dog || e.type == EnemyType::RoboDog ? d.height * .62f : d.height * .68f), 0}; }
    static vec3 head(const Enemy& e) { if (is_vehicle(e.type)) return enemy_center(e); const EnemyDef& d = edef(e.type); return e.pos + vec3{0, e.rope_y + d.height - .13f, 0}; }
    StoreClimber climb;                                          // over a ladder when that is shorter than the stairs
    bool walk(const Sim& s, const Player& p, vec3 to, f32 near, f32 dt, vec3& move) {
        if (dist_xz(p.body.pos, to) < near && std::fabs(p.body.pos.y - to.y) < 1.5f) { path.clear(); path_t = 0; return true; }
        path_t -= dt; if (path_t <= 0) { path_t = 1.f; path.clear(); s.nav->path(p.body.pos, to, .4f, path); f32 l = 0; vec3 q = p.body.pos; for (const vec3& w : path) { l += dist(q, w); q = w; } climb.choose(s, p, to, path.empty() ? 60.f : l, r); }
        while (!path.empty() && dist_xz(p.body.pos, path.front()) < .4f) path.erase(path.begin());
        const vec3 next = path.empty() ? to : path.front(); move = normalize(flat(next - p.body.pos)); return false;
    }
    void turn(vec3 eye, vec3 at, f32 speed, f32 dt, f32& error) { const vec3 d = at - eye; const f32 wy = wrap_pi(yaw_from_dir(d) - view_yaw), wp = pitch_from_dir(d) - view_pitch; error = std::sqrt(wy * wy + wp * wp); const f32 k = std::min(1.f, 13.f * dt), m = speed * dt; yaw = wrap_pi(yaw + clampf(wy * k, -m, m)); pitch = clampf(pitch + clampf(wp * k, -m, m), -1.4f, 1.4f); }
    void think(StoreGame& m, int me, f32 dt) {
        Sim& s = m.s; const Player& p = s.players[me]; PlayerCmd c; const PlayerCmd old = m.cmd[me]; if (fresh) { fresh = false; yaw = p.yaw; before = p.body.pos; r = Rng(1000 + me); }
        view_yaw = p.yaw; view_pitch = p.pitch;
        auto press = [&](u32 b) { c.down |= b; if (!(old.down & b)) c.pressed |= b; };
        if (!p.alive()) { m.cmd[me] = c; m.cmd[me].yaw = yaw; return; }
        if (!human && p.stance != Stance::Downed && p.weapons[0].mag + p.weapons[0].reserve + p.weapons[1].mag + p.weapons[1].reserve < 8) for (WeaponSlot& w : s.players[me].weapons) if (w.id != WeaponId::None) { w.reserve = (u16)std::min(weapon_reserve_max(w), wdef(w.id).mag * 3); s.players[me].loadout_seq++; break; }      // a person would pick up a gun from the floor now
        const vec3 eye = p.eye_pos(); int best = -1, closest = -1; f32 score = 1e9f, close_d = 1e9f; const bool drops = pv(s).def.heli_drops && vehicles_left(s) > 0;      // men keep coming until it is down
        for (int i = 0; i < MAX_ENEMIES; i++) { const Enemy& e = s.enemies[i]; if (!e.hostile()) continue; const f32 d = dist(e.pos, p.body.pos); const f32 far = drops && is_vehicle(e.type) ? 0.f : d; if (far < close_d) { close_d = far; closest = i; } if (e.type == EnemyType::Tank && !behind(e, p.body.pos)) continue; const f32 k = d * (e.type == EnemyType::Dog ? .5f : e.type == EnemyType::Marksman ? .6f : 1.f) + (is_vehicle(e.type) ? (drops ? -24.f : 6.f) : 0.f) - (i == target ? 5.f : 0.f); if (d < 60 && (human || k < score) && notices(i, e, eye, sim_sight(s, eye, chest(e)) && clear(s, eye, chest(e)), dt) && k < score) { score = k; best = i; } }
        if (best != target) { target = best; seen_t = 0; }
        const WeaponSlot& g = p.held(); const WeaponDef& d = wdef(g.id); vec3 move{}; f32 err = 9; bool run = false; side_t -= dt; if (side_t <= 0) { side_t = r.range(.5f, 1.6f); side = r.chance(.5f) ? 1.f : -1.f; }
        const Player* hurt = nullptr; int hurt_id = -1; for (int i = 0; i < SIM_PLAYERS; i++) if (i != me && s.players[i].active && s.players[i].stance == Stance::Downed) { hurt = &s.players[i]; hurt_id = i; }
        const Interact* job = nullptr; f32 job_d = 1e9f; auto want = [&](const Interact& i, f32 extra) { const f32 k = dist_xz(i.pos, p.body.pos) + extra; if (k < job_d) { job_d = k; job = &i; } }; const bool calm = s.wave.phase == Phase::Prep || s.wave.phase == Phase::Victory;
        const bool tank = vehicles_left(s) > 0 && s.wave.alive <= 3 && closest >= 0 && std::any_of(std::begin(s.enemies), std::end(s.enemies), [](const Enemy& e) { return e.hostile() && e.type == EnemyType::Tank; });      // it puts out the lights again and again: first the tank, then the breakers
        if (p.stance != Stance::Downed) for (const Interact& i : s.interacts) {
            if (i.kind == Interact::Breaker && s.circuits[i.circuit].state == CircuitState::Off && (me == 0 || calm) && !tank) want(i, 0);
            if (i.kind == Interact::Medicine && i.available && p.health < 50 && !p.medkits) want(i, 5);
            if (calm && shopping && s.wave.timer > 4 && i.available) {
                if (i.kind == Interact::GunLaptop && wants_gun(p) != WeaponId::None) want(i, 0);
                if (i.kind == Interact::ServiceDesk && ((p.plate_hp < 60 && p.money > 900) || (p.held().reserve < weapon_reserve_max(p.held()) / 2 && p.money > 800) || (p.medkits < 1 && p.money > 1500))) want(i, 8);
                if (i.kind == Interact::ArmorCounter && !p.second_wind && p.money > 4500) want(i, 10);
                if (i.kind == Interact::TuneUpBench && p.held().id == WeaponId::AssemblyRequired && p.held().tier < 3 && p.money > tuneup_price(p.held().tier) + 1200) want(i, 12);
                if (i.kind == Interact::TechLaptop && p.callins[0] == CallinId::None && p.money > 4200) want(i, 14);
            }
        }
        if (climb.busy() && best >= 0 && !climb.on(p)) climb.ladder = -1;                   // somebody is there: first the fight
        const bool climbs = climb.busy(); if (climb.go(s, p, view_yaw, dt)) {
            c.down |= climb.keys; c.pressed |= climb.keys & ~old.down; if (climb.act == StoreClimber::Walk) { walk(s, p, climb.goal, .5f, dt, move); turn(eye, eye + move * 5, 7, dt, err); if (dist_xz(p.body.pos, climb.goal) > 2) c.down |= BTN_SPRINT; } else { move = climb.push; turn(eye, eye + climb.look * 5 + vec3{0, climb.tilt * 5, 0}, 9, dt, err); }
            if (climb.act == StoreClimber::Stick) c.move_y = climb.stick; else if (length2(move) > .01f) { move = normalize(move); c.move_x = dot(move, right_of(yaw)); c.move_y = dot(move, forward_of(yaw)); stuck = dist_xz(p.body.pos, before) < .9f * dt ? stuck + dt : 0; if (stuck > .8f && climb.stage == 0) { press(BTN_JUMP); stuck = 0; path_t = 0; } }
            before = p.body.pos; click = false; c.yaw = yaw; c.pitch = pitch; m.cmd[me] = c; return;
        }
        if (climbs) { path.clear(); path_t = 0; }           // the old way ended at the ladder
        if (p.stance == Stance::Downed && p.second_wind) { c.down |= BTN_USE; if (!(old.down & BTN_USE)) c.pressed |= BTN_USE; }
        if (best >= 0) {
            const Enemy& e = s.enemies[best]; const f32 far = dist(chest(e), eye); seen_t += dt; const bool shield = e.flags & EF_SHIELD_UP; const bool big = is_vehicle(e.type); vec3 at = (far < 16 && seen_t > .5f && !big && e.type != EnemyType::Drone && e.type != EnemyType::Dog && e.type != EnemyType::RoboDog) || shield ? head(e) : chest(e); at += (e.vel - p.body.vel) * .085f;
            turn(eye, at, 9.f * skill, dt, err); if (far > 6 && d.cls != WeaponClass::Melee) c.down |= BTN_ADS; const f32 ok = std::max(.012f, (big ? .8f : at.y > e.pos.y + e.rope_y + 1.5f ? .13f : .24f) / std::max(1.f, far)) * (e.type == EnemyType::Tank ? .45f : 1.f); if (const WeaponSlot& o = p.weapons[1 - p.cur]; big && far > 14 && d.pellets > 1 && o.id != WeaponId::None && o.mag + o.reserve > 0 && p.act == Act::None) press(BTN_WEAPON_NEXT); rest -= dt; off = err; may = ok;      // a shotgun does not reach that far
            if (seen_t > .2f / skill && err < ok && g.mag > 0) { if (d.mode == FireMode::Auto) { if (rest <= 0) { c.down |= BTN_FIRE; burst += dt; if (burst > (far < 8 ? .8f : .35f)) { burst = 0; rest = far < 8 ? .08f : .22f; } } } else if (!click) press(BTN_FIRE); }
            const vec3 to = normalize(flat(e.pos - p.body.pos)); move = vec3{to.z, 0, -to.x} * side; const f32 near = e.type == EnemyType::Riot || e.type == EnemyType::Juggernaut ? 12.f : 7.f; if (far < near) move += to * -1.2f; else if (far > 24) move += to * .8f;
            if (camps && dist_xz(p.body.pos + normalize(move) * .8f, post) > leash) { side = -side; move = vec3{to.z, 0, -to.x} * side; if (dist_xz(p.body.pos + move * .8f, post) > leash) move = flat(post - p.body.pos); }
            if (!same_floor(s, p.body.pos + normalize(move) * .8f, p.body.pos, .34f)) { side = -side; move = vec3{to.z, 0, -to.x} * side; if (!same_floor(s, p.body.pos + normalize(move) * .8f, p.body.pos, .34f)) move = {}; }
            if (big && human && (e.state == EState::Fire || (e.state == EState::Aim && e.state_t > .45f)) && pv(s).mh[best].who == me) { c.down &= ~(u32)(BTN_FIRE | BTN_ADS); c.pressed &= ~(u32)BTN_FIRE; click = false; vec3 way = vec3{to.z, 0, -to.x} * side; if (!same_floor(s, p.body.pos + way * 1.2f, p.body.pos, .34f)) { side = -side; way = way * -1.f; } move = way; turn(eye, eye + way * 5, 9, dt, err); run = true; }
            if (far < 2.f) press(BTN_MELEE);
            if (p.frags > 0 && ((!big && far > 9 && far < 20 && closest_group(s, e) >= 3) || (e.type == EnemyType::Tank && far > 6 && far < 15)) && p.act == Act::None) press(BTN_FRAG);
            if (p.callins[0] != CallinId::None && s.wave.alive > 8 && !p.marking && p.act == Act::None) press(BTN_CALLIN_Q);
            if (p.marking && !click) press(BTN_FIRE);
        } else if (hurt && p.stance != Stance::Downed) {
            if (walk(s, p, hurt->body.pos, 1.3f, dt, move)) { turn(eye, hurt->body.pos + vec3{0, .4f, 0}, 9, dt, err); if (err < .3f || p.reviving == hurt_id) { c.down |= BTN_USE; if (!(old.down & BTN_USE)) c.pressed |= BTN_USE; } } else { turn(eye, eye + move * 5, 7, dt, err); run = true; }
        } else if (job && p.stance != Stance::Downed) {
            if (walk(s, p, job->pos + forward_of(job->yaw) * .95f, .55f, dt, move)) {
                turn(eye, job->pos + vec3{0, job->pos.y > .4f ? .1f : 1.2f, 0}, 9, dt, err); if (job->kind == Interact::Breaker || job->kind == Interact::Medicine) { if (err < .3f) { c.down |= BTN_USE; if (!(old.down & BTN_USE)) c.pressed |= BTN_USE; } } else if (err < .3f) shop(m, me, *job);
            } else { turn(eye, eye + move * 5 + vec3{0, -.2f, 0}, 7, dt, err); run = true; }
        } else if (camps && s.wave.phase == Phase::Fight && !(closest >= 0 && is_vehicle(s.enemies[closest].type) && s.wave.alive + s.wave.to_spawn <= vehicles_left(s))) {      // nobody in sight: back to his place, and there he looks around
            if (!walk(s, p, post, 1.f, dt, move)) { turn(eye, eye + move * 5, 7, dt, err); run = true; } else { wander += dt * .55f; turn(eye, eye + vec3{std::sin(wander), -.12f, std::cos(wander)} * 5.f, 2.2f, dt, err); }
        } else if (closest >= 0 && s.wave.phase == Phase::Fight) { const Enemy& e = s.enemies[closest]; const bool up = is_vehicle(e.type); if (up && (view_t -= dt) <= 0) { view_t = 1.5f; view = view_of(s, p, e); } if (!walk(s, p, up ? view : e.pos, up ? 1.f : 4.f, dt, move)) turn(eye, eye + move * 5, 5, dt, err); else if (up) turn(eye, chest(e), 7.f * skill, dt, err); run = dist_xz(e.pos, p.body.pos) > 25; }
        else if (calm && s.wave.timer > 2 && p.health >= 45) press(BTN_READY);
        if (human && p.stance != Stance::Downed) {
            if (!hiding && p.health + p.plate_hp < 45 && s.wave.phase == Phase::Fight) { hiding = true; hide_t = hide_for = 0; }
            if (hiding) {
                hide_for += dt; if (p.health > 85 || hide_for > 15 || s.wave.phase != Phase::Fight) hiding = false; if ((hide_t -= dt) <= 0) { hide_t = .8f; find_cover(s, p); }
                if (dist_xz(p.body.pos, hide) > .7f) { path_t = std::min(path_t, .3f); walk(s, p, hide, .5f, dt, move); if (best < 0 || dist(s.enemies[best].pos, p.body.pos) > 7.f) { c.down &= ~(u32)(BTN_FIRE | BTN_ADS); c.pressed &= ~(u32)BTN_FIRE; turn(eye, eye + move * 5, 9, dt, err); run = true; } } else move = {};
            }
        }
        if (s.wave.phase == Phase::Fight) shopping = true;
        const bool idle = p.act == Act::None || p.act == Act::Fire; if (idle && g.reserve > 0 && d.mag > 0 && (g.mag == 0 || (best < 0 && g.mag < weapon_mag_size(g) * .6f))) press(BTN_RELOAD);
        if (idle && g.mag == 0 && g.reserve == 0 && p.weapons[1 - p.cur].id != WeaponId::None && p.weapons[1 - p.cur].mag + p.weapons[1 - p.cur].reserve > 0) press(BTN_WEAPON_NEXT); else if (idle && best < 0 && p.weapons[1 - p.cur].id != WeaponId::None && wdef(p.weapons[1 - p.cur].id).price > d.price && p.weapons[1 - p.cur].mag + p.weapons[1 - p.cur].reserve > 20) press(BTN_WEAPON_NEXT);
        if (idle && p.medkits && p.health < 40 && best < 0) press(BTN_MEDKIT);
        const bool dark = zone_light_level(s, p.body.pos) < .3f; if (dark != p.flashlight) press(BTN_LIGHT);
        if (length2(move) > .01f) {
            move = normalize(move); c.move_x = dot(move, right_of(yaw)); c.move_y = dot(move, forward_of(yaw)); if (run && c.move_y > .8f) c.down |= BTN_SPRINT; stuck = dist_xz(p.body.pos, before) < .9f * dt ? stuck + dt : 0; if (stuck > .35f) { press(BTN_JUMP); stuck = 0; path_t = 0; side = -side; }
        }
        before = p.body.pos; click = c.down & BTN_FIRE; c.yaw = yaw; c.pitch = pitch; m.cmd[me] = c;
    }
    static bool clear(const Sim& s, vec3 a, vec3 b) { const RayHit h = s.world.ray(a, normalize(b - a), dist(a, b) - .3f); return !h.hit || (h.flags & COL_THIN); }
    static int closest_group(const Sim& s, const Enemy& e) { int n = 0; for (auto& q : s.enemies) n += q.hostile() && dist(q.pos, e.pos) < 5; return n; }
    static WeaponId wants_gun(const Player& p) { bool rifle = false, smg = false; for (auto& w : p.weapons) { rifle |= w.id == WeaponId::AssemblyRequired; smg |= w.id == WeaponId::ExpressLane; } if (!rifle && p.money >= 2900) return WeaponId::AssemblyRequired; if (!rifle && !smg && p.money >= 1500) return WeaponId::ExpressLane; return WeaponId::None; }
    void shop(StoreGame& m, int me, const Interact& i) {
        Sim& s = m.s; const Player& p = s.players[me]; ShopKind k; if (!interact_shop(i, k)) return; Request q{Request::Buy}; q.shop = (u8)k; q.target = (i16)(&i - s.interacts.data()); auto buy = [&](ItemKind item, int arg) { q.item_kind = (u8)item; q.arg = (u16)arg; const bool ok = sim_request(s, me, q); bought += ok; if (ok) log += strf("%s ", item == ItemKind::Weapon ? wdef((WeaponId)arg).name : "item"); return ok; }; bool any = false;
        if (k == ShopKind::Gun) { if (const WeaponId g = wants_gun(p); g != WeaponId::None) any = buy(ItemKind::Weapon, (int)g); if (p.money > 1000 && p.frags < 2) any |= buy(ItemKind::Frag, 1); if (human) any |= buy(ItemKind::AmmoAll, 0); } else if (k == ShopKind::Service) { if (p.plate_hp < 60) any = buy(ItemKind::Plate, 1); if (p.held().reserve < weapon_reserve_max(p.held()) / 2) any |= buy(ItemKind::Ammo, 0); if (p.medkits < 1 && p.money > 1500) any |= buy(ItemKind::Medkit, 1); }
        else if (k == ShopKind::Armor) any = buy(ItemKind::SelfRevive, 1); else if (k == ShopKind::TuneUp) any = buy(ItemKind::TuneUp, p.held().tier); else if (k == ShopKind::Tech) any = buy(ItemKind::Callin, r.chance(.5f) ? (int)CallinId::Mortar : (int)CallinId::Airstrike);
        if (!any) shopping = false;
    }
};
