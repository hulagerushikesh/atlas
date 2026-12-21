# Atlas Design System — Cartographic

This file is the visual contract for every Atlas UI surface (console, landing,
docs widget, eval reports). Read it before touching any HTML/CSS. Where this
file and an existing stylesheet disagree, this file wins and the stylesheet
is the bug.

Rationale and the field survey behind these choices:
https://claude.ai/code/artifact/887a2fe4-ded5-4488-aba4-c724e2072bc4

---

## 1. Thesis

Atlas is a retrieval system that shows its work. Every competitor hides the
pipeline and renders a chat bubble. Atlas renders the *locating* of an answer:
which documents were searched, which chunks were found, how they scored, what
was rejected, and how faithful the result is to the evidence.

The name gives the vernacular. An atlas is a bound set of maps with a legend,
grid references, a scale, and a key. So:

| Concept          | Atlas term        | Where it shows up                              |
|------------------|-------------------|------------------------------------------------|
| Namespace        | **Sheet**         | Corpus pane header, `/namespaces`              |
| Document         | **Source**        | Corpus list, citation chip hover               |
| Chunk            | **Reference**     | Evidence card: `dependencies.md · ref 14`      |
| Chunk position   | **Grid**          | `chars 2,140–2,610`                            |
| Retrieval score  | **Elevation**     | Score bars in evidence cards                   |
| Pipeline stages  | **Survey**        | The trace bar: "Survey · 7 stages · 1,842 ms"  |
| Legend           | **Key**           | Any explanatory strip mapping colour → meaning |

The metaphor lives in **structure and vocabulary only**. No contour-line
backgrounds, no compass roses, no parchment textures, no map illustrations.
The moment it becomes decoration it becomes slop.

---

## 2. Colour

Light-first. Dark is a full second theme, not an inversion.

### Tokens

```css
:root {
  /* Ground */
  --ground:      #F2F4F1;   /* survey paper — grey-green, not cream, not white */
  --paper:       #FAFBF9;   /* raised surface: cards, answer sheet */
  --well:        #E8ECE8;   /* recessed: inputs, code, inactive tracks */

  /* Ink */
  --ink:         #1B2027;   /* chart black */
  --ink-2:       #4A5560;   /* secondary text */
  --ink-3:       #7E8891;   /* labels, captions, disabled */

  /* Rules */
  --rule:        #CBD2CD;   /* structural borders */
  --rule-soft:   #E0E5E1;   /* row dividers, subtle separation */

  /* Accents — two, because the pipeline has two kinds of work */
  --blue:        #1F5F8B;   /* retrieval: dense, sparse, RRF, rerank, links, citations */
  --blue-soft:   rgba(31,95,139,.10);
  --ochre:       #A87C3A;   /* LLM: route, decompose, grade, generate, check */
  --ochre-soft:  rgba(168,124,58,.12);

  /* Semantic — separate from accents, never used as accent */
  --good:        #2F7D4F;   /* supported, indexed, healthy */
  --warn:        #B07A1C;   /* mixed, degraded, retry */
  --bad:         #A83A2B;   /* unsupported, failed, refused */
  --good-soft:   rgba(47,125,79,.12);
  --warn-soft:   rgba(176,122,28,.12);
  --bad-soft:    rgba(168,58,43,.12);
}

@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    --ground:      #141A1F;
    --paper:       #1B2228;
    --well:        #0F1418;
    --ink:         #E4E8E6;
    --ink-2:       #AEB7B3;
    --ink-3:       #7C8781;
    --rule:        #33404A;
    --rule-soft:   #26313A;
    --blue:        #6FB3DC;
    --blue-soft:   rgba(111,179,220,.12);
    --ochre:       #C9A063;
    --ochre-soft:  rgba(201,160,99,.14);
    --good:        #5DBA84;
    --warn:        #D9A441;
    --bad:         #E07A6B;
    --good-soft:   rgba(93,186,132,.14);
    --warn-soft:   rgba(217,164,65,.14);
    --bad-soft:    rgba(224,122,107,.14);
  }
}
:root[data-theme="dark"] { /* identical block to the media query above */ }
```

