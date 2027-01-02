# Atlas — the plan

**Read this file first, every session. It is the only planning file that is
current.** Last updated 2026-12-31. Sections 1–2 are older; the log (section 8) is current.

Status of this plan: **APPROVED by the owner, 2026-11-12.** Work proceeds
through section 4 in order. **Since 2026-12-18 (D12): two tracks, product
(P1–P4) and research (R0–R4)**, designed in `docs/product-and-research.md`.

---

## 1. What Atlas is for

Atlas answers questions about a set of documents, shows the exact passages
each claim came from, and says how far to trust its own answer.

**Since 2026-11-20 (owner):** Atlas is built and judged as an
**enterprise-grade product** a company of thousands would buy, not a solo
project that does the basics well; its portfolio value follows from that.
Product, gaps and phases: `docs/enterprise-product.md`; **D8 approved
2026-11-20**: phases E1–E6 are milestones in section 3.

So the goal has two halves:

| Half | Meaning | State |
|---|---|---|
| **A. It works, and that is measured** | built, tested, live, costs known | **Done** — 20 of 20 |
| **B. It is seen and understood** | strangers get it in two minutes; the owner can present it; it stays alive without attention | **In progress** — see section 3 |
| **C. An enterprise product** (M9 2026-11-19; E1–E6 2026-11-20, D8) | sign-in and organisations, document permissions, a connector, governance, scale, quality loop | **In progress** — see M9 and E1–E6 |

Half A was the old roadmap. Half B is this plan.

## 2. Where it stands (checked 2026-11-12)

| | |
|---|---|
| Live site | https://atlas.hulage.in — console at `/app` |
| Live version | revision `atlas-api-00046-htz`, deployed 2026-11-14, carries every merged change up to T15 |
| Demo documents | DuckDB 2.0 manual — 226 pages, 3,975 passages |
| Measured quality | finds the right page **16 of 16**; answers stick to the pages **0.99**; answers correct **0.77** (16 test questions, 2026-11-03) |
| Cost | **₹0** while idle · about **₹0.20** per question · ₹6 per full test run |
| Speed | about 7 s typical, 14 s slow case; first visit after idle waits ~15 s |
| Code health | 892 automated tests, all passing on GitHub |
| Real use | **No question of any kind has reached the live site since 3 Nov.** The two invited friends sent 6 questions that day and never returned. |
| Money runway | Gemini prepaid balance was **₹161.51** when last seen (~4 Nov), auto-reload **on** (AutoPay, owner's decision 2026-11-18), so the site no longer stops at ₹0; visitor spend is held by the ₹10/day cap. |
| **The locked door** | **A visitor cannot ask anything without a personal key from the owner, pasted into Settings.** The landing page says "Open the console" and does not mention it. Anyone arriving from the README, the resume or the landing page meets "Not authorised". Found 2026-11-12; see decision D5. |

**The honest read.** The build finished on 24 Oct. Every session since has
been repair and polish with no milestone behind it — four changes shipped
for first-time visitors, and no first-time visitor has seen any of them.
The project does not need more building. It needs people, a way to present
it, and a way to leave it running safely.

## 3. The redesign

Three small milestones, in order. Ten checkboxes in total. Then the project
goes into maintenance and stops consuming sessions.

### M6 — A stranger gets it in two minutes

- [ ] **6.1** *(Paused until P1 ships, D12.)* A 90-second screen recording (question → answer → evidence →
      trust verdict) sits at the top of the README and on the landing page.
- [x] **6.2** The README's first screen is: what it is, one screenshot,
      three measured numbers, the live link. Every number quoted in README,
      landing page and pitch is checked against one source by the test
      suite, so they cannot drift again. **Done 2026-11-30:** live-console
      screenshot added; the landing hero line (tests, coverage, stages,
      release check) is now checked too. The video (6.1) can replace the still later.
- ~~6.3~~ Five outside people each ask at least two real questions in
      one visit. **Dropped by the owner 2026-11-30:** the testers have no time;
      the owner is away 3–15 Dec. Reopen if real visitors appear.
- ~~6.4~~ What those visits showed is written as at most five findings,
      and the top one is fixed and live. **Dropped with 6.3**; the findings below stay.
      **Findings, 2026-11-30 (T6), from the logs 27–30 Nov:**
      1. No invited person has asked a question: 0 outside questions, 0 phone
         visits (phones appear before the invite, and a test phone visit on
         30 Nov was logged), one outside desktop opened the console and left
         without asking. The invitation went unopened, not unanswered.
      2. The site works for a newcomer: console and landing page load on
         phone and desktop with the suggested question in view (checked 30 Nov).
      3. Strangers do find the landing page (~12 outside desktop visits, some
         from hulage.in and Google); none opened the console. Too few to act on.
      4. The owner's Drive-sheet answers took 6–15 s; the slowest (14 s)
         searched three times before answering (T47 traces it).
      5. The landing page still says "842 tests" (now 1,675): the drift 6.2 exists to stop.

### M7 — The owner can present it

- [x] **7.1** A one-page interview sheet: the 12 questions an interviewer
      will ask about Atlas, each with a three-sentence answer and the number
      behind it.
- [x] **7.2** A public case study, 800 words at most: the problem, three
      decisions the measurements overturned, what it costs to run.
- [x] **7.3** Fresh resume bullets with today's numbers, written here as
      text for the owner to paste (the resume lives in another project).

### M8 — It stays alive on its own

- [ ] **8.1** Money runway is known and safe: balance checked, auto-reload
      decided, and when the balance is gone the site says "demo paused"
      in plain words instead of failing.
- [x] **8.2** A weekly automatic check, costing under ₹1 a month, that
      contacts the owner only when something is wrong.
- ~~8.3~~ Loose ends closed and this file marked "maintenance". **Withdrawn 2026-12-18 (D12):**
      the project is active again; the three loose ends were all closed (O4, D3, D4).

### M9 — Ready for a 10,000-person company (opened by the owner 2026-11-19, D7)

Design and numbers: `docs/company-scale.md`. Measure before building.

- [x] **9.1** A pasted question with hidden characters (WhatsApp) reuses the
      earlier answer instead of paying again. Built and tested 2026-11-19;
      seen live 2026-11-28 (T44).
- [x] **9.2** Every answer's log line names the passages it read (IDs and a
      fingerprint, no text). Built 2026-11-19; seen in live logs 2026-11-28.
- [x] **9.3** Reuse measured on 48 rewordings of 16 questions, ≈₹0.01:
      **69% would reuse, 1 of 120 unrelated pairs would match wrongly**
      (rule: 3 of top 5 passages shared and the questions close in meaning).
- ~~9.4~~ evidence-based reuse → moved to **E2.5** (D8: behind permissions).
- ~~9.5~~ per-document permissions → became **E2.1–E2.4** (D8).

### E1–E6 — An enterprise product (approved by the owner 2026-11-20, D8)

Why and for whom: `docs/enterprise-product.md`. E1 design: `docs/e1-identity.md`.

**E1 Identity and tenancy** — two organisations cannot see each other's anything.
- [x] **E1.1** Organisations, workspaces, users, roles and service accounts
      stored; every request carries "who is asking"; today's keys keep working.
- [x] **E1.2** Every route checks it; listings private; isolation suite in CI.
- [x] **E1.3** Google sign-in, invitations, a members page in the console. **Done 2026-11-23.**
- [x] **E1.4** Live: migrated and deployed; a second organisation is refused live. **Done 2026-11-23.**

**E2 Document permissions** — a reader never receives a passage they cannot open.
- [x] **E2.1** Allowed groups on every passage; filter inside both searches. **Done 2026-11-23** (not live until T26).
- [x] **E2.2** Cache, source listings and citations respect it. **Done 2026-11-23** (not live until T26).
- [x] **E2.3** Delete a document, and its cached answers with it. **Done 2026-11-23** (not live until T26).
- [x] **E2.4** Adversarial suite (cached and reworded questions) passes live. **Done 2026-11-24** (15 of 15 live, zero leaks).
- E2.1–E2.3 are live since 2026-11-24.
- [x] **E2.5** Evidence-based reuse (old 9.4), permission-aware, behind a switch. **Done 2026-11-24** (off live; 53% of rewordings reused, 0 wrong of 210).

