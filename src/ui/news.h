// Black Friday - what the card beside the main menu says, the first time somebody starts a newer version of the game.
// For a new version only this table changes: its lines go on top, each with the number of the version it is new in (1.3, or 1.3.1), eight words at most.
// The card shows everything that is new since the version this player has seen, the newest first, eight lines at most. A line waits by itself while this copy is still older than its number, and while its thing is not in the game yet (ready).
// keys: names from key_actions(), so everybody sees the keys he has chosen himself ("aim*2" = press it twice). A line without keys has a picture instead.
#pragma once
#include "ui/kit.h"
namespace bf {
struct NewsLine { const char *since, *keys, *picture, *text; bool (*ready)() = nullptr; }; constexpr int NEWS_MOST = 8;
inline constexpr NewsLine NEWS[] = {
    {"2.1", nullptr, "star", "Start at a wave you have reached before."},
    {"2.1", nullptr, "icon_raygun", "Save up for the laser gun."},
    {"2.1", nullptr, "icon_tuneup", "Soup up your guns at the gun counter."},
    {"2.1", "aim", nullptr, "Holo sight: see warm bodies through walls."},
    {"2.1", nullptr, "icon_shotgun", "Shotguns hit wider and much farther."},
    {"2.1", nullptr, "en_assault", "Shoot their legs. They stay down and crawl."},
    {"2.1", nullptr, "icon_sentry", "Sentry guns get reloaded in every break."},
    {"2.1", nullptr, "warning", "Late enemies no longer soak up bullets."},
    {"1.9", "smoke", nullptr, "Throw a smoke bomb and hide behind it."},
    {"1.9", "frag", nullptr, "Grenades stick to whatever they hit."},
    {"1.9", nullptr, "en_bomber", "A dead enemy beeps? He blows up. Run."},
    {"1.9", nullptr, "en_kamikaze", "Kamikaze drones dive at you. Shoot them first."},
    {"1.9", nullptr, "en_maniac", "The Maniac runs at you. Shoot him early."},
    {"1.9", nullptr, "en_drone", "Your drone hits harder, but enemies shoot back."},
    {"1.9", nullptr, "en_robodog", "Settings: have more drones, dogs and sentry guns."},
    {"1.8", nullptr, "people", "The menu now stops the game for everybody."},
    {"1.8", nullptr, "icon_revive", "Settings: choose how you get back up."},
    {"1.8", "use", nullptr, "Repair a robot dog. It works only once."},
    {"1.8", nullptr, "icon_gunheli", "Helicopters, Juggernauts and trained soldiers are tougher."},
    {"1.7", "callin_q callin_e", nullptr, "Lean round a corner while you aim."},
    {"1.6", nullptr, "controller", "Play with a controller: Settings, Controller."},
    {"1.6", nullptr, "keys", "Choose your own keys, two for every action."},
    {"1.6", nullptr, "eye", "Every display style shows all you need now."},
    {"1.6", "info", nullptr, "Show more or less on the screen."},
    {"1.6", "sprint", nullptr, "Run and slide as long as you like."},
    {"1.5", nullptr, "stairs", "The store has an upper level now."},
    {"1.5", "forward", nullptr, "Walk into a ladder to climb it."},
    {"1.5", "crouch", nullptr, "Hold to slide down a ladder."},
    {"1.5", "jump", nullptr, "Let go of a ladder."},
    {"1.5", nullptr, "walkway", "Some enemies shoot from above. Look up."},
    {"1.5", "crouch", nullptr, "Raise the riot shield you picked up."},
    {"1.4", nullptr, "icon_ammo", "Eleven more guns at the gun counter."},
    {"1.4", "use", nullptr, "Hold to take one from a fallen enemy."},
    {"1.3", nullptr, "icon_tank", "A tank in the parking lot. Destroy it.", [] { return machine_ready(EnemyType::Tank); }},
    {"1.3", "sentry", nullptr, "Place a sentry gun. It shoots by itself.", [] { return machine_ready(EnemyType::Sentry); }},
    {"1.3", nullptr, "rocket", "Bazooka and rocket launcher at the gun counter.", [] { return weapon_ready(WeaponId::FreeDelivery); }},
    {"1.3", nullptr, "icon_ammo", "Five more guns, from burst pistol to minigun.", [] { return weapon_ready(WeaponId::SpinCycle); }},
    {"1.3", nullptr, "people", "Friends get the newest version from the host."},
    {"1.2", nullptr, "icon_gunheli", "Attack helicopters. Shoot them down together."},
    {"1.2", "radio", nullptr, "Hold to talk to each other."},
    {"1.2", "aim*2", nullptr, "Knife. Also when a dog is on you."},
    {"1.2", "crouch", nullptr, "Crouch to raise a shield you picked up."},
    {"1.2", "hints", nullptr, "Hold to see all keys."},
    {"1.2", nullptr, "cart", "Every counter now works for both guns."},
};
inline constexpr const char* NEWS_VERSION = NEWS[0].since;  // the newest version there is something to say about
int news_lines(const Settings& cfg, const NewsLine* out[NEWS_MOST]);      // what this player has not seen yet; 0 = there is no card
inline bool news_waiting(const Settings& cfg) { const NewsLine* l[NEWS_MOST]; return news_lines(cfg, l) > 0; }
} // namespace bf