### Rules

- `body { background: var(--ground) }` always explicit. Never transparent.
- Every colour comes from a token. No literals in component CSS.
- Blue means retrieval. Ochre means LLM. Never swap them, never use either
  for decoration. A reader should learn the key once and read every trace.
- Semantic colours carry state only. `--good` is never a CTA colour.
- Contrast floor: body text ≥ 7:1 on `--ground`, labels ≥ 4.5:1.
- No gradients. No glows. No `box-shadow` larger than `0 1px 2px rgba(0,0,0,.06)`.

---

## 3. Typography

Three faces, three jobs. All from Google Fonts; every face has a real fallback.

```css
--display: "Barlow Condensed", "Arial Narrow", "Helvetica Neue", sans-serif;
--body:    "Source Serif 4", Georgia, "Times New Roman", serif;
--mono:    "IBM Plex Mono", ui-monospace, Menlo, monospace;
```

```html
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@500;600;700&family=Source+Serif+4:ital,opsz,wght@0,8..60,400;0,8..60,600;1,8..60,400&family=IBM+Plex+Mono:wght@400;500&display=swap">
```

| Role            | Face     | Size / weight        | Treatment                                  |
|-----------------|----------|----------------------|--------------------------------------------|
| Page title      | display  | 54px / 700           | uppercase, `letter-spacing: .01em`         |
| Section         | display  | 30px / 600           | uppercase, 2px top rule in `--ink`         |
| Sub-section     | display  | 22px / 600           | sentence case                              |
| Pane header     | mono     | 12px / 500           | uppercase, `letter-spacing: .14em`, ink-3  |
| Body            | body     | 17px / 400, lh 1.55  | max-width 72ch                             |
| Answer text     | body     | 18px / 400, lh 1.6   | the one place body goes larger             |
| Lede            | body     | 20px / 400           | ink-2                                      |
| Data, scores    | mono     | 13px / 400           | `font-variant-numeric: tabular-nums`       |
| Chip / badge    | mono     | 11px / 500           | uppercase, `letter-spacing: .06em`         |
| Code            | mono     | .86em                | `--well` background, 1px `--rule-soft`     |

Rules:

- Display is condensed and uppercase because that is how map labels are set.
  It is never used for running text.
- Body is a serif because the answer is a document, not a message.
- Every number that could sit in a column is mono + tabular.
- `text-wrap: balance` on all headings.
- No Inter, Geist, Space Grotesk, Instrument Serif, Fraunces, anywhere.

---

## 4. Spacing, radius, elevation

```css
--s-1: 4px;  --s-2: 8px;  --s-3: 12px;  --s-4: 16px;
--s-5: 24px; --s-6: 32px; --s-7: 48px;  --s-8: 64px;

--radius: 6px;         /* base; shadcn derives sm/md/lg from it */
--r-chip: 3px;         /* citation chips, badges, stage markers */
--r-0: 0;              /* panes, tables, trace bar, stage segments */
```

- Radius is **6px on interactive surfaces** (cards, inputs, popovers,
  dialogs) and 3px on chips and badges. Structural regions — panes, the
  survey bar, its segments, table rows — stay square. The sheet is square;
  the instruments on it are not.
- Layout spacing via `gap` on flex/grid. No per-element margins between siblings.
- Elevation is expressed by **ground → paper** surface change and a 1px
  `--rule` border. Shadows are reserved for floating surfaces — popovers,
  hover-cards, dialogs, the evidence drawer — and stay soft. A dialog scrim
  is `foreground/20` with a light backdrop blur; nothing on the sheet itself
  casts a shadow.
- Not everything is a card. Panes are regions separated by rules. Evidence
  references are cards. Answer text is not a card. Stats are not cards.

---

## 5. Layout — the console

