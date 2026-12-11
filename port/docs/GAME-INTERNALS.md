# Rayman 2 -- game internals

Facts measured on the USA disc (SHA-1 in `game/rayman2.toml`). Found during the dcrecomp
bring-up (2026-11-08); addresses are RAM (P1). Inference is marked as such.

## Interrupts

| Address | What |
|---|---|
| 0x8C0DCF40 | Shinobi interrupt dispatcher: pushes r14-r10/r8 itself, reads SB_ISTERR & mask (+28) then SB_ISTNRM & mask (+24) from the state block at 0x8C2EF304, calls the handler of one pending bit |
| 0x8C0DD020 | second dispatcher, same masks (not needed on dcrecomp) |
| 0x8C0F4374 | bit -> slot table (22 words); slots at 0x8C2EF334, 16 bytes each (fn at +0, arg at +12) |
| 0x8C0D4676 | Kamui render-done ISR (SB_ISTNRM bit 2, slot 20); does nothing unless 0x8C2EE6F8 (render pending) is set; ends by calling 0x8C0D2BA0 |
| 0x8C0EC880 | handler for the TA list-end and CH2-DMA bits (6-11, 19, 21) |

## Frame loop

| Address | What |
|---|---|
| 0x8C0C5400 | render flags; bit 0 = render in flight, bit 1 = second phase |
| 0x8C0386E4 | waits for bit 0 clear, sets bits 0-1, starts the frame |
| 0x8C0385D8 | spins while bit 0 set |
| 0x8C0385C0 | end-of-render callback: clears bit 0; registered via 0x8C0DFD00 -> 0x8C0DD580 (Kamui callback table) |
| 0x8C0625B8 | 6-way state switch on 0x8C2D4968 |

## Display lists (dreamcomp, 2026-11-09)

Two parameter buffers, alternating each frame: object lists at 0x000000 / 0x400000
(`TA_ISP_BASE` 0x00000000 / 0x00400000, `TA_OL_BASE` 0x00090B80 / 0x00490B80). Per frame, from
`DREAM_PVR_WATCH=8,14,124,128,144,20`:

