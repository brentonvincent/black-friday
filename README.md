# Black Friday

*Value Center, two in the morning. The doors are glass, the shelves are full, and everybody wants in. Hold the store until sunrise.*

A wave survival shooter for Linux, alone or with up to three friends. It is free, needs no account, and runs on an engine of its own, written in C++ and Vulkan.

![The title screen: the store in the rain, two in the morning](pictures/title.jpg)

## Install

```sh
curl -fsSL https://github.com/brentonvincent/black-friday/releases/latest/download/install.sh | bash
```

This puts the game into `~/Games/BlackFriday` and adds it to your app launcher. It needs no administrator password. If you would rather do it by hand, download the archive from the [releases page](https://github.com/brentonvincent/black-friday/releases/latest), unpack it and run `./play.sh`.

**You need**

- An up to date 64 bit Linux. So far the game has only been tested on Omarchy (Arch Linux). There is no version for Windows or Mac.
- An NVIDIA RTX 2050, an AMD RX 6600 or better, with 4 GB of its own memory and a current driver. So far it has only been tested on NVIDIA cards.
- 8 GB of memory, and 4.5 GB of free space while it installs
- SDL 3: the package is called `sdl3` on Arch, `SDL3` on Fedora and `libsdl3-0` on Debian and Ubuntu. Older versions of Ubuntu do not have it yet.

## What is in it

- **A whole superstore.** Value Center has a sales floor, a stockroom, an auto shop, a parking lot and walkways under the roof.
- **Waves you can learn.** Every wave brings the same enemies each time, from looters with pistols to riot shields, robot dogs, helicopters and a tank. Start at wave 1, or later if you have been farther before.
- **30 guns**, from a revolver to a minigun, a rocket launcher and a laser gun made from a checkout scanner, with sights and tune-ups
- **Help you can buy:** sentry guns, drones, robot dogs, claymores, an airstrike
- **Blackouts.** Parts of the building go dark until somebody finds the breaker.
- **Mouse and keyboard or a controller.** Every key and button can be changed.

| | |
|---|---|
| ![A fight at the checkouts](pictures/store.jpg) | ![The laser gun at the checkouts](pictures/laser_gun.jpg) |
| ![A blackout in the store](pictures/blackout.jpg) | ![The holo sight sees warm bodies behind a shelf](pictures/heat_view.jpg) |

## Play together

One of you picks **Host Co-op** and a name for the room. The others pick **Join Co-op** and type in the room's name and password, in the same home or over the internet. A room can also be public: then anyone who has the game can join it.

Everybody in a room needs the same version. If the host has a newer one, the game offers it to you and gets it straight from the host's computer. In a public room that works from version 2.1 on.

## What the game sends

Alone it sends nothing. When you host, join or open the Join screen, the computers find each other through public servers (Google and Cloudflare STUN, and the public MQTT servers of HiveMQ, EMQX and Mosquitto). They see your internet address, but not your password or what you play: that is encrypted. If two homes cannot reach each other directly, the encrypted match itself runs through the MQTT servers, with some delay. The players in your room can find out your internet address, and in a public room that can be anyone.

Your voice goes out only while you hold the talk button or have left your line open, and only to the players in your room. Nothing is recorded.

## Build it yourself

You need CMake, Ninja, a C++20 compiler, `glslc` and SDL 3 with its headers. Install the game first: the pictures, models, maps and sounds (about 2 GB) are in the download, not in this project.

```sh
cmake -G Ninja -B build -DCMAKE_BUILD_TYPE=Release "-DCMAKE_CXX_FLAGS=-DBF_RELEASE -UBF_DEV_DATA_DIR '-DBF_DEV_DATA_DIR=\"\"'"
ninja -C build blackfriday
cp build/blackfriday ~/Games/BlackFriday/
```

The scripts that made the models, textures, maps and sounds are in `art/` and `audio_src/`. They were written for one computer and need Blender and a few Python packages, so expect some work before they run on yours. Many of the tests need those files as well.

## License

[MIT](LICENSE): use it, change it, share it. There is no warranty.

Parts by others: SDL 3 (zlib license), the Vulkan headers (Apache 2.0 or MIT) and JetBrains Mono (SIL Open Font License, the text comes with the game).

The store, the brands and the people in the game are made up. It is a violent game, meant for adults.

## How it was made

By brentonvincent, together with Claude. The models, textures, maps and sounds come from the scripts in this project and from Blender. Some of them started out as pictures and shapes from Stable Diffusion XL and TripoSG, which ran on the same computer.
