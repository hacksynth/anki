# Notion-style UI for Anki (fork)

This branch re-themes Anki with the Notion design language described in
[`DESIGN-NOTION.md`](DESIGN-NOTION.md) (source: https://getdesign.md/design-md/notion/DESIGN.md).

Because Anki generates both its web-view CSS variables **and** the Qt stylesheet
constants (`aqt/colors.py`, `aqt/props.py`) from `ts/lib/sass/_vars.scss`, the
refactor is done at the design-token layer, so the desktop widgets, deck browser,
reviewer, editor, deck options, statistics and every Svelte page change together.

## What changed

| Area | File(s) | Notion rule applied |
|---|---|---|
| Tokens | `ts/lib/sass/_color-palette.scss` | New `notion` palette: warm paper `#f6f5f4`, ink `#000`/`#31302e`, stone `#615d59`, ash `#a39e98`, hairline `#e6e6e6`, Notion blue `#0075de` / pressed `#005bab`, sticker accents; plus a Notion-dark set (`#191919`, `#202020`, `#2383e2`). |
| Semantic colors | `ts/lib/sass/_vars.scss` | Canvas → warm paper, containers → white, borders → hairlines, links/focus/primary → the single Notion blue, flat buttons (no gradients), card states mapped to sticker green/orange/blue. |
| Props | `_vars.scss`, `_root-vars.scss` | Inter font stack (`--font-family`, with CJK fallbacks), radius 8 / 12 / pill 9999px, 120ms transitions, lining numerals. |
| Elevation | `ts/lib/sass/elevation.scss` | Material umbra/penumbra replaced by Notion's barely-there layered shadows (flat → soft → elevated). |
| Buttons | `_button-mixins.scss`, `buttons.scss` | Hairline utility buttons (4px 14px, 8px radius), blue primary, darker-fill press instead of inset shadow, pill + `scale` press in "fancy" mode. |
| Inputs | `ts/lib/sass/base.scss` | 4px radius, 6px padding, hairline border, blue focus ring. |
| Desktop (Qt) | `qt/aqt/stylesheets.py`, `qt/aqt/webview.py` | Flat buttons with hairline borders, default button = blue fill, rounded menus with Notion hover, Inter in web views. |
| Deck browser / toolbar | `qt/aqt/data/web/css/deckbrowser.scss`, `toolbar.scss` | Eyebrow table headers, Notion row hover, medium-weight nav items with soft hover chips, callouts as hairline cards. |

## Build & run

Same as upstream Anki: `./run` (see `docs/development.md`). For the closest match
to Notion's look install the **Inter** font; otherwise the system UI font is used.

## Mini window (摸鱼) mode

`View → Mini Window (摸鱼模式)` or **Ctrl+Shift+M** (Cmd+Shift+M on macOS) turns the
main window into a small study window:

- 380×520, always on top, docked to the bottom-right corner on first use
  (afterwards your own size/position is remembered per profile)
- menu bar and top toolbar hidden, cards zoomed to 85%, compact answer bar
- neutral window title ("Notes")
- fades to 35% opacity when the pointer leaves the window, back to 100% on hover
- **Ctrl+Shift+Space** = boss key: minimizes instantly
- press Ctrl+Shift+M again to return to the normal window

Code: `qt/aqt/minimode.py` (wired up in `AnkiQt.setupMenus`), styles under
`:root.mini-mode` in `ts/reviewer/reviewer.scss` and `qt/aqt/data/web/css/reviewer-bottom.scss`.
