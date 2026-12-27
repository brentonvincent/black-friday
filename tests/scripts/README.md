# Scripts: play the game from a text file

    cmake -S . -B build/<role> -G Ninja -DCMAKE_BUILD_TYPE=RelWithDebInfo && ninja -j4 -C build/<role> blackfriday
    build/<role>/blackfriday --script tests/scripts/smoke.txt                       # rules only, no graphics card needed
    tools/gpu.sh light build/<role>/blackfriday --script tests/scripts/fight.txt    # takes pictures: go through gpu.sh
    tests/scripts/run.sh build/<role>/blackfriday                                   # every rules script, one line each

A script never opens a window and never plays sound. It runs the same frame function as real play: `press fire` really presses the button the player has bound to
"fire". One line of play time is exact (60 steps per second), so the same script and seed always give the same game. The program returns 0 when every `assert` and
`wait until` held, otherwise 1, and prints file and line of each failure. A run in which nothing moves for three minutes prints where it hangs and ends with 4 (`BF_WATCHDOG=600` for a slow computer, 0 = never). When a script contains no picture commands the renderer is not started at all.

Shortcuts that need no script (all of them are turned into one):

    blackfriday --headless --map store --marker hero --time 3 --shot out.png        # one camera of the map
    blackfriday --headless --marker hero,toys,dock --shot shots/tour                # several, or "all"; title and loading show those menu scenes
    blackfriday --headless --cam -3,1.7,20,15,-5,60 --shot out.png                  # x y z, yaw and pitch in degrees, vertical field of view
    blackfriday --headless --shot out.png                                           # through the player's eyes
    blackfriday --bench 20 --set preset=medium --size 1920x1080                     # milliseconds per pass while a scripted player fights
    blackfriday --bake store                                                        # lighting; --samples, --bounces, --preview
    add --validation to check the graphics calls, --set key=value for any setting, --seed n for another game

Scripts that check rules, each a few seconds: `smoke` (a bit of everything), `waves` (three waves with a scripted player), `shift` (a complete ten-wave shift), `death`, `light`, `power`, `shop`, `doors`.
Scripts that take pictures to look at (into `shots/`): `fight` (a fight from the first shot to a dead juggernaut), `things` (loot, claymore, breaker, claw, terminals), `air` (ropes, gunship, mortar, airstrike), `doorpics`
(all kinds of doors), `menus` (every screen), `glass` (windows, fridge doors and counters shot to pieces), `people` (enemies, dogs, robot dogs, drones alive and dead, helping a friend up), `dog_repair` (a robot dog repaired once and then gone), `tour` (every camera of the map: lit, dark, and dark with the flashlight),
`first` (what somebody sees who starts the game for the first time: title page, first wave, counter, key list, end), `guns` (the seven guns of version 1.3 at the hip and while loading, in the style that shows the rounds on the gun), `bomber` (a man with a bomb alive, dead and blown up), `bombs` (kamikaze drone, dog, robot dog and Juggernaut with bombs, smoke in the hand and as a cloud), `sticky` (a grenade on a Juggernaut and on a shelf), `maniac` (he runs, pulls the cord, is shot from afar), `many` (several sentry guns, dogs and drones, the counter with other limits), `gear` (shield, launchers, knife, sentry gun from the counter to its last round, tank),
`displays` (the seven display styles in the same four moments: break, fight, hurt with a friend down, tank and helicopter; no `freeze` there, the display lives on the time of the world),
`leaning` (round a corner: straight, to both sides, with the controller, and a friend who does it, from in front and from behind; it also checks `lean`),
`floors` (the two levels on the display: the words at a ladder, the keys while hanging on it, small and big map from below and from above, a friend down on the other floor, the list of all keys).

Is it bright enough, and dark enough? This takes the `tour` pictures and judges each one by the rule for its kind (`store`, `dim`, `dark`, `lamp` of `tools/brightness.py`). It prints only what is wrong, `ALL=1` prints everything:

    tests/scripts/tour.sh build/<role>/blackfriday --set preset=high                # goes through gpu.sh by itself