1. `SOFTRESET` 1 then 0, `TA_LIST_INIT` for buffer B, again `SOFTRESET` + `TA_LIST_INIT` (same B)
2. ~2,600 parameter words (opaque scenery first)
3. `PARAM_BASE` = A, `STARTRENDER` (the previous frame's buffer)
4. ~9,900 more words into B (sky, water, translucent, title text, menus)

Never writes `TA_LIST_CONT`. The engine had to keep one display list per buffer (dreamcomp
`docs/engine-changes.md`, playbook T26); before that only the cliffs were drawn.

## Cutscene letterbox (2026-11-09)

The bands are not a smaller viewport: the camera keeps the full 640x480 view and the game draws
two quads over it, last in the opaque list (`dreamcomp_ta_dump` on frame 12500 of PLAN.md's
sequence, intro cutscene in the cell). The user saw them fade in and out over the picture.

| Quad | y | Words |
|---|---|---|
| top | 0 - 19 | `pcw=808c0182` (untextured), `isp=80000001`, `tsp=20800000`, all four vertices `base ff000000`, z = 4 |
| bottom | 367 - 480 | same |

Clip registers stay full screen through the cutscene (`FB_X_CLIP` 0x027F0000, `FB_Y_CLIP`
0x01DF0000, `TA_GLOB_TILE_CLIP` 0x000E0013). Subtitles are drawn in the translucent list at
z = 512 inside the bottom band, so they stay readable without it.

`src/rayman2.cpp` drops them when the Graphics setting **Cutscene bars** (`cinema_bars`) is off:
untextured quads, black (RGB 0, any alpha, for the fade), flat z, x 0 - 640, touching y = 0 or
y = 480, less than 200 high (a full-screen fade is kept). Checked: frame 12500 shows the whole
picture with the subtitle in place; the user confirmed it in play. Not checked: other cutscenes,
and whether a gameplay screen draws a matching quad (none seen in the cell).

## Widescreen (2026-11-09)

OPTIONS > VIDEO > RESOLUTION toggles the game's 16:9 mode (anamorphic, drawn into 640x480).
Found by diffing RAM at frame 7500 with the mode toggled once and twice (same menu screen).
The menu shows the mode you would switch *to*, and SAVE OPTIONS keeps it on the VMU.

| Address | 4:3 | 16:9 | What |
|---|---|---|---|
| 0x8C0C52DC (byte) | 0 | 1 | mode flag; set by fn_0c03703a, read by ~15 functions (2D and camera) |
| 0x8C0C52E0 | 1.0 | 1.2 | horizontal FOV factor |
| 0x8C0C52E4 | 1.0 | 0.8333 | 2D width factor: 2D is drawn at this width, centred (`(100 - 100*f)/2` offset in fn_0c01aea0) |

Saving (2026-11-09, scripted runs on VMU copies): OPTIONS > SAVE OPTIONS ("SAVED SUCCESSFULLY")
rewrites `RAYMAN_2.SY_` (2 blocks, first 197; contents scrambled: saving 4:3 instead of 16:9
changes bytes 0x18880, 0x188A5 and a 2-byte check at 0x18A46). At boot the file is read and
decoded: the only RAM word that differs between a 16:9 and a 4:3 save is 0x8C2D0F4C (1 / 0).
Nothing copies it to the mode: the flag is written only by the boot reset fn_0c04c3c0 (mode 0,
volumes 127, frame 307) and by the menu through `fn_0c04c31e(mode)` (stores 0x8C2D0F44, calls
fn_0c03703a); not by loading the save either (flag still 0 after LOAD). Whether the Dreamcast
does the same is not checked. The loader is fn_0c04c61c (reads each field through
`fn_0c06777e(dest, ...)`, kSavedMode from 0x8C04C73C, then sets the volumes); an exit hook on
it never ran (not investigated).

Port fix (`src/rayman2.cpp`, user's choice: follow the player's save, never force 16:9):
entry+exit hook on 0x8C06777E; right after the loader's kSavedMode field (r4 = 0x8C2D0F4C,
pr = 0x0C04C740), a 1 sets 0x8C2D0F44 = 1 and the flag = 1 as the menu does, and the cameras
follow through fn_0c037134's mode check. Checked: boot with a 16:9 save -> flag 1, E0 1.2,
E4 0.8333, VIDEO menu at 21:9 unstretched and showing "MODE 4/3" (the mode to switch to); with
a 4:3 save -> flag 0, "MODE 16/9"; 0 untranslated / 0 unmapped over 9500 frames with LOAD;
user, window, own VMU: both directions (save, restart) restored.

