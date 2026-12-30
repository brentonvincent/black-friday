// What people wear and carry: data/outfits.json (one finished mesh per look, docs/briefs/char_gear.md), the guns with their moving parts and attachments, and the small things in their hands.
#include "client/characters_internal.h"
#include "asset/json.h"
#include "ui/words.h"
namespace bf::people {
namespace {
using Looks = std::unordered_map<std::string, std::vector<Outfit>>; std::unordered_map<std::string, Looks> shelves;      // one shelf for each second list (Theme::looks), "" = the store. They stay: somebody may still wear what lies there
bool ends(std::string_view s, std::string_view e) { return s.size() >= e.size() && s.substr(s.size() - e.size()) == e; }
Outfit dress(const std::string& mesh) {
    Outfit o; if (mesh.empty() || !vfs_exists("mesh/" + mesh + ".bfm")) return o;
    o.mesh = gfx_mesh(mesh); const MeshInfo& m = gfx_mesh_info(o.mesh);
    for (size_t i = 0; i < m.submeshes.size() && i < 64; i++) { const std::string& n = m.submeshes[i]; if (ends(n, "_lens")) o.lens |= 1ull << i; else if (ends(n, "_led")) o.led |= 1ull << i; else if (ends(n, "_strip")) o.strip |= 1ull << i; else for (int k = 0; k < 3; k++) if (ends(n, k == 0 ? "_plate1" : k == 1 ? "_plate2" : "_plate3")) o.plate[k] |= 1ull << i; }
    if (!gfx_socket(o.mesh, "lamp", o.lamp_at, o.lamp_rot, &o.lamp_bone)) o.lamp_bone = -1;
    return o;
}
void read_looks(Looks& looks, const std::string& file_, bool over) {      // over: what this list has takes the place of what was there
    Json j; if (vfs_exists(file_)) json_load(file_, j); else LOGW("characters: %s is missing%s", file_.c_str(), over ? "" : ", everybody wears the base clothes");
    const bool drawn = dress("chr_base_tac").mesh != 0;     // without a renderer (tests) there are no meshes, but everybody has the size of his outfit all the same
    for (const auto& [look, list] : j["looks"].o) {
        std::vector<Outfit> v;
        for (const Json& e : list.a) {
            const std::string name = e["mesh"].str(); Outfit o = dress(name); if (!o && (drawn || !vfs_exists("mesh/" + name + ".bfm"))) { LOGW("characters: outfit '%s' (%s) has no mesh, left out", name.c_str(), look.c_str()); continue; }
            o.girth = clampf(e["girth"].num(1.f), .6f, 2.f); o.head = clampf(e["head"].num(1.f), .8f, 1.4f);      // head: how much bigger his head is than others of his kind have it, for the bullets
            const Json& s = e["scale"]; o.lo = clampf(s.size() ? s[0].num(1.f) : s.num(1.f), .8f, 1.3f); o.hi = std::max(o.lo, clampf(s.size() > 1 ? s[1].num(1.f) : o.lo, .8f, 1.3f));
            for (const Json& t : e["tints"].a) o.tints.push_back({t.v3({1, 1, 1}), 1.f});
            if (o.lamp_bone < 0 && look.starts_with("player") && rig()) { o.lamp_bone = rig()->b[CHEST]; o.lamp_at = {-.093f, -.172f, -.126f}; }      // no socket (or no renderer): all four wear it there
            v.push_back(std::move(o));
        }
        if (!v.empty() || !over) looks[look] = std::move(v);
    }
}
const Looks& looks_here() {
    static const Looks* here = nullptr; static u32 turn = 0; if (here && turn == theme_turn()) return *here;
    turn = theme_turn(); const std::string second = theme().looks; const auto [at, fresh] = shelves.try_emplace(second); if (fresh) { read_looks(at->second, "outfits.json", false); if (!second.empty()) read_looks(at->second, second, true); } here = &at->second; return *here;
}
constexpr const char* LOOK[(int)EnemyType::COUNT] = {"looter", "assault", "specialist", "marksman", "riot", "heavy", "handler", "", "", "", "paratrooper", "juggernaut", "", "", ""};      // machines have no clothes

struct PartDef { MeshId mesh = 0; vec3 at; quat rot; enum Kind : u8 { Still, Slides, Mag, Opens, Rides, Rounds, Spins, Belt, Nose, Swings } kind = Still; vec3 slide, turn, scale{1, 1, 1}; int on = -1; };      // Opens: slide, turn (degrees around x, y, z) and scale are its way, the same numbers as in data/viewmodel. Rides: goes with the part before it that opens. Rounds: the same, and gone while the loader is in his hand. Spins: turns around the barrel's axis. Belt, and a rocket: gone when nothing is loaded. Nose: one in each socket nose_0.. of the magazine, as many as are left. Swings: the lever, it turns while the bolt slides
struct GunParts { std::vector<PartDef> parts; bool opens = false, rocket = false, belt = false; std::vector<mat4> noses; f32 travel = 0, turn = 0; MeshId magx = 0, irons_down = 0; u64 irons = 0; };
Gun guns[(int)WeaponId::COUNT]; GunParts loose[(int)WeaponId::COUNT]; bool guns_ready[(int)WeaponId::COUNT] = {};
MeshId file(const std::string& n) { return vfs_exists("mesh/" + n + ".bfm") ? gfx_mesh(n) : 0; }
// How a thing lies in his hand, said by the hand: what his fingers close around, where they point and where the thumb is, all in the axes of the thing. Gives what Gun::hold and push want.
mat4 hand_on(vec3 fist, vec3 fingers, vec3 thumb) {
    const vec3 z = normalize(-fingers), x = normalize(cross(thumb, z)), y = cross(z, x); mat4 m; m.m[0][0] = x.x; m.m[0][1] = x.y; m.m[0][2] = x.z; m.m[1][0] = y.x; m.m[1][1] = y.y; m.m[1][2] = y.z; m.m[2][0] = z.x; m.m[2][1] = z.y; m.m[2][2] = z.z;
    const quat q = quat_from_mat(m); const Rig* r = rig(); return r ? mat_trs(fist - rotate(q, FIST_L), q) * inverse_affine(r->mag_hand) : mat4{};
}
void load_gun(WeaponId id) {
    Gun& g = guns[(int)id]; GunParts& l = loose[(int)id]; guns_ready[(int)id] = true; if (id == WeaponId::None) return;
    const WeaponDef& d = wdef(id); const std::string n = d.mesh; g.any = true; g.two_handed = d.two_handed; g.lever = id == WeaponId::OldStock ? 52 * DEG : 0; g.pump = d.mode == FireMode::Pump && g.lever == 0; g.bolts = d.mode == FireMode::Bolt && d.cls != WeaponClass::Crossbow; g.spins = d.spin_s > 0; g.covered = d.cls == WeaponClass::Lmg && !g.spins && id != WeaponId::Overstock; const bool tube = d.cls == WeaponClass::Launcher; if (!d.two_handed) { g.grip_l = {-.012f, -.012f, -.012f}; g.muzzle = {0, .058f, -.15f}; g.mag_at = CLIP_WELL_S; } else g.mag_at = CLIP_WELL_L;
    // These have their left hand and their eye somewhere else (the numbers of their sockets, for the tests without meshes).
    if (tube) { g.fore = Gun::Bar; g.grip_l = {0, .012f, -.205f}; g.eye = {-.115f, .205f, .230f}; g.muzzle = {0, .122f, -.402f}; g.mag_at = CLIP_WELL_T; g.thick = .07f; } else if (g.spins) { g.fore = Gun::Iron; g.grip_l = {-.004f, .231f, -.188f}; g.muzzle = {0, .131f, -.748f}; g.mag_at = CLIP_WELL_H; g.thick = .10f; }
    else if (id == WeaponId::ThreeForTwo) { g.fore = Gun::Bar; g.grip_l = {0, -.014f, -.109f}; g.rack = .040f; } else if (id == WeaponId::TwoForOne) { g.breaks = -38 * DEG; g.hinge = {0, .036f, -.150f}; g.grip_l = {0, .026f, -.256f}; g.mag_at = {0, .062f, -.104f}; g.twin = .014f; }
    else if (id == WeaponId::SpecialOrder) { g.knob = {-.045f, .073f, -.061f}; g.rack = .062f; } else if (id == WeaponId::Stampede) { g.knob = {-.038f, .088f, -.148f}; g.rack = .080f; }
    else if (id == WeaponId::CarryOut) { g.knob = {-.045f, .088f, -.098f}; g.rack = .072f; } else if (id == WeaponId::Overstock) { g.knob = {-.038f, .082f, -.106f}; g.rack = .072f; } else if (id == WeaponId::TriplePoints) { g.knob = {-.038f, .080f, -.105f}; g.rack = .072f; }
    else if (id == WeaponId::FamilySize) { g.knob = {-.036f, .063f, -.124f}; g.rack = .060f; } else if (id == WeaponId::NextDay) { g.knob = {-.036f, .072f, -.082f}; g.rack = .080f; g.grip_l = {0, .049f, -.300f}; g.muzzle = {0, .066f, -.800f}; }
    else if (id == WeaponId::OldStock) { g.hinge = {0, .015f, -.116f}; g.grip_l = {0, .018f, -.236f}; g.mag_at = {.017f, .034f, -.080f}; g.muzzle = {0, .056f, -.600f}; } else if (id == WeaponId::SeasonalItem) { g.draws = .100f; g.handle = {.053f, -.015f, .006f}; g.grip_l = {0, .021f, -.250f}; g.muzzle = {0, .062f, -.640f}; } else if (id == WeaponId::FinalSale) { g.lifts = 60 * DEG; g.draws = .110f; g.handle = {.064f, -.019f, .005f}; g.grip_l = {0, .037f, -.300f}; g.muzzle = {0, .074f, -1.010f}; }
    g.well = g.mag_at; const quat palm_up = quat_axis({0, 1, 0}, -30 * DEG) * quat_axis({1, 0, 0}, -90 * DEG), along = quat_axis({1, 0, 0}, 90 * DEG); const vec3 palm{-.028f, -.115f, -.045f}; auto wide = [&](vec3 front, vec3 bottom, f32 fingers) { g.hold = mat_translate(front - palm); g.push = mat_trs(bottom - rotate(palm_up, palm), palm_up); g.spread = fingers; };      // on the way he clamps it, his palm on its front; under the gun the palm lies below it
    if (g.covered) wide({-.002f, -.060f, -.057f}, {-.002f, -.126f, -.002f}, 1); else if (id == WeaponId::DartBlaster) wide({0, -.005f, -.056f}, {0, -.066f, 0}, .8f); else if (id == WeaponId::RayGun) wide({0, -.036f, -.037f}, {0, -.070f, 0}, .6f);
    else if (id == WeaponId::Stampede) wide({0, -.088f, -.055f}, {0, -.161f, -.003f}, 1); else if (id == WeaponId::FreeDelivery) { g.hold = g.push = mat_translate({-.075f, -.045f, -.10f}); g.nearer = .12f; } else if (g.twin > 0) { g.hold = hand_on({-.006f, -.012f, -.020f}, {.34f, .06f, -.94f}, {-.66f, .75f, -.10f}); g.push = hand_on({-.016f, -.026f, .014f}, {.34f, .06f, -.94f}, {-.66f, .75f, -.10f}); }
    else if (id == WeaponId::Overstock) wide({0, -.070f, -.043f}, {0, -.144f, -.003f}, .5f); else if (id == WeaponId::FamilySize) wide({-.001f, -.040f, -.050f}, {-.001f, -.097f, -.002f}, .6f);
    else if (g.bolts) g.hold = mat_translate({0, id == WeaponId::FinalSale ? .010f : id == WeaponId::SeasonalItem ? .060f : .045f, 0}); else if (id == WeaponId::PriceCheck) g.hold = g.push = mat_translate({0, .015f, 0});
    else if (id == WeaponId::RainCheck) { g.hold = mat_trs({0, .012f, -.03f}, along); g.push = mat_translate({-.07f, .035f, -.06f}); }      // a flat magazine is held lower than it goes in; the bolt hangs in his fist and is laid on the rail from the left. A drum is held like the machine gun's box, a parcel by its left side, two shells lie in his fingers, the hand comes from the left with the thumb on top
    if (n.empty()) return;
    g.body = file(n); g.whole = file(n + "_world"); const MeshId m = g.body ? g.body : g.whole; if (!m) return;
    quat q; vec3 p; if (gfx_socket(m, "grip_l", p, q)) g.grip_l = p; if (gfx_socket(m, "muzzle", p, q)) g.muzzle = p; if (gfx_socket(m, "iron_eye", p, q)) g.eye = p; if (gfx_socket(m, "bolt", p, q)) g.bolt = p; if (gfx_socket(m, g.breaks != 0 ? "barrels" : "cover", p, q)) g.hinge = p; if (gfx_socket(m, "mag", p, q)) { g.mag_at = p; g.mag_rot = q; }
    if (!g.body) return;
    const auto& sub = gfx_mesh_info(g.body).submeshes; for (size_t i = 0; i < sub.size() && i < 64; i++) if (sub[i] == n + "_irons") l.irons |= 1ull << i;
    l.magx = file(n + "_magx"); l.irons_down = file(n + "_irons_down"); g.loader = file(n + (g.twin > 0 ? "_shell_a" : "_loader"));
    struct { const char* name; f32 travel; PartDef::Kind kind; vec3 slide, turn, scale{1, 1, 1}; } all[] = {{"slide", id == WeaponId::SelfCheckout ? .030f : .038f, g.bolts ? PartDef::Still : PartDef::Slides}, {"bolt", .07f, PartDef::Slides}, {"pump", .082f, PartDef::Slides}, {"mag", 0, PartDef::Mag}, {"box", 0, PartDef::Mag}, {"trigger", 0, PartDef::Still}, {"crane", 0, PartDef::Opens, {}, {0, 0, 95}}, {"cylinder", 0, PartDef::Rides}, {"rounds", 0, PartDef::Rounds}, {"hammer", 0, PartDef::Still}, {"cover", 0, PartDef::Opens, {}, {-75, 0, 0}}, {"belt", 0, g.spins ? PartDef::Belt : PartDef::Mag},
        {"lever", 0, g.breaks != 0 ? PartDef::Opens : g.lever != 0 ? PartDef::Swings : PartDef::Still, {}, {0, 28, 0}}, {"barrels", 0, g.spins ? PartDef::Spins : PartDef::Opens, {}, {-38, 0, 0}}, {"shell_a", 0, PartDef::Rounds}, {"shell_b", 0, PartDef::Rounds}, {"rocket", 0, PartDef::Mag},
        {"scope8", 0, PartDef::Still}, {"string", 0, PartDef::Opens, {0, 0, -.071f}, {}, {1.085f, 1, .03f}}, {"coil", 0, PartDef::Still}, {"limb_l", 0, PartDef::Opens, {}, {0, -15, 0}}, {"limb_r", 0, PartDef::Opens, {}, {0, 15, 0}}, {"bolt_ammo", 0, PartDef::Mag}, {"dart", 0, PartDef::Still}, {"blade", 0, PartDef::Still}};
    for (const auto& a : all) { PartDef x; x.mesh = file(n + "_" + a.name); if (!x.mesh || !gfx_socket(g.body, std::string_view(a.name) == "rounds" ? "cylinder" : a.name, x.at, x.rot)) continue; x.kind = a.kind; x.slide = a.slide; x.turn = a.turn * DEG; x.scale = a.scale; if (a.kind == PartDef::Opens) l.opens = true; if ((a.kind == PartDef::Rides || a.kind == PartDef::Rounds) && !l.parts.empty() && l.opens) { x.on = 0; for (size_t i = 0; i < l.parts.size(); i++) if (l.parts[i].kind == PartDef::Opens) x.on = (int)i; } if (a.kind == PartDef::Slides) { l.travel = g.bolts ? g.draws : g.lever != 0 ? .062f : g.knob.x != 0 || id == WeaponId::ThreeForTwo ? g.rack : a.travel; l.turn = g.bolts ? g.lifts : 0; } if (a.kind == PartDef::Mag && !g.mag) { g.mag = x.mesh; g.mag_at = x.at; g.mag_rot = x.rot; } l.parts.push_back(x); }
    g.well = g.mag_at; for (const PartDef& c : l.parts) if ((c.kind == PartDef::Rides || g.twin > 0) && c.on >= 0) { const PartDef& on = l.parts[(size_t)c.on]; const f32 a = length(on.turn); const quat open = on.rot * quat_axis(on.turn, a) * conj(on.rot); g.well = on.at + rotate(open, g.mag_at - on.at); if (g.twin > 0) g.mag_rot = open; break; }
    l.rocket = file(n + "_rocket") != 0; for (const PartDef& c : l.parts) l.belt |= c.kind == PartDef::Belt;
    if (const MeshId nose = file(n + "_nose"); nose && g.mag) { PartDef x; x.mesh = nose; x.kind = PartDef::Nose; l.parts.push_back(x); for (int i = 0; i < 8; i++) if (gfx_socket(g.mag, "nose_" + std::to_string(i), p, q)) l.noses.push_back(mat_trs(p, q)); }
}
std::unordered_map<std::string, MeshId> things;
}
const Outfit& outfit_of(const char* look, u32 pick) {
    const Looks& looks = looks_here(); if (auto it = looks.find(look); it != looks.end() && !it->second.empty()) return it->second[pick % it->second.size()];
    static const Outfit base = dress("chr_base_tac"); return base;
}
const Outfit& outfit_enemy(EnemyType t, u32 pick, bool bomb) { return outfit_of(bomb && t == EnemyType::Assault ? "bomber" : bomb && t == EnemyType::Looter ? "maniac" : LOOK[(int)t], pick); }      // a soldier who wears a bomb has clothes of his own: whoever looks closely sees it on his back
const Outfit& outfit_player(int skin) { return outfit_of("player", (u32)std::max(0, skin)); }
f32 outfit_scale(const Outfit& o, u32 pick) { return lerpf(o.lo, o.hi, (f32)((pick * 73u + 29u) % 101u) / 100.f); }
vec4 outfit_tint(const Outfit& o, u32 pick) { return o.tints.empty() ? vec4{1, 1, 1, 1} : o.tints[(pick * 5u + pick / 7u) % o.tints.size()]; }

const Gun& gun_of(WeaponId id) { const int i = (int)id < (int)WeaponId::COUNT ? (int)id : 0; if (!guns_ready[i]) load_gun((WeaponId)i); return guns[i]; }
void gun_draw(Scene& out, const mat4& x, WeaponId id, u16 attach, u32 key, u32 flags, f32 slide, f32 turn, const mat4* mag, f32 lid, f32 whirl, int rounds) {
    const Gun& g = gun_of(id); const GunParts& l = loose[(int)id]; const bool optic = attach & ATT_SIGHTS, open = l.opens && lid > .01f, spent = rounds == 0 && (l.rocket || l.belt), apart = g.body && (mag || slide > .01f || turn > .01f || open || whirl != 0 || spent || (rounds >= 0 && rounds < (int)l.noses.size()) || (attach & ATT_EXTMAG) || (optic && l.irons));
    if (!apart) { if (g.whole || g.body) out.moving(g.whole ? g.whole : g.body, x, key, flags); }
    else {
        DrawItem& b = out.moving(g.body, x, key, flags); if (optic) { b.submesh_mask &= ~l.irons; if (l.irons_down) out.moving(l.irons_down, x, key, flags); }
        auto opened = [&](const PartDef& p) { const f32 a = length(p.turn); return mat_trs(p.at + rotate(p.rot, p.slide * lid), a > 0 ? p.rot * quat_axis(p.turn, a * lid) : p.rot) * mat_scale(lerp(vec3{1, 1, 1}, p.scale, lid)); };
        for (const PartDef& p : l.parts) {
            if ((p.kind == PartDef::Rounds && mag) || (p.kind == PartDef::Belt && (mag || spent))) continue;      // the empty cases have fallen out, the new rounds come with the loader
            if (p.kind == PartDef::Nose) { if (mag && length2(mag->col3(0)) < 1e-6f) continue; const mat4 box = mag ? *mag : x * mat_trs(g.mag_at, g.mag_rot); for (int i = 0, left = rounds < 0 ? (int)l.noses.size() : std::min(rounds, (int)l.noses.size()); i < left; i++) out.moving(p.mesh, box * l.noses[(size_t)i], key, flags); continue; }
            const bool goes = p.kind == PartDef::Slides; mat4 at = x * mat_trs(p.at + rotate(p.rot, {0, 0, goes ? slide * l.travel : 0.f}), goes && turn > 0 ? p.rot * quat_axis({0, 0, 1}, turn * l.turn) : p.rot); MeshId m = p.mesh;
            if (open && p.kind == PartDef::Opens) at = x * opened(p); else if (open && p.on >= 0) { const PartDef& c = l.parts[(size_t)p.on]; at = x * opened(c) * inverse_affine(mat_trs(c.at, c.rot)) * mat_trs(p.at, p.rot); }
            if (p.kind == PartDef::Swings) at = at * mat_trs({}, quat_axis({1, 0, 0}, slide * g.lever));
            if (p.kind == PartDef::Spins && whirl != 0) at = at * mat_trs({}, quat_axis({0, 0, 1}, whirl));
            if (p.kind == PartDef::Mag) { if (l.rocket && !mag && spent) continue; if (mag) { if (p.mesh != g.mag || length2(mag->col3(0)) < 1e-6f) continue; at = *mag; } if (p.mesh == g.mag && (attach & ATT_EXTMAG) && l.magx) m = l.magx; }
            out.moving(m, at, key, flags);
        }
        if (mag && !g.mag && g.loader && length2(mag->col3(0)) > 1e-6f) for (int i = g.twin > 0 ? 0 : 1; i < 2; i++) out.moving(g.loader, *mag * mat_translate({i ? g.twin : -g.twin, 0, 0}), key, flags);
    }
    if (!g.body || !(attach & (ATT_SIGHTS | ATT_SUPPRESSOR | ATT_GRIP | ATT_LASER))) return;
    const mat4 fore = g.breaks != 0 && lid > .01f ? x * mat_translate(g.hinge) * mat_trs({}, quat_axis({1, 0, 0}, g.breaks * lid)) * mat_translate(-g.hinge) : x;      // what is fixed to barrels that drop goes down with them
    auto fit = [&](const char* mesh, const char* socket, bool ahead = false) { const MeshId m = thing(mesh); vec3 p; quat q; if (m && gfx_socket(g.body, socket, p, q)) out.moving(m, (ahead ? fore : x) * mat_trs(p, q), key, flags); };
    if (attach & ATT_HOLO) fit("att_holo", "sight"); else if (attach & ATT_SCOPE) fit("att_scope4", "sight"); else if (attach & ATT_REDDOT) fit(g.two_handed || id == WeaponId::ImpulseBuy || id == WeaponId::ThreeForTwo ? "att_reddot" : "att_reddot_low", "sight");
    if (attach & ATT_SUPPRESSOR) fit("att_suppressor", "suppressor");
    if (attach & ATT_GRIP) fit("att_grip", "under", true);
    if (attach & ATT_LASER) fit("att_laser", "laser", true);
}
void gear_load() {
    looks_here();
    for (int i = 1; i < (int)WeaponId::COUNT; i++) if (weapon_ready((WeaponId)i)) gun_of((WeaponId)i);
    for (const char* n : {"eq_frag", "eq_frag_live", "eq_smoke", "eq_smoke_live", "eq_phone", "eq_medkit", "eq_claymore", "eq_toolbox", "shield_riot", "wpn_boxcutter_world", "wpn_shotgun_shell", "wpn_lever_shell", "att_holo", "att_scope4", "att_reddot", "att_reddot_low", "att_suppressor", "att_grip", "att_laser", "drone", "drone_ally", "drone_rotor", "drone_rotor_blur"}) thing(n);
    if (machine_ready(EnemyType::Sentry)) thing("eq_sentry");
}
static MeshId thing_file(const char* name) { auto [it, fresh] = things.try_emplace(name, 0); if (fresh) it->second = file(name); return it->second; }
MeshId thing(const char* name) { if (const std::string_view o = theme().model(name); o != name) if (const MeshId m = thing_file(std::string(o).c_str())) return m; return thing_file(name); }      // the way this map has it, if there is one
void thing_is(const char* name, MeshId mesh) { things[name] = mesh; }
} // namespace bf::people
