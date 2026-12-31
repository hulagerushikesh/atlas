# P1 — Bring your own documents: design

Written 2026-12-19 for task T56. Product context: `docs/product-and-research.md` §3.
This note is the design only. Building starts once the owner answers **D16**
(section 8).

**Done when (from the plan):** a person the owner has never briefed signs in,
uploads their own files and gets a cited answer **within 5 minutes**. Claude checks
it first with a fresh test account, then one real outsider checks it.

---

## 1. What exists today (read from the code, 2026-12-19)

| Piece | Today | Gap for P1 |
|---|---|---|
| Sign-in | Google sign-in works. A personal Gmail address with no invitation is **refused** ("not invited") | A stranger cannot get in at all |
| Organisations and sheets | Full isolation between organisations, proven by the E1 suite. Only an organisation admin can create a sheet | A stranger has no organisation |
| Upload | `POST /ingest/upload` for editors: 50 files, 20 MB each, 100 MB a request. Markdown, text, HTML and PDF | Limits sized for the owner, not strangers. A scanned PDF yields no text, without a clear message |
| Spending | Site cap ₹50 a day. Keyless demo ₹10 a day. Each sheet can have its own ₹ limit, nested inside its parent's limit (E4.3) | No limit per person, and no limit for strangers taken together |
| Deleting | Deleting a document also deletes its passages and cached answers (E2.3) | Nothing deletes a sheet that has been forgotten |
| Measuring | Audit record, feedback, unanswered questions, admin overview | No sign-up → first-answer → return funnel |

**Most of P1 is reuse.** The isolation, the upload path, the nested spending limits
and deletion already exist and are tested. The new pieces are:

- a way in for strangers;
- limits sized for strangers;
- a short console flow;
- automatic clean-up;
- the funnel numbers.

## 2. Who gets in, and how

- **Anyone with a Google account** can sign in. This is the recommendation; the
  alternative is an allow-list the owner edits. Google sign-in is already built, and
  it puts a real account behind every upload.
- **First sign-in creates a personal organisation** of one person, with that person
  as its admin. It is just another organisation, so every existing isolation check
  and its tests apply unchanged. Nothing new is shared between strangers.
- The placement order gets one new last step, used only when the self-serve switch
  is on: existing user → invitation → company domain → **personal organisation** →
  otherwise refused. Invited people and company domains behave exactly as today.
- **One switch** (`SELF_SERVE=on`) turns this on or off. Off is today's behaviour.

## 3. Limits per person (all settings, proposed values)

| Limit | Value | Why |
|---|---|---|
| Sheets per person | **1** | Enough to try Atlas; keeps the storage count predictable |
| Files per sheet | **20** | |
| Pages per sheet | **100** (≈1,800 passages) | Search database space; see below |
| Size per file | **10 MB** (today 20) | PDFs are parsed in the server's memory |
| Self-serve sheets in total | **50** | Room in the free search database. When full, sign-in still works and a plain message says uploads are full |

**Search database space.**

- Today it holds about **8,000 passages**, each with its keyword copy.
- 50 sheets of 1,800 passages would add up to **90,000**.
- Qdrant's free tier limits (memory and disk) must be checked on its console before
  building. If they are tighter than this, the 50 comes down; it is one setting.
