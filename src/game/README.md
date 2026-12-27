# Game rules

Everything that happens in a match, without a picture or a sound. `sim.h` is the only header other modules need; `defs.h` holds the tables (weapons, enemies, prices, waves). `rules.h` is private to the files below.

| file | what is in it |
|---|---|
| `sim.cpp` | set-up, players coming and going, the order of a tick, requests, claims, damage to enemies, money, sight |
| `player.cpp` | walking, sprint, slide, jump, mantle, stamina, going down, getting up, damage to players, spawn point |
| `weapons.cpp` | triggers, recoil, spread, bullets, penetration, bolts, knife, reloads and every other thing hands do |
| `use.cpp` | the F key: what is it aimed at, how long to hold, what happens then |
| `waves.cpp` | break, wave, bonus, votes; who comes when, and where; helicopters and ropes; stragglers |
| `doors.cpp` | doors, bells, the ground outside, which door a crowd takes, car alarms |
| `power.cpp` | circuits, breakers, saboteurs, blackout, Flash Sale, brightness of every zone, lightning |
| `objects.cpp` | explosions, grenades, carts, claymores, drops, drinks |
| `callins.cpp` | scan, mortar, airstrike, gunship, robot dog, patrol drone |
| `shop.cpp` | buying, selling, the prize claw |
| `defs.cpp` | all numbers, and `wave_def()` |
| `map_card.cpp` | the card of a map (`data/map/<id>_card.json`): areas, circuits, weather, hours, heights. The store's card is built in |
| `map_rules.h` | rules that only one map has: a file of its own per map |
| `blocks.cpp` | things that stand in the way until they are opened, broken or rolled flat |
| `falls.cpp` | falling out of the map, pushing over an edge |
| `vehicles.cpp`, `tank.cpp` | helicopters, the way of drones into the map, the tank |
| `ai.h`, `ai*.cpp` | the minds of the enemies and of the two allies; what is in which file stands at the top of `ai.h` |

`map.cpp` reads the map file and answers what lies where, `nav.cpp` is the way grid. `replication*` belongs to net.

## Who decides what

Each player's own machine moves that player and decides what their bullets hit, so nothing waits for the network. The host decides everything else.

- `player_tick(s, pid, cmd, dt)` runs on the **owner's** machine and touches only `players[pid]`, `claims`, the outbox and `events`. (On a client it also swings doors and refreshes the moving collision boxes, because nobody else does it there.)
- `sim_tick`, `sim_request`, `sim_apply_claims` run on the **host**. They trust nothing: distance, money, ammunition, rate of fire, limits and phase are checked again, NaN is thrown away.
- A client owns a mirror `Sim` that snapshots write into. It calls `player_tick` for its own player and `sim_lights_tick` once per frame.

| fields of `Player` | written by |
|---|---|
| `body`, `yaw`, `pitch`, `stance`, `eye`, `stamina`, `cur`, `ads`, `act*`, `next_shot`, `bloom`, `recoil_*`, `shot_seq`, `chambered`, `cook`, `marking`, `mark_pos`, `flashlight`, `reviving`, `use_t`, `use_target`, `step_phase`, `mantle_*`, `backup`, `revive_t` of a helper | the owner |
| `mag` and `reserve` of the two guns | the owner, until `loadout_seq` changes: then the host has given, taken or filled something and the owner takes over the host's guns |
| position | the owner, until `spawn_seq` changes: then the host has put the player somewhere |
| `health`, `plate_hp`, `plates`, `bleed`, `since_hurt`, `second_wind`, `medkits`, `money`, `earned`, `kills`, `headshots`, `downs`, `revives`, `frags`, `claymores`, `callins`, `drink_t`, `cart`, `spawn_protect`, `ready`, which guns (`id`, `tier`, `attach`), `revive_t` of somebody who is down | the host |

Life is not sent as a stance: down = `bleed > 0`, dead = `health <= 0` and `bleed <= 0`. `player_sync_life()` works the stance out on every machine.

## One tick (60 per second)

The program does, for everybody it is responsible for: `player_tick` → `sim_apply_claims` → `sim_request` for each entry of `sim_outbox` → `sim_tick`. `sim_tick` also takes what is still in `claims` and the outbox, so for solo play and tests two calls are enough. Then the caller presents `events` and empties the list.

