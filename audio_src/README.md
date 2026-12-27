# Sound

Every sound in the game is made by the scripts in this folder. Nothing is recorded, downloaded or copied from anywhere.

| Where | What |
|---|---|
| `audio_src/` | the recipes: numpy and scipy programs that compute the sounds and write `data/snd/*.bfw` |
| `src/audio/` | the mixer behind `audio/audio.h`: places sounds in space, rooms, walls, limiter. Knows nothing about the game |
| `src/client/soundscape.cpp` | what you hear and when: game events, loops, weather, music, announcer. Never changes the game |
| `tests/test_audio.cpp` | the mixer, the rooms and the library, measured |
| `tests/test_client_audio.cpp` | whole scenes as a player hears them, from the real rules. The name starts with `test_client` because CMake picks the libraries by it |

## Making sounds
```
audio_src/run.sh make.py                    everything: 1507 files, some minutes with 4 workers (BF_JOBS=2 for fewer; next to other builders behind tools/room.sh 2)
audio_src/run.sh make.py guns ui            some groups: guns guns_more impacts foley upper launchers creatures voices machines vehicles tank doors ambience sky ui music
audio_src/run.sh make.py rifle_fire 'step_*'   single sounds
audio_src/run.sh make.py regain             only changed levels, a second: writes punch, lufs, pitch, vary_db and prio into the existing files
```
`run.sh` uses an existing Python environment and writes nothing into it; `BF_PYTHON` picks another one (needs numpy, scipy, numba and Pillow). Chance is seeded by the name and the number of the variant, so the same recipe always gives the same file, byte for byte.

A sound is a function with a decorator (`recipes.py`):
```python
@sound("door_bang", "doors", variants=4, punch=-10.5, pitch=.03, vary_db=.6, prio=205)
def door_bang(r, v):            # r: random generator, v: variant 0 to 3
    ...
    return x                    # mono (n) or stereo (n, 2), 48 kHz
```
It becomes `door_bang_0.bfw` to `door_bang_3.bfw`; the game asks for `door_bang` and gets them in turn. `synth.py` holds the tools (noise bands, resonating bodies, FM, filters, small rooms, loops). To add one: write the recipe, build it, look at it (below), add its name to `BF_SOUNDS` in `soundscape.cpp`.

### Levels
Decided **here** and nowhere else, by loudness and never by peak, as heard at the sound's near distance with all sliders at 1:
- `punch`: the loudest 50 ms, for everything short. Bare guns sit between -16 (machine pistol) and -6 (the heaviest sniper rifle), silenced ones 15 dB lower, explosions at the top, my own footsteps around -28, cloth at -35.
- `lufs`: the average, for loops and music.

`soundscape.cpp` only says how far something carries (`near_m`, `far_m`) and small differences between uses. If something is too loud everywhere, change it in the recipe and run `make.py regain`.

## The file format, .bfw
Exact layout: `src/audio/bfw.h` (reader) and `bfw.py` (writer); keep both in step. 64 bytes of header, then the samples, little-endian.
- Mono or stereo, 48 kHz, or 24 kHz (`half=True`) for long dark sounds with nothing above 10 kHz.
- Codec 0: 16-bit samples, for short, quiet or very tonal sounds (`pcm=True`). Codec 1: our own 4-bit ADPCM, a quarter of the size: independent pages of 512 frames, so a player can start and loop anywhere; 16 two-pole predictors chosen by clustering our own sounds.
- The header holds the play level, the random change of pitch and level per play, the priority, the loop points and a checksum. A damaged file is refused and the game goes on without it.
- `stream=True` (music, long beds): stays packed in memory and is unpacked while it plays.

1414 files, 69.5 MB. Limit in `test_audio`: 72 MB (the lead allows 80 with all sixteen new guns). The tails and the far sounds of all guns, and `explosion_far`, are stored at half rate: nothing in them lies above 8 kHz.

## Checking a sound without hearing it
```
audio_src/run.sh analyze.py sheet out.png door_bang rifle_fire      waveform, spectrogram, spectrum, loudness, crest factor
audio_src/run.sh analyze.py compare out.png rifle_fire rifle_fire_sup
audio_src/run.sh analyze.py table _fire                              one line of figures per file
audio_src/run.sh analyze.py seams                                    does a loop click where it starts over?
audio_src/run.sh analyze.py course music_fight                       loudness over time
BF_AUDIO_TMP=<folder> build/blast/test_client_audio wave8            writes wave8.wav and wave8.txt (what happened when) there
audio_src/run.sh analyze.py scene out.png <folder>/wave8.wav         loudness, spectrogram and events of a recorded match
tools/gpu.sh light audio_src/record_program.sh build/<role>/blackfriday out.wav     what the real program plays: title, Play Solo, walking, pause, quit
```
Nothing here opens a sound device or a window.

