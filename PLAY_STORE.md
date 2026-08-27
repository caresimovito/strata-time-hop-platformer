# Strata — Play Store listing (v1.0.0)

Package: `game.strata.android`  
Version name: `1.0.0`  
Version code: `1`  
minSdk: 26 (Android 8.0)  
targetSdk: 35  
Content: Everyone  

## Short description (80 characters max)

Hop eras as Rook. Collect relics, open the time-gate, don’t get hit.

## Full description

Strata is an original single-screen platformer. You are Rook, a time-archaeologist with a glowing pick and a chrono-device, jumping from prehistoric lava caves to a neon future.

Each room is one screen. Collect every relic, wait for the teal time-gate to open, then escape. Enemies patrol set paths. Lava, spikes, lasers, crumbling floors, conveyors and moving platforms keep the rooms honest. One hit kills. You have three lives. Death restarts the room. Game over sends you back to the title.

Six eras: Prehistoric, Ancient, Medieval, Industrial, Present Day, and Future. Clear an era to unlock the next. Progress is saved on the device only.

Controls are built for phones in landscape: large left/right pads and a jump button. A hardware keyboard or Bluetooth controller also works (A/D or arrows + space).

No ads. No in-app purchases. No accounts. No tracking.

## What’s new (1.0.0)

- First release: 14 original rooms across six eras
- Rook, original pixel art, original chiptune-style loops and SFX

## Graphics

| Asset | Size | File in this repo |
| --- | --- | --- |
| App icon | 512 × 512 | `store/icon_512.png` |
| Feature graphic | 1024 × 500 | `store/feature_graphic_1024x500.png` |
| Phone screenshots | 16:9 landscape | `screenshots/title.png`, `screenshots/prehistoric.png`, `screenshots/future.png` (generated via `:lwjgl3:run --args='--shot'`) |

Play Console also accepts 1080×1920 portrait screenshots; this game is landscape-first. Capture from a landscape emulator or upscale the 16:9 shots.

Feature graphic spec: 1024 × 500 JPG/PNG, no rounded corners, important content in the center 70%.

## Content rating (Everyone / IARC questionnaire notes)

- This is a game.
- No user interaction with other users.
- No accounts, chat, or sharing.
- Violence: cartoon / fantasy, no blood, one-hit “poof” death, prehistoric creatures as platforms or simple patrols.
- No sexual content, no drugs, no gambling, no horror jump-scares.
- Mild fantasy peril (lava, spikes, lasers).
- Expected rating: **Everyone** (or PEGI 3 / similar). Complete the IARC questionnaire in Play Console; do not guess a paid rating certificate.

## Data safety (declare in Play Console)

v1 collects **no** user data.

| Question | Answer |
| --- | --- |
| Does your app collect or share user data? | No |
| Ads | No |
| In-app purchases | No |
| Account | No |
| Location | No |
| App activity / analytics | No |
| Device or other IDs | No |
| Encryption in transit | Not applicable (no network) |
| Users can request deletion | Not applicable |

The only local storage is a boolean-style save of the furthest era unlocked, via Android `SharedPreferences`. It never leaves the device.

Internet permission is **not** requested.

## Target audience

Age 6+ (or the Everyone bucket). Not a “designed for children” Teachers/Families app unless you opt into the Families policy later. v1 is a general game.

## Signing a release AAB

`./gradlew :android:bundleRelease` currently signs with the **debug** keystore so the Gradle task works out of the box. Play Console will reject that binary as an upload.

Create an upload keystore (once), then in `android/keystore.properties` (do not commit the jks or passwords):

```
storeFile=/absolute/path/to/strata-upload.jks
storePassword=...
keyAlias=strata
keyPassword=...
```

Wire it in `android/build.gradle.kts` under `signingConfigs { create("release") { ... } }` and set `release { signingConfig = signingConfigs.getByName("release") }`.

Upload the AAB on the Production or Internal testing track.

## Privacy policy

Because v1 collects no data, a short hosted privacy policy that says so is still recommended by Play. Example copy:

> Strata does not collect, share, or sell personal data. Era unlock progress is stored only on your device. There are no ads, analytics, or accounts.

## Contact

Developer: Vito Caresimo
