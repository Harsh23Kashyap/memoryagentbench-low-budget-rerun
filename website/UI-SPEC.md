# UI design contract: the two-windows study site

Written 2026-12-09 before any markup, by the /ui method (core/design-direction.md, references/frontend-design.md, references/ui-spec-contract.md) and the taste kit's rules for a tech page (site/taste/GUIDE.md). Site mode on the Vite and TypeScript starter: system cursor, fonts self-hosted through @fontsource, no single-file toolbar.

## Audience and job

- Reader: Professor McAuley's group and other memory-agent researchers. They know MemoryAgentBench and want to see in one minute what was rerun, how close it came, and what is new.
- The page's single job: show that the paper's low-budget result (BM25 top-1 at 83.0 against long context at 74.0, Table 18) points the same way in a local rerun with intervals, and let the reader check, question by question, what decides which agent answers.
- Main action: "Compare the two agents" (nav, hero, close), which opens the question explorer.

## Pass 1: token plan

Color, light (dark in brackets):

| Name | Hex | Job |
|---|---|---|
| Paper | #F0F4F6 (#0F1517) | page ground, about 60% |
| Shelf | #E1E7E9 (#1B2224) | the explorer band and panels, about 30% |
| Ink | #1B2224 (#F0F4F6) | text, axes, the gold-label and nearest-example marks |
| Muted ink | #525D60 (#9DA7AA) | labels, meta, the grey half of a heading |
| Slate tide (accent) | #496E79 (#93B5C0) | the filled button, links, focus ring only |
| Umber, long context | #9A6326 (#B57A35) | the long-context series in every chart |
| Harbour blue, BM25 | #3B6CB7 (#5F86D6) | the BM25 series in every chart |
| Rule | #B9C4C7 (#3E474A) | hairlines inside lists and charts |

The accent and the two series colors were checked separately: the accent with `palette.py` (contrast report in design/tokens/contrast.txt, 0 flagged pairs) and the registry (CIEDE2000 16.4 from the nearest of the 27 entries it is compared with); the series pair with the dataviz validator in both modes (all six checks pass, worst adjacent CVD distance 21.5 light and 22.9 dark).

Type: Epilogue (variable, @fontsource-variable/epilogue, OFL) for headings, labels, buttons, figures and the explorer; Spectral (@fontsource/spectral, OFL) for running text. A geometric grotesque against a screen serif: the data speaks in Epilogue, the argument in Spectral. Weights 400 and 500 only; Spectral italic for the one quoted sentence from the paper.

Scale (1.25, base 16): 13 labels, 16 body, 20 lead and card titles, 25 h3, 32 h2, 40 and 50 the h1 (phone 32). Line height 1.6 for Spectral body, 1.15 for headings, 1.3 for labels. Measure 68ch.

Spacing: 8, 16, 24, 32, 48, 64, 96 only. Section padding 96 top and 64 bottom on desktop, 64 and 48 on a phone.

Layout concept: one 12-column wrap (1200 wide, 24 gutters), every block starting on the left line; the dealt hero is the one centred block, and it centres only its words over a full-width frame; every later section puts its h2 and lead on the left line with the figure or the tool on the split line (column 7) or across the wrap.

```
+----------------------------------------------------------------------+
| (arc) Two windows      Paper  Rerun  Mechanism  Explorer   [Compare] |
+----------------------------------------------------------------------+
|            pill: MemoryAgentBench Table 18, rerun on 180 questions    |
|        With 4,096 tokens of memory, does retrieval beat the tail?     |
|     lead: +7.4 points, 95% interval -0.6 to +15.6; control numbers    |
|                 [Compare the two agents]  [Read the paper's claim]    |
|  +----------------------------------------------------------------+  |
|  | question 66: "Is my cash withdrawal pending?"   gold label 24  |  |
|  | long context  |||||||o|||||||||||||||||||    0 of 5            |  |
|  | BM25 top-1    ||||||||||||||||||o|||||||||    5 of 5            |  |
|  +----------------------------------------------------------------+  |
+----------------------------------------------------------------------+
| h2 What the paper reported      | Table 18 rows as a two-bar figure   |
+----------------------------------------------------------------------+
| h2 What the rerun found         | interval chart: three gaps, zero,   |
| arm table                       | margin band, the paper's +9.0       |
+----------------------------------------------------------------------+
| statement (word-highlight): the nearest-example finding              |
+----------------------------------------------------------------------+
| dark band: h2 What decides a question; discordant vs concordant       |
| intervals and the four-group table                                    |
+----------------------------------------------------------------------+
| shelf band: Explorer app frame: filters | list | two windows | export |
+----------------------------------------------------------------------+
| Methods, limits, evidence, sources and licences (disclosures)         |
+----------------------------------------------------------------------+
| close-word: h2 + button, the name set across the wrap; footer columns |
+----------------------------------------------------------------------+
```