Inside `sim_tick`:

1. claims, then requests: a button takes effect in the tick in which it was pressed
2. `tick`, `time` (in the lobby only the lights run on, then it ends here)
3. `players_host_tick`: healing, bleeding out, revives, held F actions, noise of steps and shots
4. `waves_tick`: phase, clock, brownouts, saboteurs, arrivals, end of the wave, defeat
5. `power_tick`: circuits, cutting, lightning, brightness
6. `ai_tick`: moves enemies and allies, they shoot
7. `doors_tick`: who pushes which door, bells, closing, car alarm
8. `objects_tick`: carts, grenades, claymores, drops, drinks, smoke
9. `callins_tick`, `shop_tick`
10. `enemies_upkeep`: corpses, falling, robot dogs that lie still, who is shown on the map (`EF_SEEN`)
11. `carts_to_world`: carts and closed steel doors become collision boxes for the next tick

A match gives the same result for the same seed and inputs. Keep it so: random numbers only from `s.rng` (host) or `hash01(mix_hash(...))` of the shot number (owner's machine), no clock of the computer, no order that depends on addresses.

## Waves

`wave_def(wave, players)` is the whole schedule: who, how many, from which second on, how far apart, brownouts, saboteurs, blackout, rain, bonus, `alive_cap`, `skill`, and a hint that is true for one player and for four. It has no random part, so wave 18 is wave 18 in every game. Waves 1 to 10 are the warm-up table of DESIGN.md. From 11 on a shift of ten repeats its rhythm and gets harder. The complete list for waves 1 to 30 with the money a player has by then is in `docs/changes/game.md`.

Left to chance: the entrance, the circuit that fails, small steps to the side. If the floor is empty the next ones come early: 2 s later, a helicopter sets out at once.

Fixed moments in a wave: blackout after 6 s; brownouts after 20 s and 62 s; saboteurs after 15 s and 50 s; a helicopter sets out 3.4 s before its time in the table, is seen and heard 7 s before its ropes fall, and has the first boots on them 4.3 s after its time. If by then somebody stands closer than 20 m to all ropes, it leaves the glass whole and flies on to another skylight (3.6 s), twice at most.

**Where they appear** (`pick_spawn`): never inside the store except on a rope, never closer than 20 m to a player, never in anyone's view (three points of the body sort the places, for the chosen one it is ten from head to foot and both shoulders, against every player's eyes). These are hard rules. If no place fits, nobody comes for .2 s and it tries again.
First the side is drawn: the front gets a fixed share (`WaveDef::front`: half, but four fifths in waves 11, 21, 31 ..., whose hint promises a rush through the front), the other sides share the rest, a side that was busy lately rests, a side that leads into the dark counts half as much again. Then a group of that side (markers with the same name), then a free spot with up to .9 m of scatter. If for 5 s no place was good, because people stand where they see all of them, sides that belong to later waves open early.
Markers that lie in a room of the store are ignored (log line). Room = inside a zone box that is not `outside`, under a ceiling higher than 2.9 m.

**Which door** (`choose_door`): everybody who arrives on foot gets a door (`Enemy::door`). Doors that are about as short a way as the best one share the crowd, and one where few are heading gets the next. A door is used from the wave on in which the entrance next to it is used. Doors that are too narrow for the body or lower than 1.95 m are never chosen.

**Stragglers**: who has not moved for 12 to 60 s, out of sight and more than 9 m away, comes in again somewhere else with the same health. A wave can therefore not get stuck.

## More than one map

**The store must not change**: a map without a card, or with the number 0, goes through the old code. `tests/test_game_store_same.cpp` plays six fixed games and compares check sums with a recording. Run it before you publish anything that touches `src/game`, `src/phys` or `src/core`.