Before the VMU menu (~25 s of logos and title) the game is always 4:3, stretched in a wide
window. The port remembers the mode in its settings, `game_mode = adjusted | 4:3`: stored when
a save is loaded (its value) and when the VIDEO menu switches it (`fn_0c04c31e` entered with
pr 0x0C030644; the Raycap level's forced 4:3 comes from fn_0c014460 and is ignored), and set
at the first vblank after the boot reset fn_0c04c3c0 (entry hook; frame 307). Loading a save
then sets its own value either way. SAVE OPTIONS was not found: it does not call fn_0c06777e
and fn_0c04c84a does not run then. Checked with scratch settings files: remembered adjusted ->
flag 1 at frame 1200, title screen at 21:9 unstretched; nothing remembered + 16:9 save loaded
-> stored adjusted; adjusted remembered + 4:3 save loaded -> flag 0, stored 4:3; menu switch
-> stored; user, window: stored on the first VMU load, title screen in the mode at the next
start. The title screen's backdrop ends near the bottom-left corner: a sliver at 16:9 in
the game's own mode, a larger wedge at 21:9 (not fixed). fn_0c014460 (level load) forces 4:3 in level `Raycap` and puts
16:9 back after it (0x8C0C42A5 remembers).

Camera, `fn_0c079ea0(cam, fov, ratio)`: `cam+120 = factor * fov` (horizontal FOV, full angle,
radians), `cam+124 = fov * ratio` (vertical), `cam+236 = ratio`. The gameplay camera calls it
from 0x8C0586F6 when its FOV differs from the stored one, which in 16:9 mode (factor != 1) is
every game frame. From cam+120/124 the game derives each frame `cam+136 = 0.1 / tan(h/2)`, the
side/top clip planes (cam+172..) and culling. Measured on the video menu's waterfall
(`dreamcomp_ta_dump`, polygons matched by tsp/tcw/z): 16:9 vs 4:3 moves x by 0.78 =
tan(0.6)/tan(0.72) and y by 0.884 = tan(0.45)/tan(0.5): the game's 16:9 also widens the vertical
view (ratio 0.75 -> 0.8333, inference: the caller derives it from the mode).

Per frame, `fn_0c037134(?, viewport, cam)` (r6 = cam) derives every camera's projection, clip
planes and culling from cam+120/124: types 102/103 perspective, 100/101 orthographic
(`cam+140 = -1 / (viewport_w * cam+120)`). It first calls fn_0c03703a when the camera's stored
mode differs from the flag.

It is called from the camera update (fn_0c058646, game logic), not from drawing, so the derived
fields stay as computed until the next frame. Perspective derived fields: `cam+136 = 0.1 /
tan(h/2)`, `cam+140 = -3200` (constant), `cam+144 = -3200 * tan(h/2) / tan(v/2)` (measured on
the menu camera, 4:3 vs 16:9 mode). Orthographic: `cam+140 = -c / (viewport_w * cam+120)`;
type 101 copies cam+120 into cam+124 first.

`fn_0c036f00(obj, out, sx, sy, depth)` turns a screen point into camera space with the camera
`[[obj+96]]`: it divides by cam+140/144 and scales by cam+136. The intro's Ubi Soft logo
(textured quads at the near plane, 1/w ~ 4.03, x 84..556 at frame 8900 of the load-AAA
sequence) is placed with it: given widened fields it came closer (1/w 4.069 at 32:9) and grew
by k in both directions.

Wider than 16:9 (`src/rayman2.cpp`), `k = aspect / (16/9)`, while the flag is set:
- entry+exit hook on 0x8C037134: perspective cam+120 widened to `2 atan(tan(h/2) * k)` for the
  call, the game's value put back at exit unless the call rewrote it; orthographic cam+140
  divided by k after the call (x only);
- entry+exit hook on 0x8C036F00: cam+136 * k and cam+144 / k (the 16:9 values) for the call, so
  screen-anchored objects keep their 16:9 size, centred, like the HUD (user's choice);
- each vblank: `0x8C0C52E4 = 0.8333 / k`;
- per perspective camera, the k its fields were derived with and the cam+136 it got. The intro
  logo's camera (0x8CF1365C in the load-AAA run) is derived only when created (4 calls) but
  placed and drawn with every frame (193 unproject calls), so a window reshaped while it shows
  left it at the old k: flattened (user, window, changing the height). Each vblank, cameras
  whose k differs have cam+136 scaled by k_old / k and cam+144 by k / k_old, only while cam+136
  still holds the recorded value (else the entry is dropped, never written); unproject undoes
  the camera's own k. Checked with a temporary mid-run switch of k at frame 5080 (TA at 5150):
  1 -> 2 gives exactly the k = 2 run, 2 -> 1 exactly the 16:9 run; 16:9 menu TA identical to
  the game's, 21:9 x 0.7619 / y 1.000.

Earlier versions, as found: hooking the FOV setter fn_0c079ea0 left menu and logo cameras whose
FOV is set once stretched (pause-menu lum, logos; user, window); widening cameras only made the
logos fill the wider window and run off its edges (user, window), fixed by the unproject hook.

Checked: 16:9 TA identical to the unhooked build; 21:9 x 0.7619 (= 1/1.3125), y 1.000; cell at
frame 22500 (21:9, 32:9): Globox the same size and distance from centre, subtitle box the same
width and centred, polygons on both edges (no cull cliff); pause menu at 32:9: lum round, masks
and text in proportion; Ubi Soft logo at 21:9 (TA, frame 8900): same 1/w and y as at 16:9,
x 140..500 = 320 + (x16 - 320) / 1.3125, rest of the scene x 0.7619 / y 1.000; at 32:9 (shot):
centred, text ~505x55 px as at 16:9; 0 untranslated / 0 unmapped over 23000 frames; window
resizing (user, first version); Ubi Soft and Rayman 2 logos of a new game (user, window,
final version). Not checked: what else uses orthographic cameras, other levels' HUD.

## Texts (2026-11-09)

`DCDATA/TEXTS/<LANGUAGE>.LNG` (ENGLISH, FRENCH, GERMAN, ITALIAN, SPANISH): a table of absolute
pointers, then NUL-terminated strings; loaded at 0x8CCCBB00 (every language's first pointer is
0x8CCCC8DC, already resolved for that base; English label found at base + 0x5F28 in RAM). The
font shows `;` as `/` ("16;9"). Format codes: `/L:` new line, `/C:` centred, `/oN:` offset. French
strings use no byte >= 0x80; the others do (umlauts, accented vowels).

The resolution label and the "restore 16:9 mode?" question (none in Spanish) are renamed by
`src/rayman2.cpp` each vblank (user's request: the mode follows the window): EN `ADJUSTED`,
FR `AJUSTE`, DE `Angepasst`, IT `Adattata`, ES `AJUSTADO`, each fitting the original length;
strings are matched by length + FNV-1a so no game text is in the source. The TV message
"PLEASE SWITCH YOUR TELEVISION SET TO" reuses the label. Checked in the VIDEO menu and the TV
message (shots), all five languages: the language comes from the console flash, so a scratch
copy of the synthesised flash (`--dump-flash`) had its language set (factory digits at
0x1A003/0x1A0A3, syscfg block 5 byte 5 with its CRC) and was passed with `--flash`. The font
draws every letter upper case. Not checked: the "restore" question (where the game asks it).

## Title screen and attract demo

The title screen plays a recorded demo behind the logo (inference: the stream is read about
1.4 s after boot, long before any idle timeout).

| Address | What |
|---|---|
| 0x8C3057C0 | where `DCDATA\DEMOS\PLUM_00\DEMO000.SAV` is loaded (bytes match the file) |
| 0x8C0C59AC | demo stream pointer; 0x8C0C59B4 / 0x8C0C59B0 position / end |
| 0x8C049A44 | per-frame demo interpreter: u16 op, then 1 or 2 bytes (`0x2000`), object table `[[0x8C0C59C4]] + index*0x2C` |
| 0x8C0489C8 | stream reader advancing 0x8C0C59AC; ops 4-19 via a braf table at 0x8C048A38 |

On dcrecomp the interpreter looped on object 20 (`[[[obj]+4]+4] == 0`, so the handler that
advances the stream never ran); under a window the game went on to the demo, too fast.

## Framebuffer writes and the boot screens (2026-12-08)

The PVR's framebuffer registers name their address **in 32-bit units** (Sega's register
description for FB_R_SOF1/FB_W_SOF1), i.e. in the 32-bit view of video memory, the bank
interleave at `0xA5000000`. Flycast reads every framebuffer pixel through `pvr_map32` for the
same reason. The game's 2D screens are CPU blits into that view; they never pass through a
display list, so a run whose renderer only presents display lists shows them as black.

What the game blits, measured with the `logo_display` / `image_blit` / `loading_strip` port hooks
(`DREAM_TRACE_LOGO=1`, `DREAM_TRACE_LOADSTRIP=1`) and the engine's `DREAM_TRACE_FBWRITE`:

| Guest frame | Asset | Bytes | Destination |
|---|---|---|---|
| 47 | `DCDATA/VIGNET/UBISOFT.IMG` (640x480) | 614400 | `0xA50AA000` (32-bit view offset 0xAA000) |
| 246 | `DCDATA/VIGNET/RAY2DEMONTSC.IMG` (640x476) | 609280 | `0xA50AA000` |
| 1368+ | `DCDATA/FADES/LOADING.TGA` strip (240x30), repeatedly | 14400 | `0xA50AA000` and `0xA54AA000` (both buffers) |
| 1300-1420 | `DCDATA/FADES/FADE1..5.TGA` (320x240, the spiral) | 77586 each | via the same view |

The caller of the strip is `0x0C039D0E`; the display helper is `0x0C03A782` (its final blit is
`0x0C0DBDA0` with `pr 0x0C03A890`), and the loader under it is `0x0C0128BE`.

Before the fix the engine decoded the framebuffer at the raw register offset in the 64-bit
linear view, so the logo/title/strip/spiral bytes were read from the wrong half of the banks
(black); it also switched to video memory only on the frame that wrote it and went back to the
stale rendered image on the next vblank. The fix resolves framebuffer decode/encode and the
guest-write check through `DcMemory::vram_map32`, and keeps the guest's display buffer as the
presentation source until the renderer draws into that same buffer (see dreamcomp
`docs/engine-changes.md`, 2026-12-08). Verified with the default window run: frames 48-246 show
the Ubi Soft logo and the title image, 1360 the spiral + `LOADING...`, 1420+ the loading screen.

The SEGA logo is a different path: it is the boot ROM's own animation, not a file on the disc,
and the HLE BIOS starts the title's entry point directly (the disc has no SEGA/DREAMCAST image).
So it stays absent unless the HLE BIOS gains that animation; the game-side publisher logo,
title vignette, spiral and loading strip are the ones fixed here.

## Boot load timing (2026-12-08)

`DREAM_GD_READ_TRACE=1` logs one line per read the drive actually starts (frame, cycle, FAD,
sectors). The `DREAM_GD_LOG` command stream is not a read count: the game re-writes the same read
command while it waits, so those lines repeat (about 3 per frame).

Measured on the USA disc, 8 s from reset: **377 reads, 4482 sectors (9.2 MB)**, 355 of them
single-sector. The small ones are directory/metadata lookups: 71 at frame 19 (music headers) and
263 at frames 305-308 (the file table). The actual payload is 8 large sequential reads (298, 494,
377, 296, 398, 1263, 329, 443 sectors) of `UBISOFT.IMG`, `FIX.DAT`, `BNK_0`, `RAY2DEMONTSC.IMG`,
`FIX.TEX`, `MENU.DAT`, `BNK_46`. The engine's drive model (`gd_ticks`: 5 sectors per 1,000,000
cycles above 10 KB) accounts for 4.17 s of the 7.63 s between the first and the last read; the
rest is the game's own decoding/copying (`fn_0c0679f4` alone is 27 % of the sampled PCs). So the
boot is asset-load bound and the drive model is not the bottleneck; the "one sector per frame"
reading came from the command rewrites, not from actual reads.

## In-game settings and the UI language (2026-12-08)

F1 or a pad's Select/Back opens the engine's settings card over the paused game. Its two pages --
**设置** (the settings list) and **控制器** (bindings) -- are tabs side by side in the card's header
since 2026-12-11: Tab or a pad's right shoulder switches, and so do the arrows (up from the first
row puts the cursor on the tabs, left/right switch, down returns to the list), and the cursor lands
on the new page's first row. The card is 16:9 at three quarters of the window's width and height (960x540 at 1280x720),
the type is the player's own Microsoft YaHei at 27 px for a 720-tall window (the card grows to hold
more rows, not bigger letters), and the list scrolls when a page is taller than the card. The card
runs from the orange read off Rayman's hair to the purple of his clothes, rimmed in both colours at
full strength, with one black ink and a breath of white for the cursor. The settings rows are
supplied by `boot_main` and read/write `settings.ini` through `HostControls`:

| Row | Key | Applied |
|---|---|---|
| LANGUAGE | `ui_language` (`zh` / `en`) | immediately; default is the Windows UI language |
| CUTSCENE BARS | `cinema_bars` | immediately (the port's `on_frame` reads it) |
| RESOLUTION | `scale` (1-8) | at the next vblank (`set_render_scale`) |
| ASPECT | `aspect` (`original` / `expanded`) | immediately (`apply_live`) |
| HUD LAYOUT | `hud_layout` (`edges` / `center`) | immediately |
| FRAME RATE | `fps` (`60` / `auto` / `120`) | at the next vblank (`set_fps`) |
| FPS COUNTER | `show_fps` | immediately (`set_show_fps`) |
| FULLSCREEN | `fullscreen` | immediately |
| RUMBLE | `rumble` (0-100) | immediately |
| VOLUME | `volume` (0-100) | immediately |
| SOUND CLIP | `clip` (`hard` / `soft`) | immediately |

There is no Apply button: left/right on a row changes it and writes the file at once. The
CONTROLLER row opens the existing binding screen (device, dead zone, trigger ramp, one row per
Dreamcast input, reset); the device list is the window's keyboard and pads.

**Chinese UI.** The engine's bitmap text was ASCII-only, so the card uses GNU Unifont 16.0.04
(GPLv2+ with the font embedding exception) for a 16x16 CJK atlas. The atlas is generated from
`engine/render/src/ui_text_strings.inc`, the same table `tr()` uses, by
`engine/render/tools/gen_cjk_font.py`; `overlay.cpp` parses UTF-8 and draws ASCII on the 6x8 font
and CJK from the atlas. A Chinese Windows starts in Chinese; `ui_language` and the LANGUAGE row
override it, and the choice survives a restart. The card scrolls with a fixed footer when the
rows do not fit, and the line height is 16 px for Chinese and 8 px for English.

**The card itself (2026-12-11).** Players had two complaints about this screen: it answered about
39 times a second (a key had to be pressed again and again) and it looked like a spreadsheet. It is
drawn into a cached overlay layer now instead of into the frame -- drawing into the frame meant
reading the whole picture back to the host on every present, 16 MB at 2560x1566 -- so a present
costs one draw of a cached image and the screen answers every refresh (measured 18.60 ms a present
at `fps = 60` against 25.41 ms before), a held direction repeats (320 ms, then every 45 ms), and a
tap that goes down and up between two polls is latched instead of lost.

It also wears the game now: a 16:9 card half the width and half the height of the picture (a quarter
of it, and its list scrolls), iOS-sized corners, the game's own logo at the right of the header, and
its two colours read off the disc's own picture of Rayman at startup -- the lit part of the commonest
hue in the top band (his hair) and in the bottom band (his clothes). The picture is decoded at run
time from the player's own disc (`files/PWBROWSER/LOGORAYMAN2.GIF` for the logo,
`RAY_ANIM_26.GIF` for the colours), which is why nothing of the sort is in this repository;
`--menu-art` and `--menu-colours` point them at other files, and a missing one leaves the drawn
card.