Four places. Three are always present; the fourth collapses.

```
┌──────────────────────────────────────────────────────────────────┐
│ ATLAS · SHEET fastapi · 121 SOURCES · 2,140 REFS        [key] [⚙] │  header, 40px
├──────────┬──────────────────────────────────┬────────────────────┤
│ CORPUS   │ ANSWER                           │ EVIDENCE · 5 REFS  │
│          │                                  │                    │
│ sources  │ answer text with claim chips [1] │ ref card (cited)   │
│ list     │                                  │ ref card (cited)   │
│          │ ── SUPPORTED · 0.94 ──           │ ref card (rejected)│
│ ingest   │                                  │                    │
│ progress │ [ Ask the sheet…              ↵ ]│                    │
├──────────┴──────────────────────────────────┴────────────────────┤
│ SURVEY · 7 STAGES · 1,842 ms · 2,310 tok · $0.0031      [expand] │  trace bar, 48px
│ ▮route ▮▮decompose ▮▮▮▮retrieve ×2 ▮▮rerank ▮grade ▮▮▮▮generate ▮check │
└──────────────────────────────────────────────────────────────────┘
   240px           1fr (min 480px)              300px
```

- **Corpus** (left, `--ground`): sheet selector, source list, ingest state.
  Collapsible to 48px icon rail.
- **Answer** (centre, `--paper`): the answer as a document. Query input is
  pinned to the bottom of this pane, not the page.
- **Evidence** (right, `--ground`): one card per retrieved reference, cited
  ones first, rejected ones after at 60% opacity. Clicking a chip in the
  answer scrolls and highlights the matching card.
- **Survey** (bottom, `--paper`): the trace. Collapsed = one line of figures
  + the span bar. Expanded = one row per stage with inputs, outputs, ms, tokens.

Responsive:

- `< 1100px`: Evidence becomes a drawer over Answer, toggled from a header
  button, the strength badge, or ⌘K. The header button is the one that always
  works: the badge is a button that does not look like one and a failed run
  has none, and ⌘K needs a keyboard — so without it a phone could not reach
  the references of a run that failed, nor the export that sits with them.
- `< 760px`: Corpus becomes a sheet picker in the header; single column;
  Survey collapses to figures only.

---

## 6. Components

### Citation chip

Inline, at the end of the claim it supports. Never a footnote at the bottom.

```html
<sup class="cite" data-ref="chunk-uuid">1</sup>
```

- 12×14px, `--blue` fill, `--paper` numeral, `--r-1`, mono 10px.
- Hover: popover with source name, `ref N`, grid (`chars a–b`), and excerpt
  capped at 200 characters. Popover uses `--paper`, 1px `--rule`, `--r-2`.
- Click: scroll Evidence to the card, flash the card's border `--blue` once
  (300ms). Also usable from keyboard: chips are `<button>` semantics.

### Unsourced span

Any sentence the generator emitted without a citation.

- `color: var(--ink-2)`, `text-decoration: underline dashed var(--ink-3)`,
  `text-underline-offset: 3px`.
- Hover title: "No reference supports this sentence."
- Never styled identically to sourced text. This is the point.

### Strength badge

One per answer, directly under the answer text.

| Label       | Condition                                          | Colour  |
|-------------|----------------------------------------------------|---------|
| SUPPORTED   | `is_faithful` and `faithfulness_score ≥ 0.8`       | `--good`|
| MIXED       | `is_faithful` and `0.5 ≤ score < 0.8`, or retries > 0 | `--warn`|
| WEAK        | not faithful, score ≥ 0.3                          | `--warn`|
| UNSUPPORTED | not faithful, score < 0.3, or no chunks passed grader | `--bad` |
| OUT OF SCOPE| `classification == "out_of_scope"`                 | `--ink-3`|
| UNCHECKED   | streamed answer — faithfulness is skipped on the streaming path | `--ink-3`|