The real window program (keys, mouse, focus, pause, covered window, window size, clean end) has its own test. It opens nothing on the desktop: SDL draws into memory. Takes about a minute:

    tools/gpu.sh light tests/scripts/window.sh build/<role>/blackfriday
    tools/gpu.sh light tests/scripts/window_rooms.sh build/<role>/blackfriday      # the clipboard (Copy, Ctrl+V) and what the game still knows about rooms after a new start; a second copy has the room open

**The real thing**: full screen on a real Wayland desktop (sway, without a monitor, so nobody sees it), drawn by the graphics card, with a real keyboard and a real mouse of its own. It never opens anything on your desktop, makes no sound and talks to nobody on the internet:

`wayland/system_pad.txt` with `wayland/system_pad.py xbox|ps5|ps4|switch|plain` beside it: the same window with a gamepad that the kernel makes (uinput), so that the way through /dev/input and SDL's table of controllers is tested, too, and the motors. How to start it stands at its top.

    tools/gpu.sh light tests/scripts/wayland.sh dist/BlackFriday/blackfriday steps.txt out_folder [options for the game]
    SCREEN=2560x1440 HZ=144Hz tools/gpu.sh alone tests/scripts/wayland.sh "$PWD/build/<role>/blackfriday" steps.txt out_folder --demo --seed 5        # the game plays by itself; the log gets a line "Smoothness" in every pause

One step per line: `key enter`, `hold w+shift 1.5`, `down w` / `up w`, `move 300 -40` (the mouse, in pixels), `at 960 540`, `click`, `mdown` / `mup`, `wheel 1`, `wait 2`, `shot name`, `film name` ... `film off` (an MP4 of the screen, also across a new start of the game), `say "..."`, `expect "a piece of the log"`. In the folder afterwards: the pictures, `game.log`, `desktop.log`. The parts of it are in `tests/scripts/wayland/`.
`KEEP_HOME=folder` keeps the home folder of the player for several starts one after the other, `EXPECT=60` lets `expect` wait longer than 5 s, `DESKTOP=hyprland` puts the desktop of the players in between.

**A newer version from the host, in the real window**: three evenings with two finished games (folders like `dist/BlackFriday`, both signed). Alex gets the newer version from Sam with one click, the game starts again by itself and stands in Sam's lobby; at the end the entry in the app launcher starts the newer one. About 100 seconds:

    tools/gpu.sh light tests/scripts/wayland_update.sh <older game> <newer game> out_folder

**Two to four players**, seen from every side: `tools/two.sh`, see "Playing together" below.

## Writing rules
One command per line, words separated by spaces, `"several words"` in quotes, `#` starts a comment. Distances in meters, angles in degrees (yaw 0 looks toward the
loading dock and grows to the left, pitch up is positive), times in seconds.