Alignment: left everywhere except the dealt centred hero's words; numbers right-aligned in tables with tabular figures.

Signature: the context window strip. Each agent's 4,096-token window drawn as a row of thin ticks, one per labelled example it can see (222 to 231 of them), the examples that carry the gold label as tall ink ticks, and the example most similar to the question ringed. Under it, five small squares, one per repeat, filled when that repeat answered correctly. It is the study's own object: what each agent had in front of it when it answered. It appears in the hero (one saved question), in the explorer (every question) and nowhere else.

## Pass 2: critique against the defaults, then revision

| Part | Default it risked | Revision |
|---|---|---|
| Ground | First draft was a warm off-white near #F4F1EA with a serif display and a clay accent: AI-default look 1 | Cool paper #F0F4F6 from the accent's own neutral ramp; the serif is only the text face; no terracotta anywhere |
| Accent | A saturated blue or teal used for everything | Slate tide #496E79, muted, reserved for the filled button, links and focus; the charts get their own two validated series colors so the accent never means "BM25" |
| Hero | A big number with a small label and three stat tiles | The dealt centred hero carries a question as the h1 and the strip of one real saved question as its picture; the number sits in a sentence with its interval and denominator |
| Charts | Bars for each arm with a value on every bar | One interval chart of gaps against zero, with the 5-point margin as a band and the paper's +9.0 as one labelled mark; values labelled once, a table view beside it |
| Sections | Eyebrow, heading, two-line lede, three identical cards in every section | No eyebrows; each section has one form of its own: a two-row figure, a chart beside a table, a statement, a dark band with a grouped table, an app frame, disclosures |
| Copy | "Explore", "Learn more", hype words, invented metrics | Buttons are a verb and an object; every number comes from claims.json; the one admission (inconclusive, target missed) sits in the hero, not in a footnote |
| Motion | Fade-up on every section | The hero entrance (kit motion layer), the one dealt moment (word-highlight on the statement), the kit hover layer; the strips draw at rest; the explorer's replay of the five repeats is user-started, finite and pausable |
| Removed accessory | A decorative token-stream ribbon behind the hero | Cut: the strip in the frame already shows the token window |

## Design system

| Property | Value |
|---|---|
| Tool | Hand-written CSS on the starter's base.css; the taste kit's motion layer (assets/motion) and moments loader (assets/moments) copied unchanged into public/assets |
| Component library | none; patterns from /ui kit: segmented control (navigation/segmented-control) for the dataset filter, toggle buttons for the group filter, toast-free status line, skeleton for the explorer while loading |
| Icons | Lucide through `resources/icon.py svg` (arrow-right, download, play, pause, rotate-ccw, circle-alert), inline, currentColor |
| Fonts | Epilogue (variable) and Spectral, self-hosted from @fontsource |

## Spacing scale

| Token | Value | Usage |
|---|---|---|
| s1 | 8px | icon gaps, tick gaps, chip padding |
| s2 | 16px | paragraph spacing, control padding |
| s3 | 24px | card padding, grid gutter |
| s4 | 32px | between blocks inside a section |
| s5 | 48px | heading to content |
| s6 | 64px | section bottom padding |
| s7 | 96px | section top padding |

Exceptions: none.

## Typography

| Role | Size | Weight | Line height |
|---|---|---|---|
| Body (Spectral) | 18px desktop, 16px phone (14 Dec: on the 1.25 scale, and it lets the paper and rerun sections fit their phone screens) | 400 | 1.6 |
| Label (Epilogue) | 13px | 500 | 1.3 |
| Small (Epilogue) | 14px | 400 | 1.45 |
| Lead (Spectral) | 20px | 400 | 1.5 |
| h3 (Epilogue) | 25px | 500 | 1.2 |
| h2 (Epilogue) | 32px (phone 25px) | 500 | 1.15 |
| Display h1 (Epilogue) | 50px (phone 32px) | 500 | 1.08 |

## Color (60/30/10)

| Role | Value | Usage |
|---|---|---|
| Dominant (60%) | #F0F4F6 | page ground |
| Secondary (30%) | #E1E7E9 | explorer band, panels, table heads |
| Accent (10%) | #496E79 | the filled main button, text links, focus ring |
| Destructive | none | the site has no destructive action |
| On-accent | #F8FBFC | button label on the accent, 5.33:1 |
| Muted fg | #525D60 | labels and meta, 6.13:1 on the ground |
| Border | #B9C4C7 | hairlines; inputs also have a fill and a visible label |
| Ring (focus) | #496E79 | 3px outline, 2px offset, 5.33:1 on the ground |