**E3 First connector** (choice settled by the owner's five conversations, O8).
- [x] **E3.1** Google Drive folder synced into a workspace. **Built 2026-11-27** (not live until T33).
- [x] **E3.2** Edits, deletions and Drive sharing followed. **Built 2026-11-27** (not live until T33).
- [x] **E3.3** A deleted or unshared page stops being answered within 15 min, measured. **Done 2026-11-28: about 3 minutes, live.**

**E4 Governance**
- [x] **E4.1** Append-only audit record with a retention setting. **Live 2026-11-28.**
- [x] **E4.2** Question text out of general logs. **Live 2026-11-28.**
- [x] **E4.3** Budget per workspace with a hard cap. **Live 2026-11-28** (T42, T43); a sheet stops with ₹0.25 left so it does not go over.
- [x] **E4.4** Admin console: sources, members, usage, spend. **Live 2026-11-30 (T48).**

**E5 Scale and reliability**
- [x] **E5.1** Keyword search inside the database; servers hold no state. **Live 2026-11-30 (T50)**; gate passed 40/40.
- [x] **E5.2** Shared answer cache across servers. **Live 2026-11-30 (T51, T52):** same question asked three times live — 13.0 s, then 0.28 s and 0.32 s from the cache.
- [x] **E5.3** Uptime and speed targets; 50 questions a second load test. **Done 2026-11-30 (T53):** 3,000 of 3,000 repeated questions at 50 a second, p95 227 ms; new answers top out near 0.3 a second (re-ranking on CPU). ≈₹20. Uptime only weekly-checked.
- [x] **E5.4** Backup with a timed restore drill; request tracing. **Done 2026-11-30:** backup (T45), passages drill 96 s, Firestore drill passed (every collection's count matched), tracing live (T47).

**E7 Inside the assistants people use** (opened by the owner 2026-11-28; `docs/e7-mcp-server.md`).
- [x] **E7.1** Atlas as an MCP server with personal keys; each person's assistant reads only what they can. **Built 2026-11-28** (live since T35).
- [x] **E7.2** A real MCP client searches the live site with a personal key; Drive sharing holds. **Done 2026-11-28.**
- ~~E7.3~~ Copilot Studio agent connected with a personal key. **Dropped by the owner 2026-12-16.** Never tried; reopen if a user of it asks.
- [ ] **E7.4** OAuth sign-in, so Claude.ai and ChatGPT connectors can add Atlas (when a user asks).

**E6 Quality loop**
- [x] **E6.1** Thumbs up/down and "wrong source" in the console. **Live 2026-11-28.**
- [x] **E6.2** Unanswered-questions report for knowledge owners. **Live 2026-11-28.**
- [x] **E6.3** 40-question set, release blocked on a drop, answers correct ≥0.85 (≈₹30). **Done 2026-11-29 (T46):** 40 of 40 correct; deploy refuses when answer code changes without a passing run.

### P1–P4 — The product track (approved by the owner 2026-12-18, D12)

Design, "done when" tests and order: `docs/product-and-research.md` §3 and §7.

**P1 Bring your own documents** — a stranger gets a cited answer on their own files within 5 minutes.
*Built as B1–B4 and live as B5 (log 19–22 Dec, row T56); waiting on a first real outsider.*
- [x] **P1.1** "New sheet" in the console: upload up to 20 files or 300 pages a person; unreadable files named.
- [x] **P1.2** A free allowance per person (proposed ₹3/day) inside the site cap; plain message when spent.
- [x] **P1.3** An empty sheet suggests three questions from the person's own files.
- [x] **P1.4** Product numbers recorded (time to first answer, second-day return, thumbs down, cost per person), no question text.

**P2 Run it yourself** — clone to first cited answer in 15 minutes, proven in CI.
- [x] **P2.1** Apache-2.0 licence; full git history scanned for secrets before announcing. **Done 2026-12-18:** 245 commits, nothing secret found.
- [x] **P2.2** One-command local start with a local search database and sample documents (`scripts/quickstart.sh`). **Built 2026-12-22.** ₹0 local embeddings stay parked; the user's Gemini key indexes.
- [x] **P2.3** Quickstart page (`docs/quickstart.md`), run in CI on every change with a stand-in model (`scripts/stub_model.py`) and a 15-minute limit. **Built 2026-12-22.** Real Gemini key run done 2026-12-22: cited answer in 209 s, 470,651 tokens indexed, about ₹6.

**P3 A trust badge you can count on** (from R2). **Parked 2026-12-22 by the owner:** R2 was stopped, so wait for real P1 users' questions to measure on.
- [ ] **P3.1** The badge states a measured accuracy from R2's calibration.
- [ ] **P3.2** Below a set confidence, Atlas holds back and says why.
- [ ] **P3.3** "This changed in a newer version" warning when documents contradict the model's memory.

**P4 Second connector** — only once two people ask for the same one.
- [ ] **P4.1** Confluence or SharePoint, chosen by demand.

### R0–R4 — The research track (approved by the owner 2026-12-18, D12)

Question: *when a RAG system says its answer is supported, how often is it right, and does that hold when the documents change version?* Hypotheses H1–H3 and rigour rules: `docs/product-and-research.md` §4–§5. Ceiling ≈₹850, every run asked.
- [x] **R0** Literature review (~30 papers), pre-registered analysis plan, go/no-go per question. ₹0. **Done 2026-12-18:** 47 papers; D13 approved.
- ~~R1~~ Drift benchmark, ~300 questions over three post-cutoff releases. **Dropped 2026-12-18 (D15, cost):** the two 40-question pilot sets are published instead.
- ~~R2~~ Main study, H1–H3. **Stopped 2026-12-18 by the registered pilot rule** (8% and 12% wrong); not replaced (D15).
- [x] **R3** Permission-safe reuse: a free written note comparing Atlas with the two 2026 papers (D13: no longer a study). ₹0. **Done 2026-12-22:** `docs/research/note-permission-safe-reuse.md`.
- [x] **R4** Preprint, open benchmark and code, or a written decision not to submit. **Done 2026-12-18:** no paper for now (D15); findings published as a free note, `docs/research/note-docs-newer-than-the-model.md`.

### The stop rule

**Nothing new is built** — no features, no polish, no research — unless
(a) it is a task in section 4, or (b) a real outside user hit it, or
(c) the owner opens a new milestone in this file. Good ideas go to the
parking lot in section 7 as one line, and the session moves on.

## 4. Task queue — do these in order

`Who`: **C** = Claude does it · **You** = only the owner can.

| ID | Task | Who | Cost | Done when | Ticks |
|---|---|---|---|---|---|
| ~~T1~~ | ~~Write the 90-second recording script and shot list~~ | C | ₹0 | **done 2026-11-12** — `docs/demo-script.md` | — |
| T2 | Record the screen following the script; share the file | You | ₹0.20 | video file exists | — |
| T3 | Put the video on README + landing, plus one still from it as the README screenshot; rebuild; deploy | C + You | ₹0 | visible on the live site | 6.1, 6.2 |
| ~~T4~~ | ~~Rewrite the README first screen; add the numbers check to the tests~~ | C | ₹0 | **done 2026-11-13** — 42 quotes checked; the screenshot comes with T3 | — |
| ~~T15~~ | ~~Let visitors ask the demo sheet without a key, ₹10/day cap~~ | C + You | ≤₹10/day | **done 2026-11-14** — live; a keyless question answered with 4 citations, faithfulness 1.0, ₹0.20 | — |
| ~~T5~~ | ~~Send the invitation in section 5 to five people — **no key needed** (T15 is live)~~ | You | ₹0 | **sent 2026-11-27** | — |
| ~~T6~~ | ~~Read the logs 3 days after T5; write the findings~~ | C | ₹0 | **done 2026-11-30**: five findings under 6.4; 0 of 5 testers visited | 6.3 |
| ~~T7~~ | ~~Fix the top finding: testers never opened the link; follow-up (O9); re-read the logs~~ | You, then C | ₹0 | **dropped 2026-11-30** with 6.3–6.4 | — |
| T53 | E5.3 load test (done 2026-11-30); owner does O3 balance, O6 codes. Video (O2, T3) paused until P1 ships; 8.3 withdrawn (D12, 2026-12-18) | C + You | ≈₹20 spent | O3 done | 8.1 |
| ~~T54~~ | ~~P2.1: Apache-2.0 licence, NOTICE for the fetched document sets, package metadata; scan all history for secrets~~ | C | ₹0 | **done 2026-12-18** — 245 commits scanned for 12 kinds of key and secret-named files: none found (only test placeholders and the example settings file); the wheel carries the licence | P2.1 |
| ~~T55~~ | ~~R0: literature review, pre-registered analysis plan, power estimate for R1, go/no-go per research question~~ | C, then You (read, D13) | ₹0 | **done 2026-12-18** — `docs/research/`; D13 approved | R0 |
| ~~T57~~ | ~~R1 pilot: 40 questions through the live set-up; Atlas must be wrong on 15–35%~~ | C | ≈₹27 spent | **closed 2026-12-18 (D15: no more research spend; free note written).** | **run 2026-12-18:** 3 of 40 wrong (8%) after A1 → registered "too easy"; 0 of 20 changed questions wrong; invented 2024 release dates in 4 of 20 answers. Re-pilot (D14) run the same day: 5 of 40 wrong (12%), still under the band → **R2 stopped by the registered rule**; closed-book check passed (model gives the old behaviour on 55%). Next waits on D15 (`docs/research/r1-pilot-results.md`) | R1 |
| T56 | P1 design: who may create sheets, limits, the allowance, what is recorded; then build P1.1–P1.4 | C, then You (deploy) | ₹0 build | design note approved, then P1's "done when" test passes — **design written 2026-12-19** (`docs/p1-own-documents.md`, build steps B1–B5); D16 approved; **B1 built 2026-12-19** (sign-up switch, personal organisations, limits, ₹2/₹5 allowance; off until B5); **B2 built 2026-12-20** (own-files screen, consent, per-file results, delete all, landing button, privacy section; B4's 30-day clean-up must land before the switch goes on, as the privacy page promises it); **B3 built 2026-12-20** (three suggested questions from the person's own passages, charged to their allowance, kept until the files change; the one real model call is part of B5's live check); **B4 built 2026-12-22** (files deleted 30 days after a personal sheet's last question, run once a day from the keep-warm call; sign-up, first upload, first answer, questions a day and came-back counts, shown on the owner's overview once SELF_SERVE_OWNER_ORG is set at B5's deploy; known: an emptied sheet still held one of the places — fixed 2026-12-31, it gives its place up until its next upload); **B5 live 2026-12-22** (switch on, 20 sheets; owner's test with a fresh Google account: sign-up to cited answer in **1 min 52 s**, ≈₹0.2; one real outsider still to come) | P1.1–P1.4 |
| ~~T8~~ | ~~Write the interview sheet~~ | C | ₹0 | **done 2026-11-13** — `learning/interview-sheet.md`, its numbers checked by tests | 7.1 |
| ~~T9~~ | ~~Write the case study; publish on the site~~ | C + You | ₹0 | **done 2026-11-13** — `docs/case-study.md`, linked from the landing page, live since 2026-11-13 | 7.2 |
| ~~T10~~ | ~~Write new resume bullets as text~~ | C | ₹0 | **done 2026-11-13** — `docs/resume-bullets.md`, its numbers checked by tests | 7.3 |
| ~~T11~~ | ~~Check what the site does when Gemini refuses for lack of credit; make it say "demo paused"~~ | C | ₹0 | **done 2026-11-13** — tested with a built refusal; live since 2026-11-13 | 8.1 (half) |
| T12 | Check the prepaid balance; decide auto-reload | You | your call | decision written in section 6 — **auto-reload decided 2026-11-18 (on)**; left: look at the balance once | 8.1 |
| ~~T13~~ | ~~Build the weekly health check~~ | C | <₹1/month | **done 2026-11-14** — every Monday 09:00 India, ≈₹0.87/month; the test alert reached the owner's inbox | 8.2 |
| T14 | Close the loose ends in 8.3 | C + You | ₹0 | all four struck through — three struck (O4 on 2026-11-19); left: "maintenance", last, once everything else is ticked | 8.3 |

| ~~T16~~ | ~~E1 design: model, sign-in, enforcement points, migration~~ | C | ₹0 | **done 2026-11-20** — `docs/e1-identity.md` | — |
| ~~T17~~ | ~~Build E1.1: tenancy store, principal on every request, migration~~ | C | ₹0 | **done 2026-11-21** — gate green; nothing enforced yet, so every key behaves as before | E1.1 |
| ~~T18~~ | ~~Build E1.2: route policy table, checks everywhere, isolation suite~~ | C | ₹0 | **done 2026-11-21** — isolation suite green on the laptop; CI runs it on push. Not live until T21 | E1.2 |
| ~~T19~~ | ~~Create the Google sign-in client id (O7)~~ | You | ₹0 | **done 2026-11-23** — id in the laptop `.env`; app in Testing (owner is a test user). Not in Secret Manager: the id is public, it goes in as a plain setting at T21 | — |
| ~~T20~~ | ~~Build E1.3: Google sign-in, invitations, members page~~ | C | ₹0 | **done 2026-11-23** — 56 sign-in tests green; console checked in a headless browser (light, dark, phone); the owner signed in with Google on the laptop and opened Members. Not live until T21 | E1.3 |
| ~~T21~~ | ~~Run the migration; deploy; live check with a second organisation~~ | C + You | ≈₹5/month | **done 2026-11-23** — migration wrote the public organisation, sheets default and duckdb, 5 keys; deployed with sign-in on; the owner, signed in to a second organisation "Live check", got "not found" on the public organisation's `default` sheet and an empty sheet list; a keyless visitor still got a cited demo answer. The new secret is the project's 8th active secret version, past the 6 free | E1.4 |

| ~~T22~~ | ~~E2 design: access lists, where they are enforced, cache, removal, migration~~ | C | ₹0 | **done 2026-11-23** — `docs/e2-permissions.md`; two choices wait on the owner (D9) | — |
| ~~T23~~ | ~~Build E2.1: access lists on passages, groups, filter in both searches, migration~~ | C | ₹0 | **done 2026-11-23** — 1296 tests green; a reader outside a group gets nothing from a group-only passage by either search, streamed or not; the deploy refuses until `scripts/migrate_acl.py --apply` has run. Not live until T26 | E2.1 |
| ~~T24~~ | ~~Build E2.2: cache key, source list, citations respect access~~ | C | ₹0 | **done 2026-11-23** — 1307 tests green; someone allowed less never gets an answer built for someone allowed more (typed, streamed, reworded, stale index, pre-E2 entry); same access still shares; the source list hides titles and counts; each protection was removed once to check its test fails. Not live until T26 | E2.2 |
| ~~T25~~ | ~~Build E2.3: change access, remove a document; decide one server or shared cache (priced first)~~ | C | ₹0 | **done 2026-11-23** — 1372 tests green, 8 of them against a real in-memory Qdrant; a removed or narrowed document stops being answered on every server through a per-sheet version (₹0, one Firestore read per question; no Redis, still two servers). Not live until T26 | E2.3 |
| ~~T28~~ | ~~Console: groups on the Members page; "who can read" and "remove" on each document in the sources pane~~ | C | ₹0 | **done 2026-11-24** — checked in a browser against a mocked server in light, dark and phone width; 1395 tests green. Phones have no source list (DESIGN §5), so the per-source control is tablet and desktop only. Not live until T26 | — |
| ~~T26~~ | ~~E2.4: adversarial suite in CI, migration run, deploy, live run with two test accounts~~ | C + You | a few paise | **done 2026-11-24** — live 15 of 15, zero leaks: an outsider got nothing from a group-only document asked the same, streamed, reworded or fishing, nor from its listing, readers or removal; the demo still answers. The live run found three bugs the suite missed, all fixed with a test each (#35 migration index, #36 new sheet's first upload, #37 uploaded documents' ids). The suite in CI is the 65 permission tests `make test` already runs | E2.4 |
| ~~T27~~ | ~~E2.5: evidence-based reuse behind a switch~~ | C | ≈₹1.5 (owner-approved) | **done 2026-11-24** — off by default (`REUSE_ENABLED`); against the live demo sheet 53% of 45 rewordings reused, 0 of 210 unrelated pairs served wrongly (docs/company-scale.md §9); the permission suite passes with reuse on and its fit check always saying yes. Built to code only, not deployed: nothing live changes while it is off | E2.5 |

| ~~T29~~ | ~~E3 design: Drive access, sharing → tokens, sync, freshness, what comes after~~ | C | ₹0 | **done 2026-11-27** — `docs/e3-drive-connector.md`, researched against Microsoft 365 Copilot connectors and Glean | — |
| ~~T30~~ | ~~Google Cloud setup for Drive: a separate Google Cloud project for Drive (so publishing sign-in never puts Drive up for Google's review), Drive API on, an OAuth client with `drive.readonly`, kept in Testing with you as test user; two secrets stored without showing them; a test folder with three Google Docs, one shared with a second address~~ | You | ₹0 (+≈₹10/month for two secret versions) | **done 2026-11-27** — project `atlas-drive-rush`, Drive API on, client in Testing, both secrets stored unseen, test folder with three Docs (one shared with a second address) | — |
| ~~T31~~ | ~~Build E3.1: connect a folder, first sync, Drive sharing → tokens, email/domain tokens, Google Group links~~ | C | ₹0 | **done 2026-11-27** — 1543 tests green; against a fake Drive synced into a real in-memory Qdrant, each person finds only what Drive shares with them, by both searches; unsharing and deleting take effect on the next sync; sharing the connector cannot read is never fetched; two protections removed once to check their tests fail. Every sync re-reads every file's sharing, so it does not depend on Drive's change feed. No console screen yet (T32). Not live | E3.1 |
| ~~T32~~ | ~~Build E3.2: change feed every 5 min, daily full check, console Drive panel~~ | C | ₹0 | **done 2026-11-27** — 1555 tests green; one Cloud Scheduler call every 5 min reads Drive's change feed and walks the folder only when a change concerns it, a full check at least daily; the call is refused unless Google signed it for the named scheduler account; console Drive panel checked in a headless browser against a stand-in server, light and dark; Drive sources marked in the list with no per-document access control. Not live | E3.2 |
| ~~T33~~ | ~~Deploy, connect your test folder, live unshare and delete test~~ | C + You | ≈₹10/month (two secrets) + paise | **done 2026-11-28** — live: the second address saw only the document Drive shares with it; a trashed document's passages were gone and an unshared one closed to that address 3 min 13 s and 2 min 55 s after the change in Drive, by the 5-minute check, no button pressed. Found and fixed (PR 44): a sheet with no description refused general-knowledge questions at the router | E3.3 |
| ~~T34~~ | ~~Build E7.1: MCP server (list sheets, list sources, search) and personal keys~~ | C | ₹0 | **done 2026-11-28** — real SDK client against the app with the auth middleware: tools see only the key owner's sheets and passages, Drive email tokens included; revoked key and removed member refused; session cookie refused; the real app served it locally (protocol 2025-11-25). Console dialog checked in a headless browser | E7.1 |
| ~~T35~~ | ~~Deploy; personal keys; live search from a real MCP client~~ | C + You | ₹0 + paise | **done 2026-11-28** — the official MCP client against https://atlas.hulage.in/mcp with two personal keys (read from files, never shown): your key found both your Drive documents and answered a Gandhi question from Gandhi's passages only; the second address's key listed the same two sheets but no sources on `drive-test` and got 0 passages for Gandhi and for Patel (unshared in T33) | E7.2 |
| ~~T36~~ | ~~Build E4.1 + E4.2: audit record (who asked or changed what, when, where; retention 7–3650 days, default 90) and question text out of the general logs~~ | C | ₹0 | **done 2026-11-28** — every question (console, API, MCP) and every change is recorded with who, sheet and outcome, refusals included; only org admins read it (Members → Activity); entries expire by the setting; log lines show "[withheld, N chars]" instead of questions. Checked in a headless browser | E4.1, E4.2 |
| ~~T37~~ | ~~Deploy; Firestore expiry for audit entries; check Activity live~~ | C + You | ₹0 | **done 2026-11-28** — your sign-in and your question appeared in Members → Activity; Firestore's expiry policy is active; the live log lines for that question read "[withheld, 37 chars]" and no log line holds its text | E4.1, E4.2 |
| ~~T38~~ | ~~Build E6.1 + E6.2: feedback under every answer; admins' unanswered-questions list~~ | C | ₹0 | **done 2026-11-28** — thumbs up/down with a reason (wrong answer, wrong source, didn't answer, other) and an optional comment, kept in the audit record; every question a sheet could not answer (console, API, cached or streamed) is noted; Members → Unanswered questions groups them by sheet and wording, most asked first, with who and why. Checked in a headless browser | E6.1, E6.2 |
| ~~T39~~ | ~~Deploy; check feedback and Unanswered questions live~~ | C + You | ₹0 + paise | **done 2026-11-28** — live: "What is the parental leave policy?" and "DOB of Mahatma Gandhi" each appeared under Unanswered questions as "not in the documents" (the Gandhi document has no birth date, checked); answered questions did not. The thumbs-down was not clicked live; its path is the audit record already proven live in T37 | E6.1, E6.2 |
| ~~T40~~ | ~~Clear the three parked Drive items: re-embed only when a file's text changes, run syncs inside their request under a time limit, carry a cut-short pass over to the next~~ | C | ₹0 | **done 2026-11-28** | E3.2 |
| ~~T41~~ | ~~Deploy; check "Sync now" finishes and an unshare re-embeds nothing live~~ | You + C | ₹0 | **done 2026-11-28** — live: Sync now finished inside its request (3.9 s) and refreshed the list; 5-minute checks clean. The sharing check never reached the two synced files (their Drive version did not move in two tries), so it rests on the unit and integration tests | E3.2 |
| ~~T42~~ | Build E4.3: a daily spending limit per sheet, in rupees, inside the overall limit; questions, uploads, MCP searches and Drive syncs all charged and stopped | C | ₹0 | built 2026-11-28 | E4.3 |
| ~~T43~~ | Deploy; set a tiny limit on a test sheet and see it refuse a new question live. Live 2026-11-28: a ₹0.49 limit answered one question, refused the next, stopped at ₹0.33 | You + C | paise | done 2026-11-28 | E4.3 |
| ~~T44~~ | Fix three faults before T6: the console names both spending limits (not "wait a minute"); a sheet whose collection was deleted reads as empty and an upload makes it again; hidden-character reuse checked live | C + You | paise | done 2026-11-28 (deleted collection tested, not tried live) | 9.1 |
| T45 | Daily backup of passages (Qdrant → private bucket, 14 days) and Firestore (its own daily backup, 7 days); restore drill that checks and deletes its copy | C + You | ≈₹2/month | live 2026-11-29: job and 3 am schedule ran; drill from the bucket passed (8,023 passages, 115 s); Firestore drill passed 2026-11-30 (10 collections, counts equal, scratch copy deleted) | E5.4 |
| T46 | Release gate: 40 questions with key facts; deploy refuses unless 85% are correct with no drop since the last pass, re-run only when answer code or models change | C | ≈₹27 | done 2026-11-29 — 40 of 40 correct, completeness 0.77; deploy check proven both ways; refusal-with-a-note now counted as a refusal (live at next deploy) | E6.3 |
| T47 | Request tracing: one id on every log line, the audit entry and Cloud Run's trace; step times and refusals per question; `scripts/trace_request.py` reads it back | C + You | ₹0 | live 2026-11-30: trace field, severity and per-step times seen on a live question (9 s, 5.5 s of it searching) | E5.4 |
| T48 | Build E4.4: Admin page with tabs (Overview · People · Sheets & spend · Questions); Overview shows each sheet's documents, passages, Drive sync, questions a day, people, unanswered and spend for 7 days | C + You | ₹0 | live 2026-11-30; checked in a headless browser (desktop, phone) and against live records (read-only): drive-test 11 questions, 6 unanswered, ₹0.47 on 28 Nov | E4.4 |
| T50 | Build E5.1: keyword search as Qdrant sparse vectors, one `__kw` collection per sheet; deploy fills it | C + You | ≈₹13 | built 2026-11-30: 8,023 passages filled; release gate 40/40, completeness 0.77 → 0.80; live 2026-11-30, keyword collections filled by the deploy | E5.1 |
| T51 | Build E5.2: answer cache shared through Firestore (`atlas_answer_cache`, expiry policy on) | C + You | ₹0 | built 2026-11-30: one server's answer read by another against live Firestore; live 2026-11-30, answers written | E5.2 |
| T52 | Fix: a server's first question read the sheet's access tokens before its listing existed, so its stored answer sat under a key nothing asked for; deploy | C + You | ₹0 | found live 2026-11-30 (same question twice, two cache entries); regression test fails without the fix; live 2026-11-30: second ask served from the cache in 0.28 s | E5.2 |

E3 (Drive) is done; the owner chose MCP next (D11, 2026-11-28). E4.3 is live and checked (T43). T44 live. T45 backups live; T46 release gate in place; Firestore restore drill once its first daily backup exists. Next T6 on or after 2026-11-30 — read invitees' questions in Members → Activity, not the logs. T6 is due on or after 2026-11-30. Left from T21 for the owner: Google's Branding page (homepage and `/privacy`) and Publish app (O7). Older Claude tasks still wait on the owner: T3 on the video (T2), T6 on the invitations (T5) plus three days, T14 on everything else being ticked. T12 is yours too.

## 5. The owner's list — things only you can do

- [x] **O1 — Send the invitation (T5).** **Sent 2026-11-27.** Five people, any mix of engineers
      and friends. **Ready now:** no key needed, the demo sheet answers
      anyone (₹10/day cap; about 3 questions a minute per visitor). Send by
      WhatsApp, LinkedIn or email, or post once on LinkedIn. Paste this:

      > Hey! I built a tool called Atlas that answers questions about a
      > technical manual (DuckDB, a database tool). It shows exactly which
      > page each sentence came from, and how much to trust the answer.
      > Could you try it for 2 minutes? No sign-up needed.
      >
      > 1. Open https://atlas.hulage.in/app
      > 2. Press the suggested question on the screen.
      > 3. Then try one or two of these, or ask your own:
      >    • How do I read a CSV file in DuckDB?
      >    • Does DuckDB support CREATE TRIGGER?
      >    • Can a DuckDB schema contain another schema?
      >    • How do you list the triggers in a DuckDB database?
      >    • How do I send every DuckDB change into Kafka? (a trick question:
      >      the manual doesn't cover it, so it should say so instead of
      >      making something up)
      > 4. Click the little numbers in the answer to see the page it came from.
      >
      > Then just tell me the first thing that confused you. That's the only
      > feedback I need 🙂

      Afterwards: forward any replies to Claude and say the date you sent it.

- [ ] **O2 — Record the 90-second video (T2).** The script is ready: `docs/demo-script.md`.
- [ ] **O3 — Look at the Gemini prepaid balance once (T12).** Auto-reload is
      decided: on (AutoPay). Planned for the weekend of 21–22 Nov.
- [x] **O4 — Revoke the old Gemini key.** **Done 2026-11-19**; the live site
      answered a real question afterwards.
- [x] **O5 — Put the new Gemini key into sextant.** **Done by the owner
      before 2026-11-19.**
- [ ] **O6 — Five recovery-code files in Downloads:** save to a password
      manager, then delete them.
- [x] **O7 — Google sign-in client id (T19), ₹0.** **Done 2026-11-23.** The
      client secret was shown once and then deleted and replaced; Atlas never
      uses it, so it is stored nowhere. Left for T21: add the homepage and
      privacy page on Google's Branding page, then press Publish app.
- [ ] **O8 — Five short conversations** (no longer blocks E3: Drive chosen 2026-11-27, D10; still worth doing before choosing what follows Drive, D11) with people who run
      internal tools: where docs live, how people find answers, what would
      stop their security team, what they would pay per user per month.
- [x] **O9 — Follow up with the five testers (T7).** **Sent 2026-11-30.** One personal message each,
      not a group post. Paste this:

      > Quick nudge on Atlas, it takes one minute and no sign-up: open
      > https://atlas.hulage.in/app on your phone or laptop and press
      > "Try it". If you have one more minute, ask it anything about
      > DuckDB. Tell me the one thing that confused you.

## 6. Decisions waiting on you

| # | Decision | Claude's recommendation |
|---|---|---|
| D1 | ~~Approve this plan, or change M6–M8~~ | **Approved as is, 2026-11-12** |
| D2 | ~~Gemini auto-reload: on or off~~ | **Decided 2026-11-18: on** (AutoPay). Claude had recommended off |
| D6 | **What comes after M8?** Options: **(a)** two small first-visit fixes, ₹0: the daily-cap message says "demo paused until tomorrow" instead of "wait a minute", and the ~15 s wait after idle is measured to find where it goes (every page already wakes the same server, so the cause is unknown) · **(b)** M9: raise "answers correct" from 0.77 to 0.85 on a 40-question test set, about ₹30 of test runs · **(c)** a second public manual so Atlas is not DuckDB-only, a few ₹, priced before starting · **(d)** visitors try one small document of their own, capped — biggest, riskiest | **(a) now, before the weekend visits; then (b) after T6**, unless the findings point elsewhere. 0.77 is the number an interviewer will push on |
| ~~D7~~ **Decided 2026-11-19: yes, M9 opened** | **Open M9 "Ready for a 10,000-person company"?** Reuse the evidence an answer needs instead of the exact question text, then per-document permissions. Steps S1–S5 and costs in `docs/company-scale.md` | **Yes, measure first:** S1–S2 (≈ ₹3) decide whether S3 is worth building; S4 (permissions) is the blocker for any real company either way. S0 (clean pasted text) is a real-user fix and needs no decision |
| ~~D8~~ **Decided 2026-11-20: yes, approved** | **Adopt the enterprise phases E1–E6** in `docs/enterprise-product.md` as the plan after M9's first three boxes? Order: identity and organisations → document permissions → Google Drive connector → audit and team budgets → scale and reliability → quality loop. Evidence reuse (9.4) moves behind permissions. Each phase becomes a milestone with its exit test; the footer's denominator grows when approved | **Yes, and start E1 now.** Every later piece (permissions, budgets, audit) needs "who is asking", which does not exist today. Do the five short conversations in section 6 of that note before E3 picks a connector |
| ~~D9~~ **Decided 2026-11-23: yes to both** | **E2's two choices** (`docs/e2-permissions.md` §2): (a) organisation admins read only the documents their groups allow, no bypass; (b) a new upload is open to everyone on its sheet unless the editor narrows it | **Yes to both.** (a) matches Google Drive and what security teams ask for; (b) keeps today's behaviour, so nothing breaks for current users |
| ~~D10~~ **Decided 2026-11-27: Google Drive first** | Which connector first (E3)? | The owner chose Drive without waiting for the five conversations; their company's Copilot setup (SharePoint/OneDrive, Confluence, Jira, Teams, MCP servers) is the reference in `docs/e3-drive-connector.md` §2 |
| D11 | **After Drive, which next?** *(Next decided 2026-11-28: MCP server, E7.)* And whether to pay the yearly Google security assessment (≈₹45,000/year, reported) to let any company connect Drive, or rely on companies marking Atlas "Trusted" | **Next: Atlas as an MCP server, then Confluence** (`docs/e3-drive-connector.md` §7). **Assessment: not yet** — only when a paying company refuses the Trusted route |
| ~~D17~~ **Decided 2026-12-24/25: yes to (1), (2) ≈₹60 and (3) Ollama; arXiv account created, endorsement to check at first submission** | **Preprint and LinkedIn post in the second week of January** (owner's direction 2026-12-23; reverses D15's "no paper for now"). Plan: `docs/research/plan-preprint-jan-2027.md`. Choices: (1) adopt the two-week plan; (2) spend ≈₹60 in four ₹15 steps, each asked (+₹15 to deploy the fixes), or the ₹0 version; (3) install Ollama and three small open models (≈8 GB) on the Mac; (4) arXiv first, Zenodo if an endorsement is needed; the owner is sole author with Claude's role disclosed | **Yes to all; the ≈₹60 version.** Without a held-out Gemini test set the main claim is untested, and every step has a stop rule |
| ~~D12~~ **Decided 2026-12-18: yes to all five; Apache-2.0** | **Two tracks, product and research** (owner's direction 2026-12-18; draft in `docs/product-and-research.md`). Five choices: (1) adopt P1–P4 and R0–R4 as milestones, in the order of §7; (2) licence for the public repository; (3) research spend ceiling ≈₹850, each run still asked; (4) pause the video (6.1) until P1 ships and withdraw "maintenance" (8.3); (5) the owner labels 60 benchmark items in R1 (≈2 hours) | **Yes to all; Apache-2.0.** Start with R0 and the licence: both ₹0, and R0 may cut a research question before anything is spent. P4 waits for two people asking for the same connector |
| ~~D16~~ **Decided 2026-12-19: yes to all five** | **P1 "bring your own documents"** (`docs/p1-own-documents.md` §8). Five choices: (1) anyone with a Google account may sign up, behind an on/off switch; (2) ₹2 a day per person inside ₹5 a day for all strangers together (worst case ≈₹150 a month, ₹0 with no users); (3) 1 sheet, 20 files, 100 pages, 10 MB a file, 50 self-serve sheets in total; (4) sheets deleted after 30 days without a question; (5) Word files later | **Yes to all five.** Everything reuses built and tested parts (organisations, nested spending limits, deletion); the switch can turn it off in one setting |
| ~~D15~~ **Decided 2026-12-18: (c), no more research spend** | **The re-pilot also came in under the band (12%), so the registered rule stops R2. What should the research track do now?** (a) Build the full R1 question set anyway (≈₹100) and publish it on its own · (b) pre-register a new study of the one real effect found: invented side details from the model's memory (6 of 49 answers), ≈₹300–700 · (c) write up the pilot findings as a short public note (₹0), pause research, and move to product P1 | **(c) now, (b) later.** The findings are worth a note today; the side-detail study needs P1's real questions to be more than a lab result. (a) alone publishes a set that this system finds too easy |
| ~~D14~~ **Decided 2026-12-18: yes** | **Re-pilot once, as registered (≈₹16)?** The pilot found Atlas too accurate to study (8% wrong, 0 of 20 on changed behaviour). Re-pilot with 40 harder questions (false premise in the 1.x style, multi-page, "what does this query return") plus the closed-book freshness check. If still under 15%, R2 stops and the benchmark is reported alone | **Yes.** It is the registered next step; the alternative is stopping R2 on one easy question set |
| ~~D13~~ **Decided 2026-12-18: yes to all three** | **R0's verdict** (`docs/research/r0-literature-review.md`, first page). Three changes: (1) narrow the main question to "do trust signals survive real version changes", testing existing signals instead of inventing one (H2 is published); (2) replace R3 with a free note (both reuse ideas published in 2026), saving ≈₹50; (3) open R1 with a ≈₹15 pilot that stops the research spend if Atlas is wrong on under 15% of questions | **Yes to all three.** The narrowed question is the part no paper found covers; the pilot protects the ₹700 |
| D3 | Old FastAPI documents: keep or delete | **Decided 2026-11-13: keep** |
| D4 | "Depth setting ignored on a repeat question" | **Decided 2026-11-13: accepted** — known, never hit a real user |
| ~~D5~~ **Decided 2026-11-13: yes, ₹10/day cap; task T15** | **Let visitors ask the demo documents without a key?** Today nobody can try Atlas unless you hand them a key. | **Yes, with a hard limit:** no key needed for the demo documents only, capped at about **₹10 a day** in total and a few questions a minute per visitor; uploads and everything else stay key-only. Worst case ≈ ₹300 a month if someone abuses it every day; the cap can be lowered or switched off in one setting. If no: every invitation and the README must say "ask me for a key". This would become a new task before T5. |

Write the answer in the table when decided. Claude never decides these.

## 7. Parking lot — not scheduled, one line each

- A description for every uploaded set of documents, learned automatically
- Better handling of PDFs with tables
- Per-user usage page in the console
- Test-set upload for a visitor's own documents
- Moving the search database nearer the server (about 25% faster)
- Keyboard shortcut help in the console · `make demo`
- Research ideas: see `planning/BACKLOG.md` under *Ideas*
- A signed-in person from another organisation cannot open the public demo sheet (their list is their own organisation's); visitors without an account can
- Sign-in attempts (`/auth/google`) have no per-visitor limit; a refusal costs ≈₹0, so low priority
- A refusal that cites the passages it checked counts as an answer, so it is missing from the unanswered-questions list (R1 pilot, dp-036, dr-037)
- Atlas refuses questions whose answer spans two pages when retrieval finds only one, and refuses false-premise questions instead of correcting the premise (re-pilot dr-014, dr-023, dr-027)

## 8. Log — one line per session, newest first

- 2027-01-02 — Owner briefing, ₹0: "Use of AI" written as the owner's first-person statement (for the owner to confirm); plain-words recap of 18 Dec – 2 Jan in `docs/research/two-weeks-explained.md`; built PDF committed for reading. Owner reviews today.
- 2027-01-02 — Reviewer-2 pass, ₹0: independent agent review ("major revision, fixable in text", no number mismatches); paper revised to draft 2: headline softened, Gemini split shown not robust, six undisclosed weaknesses now stated, 5 verified references added.
- 2027-01-02 — Second judge, ₹0: Claude labelled the 60 blind (registered first); agrees with the Gemini judge on 53 of 60, all 7 disagreements the judge passing what Claude fails (p = 0.016), so the judge may be lenient; stated in the paper's limitations, no verdict changed.
- 2027-01-01 — 60-label sheet, ₹0: draw rule registered (20 per model, writer and judge hidden), sheet and agreement script built; then skipped by the owner's choice (D-0228), recorded as a deviation in the plan and the paper's limitations.
- 2027-01-01 — Label check, ₹0: owner agreed with all 20 sampled closed-book labels (rule was 3+ disagreements → second pass), so H4 labels stand; paper and results updated. Left: owner's 60 judge labels, AI-use wording, release tag.
- 2026-12-31 — Paper gaps, ₹0: related work rewritten from Q-CARE's and Mohammadi's main text (three earlier claims corrected); 8 references filled from arXiv, 1 wrong one dropped; repo link and registration commits cited. Left: owner's labels, AI-use wording, release tag.
- 2026-12-31 — Paper draft 1, ₹0: full LaTeX draft with the "signals depend on the writer" framing (owner agreed); builds to 7 pages; TODOs: owner's 60 labels, 20-label check, related-work full texts, reference authors, repo link.
- 2026-12-31 — A2 analysis, ₹0: closed-book answers labelled by three Claude passes (rubric registered first); H4, H5, H6 all not confirmed; coverage beats faithfulness for Gemini only (+0.21), so a "depends on the writer" reframing is proposed. Owner checks 20 labels.
- 2026-12-31 — Step C, ≈₹23.91 (₹40 approved): both fixes on, same passages; H6 not confirmed (incomplete 6 → 8, p = 0.94) though unsupported claims fell 4 → 1; fixes stay off, no release check needed. Gemma judging skipped.
- 2026-12-31 — Build track restarted beside the paper, through the agent team: an emptied personal sheet now gives its place up (delete all, 30-day clean-up or last file deleted); P1 boxes ticked. ₹0.
- 2026-12-31 — Llama's last 40 judged, ≈₹5.53 (₹6 approved): on all 108 answerable, Llama 76 correct, faithfulness AUROC 0.76 vs coverage 0.66; Gemini 0.48 vs 0.69.
- 2026-12-31 — Llama judged on 80 of 120, ≈₹11.31 (₹15 approved; budget stop held the last 40): like Qwen, faithfulness flags most of Llama's wrong answers (AUROC 0.73) and many right ones; for Gemini only coverage helps.
- 2026-12-31 — Qwen's 120 answers judged, ≈₹13.59 (₹15 approved): correct 68 of 108 answerable vs Gemini 97; for Qwen faithfulness does flag wrong answers (AUROC 0.78), unlike Gemini — the title may hold only for strong writers.
- 2026-12-31 — Local models with live passages, ₹0 (≈2 h 20 min): 3 writers × 120 test questions; Llama and Gemma never refuse (6 of 6 unanswerable answered), Qwen refuses 15; Qwen and Llama leave most answers uncited.
- 2026-12-30 — Gemini closed-book, ≈₹0.99 (₹3 approved): 97 changed questions without documents; dt-030 looks memory-driven wrong, dt-061 confirms a likely judge mistake.
- 2026-12-30 — Closed-book run, ₹0: 3 local models answered the 97 changed questions without documents; on hand look, 1 of Gemini's 3 wrong-fact answers matches the old 1.5 answer the local models give, and 1 looks like a judge mistake (owner to label).
- 2026-12-30 — Step B last batch, ₹13.44: all 120 test questions answered by Gemini; wrong on 11 of 108 answerable, faithfulness 1.0 on all 9 wrong answers; coverage flagged 3 of 6 incomplete.
- 2026-12-30 — Step B batch 1 (40 questions), ₹14.12: 34 correct, 2 incomplete; 80 of 120 done, Gemini wrong on 5 of 72 answerable.
- 2026-12-30 — Step A repeated with live settings, ₹13.49: on key facts Gemini is correct on 33, incomplete 1, contradicted 1, routed out 1 (≈8% wrong on answerable).
- 2026-12-30 — Step A: Gemini on 40 frozen test questions, ₹13.46, but on the local keyword index (caught after, free check), so exploratory and to be repeated; research runs now refuse non-live settings; 11 answers miss a key fact yet score 1.0 on faithfulness and coverage; money re-forecast (≈₹188 left at measured rate, ≈₹123 on the cheaper path). Agent team set up (6 roles).
- 2026-12-30 — Fixes 1 and 2 built behind switches (off by default); Qwen tuning pass on the design set: unsupported dates 19 → 0, refusals 11 → 6, 4 new junk answers; closed-book mode added to the study script. ₹0.
- 2026-12-25 — Ollama + 3 pinned local models; steps E–F approved (≈₹30); 120 test questions drafted, owner review found no problems, set frozen by hash; local-writer harness and coverage check built; 30-answer smoke run. ₹0.
- 2026-12-24 — D17 spend approved (≈₹60); literature update (coverage idea is Q-CARE's, size direction contested) and amendment A2 registered before new data. ₹0.
- 2026-12-23 — Two-week preprint plan drafted (D17 waiting): paper, hypotheses H4–H6, day-by-day research and developer work, ≈₹60. ₹0.
- 2026-12-22 — R3 done: free note comparing Atlas's reuse with GroundedCache and Permission-Aware Answer Caching; P3 parked by the owner. ₹0.
- 2026-12-22 — P2 real-key run: fresh clone to cited answer in 209 s (~₹6); a dropped GitHub download now retries.
- 2026-12-22 — P2.2–P2.3 built: `scripts/quickstart.sh`, quickstart page, CI job with a stand-in model; fresh clone to cited answer proven locally and in the console. ₹0.
- 2026-12-22 — P1 B5: self-serve switched on (20 sheets); fresh-account test reached a cited answer 1 min 52 s after sign-up. ≈₹0.2.
- 2026-12-22 — P1 step B4 built: 30-day clean-up of personal sheets and the strangers' numbers on the owner's overview, tested with a fixed clock and checked headless on four screens. ₹0.
- 2026-12-20 — P1 step B3 built: three suggested questions from a person's own files, tested with a stand-in model and checked headless on four screens. ₹0.
- 2026-12-20 — P1 step B2 built: own-files screen, consent box, delete all, landing button, privacy section; checked headless on desktop and phone, light and dark. ₹0.
- 2026-12-19 — D16 approved; P1 step B1 built: self-serve switch (off), personal organisations, per-person limits, nested ₹2/₹5 allowance. ₹0.
- 2026-12-19 — P1 design written (personal organisations, ₹2/₹5 nested allowance, 30-day clean-up, B1–B5); waits on D16. ₹0.
- 2026-12-18 — D15 (c): research spend stopped, R1/R2 dropped, R4 closed with a free note; P1 design next. ₹0.
- 2026-12-18 — D14 re-pilot: 12% wrong, R2 stopped by the registered rule; 0 of 49 changed answers wrong from memory; D15 opened. ≈₹13.
- 2026-12-18 — D13 approved, R0 ticked; R1 pilot run: 8% wrong after amendment A1, too easy; re-pilot waits on D14. ≈₹13.5.
- 2026-12-18 — R0 written: 47 papers, verdict (narrow H2, drop R3 as research, add a pilot) and pre-registered plan; waits on D13. ₹0.
- 2026-12-18 — D12 approved: P1–P4 and R0–R4 added, 8.3 withdrawn, video paused; P2.1 done (Apache-2.0, history clean). ₹0.
- 2026-12-18 — Owner set two tracks (product and research); draft plan for D12 written, nothing scheduled yet. ₹0.
- 2026-12-16 — Owner back: site, weekly checks and nightly backups all fine over the trip; Copilot Studio (E7.3) dropped; video is next. ₹0.
- 2026-11-30 — E5.3 load test live: 50/s repeated questions without an error; new answers cap near 0.3/s. ≈₹20.
- 2026-11-30 — Testers dropped (6.3, 6.4, T7) by the owner; three-day plan T53 before travel 3–15 Dec. ₹0.
- 2026-11-30 — E5.1 live; E5.2 live with a first-request cache-key bug, fixed as T52 (waits on a deploy). ≈₹0.2.
- 2026-11-30 — T51 built: answers shared across servers through Firestore. ₹0.
- 2026-11-30 — T50 built: keyword search in Qdrant; release gate 40/40 with it. ≈₹13.
- 2026-11-30 — 6.2 done: README screenshot; landing hero figures checked by tests (1,600+ tests, 90%+ coverage, 6 stages, 40/40). ₹0.
- 2026-11-30 — Follow-up sent (O9). T48 built: Admin page with an Overview of sources, people, usage and spend. ₹0.
- 2026-11-30 — T6 done: 0 of 5 testers visited; site checked working on phone and desktop; follow-up is O9. ₹0.
- 2026-11-30 — E5.4 done: T47 live; full restore drill passed, Firestore included, nothing left behind. ₹0.
- 2026-11-29 — T47 built: request tracing (id on Activity entries, step times per question, Cloud Run trace, severity). ₹0.
- 2026-11-29 — T46 done: release gate, 40 of 40 correct (completeness 0.77); deploy refuses on unchecked answer changes. ≈₹27.
- 2026-11-29 — T45 live: daily backup job ran twice (once by its schedule); restore from the bucket checked, 115 s, nothing left behind. ₹0.
- 2026-11-28 — T45 built: daily backups; live passages dumped (37 s) and restored, checked and deleted (96 s), no problems. 9.2 ticked. ₹0.
- 2026-11-28 — T44 done: live console carries both limit messages; sheet limit refusal still coded right. Paise.

- 2026-11-28 — T44 built: console names both spending limits; deleted collection no longer breaks a sheet for good; hidden-character reuse seen live. Not live. Paise.

- 2026-11-28 — T43 done: stricter sheet limit live; ₹0.49 limit answered once, refused the next new question, stopped at ₹0.33. Paise.

- 2026-11-28 — T43 half done: sheet limit refused a new question live; one question had run past a ₹0.01 limit, so sheets now stop with ₹0.25 left (not live). Paise.

- 2026-11-28 — T42 built: per-sheet daily spending limit (rupees) with today's spend per sheet in Members. Not live. ₹0.

- 2026-11-28 — T41 closed: sharing check not seen live (no change reached the synced files); covered by tests. ₹0.

- 2026-11-28 — T41 half done: Sync now finishes inside its request live (3.9 s); sharing check needs an address without folder access. ₹0.

- 2026-11-28 — T40 built: Drive re-embeds only on new text, syncs run inside their request with time limits, cut-short passes resume. Not live. ₹0.

- 2026-11-28 — T39 done: Unanswered questions live; two questions the documents do not cover listed, answered ones not. Paise.

- 2026-11-28 — T38 done: feedback under every answer and an unanswered-questions list for admins, both in the audit record. Not live. ₹0.

- 2026-11-28 — T37 done: audit record live (Members → Activity), Firestore expiry on, questions withheld from live logs. ₹0.

- 2026-11-28 — T36 done: audit record (questions and changes, who/when/where, admin-only, retention setting) and questions withheld from general logs. Not live. ₹0.

- 2026-11-28 — T35 done: MCP server live; two personal keys showed each person's assistant only what Drive shares with them. Paise.

- 2026-11-28 — T34 done: Atlas as an MCP server (`/mcp`, three read-only tools) with personal keys that act as their owner, Drive sharing included; console "AI assistants" dialog. Not live. ₹0.

- 2026-11-28 — T33 done: Drive live; trash and unshare reached Atlas in about 3 min with no button pressed; an undescribed sheet no longer refuses general questions at the router (PR 44). ≈₹10/month for two secrets.

- 2026-11-27 — T32 done: 5-minute Drive pass through Drive's change feed (walks only when the folder is touched, full check daily), scheduler-only route checked against Google's signature, console Drive panel, Drive sources marked in the list. Not live. ₹0.

- 2026-11-27 — T31 done: Drive connect/sync/disconnect routes, Drive sharing → `email:`/`domain:`/`all`/linked-group tokens, the sign-in cookie now carries the verified email and domain, refresh tokens sealed with a separate key. Found: Drive must live in its own Google project so publishing sign-in is not held up by a restricted-scope review. Not live. ₹0.

- 2026-11-27 — Invitation sent (T5). Owner chose Drive for E3 (D10). T29 done: `docs/e3-drive-connector.md` — per-user Drive access in Testing (₹0; publishing needs a ≈₹45k/year assessment, D11), Drive sharing mapped to new `email:`/`domain:` tokens, change feed every 5 min, fail closed. ₹0.

- 2026-11-24 — T27 done: evidence-based reuse behind `REUSE_ENABLED` (off). Three measured runs: the fit check judged truth from memory (rejected DuckDB 2.0 answers) until told not to, then passed §7's hard pair twice, so the meaning bar went 0.85 → 0.88: 53% of rewordings reused, 0 of 210 wrong. ≈₹1.5, approved.

- 2026-11-24 — T26 done: acl migration run (7,995 passages given `all`), E2 deployed, live run with two test keys in "Live check" 15 of 15, zero leaks. Found live and fixed: migration filtered before creating its index (#35); a new sheet's first upload failed (#36); uploads kept a temp-path id, so "who can read" and "remove" never found them (#37). Test keys revoked. O1 may go. A few paise.

- 2026-11-24 — T28 done: Members page gains groups (add, delete, who is in each); each source in the corpus pane gains "who can read" and "remove" for editors; a read-only route shows a source's current readers and the organisation's groups to editors who are not admins. Checked light, dark, phone width. Not live. ₹0.
- 2026-11-23 — T25 done: change a document's readers or remove it (editor only; hidden documents answer "not found"); a per-sheet version makes every server drop old answers and rebuild its keyword copy; re-uploads keep a document's access. Shared cache not needed. T28 (console controls) added before T26. Not live. ₹0.
- 2026-11-23 — T24 done: cached answers keyed by the access the sheet uses and re-checked against each passage's list on every hit; source list filtered without revealing hidden counts. Owner will send the friend invitation only after Claude's signal (after T26). Not live. ₹0.
- 2026-11-23 — T23 done: access lists on every passage (`all` by default), groups on the organisation page's API, both searches filtered by the caller's tokens set per request, `scripts/migrate_acl.py` (₹0, owner runs it in T26), deploy guard. Not live. ₹0.
- 2026-11-23 — T22 done: E2 design written (`docs/e2-permissions.md`): access lists on passages, filtered inside both searches, cache keyed by the caller's access, document removal, ₹0 migration; tasks T23–T27 added; D9 opened. ₹0.
- 2026-11-23 — T21 done, E1 complete: session secret in Secret Manager, migration applied to Firestore, sign-in live on atlas.hulage.in, second organisation refused live, demo still answers visitors. A signed-in person in another organisation does not see the public demo sheet (by design: their list is their organisation's). ≈₹5/month for the secret.
- 2026-11-23 — T20 done (owner signed in with Google on the laptop): Google sign-in with an 8-hour signed cookie, invitations, domain joining, members page (people, invitations, sheets, service accounts), break-glass org creation, privacy page. Roles read on every request, so removal applies next request. Not live. ₹0.
- 2026-11-23 — T19 done by the owner: Google sign-in client created in atlas-rag-rush, id in the laptop `.env`; leaked client secret deleted and replaced (unused by Atlas); app stays in Testing until a privacy page exists. ₹0.
- 2026-11-21 — T18 done: every route checks who is asking against a policy table; set lists private; answers cached per workspace; a failed access check refuses; isolation suite (two organisations, every route, both ways) green. Unmigrated keys keep the public sets only. Not live. ₹0.
- 2026-11-21 — T17 done: organisations, workspaces, users, roles and service accounts stored (laptop and live stores); every request carries who is asking; re-runnable migration with a dry run; not live, nothing enforced yet. ₹0.
- 2026-11-20 — D8 approved: E1–E6 added as milestones (plan 36 boxes, project 56), 9.4/9.5 folded into E2; E1 design written (T16). ₹0.
- 2026-11-20 — Owner reframed Atlas as an enterprise product; gap review against the code (4 blockers: identity, tenancy, document permissions, connector + delete) and phases E1–E6 written; D8 added. ₹0.

- 2026-11-19 — D7 yes, M9 opened (plan now 15 boxes, project 35): pasted-text fix and passage logging built, not live; reuse measured, 69% of rewordings / 1 of 120 wrong; ≈₹0.01.
- 2026-11-19 — First real visit: owner and one friend asked 12 questions (the invitation's five plus the suggested one); findings below; owner set the company-scale lens, design note written, D7 added. ₹1.25 of visitor questions, ₹0 for reading them.
- 2026-11-19 — Owner revoked the old Gemini key; live check answered a real question afterwards ($0.0021); laptop key still works. ₹0.18.
- 2026-11-18 — Invitation not sent yet, friends will try 21–22 Nov; D2 decided (AutoPay on); O4 waits on another project; next-milestone options written as D6. ₹0.
- 2026-11-15 — Invitation rewritten for non-engineers: five example questions, including one trick question. ₹0.
- 2026-11-15 — Owner list brought up to date: invitations need no key, video script ready; nothing else unblocked. ₹0.
- 2026-11-14 — T13 done: second test alert emailed the owner; T14 two of four struck (D3, D4); every Claude task now waits on the owner. ₹0.
- 2026-11-14 — T13 test alert opened an issue but no email (owner not watching the repo); alerts now assign and mention the owner. ₹0.
- 2026-11-14 — T13 built: Monday check of pages, health and one real cited question; opens an issue only on failure; test alert waits on merge. ₹0.
- 2026-11-14 — T15 deployed and checked live: keyless DuckDB question answered, cited, faithful; other sheets and uploads still refused. ₹0.20.
- 2026-11-14 — T15 finished in code: console wording, visitor guide and README, deploy settings (₹10/day, 3 a minute). ₹0.
- 2026-11-13 — D3 keep, D4 accept, D5 yes, T13 approved; T15 server half built and tested (off until deploy settings added). ₹0.
- 2026-11-13 — T11 deployed and checked live; T9 done: case study, its numbers checked by tests, linked from the landing page. ₹0.
- 2026-11-13 — T11 done: no credit → "Demo paused" instead of the generic failure, no retries or fallback; needs a deploy to go live. ₹0.
- 2026-11-13 — T10 done: resume bullets (four, two swap-ins, one-liner) with their numbers added to the drift test. ₹0.
- 2026-11-13 — T8 done: interview sheet, 12 questions with answers and numbers; its headline numbers added to the drift test. ₹0.
- 2026-11-13 — T4 done: README first screen rewritten; README, landing, pitch and tour numbers now checked by tests; pitch's stale FastAPI figures replaced. ₹0.
- 2026-11-12 — T1 done (recording script). Found the locked door: no visitor can ask without a key → decision D5. ₹0.
- 2026-11-12 — Plan redesigned and approved; old planning files frozen as history; no-progress-lines rule added. ₹0.
- 2026-11-11 — "Asked already" fix merged and deployed (revision 00043). ₹0.

Findings from T6 go here, five lines at most.

- 2026-11-19 (early read: one friend + owner, about 20:20 India): 12 questions, **12 answered, 0 errors**; 9 fresh answers took 8–11 s, every one fully backed by the manual; 3 repeats came back instantly.
- The Kafka trick question was declined in about 1 s both times, even when pasted with its hint text.
- No wait on first open: the server was already awake. The ~10 s per answer is the answer itself, not a wake-up.
- Small: text copied from WhatsApp carries an invisible character, so two repeats were answered and paid again (≈₹0.35); the tab icon is missing on every page.
- Not seen in logs: the answer wording, and what confused anyone — that needs the friend's own words.

---

## 9. Rules for Claude — follow exactly

### At the start of every session

1. Read **this file only**. Do not read `STATUS.md`, `DECISIONS.md` or
   `BACKLOG.md` whole — they are history, 400 KB together. Search them with
   `grep` when one specific fact is needed.
2. Find the first task in section 4 that is not done and not waiting on the
   owner. That is the work. If every remaining task waits on the owner, say
   so in one reply and stop.
3. If the owner asks for something that is not in section 4, do it only if
   it passes the stop rule. Otherwise answer in two lines: what it is, and
   that it has gone to the parking lot.

### While working

- One task at a time, finished before the next starts.
- Standing rules still apply and are not repeated here: `CLAUDE.md` in this
  folder (quality checks, design file, rebuilt console), plus the owner's
  global rules (one command per message, the owner runs every push, merge
  and deploy, ask before any spend with the ₹ amount, secrets never in chat
  or in tracked files, work on a branch, no Claude credit lines, nothing
  left running).
- Never touch another project from an Atlas session.
- **Think at company scale** (owner, 2026-11-19): judge every design as if
  Atlas served a 10,000-person company — permissions, freshness, privacy,
  shared state, cost per team, ingestion volume. Measure before building.
  Reference: `docs/company-scale.md`.
- **Work as a staff engineer on a product** (owner, 2026-11-20): engineering,
  system design, product owner and analyst together. Ask who uses it, who
  buys it, what blocks a pilot, and what proves it, before what to code.
  Reference: `docs/enterprise-product.md`.

### Writing limits — these stop the files growing again

| Thing | Limit |
|---|---|
| Log entry in section 8 | 1 line |
| Commit message | title + 5 lines at most |
| Pull request description | 10 lines at most |
| New entry in `DECISIONS.md` | only when a real choice was made; 10 lines at most |
| `STATUS.md`, `BACKLOG.md` | **frozen — never add to them** |
| Code comments | say what the code cannot; 3 lines at most |

When a task finishes: tick its box in section 3, strike the row in
section 4, add the log line, update section 2 if a fact changed. Nothing
else is written anywhere.

### The reply — every finished piece of work, exactly this shape

```
Completed **<task ID and plain name>** and pushed <where> / nothing pushed.

- <result, key fact in bold>
- <result>
- <result>            (3 to 5 bullets, one line each)

<One sentence: what this does not prove or finish.>

**Next:** <task ID and name> — <what it waits on, if anything>.

**<Nothing needed from you. / The one thing needed from you.>**

This task: <N>% · Plan: <ticked> of 50 · Whole project: <20 + ticked> of 70
```

- Plain words for a non-engineer. No file paths, commit ids, branch names,
  test counts, tool names or command output unless the owner asks.
- The whole reply fits on one screen.
- **Nothing is written between steps — no progress lines at all**, not
  even when a reminder says the owner has not heard anything for a while.
  No "reading the files…", no "now writing…", no "sending it to you now".
  Work silently; the one final reply is the only text in a turn. The only
  exception is an emergency (money being charged, something broken).
- No file captions and no unasked file sends. Link the file in the reply.
- When the owner must run something: one command, alone, in the format the
  global rules give, then stop and wait for "done".
- If a session did work outside the plan, the reply says so in its first
  line.

### At the end of every session

- Nothing left running on this machine or in the cloud.
- This file is true: boxes, task rows, log, the facts in section 2.
- The reply ends with the owner's open items from section 5 **only if one
  of them now blocks the next task** — name that one item, not the list.

## 10. Where the old material lives

| File | What it is now |
|---|---|
| `planning/ROADMAP.md` | Half A — the five finished milestones and their 20 criteria |
| `planning/STATUS.md` | Session-by-session history up to 2026-11-05. Frozen. |
| `planning/DECISIONS.md` | Why each technical choice was made. Add only real decisions. |
| `planning/BACKLOG.md` | Old bugs, debts and ideas. Frozen; the parking lot above replaces it. |
| `planning/BUDGET.md` | The speed and cost ceilings. Still in force. |
| `planning/PITCH.md` | The spoken explanation. Source material for T8 and T9. |