The game is a **console-subsystem application** (the port's `game/CMakeLists.txt` no longer sets
`WIN32_EXECUTABLE`), so a double-click opens a console that shows the startup messages -- "No game
data found...", a bad disc, `--help`, the banner -- and keeps them up when the run cannot start
(including the "Press Enter to close"). Once the first frame is presented the console closes itself
and the rest of the output goes to `rayman2-log.txt`; the switch uses `_dup2`, because `freopen` on
stdout silently did nothing here and left an empty log. A console shared with a terminal that
started the process is left alone, a redirected handle is left alone, `DREAM_CONSOLE=show` keeps
the console and `DREAM_CONSOLE=log` sends everything to the file from the start.

## Terrain bump pass and flat shading (2026-12-09)

The ground is drawn twice every frame: the 565 texture in the opaque list, then the same
triangles again in the translucent list with a 64x64 bump map (TCW pixel format 4) and
`src = SRC_ALPHA`, `dst = ONE_MINUS_SRC_ALPHA`. Those bump polygons are **flat shaded** (PCW bit
1 clear), and each triangle carries its light only on the last vertex: base colour black, light
direction in the offset colour. What the hardware blends is therefore `dst * (1 - lit)`, a
darkening of up to roughly 30 %, and that is the grain the Dreamcast shows on the grass.
Interpolating those colours as Gouraud, which the engine did before, made the base colour
non-black and painted a smooth bright gradient over the ground -- the smooth, lighter grass the
user compared against Flycast. The pass is on by default in the engine; `DREAM_NO_BUMP=1` draws
the same frame without it for an A/B.