Accent reserved for: the one filled button per view, text links, the focus ring. Never a chart mark.

## Copywriting contract

| Element | Copy |
|---|---|
| Primary CTA | Compare the two agents |
| Secondary CTA | Read the paper's claim |
| Export | Download this comparison |
| Empty state heading | No question fits these filters |
| Empty state body | Pick another dataset or group; all 180 questions stay in the list. |
| Error state | The saved results did not load, so the charts and the explorer are empty. The text above still holds every number. Retry, or open data.json from the source folder. |
| Destructive confirmation | none |

Tone: technical and dry (copy-registers technical-dry): exact, not cold; sure, not loud. "We" for the rerun, the agents as subjects in result lines. No humour.

## UI states

| Surface | Loading | Empty | Error | Populated | Partial or long | Disabled |
|---|---|---|---|---|---|---|
| Charts | skeleton block at the chart's final height, `aria-busy` on the status line | n/a (always 3 rows) | the error panel with Retry | interval chart and its table | long labels wrap under the row | n/a |
| Explorer list | skeleton rows | "No question fits these filters" with a reset button | the same error panel | 180 rows, 12 visible, scrolls inside a named region | long question text wraps to 3 lines | n/a |
| Explorer detail | skeleton strips | first question selected by default | same panel | two strips, outputs, evidence lists | long example text wraps | replay button disabled while no question is selected |
| Replay | n/a | n/a | n/a | steps through the 5 repeats, 900 ms each, then stops | pauses on a hidden tab | under reduced motion it shows all five at once |
| Export | n/a | n/a | the status line names the failure | downloads `memoryagentbench-two-windows-<id>.json` | n/a | disabled until data loads |

## Motion

- Hero entrance from the kit (`data-enter` on the hero, the m-enter head line): about 1.1 s once.
- One dealt moment: word-highlight on the statement section (dealt by `moments.mjs pick --page software`).
- Hover layer from the kit: buttons step 1px and press, links draw their underline, linked cards lift 2px.
- The replay in the explorer: user-started, finite (5 steps), pausable, stops on a hidden tab, skipped under reduced motion.
- Nothing fades in on scroll.

## Deal (taste kit)

Kind tech, page type software, site-kind tech. Hero `centred` (deal.mjs, software with ui). Nav `nav-cards` was dealt and re-dealt to `nav-centre` because the page has no photographs for the panel cards (sections.md section 2). Footer `footer-columns`, close `close-word`, rhythm `dark-band`, buttons `tonal`, mark `arc`. Palette and type come from the /ui steps above, not from `start.mjs deal`, because the study's accent has to pass the design registry; stated in TASTE_REVIEW.md.

## References used (read this session as text; no gallery pages were visited)

1. The taste kit's description of figma.com and x.ai (site/taste/references/layout-v4.md section 1): each section one or two screens tall, the hero alone on the first screen.
2. The kit's `hero-centred` recipe ("x.ai's hero", assets/layout via deal.mjs): a centred headline over one window that fills the rest of the first screen; the window here is the context strip.
3. MemoryAgentBench Table 18 and its sentence "RAG (83.0) significantly outperforms LC models (74.0)": the paper section shows exactly those two numbers and quotes the sentence once.
4. The dataviz skill's form and mark rules: an interval chart for paired gaps, one axis, recessive grid, a legend for two series, a table view.
5. The kit's word-highlight demo (assets/moments/word-highlight/demo.html): one statement of 12 to 40 words in its own section.

## Revision, 2026-12-14 (taste gate rounds 2 and 3)

- Hero follows the kit's centred structure (`.hero-text > .hero__c` plus the window); h1 "MemoryAgentBench reproduction: BM25 against long context".
- Explorer layout: filters and a paged question list (6 a page) in columns 1 to 6, the detail from column 7, the page's one split line; no scrolling list; repeat rows and legend as full-column rows.
- Type scale cut to 14, 16, 18, 20, 32 and 50 on desktop (25 for the phone h2); the 13 px labels moved to 14.
- Disclosures use a Lucide chevron after the summary text; closed disclosures take no layout space.
- The data file loads after the hero entrance ends (or 1.8 s) so the hero's words paint first on slow links.

## Revision, 2026-12-14 (depth round, recorded by the verifier)

- The Pass 1 sketch above shows the earlier sealed-run lead (+7.4 on 180). Since the amendment the hero lead is the pooled gap (1.1 points, -3.1 to +5.4, on 480 questions, below the paper's +9.0) and the held-out result (12.5 points, +4.2 to +20.6, on 99 questions), with the control line "long context 54.6%, BM25 55.7% on 480 questions" under it on every width (claims C21, C24, C30).
- The pill reads "A rerun of Table 18 in MemoryAgentBench"; the nav adds "Five sets" and "Sources".
