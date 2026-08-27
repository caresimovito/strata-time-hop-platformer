# Strata

**Strata** is an original single-screen collect-and-escape platformer for Android. You play as **Rook**, a time-archaeologist hopping eras from prehistoric caves to a neon future. Collect every relic in the room, wait for the time-gate to open, then escape. Patrols and hazards are one-hit kills. Three lives.

This is a **LibGDX + Kotlin + Gradle** project. Open it in Android Studio with **File → Open** on this folder (the one that contains `settings.gradle.kts`).

## Requirements

- Android Studio (Ladybug / Koala or newer is fine)
- JDK 17 or 21 (Android Studio’s bundled JDK is enough)
- Android SDK Platform 35 and Build-Tools 35.0.0 (Studio installs these when you open the project)
- minSdk 26, targetSdk 35, package `game.strata.android`, version `1.0.0` (1)

## Open and run on a device / emulator

1. Unzip or clone this repo.
2. Android Studio → **File → Open** → select the project root.
3. Wait for Gradle sync. If prompted for an SDK, accept Platform 35.
4. Create or start a **landscape** emulator (Pixel 6, API 26+). A keyboard-enabled emulator is ideal.
5. Run configuration: module **android**, activity `game.strata.android.AndroidLauncher`.
6. Click Run.

Debug APK:

```bash
./gradlew assembleDebug
```

The APK lands at `android/build/outputs/apk/debug/android-debug.apk` (application id `game.strata.android.debug`).

Release AAB (unsigned unless you add a keystore — see [PLAY_STORE.md](PLAY_STORE.md)):

```bash
./gradlew :android:bundleRelease
```

## Desktop preview (optional)

Useful while iterating. From the project root:

```bash
./gradlew :lwjgl3:run
```

## Controls

| Action | Touch | Keyboard / Bluetooth |
| --- | --- | --- |
| Move | Large left/right pads, bottom-left | A / D or arrow keys |
| Jump | Large JUMP pad, bottom-right | Space, W, or Up |
| Pause | — | Esc or P |
| Menus | Tap | Arrows + Enter/Space, Esc to go back |

Rooms are fixed 16:9 single screens. No scrolling inside a room.

## How to play

1. Gather every relic (amber in early eras, chrono-shards later).
2. The teal time-gate activates.
3. Reach the gate to clear the room and continue the era.
4. Hazards (lava, spikes, lasers, steam, third rail) and enemies kill in one hit. Death restarts the room and costs a life. Game over returns to the title screen.
5. Clearing an era unlocks the next. Progress is stored locally (`SharedPreferences`). No account, ads, or tracking.

## Eras (14 rooms)

1. Prehistoric — Bone Cradle, Rib Vault, Ember Canopy  
2. Ancient — Sun Court, Needle Gallery  
3. Medieval — Watch Keep, Rampart Run  
4. Industrial — Beltline, Pressure Stack  
5. Present Day — Night Roof, Third Rail  
6. Future — Neon Vein, Magenta Grid, Chrono Spire  

## Project layout

```
core/       Game code (Kotlin, LibGDX)
android/    Android module (Studio run configuration)
lwjgl3/     Desktop launcher for preview / screenshots
assets/     Sprites, SFX, music, art
tools/      Pixel-art and audio generators
store/      Play listing images
```

Regenerate sprites / chiptune (optional):

```bash
python3 tools/generate_assets.py
python3 tools/gen_rooms.py
```

## Signing

v1 ships **no** release keystore. `bundleRelease` uses the debug key in this repo so the task succeeds; Play Console requires your own upload key. See `PLAY_STORE.md`.