Verified at the spot the user compared: mean luma 31.37 against Flycast's 31.04 and 3x3
high-frequency energy 0.602 against 0.549 (before the fix: 36.45 and 0.435), and the user
confirmed the picture in game.

Two capture notes for this spot. F11 writes the presented picture and the latest display list,
and the `.txt` says how far apart they are (`guest frame 9596, presented frame 9579`), so the
`.ppm` cannot be used to check a replay of the `.ta`. And the port renders at an internal
resolution (`display: 1536x960` there), so `dream_render_view` takes the frame region from that
`display:` line itself; `--width`/`--height` override it, and a name that is not a capture keeps
the old 640x480 default.

## Per-pixel translucency (2026-12-09)

The Dreamcast sorts the translucent list per pixel, so two surfaces that intersect come out in
depth order. The port sorted whole strips by their nearest vertex, which is right only while the
strips do not overlap each other. The translucent list now goes into a per-pixel fragment list
(16-byte records, following Flycast's Vulkan A-buffer) in a depth-only pass, and a full-screen
resolve blends every pixel's list far to near with the TSP factors the guest asked for. It is on by
default; `DREAM_NO_OIT=1` (`DREAM_OIT=0`) is the A/B switch. The buffer starts at six fragments per
pixel and grows when a frame needs more, up to an eighth of the device's largest heap (512 MB at
most); if even that is not enough the session falls back to strip sorting rather than dropping
layers. The boot header and the run summary print the capacity, the peak of a frame and the frames
over it, and `DREAM_OIT_FRAGMENTS` / `DREAM_OIT_CEILING` set the starting size and the cap.