- *Areas.* The twelve zone slots keep their numbers on every map, but what they are called, which switch they hang on, whether they have a roof (`open`) and whether cars arrive there (`field`) stands in the card: `s.map->area(zone, y)`, `circuit_of`, `area_name`, `open`, `field`. `y` matters on maps with several levels that change their looks (`card.level_h`). `zone_at(p)` takes of all boxes over each other the highest that is not above the feet.
- *Whole floors over each other* (`card.tall()`, more than one entry in `floors`): distances for entrances count the height (`spawn_gap`, `from_players`), black spots end at the ceiling, the search for a way guesses with the height, a saboteur goes for a switch on the floor where nobody of us is.
- *Entrances.* `enemy_spawn` with c = 1 leads straight in: such a place may lie under a roof, and whoever comes out of it is on the hunt at once.
- *From above.* `opening` markers are holes in roofs and floors. Mortar, airstrike and gunship need one or the open sky over the mark (`from_above`), or they are refused and kept. In the store everything still goes everywhere.
- *Edges.* `nav->edge(p)`: how far it is to the next place where one falls to his death, 3.2 m at most. `nav->inward(p)`: the way back. Handrails and walls count, a gap in them only when a body fits through. Both are only there on maps with a depth (`card.falls()`), about 50 ns each.
- *One-way drops.* A marker `drop` at an edge, yaw = the way down: enemies may jump there, 4.5 m at most, never back.
- *Blocks.* `block_set(s, i, state)` on the host; two bits each in `Sim::map_state`, and `blocks_tick()` on every machine brings collision and way grid in line (10 microseconds for one). `map_state` 0 to 7 belongs to blocks, 8 to 11 to rides, 12 to 15 to the rules of the map.
- *Power fades.* `power_level(s, circuit)` goes from 1 to 0 and back in the seconds a marker `power_time` names. Every machine works it out for itself.
- *Machines.* Markers `air_spot` (at any height) and `tank_way` / `tank_stop` say where helicopters hang and where the tank drives and halts; without them the lot and the skylights of the store count. On a map with a depth a helicopter falls past everything and its money lies at the nearest edge. Drones that start near the first point of an `air_way` fly along it until there is a floor beside them. With a marker `tank_ship` a big lighter brings the tank over the sea: `tank_ship(s)` (map_rules.h) says on every machine where it is and how far its ramp is down; it leaves when no tank and no wreck stands on it any more.

What a card may say and all markers: "Card of a map" in `docs/ASSETS.md`.

## Doors

`Sim::doors`, from the `door` markers of the map, same order, at most 16.

| kind | closed | opens |
|---|---|---|
| `DOOR_GLASS` 0 | never blocks anything | slides in .7 s for anybody within 3.6 m |
| `DOOR_STEEL` 1 | a box for bodies, bullets and eyes | swings in .25 s when an enemy, a player or a rolling cart pushes against it, or with F. You fit through from 60 %. Closes in a break when nobody is within 3 m |
| `DOOR_ROLLUP` 2 | fixed, `height` = free height below it | - |

The first enemy through a steel door in a wave rings its bell for 6 s (`ring`). `want_open` and `ring` come from the host, `open` follows `want_open` on every machine. `inward` says that the leaves swing into the store: they always fly away from whoever opens the door, so nobody runs through a leaf. The marker's yaw looks out of the store. The nav grid knows nothing about closed doors: paths go through them.

**Car alarm**: a player's bullet on a parked car makes it howl for 8 s, and enemies who are looking for somebody come to see. The next car can be set off after 20 s; a stray bullet of the enemies or a blast does it only after a quiet minute, otherwise a fight in the lot would howl all the time.

Every opening between outside and inside needs a `door` marker. If one has none, that side counts as part of the store, and its people simply take the shortest way.

## Actions of the hands

`act`, `act_t`, `act_len` in `Player`. The model of the arms follows them, so animation and rules agree. Seconds, unless it says share.

| action | length | the moment that counts |
|---|---|---|
| `Reload`, `ReloadEmpty` | `reload_s`, `reload_empty_s` | shares: magazine out .22, in .66 (rounds are there from here on), bolt .86 (empty only). From .88 on you may fire |
| `ShellIn` | `reload_s` per shell | shell counts at share .60; the trigger ends the row early |
| `Cycle` | the rest of `60 / rpm` | pump or bolt; chambered at the end |
| `Draw`, `Holster` | `draw_s`, a part of it | |
| `Melee` | .52 | hit at .13 |
| `Throw` | .80 | pin and wind-up .30 (held there while cooking), leaves the hand at .42 |
| `Place` (claymore) | .90 | .55 |
| `UseCallin` | .95 | .55 |
| `Medkit` | 2.0 | healed at share .8 |
| gun up again after a sprint | `draw_s * .34`, between .12 and .28 | |

