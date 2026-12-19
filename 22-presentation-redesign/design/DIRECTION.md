# Design direction: "quiet grow room"

Calm, polished, alive. Looks designed, never busy. All work happens in `design/web/` (a copy of
`21-farmer-ui/web`, hashes in `BASELINE.sha256`).

## Hard rules
- Strict CSP `default-src 'self'; img-src 'self' data:`: no inline `<script>`, no inline `<style>` or `style=""`
  attributes, no external fonts, CDNs or libraries. Plain HTML, CSS, ES modules, inline or file SVG.
  Setting `element.style.x` from JS is allowed by CSP; prefer classes and SVG attributes.
- Relative URLs only (the site is served under `/chamber/`).
- Keep every existing behaviour, element id and class used by JS, both app languages (EN, AR right-to-left),
  the SIMULATED banner, stale/offline warnings and confirm dialogs. State is shown by word and symbol, not colour only.
- Text contrast WCAG AA (4.5:1), tap targets at least 44 px, visible focus, `prefers-reduced-motion` honoured,
  no sideways scroll at 320 px.
- Never write that AI built the project. Credit: "the team, with the assistance of outside help".
  Never claim the team did something the sources do not show.
- Original artwork only.

## Tokens (in `css/tokens.css`, loaded first on every page)
    --bg: #f3f5f0;        --surface: #ffffff;   --surface-2: #e9eee6;
    --ink: #16261e;       --muted: #4a5b51;     --line: #d5ded3;
    --accent: #2f6b4f;    --accent-strong: #1f4d38;  --accent-soft: #dcebe2;
    --sand: #efe6d6;      --sky: #dcebf0;
    --good-bg: #dff1e2;   --good-ink: #1d5b33;
    --warn-bg: #fbeacb;   --warn-ink: #6d4a00;
    --bad-bg: #a3261b;    --bad-ink: #ffffff;
    --unknown-bg: #e7e9e6;
    --radius: 18px;       --radius-sm: 12px;
    --shadow: 0 1px 2px rgb(22 38 30 / .06), 0 8px 24px rgb(22 38 30 / .07);
    --ease: cubic-bezier(.22,.7,.25,1);
    --font: system-ui, "Noto Sans", "Noto Sans Arabic", Tahoma, sans-serif;
    --font-display: ui-serif, Georgia, "Noto Serif", "DejaVu Serif", serif;   (large headings only, Latin)

## Look
- Soft off-white ground, white cards with a 1px line and soft shadow, generous spacing.
- Serif display headings, sans body. Tabular numerals for readings.
- Motion: slow and small (200-600 ms fades and rises, flowing dashes on diagram links). Nothing blinks.
- Motif: simple original line drawings (mushroom cap, mycelium threads, air flow).

## Pages
- `index.html`: the farmer app, restyled, plus a clear "Start the presentation" card linking to `present.html`.
- `present.html` + `css/present.css` + `js/present*.js`: the examiner walkthrough (English).
- `ai.html`: its facts move into the presentation's mold chapter; the page then points there.