## Commands
| Command | What it does |
|---|---|
| `load store [seed]` | Loads a map (`store` or `test`) and opens a solo lobby. First line of nearly every script. |
| `start` | Leaves the lobby: the first break begins. |
| `wave 3 [prep]` | Jumps to that wave. With `prep`: to the break before it. |
| `wait 2.5` | Plays on for that long. `wait frames 3` for exact steps. |
| `wait until phase == Prep [90]` | Plays on until it is true; fails after 60 s or the given limit. A word that can never come (`phase == Clear`) fails at once and lists the ones that can. |
| `give assembly_required reddot grip tier 2` | A gun with attachments and tuning, full ammo, in the free slot or in place of the one in hand. Names as in the shop, spaces as `_`. |
| `give reddot` / `ammo` / `frags 2` / `smoke 2` / `claymores` / `plates 3` / `medkit` / `drink` / `second_wind` / `health 40` / `shield 400` / `sentry 2` / `gunship` | Attachment for the gun in hand, equipment, or a call-in. |
| `money 5000` | Sets your money. |
| `buy medkit` | Buys at the terminal next to you, exactly like the shop screen. |
| `spawn assault 3 [ahead 8 \| at x y z \| <marker>] [rope] [ally] [with old_stock]` | Puts enemies (`looter assault riot handler dog specialist marksman drone robodog paratrooper heavy juggernaut`) 9 m ahead or somewhere else. `rope`: they come down on one. `with`: the gun they carry. `bomb` at the end: he wears a bomb (a looter with one is a Maniac). `bomber` = an assault man with a bomb, `kamikaze` = a drone that dives at you, `maniac` = the man who runs at you and blows up; these words also work in `look`, `kill`, `cam`, `explode` and `count.`. |
| `explode frag [ahead 6 \| at x y z \| <marker>]` | A blast by you, with everything the rules do around it: `frag claymore mortar airstrike dart drone rocket small_rocket tank_shell sentry wreck`. A claymore blows where you look, or with `toward <yaw>` at the end that way. |
| `friend [ahead 2] [down] [light] [crouch] [lean left]` | A second player who stands there and looks at you; with `down` he lies there and needs help, with `light` his flashlight is on, with `crouch` he crouches (`player 1 give shield`: behind his riot shield). |
| `kill` / `kill dog` / `kill all` / `kill me` | Kills every enemy, one kind, also those who are still on their way (the wave is won a second later), or you. |
| `god` / `god ammo` / `god off` | You cannot be hurt; with `ammo` you never run dry either. |
| `freeze [off]` | Holds the world still, cameras keep working. |
| `door fire_exit open` / `open in` / `shut` / `ring` | Works a door by name or number. Steel leaves swing out of the store, with `in` into it, as if kicked in from outside; `ring` starts the alarm bell. |
| `doors [2.6]` | Walks out through every door of the map and back in, starting that many meters from it. Fails for each one that does not let you through. |
| `blackout [off]` / `blackout 2 [off \| failing]` / `blackout cut 60` | Turns the power off everywhere or in one circuit (0 to 3), or back on. `cut 60`: and no breaker works for 60 s. |
| `teleport gun_laptop [1.2]` | In front of a marker at that distance, looking at it. Marker by name (`hero`), kind (`atm`) or kind and number (`vending:1`; for `breaker:2` it is the circuit). |
| `teleport x y z [yaw pitch]` | To a point. |
| `look yaw pitch` / `look at x y z` / `look enemy` / `look drone` / `look <marker>` | Turns your head. `enemy` or a kind of enemy: the nearest one (living ones first), `look enemy head`, `leg`, `body`: exactly that part of him. `look level`: straight ahead again. |
| `move 0 1 [2]` | Walks: right, forward, -1 to 1. With a time it stops afterwards, without it keeps going (`move 0 0` stops). |
| `walk <marker> [sprint]` / `walk x z [sprint]` | Goes there by the shortest way like a calm player, turns the head into the bends, and looks at the marker in the end. Fails when something blocks the way. |
| `pan yaw pitch [1]` / `pan <marker> [1]` / `pan enemy [1]` | Like `look`, but the head turns smoothly and takes that many seconds. |
| `film <folder> [20]` / `film off` | From now on that many pictures per second of everything that happens go into the folder (`f00000.png` ...). `tools/film.sh <script> <film.mp4>` does the rest. |
| `press reload` | Taps an action (names below), a key (`Escape`, `F5`) or `mouse1`. |
| `hold aim` / `release aim` / `release all` | Keeps it pressed. |
| `pad on` / `pad off` / `pad found` / `pad lost` / `pad back` / `pad xbox` / `pad playstation` / `pad switch` | A made-up controller. `on`: plugged in, the player has said yes and touched it last. `found`: plugged in, the game asks. `lost` in the middle of everything, `back` again. The last three say which signs stand on its buttons. A script never opens a real one. |
| `pad press a [1.1]` / `pad hold rt` / `pad release rt` / `pad release all` | Its buttons: `a b x y lb rb lt rt l3 r3 up down left right view menu`. Short or long decides after .22 s: `pad press y` switches guns, `pad press y 1.1` is ready for the next wave. |
| `pad left 0 1` / `pad right -.4 0` | Its sticks, right and up are positive, until the next line changes them. |
| `bot fight` / `bot hold` / `bot off` | A scripted player takes over: hunts, aims, reloads, resets breakers, shops. `hold` stays where it is and shoots what it sees. |
| `hand mouse [seed]` / `hand stick [seed]` / `hand off` | The same scripted player, but with the hand of a person: he sees everything .25 s late, trembles and turns only as fast as a wrist or a thumb can. `stick` needs `pad on`. After every wave the log says how many kills he got and how long somebody in sight was under his crosshair. Compare the two when something about aiming changes. |
| `cam hero` / `cam x y z yaw pitch [fov]` / `cam off` | Looks through a map camera, a free camera, or your eyes again. The interface is hidden while a camera is set. |
| `cam assault [4] [1.6]` / `cam enemy` | A camera that far from the nearest enemy of that kind and that high above the floor, where nothing is in the way, looking at him. |
| `shot name [.png]` | Picture into `shots/`, or give a path with a `/`. The frames before it are really drawn, so temporal effects have settled. |
| `warm 40` | How many frames to draw before a picture (24). |
| `set preset high` | Any setting, see below. |
| `menu main` | Shows a screen: `title main join lobby settings loading pause gameover victory weeklyad none`. |
| `point x y` / `click x y` / `text hello` | Mouse and keyboard for menus, in interface points (the screen is 1080 high). |
| `measure 5` | Draws every frame for that long and prints the cost of each pass. |
| `set pretend "talker 1"` | The microphone of the walkie-talkie. A script never gets a real one, there is no way to it; without this line there is none at all. `talker 0` to `talker 3` speak for ever, each with another pitch (in the ear: 110, 148, 198 and 265 Hz); also `silence fan breath keys none slow gone` (`gone`: it breaks after three seconds). Then `hold radio`, `release radio`, `press radio` (a tap: the line stays open until the next one). |
| `set mute 1` / `set unmute 1` | Mutes a player, as a click on his walkie-talkie does. |
| `assert money >= 500` | Fails the script when it is not true. |
| `print wave alive money` | Writes values to the log. |
| `watch Kill Explosion` / `watch off` | Writes these events of `enum class Ev` to the log whenever they happen. |
| `list enemies` / `list markers [kind]` / `list shop` / `list aim` / `list memory [40]` | Who is alive and where; what the map offers; what the terminal in front of you sells; every collision box along your line of sight; what fills the video memory, the largest first (0: everything; after a `shot`, because before the first picture nothing is there). |