The pass needs the opaque frame's depth: the fragment shader writes `gl_FragDepth` for the sort and
records the fragment, and both happen before Vulkan's depth test, so a fragment hidden behind a
cliff would still be recorded and blended over it. The resolve applies the test itself against the
depth the opaque pass left, while coplanar geometry (the terrain bump pass) still passes, as the
hardware's `GREATER_EQUAL` does.

Interpolation and per-pixel sorting now run together (0.26, 2026-12-10). The blended frame draws
through the real frame's a-buffer: one pass and one fragment budget per game frame, one resolve
descriptor set per target, and the blended frame brings only its own colour and depth images. So
`fps = 120` keeps the per-pixel sort, and `DREAM_NO_OIT=1` now selects strip sorting for *both* kinds
of frame (the memory ceiling does the same to both; letting the two alternate would be the flicker
this fixes). `fps` still defaults to `60`; `auto` blends only above 60 Hz. The F1 settings screen has a `FRAME
RATE` row (60 / 自动 / 120) since 2026-12-10: it switches at the next vblank, building or dropping
the blended target live, so a player no longer edits `settings.ini` by hand. The row below it,
`FPS COUNTER` (帧率显示), is the on-screen counter that F10 also toggles; both write `show_fps`, the
row applies it at once, and the game starts with the counter up when the setting says so.