Rendered: mono 11px uppercase, label + `· 0.94`, `--x-soft` fill, 1px `--x`
border, `--r-1`. Label first, number second. The label is the signal; the
number is for people who want it.

### Evidence card

```
┌────────────────────────────────────────────┐
│ [1] tutorial/dependencies.md    ref 14     │  mono 12, ink; chip left
│ chars 2,140–2,610 · p.3                    │  mono 11, ink-3
│ "Excerpt of the chunk text, two lines max… │  body 14, ink-2, clamp 2
│ dense .81  bm25 12.4  rrf .032  rerank .94 │  mono 11, ink-3, tabular
│ ████████████████████████████░░░░           │  4px bar, --blue on --well
└────────────────────────────────────────────┘
```

- `--paper`, 1px `--rule`, `--r-1`, padding `--s-3`.
- Cited card: border `--blue`. Rejected card: opacity .6, border `--rule`,
  final line replaced by `rerank .41 · below grader threshold`.
- Score bar length = rerank score. That is the elevation.
- Cards are one composed object: same padding, same line positions, chip in
  the same corner. A rejected card is the same card dimmed, not a different card.

### Survey bar (trace)

Horizontal span bar, proportional to `StageTimings`. One segment per stage.

- Retrieval segments: `--blue`. LLM segments: `--ochre`. Alternate opacity
  1 / .8 between adjacent same-colour segments so boundaries read.
- Segment label inside if ≥ 40px wide, else in a hover title.
- While streaming: segments append left-to-right as stages complete. The
  active stage pulses opacity .6 → 1 at 1.2s. Nothing else animates.
- Collapsed height 48px. Expanded: rows in a table — stage, ms, tokens,
  model, input summary, output summary — mono 13, `--rule-soft` dividers.

### Stage row states (expanded survey)

| State     | Marker                                   |
|-----------|------------------------------------------|
| done      | filled square, stage colour               |
| running   | pulsing square                            |
| retried   | filled square + `↻ 2` in `--warn`         |
| skipped   | hollow square, `--ink-3`, label struck    |
| failed    | filled square `--bad`, row expands to error |

### Query input

- `--well` background, 1px `--rule`, `--r-1`, body 17px, padding `--s-3 --s-4`.
- Placeholder: "Ask the sheet…" (sheet = namespace, see §1).
- Focus: border `--blue`, no glow, no outline offset tricks.
- Options (top_k, stream) live in a mono 12px row beneath, not in a modal.

### Refusal state (out of scope)

Not a chat bubble. A designed state:

- Answer pane shows: display 22px "Not on this sheet." then body: "The
  *fastapi* sheet has no references covering this. Try another sheet or
  ingest the source." Strength badge reads OUT OF SCOPE.
- Evidence pane shows what *was* retrieved and why each was rejected, so the
  refusal is auditable.

### Error surface

Every error is three lines. What. Why. Next.

```
Retrieval failed.
Qdrant returned 503 for sheet "fastapi" after 3 attempts.
Check `make health`, or switch sheets while it recovers.
```

Mono 13. `--bad-soft` fill, 3px left border `--bad`, `--r-0`. Never "Something
went wrong."

### API keys dialog

The key listing and the revoke switch. A dialog, not a fifth pane: §5 fixes
the console at four places and this is an occasional administrative act, the
same reason Settings is a dialog.

- Locked until the admin secret is typed. The secret is held for the tab and
  never written to `localStorage`, where the API key lives — an API key can
  spend this Atlas's budget, the admin secret can revoke every key there is.
- One row per key: name, state, rpm, queries, last query, action. Mono 13px,
  tabular figures. `rpm` and `last query` drop below `sm` so the action stays
  on screen; they are context, not the decision.
- State badge borrows the strength badge's shape — mono 11px uppercase,
  `--x-soft` fill, 1px `--x` border, `--r-1` — `--good` for active,
  `--bad` for revoked. A revoked row sits at 60% opacity, like a rejected
  evidence card.
- No key material is shown. `key_id` is a hash on Firestore and appears only
  in the name's tooltip, because revoking needs it.