Actions for `press` and `hold`: `forward back left right sprint jump crouch fire aim reload weapon1 weapon2 weapon_next melee inspect frag smoke claymore medkit light
callin_q callin_e use ping ready scoreboard hints`, whatever `key_actions()` in `src/ui/settings.cpp` lists.

## Names for assert, print and wait until
Compare with `== != > < >= <=`. The right side is a number, a word or another name. Case and `_` do not matter for words. `error has "removed you"`: a piece of a longer text.

- Pause and what the host chooses: `still` (the world stands still because somebody has the menu open) `paused` (one bit for each player in the menu) `redeem` `two_kills` `down_pick`. With `set`: `drone_time` `dog_time` (minutes, 0 = no limit) `drone_tough` `dog_tough` `sentry_tough` `drone_aim` `dog_aim` `sentry_aim` `drone_power` `dog_power` `sentry_power` (0 to 3, 1 = normal) `most_turrets` `most_drones` `most_dogs` `most_grenades` `most_smokes` `most_claymores` (how many each player may have)
- Your helpers: `drones` `dogs` `turrets` (yours, alive) `helper_left` (seconds until its clock is over, 0 = no clock)
- Bombs: `beeping` (bodies whose bomb is running) `lamp` (1 = one of their lamps is lit right now) `locked` `diving` (kamikaze drones that have picked somebody, that are on their way) `maniacs` `pulls` (Maniacs alive, those with the cord in their hand)
- Grenades and smoke: `smokes` (in your pocket) `clouds` (smoke that stands) `stuck` (grenades that stick somewhere) `stuck_on` (of these, on an enemy). Scene for two: `two/bombs`
- Game: `phase` (Lobby Prep Fight Victory Defeat) `wave timer time tick over blackout flash_sale screen`
- Enemies: `enemies` (hostile and alive) `alive allies left to_spawn killed nearest` (meters) `count.Dog` (alive of one kind)
- You: `health shield plates plate_hp stamina drink flashlight money kills headshots downs second_wind stance act x y z yaw pitch speed eye grounded cart`
- Gun: `weapon weapon1 weapon2 slot ammo reserve tier attach ads frags claymores medkits callin1 callin2`
- Place: `zone light` (0 to 1) `circuit0` to `circuit3` (On Failing Off) `prompt use use_t`
- Things: `pickups placed carts projectiles players`
- Round a corner: `lean` (-1 left to 1 right) `friend_lean` (the same of the other player, as this copy sees it). Scene for two: `two/lean`.
- Walkie-talkie: `talk_here` (somebody is there to talk to) `talk_mine` (my voice goes out) `talk_open` (my line is open) `talk_who` (who is heard, a bit per player) `talk_muted talk_trouble talk_mics mic_open mic_opened` (how often) `talk_packets talk_sent` (bytes). What the ear gets from player 1: `heard_1` (seconds) `heard_now_1 heard_pitch_1` (Hz) `heard_loud_1` (dB) `heard_delay_1` (from mouth to ear, ms) `heard_sentences_1 heard_packets_1 heard_lost_1 heard_mended_1 heard_late_1 heard_wait_1 heard_level_1`
- `seen.Kill`: how often an event of `enum class Ev` (`src/game/sim.h`) happened since `load`
- Controller: `pad` (he has said yes) `pad_found` `pad_used` (touched last) `rumble` (the stronger motor right now, 0 to 1)
- After a picture: `gpu_ms cpu_ms vram_mb draws tris`

