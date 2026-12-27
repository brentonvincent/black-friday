// Black Friday - test harness. Reads a script (commands: tests/scripts/README.md) and plays it through the same key presses and frames as a real player.
#pragma once
#include "client/bot.h"
#include "client/client.h"
#include "client/controls.h"
#include "game/replication.h"
namespace bf {
struct HarnessHost {                                        // what only the program itself can do; main.cpp fills this in
    Sim* sim = nullptr; int* me = nullptr; const MapData* map = nullptr; Settings* settings = nullptr; Controls* controls = nullptr; InputFrame* input = nullptr; Bot* bot = nullptr; vec2* stick = nullptr; bool *god = nullptr, *god_all = nullptr, *freeze = nullptr;
    std::function<bool(const std::string& map, u64 seed)> load;             // map + a fresh solo game in its lobby
    std::function<void()> start;
    std::function<int(bool picture)> frame;                                 // one frame of play; picture = also draw it. Returns how many 1/60 s went by: alone always 1, as fast as the PC can. With other players the clock is real, and a slow frame may be 2 or 3
    std::function<bool(const std::string& path)> save;                      // the last drawn frame as PNG
    std::function<bool(const std::string& key, const std::string& value, std::string& why)> set;      // same as --set
    std::function<void(const vec3* pos, f32 yaw, f32 pitch, f32 fov)> camera;                         // fixed camera, all angles in degrees, fov vertical (0 = the setting); nullptr = back to the player's eyes
    std::function<bool(int pid, const Request& r)> request; std::function<std::string()> screen;      // open menu: "none", "pause"...
    std::function<bool(const std::string& screen)> menu;    // show a menu screen: "title", "main", "lobby"...
    // Rooms, exactly as with the buttons of the menu. host, join: false = not possible like this. join: how = "" (name and password), "listed" (the list has to be on, and the room in it) or "address"; it returns at once, value("here") tells when we are in
    std::function<bool(const NetRoom& r)> host; std::function<bool(const NetRoom& r, const std::string& how)> join; std::function<void()> leave; std::function<void(int slot)> kick; std::function<void(bool on)> find_rooms; std::function<bool(const std::string& what, const std::string& next, std::string& why)> update; std::function<bool()> guest;      // guest: we play in somebody else's game
    std::function<bool(const std::string& name, f64& num, std::string& word)> value;                  // for assert, print and wait: what only the program knows (room, net_state, ping ...)
    const u32* event_counts = nullptr;                      // per Ev, since load
    bool* event_watch = nullptr;                            // per Ev: write it to the log when it happens
    bool pictures = true; std::string out_dir = "shots"; int warm = 24;           // frames drawn before each picture so that temporal effects settle
};
struct HarnessResult { int checks = 0, failed = 0, pictures = 0, frames = 0; bool aborted = false; };
HarnessResult harness_run(HarnessHost& h, const std::string& text, const std::string& name);
bool harness_needs_pictures(const std::string& text);       // false: the script only tests rules and can run without the graphics card
// "wave >= 2", "phase == fight", "circuit1 == off". Unknown names set `why`.
bool harness_check(const HarnessHost& h, const std::string& expression, bool& result, std::string& why);
struct BenchResult { std::vector<std::pair<std::string, std::vector<f32>>> rows; int frames = 0; f64 seconds = 0; u64 vram = 0; u32 draws = 0, tris = 0; std::string gpu;
    void add(const GfxStats& g, f32 frame_ms, f32 sim_ms, f32 scene_ms); std::string report() const; };       // average, 95% and worst per row, plus frames per second
// How evenly the pictures came while somebody really played. The window program writes one line of it to the log after every pause and every wave, and a guest's computer tells the host's, so one log.txt says how it went on all of them.
struct Smoothness { std::vector<f32> ms; f64 seconds = 0, gpu = 0, cpu = 0, worst_at = 0; f32 worst = 0; int late = 0; u64 vram = 0, budget = 0;
    void add(f32 frame_ms, f32 own_ms, const GfxStats& g); SpeedNote take(); };                              // take: what there is to say, and starts again
// What every wave cost and brought, one line for the log of the computer that runs the rules: real evenings tell better than any test whether it gets harder the way it should.
struct Diary { struct Row { f32 hurt = 0, by[(int)EnemyType::COUNT] = {}; int kills = 0, heads = 0, shots = 0, hits = 0, downs = 0; bool out = false; } row[SIM_PLAYERS]; bool on = false; int foes = 0; f64 began = 0;      // out: his last shot has not hit anybody yet
    std::string after(const Sim& s, const std::vector<SimEvent>& events); };                              // every frame. Empty until a wave is over
} // namespace bf