- Each sheet keeps its own two collections (today's design). That is fine at 50.
  At hundreds of sheets, one shared collection filtered by sheet would be the right
  design. It is not needed now and not built now.

## 4. Money

The existing nested limits (E4.3) do this without new machinery:

```
site cap ₹50/day ─┬─ keyless demo ₹10/day        (unchanged)
                  └─ all self-serve people ₹5/day  (new pool)
                       └─ each person's sheet ₹2/day
```

- **₹2 a day per person** is about one 100-page upload (≈₹0.40 to index) plus about
  8 questions (≈₹0.20 each).
- **₹5 a day for all strangers together** caps the worst case at **≈₹150 a month**,
  even if someone signs up with many Google accounts every day. With no users it
  costs ₹0.
- When a limit is reached, the person sees a plain sentence ("Your free allowance
  for today is used up; it resets at 05:30 IST"), never an error code.

## 5. The console flow (P1.1, P1.3)

1. The visitor presses "Try it on your own files" (landing page and console) and
   signs in with Google.
2. Their personal sheet is created on first sign-in. The console opens an
   **empty-sheet screen** with:
   - a drop zone and the limits in one line;
   - a checkbox: *"Don't upload confidential or personal data. Files are processed by
     Google's Gemini API and stored by Atlas until you delete them, or for 30 days
     after your last question."* Upload stays disabled until it is ticked.
3. A per-file result list appears as files finish. Each file shows "ready, 41
   passages", "no readable text (scanned PDF?)", "not supported (.docx)" or "over
   the page limit".
4. **Three suggested questions** written from the person's own passages (P1.3). One
   small model call on a sample of passages costs about ₹0.01, charged to their
   allowance. Pressing one asks it.
5. A **"Delete this sheet"** button removes every passage and cached answer
   immediately.

## 6. Privacy, retention, abuse

- **Retention.** A daily job deletes self-serve sheets with no question for **30
  days**, with their passages and cached answers. It reuses the nightly backup's
  schedule, so there is no new scheduler cost. The backup copies age out within 14
  days of that.
  *As built (B4):* the files are deleted and the empty sheet and account stay. The
  job runs from the keep-warm call (every ten minutes, first call of each UTC day),
  not the backup job, which runs without the service's index, cache or settings.
  Still no new scheduler. "Last question" falls back to the last upload.
  An emptied sheet (clean-up, delete all, or its last file deleted) does not count
  toward the self-serve total; its owner's next upload takes a place again, and is
  refused if none is free.
- **Privacy page.** It gains a section on uploaded files:
  - what is stored and where;
  - that files go to Google's Gemini API for indexing and answering;
  - the 30-day deletion;
  - that the owner does not read uploaded content.

  The page must also say whether Google keeps or uses API data. That wording comes
  from Google's current paid-API terms, checked when writing it, not from memory.
- **No question text is stored**, which is today's rule (E4.2). The funnel (section
  7) counts events only.
- **Research use.** None. Real questions are not used for research without a separate
  opt-in, which is not part of P1.
- **Hostile documents.** Instructions hidden in someone's own upload can only affect
  that person's own answers, because the sheets are isolated. The existing
  "treat passages as content" rule still applies.
- **Abuse.**
  - Limits: 60 requests a minute per signed-in person, which exists today, plus one
    upload a minute (new).
  - The owner can delete any self-serve organisation with one break-glass command.
  - Illegal content is handled by deletion on report. The privacy page gives a
    contact address.

## 7. Numbers recorded (P1.4)

These are events only, never question text, and they are shown on the owner's admin
overview:

- signed up (new personal organisation);
- first upload: files, pages, and files refused, by reason;
- **time from sign-up to the first cited answer**: the "done when" number;
- questions per person per day;
- **came back on a later day**: the number that says whether anyone wants Atlas;
- thumbs down and "wrong source", as today.

## 8. Decisions for the owner (D16)

| # | Choice | Recommendation |
|---|---|---|
| 1 | Who can sign up: anyone with a Google account, or an allow-list you edit | **Anyone with a Google account**, behind the on/off switch |
| 2 | Money: ₹2 a day a person, ₹5 a day for all strangers together (worst case ≈₹150 a month) | **Yes.** Lower is possible, but under ₹2 one upload and a few questions no longer fit |
| 3 | Limits: 1 sheet, 20 files, 100 pages, 10 MB a file, 50 sheets in total | **Yes** |
| 4 | Retention: delete after 30 days without a question | **Yes** |
| 5 | Word files (.docx) | **Later.** Add them if the first users ask; today's types are Markdown, text, HTML and PDF |

## 9. Build order (each step ₹0 to build; tested before it is merged)

| Step | Builds | Proved by |
|---|---|---|
| **B1** | Self-serve switch, personal-organisation placement, per-person and total limits, the ₹5/₹2 nested allowance, one upload a minute | Tests: a stranger gets exactly one isolated sheet; the 51st sheet is refused politely; the allowance stops at its limit; with the switch off, nothing changes |
| **B2** | Console: "Try it on your own files", empty-sheet screen, consent box, per-file results, delete button; privacy page section | Checked in a headless browser, desktop and phone, light and dark |
| **B3** | Suggested questions from the person's own passages | Test with a fake model; one real call in the live check |
| **B4** | 30-day clean-up in the nightly job; funnel events; overview tiles | Tests with a fake clock; a deleted sheet's passages and cached answers are gone |
| **B5** | Owner deploys with the switch on; Claude runs the "done when" test with a fresh Google test account; then one real outsider | Measured time to first cited answer under 5 minutes; costs paise |

**What this design does not settle.** Whether strangers will come. The funnel in
section 7 measures that after B5. If after a few weeks nobody uploads, the right move
is to switch it off, not to build P2–P4 on top of it.