## Playing together: `tools/two.sh`

    tools/two.sh build/<role>/blackfriday                                           # every scene of tests/scripts/two that needs no graphics card, about a minute
    tools/two.sh build/<role>/blackfriday tests/scripts/two/aisle.txt               # with pictures of both players at the same moment: shots/two/aisle/
    tools/two.sh build/<role>/blackfriday my_scene.txt --delay 80 --loss 5          # a bad line
    tools/two.sh build/<role>/blackfriday my_scene.txt --homes normal,difficult     # two homes, each with its own Linux router and a firewall on the PC

It starts two to four real copies of the program on this PC, without a window and without sound. Each one has its own folder for its data, its own script and its own network
thread, and they find each other the way two PCs do, through stand-ins for the meeting points on the internet. All of it lives in a network of its own that disappears at the end:
nothing can leave this PC, and several runs at the same time do not hear each other. It goes through `gpu.sh` by itself when there are pictures.

**A scene** is a script in which a line may begin with the name of a player. Such a line is only for him, all other lines are for everybody. Who comes first in the file is the first player:

    # Sam and Alex say hello.
    options: --delay 60                        # options of its own, if it needs some. The first comment is printed with the result
    load store 7
    Sam:  host "Sam's store" "mop-bucket-27"
    Alex: join "Sam's store" "mop-bucket-27"
    wait until players == 2 30
    Sam:  start
    wait until phase == Prep 20
    Sam:  look at -23 1.4 20
    shot hello                                 # both, at the same moment: shots/two/<scene>/hello_Sam.png, hello_Alex.png, and hello.png with both
    meet later                                 # wait for each other, then write down what each of them sees

