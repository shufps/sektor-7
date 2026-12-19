# Sektor 07 · Blackout

A first-person shooter for the NES with 360° turning, three decks and an original chiptune soundtrack. The power is out in the hangar. The security drones are still online, and they've spotted you.

**[Download the NES ROM](blackout.nes?raw=1)** · [Full playthrough with sound (1:21)](blackout.mp4) · [Movement comparison (0:11)](comparison.mp4)

<img src="data/cover.png" width="48%" alt="Sektor 07 Blackout title screen"> <img src="data/start.png" width="48%" alt="A sentry in the hangar, seen through the targeting reticle">

## Play

Open [blackout.nes](blackout.nes) in an NTSC NES emulator with MMC3 and four-screen nametable support. Press **Start** to see your briefing, then **Start** again to enter the hangar. Clear all targets on each deck and step up to the exit when **EXIT** flashes on the HUD.

| Action | NES controller | Included desktop player |
|---|---|---|
| Start / accept briefing | Start | Enter |
| Choose Normal or Hard on the title screen | Select | Tab |
| Move forward / back | ↑ / ↓ | W / S or ↑ / ↓ |
| Turn | ← / → | A / D or ← / → |
| Strafe | Select + ← / → | Q / E |
| Fire | Hold A | Hold Space |
| EMP | B | B or Z |
| Pause and open the map / resume | Start | Enter |
| Retry a deck after defeat | Start | Enter |
| Mute / quit | — | M / Esc |

**Aim.** Tap to adjust your aim or hold to turn quickly. You can turn and fire while moving. The brackets turn yellow when you have a clear shot. Drones hover in place and fire faster at close range. When you hear the warning tone and see a bright energy ball, turn away or take cover to interrupt the attack.

**EMP.** Each deck gives you two charges. An EMP interrupts the visible target and deals eight damage, even if the target is outside the brackets. Firing into empty space still consumes a charge. Health and EMP charges refill before the final fight.

**Map.** The arrow shows which way you're facing. X marks a target, H a medkit and E the exit. A medkit restores four of your nine hit points. If you're at full health, it stays on the floor. The reactor core appears on the map even while dormant.

<img src="data/map.png" width="480" alt="Paused on deck 1 with targets, medkits and exit marked on the map">

| Deck | Walkable cells | Enemies |
|---|---:|---|
| Hangar | 59 | 5 drones |
| Cooling Plant | 64 | 7 drones |
| Reactor | 63 | 7 drones and the core |

The core wakes up when you destroy the last seven drones. It starts with 24 HP, changes color at half health and fires more often. On Hard, enemies fire sooner and hits deal double damage.

You can retry the current deck after a defeat. The timer includes previous attempts and stops while the map is open. The cartridge has no battery-backed saves.

## How the NES draws the world

The [renderer](renderer.py) casts rays at build time to make a 1,024-pixel panorama for each camera position. The [cartridge builder](bake.py) cuts those panoramas into strips of four tile columns each. The NES scrolls around the cylinder and streams strips into the hidden part of the background.

| Cartridge data | Size or count |
|---|---:|
| Panoramas | 186 cells + 217 midpoints = 403 |
| Distinct strips shared across all three decks | 1,673 × 102 bytes |
| Strip references | 25,792 bytes |
| PRG-ROM + CHR-ROM | 256 KiB + 16 KiB |
| ROM file including the 16-byte iNES header | 278,544 bytes |

The MMC3 switches strip data in 8 KiB banks and maps the current deck at `$A000`. The 6502 handles camera movement, line-of-sight lookups, hits, collisions and sound.

**Turning.** From a standstill the camera scrolls three, five and eight pixels on the first three frames, then ten pixels per frame. A quarter turn takes 27 frames, or 0.45 seconds at 60 Hz.

**Walking.** Each step follows the nearest of eight directions. Both directions along a path share the same midpoint view. The [movement code](motion.s) loads nine strips per view, switching to the midpoint after five frames and the destination after ten. Holding a direction starts a step every twelve frames, averaging ten new camera positions per second. The game keeps reading the controller during transfers and applies accumulated turns as the next views appear.

**Sprites.** The camera stays at a fixed height. When several enemies are in view, the game draws and activates the one closest to the center of your aim. Firing at the reactor core uses all 64 sprite slots. The weapon takes 26, the core 30, the reticle two and the muzzle flash six.

**Sound.** The [sequencer](audio.s) plays the original score and seven effects through two pulse channels, triangle and noise. The [desktop player](play.py) passes controller input to Nestopia and plays back its video and audio. All gameplay runs in the ROM.

## Build and test

The prebuilt ROM is ready to play. To rebuild it from the repository root, install Make, cc65 (including ca65 and ld65), Python 3, NumPy and Pillow, then run `make`. This regenerates the graphics, levels and lookup tables before assembling and linking `blackout.nes`.

The tests and desktop player use the Nestopia Libretro core. The player also uses Tkinter, Pillow's ImageTk module and SDL2 for audio. FFmpeg is only needed to record video. On Linux you can pass the core path explicitly or put the library in `.local/nestopia_libretro.so`.

```sh
make
python3 play.py /path/to/nestopia_libretro.so
python3 test_motion.py /path/to/nestopia_libretro.so
python3 test.py /path/to/nestopia_libretro.so
python3 test.py /path/to/nestopia_libretro.so --hard
python3 test.py /path/to/nestopia_libretro.so --record
```

The [movement test](test_motion.py) compares the top 64 scanlines of 534 emulator frames against the panorama data. It covers the wraparound seam, diagonal movement, strafing and turning while walking.

The [campaign test](test.py) plans a route from the maps, reads emulator memory to check the game state and plays using controller input alone. It defeats all 20 targets on both difficulty settings and checks the map, defeat and retry screens. The video shows an automated Normal run at 60 fps. Testing on a physical NES is still pending.
