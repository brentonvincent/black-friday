// Who is warm for the heat view of the holographic sight (heat_sight.h). The picture's list of things is complete when the gun is drawn, so this only marks what belongs to a living body or a running engine.
#include "client/client.h"
#include "client/heat_sight.h"
namespace bf {
void heat_mark(const Sim& s, const View& v, Scene& out) {
    static std::array<u8, MAX_ENEMIES> warm; for (int i = 0; i < MAX_ENEMIES; i++) {
        const Enemy& e = s.enemies[i]; warm[(size_t)i] = 0; if (!e.active() || e.state == EState::Dead || e.state == EState::Dying) continue;
        const bool machine = e.type == EnemyType::RoboDog || e.type == EnemyType::Drone || e.type == EnemyType::Sentry; const f32 far = dist(e.pos, v.eye), k = (machine ? .66f : 1.f) * lerpf(1.f, .62f, sat((far - 35.f) / 60.f)); warm[(size_t)i] = (u8)((e.team == 1 ? 128 : 0) + std::clamp((int)(k * 127.f), 1, 127));
    }
    for (DrawItem& d : out.draws) {
        const KeyKind kind = (KeyKind)(d.key >> 24); const u32 who = d.key >> 8 & 0xffff;
        if (kind == KeyKind::Player) { if (who < SIM_PLAYERS && (int)who != v.me && d.bones >= 0 && s.players[who].active) d.heat = 128 + 110; }
        else if (kind == KeyKind::Enemy && who < MAX_ENEMIES) { const EnemyType t = s.enemies[who].type; if (d.bones >= 0 || t == EnemyType::Drone || t == EnemyType::Sentry) d.heat = warm[who]; }      // clothes and skin are one body with bones, the gun in his hands is cold
        else if (kind == KeyKind::Enemy && who >= 0x4000 && who < 0x4100) d.heat = 92;      // helicopters and the tank: engines (world_vehicles.cpp)
    }
}
} // namespace bf