**What you get**: one line for each copy (checks, pictures, errors with file and line), and for every `meet` and every common picture a comparison of what the copies had on their screens: enemies, doors,
power, carts, things on the floor, money, health and pose of every player, the wave. Differences are listed. A few are not faults: a guest's own body is ahead of what the others see by the time on the way (60 ms at a sprint
are half a meter), and what changes in that very moment can differ: the pose at the beginning or end of a movement, a door that has just moved. The same line in two comparisons right after each other is a fault. Copies in different rooms are not compared. Whoever goes on from a `meet` without waiting is a fault, too. Every scene ends with a line `ok` or `FAIL`. If something failed, scripts, logs and data folders stay in `build/two/<scene>.<number>`.

**A long run with pictures while others build**: the program refuses shaders of another build, and your build folder may change under it. Keep a copy and play that one: `cp -rp build/<role>/blackfriday build/<role>/shaders <folder>/` (with `-p`, the program compares the times of the files), then `BF_SHADERS=<folder>/shaders tools/two.sh <folder>/blackfriday ...`.

| Option | |
|---|---|
| `--delay 30` `--jitter 4` `--loss 1` | The line between any two players: milliseconds one way, how much that varies, percent of lost packets. These are the values without the option. |
| `--homes normal,upnp` | One word for each player: the router of his home. `normal upnp nat-pmp open difficult diff+upnp provider public` (what they mean: `tests/net/lab.py`), or `same` = in the home of the first one. |
| `--rate 20` | What each line carries, in Mbit/s. Without it as much as this PC can. |
| `--own Alex=<program or folder>` | Alex plays with another program, or out of a finished game folder: he gets a copy of it, and at the end it is compared byte by byte. See "Two versions" below. |
| `--set preset=high` `--size 1920x1080` `--out folder` | For the pictures. |
| `--fresh` | The first evening: no copy is told what its player is called, so the Host and Join screens ask for a name. |
| `--leftovers` | Half-written notes lie where the copies meet, as if one had died while writing. Nobody may take them for a player (scene `meet`). |
| `--limit 150` `--jobs 3` `--log` `--keep` | Seconds until it gives up; scenes at the same time; print the logs; keep the folder also when all is well. |

| Command | What it does |
|---|---|
| `host "Sam's store" "mop-bucket-27"` / `host "Night shift" public` | Opens a room, as the button on the screen does. The host is in the lobby at once. |
| `join "Sam's store" "mop-bucket-27"` / `join "Night shift" public` | Joins by name. Waits until he is in (60 s) and fails with the text of the screen if he does not get in. |
| `join listed "Night shift" ["<password>"]` | Waits until the room is in the list of open rooms and clicks it. |
| `join address 192.168.1.5 ["<password>"]` | By address. `host` and `join` take `wait 20` at the end; `wait 0` = go on at once, for scenes in which it should fail. |
| `leave` / `kick 1` | Leaves the game (the host closes it) / the host removes a player. |
| `player 1 give bulk_buy grip` | The host does something for another player: `give`, `money`, `teleport`, `drop`, `kill me`. |
| `drop doorbuster [ahead 2 \| at x y z]` | A gun on the floor. |
| `shot name together [1]` / `meet name [1]` | At the same moment of the match, that many seconds after the last one has arrived. `meet name 0` only waits. Each word once per scene. In a scene, a `shot` for everybody is always `together`, and `two.sh` adds the word for the meeting (`shot folder/name_Sam together 1 name`), because a player can change his name on the way. |
| `update yes` / `update no` | The buttons of the page "“Sam” has a newer version of the game": **Get it** and **Not now**, later **Cancel** and **Try again**. |
| `update restart` / `update back` | When the new version lies ready: this program ends and the new one starts in its place. The lines behind it are for the new version: begin with `load store 7`; `update back` then goes into the room of before. (Outside of a scene: `update restart <script>`.) |
| `cut 5` | This player's line is dead for that long; the script goes on. |
| `asleep 25` | The lid of this player's laptop is closed for that long: the program stands still and so does its clock, everybody else goes on. Afterwards the line needs 2 more seconds. Only in lines with a name in front (`Alex: asleep 25`). Works with older versions of the game, too. |
| `crash 1` | The copy dies without a goodbye, like a power cut, and starts again after that many seconds with the rest of its lines (begin with `load store 7`). |