- Errors are named for what happened here: a 403 is "Admin secret not
  accepted", not the query path's "the sheet requires an API key".

### Account control and sign-in dialog

- In the top bar, beside the keys button. Signed out: a mono 11px uppercase
  "Sign in" ghost button, shown only when the server has sign-in on.
  Signed in: the email address in mono 11px (icon only below `lg`), opening
  a popover with the organisation, "Members" for an organisation admin, and
  "Sign out". Text, never an avatar (§9).
- The dialog hosts Google's own button, outline in light and filled black in
  dark, and a link to `/privacy`. A refusal is the three-line error surface:
  "Not invited yet." / the server's reason / what to do.

### Members dialog

- A dialog, not a pane, like the key listing. Sections in order: people,
  invited, invite, sheets, service accounts; each headed by a pane-header
  label with its count and a 1px rule.
- Rows are mono 13px with access underneath at 12px: `docs: reader ·
  hr: editor`, or a blue-soft "org admin · every sheet" badge.
- The overview's "Strangers on their own files" section (P1.4), for the
  owner's organisation only: under "Last 7 days", the same four stat tiles
  (uploaded of signed up, first answers with the median wait, first answers
  within 5 minutes, came back on a later day), then one 12px label line with
  the week's questions, refused files by reason, and the 30-day deletion.
  Counts of people only; never what anyone asked.
- Roles are a select per sheet ("no access", reader, editor, admin, each with
  a few words on what it allows) and one switch for organisation admin.
- A new service account's key is shown once in a blue-bordered box with a
  copy button; it is never shown again.
- The dialog grid is `minmax(0, 1fr)` so a long row cannot widen it past a
  phone screen.
- Groups (E2) sit after people: one row per group with how many people are
  in it, a delete that warns sources shared only with it go dark, and an
  add form. Membership is set on each person, as toggle chips in their
  Change panel; a person's row lists their groups at 12px under the access
  line.

### Source readers dialog

Who may read one source, and removing it (E2). A dialog, opened from a
person-and-gear icon at the end of the source's row in the corpus pane;
the icon shows on row hover or focus, always on touch screens, and only to
someone who can edit the sheet.

- Reads the source's current readers first; nothing is offered until it has.
- Two choices as radio cards: "Everyone on this sheet", or "Only the groups
  and people below". The chosen card takes a `--blue` border and
  `--blue-soft` fill.
- Restricted: groups as toggle chips (mono 12px, 3px radius, `--blue` when
  pressed), people as email addresses one per line. Readers that no longer
  resolve (a deleted group, someone who left) are counted in a `--warn`
  note, never named, and saving drops them.
- "Remove from sheet" is its own section under a pane-header rule, the
  button outlined in `--bad`, behind a confirm.
- A source the editor cannot read never reaches the list, and the server
  answers for it exactly as for one that does not exist.

### Own files (P1)
A signed-in stranger's private sheet. It is their home: while no question is
running, the answer pane shows it in place of the orientation card, so it
works on a phone where the corpus pane is hidden. The same panel opens as a
dialog from "Your files" in the account menu and at the foot of the corpus
pane, which offers no other way to add files to a personal sheet.
- Display 22px title, one body lede, then the limits in one mono 11px
  uppercase line.
- A consent checkbox before anything else. The drop zone stays disabled and
  says "Tick the box above first" until it is ticked; the tick is remembered
  in the browser.
- After an upload, one mono 12px row per file: a `--good` tick and "ready",
  or a `--bad` cross and the server's reason, word for word.
- "Your files" under a rule: count of files and pages against the limits,
  the list, today's allowance in rupees, and "Delete all my files" outlined
  in `--bad` behind an inline confirm.
- "Try asking", between the upload results and "Your files" so it is seen
  without scrolling: up to three questions written from the person's own
  files, each a full-width outlined row with an arrow, 15px. Pressing one asks it,
  as a signpost question does. While they are written, one mono 12px line
  says so; if none come back, the block is not shown.
