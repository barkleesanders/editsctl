# Edits control surfaces — research notes

What Instagram's Edits app exposes for automation, verified 2026-12-31
against Edits 460.0.0 (Mac + Android). This is the research behind
[editsctl](../README.md).

## Identity

- Edits is Instagram/Meta's standalone video editor, launched 2025-04-22.
- iOS `com.burbn.basel`, Android `com.instagram.basel`, Mac
  `com.burbn.basel.mac` (released 2026-11-05, Apple silicon M1+,
  macOS 15.1+). No Windows or web editor.
- Instagram sign-in required; there is no separate Edits account.
- Export up to 4K, watermark-free. Direct Instagram share carries a
  "made with Edits" badge.

## Mac MCP automation server (the primary control surface)

Edits for Mac ships a first-party MCP (Model Context Protocol) server:

- Enable it in **Settings → Automation → Enable Automation Server**.
- It listens on `http://127.0.0.1:19501/mcp`, bearer-token protected,
  loopback only. The token is shown in Settings when you enable it.
- There are no public docs. The live tool list (`tools/list`) plus the
  `getCapabilities` tool are the manual — `getCapabilities` returns
  conventions, catalogs (effects, filters, fonts…), and recipes.
- **The tool list follows the app screen**: 35 tools on the Home screen,
  293 in the editor (live-verified on Edits 460.0.0). Editor tools cover
  create/open/rename project, import media, trim/split, text overlays,
  auto-captions + caption editing, transitions, effects, filters, LUTs,
  audio, beat markers, frame capture for QA, and export.
- **There is no publishing tool.** An agent can prepare a finished edit;
  a human posts it. That is by design, and editsctl keeps it that way.
- Sign-in without typing a password: Edits can display a short login
  code; enter it at `instagram.com/activate_device/edits` in a browser
  already signed in to Instagram.
- Sandbox: the app reliably reads/writes under `~/Movies/` (and its
  container tmp). Use absolute paths. Media imported through the UI
  grants the app access to that location. editsctl stages imports into
  `~/Movies/edits-stage/` and exports under `~/Movies/` for this reason.
- Export trap: `setExportSettings` needs `resolutionType`, `aspectRatio`,
  **and** `quality` all set, or the export silently never starts.
  editsctl sets all three.
- `newProject` takes **no arguments** (passing a name errors); create
  unnamed, then `renameProject` with the returned id. editsctl does this.
- Projects are portable `.mcomp` containers (`importMcomp` on Home);
  internals are undocumented.

## Android surfaces (manifest-verified, Edits 460.0.0.48.74)

From decompiling the Meta-signed APK's manifest (nothing installed or
executed):

- Deep links `basel://` — hosts include `new_project`, `import_project`,
  `template_page`, `insights`, `export`, `camera`, `cloud_storage`,
  `create_kit`, plus `eddy_project` and scheme-only routes.
- Share target: Edits accepts `SEND` / `SEND_MULTIPLE` intents for
  `image/*` and `video/*`.
- Project import: `.mcomp` files (`application/vnd.instagram.mcomp`)
  are importable on Android too, so projects move Mac ↔ phone.
- Exact per-host parameters and on-device behavior are unproven; treat
  `basel://` automation as experimental until you test it on your device.

## What doesn't exist

- No public API or developer docs for Edits.
- No Windows/web editor to automate.
- Third-party "SDKs" that scrape Instagram's internal GraphQL with your
  session are insights-only, not editor control, and carry account risk.
  editsctl deliberately uses only the first-party local server — no
  session cookies, no private APIs, nothing leaves your machine except
  what you export yourself.

## Honest limits (from a real end-to-end build)

- Auto-captions generate in about a minute with word-level highlight
  animation, but chunking is coarse (13 captions where hand-timing made
  38) and mishears happen — `editCaption` fixes them.
- No loudnorm/true-peak limiting; level control is `loudness` +
  `setVolume`. Pre-normalize audio if loudness matters.
- Export is HEVC (larger files than H.264 at the same resolution),
  AAC 44.1 kHz.
- Text boxes can wrap unexpectedly until `boxWidth` is set; fonts are
  limited to what's installed.
- Automation exports may exclude licensed music.


## Version history note (2026-12-31)

Edits for Mac launched 5 Nov 2026 with the automation server already in
the launch build; Meta's official documentation remains roughly one
sentence in the launch post. Editor tool counts grew across Nov–Dec 2026
builds (~274 → ~280 → 293 live-verified on Edits 460.0.0), so treat any
fixed count as version-scoped and read the live list (`editsctl tools`)
as the source of truth. A 2026-12-31 census found 40 public GitHub
projects building on this server — bridges, plugins, skills, and helper
scripts; editsctl is the first standalone general-purpose CLI invoking
the editor tools directly, within that searched scope.