Two presents per game frame cannot go through a vsync'd swapchain -- a refresh retires one flip, so
the second present waits and the game halves -- so while blending is on the window presents
immediately, and it goes back to vsync when the row is set to 60; the swapchain is rebuilt at the
next frame, which is what makes stepping `FRAME RATE` in either direction at run time work
(`DREAM_SWAPCHAIN_TRACE=1` prints the mode each time). Cost of the fix, 4000 real-time game frames
at `fps = 120`: **69.0 s** and 16.72-16.75 ms a frame with 0 dropped / 0 underruns of audio,
against 110.9 s with the audio queue drained. `DREAM_SHOT_INTERP` still writes blended frames, and the
counter counts blended presents, so at `fps = 120` it reads what reached the screen (~90 FPS at
1.00X in the attract demo, where the guest renders about 37 of its 60 frames a second and each
rendered frame gets a blended one) rather than 60.

0.26 verification: six consecutive presented frames on the title screen (1707x960) are byte-identical
between `fps = 60` and `fps = 120`, so the blended frame does not disturb the real one; the blended
frames differ from the strip-sorted replay of the same frames by 0.073 mean abs over 0.01 % of
pixels (max 5/255, luma 99.283 against 99.274), and `DREAM_OIT_REVERSE` changes no byte of them, so
they really are per-pixel sorted. Forcing the a-buffer ceiling makes blended *and* real frames
byte-identical to the strip replay. 4000 game frames with 2485 blended frames cost 46.70 s sorted
per pixel against 47.02 s by strip (one 157 MB budget, not two), peak 8,696,796 fragments, 0 frames
over. `fps = auto` on the 144 Hz panel of this machine now starts with blending and sorting both on.
A level scene (guest frame 1717, start of the first level) behaves the same: blended frames 0.250 mean
abs from the strip sort over 0.6 % of pixels (luma +0.22), real frame 0.246 - the blended frame sorts
the way the real one does, so there is no alternation to flicker. The target rebuild path (a
RESOLUTION change in the settings menu) was driven twice in one session with a temporary test hook
(scale 2 → 3 → 4): both targets and the a-buffer are rebuilt, and the blended frames afterwards are
byte-identical to runs started at those scales (2560x1440 and 3413x1920), the a-buffer growing to its
33.5 M ceiling with 0 frames over. Longer runs: 20,000 game frames at `fps = 60` draw 14,646 frames
and cost 141 s with the same peak and the same picture as the released v0.25 binary on the same run
(8,696,500 fragments, 0 frames over); 10,000 game frames at `fps = 120` draw 7,003 and blend 6,999 in
120 s with 0 untranslated / 0 unmapped. Past ~10,000 game frames the attract demo reaches 750 call
targets the translator never found; the interpreter runs them (0 unmapped) and the released v0.25
build reports exactly the same 750, so that gap is older than 0.26.

Verified: six F11 captures replayed through `dream_render_view --offscreen`; reversing the fragment
insertion order (`DREAM_OIT_REVERSE`) changes no byte, so the sort is order-independent; against the
strip sort the same frames differ by 0.09-0.16 mean abs over 1-7 % of pixels, at the intersecting
surfaces rather than as a brightness shift, and the grass spot's luma moves 12.354 against 12.359,
so the bump darkening survives. Cost on this machine: 4.68 s against 4.69 s over 300 frames.
Engine: `dream_render_tests` 97/97, `dream_runtime_tests` 76/76, 300-frame run 0 untranslated /
0 unmapped.

## Recompiler trap found here

A `jsr @rn` whose delay slot is also a function entry (0x8C0D4762 -> slot 0x8C0D4764) was
emitted without the call on dcrecomp (`docs/findings/dcrecomp/`). Check dream-recomp for the
same case if the render-done callback never runs.