- A full self-serve total, or a sheet that cannot load, is the three-line
  error surface.
### Privacy page

- `/privacy`, built with the landing page's nav and footer. Display title,
  four sections with the 2px section rule, body 17px at 72ch. Every claim on
  it is checked against the code; change them together.

### Run export

A download icon in the evidence pane header, and "Export this run as JSON" in
⌘K. Both call one function, so both report the same outcome — writing the
toast at each call site is how one surface ends up claiming something the
other does not.

- Lives with the evidence, not in the top bar: the top bar holds app-level
  controls (health, palette, legend, theme, keys, settings) and this acts on
  one run.
- Offered on any finished run, a refusal and a failure included. Those export
  an empty evidence list on purpose — the record says Atlas was asked and
  retrieved nothing, and `phase` says which of the two happened. A button
  that only appeared on the happy path would make the awkward runs the ones
  you cannot keep.
- Disabled, not hidden, before the first run; the tooltip says "Export — run
  a query first" rather than leaving a dead control unexplained.
- Toast titled "Run exported", filename in the description. As a title the
  filename wraps mid-token and the break lands inside the timestamp.

### Empty states

- Corpus empty: "No sources on this sheet." + the exact `make ingest` line.
- Evidence before first query: "References appear here as they are found."
- Survey before first query: the bar outline with stage names at `--ink-3`,
  so the reader sees the route the query will take.

### Key (legend)

A single strip, togglable from the header. Two rows, because the console has
two vocabularies a reader has to learn:

```
▮ retrieval   ▮ language model   ▮ supported   ▮ mixed   ▮ unsupported
ELEVATION   meaning — dense vector similarity   wording — bm25 keyword score
            combined — reciprocal rank fusion   final — cross-encoder rerank
```

The key exists so no colour, and no score, has to be explained twice.

### Pane note

A `?` mark in every pane header, opening a tooltip that says what the pane is
for. Same shape in all four, so the habit transfers after the first use. A
button, never a decorated span: it has to be reachable by keyboard and
tappable where there is no hover.

Four regions appear at once in this layout and the product never introduced
any of them. The first outside reader (2026-10-25) drove the console
successfully and still could not say what the right-hand column was.

### Score chip

One score on an evidence card: a plain word, the figure, and the jargon one
hover away.

```
meaning 0.82    wording 4.7    combined 0.031    final 0.94
```

The tooltip carries three lines — the technical name, what produced the
number, and **how to read its scale**. The third is the one that matters:
`rrf` is always a small number and was being read as a bad result.

Focusable, and the click is swallowed so reading a score does not also
expand the card under it.

### Orientation card

What a first visit sees in place of an empty answer pane: the four regions in
reading order, then one real question for the current sheet that runs on
click. Dismissed for good once closed; reachable again from the palette as
"What am I looking at?".

Not a spotlight tour. Below `xl` the evidence pane is a drawer and below `md`
the corpus pane is gone, so anything that points at fixed screen regions is
wrong on half the devices that load it. For the same reason each line drops
its positional clause below the breakpoint where that position is true —
"Corpus, on the left" becomes "Corpus" on a phone.

---

## 7. Motion

Motion earns its place by conveying **sequence, cause, or state** — and by
making the interface feel like it heard you. Decorative motion is banned;
responsive motion is required.

Curves and durations (from `tokens`):

```css
--ease-out-strong:    cubic-bezier(0.23, 1, 0.32, 1);   /* enter, feedback */
--ease-in-out-strong: cubic-bezier(0.77, 0, 0.175, 1);  /* on-screen movement */
--ease-drawer:        cubic-bezier(0.32, 0.72, 0, 1);   /* the evidence drawer */
```