A click up to .17 s too early is remembered. A reload goes on while sprinting (the run is a little slower then). A knife stab, a grenade, another gun or any other action ends it, and what is already in the gun stays there. After a drink everything the hands do is 1.3 times as fast.

Recoil: each class has a fixed row of sideways pushes (`SWAY`), so the same gun always climbs the same way. Two offsets: `kick` (where the shots want the view) and `rest` (where it settles). Pulling the mouse down against the climb moves `rest`, so the view stays where the player put it.

## Numbers of the body

Walk 4.2 m/s, sprint 6.6, crouched 2.1, aiming 2.6, slide 8.4 for .75 s, jump 1.05 m, mantle up to 1.3 m, sprint for 6 s, full again after 4 s. Body height 1.8 m, crouched 1.15, sliding 1.0; a crouched player ducks to 1.0 by himself where something is lower than 1.15. 100 health, two plates of 50. Healing by itself starts after 5 s, 14 a second, until full. Down for 30 s in wave 1 up to 60 s from wave 11 on (`down_time()`), back with 40: by two kills (`STAND_KILLS`, `Player::redeem`), by a friend in 3 s, or when the wave is over.

## How to add something

**A weapon**
1. `defs.h`: a name in `WeaponId`, before `COUNT`. `StockingStuffer` to `RainCheck` are sold at the gun laptop; put it into that range or list it in `shop_items()`.
2. `defs.cpp`: one row in `WEAPONS` at the same place. The comment above the table names every column.
3. A new class also needs a row in `SWAY` (`weapons.cpp`). Something that flies instead of hitting at once has `projectile_speed > 0`.
4. `shop.cpp`, `PRIZES`: its weight in the prize claw.
5. Art: `data/mesh/<mesh>.bfm` with the sockets of ASSETS.md, the icon, the sound name.
6. `test_game_sim` takes every row of the table by itself: it buys the gun, compares rate of fire, both reload times, aiming time and damage at 5 and 24 m with the row, and checks that the view climbs and settles again. Only the loop over damages names its last gun (`Layaway`).

**An enemy**
1. `defs.h`: `EnemyType` before `COUNT`; `defs.cpp`: a row in `ENEMIES`.
2. AI: its behaviour, and its capsules in `enemy_hit_shapes()`.
3. Rules that ask for the type: `pick_spawn` (dogs and drones have their own markers; a radius above .41 only uses wide entrances), `kill_enemy` (machine or person), `drop_loot`, `light_enemy` in `objects.cpp` (does a cart knock it over), `rescue_stragglers` (how long it may stand still).
4. `wave_def()`: give it a wave, a second and a number. The warm-up waves are checked line by line in `test_game_sim_spawns.cpp` and are printed in DESIGN.md: change all three.
5. Client: model, clips, voice.

**An event**
1. `sim.h`: a name at the **end** of `Ev` (the number travels over the network) and one line in the comment below it that says what `a`, `b`, `c`, `pos`, `dir`, `f` mean.
2. `s.emit({Ev::Name, a, b, c, pos, dir, f});` in the tick in which it happens.
3. Net: `replication.cpp` has the list of events that must not get lost (`event_matters()`), the list a guest may send himself, and the limits of each field. The last number is worked out from the enum.
4. A sentence on the screen is a `Line` with a text in `line_text()`: six words at most. There is one message line and nothing may be added to it lightly.

**A request** (a player wants something from the host)
1. `sim.h`: `Request::Kind` at the end. `player_tick` or the UI fills it in, `ask(s, pid, r)` puts it into the outbox.
2. `sim_request()`: a case that checks everything first: alive, near enough, allowed now, enough money. Refuse with `deny(s, pid, Deny::...)`.
3. `test_game_sim_host` throws random requests at the host; it must stay clean.

**Something to buy**: `ItemKind` at the end, a line in `shop_items()` for the terminals that sell it, a case in `shop_buy()`. **A call-in**: `CallinId`, a row in `CALLINS`, a case in `callin_start()` or `callins_tick()`. **A terminal**: a marker in the map, a line in `KINDS` (`sim.cpp`), `interact_shop()` and `use_hold_time()` (`use.cpp`).