Only the host has `start give money wave spawn explode friend door blackout kill god player drop kick`: the rules are his. A guest moves, looks, shoots and presses keys. His head turns in his own script, not with `player 1 look`.
The copies play with the data that belongs to the program: `build/next/build/check/blackfriday` with `build/next/data`, everything else with `data/`. A player who is down can call nothing in and throw nothing: `god all` protects everybody, not only the host.
After a `meet`, wait half a second before you change something: the others see it up to 0.1 s later. After `player 1 teleport ...`, let both `meet` before his own script does `look at ...`: until then he does not know that he stands somewhere else.
Before the host changes something that somebody else has just been asked about (next wave, `kill me`, `start`), put a `meet name 0` in between: on a slow line his change can be there before the other one has looked.
`{room}` and `{password}` in somebody's lines are what the first player has printed (`print room password`): he reads them to the others. A copy with such a line starts only when they are there, so nobody may `meet` it before.
Never put two players on the same spot. `teleport <marker> <distance>` keeps no distance from a door, a spawn or a cover: that marker is the spot itself.

More names for `assert`, `print` and `wait until`: `player1.money`, `player2.stance` ... (any name of the list above, about somebody else, as this copy sees him); `players me name there connected reviving revives bleed earned doors`;
`mode` (none solo host guest) `here` (in the lobby or the match) `room password rooms` (how many open rooms are in the list) `taken` (the room is open somewhere else already) `net_state` (idle starting hosting finding punching connected failed)
`path` (none local lan direct relay) `ping loss silent` (seconds without a word from the other side) `status news error no_retry` (what the screens say).

Scenes: `evening` (the whole way: both spellings, match, leave, come back with money and gun, lose, play again), `crash`, `asleep` (a laptop is closed in the middle of a wave and opened again), `goodbye` (the host closes), `removed`, `rooms` (the list, public and locked, the same room twice), `four`, `fight`,
`radio` (the walkie-talkie: key, tap, both at once, mute, switched off, no microphone, leaving with an open line, coming back), `radio_four` (four players), `radio_bad` and `radio_worse` (150 ms, 5 and 15 % lost), `radio_relay` (through a meeting point), `crowd` (24 enemies at once on a bad line, both fight and talk), `shared` (what a guest may do: shop, breaker, ping, call-in, being ready), `late` (a third one comes just when the others have lost), `floor` (leaving while down is no way to get up), `meet` (the meeting points themselves);
with pictures `radio_look` (who talks, on the screen and in the menu), `names` (the first evening: both are asked for their names, the password is forgotten, new names in the lobby), `first_evening` (from the first click to wave 4, about seven minutes), `aisle`, `flashlight`, `revive`, `moves` (every pose), `things` (down, gun on the floor, cart, enemies, blackout, door), `helicopters` (wave 10: both attack helicopters, men on ropes, one falls, its wreck), `machines` (a sentry gun, then the tank of wave 15: drives in, fires, bursts, its wreck), `out` (score, dead, watching, back), `won` (stay or leave as winners), `upstairs` (one on the ground, one on a walkway, then the other way round: what both maps and the marks show the host and his guest), `news` (messages on the screen), `screens*` (all menus with a real room).

By hand, without scenes: `blackfriday --host "Sam's store" --password mop-bucket-27`, `--host "Night shift" --public`, `--join "Sam's store" --password mop-bucket-27`, `--join 192.168.1.5`. Together with `--script`, every `load` opens that room or joins it.
A run without a window stays inside the home network. `--net` sets the stand-ins and a bad line, see `blackfriday --help`.