## The mixer
- The game and the sound device share a table of 224 slots without waiting for each other. The 48 most important voices are mixed: priority / 4 plus the level in dB decides (64 steps of priority are worth 16 dB). The others keep running silently and come back in the right place.
- Direction: equal-power panning, up to .65 ms between the ears, and the head takes away highs on the far side. Distance: full level up to `near_m`, silent at `far_m`, and air swallows highs on the way. `occlusion` 0 to 1 is a wall: mostly the highs go. `doppler` for things that fly past.
- Rooms: a network of 16 delay lines per room, two of them so that one can fade into the other. `audio_room(size, wetness, damping)`. In use: store hall 92 m / .52 / .60, dock 44 / .56 / .36, workshop 25 / .52 / .30, parking lot 135 / .17 / .88.
- Music and rain step back by up to 5.5 dB when the world is loud. A gentle compressor (2:1 from -13 dB) and a limiter with 2 ms of warning keep everything under -1 dB.
- `audio_duck()`: a blast next to you. Everything but the interface turns dull, with ringing ears.
- Volumes can be set before `audio_init()` and survive a restart of the sound device.

## Rules of the soundscape
- Rays for muffling start **at the source**. A box that contains the start of a ray is not hit, so a breaker panel, a drinks machine or a bell above a door is not muffled by the thing it sits in.
- A way over the shelves counts as half open. Between the parking lot and the store sound comes through the nearest open door, from the direction of that door.
- Enemies' steps, servos and cart wheels follow how things really move, not events. That is also why a second player, whose machine only has a mirror of the match, hears the same (`test_client_audio guest`: half a dB apart on average).
- You hear a helicopter before the rules announce it. `Ev::Heli` comes 7 s before the ropes; the soundscape reads the plan of the wave and lets a far rumble come closer from 12 s before that. An empty floor brings the next group early (`fight_tick()` in `src/game/waves.cpp`); the soundscape follows that rule (`wave_plan()`, `S.ahead`), and once the drop is next and at most two enemies are left, the helicopter already circles far away. On its way in it gets steadily louder: its two loops are crossfaded along a measured curve, only gusts of wind dip it by up to 4 dB while it is still far. A second `Ev::Heli` with `f` below 5 is the same machine, which flies on to another skylight because somebody stood under its ropes. Whoever changes these times in the rules, please change them in `wave_plan()` too.
- Behind the title screen rain, thunder and the helicopter are scenery (`MENU_WORLD`): at the default volumes the menu theme is 4.7 dB louder than all of them together.
- Lamps hum per zone with the real light level. A failing circuit flickers and buzzes, in a blackout everything electrical is silent, and a dead panel buzzes to lead the way to it.
- `crowd()` limits how many of the same sound may start at once. Many pellets are one hit, not twelve.

- What a version does not show yet (`weapon_ready()`, `machine_ready()`) has no sound in the game and its files are not in the package. With `BF_ALL_GUNS=1` everything can be heard; the test does that by itself.

## Guns: how they stay different
Each gun has a set of its own, found by the name in `WeaponDef::sound`: `_fire _fire_sup _tail _far _dry _mag_out _mag_in _bolt` (`PART[]` in `soundscape.cpp`). A new gun needs only its recipes and that name. What makes one gun differ from the next, in the order in which the ear notices it: how long and how deep the hall is, where the body of the shot lies (80 to 400 Hz), how sharp the first five milliseconds are, how loud it is, how its action sounds between the shots. `test_client_audio guns` records all of them through the mixer, one shot and one burst each, and prints loudness of attack, body and hall.
The Spin Cycle is one sound and not forty: `minigun_motor_loop` follows the barrels, `minigun_roar_loop` runs while rounds leave, `minigun_stop` ends it.

## The second level
`upper.py`: steps of six kinds of walkers (`Feet` in `soundscape.cpp`) on six floors (`Deck`): grating, tear plate, stair treads, carpet (so far only the sofa), plywood, vinyl tiles (the office); ladders; what falls on a grating. Whoever is overhead has no direction for two ears, so "above" is made with sound: a second layer (`over_*`) that only whoever stands below hears, bright where air comes through (6 to 10 kHz: the grating rattles, ceiling panels tremble), and never dampened by the floor he walks on. `test_client_audio upstairs` measures that brightness against the same walker on the ground floor.
`src/client/fx_grate.h` decides for picture and sound together whether a bullet meets a bar of a grating.

## Machines
`vehicles.py` and `tank.py` hold loops for engine, tracks, turret, rotor and barrels; `soundscape.cpp` crossfades them by what the machine really does (speed, turning, `EState`), so they need no events. A blast closes the ears of the player for a moment (`audio_duck()`): how loud it is can only be judged in the first .3 s.

## Tests
```
tools/make.sh build/<role> test_audio test_client_audio
tools/room.sh 1 build/<role>/test_audio [basics fades space crowded levels early rooms nonsense cost stress library damaged]
tools/room.sh 1 build/<role>/test_client_audio [guns hits silencer blackout helicopter doors panels lot hands newguns dying torch gunheli gunship blasts tank sentry upstairs ladder grates guest menu wave1 wave3 wave7 wave8 wave10 wave19]
```
Limits they hold: peak under -1 dB, no click above -75 dB, at most 48 voices, under 3 % of a core for the mixer, under .25 ms per frame for the soundscape, every name in `docs/ASSETS.md` present, library under 72 MB.
