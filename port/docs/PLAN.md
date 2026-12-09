# Rayman 2: The Great Escape port -- plan

## Standing constraints

- No game data in the repo (dreamcomp docs/LEGAL.md); audit pre-commit hook installed.
- One verified change at a time; enhancements behind settings, on once verified.
- No black bars; high frame rate never by changing game logic rate.

## Phases

| Phase | Entry gate | Exit criteria (visible behaviour) | Status |
|---|---|---|---|
| 00 Survey | disc present | identity, SDK, files recorded | done 2026-11-08 (`findings/phase-00.md`) |
| 01 Boot | config builds | menus reachable; 0 untranslated / 0 unmapped over 1800 frames | in progress: 0 / 0 over 3000 frames with start@600,a@1500,a@2000; title screen complete and the VMU menu drawn over the waterfall (2026-11-09, after the TA buffer fix); boot logos, title vignette and the level-load spiral/`LOADING...` show since the framebuffer 32-bit-view fix (2026-12-08, `GAME-INTERNALS` "Framebuffer writes"); gameplay reached 2026-11-09: 0 / 0 over 22000 frames (VMU menu, jump pack, main menu, New Game, intro cutscene, Rayman controlled in the prison-ship cell) |
| 02 Audio | 01 | music + effects audible | |
| 03 Full play | 02 | complete playthrough, saves load | |
| 04 Enhancements | 03 | per dc-enhance | |

## Decisions

| Date | Decision | Options | Why | By |
|---|---|---|---|---|
| 2026-11-08 | Build on dreamcomp, not sp00nznet/dcrecomp | dcrecomp (first bring-up), dreamcomp | dcrecomp lacked textures, fog, sound mixing and frame pacing; dreamcomp has Flycast-derived hardware and a playing reference port | user |
| 2026-11-08 | USA disc only | USA, USA + EUR | the USA disc already has French; a second binary doubles config work | Claude, accepted |

## Verified checkpoints

| Date | Port commit | dreamcomp commit | What was confirmed, by whom |
|---|---|---|---|
| 2026-11-09 | d9a001b | 7ce6d63 | Claude, `dc.py shots` up to frame 22000 (`start@600,a@1500,a@2000,a@2600,a@3200,a@3800,start@4400,a@5100,start@6000,start@7000,start@8000,a@9000`, then `a` every 1000 frames from 13500): game created on the VMU, intro cutscene with subtitles, Globox tutorial in the cell, Rayman moving; 0 untranslated, 0 unmapped. Not played by hand yet |
| 2026-11-09 | d9a001b + uncommitted | 7ce6d63 + uncommitted | User, window at 180 Hz with interpolation: 16:9 through the game's own RESOLUTION option and Aspect ratio = Expanded works; after the interpolation fixes (dreamcomp engine-changes 2026-11-09) no more torn characters, lines in water and cliffs, cut trees, VMU-menu HUD jumps or name-entry letter jumps |
| 2026-11-09 | 214d790 + uncommitted | d6dfbb9 + playbook T28 | User, window: ultrawide (window resizing, subtitles, HUD, pause menu, Ubi Soft and Rayman 2 logos of a new game) with the game in its 16:9 mode; Claude, TA at 21:9 and shots at 32:9 (GAME-INTERNALS "Widescreen") |
| 2026-11-09 | 214d790 + uncommitted | d6dfbb9 + playbook T28 | User, window, own VMU: the resolution saved with SAVE OPTIONS comes back at boot, 16:9 and 4:3 (GAME-INTERNALS "Saving") |
| 2026-11-09 | 9760f20 + uncommitted | bd218fc + uncommitted (language setting) | User, launcher: Language row (default = Windows language, French here) and the game in the chosen language; Claude, shots: the renamed resolution label in all five languages (GAME-INTERNALS "Texts") |
| 2026-11-09 | uncommitted | — | User, window: logos keep their shape while the window is reshaped; the resolution is remembered across starts (title screen in 16:9 before the VMU menu) |
| 2026-12-08 | v0.22 | af722fb + patch | Claude, default window run on the USA disc: frame 48-246 shows the Ubi Soft logo then the Rayman 2 title image; the attract demo's level load at frame 1368 shows the title spiral + `LOADING...` (1360) and the loading screen (1420+), then the scene. Released as v0.22. Engine: `dream_render_tests` 96/96, `dream_runtime_tests` 75/75 |
| 2026-12-08 | v0.23 | af722fb + patch | Claude, window at 1280x720: pad Select/F1 opens SETTINGS — Chinese by default on a Chinese Windows, with LANGUAGE (`ui_language` in `settings.ini`), CUTSCENE BARS, RESOLUTION, ASPECT, HUD LAYOUT, FULLSCREEN, RUMBLE, VOLUME and SOUND CLIP, and CONTROLLER one row away; both Chinese and English show all rows and the footer. VMU: a port-created new-game `RAYMAN_2.AAA` has a byte-identical 1024-byte payload to Flycast's, the RTC timestamp is local, S3 loads Flycast's card, and a VMS/VMI-converted MAR card with a zeroed root geometry now loads after Get Media Info matches Flycast. Guest framebuffer composite logged 309 composed frames during boot/transition. Released as v0.23. Engine: `dream_render_tests` 97/97, `dream_runtime_tests` 76/76 |
| 2026-12-09 | v0.23 + uncommitted | f7a93ae | Claude, F11 capture at the user's grass spot: mean luma 31.37 against Flycast's 31.04 and 3x3 high-frequency energy 0.602 against 0.549 (before the fix: 36.45 and 0.435), and the user confirmed the terrain now matches Flycast in game. The terrain bump pass is flat shaded with the light on each triangle's last vertex, so it darkens the ground instead of highlighting it; `DREAM_NO_BUMP` is the A/B switch. Engine: `dream_render_tests` 97/97, `dream_runtime_tests` 76/76 |
| 2026-12-09 | v0.23 + 0.24 work | f7a93ae..23937a7 + patch | Claude, six F11 captures replayed through dream_render_view --offscreen: per-pixel translucency is order-independent (DREAM_OIT_REVERSE changes no byte), differs from the strip sort by 0.09-0.16 mean abs over 1-7 % of pixels at the intersecting surfaces, and leaves the grass spot bump darkening intact (luma 12.354 against 12.359); 300 frames cost 4.68 s with it and 4.69 s without. Interpolation is refused while it is on and ps defaults to 60. The window path still replays capture-000 byte-identically to the released v0.24 image. Engine: dream_render_tests 97/97, dream_runtime_tests 76/76, 0 untranslated / 0 unmapped. The a-buffer sizes itself to the frame (title screen peak 5.2 M fragments, 6 per pixel at start, growth to a memory budget, strip fallback at the ceiling), so no frame loses translucent layers |
