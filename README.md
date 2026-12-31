# editsctl

**A CLI for Instagram Edits' built-in automation server.** Edits for Mac
ships a first-party MCP server with ~293 editor tools — import, trim,
text, auto-captions, effects, export — and no public docs. editsctl is a
single-file, zero-dependency Python CLI that drives it from your terminal
or your AI agent. I built it for myself; it's free for everyone.

There is no publishing tool in Edits, by design: an agent prepares the
edit, a human posts it. editsctl keeps it that way. No session cookies,
no private APIs — everything talks to `127.0.0.1` on your own Mac.

## One-line install

```bash
curl -fsSL https://raw.githubusercontent.com/barkleesanders/editsctl/main/install.sh | bash
```

Installs to `~/.local/bin/editsctl` (no sudo). Requires macOS + python3
(ships with macOS) and Edits for Mac (free, Apple silicon M1+,
macOS 15.1+).

## Or let your AI agent set it up

Paste this prompt to your coding agent (Claude Code, Codex, Cursor, …):

```text
Install and set up editsctl, a CLI for Instagram Edits for Mac's built-in
MCP automation server, from https://github.com/barkleesanders/editsctl

1. Run: curl -fsSL https://raw.githubusercontent.com/barkleesanders/editsctl/main/install.sh | bash
2. Check whether Edits for Mac is installed (/Applications/Edits.app).
   If it isn't, tell me to install it free from the Mac App Store or
   https://www.instagram.com/edits/ and sign in with Instagram
   (the app can show a login code to enter at
   instagram.com/activate_device/edits — no password typing).
3. Ask me to open Edits -> Settings -> Automation -> Enable Automation
   Server, copy the token, and save it myself with:
     mkdir -p ~/.config/edits-control
     pbpaste > ~/.config/edits-control/token
     chmod 600 ~/.config/edits-control/token
   Never ask me to paste the token into chat, and never print it.
4. Run `editsctl doctor` and confirm it reports the server reachable,
   then `editsctl tools --names` to show me what my Edits version exposes.
5. From then on, use editsctl for my Edits work: `editsctl new-project`,
   `editsctl import <files>`, `editsctl call <tool> --args '<json>'` for
   any of the ~293 editor tools, `editsctl export out.mp4`. Run
   `editsctl capabilities` first to learn the conventions. Drafts only —
   Edits has no publish tool and neither do you.
```

## Manual setup

1. Install **Edits for Mac** (free): Mac App Store or
   https://www.instagram.com/edits/ — sign in with Instagram. Tip: the
   app can show a short login code you enter at
   `instagram.com/activate_device/edits` in a signed-in browser, so no
   password typing.
2. In Edits: **Settings → Automation → Enable Automation Server**.
   Copy the token it shows.
3. Save the token (never paste it in chat or commit it):

   ```bash
   mkdir -p ~/.config/edits-control
   pbpaste > ~/.config/edits-control/token
   chmod 600 ~/.config/edits-control/token
   ```

   Or set `EDITS_TOKEN` in your environment instead.
4. Verify:

   ```bash
   editsctl doctor
   ```

## Commands

| Command | What it does |
|---|---|
| `editsctl doctor` | App installed? Server up? Token present? Which screen? |
| `editsctl status` | Current screen / open project |
| `editsctl tools [--names]` | Live tool list for the current screen (35 Home / 293 editor on Edits 460) |
| `editsctl capabilities` | `getCapabilities` — conventions, catalogs, recipes (read this first) |
| `editsctl projects` | List projects (Home screen) |
| `editsctl new-project [name]` | Create + open a project |
| `editsctl open-project <id\|name>` | Open an existing project |
| `editsctl stage <file> [...]` | Copy media into `~/Movies/edits-stage/` (sandbox-safe) |
| `editsctl import <file> [...]` | Stage + add each file to the open project |
| `editsctl export <out.mp4>` | Export 1080×1920 SDR (flags: `--resolution`, `--aspect`, `--fps`) |
| `editsctl call <tool> [--args JSON]` | Escape hatch: any live tool, verbatim args |

Global flags: `--json` (default when piped), `--url URL`
(default `http://127.0.0.1:19501/mcp`, or `$EDITS_MCP_URL`),
`--timeout SECS`.

Exit codes: `0` ok · `2` usage · `3` not found (app/server unreachable) ·
`4` auth (token missing/rejected) · `5` API/tool error.

The token is read from `$EDITS_TOKEN` or `~/.config/edits-control/token`
and is never printed, logged, or accepted as a CLI argument.

## Example session

```bash
editsctl doctor
editsctl new-project "My reel"
editsctl import ~/Desktop/clip1.mp4 ~/Desktop/clip2.mp4 ~/Desktop/music.m4a
editsctl tools --names | grep -i caption
editsctl call generateCaptions --args '{}'
editsctl export ~/Movies/my-reel.mp4
```

(Tool names come from your Edits version — `editsctl tools` is the source
of truth, `editsctl capabilities` explains the conventions.)

## Honest limits

- **No publishing.** Edits exposes no post/share tool. You export, you post.
- **Auto-captions** are fast with word-level highlight, but chunking is
  coarse and mishears happen — fix with the caption-edit tools.
- **No loudnorm.** Level control is volume/loudness only; pre-normalize
  audio if loudness targets matter.
- **HEVC export**, AAC 44.1 kHz. Transcode after if you need H.264/48 kHz.
- **Sandbox paths:** the app reliably reads/writes under `~/Movies/`;
  editsctl stages and exports there for that reason.
- Automation exports may exclude licensed music.

Background research — the MCP server, `basel://` deep links, `.mcomp`
project portability, and what doesn't exist — is in
[docs/control-surfaces.md](docs/control-surfaces.md).

## Tests

```bash
python3 -m pytest tests/   # or: python3 tests/test_editsctl.py
```

Tests run against a mock MCP server (stdlib only).

## License

MIT. Built by [Barklee Sanders](https://github.com/barkleesanders) —
I love open-sourcing the tools I make for myself and giving them away free.
Not affiliated with Instagram or Meta.