## Settings for `set` and `--set key=value`
Picture: `preset` (low medium high ultra) `size` (1920x1080) `rt` (off medium high) `scale` (0.5 to 1) `shadows volumetrics textures effects` (0 to 3) `motion_blur grain vsync brightness fov fps_cap exposure`.
Play: `sens ads_sens invert_y hold_ads hold_crouch auto_light hud_style` (corners line gun crosshair tags corner everything, or 0 to 6) `hud_scale hints show_fps subtitles crosshair master music sfx name radio radio_open radio_volume mic_gain mic hud_info aim_twice hold_sprint`. Controller: `pad_sens pad_sens_up pad_ads` (speed: sideways, up and down, while aiming) `pad_dead` (0.02 to 0.6) `pad_rumble` (0 to 1) `pad_help` (off light strong) `pad_invert pad_swap pad_layout` (0 to 2). Scripts and pictures only: `hud off`, `rain 0.8` (-1 = the game decides),
`outlines on` (every effect sprite, beam and moving lamp of the frame as a thin line on top of the picture: shows place, size and timing even where the renderer draws nothing yet).

### A map that somebody lacks: `tools/test_maps.py`

Every map but the store has a pack of its own, and a guest may not have it. Real programs in finished game folders play that, with a pack of 24 MB:

    tools/test_maps.py build/<role>                          # all scenes pack*.txt: two minutes
    tools/test_maps.py build/<role> pack_cut --log           # one of them, with everything the games say
    tools/test_maps.py build/<role> --game dist/BlackFriday  # the last look before a version is handed out: the finished game itself with its real map, and pictures of the whole way
    tools/test_maps.py build/<role> twenty                   # the game with its pictures goes to the next map and back twenty times: memory has to stay level (graphics card, one minute)

At the top of such a scene: `folders: Sam whole, Alex bare` (without the line Sam has the map and Alex has not; `other` = the same version from another packaging, its map has another check sum), `disk: Alex small` = no room for a map until he comes to `meet room`, `hurt: Sam map` = one byte of his map is wrong and his game does not know it, `hurt: Alex old` = he still has the map of another version.
`set map <id>` is a click on the page of the maps. `update yes` and `update no` are the buttons of the card, `update_title update_text update_line` what stands on it. Values: `map` (the loaded one), `map_number`, `wants_map` (what the host plays while we have another one, else -1), `map_step` (`none look offer get check ready failed`), `map_got map_bytes map_quiet map_wait`,
`coming` (host: who is connected and still loads the map), `ram_mb` and `vram_mb`.

### Two versions: `tools/test_update.py`

Whoever joins a private room of a newer version gets it from the host. Everything about it is tried with real programs in finished game folders of 60 MB, a third of it the same in both, signed with the key of the tests:

    tools/test_update.py build/<role>                        # all scenes update*.txt, twenty power cuts, and the same with the versions the players have had since 1.2: seven minutes
    tools/test_update.py build/<role> update_cut --log       # one of them, with everything the games say
    tools/test_update.py build/<role> kills --times 60       # the power goes out at a random moment between the click and the title screen of the new version
    tools/test_update.py build/<role> --old 1.2 --new dist/BlackFriday       # finished games instead: the last look before a version is handed out

Such a scene has three more lines at its top: `folders: Sam 1.3, Alex 1.2` says who plays from which version, `after: Alex 1.3` which one must lie in his folder at the end, whole and with nothing beside it, and
`disk: Alex full, Kim locked` gives Alex a disk without room (it is emptied when he comes to `meet room`) and Kim a folder that nobody may write to. `Sam 1.3!damaged` is a version of which one byte is wrong, `Sam 1.3!table` one whose pack says that all of it is old.
Values for `print`, `assert` and `wait until`: `version`; `update` (`none look offer get check ready failed`); `update_title update_text update_line`, what stands on the page (`assert update_title has "not enough room"`);
`update_got update_bytes` (what travels) `update_here` (what need not, because this computer has it) `update_quiet`; `giving`, the line that the host reads. Two programs that differ in nothing but the version: `tools/as_version.sh`. A finished folder out of a program: `tools/test_game.py`.
