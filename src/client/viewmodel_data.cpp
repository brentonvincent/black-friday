// Reads data/viewmodel/*.json: how the hands hold everything (grasps.json, made by art/fparms/grasp.py), where each gun is carried and how it is handled (one file per gun, common.json for what all of them share).
// Everything is read once per gun and turned into numbers and pointers, so nothing is looked up by name while playing.
#include "client/viewmodel_internal.h"
#include <deque>
namespace bf::fp {
namespace {
std::unordered_map<std::string, Grasp> holds; bool holds_read = false; std::deque<Grasp> made; std::deque<Fingers> free_f;
std::vector<std::string> names; GunData guns[(int)WeaponId::COUNT]; std::unordered_map<std::string, Move> common; bool common_read = false; int errors = 0;
const Grasp RELAXED = [] { Grasp g; g.f.a = {0, 0, 0, 12, 18, -3, 18, 30, 17, -1, 24, 34, 19, 2, 29, 38, 21, 6, 33, 38, 21}; return g; }();

void read_holds() {
    holds_read = true; Json j; if (!json_load("viewmodel/grasps.json", j)) return;
    for (const auto& [name, g] : j["grasps"].o) {
        Grasp x; x.left = g["side"].str() == "l"; x.at.p = g["p"].v3(); const Json& r = g["r"]; if (r.size() >= 4) x.at.r = normalize(quat{r[0].num(), r[1].num(), r[2].num(), r[3].num()});
        const Json& q = g["q"]; for (size_t i = 0; i < 21; i++) x.f.a[i] = clampf(q[i].num(RELAXED.f.a[i]), -60.f, 120.f); x.known = true; holds[name] = x;
    }
}
vec3 cm(const Json& a, size_t from = 0) { return vec3{a[from].num(), a[from + 1].num(), a[from + 2].num()} * .01f; }
Xf place6(const Json& a, Xf def = {}) { return a.size() >= 3 ? Xf{cm(a), quat_deg({a[3].num(), a[4].num(), a[5].num()})} : def; }      // x y z in cm, yaw pitch roll in degrees

Curve read_curve(const Json& a) {
    Curve c; for (const Json& k : a.a) { if (k.size() < 2) continue; Curve::Key q{k[0].num(), {}, {}}; for (size_t i = 0; i < 6; i++) q.v[i] = k[i + 1].num(); c.n = std::max(c.n, std::min(6, (int)k.size() - 1)); c.k.push_back(q); }
    std::stable_sort(c.k.begin(), c.k.end(), [](const Curve::Key& x, const Curve::Key& y) { return x.t < y.t; }); const size_t n = c.k.size();
    for (size_t i = 0; i < n; i++) for (size_t v = 0; v < 6; v++) {               // slope at each key: none at the ends and where the value turns round, otherwise the gentler mean of both sides
        c.k[i].m[v] = 0; if (i == 0 || i + 1 >= n) continue; const f32 h0 = std::max(1e-4f, c.k[i].t - c.k[i - 1].t), h1 = std::max(1e-4f, c.k[i + 1].t - c.k[i].t), d0 = (c.k[i].v[v] - c.k[i - 1].v[v]) / h0, d1 = (c.k[i + 1].v[v] - c.k[i].v[v]) / h1;
        if (d0 * d1 > 0) { const f32 w0 = 2 * h1 + h0, w1 = h1 + 2 * h0; c.k[i].m[v] = (w0 + w1) / (w0 / d0 + w1 / d1); }
    }
    return c;
}
std::string real_name(const std::string& s, const std::string& gun) { return s.starts_with("$") ? gun + s.substr(1) : s; }          // "$_mag" = the magazine of this gun
// "home", "seat", "hide", "view", "gun", "mag" ... or "<thing>/<hold>" for a hand, "left:<mesh>/<hold>" for a thing in a hand
Place read_place(const Json& k, const std::string& gun, const std::function<std::string(const std::string&)>& mesh_of, bool hand) {
    Place p; p.t = k[0].num(); const std::string w = k[1].str(); size_t at = 2; if (k[at].type == Json::Array) { p.off = place6(k[at]); at++; } const Json& o = k[at];
    if (w == "home") p.home = true; else if (w == "seat") p.seat = true; else if (w == "hide") p.hidden = true;
    else if (w.starts_with("left:") || w.starts_with("right:")) { const size_t c = w.find(':'); p.on = w[0] == 'l' ? HAND_L : HAND_R; p.g = &grasp(real_name(w.substr(c + 1), gun)); }
    else if (const size_t c = w.find('>'); c != std::string::npos) { p.on = node_id(w.substr(0, c)); p.g = &grasp(real_name(w.substr(c + 1), gun)); }          // "view>eq_phone/l": the hand holds a phone that is there, whether one is drawn or not
    else if (const size_t s = w.find('/'); hand && s != std::string::npos) { const std::string thing = w.substr(0, s); p.on = node_id(thing); p.g = &grasp((thing == "gun" ? gun : mesh_of(thing)) + w.substr(s)); }
    else p.on = node_id(w);
    p.arc = cm(o["arc"]); p.via = o["via"].boolean(); p.open = clampf(o["open"].num(), 0.f, 1.f); if (o.has("f")) p.f = &grasp(o["f"].str()).f; return p;
}
Move read_move(const Json& j, const std::string& gun) {
    Move m; m.len = std::max(.05f, j["len"].num(1)); m.loop = j["loop"].boolean(); m.blend = clampf(j["blend"].num(.16f), .01f, 1.f); m.finger_off = j["finger_off"].num(); m.steady = clampf(j["steady"].num(), 0.f, 1.f); m.fresh = j["fresh"].num(2.f);
    auto real = [&](const std::string& s) { return real_name(s, gun); }; auto mesh_of = [&](const std::string& thing) { const Json& t = j["things"][thing]; return t ? real(t["mesh"].str()) : gun + "_" + thing; };
    auto track = [&](const Json& a, bool hand) { Track t; for (const Json& k : a.a) if (k.size() >= 2) t.push_back(read_place(k, gun, mesh_of, hand)); std::stable_sort(t.begin(), t.end(), [](const Place& a_, const Place& b) { return a_.t < b.t; }); return t; };
    m.gun = read_curve(j["gun"]); m.hand[0] = track(j["left"], true); m.hand[1] = track(j["right"], true);
    for (int k = 0; k < 2; k++) if (const Json& e = j[k ? "elbow_r" : "elbow_l"]; e.size() > 0 && e[0].size() > 0) m.elbow[k] = read_curve(e); else if (e.size() >= 3) { m.elbow[k].n = 3; m.elbow[k].k.push_back({0, {e[0].num(), e[1].num(), e[2].num()}, {}}); }
    for (const auto& [name, t] : j["things"].o) { Thing x; x.id = node_id(name); x.mesh = real(t["mesh"].str()); x.m = !x.mesh.empty() && vfs_exists("mesh/" + x.mesh + ".bfm") ? gfx_mesh(x.mesh) : 0; x.way = track(t["way"], false); if (t.has("in")) { x.in = place6(t["in"]); x.has_in = true; } if (!x.m) { errors++; LOGW("viewmodel: thing '%s' has no mesh '%s'", name.c_str(), x.mesh.c_str()); } m.things.push_back(std::move(x)); }
    for (const auto& [name, t] : j["parts"].o) { if (t[0][1].type == Json::String) { Thing x; x.id = node_id(name); x.way = track(t, false); m.things.push_back(std::move(x)); } else m.parts.push_back({node_id(name), read_curve(t)}); }
    for (const Json& k : j["kicks"].a) m.kicks.push_back({k[0].num(), cm(k, 1), vec3{k[4].num(), k[5].num(), k[6].num()}});
    return m;
}
Feel read_feel(const Json& k) {
    Feel f; if (k["move"].size() >= 3) f.p = cm(k["move"]); f.r = k["turn"].v3(f.r); f.pivot = k["pivot"].size() >= 3 ? cm(k["pivot"]) : vec3{}; f.sights = clampf(k["sights"].num(), 0.f, 1.f);
    f.snap = clampf(k["snap"][0].num(f.snap), 4.f, 160.f); f.snap_z = clampf(k["snap"][1].num(f.snap_z), .08f, .97f); f.push = clampf(k["push"][0].num(f.push), 2.f, 60.f); f.push_z = clampf(k["push"][1].num(f.push_z), .2f, .97f); f.share_snap = k["share"][0].num(f.share_snap); f.share_push = k["share"][1].num(f.share_push);
    f.aim_p = k["aim"][0].num(f.aim_p); f.aim_r = k["aim"][1].num(f.aim_r); f.aim_push = k["aim"][2].num(1); const Json& q = k["rattle"]; f.rattle = {q[0].num() * .01f, q[1].num(), q[2].num()}; f.first = k["bite"][0].num(1); f.later = k["bite"][1].num(1); f.later_by = k["bite"][2].num(f.later_by);
    auto six = [](const Json& a, vec3& p, vec3& r) { if (a.size() >= 6) p = cm(a), r = {a[4].num(), a[3].num(), a[5].num()}; };          // in the file yaw comes before pitch, as everywhere
    if (const Json& w = k["row"]; w["to"].size() >= 6) { f.row = true; six(w["to"], f.row_p, f.row_r); f.row_shots = std::max(.5f, w["shots"].num(4)); f.row_held = w["held"].num(1); f.row_back = std::max(.03f, w["back"].num(.2f)); }
    six(k["after"], f.after_p, f.after_r); return f;
}
const std::string TABLE_DIR = "viewmodel/";
// A move replaces the one of the same name as a whole. With "like" it starts from a move of the file that this gun is like and replaces single lines; a name that is not there is looked for in common.json later.
void take_moves(Json& a, const Json& b) {
    for (const auto& [name, own] : b.o) {
        Json m = own; if (const std::string like = own["like"].str(); !like.empty()) for (const auto& [n, x] : a.o) if (n == like) { m = x; for (const auto& [k, v] : own.o) if (k != "like") { bool hit = false; for (auto& [kn, old] : m.o) if (kn == k) { old = v; hit = true; } if (!hit) m.o.push_back({k, v}); } break; }
        bool hit = false; for (auto& [n, x] : a.o) if (n == name) { x = m; hit = true; } if (!hit) a.o.push_back({name, m});
    }
}
void merge(Json& a, const Json& b) { for (const auto& [k, v] : b.o) { Json* at = nullptr; for (auto& [n, x] : a.o) if (n == k) at = &x; if (!at) a.o.push_back({k, v}); else if (at->type == Json::Object && v.type == Json::Object && k != "moves") merge(*at, v); else if (k == "moves") take_moves(*at, v); else *at = v; } }
Json read_file(const std::string& name, int depth = 0) {
    Json j; if (!json_load(TABLE_DIR + name + ".json", j)) { j = Json{}; j.type = Json::Object; } if (const std::string like = j["like"].str(); !like.empty() && depth < 4) { Json base = read_file(like, depth + 1); merge(base, j); return base; } return j;
}
void read_gun(WeaponId id) {
    GunData& g = guns[(int)id]; g.ready = true; g.mesh = wdef(id).mesh; if (g.mesh.empty() || !vfs_exists("mesh/" + g.mesh + ".bfm")) return; const std::string& n = g.mesh; g.body = gfx_mesh(n); const Json j = read_file(n); quat q; vec3 p;
    const auto& sub = gfx_mesh_info(g.body).submeshes; for (size_t i = 0; i < sub.size() && i < 64; i++) if (sub[i] == n + "_irons") g.no_irons &= ~(1ull << i); if (vfs_exists("mesh/" + n + "_irons_down.bfm")) g.irons_down = gfx_mesh(n + "_irons_down");
    g.iron_eye = {0, .10f, .2f}; if (gfx_socket(g.body, "iron_eye", p, q)) g.iron_eye = p; g.muzzle = {0, .05f, -.3f}; if (gfx_socket(g.body, "muzzle", p, q)) g.muzzle = p; g.length = std::max(.1f, -g.muzzle.z); g.one_hand = !wdef(id).two_handed;
    g.hip = place6(j["hip"], {{.13f, -.15f, -.34f}, {}}); g.rest = place6(j["rest"], g.hip); g.sprint = place6(j["sprint"], g.hip); g.crouch = place6(j["crouch"]); g.wall = place6(j["wall"], {{-.02f, .03f, .08f}, quat_deg({18, 24, -8})});
    if (j["eye"].size() >= 3) g.iron_eye = cm(j["eye"]);     // where the eye goes when he aims, for guns whose socket is not the best place for it
    g.iron_bead = g.iron_eye + vec3{0, 0, -1}; g.iron_turn = {}; if (j["bead"].size() >= 3) { g.iron_bead = cm(j["bead"]); g.iron_turn = quat_from_to(g.iron_bead - g.iron_eye, {0, 0, -1}); }     // a gun with a bead is held with the eye above the barrels: they rise towards the crosshair and the hands stay low
    if (j["elbow_l"].size() >= 3) g.elbow_l = cm(j["elbow_l"]);
    if (j["elbow_r"].size() >= 3) g.elbow_r = cm(j["elbow_r"]);
    g.mass = clampf(j["mass"].num(1), .3f, 3.f); g.feel = read_feel(j["kick"]); if (!j["kick"].has("push")) g.feel.push = 13.f / std::sqrt(g.mass); g.recoil = read_curve(j["recoil"]);
    // Parts: every mesh <gun>_<name> that has a socket of its name; the file says how it moves.
    for (const char* part : {"barrels", "lever", "shell_a", "shell_b", "bolt", "mag", "trigger", "slide", "cylinder", "hammer", "pump", "box", "cover", "belt", "scope8", "string", "coil", "crane", "limb_l", "limb_r", "bolt_ammo", "dart", "blade", "shell", "rounds", "rocket"}) {
        if (!vfs_exists("mesh/" + n + "_" + part + ".bfm") || !gfx_socket(g.body, std::string_view(part) == "rounds" ? "cylinder" : part, p, q)) continue;
        Part x; x.id = node_id(part); x.name = part; x.mesh = gfx_mesh(n + "_" + part); x.seat = {p, q}; if (x.name == "mag" && vfs_exists("mesh/" + n + "_magx.bfm")) x.mesh_long = gfx_mesh(n + "_magx");
        const Json& d = j["parts"][part]; x.slide = cm(d["slide"]); x.turn = d["turn"].v3(); x.scale = d["scale"].v3({1, 1, 1}); x.fire = read_curve(d["fire"]); x.lock = d["lock"].boolean(); x.per_shot = d["per_shot"].num(); x.spins = d["spins"].num(); x.on = d.has("on") ? node_id(d["on"].str()) : GUN; g.parts.push_back(std::move(x));
    }
    if (vfs_exists("mesh/" + n + "_nose.bfm") && vfs_exists("mesh/" + n + "_mag.bfm")) { g.nose = gfx_mesh(n + "_nose"); const MeshId pack = gfx_mesh(n + "_mag"); for (int i = 0; i < 8 && gfx_socket(pack, "nose_" + std::to_string(i), p, q); i++) g.noses.push_back({p, q}); }
    auto seat = [&](const char* socket, Xf& to, bool& has) { if (gfx_socket(g.body, socket, p, q)) { to = {p, q}; has = true; } }; seat("sight", g.optic, g.has_optic); seat("under", g.under, g.has_under); seat("laser", g.laser, g.has_laser); seat("suppressor", g.tube, g.has_tube);
    if (j.has("optic_on")) { g.optic_on = node_id(j["optic_on"].str()); vec3 a; quat b; for (const Part& x : g.parts) if (x.id == g.optic_on && gfx_socket(x.mesh, "sight", a, b)) g.optic = Xf{x.seat.p, x.seat.r} * Xf{a, b}; }
    if (j.has("grip_on")) g.grip_on = node_id(j["grip_on"].str());
    if (j.has("laser_on")) g.laser_on = node_id(j["laser_on"].str());
    if (gfx_socket(g.body, "mag", p, q)) { g.mag_seat = {p, q}; bool part = false; for (const Part& x : g.parts) part |= x.name == "mag"; if (!part && vfs_exists("mesh/" + n + "_magx.bfm")) g.mag_extra = gfx_mesh(n + "_magx"); }
    g.free_l = place6(j["free_l"], {{-.17f, -.34f, -.36f}, quat_deg({-12, 25, 80})}); g.empty_hides = j["empty_hides"].str(); g.rpm = std::max(20.f, wdef(id).rpm);
    if (!holds_read) read_holds();
    static const Grasp free_hand = [] { Grasp x = RELAXED; x.left = true; return x; }();
    g.hold_r = &grasp(n + "/grip_r"); g.off_r = holds.count(n + "/grip_r_off") ? &grasp(n + "/grip_r_off") : g.hold_r; g.hold_l = g.one_hand && !holds.count(n + "/grip_l") ? &free_hand : &grasp(n + "/grip_l"); g.foregrip = nullptr; if (g.has_under && holds.count("att_grip/l")) { Grasp m = holds["att_grip/l"]; m.at = g.under * m.at; made.push_back(m); g.foregrip = &made.back(); }
    if (const std::string on = j["hold_l_on"].str(); !on.empty()) for (const Part& x : g.parts) if (x.name == on) {          // the hand rides on a part, the pump for example
        g.hold_l_on = x.id; for (const Grasp** h : {&g.hold_l, &g.foregrip}) if (*h) { Grasp m = **h; m.at = inverse(x.seat) * m.at; made.push_back(m); *h = &made.back(); }
    }
    static Json shared; if (!common_read) { common_read = true; shared = Json{}; if (json_load("viewmodel/common.json", shared)) for (const auto& [name, m] : shared["moves"].o) common[name] = read_move(m, "wpn_none"); }
    for (const auto& [name, m] : j["moves"].o) {
        const std::string like = m["like"].str(); if (like.empty()) { g.moves[name] = read_move(m, n); continue; }          // the move that all guns share, with some of its lines replaced
        Json x = shared["moves"][like]; if (x.type != Json::Object) { errors++; LOGW("viewmodel: %s wants to be like '%s', which is not in data/viewmodel/common.json", name.c_str(), like.c_str()); x = Json{}; x.type = Json::Object; }
        for (const auto& [k, v] : m.o) { bool hit = false; for (auto& [kn, old] : x.o) if (kn == k) { old = v; hit = true; } if (!hit) x.o.push_back({k, v}); } g.moves[name] = read_move(x, n);
    }
}
} // namespace

const Grasp& grasp(const std::string& name) {
    if (!holds_read) read_holds();
    if (auto it = holds.find(name); it != holds.end()) return it->second;
    errors++; LOGW("viewmodel: nobody has shown the hand how to hold '%s' (data/viewmodel/grasps.json), it stays relaxed", name.c_str()); Grasp g = RELAXED; g.left = name.ends_with("_l") || name.ends_with("/l"); return holds[name] = g;
}
int node_id(std::string_view name) {
    if (names.empty()) names = {"view", "gun", "left", "right"};
    for (size_t i = 0; i < names.size(); i++) if (names[i] == name) return (int)i;
    if (names.size() >= MAX_NODES) { LOGE("viewmodel: too many different things, '%s' is left out", std::string(name).c_str()); return VIEW; }
    names.emplace_back(name); return (int)names.size() - 1;
}
const std::string& node_name(int id) { static const std::string none = "?"; return id >= 0 && id < (int)names.size() ? names[(size_t)id] : none; }
const GunData& gun_data(WeaponId id) { const int i = (int)id < (int)WeaponId::COUNT ? (int)id : 0; if (!guns[i].ready) read_gun((WeaponId)i); return guns[i]; }
const Move* find_move(const GunData& g, const char* name) { if (auto it = g.moves.find(name); it != g.moves.end()) return &it->second; if (auto it = common.find(name); it != common.end()) return &it->second; return nullptr; }
int data_errors() { return errors; }
void data_reset() { errors = 0; for (GunData& g : guns) g = GunData{}; holds.clear(); made.clear(); common.clear(); holds_read = common_read = false; }

std::array<f32, 6> Curve::at(f32 t) const {
    if (k.empty()) return {};
    if (t <= k.front().t) return k.front().v;
    if (t >= k.back().t) return k.back().v;
    size_t i = 1; while (k[i].t < t) i++; const Key &a = k[i - 1], &b = k[i]; const f32 h = std::max(1e-5f, b.t - a.t), x = (t - a.t) / h, x2 = x * x, x3 = x2 * x; std::array<f32, 6> o{};
    for (size_t v = 0; v < 6; v++) o[v] = a.v[v] * (2 * x3 - 3 * x2 + 1) + a.m[v] * h * (x3 - 2 * x2 + x) + b.v[v] * (3 * x2 - 2 * x3) + b.m[v] * h * (x3 - x2);
    return o;
}
} // namespace bf::fp
