# Playing together

One PC is the host and runs the match. Up to three others join, each from his own home: with the name and the password of the room, or with a click when the room is public. No account, no server of ours, no setting in the router. This file covers two modules: `src/net` (connection) and `src/game/replication*` (what travels over it). `net.h` and `replication.h` are the only headers other code needs.

Contents: [what is sent to whom](#what-is-sent-to-whom) | [the walkie-talkie](#the-walkie-talkie) | [what the password protects](#what-the-password-protects-and-what-not) | [how a join works](#how-a-join-works) | [when it fails](#when-it-fails) | [a newer version from the host](#a-newer-version-from-the-host) | [what must never change](#what-must-never-change) | [how the session drives it](#how-the-session-drives-it) | [how the match travels](#how-the-match-travels) | [files](#files) | [tests](#tests) | [known limits](#known-limits)

## What is sent to whom

Solo play sends nothing at all. Three things start the network, and each of them ends what it started: the **Join screen** as long as it is open (only the list of open rooms), **Open room**, and **Join** until the game is left.

| to | what | how often | what they can learn |
|---|---|---|---|
| **broker.hivemq.com:1883**, **broker.emqx.io:1883**, **test.mosquitto.org:1883** (TCP, MQTT 3.1.1), all three at once | A greeting with ten random letters as name, no user, no password. Then sealed notes: who and where we are (269 to 929 bytes), and for the public list 229 bytes. **Only if no direct way is found:** the match itself, in sealed packets | A sign of life every 25 s. Notes every 1.5 to 4 s while two players look for each other, every 2 s while a broken connection is repaired. The list: see below. As a relay at most 10 packets and 12 KB a second each way, plus a probe of 49 bytes every few seconds | The internet address, under which topic something was sent, when, and how much. The topic of a private room looks like `9f2c...e1/h`: it tells nothing about the room, but it stays the same as long as name and password do. The topic of the public list is the same in every copy of the game (`48ed43d5...b153/l`): the broker can tell that somebody at this address hosts a public room or looks at the list. If the people who run it have the game, they can also read which room it is |
| **stun.l.google.com:19302**, **stun.cloudflare.com:3478** (UDP). Not for the list | The standard question "which address do you see?": 20 bytes, 12 of them random | Again after .4, .8, 1.6 s and so on (at most every 10 s) until answered, then every 20 s; every 5 s while a connection is being made or repaired | The internet address of this home and one port |
| the name server set up on the PC | The five names above; for the list only the three brokers | Once each time, again after failures | That these names were looked up |
| the home router (UPnP, NAT-PMP). Not for the list | "Send UDP port 27500 to this PC", labelled `udp session`, for one hour, renewed after half an hour, removed at the end and after a failure (a router that only knows permanent entries keeps it until then). If the port is taken: "whose is it?" An old entry that leads to this PC is replaced, somebody else's stays and we take another number. All of it once more when the line was dead or the provider has given us a new address | The host always; a joining PC only when it is not connected directly after 1.5 s | Stays in the house |
| everybody in the home network (239.255.255.250:1900 and broadcast to port 27500) | "Which rooms are open here?" and the answers; and the sealed notes of a join | The question four times in the first two seconds, then every 2.5 s while the Join screen is open; a joining PC knocks about once a second until it is in | See [your own home](#your-own-home) |
| the other players | Everything about the match, encrypted, and who and where we are; while a player talks on [the walkie-talkie](#the-walkie-talkie), his voice | | See the next sections |
| a guest with an older version, after he has clicked **Get it** | The files of the game that he lacks, encrypted, straight from PC to PC, never through a broker | As fast as the line allows; beside a match at most six tenths of it | [A newer version from the host](#a-newer-version-from-the-host) |

There is no other outside contact. The name of the PC, of its user or of a folder is never sent, and nothing that anybody can read on the way names the game. The player name is the one the player has typed, "Player" until then: the pages Host co-op and Join co-op ask for it as long as there is none, and it can be changed in the settings at any time, also in the lobby and during a match. A name that changes while a room is open goes to the host over the connection of the game, and from him to the others; see `net_rename()`.

### A public room

The host tells the three brokers about it in a note that **every copy of the game can read**, and so can anybody who takes the key out of it. In it:

- the name of the room and the player name of the host,
- how many players are in, how many places there are, the wave (0 = in the lobby),
- the version of the game,
- 40 random bits, new every time a room is opened, from which the keys of this room follow; a number for the room, and a check sum that lets nobody but the host take it off the list.

**No address is in it**, no other player's name and nothing that is the same the next evening, apart from the two names. It is sent when the room opens, then every 13 to 17 s, within half a second when somebody opens the list, and when players or wave change, but never twice within 3 s. A last one says that the room has closed. Whoever does not hear from a room for 40 s takes it off his list.

**Whoever clicks on the room** gets the host's sealed answer: his internet address (IPv4, IPv6 if there is one, the port the router opened), what kind of router he has, his player name and a random number that marks his copy of the game in this room. The host learns the same about him. It is the address that every web page sees as well; it leads to the router and gives away the provider and roughly the region. The addresses inside the home (192.168...) are left out, unless the other one shows the same internet address as we do: then he is most likely in the same home and needs them. He could pretend that; what he gets then is of no use outside the house.

The host's PC answers everybody who knocks. So a stranger who has the game can learn the internet address without ever appearing as a player. **Whoever does not want that opens a room with a password.**

**Whoever only looks at the list** sends a question that holds nothing but a random number. On the internet no host learns who looks, only the brokers see that this address does. In your own home the hosts see the home address of the PC that asks, because they answer it.

### A private room

It is not on the list, and nobody on the internet gets to know that it exists. The host waits at the brokers under a topic that follows from name and password. Whoever knows both finds him there, and both swap sealed notes: player name, the number of the copy, internet and home addresses, kind of router, the version of the game and whether it can be handed on, and the name and the password in the host's spelling. When the room opens, the PC asks three times at each broker, on the same topic, whether it is open somewhere else already. After that it is silent there until somebody knocks.

### Your own home

At home the list needs no internet: the Join screen asks around, and every host answers. For a private room, too, with name, host, players and wave, but without the random bits and with a lock. **So everybody in the same network who has the game sees that the room is there, and what it is called.** At home that is what you want. In a dormitory or a cafe, strangers can see it as well; to get in they need the password. Questions from outside the home network are not answered, and on a network card with a public internet address nobody is asked.

### Who you are

A random number is made once and kept in `user_dir()/net_id`. It is never sent. From it and from the keys of the room a key pair is calculated, another one in every room. The others get its public half: the host recognises somebody who comes back to the same room (he gets his place, money and guns again), but nobody can tell that two players in two different rooms are the same person. Deleting the file is harmless. The secret half goes into the keys of the connection. So nobody can come in as somebody else, take his place and his money or throw him out, not even in a public room, where everybody can read the public half.

### The walkie-talkie

**Nobody's microphone is opened unless he presses the talk key himself**, in a room with somebody else in it. Until then the game only knows that there are microphones. It is closed again when he leaves, when he is alone, when the last friend goes, and when he switches the walkie-talkie off in the settings, and stays closed until he presses the key again. Between two presses in the same room it stays open, so that the first word is not lost, but nothing of it leaves the program: the voice goes out only while he holds the key, or after a short tap, which leaves the line open until the next tap (the lamp under the crosshair burns as long as it is open). The one exception is "Hear yourself" in the settings: it opens the microphone as long as it is switched on there, also when he plays alone, and what it hears goes to his own ears only.

The voice travels like the rest of the match: encrypted, to the players in this room and to nobody else, through the host. Through a relay it is one voice at a time. Nothing is recorded, nothing is stored, and neither the sound nor the name of a microphone gets into `log.txt`. Anybody can be muted in the score list; his packets are then thrown away unheard.

`src/voice/voice.h` is the only way in, `src/platform/mic.cpp` the only code that can open a microphone, and `run_window()` in `src/main.cpp` the only place that hands it to the game: scripts, tests and runs without a window have made-up microphones. `test_voice private sources` proves all of this.

### What strangers send us

It can put a line into the list and nothing more. Notes that are broken, too long or not sealed properly are dropped. Names are cut short (a room after 24 letters, a player after 23 bytes) and lose control characters, invisible ones and marks that turn the direction of writing. At most 64 rooms are kept, at most 3 of one sender or one kind of name ("Buy 1", "Buy 2"...), rooms of the own home first. Nobody can change or remove somebody else's room. The PC connects to a room only after a click, never because of a note. A sentence that a stranger's PC sends is shown as his: `“Sam” says: “...”`. If somebody floods the question topic of a broker (more than 400 in ten seconds), a host stops listening to it there; his room stays on the list through its regular notes.

### Old notes

A broker may deliver a note twice, and whoever listens there can write notes down and send them once more, on the same evening or on another one, without being able to read them. That has no effect: every opening of a room and every attempt to join has a new random number, and a note counts only when the number of the one it is meant for is in it. Two notes cannot have it yet:

- **The first Hello of a guest.** He does not know the host's number. As long as at most two others are waiting in the same state, he gets a place at once, which makes joining quick. Otherwise the host answers `Again` and keeps nothing, the guest says his Hello with the number in it, and that costs one more trip. A place of the first kind is given up after 8 s without a word, is not shown to the host as "is joining", never takes a place away from anybody and can be taken by somebody who is certainly here.
- **The question of a new host** whether the room is open already, see below.

Whoever has left is remembered by his number until the room closes: his notes do not bring him back as a ghost. If the host had to give the place of a guest away while he was still on the way in, his next answer has new keys and a higher number in it, and the guest starts again by himself.

## What the password protects, and what not

Name and password together go through scrypt (128 MB, .2 s on this PC when it has nothing else to do, .6 s when it is busy) and give the topic, the key for the notes and a secret that is mixed into every connection. Capitals, spaces, dashes, underscores and apostrophes do not matter. Without both, nobody finds the room, reads a note or gets in.

**A password is weaker than a long random key, and that matters in one case.** The topic follows from name and password. Whoever runs a broker, or listens to everything that passes there, or sits in the same home network, can write our notes down and try passwords at home, as long as he likes. Each try costs him the .2 to .6 s on one core. The name helps little: "Sam's store" is easy to guess.

| password | possibilities | all of them on one core at .5 s | on 300 rented cores |
|---|---|---|---|
| made by the game, `mop-bucket-27` | 1024 x 1023 x 88 = 92 million | a year and a half | two days |
| six digits | 1 million | six days | half an hour |
| four digits, a first name, a year | 10000 or fewer | an hour and a half | seconds |

On average he needs half of that. Somebody who finds it can

- read the notes he has written down: player names, internet and home addresses,
- knock and join while the room is open. Everybody in the room reads `“Alex” joined.` and sees him in the list of players, and the host can remove him, which keeps that copy of the game out until the room closes,
- pose as the host towards somebody who joins later.

He can **not** read a match, neither one that is over nor one he only listens to: each connection makes a fresh X25519 key pair on both sides. Packets are sealed with ChaCha20-Poly1305 and numbered; one that is not genuine or comes a second time is dropped before anything in it is looked at.

What follows for the player: take the password that the game suggests, and another one when somebody should no longer come in. A short or very common one is allowed, the screen says that it is easy to guess.

**A public room** has no secret: its keys are in the note that everybody can read. The match is encrypted there as well, against listeners. It is no protection against somebody who has the game and pretends to be that room. The host can remove players, but anybody can come back with a new `net_id`.

## How a join works

1. **Finding the room.** With name and password: both PCs turn them into the same keys and look in the home network and at the brokers at the same time. From the list: the keys follow from the random bits in the note. A public room by its name ("Recent rooms", "Join again"): the list is searched for it first, and the very room we were in comes before another one of the same name. An address: that PC is asked which room it has.
2. Both ask the address servers how they look from outside. Two answers with the same port mean an *easy* router (it shows everybody the same port), different ports a *difficult* one.
3. They swap sealed lists of addresses: home, internet, IPv6, the port the router opened.
4. Both send small probes to all addresses of the other, at once. The first ones open the own router, the next get through. The best way wins: home network before internet before relay, then the shorter time. A better way found later is taken in the middle of the match.
5. One difficult router: that side opens 256 ports towards the other, who tries ports until one fits (connected after 3 s on average and 9 s at worst in 150 tries). Two difficult ones that count their ports up are met by prediction.
6. If nothing works after 6 s (9 s when one router is difficult, 4 s when both are and neither has opened a port), the match runs through the brokers, on the quickest of the three. Both sides count what gets lost on the way: a relay that swallows messages is left for another one after two or three seconds. It feels a little slower: 10 instead of 25 snapshots a second. The search for a direct way goes on quietly.

A connection that is silent for 2.5 s is repaired by itself (new addresses, new probes, relay if need be; a changed Wi-Fi or a restarted router is no reason to lose the match). After 20 s the player counts as gone. He can join the same room again and has his money, guns and kills back. If the whole line of the host was dead, his PC is back at the brokers at most ten seconds after the line is, and has asked his router once more for the port: only then can the others find him again.

**Both press Host with the same name and password.** A new host asks first whether the room is open somewhere else: at home at once, at each broker as soon as it answers, for 2.5 s. The state is `Hosting` from the start and the lobby can be used; whoever knocks in that time is let in at its end. If two hosts meet, the one with the smaller random number decides for both, so they always agree: whoever has guests stays, then whoever opened more than two seconds earlier, then the one who decides. The other one gets "This room is already open." and `net_room_taken()`. If both have guests already, both rooms go on. This works by a number that is new for every opening, so two copies with the same `net_id` (a copied user folder) notice each other, too. A new host that would have to give way first asks the other one back, up to five times: a question from another evening may come once more, and nobody answers that.

**The firewall of Omarchy** (ufw) refuses everything that was not asked for. That is no problem: both sides send first. In the home network the game uses the UPnP group address, which this firewall lets through; that is how lists, joins and typed addresses work at home. Only somebody who types an **internet address** needs a port that is open in the host's router and firewall (`sudo ufw allow 27500/udp`).

## When it fails

`net_status_text()` always holds one sentence for the player. The last ones:

| text | reason |
|---|---|
| No open room with this name and password. Check both with the host, and that the room is still open. | nobody answers, 20 s after the first broker was reached. After 6 s the text asks already whether both are right |
| That password does not open “Sam's store”. Check it with the host. | the room is there in the home network, but does not answer to this password for 5 s. On the internet nobody can tell a wrong password from a room that is not open: that is what keeps it private |
| This room has a password. Type it as well. | an address without a password, a lock clicked without one, or only the name of a room at home that has one |
| No public room with this name is open. If it has a password, type that, too. Otherwise check the name with the host. | a name without a password, and no public room of this name on the list for 20 s. The Join screen says the first half at once when `net_rooms_text()` is empty, because the list is complete then |
| The host of this room does not answer. Perhaps the room has just been closed. | the line in the list was old |
| The host has just closed this room. | he closed it while we were on the way in |
| The host of this room does not answer any more. Perhaps the room has just been closed. | we had found him, and then heard nothing for 20 s: his PC or his line is dead |
| This room is full. / The host removed you from this room. | |
| This room is already open. | hosting: see above. Whoever was about to join the one that gives way reads "This room is open on another computer. Join it once more." |
| The two copies of the game are different versions. Give both players the same one. | `NET_PROTOCOL` or `NetConfig::build` (made of `rep_layout()` **and** `VERSION`, `match_number()` in `src/main.cpp`) differs. The list shows such rooms with `other_version`. Since 1.2 every note also carries the version itself (`NetConfig::version`), so this sentence only stays for a copy that does not say which one it is (1.1). Otherwise `net_other()` knows more, and the player reads which one is newer and what to do (`version_text()` in `src/session/update.cpp`), or is asked whether he wants to have it: [a newer version from the host](#a-newer-version-from-the-host). If one side does not know its build, it is noticed one step later: "The host has a different version of the game. Both PCs need the same one." (`RepClient::error`, `RepHost::error`) |
| The meeting points on the internet do not answer. Some networks block them. ... | all three brokers silent for 40 s, but the internet works |
| No internet connection, and no such room in your home network. ... | neither address servers nor brokers answer |
| Found the game of “Sam”, but no way through the two routers, and the relays do not answer. ... | his notes arrive, but nothing else does, for 45 s |
| No answer from 192.168.1.5. Check the address, and that the other player's room is open. ... | typed address, 10 s |
| The connection to “Sam” was lost. Join the same room again to go on. | 20 s of silence |
| Your connection was gone for too long. Join the same room again to go on. | the same seen from the other end: the host had given up, then the guest's line came back |

`net_rooms_text()` says why the list may still miss something: "Looking for open rooms...", "The list on the internet does not answer. Only rooms in your home network are shown." or "There are more rooms than this list shows. Type the name of yours to find it." (64 rooms, or more than three of one kind). It is empty only when the list is complete: a room that is not on it then is not open to all. `net_diagnosis()` gives one line for the log: both routers, meeting points, way in use, time.

## A newer version from the host

Two copies with different versions never play together (`NetConfig::build`). But whoever joins a **private** room of a newer version is asked whether he wants to have it from the host, sees a bar, and is back in the same room a moment later. The page and its sentences are in `src/session/update.*` and `src/ui/menu_update.cpp`, everything about files in `src/session/install.*`. This is the part of the network:

1. The guest knocks as always. The host refuses, and his note says "1.3" and "I can hand it on" (`NOTE_GIVES`). A public room says both in its note on the list already, so nobody has to knock there. `net_other()` tells the game.
2. The guest comes back as a **visitor** (`net_visit()`, a Hello with `NOTE_VISIT`). The host keeps visitors at a desk of their own with two places: no slot, no name in the lobby, not a word of theirs reaches the match, and nothing of the match reaches them. A third one reads "Two players are getting this version right now. Try again in a moment." One's own place of before is free again at once; the place of somebody who has been silent for more than 5 s goes to whoever knocks.
3. He asks for the list (`WORD_LIST`) and gets `blackfriday.list` as it lies beside the host's game. **It counts only with the maker's signature** (`sign.h`), and only when its version is newer than his own. Beside that he measures the line for half a second, so that the question can say how long it will take. From 1.5 on he also asks for the first pieces of a new pack, its table of contents: it has a check sum for every file in it (`:sums`, `tools/bfpack.py`), and what stands in his own packs already need not travel. These pieces stay in memory; no file is made before the click, and the host shows no line yet (percent 255).
4. After the click he asks for the pieces that he lacks (`haul.*`): the program, and of `blackfriday_update.pak` whatever is new in it (251 MB instead of 562 from the data of 1.3 to that of 1.4); the big file only when his is another one. The table is a hint and no more: a pack without one, or with a wrong one, travels whole, and when the finished file does not fit its signed check sum, the pieces that were left out are fetched, too. The guest pulls, so nothing arrives that he has not asked for, a dead line costs what was in the air, and the host has nothing to remember. He finds out by himself how fast he can ask: nine tenths of what the line carries, six tenths while a match runs at the host's. Snapshots and voices go first.
5. Every file is read back from the disk and compared with its check sum in the signed list, the new program has to say its version, and then the two folders change places. See `install.h`.

A line that dies is looked for as in a match, and it goes on where it was. The host waits 20 s for a silent visitor and never hangs up on him, because 1.2 takes a goodbye for "the room has been closed". Never through a relay: at 12 KB a second it would take hours, the guest reads that and what to do.

**What a stranger can do with it: little.** Since 2.1 a public room hands out its version and its maps as well (before, a friend with an older copy stood in front of the door and could not get in). The guest is safe because only a list with the maker's signature is taken, never an older version, and every file has to match it. The host is safe because there are only a few places at the desk, all of them share one pace, much less of it beside a match, and somebody who was removed gets nothing. In a private room name and password are known to both. Even somebody who finds out the password and pretends to be the host has no list with our signature, and without one not a single file is made. Names of files never come from the network at all: the list knows eight fixed ones, a piece only says "file number 2 of that list".

## A map from the host

The store lies in the pack of the game. Every other map has a pack of its own, which may be missing. Its number travels at the end of the note for the list of rooms (`RoomNote::map`, older versions stop before it) and in the welcome of the host (`src/game/replication_match.cpp`), so a guest knows which one is played before he sees anything of the match.

1. He stays connected as a player who is not ready yet. Whoever has the map loads it and says so (`session_map()`); the same happens when the host changes the map in the lobby.
2. Whoever lacks it comes a second time, on a line of its own beside the first, as a **visitor with our own version** (`net_here()`, `net_visit()`). To him the word for the list (2) brings the packs that this host can give, one line each: number, bytes, SHA-256 (`HaulSource::maps()`). An older visitor hears the list of the game as before.
3. **No signature is needed**: the card of every map lies in the signed pack of the game and names size and check sum of its pack. The guest compares the line with his own card before he asks for anything, and the finished file once more, read back from the disk.
4. After the click the pieces come as for a new version. The file number is 16 + the number of the map (`MAP_FILE`). What has arrived stays when the line breaks, when he says "Cancel" or when the host goes on to another map, until the game ends.
5. The file gets its place (`user_dir()/maps/<id>.pak`), `vfs_mount()` adds it to the files of the game, and he is in the room. No restart.

Private rooms only, two guests at a time (the third one asks again every two seconds by himself and reads that he is next), never through a relay. Files, page and sentences: `src/session/map_pack.*`.

## What must never change

1.1 and 1.2 are with the players. What they send and what they understand is settled for good, and a newer version reaches somebody with 1.2 only as long as the two get along up to the last file. So every later version keeps, byte for byte:

| what | where | since |
|---|---|---|
| name and password to topic, key and secret; the names of the topics; port 27500 and the group address of the home network | `room.cpp`, `node.cpp`, `os.h` | 1.1 |
| the sealed notes: all fields up to `flags` in their order, the seven kinds, the four sizes | `wire.*` | 1.1, version and flags since 1.2 |
| of every note, whatever `NET_PROTOCOL` says: kind, protocol, from, to, text | `wire.cpp`, first line of `signal_parse()` | 1.1 |
| the lines of the list of rooms up to the version, and how their number is made | `list.cpp` | 1.1 |
| how two keys become a connection, the packets, the frames `0x10` to `0x13`, `0x20`, `0x21`, `0x30`, `0x40`, the probes | `link.*`, `Node::probe()` | 1.1 |
| the visitor: `NOTE_VISIT`, `NOTE_GIVES`, `NOTE_TAKES`, the words 1 to 4, questions and pieces of files | `wire.h`, `haul.*` | 1.2 |
| the numbers of the maps (0 store, 1 carrier, 2 carnival, 3 silo, 4 mall) in the list of rooms, and 16 + number for their packs | `data/map/*_card.json`, `haul.h` | with the first version that has maps |
| `blackfriday.list`: its form, the eight names, at most 2048 bytes and 4 GB, the maker's key | `sign.*`, `tools/sign_list.sh` | 1.2 |
| `blackfriday --version` says `Black Friday <version>` and ends with 0; `play.sh` hands its options on to the game; the option `--rejoin` and the file `rejoin`; `--put-back`; the marks `.first_start` and `.replaced` in the folders `.<name>.new` and `.<name>.old` beside the game | `main.cpp`, `tools/release/play.sh`, `src/session/install.*`, `update.cpp` | 1.2 |

How to add something: at the end of a note (the older reader stops before it), as a new flag, a new word or a new kind of question. What the other side does not know is passed over in a note and among the words and questions of a visitor. **It is not passed over in a packet**: a kind of frame that 1.2 does not know breaks its connection, so a new one goes only to players, who have the same version anyway. A new file of the game goes into a pack, never into the list: 1.2 refuses a list with a ninth name, and nobody with 1.2 would ever get a newer version again.

`:sums` in a pack is not in the table, because nothing breaks without it. But a pack that lacks it, or has it in another form, travels whole to everybody: 32 bytes for every entry that has bytes in the pack, in the order of the entries, all of it within the first 16 MB (`PackHeads::table()`, `tests/test_session_install.cpp` part `parts` has a pack written down byte for byte).

If something in the table has to change all the same, `NET_PROTOCOL` goes up. Then the older ones read "The two copies of the game are different versions. Give both players the same one.", and that version has to be carried over by hand.

`test_net_frozen` watches over it. It reads what the finished games 1.1 and 1.2 really said (`tests/net/frozen_1_2.h`), and it listens to a host of today with a reader that was written down on the day 1.2 went out. `tools/test_update.py build/<you> old` lets the programs of 1.2 and 1.3 themselves (`tests/net/old/`) get today's version from today's host. The program of every version that is handed out is put beside these, its recordings only when it can do something new here.

## How the session drives it

`src/session/session.cpp` does all of this for the game; `side()` in `tests/test_session_pair.cpp` is the shortest complete example that runs. With no guests `RepHost` is exactly a solo game.

```cpp
NetConfig c; c.player_name = "Sam"; c.build = match_number(); c.version = VERSION;      // as in main.cpp. build: two copies with different rules or messages notice it before they connect. version: what players read about it
net_host(c, {"Sam's store", net_password_make()});                            // or {"Sam's store", "", true}: public. false: net_status_text() says why
net_join(c, {"sams store", "MOP BUCKET 27"});                                  // typed, pasted (net_room_parse) or remembered
net_rooms_watch(true, c);                                                      // every frame while the Join screen is open, then once with false
for (const NetRoomInfo& r : net_rooms()) ...; net_join(c, r.id, password);     // password only if r.locked
net_room_note(players, wave);                                                  // host, every frame: what the list shows
if (net_room_taken()) ...; net_join(c, net_room());                            // "This room is already open. Join it?"
net_rename(-1, "Samuel"); net_rename(slot, "Alex");                            // somebody has another name now
```

What is easy to get wrong:

- **Tick the lobby too.** Without `rh.tick()` no guest ever appears in it. `rh.ready(slot)` = his game is there and his body stands in the lobby.
- **A new name** belongs to the match and to the network. A guest: `rc.rename()`; the host reads it with `rh.asked_name(slot)`, cleans it like a name on joining, writes it into `Player::name`, tells the guests' roster (`rh.rename()`) and the network (`net_rename()`: its sentences, and for the host's own name the list of open rooms, where his old line closes and a new one appears). `session_rename()` does all of that.
- `begin()` belongs after every `sim_init()`, and then everybody has to `join()` again. A second match in the same session needs only `rh.start()`.
- `me` is 0 on the host and `rc.me()` on a guest, valid once `rc.ready()`. `rc.take()` fills the `Sim` it is given; always hand over the same one.
- `NetEvent::time` and not the current time goes into `take()`. It is when the message came in, so a PC that hung for a moment does not take its own pause for a bad line.
- Collect `sim.events` after every tick, not after every frame.
- The network has its own thread. A frame that takes a second loses no connection. No call of `net.h` waits; only `net_shutdown()` at the end of the program does, for the goodbyes (.6 s at most).
- `net_room()` is still there after a failure, for "Join again", until `net_close()`. On a guest it shows name and password the way the host wrote them.
- `Sim::tick` of a guest goes up by one per tick like everywhere. Things on it are shown .10 to .16 s after they happened (.26 s through a relay).
- A guest's `Sim` has no `nav`: he needs none. A scripted player does: `sim.nav = std::make_shared<NavGrid>(); sim.nav->build(map);`
- `Player::connected` is false after 1.5 s without news from him. HUD and lobby show that already.
- Somebody who comes late gets `min($4000, $500 + $300 x (wave - 1))` and plays at once. Somebody who comes back has what he had; if he left lying on the floor, he waits for the next break.

## How the match travels

**Host to guest, 25 times a second** (10 through a relay): the whole world as small whole numbers, but only the columns that differ from the newest state this guest is known to have. A lost snapshot costs nothing, the next one simply starts from an older state. Each one stays under 1100 bytes so that it fits into one packet; only the very first is larger. Players, wave, power, doors and call-ins always go along. If there is not enough room for the rest, whoever is near, in view, new or dying goes first; the others wait and get more urgent every time. Usual size: 25 to 60 bytes.

**Guest to host, 30 times a second:** where he is, where he looks, what his hands do, rounds in his guns. Reliably and in order: hits, purchases and other deeds.

**Events** (`Sim::events`) go along with the tick they belong to and are shown when the picture gets there. Those that matter (kills, power, doors, waves) are resent until they arrive; steps and bullet marks are not. The answer to something I did myself is shown the moment it comes.

**Voices** (`net_voice()`, `src/voice`): 25 packets a second of 88 bytes speech, 4 bytes head and 36 bytes that repeat the packet before in a coarser form, so that a single lost packet is mended: 3.2 KB a second with everything. They wait for nothing and hold up nothing: a voice rides in what a snapshot leaves of its packet, and travels alone only when the line has room. The host writes in whose voice it is and passes it on, at most 4 KB a second from each player. Through a relay it is one voice at a time, without the second copy and with 52 bytes of speech, and a snapshot leaves 140 bytes for it.

**Who owns what** in a `Player`:

| the host | the player's own PC |
|---|---|
| health, plates, bleeding, being helped up, spawn protection | place, speed, view, stance, eye height |
| money, kills and all other counts | stamina, aiming, recoil, what the hands do and how far |
| which guns, tier, attachments; medkits, grenades, claymores, call-ins | which of the two is in the hand, rounds used, chambered |
| the cart he pushes, ready, connected | flashlight, marker, what he holds F on |

The host changes guns or place by raising `loadout_seq` or `spawn_seq`. The guest takes that over and adds the rounds he fired in the meantime, so buying ammo with the finger on the trigger gives the right number on both sides.

**No waiting for the own hands.** The guest's own body runs through the same `player_tick()` as in a solo game. His shots hit what he sees; the host checks each hit against what is possible. Grenades and bolts leave his hand at once and are swapped for the host's, a cart he holds is where his hands are, a door he leans on opens at once.

**Time.** Messages arrive unevenly, `Playout` turns that into an even clock: late enough that the next state is nearly always there, never backwards. If one of the PCs hung for a moment, the distance is the usual one again a second or two later.

**Untrusted.** Every message is checked before it is used: lengths, kinds, numbers that point into tables, NaN. What a guest asks for goes through the same rules as in a solo game (`sim_request`, `sim_apply_claims`), which trust nothing. Holding F names the thing on the floor by its number and not only by its place in the list, which may hold something else by the time the host hears of it. A snapshot also carries 16 bits of check sum over the whole resulting world: if the two sides ever disagree, the guest notices and leaves it out.

To send something new:
- a **column**: add it to the enum in `replication_rows.h`, describe it in the table in `replication_rows.cpp`, fill it in `world_pack()`, read it in the `..._from()` function. A column without a description does not compile; one that is not read makes `test_session_replication` fail.
- an **event or a request**: add it at the end of the enum in `sim.h`. It travels by itself. For an event look at the four short switches in `replication.cpp` (`event_matters`, `event_from_guest`, `event_at_once`, `event_ok`): numbers in it that point into a table must be checked in the last one.
- Both change `rep_layout()`, so two different builds refuse to play together instead of showing nonsense. Two different `VERSION`s refuse each other in any case, because the rules may differ where the messages do not.

## Files

| file | what is in it |
|---|---|
| `net.cpp` | `net.h`: the connection on its own thread, the list on another |
| `node.*` | the whole logic of connecting, repairing, giving places, kicking |
| `node_room.cpp` | opening and finding a room, "already open", our line in the list; nearly every text |
| `list.*` | the notes of the public list and of the home network, and the list behind the Join screen |
| `room.*` | names and passwords: cleaning, comparing, checking, the line for the clipboard; the keys that follow from them |
| `words.cpp` | the 1024 words of the suggested passwords, and by which rules they were picked |
| `link.*` | encrypted packets of at most 1200 bytes: acks, resending, order, large messages, pace |
| `wire.*` | STUN and the sealed notes between two players |
| `visit.*` | a visitor at the host's desk, and the host's side: a connection of its own beside the match |
| `haul.*` | the pieces of the files: how the guest asks, how the host sends, how fast |
| `sign.*` | `blackfriday.list`: reading it, checking the maker's signature, comparing versions and folders |
| `crypto.*` | SHA-256, SHA-512, HMAC, HKDF, PBKDF2, scrypt, ChaCha20-Poly1305, X25519, Ed25519 |
| `mqtt.*`, `portmap.*` | the small MQTT client; UPnP and NAT-PMP |
| `../voice/*` | the walkie-talkie: `voice.*` when the microphone is open and who is heard, `capture.*` clean and equally loud speech, `again.*` recognises a voice that was in the air a moment ago (echo), `codec.*`, `sender.*` packets, `talker.*` an even voice out of uneven packets, `pretend.*` made-up microphones |
| `os.*` | sockets, name lookup, network cards. `Io` is an interface: `tests/net/simnet.h` puts a whole made-up internet behind it |
| `../game/replication.*` | bits, snapshots, events, reports: the formats |
| `../game/replication_rows.*` | every property of the world: precision, coding, reading, writing |
| `../game/replication_match.cpp` | `RepHost`, `RepClient`, the clock, the guest's own hands |

## Tests

None opens a window or leaves the PC, except `test_net_public` when told to. The numbers were measured on this PC while others were building on it.

**`tests/net/all.sh build/<you>`** builds and runs everything that needs no second PC, in 26 parts, three at a time: three minutes. With `address` or `thread` behind it the same under the sanitizers, in a build folder of its own; both are clean.

| test | time | what it shows |
|---|---|---|
| `test_net_crypto` | 1 s | the RFC test vectors, broken inputs |
| `python3 tests/net/crosscheck.py build/<you>/test_net_crypto 3000` | 2 s | same results as OpenSSL and Python for thousands of random inputs |
| `test_net_link` | 1 s | 80 ms, 3 % lost: all 1775 reliable messages in order, 53 ms on average, 504 ms at worst; 23.7 KB/s under full load, 35.5 KB in the worst second |
| `test_net_parse` | 7 s | every reader against damaged and random bytes; names and passwords: what counts as the same, what is too short, what is easy to guess; the line for the clipboard |
| `test_net_words` | 2 s | the 1024 words: no two sound alike, look alike or run together, nothing from the list of words we do not want |
| `test_net_sim [matrix places failures life ports strangers seeds]` | 5 s in parts | hundreds of joins in a made-up internet (`tests/net/simnet.h`): every pair of routers, no brokers, no address servers, a changing Wi-Fi, places and removed players, strangers who replay and change what they hear. `ports`: the port in the router is there when it is needed, gone when we are, whenever that is, and never somebody else's |
| `test_net_rooms [notes list many twice doors home silent strangers again]` | 20 s in parts | the list: 900000 broken and hostile notes, 90 rooms, forged goodbyes, floods; the same room opened twice, or six times at once; every reason why somebody does not get in, and a host who closes while somebody is on the way in; brokers that are silent, deaf or lose half of everything. The clocks of all PCs are minutes to days apart in every one of these tests |
| `test_net_frozen` | 1 s | everything in [what must never change](#what-must-never-change) |
| `test_net_sign` | 1 s | the signed list: damaged, signed by somebody else, wrong names, sizes and versions |
| `test_net_haul` | 25 s | the pieces on lines from 1 Mbit/s to 1 Gbit/s, with loss, overtaking and a match beside it: 38 MB in 3.4 s at 100 Mbit/s, 96 % of the line, 63 % beside a match; `promises`: is the time before the click true, on 750 lines; pieces that need not travel; made-up questions and pieces |
| `test_net_visit` | 5 s | visitors in the made-up internet, also for a map (part `map`): beside a match (139 of 140 snapshots, 41 ms on average, 80 at worst), a line that dies for 6 to 40 s, a host who leaves, two at once and a third one, a public room that is asked all the same |
| `test_session_install` | 21 s | the folders: every step stopped, every state that a disk can have after a power cut, no room, no permission, links and strange files in the way; tables of contents that lie, and 4000 damaged ones |
| `python3 tools/test_maps.py build/<you>` | 2 min | real programs: a guest who lacks the map of the room, and everything that can go wrong with that |
| `python3 tools/test_update.py build/<you>` | 7 min | real programs of two versions, the whole way and everything that can go wrong with it, twenty power cuts, and the versions of the players since 1.2 |
| `test_net_evenings [how many] [the first one] [say]` | 15 s for 60 | random evenings of five minutes: one to four homes with random routers and brokers, a host who opens, closes, dies and removes people, guests who come in every way there is or open the same room themselves, cables pulled and routers restarted in between. Every attempt has to end, and end well when nothing was in the way; messages arrive once, unchanged and in order; everybody agrees who is there; the list is right; at the end no socket and no port in a router is left. `1 366 say` tells the story of number 366 |
| `test_net_peer` | 60 s | two real programs on this PC with real sockets: both kinds of room, wrong password, removing a player, 64 KB there and back. The last half minute both press everything there is in a random order; no call may take longer than a few milliseconds |
| `python3 tests/net/lab.py build/<you>/test_net_peer --jobs 4` | 5 min | two homes with real Linux routers in network namespaces, Omarchy's firewall on both PCs, stand-ins for the address servers and brokers (`standins.py`): 82 cases, every one ends the way it should, the slowest connection takes 10 s, and every port that a router opened for the game is closed again. `--quick` for a few, `--only "upnp / normal; same home"` for some |
| `test_net_public meet`, `relay`, `list` | 10 to 30 s each | the real services of the table above. Only by hand, only now and then |
| `test_session_replication` | 3 s | every property survives the trip; 64 busy enemies and 4 players at 3 % loss: 661 bytes per snapshot on average, 887 at most; 120000 damaged messages |
| `test_session_hands [body shots windows shopping guns blackout throwing bolts doors carts falling belt hanging]` | 8 s | everything a guest does himself, 80 ms away: shots, shopping while firing, guns on the floor, locked breakers, grenades, bolts, doors, windows, carts, helping up, a PC that hangs |
| `test_session_match [two four late relay crowd going barks rubbish]` | 60 s | whole waves with scripted players on up to four machines, compared after every tick. `crowd`: 30 enemies at once whom nobody can kill, and three voices: 19 to 23 KB a second for each guest, 25 in the busiest one, 5 through a relay, and nothing has to wait for room |
| `test_voice [private sources hints codec mic line rooms damage cost]` | 100 s, each part alone at most 30 s | the walkie-talkie: the microphone opens by the player's own key only, with somebody else in the room, and nothing in the sources could do otherwise; how much is understood on good and bad lines, over loudspeakers, with both players in one room; damaged packets; what it costs |
| `test_voice_desktop` | 50 s | the real microphone code on a made-up desktop: no microphone, one that is plugged in, pulled out, busy, switched off |
| `test_net_voice` | 20 s | voices of four players in the made-up internet: the right name on each, a player who floods is cut to 4 KB a second, beside a match, through a relay |
| `test_session_pair [waves from]` | 85 s | two real programs over the real network code, in real time: 80 ms, 3 % lost, uneven frames; the guest leaves and comes back. `3 1`: three waves from the first on, 200 s |
| `test_session_rooms` | 40 s | eleven evenings with the session of the game itself |
| `tools/two.sh build/<you>/blackfriday` | 70 s | the finished game, two to four copies, nine scenes: what both have on their screens is compared |

Bad lines for trying things out: `NetConfig::sim_loss`, `sim_latency_ms`, `sim_jitter_ms`. Own servers: `override_stun`, `override_broker`.

How long things take, in the simulation with 20 to 60 ms per line: a new room is in the list of somebody else after a second; a click on it leads into the lobby in one to two seconds, name and password in about the same, a public room typed by its name in 2.5 s; with a difficult router in three seconds, at worst in ten. A room that closes is off the list a third of a second later, one whose PC dies within 40 s.

## Known limits

**Tried for real only in part.** The real services were used on 2026-12-26 from one home, still with the join codes that the rooms replaced: a join took 1.5 s and went directly; forced through the relay 7.7 s, 385 ms there and back. Both players sat behind the same router. Rooms, the list, and two different homes have only been tried in the lab. `test_net_public meet`, `relay` and `list` are ready for the first real try. test.mosquitto.org took the connection that day and hung up right after the greeting; the other two are enough.

**The brokers are free public services without any promise.** If all three are gone, joining works in the home network, or by typing the host's internet address, a space and the room name (and the password in its field), provided his router opened the port and his firewall allows it (`sudo ufw allow 27500/udp`). The list then shows only rooms of the own home.

**Playing**
- Through a relay it is possible, not pleasant: everything of the others is shown about a quarter of a second late, more when the broker is far away. Own shots and steps stay immediate.
- If the host's PC goes away, the match is over. Nobody else takes it over.
- Window number 129 and up of a map (it has 37) would be unknown to somebody who joins late.

**Private rooms**
- Over the internet a wrong password cannot be told from a room that is not open, and it takes 20 s until the game says so.
- Somebody who writes down what passes at a broker can try passwords at home. See [what the password protects](#what-the-password-protects-and-what-not).
- Name and host of a private room can be seen by everybody in the same network who has the game.

**Public rooms are open to everybody, also to those who want to annoy**
- Anybody can put made-up rooms into the list (three at a time per sender or kind of name, 64 altogether), show wrong player numbers for a real one, or crowd it out of a full list. Joining by name still works then.
- The rule of three also meets honest people: of more than three rooms on the internet whose hosts all kept the name "Player", or that differ by a number only, the list shows three. It says then that there are more, and the Host screen asks for a name first, so that not every room belongs to a "Player".
- Three made-up guests at a time, renewed every 15 s, can keep the places of a public room busy, so that nobody else gets in. Those who are in already do not notice.
- Whoever knocks learns the internet address of the host without appearing as a player, and can make his PC send small packets to an address that he names: at most 20 KB a second for about 13 s per attempt.
- The keys of the room are known to everybody who has the game. So nothing proves that the host of a public room is who he says he is.
- A removed player can come back with a new `net_id`. Only a room with a new password keeps him out.
- "Join again" finds a public room that was opened anew by its name only. If two have the same name, it takes the one that was there last time, then one at home, then one with free places.
