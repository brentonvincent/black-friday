#include "game/defs.h"
namespace bf {
using W = WeaponId; using C = WeaponClass; using F = FireMode;
constexpr u16 SIGHTS = ATT_REDDOT | ATT_HOLO, ALL = SIGHTS | ATT_SCOPE | ATT_SUPPRESSOR | ATT_GRIP | ATT_EXTMAG | ATT_LASER;
//  name, mesh, icon, sound, class, mode, price, two-handed | dmg, head x, rpm, pellets, mag, reserve, burst | reload, empty, draw, ads, zoom | hip, ads, move, bloom | kick p, y, back, recover | near, far, falloff | speed, noise, pen, proj speed, splash r, splash dmg, attach | close, pierce, push, scare, spin-up, gap
const WeaponDef WEAPONS[(int)W::COUNT] = {
 {"Empty", "", "", "", C::Melee, F::Melee, 0, false, 0, 1, 60, 0, 0, 0, 1, 0, 0, .3f, .2f, 1, 0, 0, 0, 0, 0, 0, 0, 8, 1, 2, 1, 1, 0, 0, 0, 0, 0, 0},
 {"Box Cutter", "wpn_boxcutter", "icon_boxcutter", "knife", C::Melee, F::Melee, 0, false, 320, 1.5f, 110, 0, 0, 0, 1, 0, 0, .35f, .2f, 1, 0, 0, 0, 0, 0, 0, 0, 8, 1.9f, 2.6f, 1, 1.05f, 2, 0, 0, 0, 0, 0, 1.f, .8f, 1},
 {"Stocking Stuffer", "wpn_pistol", "icon_pistol", "pistol", C::Pistol, F::Semi, 250, false, 30, 2.4f, 420, 1, 15, 105, 1, 1.45f, 1.85f, .40f, .16f, 1.25f, .9f, .12f, .7f, .40f, 1.0f, .30f, .030f, 9, 12, 35, .35f, 1.0f, 32, .2f, 0, 0, 0, ATT_REDDOT | ATT_SUPPRESSOR | ATT_EXTMAG | ATT_LASER, 1.8f, .4f},
 {"Impulse Buy", "wpn_mpistol", "icon_mpistol", "mpistol", C::MachinePistol, F::Auto, 700, false, 25, 2.0f, 1100, 1, 24, 168, 1, 1.55f, 2.05f, .42f, .17f, 1.25f, 1.9f, .55f, .9f, .24f, .75f, .50f, .022f, 8, 7, 22, .2f, 1.05f, 34, .15f, 0, 0, 0, ATT_REDDOT | ATT_SUPPRESSOR | ATT_EXTMAG | ATT_LASER, 2.f, .4f},
 {"Price Check", "wpn_revolver", "icon_revolver", "revolver", C::Pistol, F::Semi, 950, false, 140, 2.5f, 150, 1, 6, 36, 1, 2.7f, 2.9f, .50f, .22f, 1.3f, 1.2f, .08f, 1.0f, 1.0f, 5.2f, 1.0f, .070f, 5.5f, 18, 55, .55f, .97f, 55, .8f, 0, 0, 0, ATT_REDDOT | ATT_LASER, 1.5f, .9f, 1},
 {"Express Lane", "wpn_smg", "icon_smg", "smg", C::Smg, F::Auto, 1300, true, 24, 1.9f, 900, 1, 30, 210, 1, 1.95f, 2.45f, .50f, .20f, 1.3f, 1.1f, .28f, .6f, .15f, .44f, .24f, .018f, 10, 11, 30, .3f, .99f, 36, .2f, 0, 0, 0, SIGHTS | ATT_SUPPRESSOR | ATT_GRIP | ATT_EXTMAG | ATT_LASER, 2.f, .5f},
 {"Assembly Required", "wpn_rifle", "icon_rifle", "rifle", C::Rifle, F::Auto, 2300, true, 34, 2.2f, 700, 1, 30, 180, 1, 2.05f, 2.65f, .60f, .24f, 1.4f, 1.8f, .10f, .9f, .12f, .52f, .21f, .020f, 10, 22, 60, .5f, .92f, 50, .5f, 0, 0, 0, ALL, 1.6f, .6f},
 {"Night Shift", "wpn_hrifle", "icon_hrifle", "hrifle", C::Rifle, F::Auto, 3400, true, 56, 2.1f, 420, 1, 20, 120, 1, 2.5f, 3.2f, .70f, .32f, 1.4f, 2.4f, .10f, 1.2f, .25f, 1.5f, .5f, .036f, 7.5f, 28, 75, .65f, .88f, 60, 1.2f, 0, 0, 0, ALL, 1.5f, 1.f, 1},
 {"Doorbuster", "wpn_shotgun", "icon_shotgun", "shotgun", C::Shotgun, F::Pump, 1500, true, 38, 1.3f, 75, 9, 8, 56, 1, .55f, .75f, .60f, .24f, 1.2f, 6.0f, 3.1f, .5f, 0, 4.0f, .8f, .070f, 6, 9, 45, .34f, .93f, 58, .1f, 0, 0, 0, SIGHTS | ATT_GRIP | ATT_EXTMAG | ATT_LASER, 1.5f, .35f, 2},
 {"Bulk Buy", "wpn_lmg", "icon_lmg", "lmg", C::Lmg, F::Auto, 3800, true, 40, 1.9f, 750, 1, 100, 300, 1, 5.6f, 6.3f, 1.0f, .42f, 1.35f, 3.6f, .30f, 1.8f, .08f, .58f, .36f, .020f, 8, 25, 65, .55f, .76f, 60, .8f, 0, 0, 0, SIGHTS | ATT_SCOPE | ATT_GRIP | ATT_LASER, 1.5f, .7f, 0, .6f},
 {"Layaway", "wpn_sniper", "icon_sniper", "sniper", C::Sniper, F::Bolt, 3000, true, 420, 2.5f, 50, 1, 5, 35, 1, 2.9f, 3.5f, .85f, .34f, 5.0f, 5.0f, 0, 2.8f, 1.5f, 6.0f, 1.0f, .080f, 5, 120, 200, .9f, .86f, 70, 4.f, 0, 0, 0, ATT_SUPPRESSOR | ATT_EXTMAG | ATT_LASER, 1.f, 1.f, 2},
 {"Rain Check", "wpn_crossbow", "icon_crossbow", "crossbow", C::Crossbow, F::Bolt, 1900, true, 380, 2.5f, 40, 1, 1, 24, 1, 1.75f, 1.75f, .70f, .28f, 2.2f, 1.2f, .02f, .9f, 0, 1.6f, .3f, .050f, 7, 60, 120, .9f, .95f, 6, 1.5f, 78, 0, 0, ATT_REDDOT | ATT_HOLO | ATT_SCOPE | ATT_LASER, 1.f, 1.f, 1},
 {"Dart Blaster", "wpn_blaster", "icon_blaster", "blaster", C::Wonder, F::Semi, 12000, true, 420, 1.0f, 175, 1, 12, 72, 1, 2.6f, 2.8f, .70f, .26f, 1.25f, 1.0f, .15f, .7f, .4f, 2.4f, .5f, .050f, 7, 60, 120, 1.0f, .95f, 44, 0, 46, 3.4f, 380, 0, 1.f, .8f, 2},
 {"Clearance", "wpn_bazooka", "icon_bazooka", "bazooka", C::Launcher, F::Semi, 5200, true, 900, 1.0f, 60, 1, 1, 8, 1, 2.9f, 2.9f, .95f, .40f, 1.35f, .8f, 0, .5f, 0, 5.0f, .8f, .090f, 5, 130, 130, 1.0f, .80f, 75, 0, 45, 6.5f, 900, 0, 1.f, 1.f, 2},
 {"Free Delivery", "wpn_launcher", "icon_launcher", "launcher", C::Launcher, F::Semi, 7500, true, 380, 1.0f, 90, 1, 4, 16, 1, 3.6f, 3.6f, .95f, .38f, 1.3f, .8f, 0, .5f, 0, 3.4f, .7f, .060f, 5, 130, 130, 1.0f, .82f, 65, 0, 55, 4.2f, 380, 0, 1.f, 1.f, 2},
 {"Two for One", "wpn_double", "icon_double", "double", C::Shotgun, F::Semi, 1200, true, 58, 1.3f, 240, 9, 2, 36, 1, 1.9f, 1.9f, .60f, .24f, 1.2f, 7.5f, 5.0f, .5f, 0, 5.0f, 1.0f, .085f, 5.5f, 8, 36, .30f, .95f, 62, .1f, 0, 0, 0, ATT_LASER, 1.4f, .35f, 2},
 {"Three for Two", "wpn_burst", "icon_burst", "burst", C::MachinePistol, F::Semi, 850, false, 30, 2.2f, 1050, 1, 18, 144, 3, 1.5f, 1.95f, .40f, .16f, 1.25f, 1.2f, .20f, .8f, .25f, .7f, .3f, .026f, 9, 12, 34, .35f, 1.02f, 34, .2f, 0, 0, 0, ATT_REDDOT | ATT_SUPPRESSOR | ATT_EXTMAG | ATT_LASER, 1.7f, .45f, 0, 0, 0, .22f},
 {"Special Order", "wpn_marksman", "icon_marksman", "marksman", C::Rifle, F::Semi, 3200, true, 105, 2.4f, 240, 1, 12, 84, 1, 2.3f, 2.9f, .72f, .30f, 2.6f, 3.2f, .03f, 1.5f, .5f, 2.2f, .5f, .045f, 7, 45, 110, .75f, .90f, 62, 1.4f, 0, 0, 0, ALL, 1.2f, .95f, 1},
 {"Stampede", "wpn_autoshotgun", "icon_autoshotgun", "autoshotgun", C::Shotgun, F::Auto, 4600, true, 32, 1.3f, 240, 8, 16, 80, 1, 3.4f, 4.0f, .80f, .30f, 1.2f, 6.0f, 3.6f, .8f, .20f, 2.6f, .9f, .050f, 6.5f, 8, 40, .38f, .84f, 58, .1f, 0, 0, 0, SIGHTS | ATT_GRIP | ATT_LASER, 1.5f, .35f, 1},
 {"Spin Cycle", "wpn_minigun", "icon_minigun", "minigun", C::Lmg, F::Auto, 9000, true, 30, 1.6f, 2400, 1, 300, 600, 1, 7.0f, 7.6f, 1.2f, .50f, 1.1f, 2.6f, 1.5f, 1.2f, .01f, .22f, .18f, .012f, 8, 20, 60, .5f, .60f, 70, .6f, 0, 0, 0, 0, 1.5f, .55f, 0, 1.f, .7f},
 {"Restocking Fee", "wpn_heavypistol", "icon_heavypistol", "heavypistol", C::Pistol, F::Semi, 1100, false, 82, 2.4f, 210, 1, 7, 49, 1, 1.7f, 2.1f, .46f, .19f, 1.25f, 1.1f, .10f, .9f, .80f, 3.4f, .8f, .055f, 6.5f, 14, 40, .45f, .98f, 46, .6f, 0, 0, 0, ATT_REDDOT | ATT_EXTMAG | ATT_LASER, 1.6f, .8f, 1},
 {"Carry Out", "wpn_carbine", "icon_carbine", "carbine", C::Rifle, F::Auto, 2000, true, 29, 2.0f, 860, 1, 30, 210, 1, 1.9f, 2.4f, .48f, .18f, 1.35f, 1.5f, .16f, .5f, .12f, .50f, .26f, .019f, 10, 15, 42, .4f, .97f, 46, .4f, 0, 0, 0, ALL, 1.8f, .55f},
 {"Overstock", "wpn_lightmg", "icon_lightmg", "lightmg", C::Lmg, F::Auto, 3300, true, 34, 2.0f, 820, 1, 60, 240, 1, 3.4f, 4.1f, .75f, .32f, 1.35f, 2.6f, .20f, 1.2f, .17f, .64f, .42f, .021f, 7.5f, 20, 55, .5f, .88f, 56, .6f, 0, 0, 0, SIGHTS | ATT_SCOPE | ATT_GRIP | ATT_LASER, 1.6f, .6f, 0, .4f},
 {"Old Stock", "wpn_lever", "icon_lever", "lever", C::Rifle, F::Pump, 1700, true, 150, 2.6f, 110, 1, 8, 56, 1, .46f, .70f, .60f, .24f, 1.4f, 2.2f, .05f, 1.0f, 0, 3.6f, .7f, .060f, 6, 35, 90, .7f, .94f, 60, .9f, 0, 0, 0, SIGHTS | ATT_SCOPE | ATT_LASER, 1.4f, .8f, 1},
 {"Final Sale", "wpn_heavysniper", "icon_heavysniper", "heavysniper", C::Sniper, F::Bolt, 8500, true, 900, 2.0f, 30, 1, 4, 20, 1, 4.2f, 4.9f, 1.15f, .50f, 6.0f, 7.0f, 0, 4.0f, 1.5f, 8.5f, 1.4f, .110f, 4, 150, 250, .9f, .66f, 85, 6.f, 0, 0, 0, ATT_LASER, 1.f, 1.f, 2, 0, 0, 0, 1.5f},
 {"Self Checkout", "wpn_quietpistol", "icon_quietpistol", "quietpistol", C::Pistol, F::Semi, 900, false, 40, 3.0f, 300, 1, 14, 98, 1, 1.5f, 1.9f, .40f, .16f, 1.25f, 1.0f, .08f, .7f, .35f, .9f, .25f, .026f, 9, 12, 35, .35f, 1.0f, 6, .1f, 0, 0, 0, ATT_REDDOT | ATT_EXTMAG | ATT_LASER, 1.7f, .2f},
 {"Family Size", "wpn_drumsmg", "icon_drumsmg", "drumsmg", C::Smg, F::Auto, 1900, true, 31, 2.0f, 900, 1, 60, 240, 1, 3.6f, 4.2f, .60f, .23f, 1.25f, 1.6f, .45f, .8f, .16f, .50f, .34f, .019f, 9, 9, 26, .25f, .95f, 42, .2f, 0, 0, 0, SIGHTS | ATT_GRIP | ATT_LASER, 1.9f, .4f},
 {"Triple Points", "wpn_burstrifle", "icon_burstrifle", "burstrifle", C::Rifle, F::Semi, 3100, true, 46, 2.3f, 900, 1, 30, 180, 3, 2.1f, 2.7f, .62f, .25f, 1.5f, 2.0f, .06f, 1.0f, .10f, .48f, .16f, .020f, 9.5f, 28, 75, .6f, .92f, 54, .7f, 0, 0, 0, ALL, 1.4f, .65f, 0, 0, 0, .18f},
 {"Seasonal Item", "wpn_hunting", "icon_hunting", "hunting", C::Rifle, F::Bolt, 1900, true, 260, 2.5f, 55, 1, 5, 40, 1, 2.8f, 3.3f, .70f, .28f, 1.5f, 4.0f, .02f, 1.8f, 1.0f, 4.8f, .8f, .075f, 5.5f, 60, 140, .8f, .92f, 64, 1.9f, 0, 0, 0, SIGHTS | ATT_SCOPE | ATT_LASER, 1.1f, .9f, 1},
 {"Next Day", "wpn_semisniper", "icon_semisniper", "semisniper", C::Sniper, F::Semi, 5200, true, 210, 2.4f, 130, 1, 10, 50, 1, 3.1f, 3.8f, .90f, .36f, 4.0f, 5.5f, 0, 3.0f, 1.1f, 4.2f, .9f, .065f, 5.5f, 100, 180, .85f, .82f, 82, 3.f, 0, 0, 0, ATT_EXTMAG | ATT_LASER, 1.f, .95f, 1},
 {"Wholesale", "wpn_heavymg", "icon_heavymg", "heavymg", C::Lmg, F::Auto, 6500, true, 68, 2.0f, 480, 1, 120, 240, 1, 7.0f, 7.8f, 1.3f, .52f, 1.3f, 4.2f, .35f, 2.0f, .10f, .95f, .55f, .030f, 7, 30, 80, .65f, .64f, 72, 1.5f, 0, 0, 0, SIGHTS | ATT_SCOPE | ATT_LASER, 1.3f, 1.f, 1, .8f, 0, 0, 1.5f},
 // What one saves up for. A beam: it weakens neither with the distance nor in a body, in armor or in a shelf, so everybody in line gets all of it. Six a second for as long as he holds the button
 {"Everything Must Go", "wpn_raygun", "icon_raygun", "raygun", C::Wonder, F::Auto, 30000, true, 420, 1.5f, 380, 1, 40, 200, 1, 2.3f, 2.5f, .70f, .22f, 1.35f, .5f, 0, .3f, 0, .22f, .10f, .012f, 10, 130, 130, 1.f, .96f, 48, 60.f, 0, 0, 0, 0, 1.f, 1.f, 1},
};
f32 gun_scope(W id) { return id == W::SpecialOrder ? 4.f : id == W::NextDay ? 6.f : id == W::Layaway ? 8.f : id == W::FinalSale ? 10.f : 0.f; }
// One line per thing that needs models, sounds or hands of its own. Set it to true when all of them are in the game, not earlier.
bool weapon_ready(W id) {
    return id > W::None && id < W::COUNT;      // a gun that is not finished gets its line here: if (id == W::NewGun) return false;
}
bool machine_ready(EnemyType) { return true; }
const AttachDef ATTACHMENTS[7] = {
 {ATT_REDDOT, "Red Dot", "att_reddot", "A clear dot. For quick aiming.", 400}, {ATT_HOLO, "Holo Sight", "att_holo", "Aim and see warm bodies through walls. Recharges.", 1200},
 {ATT_SCOPE, "4x Scope", "att_scope4", "Magnified view for long aisles.", 750}, {ATT_SUPPRESSOR, "Suppressor", "att_suppressor", "Quieter shots. Fewer enemies come running.", 650},
 {ATT_GRIP, "Foregrip", "att_grip", "Steadier gun with less kick.", 450}, {ATT_EXTMAG, "Extended Mag", "", "Half again as many rounds before reloading.", 700}, {ATT_LASER, "Laser", "att_laser", "Tighter shots from the hip.", 350}};
// name, blurb, threat | hp, armor, walk, run, radius, height | sight, hearing, reaction | gun, dmg, accuracy, burst, pause | body $, head $, stagger
const EnemyDef ENEMIES[(int)EnemyType::COUNT] = {
 {"Looter", "Grabbed a pistol on the way in. Brave in groups.", 1, 62, 0, 1.6f, 4.3f, .34f, 1.8f, 28, 1.0f, .85f, W::StockingStuffer, 12, .46f, 2, 1.0f, 60, 100, 1.0f},
 {"Assault", "Rifle bursts, uses cover and flanks.", 2, 98, 10, 1.7f, 4.6f, .34f, 1.82f, 38, 1.0f, .60f, W::AssemblyRequired, 20, .55f, 4, .95f, 80, 130, .8f},
 {"Specialist", "Gas mask and a scanner. It finds you, then they all come.", 2, 165, 30, 1.8f, 4.9f, .34f, 1.82f, 34, 1.1f, .55f, W::ExpressLane, 18, .56f, 6, .8f, 90, 140, .8f},
 {"Marksman", "Hides in the garden netting. Watch for the glint.", 2, 100, 0, 1.4f, 3.8f, .34f, 1.8f, 85, .9f, 1.10f, W::Layaway, 80, .82f, 1, 2.5f, 120, 200, 1.0f},
 {"Riot", "Ballistic shield. Get behind them or aim for the feet.", 3, 230, 50, 1.5f, 2.9f, .40f, 1.85f, 26, 1.0f, .60f, W::StockingStuffer, 21, .55f, 3, 1.0f, 130, 200, .35f},
 {"Heavy", "Armored machine gunner. Slow, loud, dangerous.", 3, 620, 200, 1.3f, 2.4f, .44f, 1.92f, 40, 1.0f, .80f, W::BulkBuy, 21, .50f, 14, 1.4f, 220, 320, .15f},
 {"Handler", "His dogs always know where you are. Drop him first.", 2, 170, 40, 1.7f, 4.6f, .34f, 1.82f, 34, 1.3f, .60f, W::ExpressLane, 18, .53f, 4, .95f, 110, 170, .8f},
 {"Attack Dog", "Fast. Leaps and drags you down.", 1, 45, 0, 2.2f, 8.2f, .30f, .85f, 32, 1.8f, .30f, W::None, 26, 0, 1, 1.1f, 60, 90, 1.0f},
 {"Robot Dog", "Armored turret on legs. Knock it out and you can reboot it.", 3, 320, 100, 1.8f, 5.4f, .38f, .95f, 36, 1.2f, .45f, W::ExpressLane, 15, .56f, 8, 1.0f, 200, 250, .25f},
 {"Drone", "Hovers over the shelves. One hit is enough.", 1, 45, 0, 4.0f, 7.0f, .28f, .30f, 40, .8f, .70f, W::ImpulseBuy, 9, .38f, 5, 1.5f, 70, 70, 1.0f},
 {"Paratrooper", "Drops through the skylights on a rope.", 2, 150, 25, 1.7f, 4.8f, .34f, 1.82f, 38, 1.0f, .50f, W::NightShift, 18, .54f, 3, 1.0f, 110, 170, .8f},
 {"Juggernaut", "Everything must go. Including you.", 3, 9000, 2250, 1.2f, 2.0f, .52f, 2.05f, 45, 1.2f, .70f, W::BulkBuy, 20, .50f, 40, 1.9f, 1500, 2000, .02f},
 {"Attack Helicopter", "Two miniguns. Get behind something, then shoot it down.", 3, 5200, 0, 6, 13, 1.6f, 3.4f, 95, 1, .75f, W::SpinCycle, 4.5f, .8f, 110, 2.0f, 900, 900, 0},
 {"Tank", "Shells the store from the parking lot. Go out and end it.", 3, 4000, 0, 2.2f, 4.0f, 1.9f, 2.7f, 130, 1, 1.0f, W::BulkBuy, 9, .5f, 20, 2.0f, 2500, 2500, 0},
 {"Sentry Gun", "Guards one spot. Loaded and repaired in every break.", 0, 1400, 0, 0, 0, .35f, .95f, 28, 0, .20f, W::BulkBuy, 20, .8f, 5, .35f, 0, 0, 0}};
const char* enemy_name(EnemyType t, int n) {
    static const char* MANY[(int)EnemyType::COUNT] = {"Looters", "Assault", "Specialists", "Marksmen", "Riot", "Heavies", "Handlers", "Attack Dogs", "Robot Dogs", "Drones", "Paratroopers", "Juggernauts", "Attack Helicopters", "Tanks", "Sentry Guns"};
    return n == 1 ? edef(t).name : MANY[(int)t];
}
// Everybody carries the gun of his type, but some brought another one: every third looter a shotgun from the first wave on, so that there is one to pick up early. From wave 6 on more and more kinds of guns turn up, always at the same places of a wave.
// The damage is that of his type, whatever he holds: the pace of the shots, the reach and the magazine come from the gun, and a gun slower than his usual one hits harder for it (heft() in ai_guns.cpp).
WeaponId enemy_gun(EnemyType t, int wave, int nth) {
    struct Other { EnemyType who; int from, every, which; W gun; }; using T = EnemyType;
    static const Other OTHERS[] = {                                         // the first line that fits counts
        {T::Looter, 1, 3, 2, W::Doorbuster}, {T::Looter, 8, 6, 3, W::RestockingFee}, {T::Looter, 11, 6, 1, W::OldStock},
        {T::Assault, 11, 5, 4, W::Doorbuster}, {T::Assault, 6, 4, 1, W::CarryOut}, {T::Assault, 13, 4, 3, W::TriplePoints},
        {T::Specialist, 6, 3, 2, W::Doorbuster}, {T::Specialist, 9, 3, 1, W::FamilySize}, {T::Marksman, 14, 2, 1, W::NextDay},
        {T::Heavy, 14, 3, 1, W::Wholesale}, {T::Heavy, 14, 3, 2, W::Overstock}, {T::Heavy, 9, 3, 1, W::Overstock}, {T::Paratrooper, 10, 3, 1, W::CarryOut}};
    for (const Other& o : OTHERS) if (t == o.who && wave >= o.from && nth % o.every == o.which && weapon_ready(o.gun)) return o.gun;
    return edef(t).gun;
}
const CallinDef CALLINS[(int)CallinId::COUNT] = {
 {"", "", "", 0, 0, false}, {"Aisle Scan", "Shows every enemy on the map for 30 seconds.", "icon_scan", 750, 30, false}, {"Mortar Drop", "Three shells land where you mark.", "icon_mortar", 1500, 4, true},
 {"Airstrike", "A line of bombs across the store.", "icon_airstrike", 3200, 6, true}, {"Gunship", "A helicopter guards the lot and the skylights for 25 seconds.", "icon_gunship", 6500, 25, false},
 {"Robot Dog", "Follows you and fights. Give it one of your guns.", "icon_robodog", 2200, 0, false}, {"Patrol Drone", "Circles you, shoots, and marks enemies on your map.", "icon_drone", 1800, 0, false}};

// radius, damage at the center, share for the thrower | order: Frag, Claymore, Mortar, Airstrike, Dart, Drone, Rocket, SmallRocket, TankShell, Sentry, Wreck, Bomber, Dive (the third number of these two is the share for players and what fights for them, whoever shot him)
const BlastDef BLASTS[BOOMS] = {{6.f, 260, .45f}, {CLAY_REACH_M, 340, .35f}, {6.5f, 620, .30f}, {7.5f, 900, .30f}, {3.4f, 380, .15f}, {2.5f, 60, 0}, {6.5f, 900, .08f}, {4.2f, 380, .12f}, {6.f, 130, 0}, {5.f, 300, 0}, {8.f, 260, 0}, {6.5f, 420, .30f}, {4.f, 300, .25f}};

// ---- plain words for guns ----
struct GunWords { const char *kind, *fires, *good, *bad; GunGroup group; }; using G = GunGroup;
static const GunWords WORDS[(int)W::COUNT] = {{"", "", "", "", G::Pistols}, {"Knife", "", "Anything right in front of you", "Everything else", G::Pistols},
 {"Pistol", "One shot per click", "Quick and exact", "Weak far away, weak on armor", G::Pistols}, {"Machine pistol", "Automatic", "Brutal at arm's length", "Nothing past twenty meters", G::Submachine}, {"Revolver", "One shot per click", "One heavy hit, armor or not", "Slow, and it kicks", G::Pistols},
 {"Submachine gun", "Automatic", "Close fights, on the move", "Weak past thirty meters", G::Submachine}, {"Assault rifle", "Automatic", "Good at every distance", "Best at none", G::Rifles}, {"Heavy rifle", "Automatic", "Goes straight through armor", "Slow to aim, 20 rounds", G::Rifles},
 {"Shotgun", "Pump action", "Everybody in the circle", "Weaker past twenty meters", G::Shotguns}, {"Machine gun", "Automatic, 100 rounds", "Holding a whole aisle", "Slow feet, very long reload", G::MachineGuns}, {"Sniper rifle", "Bolt action", "Full power at any distance", "One shot at a time", G::Snipers},
 {"Crossbow", "One bolt at a time", "Silent. You get bolts back", "One shot, then reload", G::Snipers}, {"Dart gun", "One dart per click", "Sticks, then blows up", "Too close hurts you", G::Explosive}, {"Bazooka", "One big rocket", "Groups, helicopters, tanks", "Slow, hurts you up close", G::Explosive}, {"Rocket launcher", "Four rockets", "Small groups, one after another", "Heavy, long reload", G::Explosive},
 {"Double-barrel shotgun", "One barrel per click", "The hardest hit up close", "Two shells, then reload", G::Shotguns}, {"Burst pistol", "Three rounds per click", "Three quick hits, one hand", "A pause after each burst", G::Pistols}, {"Marksman rifle", "One shot per click", "Long aisles, shot after shot", "Slow for a crowd", G::Snipers},
 {"Automatic shotgun", "Automatic, 16 shells", "Clearing a whole doorway", "Empty fast, weaker far away", G::Shotguns}, {"Minigun", "Automatic, 300 rounds", "Stopping everybody at once", "You can hardly walk", G::MachineGuns},
 {"Heavy pistol", "One shot per click", "Hits like a rifle", "Seven rounds, hard kick", G::Pistols}, {"Compact rifle", "Automatic", "Up fast, steady on the move", "Weak past forty meters", G::Rifles}, {"Light machine gun", "Automatic, 60 rounds", "Many rounds, and you can run", "Wild when you hold it down", G::MachineGuns},
 {"Lever-action rifle", "One shot, then the lever", "One shot, one man. Cheap", "Loads round by round", G::Rifles}, {"Heavy sniper rifle", "Bolt action, 4 rounds", "Shields, shelves, helicopters", "Very heavy, very slow", G::Snipers}, {"Quiet pistol", "One shot per click", "Silent. Go for the head", "Armor stops it", G::Pistols},
 {"Drum submachine gun", "Automatic, 60 rounds", "Sixty rounds up close", "Long reload, short reach", G::Submachine}, {"Burst rifle", "Three rounds per click", "Three rounds in one spot", "A miss wastes three", G::Rifles}, {"Hunting rifle", "Bolt action", "Nearly a sniper rifle, cheap", "One shot at a time", G::Rifles},
 {"Semi-auto sniper rifle", "One shot per click", "The second shot comes at once", "Loud, less per shot", G::Snipers}, {"Heavy machine gun", "Automatic, 120 rounds", "Through armor and shelves", "You walk. Long reload", G::MachineGuns},
 {"Laser gun", "A beam while you hold it", "Everybody in line, armor or not", "The price. Ammo is $2,500", G::Special}};
const char* weapon_kind(W id) { return WORDS[id < W::COUNT ? (int)id : 0].kind; } const char* weapon_fires(W id) { return WORDS[id < W::COUNT ? (int)id : 0].fires; } const char* weapon_good_for(W id) { return WORDS[id < W::COUNT ? (int)id : 0].good; } const char* weapon_bad_at(W id) { return WORDS[id < W::COUNT ? (int)id : 0].bad; }
GunGroup weapon_group(W id) { return WORDS[id < W::COUNT ? (int)id : 0].group; }
const char* gun_group_name(GunGroup g) { static const char* N[(int)G::COUNT] = {"Pistols", "Submachine guns", "Rifles", "Machine guns", "Shotguns", "Sniper and crossbow", "Explosive", "One of a kind"}; return g < G::COUNT ? N[(int)g] : ""; }

int weapon_mag_size(const WeaponSlot& w) { int m = wdef(w.id).mag; return (w.attach & ATT_EXTMAG) ? m + std::max(1, m / 2) : m; }
int weapon_reserve_max(const WeaponSlot& w) { return (int)std::lround(wdef(w.id).reserve * (1.f + .15f * w.tier)); }
// Close is strong, far is weak: the full `close` factor within three meters, exactly `damage` at range_near, `falloff` from range_far on.
static f32 at_distance(const WeaponDef& x, f32 d) { return d < x.range_near ? lerpf(x.close, 1.f, sat((d - 3.f) / std::max(.01f, x.range_near - 3.f))) : lerpf(1.f, x.falloff, sat((d - x.range_near) / std::max(.01f, x.range_far - x.range_near))); }
static f32 tier_factor(u8 t) { static const f32 T[4] = {1.f, 1.5f, 2.25f, 3.25f}; return T[std::min<int>(t, 3)]; }
f32 weapon_damage(const WeaponSlot& w, f32 d) { const auto& x = wdef(w.id); return x.damage * at_distance(x, d) * tier_factor(w.tier); }
GunRatings weapon_ratings(const WeaponSlot& w) {
    const WeaponDef& x = wdef(w.id); if (w.id == W::None || x.mag <= 0) return {}; const f32 one = std::max(x.damage * (f32)(x.pellets * x.burst), x.splash_damage) * tier_factor(w.tier), rpm = x.mag == 1 ? 60.f / std::max(.1f, x.reload_s) : x.burst > 1 ? 60.f * (f32)x.burst / ((f32)(x.burst - 1) * 60.f / x.rpm + x.gap_s) : x.rpm;
    const f32 half = x.falloff >= .5f ? x.range_far : x.range_near + (x.range_far - x.range_near) * .5f / (1.f - x.falloff), kick = x.kick_pitch * ((w.attach & ATT_GRIP) ? .7f : 1.f);      // half: how far it goes before half its power is gone
    GunRatings r; r.damage = clampf(std::log(std::max(1.f, one / 12.f)) / std::log(60.f), .06f, 1); r.rate = clampf(std::sqrt(rpm / 1250.f), .06f, 1); r.range = clampf(std::sqrt(half / 170.f), .06f, 1); r.armor = clampf(x.pierce, .06f, 1); r.handling = clampf(1.25f - (1.f - x.move_speed) * 1.6f - x.ads_s * 1.3f - kick * .03f, .06f, 1); return r;
}
f32 weapon_noise(const WeaponSlot& w) { f32 n = wdef(w.id).noise_m; return (w.attach & ATT_SUPPRESSOR) ? n * .28f : n; }
int tuneup_price(u8 t) { static const int P[4] = {1500, 3500, 7500, 0}; return P[std::min<int>(t, 3)]; }
int weapon_sell_value(const WeaponSlot& w) { if (w.id == W::None || w.id == W::BoxCutter) return 0; int v = (w.attach & ATT_FOUND) ? wdef(w.id).price / 10 : wdef(w.id).price; for (auto& a : ATTACHMENTS) if (w.attach & a.bit) v += a.price; for (u8 t = 0; t < w.tier; t++) v += tuneup_price(t); if (w.id == W::DartBlaster) v = 4000; return (v / 2 / 10) * 10; }

std::vector<ShopItem> shop_items(ShopKind k, const WeaponSlot& held, int wave, bool flash_sale) { const WeaponSlot guns[2] = {held, {}}; return shop_items(k, guns, 0, wave, flash_sale); }
std::vector<ShopItem> shop_items(ShopKind k, const WeaponSlot (&guns)[2], int slot, int wave, bool flash_sale) {
    const WeaponSlot& held = guns[slot == 1 ? 1 : 0]; std::vector<ShopItem> r;
    auto tune = [&] { static const char* N[3] = {"Tune-Up I", "Tune-Up II", "Tune-Up III"}; if (held.id != W::None && held.id != W::BoxCutter && held.tier < 3) r.push_back({ItemKind::TuneUp, held.tier, flash_sale ? tuneup_price(held.tier) * 3 / 4 : tuneup_price(held.tier), N[held.tier], "More damage and more spare rounds for this gun.", "icon_tuneup"}); };      // the bench in the auto shop and the gun counter do the same for the same money
    f32 inflation = (1.f + .02f * std::min(20, std::max(0, wave - 1))) * (flash_sale ? 1.f - FLASH_SALE_CUT : 1.f); auto P = [&](int p) { return (int)(p * inflation / 10.f + .5f) * 10; };
    auto ammo = [&] {                                       // one button for everything he carries: he pays for the rounds that are missing, not for the ones he still has
        f32 sum = 0; bool any = false; for (const WeaponSlot& w : guns) if (w.id != W::None && wdef(w.id).mag > 0) {
            const f32 all = (f32)(weapon_mag_size(w) + weapon_reserve_max(w)), gone = (f32)(std::max(0, weapon_mag_size(w) - (int)w.mag) + std::max(0, weapon_reserve_max(w) - (int)w.reserve)); any = true;
            sum += (f32)(w.id == W::DartBlaster || w.id == W::RayGun ? 2500 : P(std::clamp(wdef(w.id).price / 5, 150, 1000))) * gone / all;
        }
        if (any) r.push_back({ItemKind::AmmoAll, 0, (int)std::ceil(sum / 10.f - 1e-3f) * 10, "Fill Up All Ammo", "Every gun you carry, magazine and spare rounds.", "icon_ammo"});
    };
    if (k == ShopKind::Gun) {
        for (int g = 0; g < (int)GunGroup::COUNT; g++) {              // every kind on a shelf of its own, the cheapest first
            std::vector<int> shelf; for (int i = (int)W::StockingStuffer; i < (int)W::COUNT; i++) if ((int)weapon_group((W)i) == g && (W)i != W::DartBlaster && weapon_ready((W)i)) shelf.push_back(i);
            std::stable_sort(shelf.begin(), shelf.end(), [](int a, int b) { return WEAPONS[a].price < WEAPONS[b].price; }); for (int i : shelf) r.push_back({ItemKind::Weapon, (u16)i, P(WEAPONS[i].price), WEAPONS[i].name, weapon_good_for((W)i), WEAPONS[i].icon});      // sorted by kind; the Dart Blaster only comes out of the claw
        }
        ammo();
        for (auto& a : ATTACHMENTS) if ((wdef(held.id).allowed_attach & a.bit) && !(held.attach & a.bit)) r.push_back({ItemKind::Attachment, (u16)a.bit, P(a.price), a.name, a.desc, "icon_attach"});
        tune();
        r.push_back({ItemKind::Frag, 1, P(200), "Sticky Grenade", "Sticks to whatever it hits, enemies too. Hold to cook it.", "icon_frag"}); r.push_back({ItemKind::Smoke, 1, P(150), "Smoke Bomb", "They can't see you through it. It lasts 16 seconds.", "icon_smoke"}); r.push_back({ItemKind::Claymore, 1, P(350), "Claymore", "Blows forward, where its red lines point.", "icon_claymore"});
        if (machine_ready(EnemyType::Sentry)) r.push_back({ItemKind::Sentry, 1, P(2500), "Sentry Gun", "Guards the spot where you put it. Loaded and repaired in every break.", "icon_sentry"});
    } else if (k == ShopKind::Tech) { for (int i = 1; i < (int)CallinId::COUNT; i++) r.push_back({ItemKind::Callin, (u16)i, P(CALLINS[i].price), CALLINS[i].name, CALLINS[i].desc, CALLINS[i].icon}); }
    else if (k == ShopKind::Service) {
        ammo(); r.push_back({ItemKind::Plate, 1, P(300), "Armor Plate", "Absorbs 50 damage. Carry two.", "icon_plate"}); r.push_back({ItemKind::Medkit, 1, P(450), "Medkit", "Heals you to full.", "icon_medkit"});
    }
    else if (k == ShopKind::Armor) { r.push_back({ItemKind::Plate, 1, P(300), "Armor Plate", "Absorbs 50 damage. Carry two.", "icon_plate"}); r.push_back({ItemKind::Medkit, 1, P(450), "Medkit", "Heals you to full.", "icon_medkit"}); r.push_back({ItemKind::SelfRevive, 1, P(2000), "Second Wind", "Get yourself up once.", "icon_revive"}); }
    else if (k == ShopKind::TuneUp) tune();
    else if (k == ShopKind::Atm) { if (int v = weapon_sell_value(held)) r.push_back({ItemKind::SellWeapon, 0, -v, "Sell Weapon", (held.attach & ATT_FOUND) ? "Found and won guns only bring scrap money." : "Trade this gun for cash.", "icon_cash"}); r.push_back({ItemKind::SendCash, 500, 500, "Send $500", "Give cash to a teammate.", "icon_cash"}); }
    else if (k == ShopKind::Claw) r.push_back({ItemKind::ClawPull, 0, 950, "Prize Claw", "Win a random weapon. Rarely, something special.", "icon_claw"});
    return r;
}
// The first shift is a warm-up. In wave 1 every bullet that touches somebody is enough, in wave 2 every bullet in the body; then a little more each time, until wave 10 has the numbers of the table. After that a little for the ordinary ones and more for the big ones, and then no more: guns stop getting stronger at Tune-Up III, so whoever plays to wave 40 must not meet people made of steel.
f32 enemy_hp_scale(int w, int p) {
    static const f32 FIRST[WAVES_PER_SHIFT] = {.11f, .35f, .45f, .55f, .65f, .75f, .85f, .90f, .95f, 1.f}; if (w <= WAVES_PER_SHIFT) return FIRST[std::max(1, w) - 1];
    return (1.f + .03f * (f32)std::min(w - WAVES_PER_SHIFT, 10)) * (1.f + .08f * (f32)(p - 1));
}
f32 enemy_hp_scale(EnemyType t, int w, int p) {
    using E = EnemyType; if (w <= WAVES_PER_SHIFT || !(t == E::Riot || t == E::Heavy || t == E::RoboDog || t == E::Juggernaut || t == E::AttackHeli)) return enemy_hp_scale(w, p);
    const f32 n = (f32)(w - WAVES_PER_SHIFT); return (1.f + .05f * std::min(n, 10.f) + .03f * clampf(n - 10.f, 0.f, 10.f)) * (1.f + .08f * (f32)(p - 1));
}
int start_money(int w) { const f32 n = (f32)std::max(0, w - 1); return START_MONEY + (int)std::lround((900.f * n + 25.f * n * n) / 100.f) * 100; }
f32 enemy_aim(int w) { return w <= 4 ? .58f + .02f * (f32)std::max(1, w) : w <= 10 ? .47f + .05f * (f32)w : w <= 20 ? 1.f : std::min(1.3f, 1.f + .015f * (f32)(w - 20)); }
f32 down_time(int w) { return clampf(27.f + 3.f * (f32)w, 30.f, 60.f); }
WeaponSlot stand_gun(int w) { return {W::StockingStuffer, (u8)(w < 8 ? 0 : 1), 0, 15, 60}; }
f32 enemy_skill(int w) { return w <= 1 ? .55f : clampf(.60f + .10f * (f32)(w - 1), .7f, 1.f); }      // how quickly they react: wave 1 slowly, from wave 5 on like trained men
int wave_alive_cap(const WaveDef& d, int players) { const int most = players >= 3 ? ALIVE_CAP_CROWD : ALIVE_CAP; return d.alive_cap <= 0 ? most : std::min(most, (int)std::lround(d.alive_cap * (players <= 1 ? 1.f : 1.65f + .45f * (f32)(players - 2)))); }

// While the breakers are dead somebody has to keep coming: the same enemies, spread out so that the last ones arrive when the panels turn green. Otherwise a good team would win long before and never get to switch the light on.
static WaveDef fill_the_dark(WaveDef d) {
    if (d.no_power_s <= 0 || d.spawns.empty()) return d;
    const f32 until = BLACKOUT_AT_S + d.no_power_s + 4.f; f32 first = 1e9f, last = 0; for (const WaveSpawn& q : d.spawns) { first = std::min(first, q.start_s); last = std::max(last, q.start_s + q.gap_s * (f32)(q.count - 1)); }
    if (last >= until || last <= first) return d;
    const f32 k = (until - first) / (last - first); for (WaveSpawn& q : d.spawns) { q.start_s = first + (q.start_s - first) * k; q.gap_s *= k; } return d;
}
// From wave 6 on some of every class wear a bomb, the looters never do. The soldiers who do stand in the table of the waves; of the others it is every second to fourth, always the same ones.
static int bomb_every(EnemyType t) { using E = EnemyType; switch (t) { case E::Juggernaut: case E::Handler: return 2; case E::Marksman: case E::Heavy: case E::RoboDog: return 3; case E::Specialist: case E::Riot: case E::Dog: case E::Paratrooper: return 4; default: return 0; } }
static void hand_out_bombs(WaveDef& d, int wave) {
    if (wave < 6) return;
    int seen[(int)EnemyType::COUNT]; for (int& n : seen) n = 1;                            // so that a lone Juggernaut has one
    for (WaveSpawn& q : d.spawns) if (const int every = bomb_every(q.type)) { int& n = seen[(int)q.type]; q.bombs = (n + q.count) / every - n / every; n += q.count; }
}
std::vector<WaveLine> wave_lines(const WaveDef& d) {
    std::vector<WaveLine> v; int bombs = 0;
    for (const WaveSpawn& q : d.spawns) {
        const auto what = !q.bombs ? WaveLine::All : q.type == EnemyType::Drone ? WaveLine::Divers : q.type == EnemyType::Looter ? WaveLine::Rushers : WaveLine::All; if (what == WaveLine::All) bombs += q.bombs; WaveLine* l = nullptr; for (WaveLine& k : v) if (k.t == q.type && k.what == what) l = &k;
        if (!l) { v.push_back({q.type, 0, what}); l = &v.back(); } l->n += q.count;
    }
    if (bombs) v.push_back({EnemyType::Assault, bombs, WaveLine::Bombs}); return v;
}
const char* line_name(const WaveLine& l) { return l.what == WaveLine::Divers ? l.n == 1 ? "Kamikaze Drone" : "Kamikaze Drones" : l.what == WaveLine::Rushers ? l.n == 1 ? "Maniac" : "Maniacs" : l.what == WaveLine::Bombs ? l.n == 1 ? "Bomb" : "Bombs" : enemy_name(l.t, l.n); }
WaveDef wave_def(int wave, int players) {
    using E = EnemyType; wave = std::max(1, wave); players = std::max(1, players); const int k = (wave - 1) % WAVES_PER_SHIFT + 1; const f32 crowd = players == 1 ? 1.f : 1.75f + .55f * (f32)(players - 2);      // two of them watch each other's back and shoot twice as much
    WaveDef d{}; d.skill = enemy_skill(wave); d.rain = clampf(.35f + .065f * k, 0, 1); d.clear_bonus = 400 + 60 * std::min(wave, 40) + (k == 10 ? 1000 : 0);
    auto many = [&](E t) { int n = 0; for (const WaveSpawn& q : d.spawns) if (q.type == t) n += q.count; return n > 1; };      // the hint has to be true for one player and for four
    if (wave <= WAVES_PER_SHIFT) {                                                          // the first shift, exactly as in DESIGN.md, counts for one player: wave 1 is easy, from then on there are more of them every time
        auto add = [&](E t, int n, f32 at, f32 gap, f32 hp = 1.f) { d.spawns.push_back({t, is_vehicle(t) ? n : t == E::Juggernaut ? n + (players >= 3) : std::max(1, (int)std::lround(n * crowd)), at, gap, hp}); };
        auto wear = [&](int n, f32 at, f32 gap) { add(E::Assault, n, at, gap); d.spawns.back().bombs = d.spawns.back().count; };      // soldiers with a bomb, all of them
        auto dive = [&](int n, f32 at, f32 gap) { add(E::Drone, n, at, gap); d.spawns.back().bombs = d.spawns.back().count; };           // kamikaze drones
        switch (wave) {
        case 1: d.title = "Early Birds"; d.hint = "Looters. They have to find you first."; d.alive_cap = 8; add(E::Looter, 8, .5f, 1.f); break;
        case 2: d.title = "Doorbusters"; d.hint = "Twice as many. Watch the side door, too."; d.alive_cap = 11; add(E::Looter, 15, 1, 1.1f); add(E::Assault, 6, 5, 2.6f); break;
        case 3: d.title = "Limited Quantities"; d.hint = "Dogs. They always know where you are."; d.alive_cap = 13; add(E::Looter, 14, 1, 1.1f); add(E::Assault, 9, 4, 2.2f); add(E::Dog, 4, 14, 3); break;
        case 4: d.title = "While Supplies Last"; d.hint = "Machine gunners, shields, and one area goes dark."; d.alive_cap = 13; add(E::Looter, 12, 1, 1.2f); add(E::Assault, 10, 4, 1.9f); add(E::Riot, 3, 5, 4); add(E::Dog, 2, 10, 4); add(E::Heavy, 2, 12, 12); d.brownouts = 1; break;
        case 5: d.title = "Manager's Special"; d.hint = "An attack helicopter. Go out and shoot it down."; d.alive_cap = 12; add(E::Looter, 6, 1, 1.5f); add(E::Assault, 10, 4, 2.2f); add(E::AttackHeli, 1, 8, 1, .6f); break;
        case 6: d.title = "Price Match"; d.hint = "Some of them wear a bomb. When a body beeps, run."; d.alive_cap = 13; add(E::Assault, 10, 1, 2.1f); wear(3, 4, 7); add(E::Looter, 6, 2, 2); add(E::Riot, 4, 10, 4); add(E::Drone, 6, 16, 2); add(E::Heavy, 1, 24, 5); break;
        case 7: d.title = "Skylight Sale"; d.hint = "Through the roof, three times. And drones that dive at you."; d.alive_cap = 13; add(E::Assault, 7, 1, 2.6f); wear(2, 6, 8); dive(3, 21, 6); add(E::Paratrooper, 3, 10, 1.4f); add(E::Paratrooper, 3, 32, 1.4f); add(E::Paratrooper, 4, 54, 1.4f); add(E::Heavy, 1, 24, 8); break;
        case 8: d.title = "Lights Out"; d.hint = "A long BLACKOUT. Hold out until the breakers turn green."; d.alive_cap = 13; add(E::Looter, 8, 1, 1.6f); add(E::Assault, 6, 8, 3.6f); wear(2, 12, 12); add(E::Dog, 5, 14, 3); add(E::Specialist, 4, 18, 4); add(E::RoboDog, 2, 28, 8); d.blackout = true; d.no_power_s = 45; break;
        case 9: d.title = "Final Markdown"; d.hint = "Marksmen outside, a saboteur inside."; d.alive_cap = 14; add(E::Assault, 9, 1, 2.4f); wear(3, 6, 7); dive(3, 17, 7); add(E::Marksman, 3, 8, 5); add(E::Riot, 4, 14, 4); add(E::Specialist, 4, 20, 4); add(E::Heavy, 2, 24, 8); d.saboteurs = 1; d.brownouts = 1; break;
        default: d.title = "Everything Must Go"; d.hint = "Two helicopters bring men until you shoot them down. And the Juggernaut."; d.alive_cap = 13; add(E::Assault, 5, 1, 2.6f); wear(2, 20, 16); add(E::Looter, 8, 2, 2); add(E::AttackHeli, 2, 5, 3, players == 1 ? .5f : .65f); add(E::Juggernaut, 1, 65, 1, .55f); d.heli_drops = true; if (many(E::Juggernaut)) d.hint = "Two helicopters bring men until you shoot them down. And two Juggernauts."; break;
        }
        hand_out_bombs(d, wave); return fill_the_dark(std::move(d));
    }
    // add(): always present. from(): joins from that shift on (0 = waves 11 to 20), so later shifts mix in new threats at the same slot every time.
    const int s = shift_of(wave) - 1; const f32 grow = 1.f + .32f * s;
    auto add = [&](E t, f32 n, f32 at, f32 gap) { int c = t == E::Juggernaut || is_vehicle(t) ? (int)n : std::max(1, (int)std::lround(n * grow * crowd)); d.spawns.push_back({t, c, at, gap / (1.f + .12f * s)}); };
    auto from = [&](int shift, E t, f32 n, f32 at, f32 gap) { if (s >= shift) add(t, n, at, gap); };
    auto wear = [&](f32 n, f32 at, f32 gap) { add(E::Assault, n, at, gap); d.spawns.back().bombs = d.spawns.back().count; };      // soldiers with a bomb, all of them
    auto dive = [&](f32 n, f32 at, f32 gap) { add(E::Drone, n, at, gap); d.spawns.back().bombs = d.spawns.back().count; };           // kamikaze drones
    // Maniacs: only a few, one after the other, so that there is a moment for each. They are spread over the time in which the others come, or the end of the wave would be a long wait for the last one.
    auto rush = [&](int n, f32 at) { const int c = std::min(6, n + s + (players >= 2)); if (c <= 0) return; f32 last = 0; for (const WaveSpawn& q : d.spawns) last = std::max(last, q.start_s + q.gap_s * (f32)(q.count - 1)); d.spawns.push_back({E::Looter, c, std::min(at, last), c > 1 ? clampf((last - at) / (f32)(c - 1), d.no_power_s > 0 ? 0.f /* that wave is stretched afterwards */ : 9.f, 24.f) : 0.f}); d.spawns.back().bombs = c; };
    switch (k) {
    case 1: d.title = "Early Birds"; d.hint = "A rush through the front."; d.front = .8f; add(E::Assault, 11, 1, 1.65f); wear(3, 6, 5); add(E::Looter, 10, 4, 1.2f); add(E::Heavy, 2, 18, 6); from(1, E::Riot, 4, 14, 3); from(2, E::RoboDog, 2, 26, 6); if (s >= 1) rush(0, 22); break;
    case 2: d.title = "Doorbusters"; d.hint = "They breach with shields."; add(E::Assault, 11, 1, 1.75f); wear(3, 8, 5); dive(3, 17, 6); add(E::Riot, 5, 5, 3.5f); add(E::Specialist, 4, 14, 3); add(E::Heavy, 2, 20, 7); from(1, E::Riot, 3, 26, 3); from(2, E::Heavy, 2, 36, 6); break;
    case 3: d.title = "Limited Quantities"; add(E::Assault, 12, 1, 1.75f); wear(2, 10, 8); add(E::Dog, 9, 10, 1.7f); add(E::Handler, 2, 12, 7); add(E::RoboDog, 2, 24, 7); from(2, E::Heavy, 2, 26, 8); rush(1, 21); d.hint = d.spawns.back().count == 1 ? "Dogs. And a Maniac: shoot him before he reaches you." : "Dogs. And Maniacs: shoot them before they reach you."; d.brownouts = 1; break;
    case 4: d.title = "While Supplies Last"; d.hint = "Drones overhead. Shoot the ones that dive at you."; add(E::Assault, 10, 1, 2.05f); wear(3, 6, 6); dive(4, 27, 4); add(E::Specialist, 7, 8, 2.6f); add(E::Drone, 8, 12, 1.7f); add(E::Heavy, 2, 22, 8); from(1, E::Drone, 5, 34, 1.5f); from(2, E::Marksman, 3, 20, 5); if (s >= 1) rush(0, 32); d.saboteurs = 1; break;
    case 5: d.title = "Manager's Special"; add(E::Assault, 10, 1, 1.9f); wear(2, 10, 8); add(E::Riot, 3, 10, 5); add(E::Heavy, 2, 18, 12); add(E::Dog, 5, 14, 2); from(1, E::Specialist, 6, 30, 2); d.brownouts = 2; if (machine_ready(E::Tank)) { d.hint = "A tank in the parking lot. Go out and destroy it."; add(E::Tank, 1, 8, 1); } else { d.hint = "Two attack helicopters, machine gunners below."; add(E::AttackHeli, 2, 8, 14); } break;
    case 6: d.title = "Price Match"; d.hint = "Marksmen on the long aisles."; add(E::Marksman, 4, 3, 5); add(E::Assault, 12, 1, 1.9f); wear(3, 8, 6); dive(3, 19, 5); add(E::Specialist, 6, 14, 2.4f); add(E::Heavy, 3, 20, 7); add(E::RoboDog, 2, 28, 6); from(1, E::RoboDog, 2, 40, 6); rush(1, 26); d.brownouts = 1; d.saboteurs = s >= 1 ? 1 : 0; break;
    case 7: d.title = "Skylight Sale"; d.hint = "From the roof, and from the sky outside."; add(E::Paratrooper, 7, 5, 1.4f); add(E::Assault, 7, 10, 2.5f); wear(2, 14, 8); dive(3, 27, 4); add(E::AttackHeli, 1, 16, 1); add(E::Drone, 4, 20, 2); add(E::Paratrooper, 7, 38, 1.2f); add(E::Heavy, 2, 30, 8); from(1, E::Paratrooper, 6, 62, 1.1f); from(2, E::Heavy, 2, 45, 6); break;
    case 8: d.title = "Lights Out"; d.hint = "A long BLACKOUT. You will hear the dogs first."; add(E::Dog, 12, 3, 1.6f); add(E::Handler, 2, 4, 8); add(E::Specialist, 12, 8, 2); add(E::Marksman, 3, 16, 7); add(E::Assault, 11, 18, 2.f); wear(4, 20, 5); dive(4, 22, 5); add(E::Heavy, 2, 27, 8); from(1, E::RoboDog, 3, 26, 5); d.blackout = true; d.no_power_s = std::min(180.f, 110.f + 35.f * s); rush(2, 20); break;
    case 9: d.title = "Final Markdown"; d.hint = "Robot dogs and machine gunners."; add(E::RoboDog, 4, 6, 5); add(E::Heavy, 5, 12, 6); add(E::Assault, 12, 1, 1.85f); wear(4, 5, 5); dive(4, 18, 6); add(E::Riot, 5, 26, 3); add(E::Paratrooper, 8, 38, 1.3f); from(1, E::Drone, 7, 24, 1.5f); rush(2, 21); d.brownouts = 2; d.saboteurs = 1; break;
    default: d.title = "Everything Must Go"; add(E::Assault, 6, 1, 2.4f); wear(2, 12, 12); add(E::AttackHeli, 2, 6, 8); d.spawns.back().hp = players == 1 ? .6f : .8f; add(E::Dog, 3, 30, 3); add(E::Handler, 1, 30, 4); add(E::Specialist, 4, 36, 4); add(E::Heavy, 2, 46, 14); add(E::Juggernaut, 1 + s + (players >= 3 ? 1 : 0), 50, 40); from(2, E::RoboDog, 3, 56, 4); d.heli_drops = true; d.hint = many(E::Juggernaut) ? "Helicopters that bring men, and the Juggernauts." : "Helicopters that bring men, and the Juggernaut."; break;
    }
    hand_out_bombs(d, wave); return fill_the_dark(std::move(d));
}
} // namespace bf