## Notes for the AI builder

- Implement what `sim.h` lists under "AI" and `enemy_hit_shapes()`. Nothing in the rules looks inside `AiWorld`.
- **Take `Enemy::vel` as your own starting speed in every tick.** Carts and blasts push by changing it.
- You add to `state_t` of the living. The rules do it for `Dying`, `Dead` and `Knocked`, end `Booting` after 1.6 s and remove corpses.
- While `Enemy::door >= 0`: walk along `sim_door_flow(s, e.door)`. The rules clear the field when the enemy is through, got in another way, or the players are outside. It leads around the building, not through it. A closed door opens when you walk against it.
- `enemy_skill(wave)` or `WaveDef::skill`: reaction and pauses divided by it. How well they aim is `enemy_aim(wave)`. `sim_exposure(s, pid)` times `sight_m` is how far that player can be seen. `sim_beam_on(s, e)` tells whose flashlight touches this enemy or something next to it.
- `sim_sight()` is walls, smoke and low cover, so a crouched player behind a counter is hidden. Bullets: `world.blocked(..., COL_BLOCKS_BULLETS)`. If the rounds of a burst do not arrive, walk on instead of firing at the same wall again.
- Sounds arrive through `ai_noise(pos, radius, pid)`. Multiply the radius by `hear_mult`. A howling car is a noise of nobody (`pid` -1) with 25 m, once a second for 8 s.
- Keep what the hints promise: "A marksman outside" (wave 9) looks for a `sniper_nest` in the lot first, marksmen from wave 11 on for one in the store. If they see nobody from there for 7 s, they come closer.
- A saboteur has `EF_SABOTEUR` and `goal` = the circuit. Stand within 1.6 m of the panel (0.7 m in front of the marker) and the rules count the six seconds; being staggered stops the clock.
- A shot: first `flew = sim_stray_bullet(s, from, dir, far)`, with `far` ending just before the person who shall be hit, or 90 m for a miss. It leaves the marks, bursts windows, sets off cars and says how far the bullet got: less than `far` means something solid stopped it, so nobody is hurt. Then emit `EnemyShot` with that distance.
- Hurt players only with `sim_hurt_player`, throw with `sim_throw`. Allies fire with the gun from `sim_ally_gun()`, which keeps tier and attachments.
- On the store one flow field costs about 2.2 ms and one path .4 ms (worst 1.6). Make fields with `NavGrid::flow_slice()`, a part in every tick, and ask for one path per tick at most.
- Arms do not shield the chest: a bullet that touches an arm and the body counts for the body.

## Tests

All are called `test_game_sim*` and need no graphics card. They run through `ninja -C build/<you> <name>`, then `build/<you>/<name>`.

| program | what it proves | time |
|---|---|---|
| `test_game_sim` | movement numbers, every gun, ballistics, grenades, every shop item, power, carts and claymores, every call-in, health, revive, Second Wind, defeat, victory | 10 s |
| `test_game_sim_doors` | doors, bells, a crowd that spreads, car alarms, flashlight, windows and blasts, ropes | 5 s |
| `test_game_sim_spawns [waves]` | the table of waves 1 to 10, true hints for every number of players; places of arrival in 200 waves with players anywhere, the lot included: none in a room, none in view, none nearer than 20 m | 1 to 2 min |
| `test_game_sim_waves [last wave]` | a scripted player and a pair play waves 1 to 12 with a check of every invariant in every tick. `table` instead of a number prints the wave list of `docs/changes/game.md` again (1.5 min): do that after a change of waves, rewards or enemies | 10 s |
| `test_game_sim_host` | the same wave is the same in every game, same inputs give the same match, cheating and random requests, joining and leaving, four players in waves 10 and 20 | 15 s |
| `test_game_sim_store [anything]` | the real map: everything can be reached, the lot, every steel door, the low bays, whoever is in plain sight can be shot, waves 1 to 12. With an argument only the short part | 30 to 60 s |

`tests/test_game_sim_kit.h` has the arena, the scripted player and the invariants. A new rule belongs in there if it must always be true, otherwise in the test of its file.