| What                              | How                                             | Time   |
|-----------------------------------|-------------------------------------------------|--------|
| Any pressable thing               | `scale(0.97)` on `:active`                      | 160ms  |
| Tooltips                          | fade + scale from 0.97, origin at trigger; instant after the first | 125ms |
| Hover-cards, popovers, selects    | fade + scale from 0.96, origin at trigger       | 180ms  |
| Dialogs, settings                 | fade + scale from 0.96, centred                 | 200ms  |
| Evidence drawer (< xl)            | translateX, `--ease-drawer`                     | 300ms  |
| Corpus pane collapse              | width, `--ease-out-strong`                      | 260ms  |
| Survey table expand / collapse    | height auto, opacity                            | 260ms  |
| Evidence cards on arrival         | rise 8px + fade, staggered 40ms, max 8 deep     | 260ms  |
| Score bars                        | width from 0, after the card lands              | 500ms  |
| Survey segments                   | flex-grow to final width as each stage lands    | 300ms  |
| Running stage / health check      | opacity pulse 0.55 → 1                           | 1.2s   |
| Citation chips                    | scale from 0.85 + fade, after the doc crossfades | 180ms |
| Streamed answer → parsed document | crossfade with 2px blur                          | 280ms  |
| Chip → card flash                 | ring in `--blue-soft`, once                      | 200ms  |
| Source list on sheet change       | rise 4px + fade, staggered 25ms                  | 220ms  |

Rules:

- **Nothing keyboard-triggered animates.** The ⌘K palette opens instantly.
- Enter faster than exit is wrong here: enters ≤ 300ms, exits shorter still.
- Never `scale(0)`. Never `ease-in`. Never `transition: all`.
- `prefers-reduced-motion: reduce` collapses every duration to ~0; opacity
  changes remain so state is still legible.
- Hover lifts are 1px and gated behind `(hover: hover) and (pointer: fine)`.
- Skeletons are allowed while a pane waits on the network; they pulse, they
  do not shimmer.

## 8. Copy

- The user manages **sheets** and **sources**; the system finds
  **references**. Never "namespace", "chunk", "vector" in user-facing copy.
  Those words are fine in the expanded survey and in mono data rows.
- A mono data row may carry a technical name, but it may not be the *only*
  label. Evidence scores printed as `dense / bm25 / rrf / rerank` for months:
  permitted by the rule above, and unreadable to everyone but the author. The
  plain word is the label; the technical name lives in the tooltip, where it
  stays searchable without having to be decoded first.
- Every explanation has one home: `console/src/lib/glossary.ts`. The card, the
  pane note and the key all read from it, so the same thing cannot be
  explained two slightly different ways.
- Active voice, present tense. "Indexed 121 sources" not "121 sources have
  been indexed successfully".
- Buttons name the outcome: "Ingest", "Compare runs", "Copy reference".
- Never apologise. Never "Oops". Never "AI".
- Headlines must say something only Atlas can say. "Ask anything" is banned.
  "Every answer, with the map that found it" is the register.

---

## 9. Do not ship

Any one of these reads as generated and undoes the rest.

- Purple, violet, indigo, or any gradient
- Glowing borders, blurred blobs, accent-glow backgrounds
- Three cards in a row with line icons
- Dark as the default theme
- Inter, Geist, Space Grotesk, Instrument Serif, Fraunces
- Radius > 4px; the same shadow on every block
- Emoji as UI markers
- Centred everything
- Contour lines, compasses, globes, parchment, pins — the metaphor is not decoration
- Big-number stat tiles as a landing view
- Chat bubbles, avatars, "typing…" indicators
- Skeleton *shimmer* (a pulse is fine)
- Any word from the copy ban list in §8

---

## 10. File conventions

- Tokens live once, in `src/atlas/api/static/tokens.css`, imported by every
  page. No page redefines a token.
- Component CSS is named by role: `.cite`, `.ref-card`, `.survey-bar`,
  `.strength`. No utility soup, no BEM ceremony.
- Both themes are tested before merge: system-light, system-dark, and forced
  `data-theme` in each direction.
- A new component gets a row in §6 before it gets CSS.
