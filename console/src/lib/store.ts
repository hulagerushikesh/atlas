import { create } from "zustand"
import {
  ApiError, getAuthConfig, getHealth, getMe, getSheets, getSources, postQuery, streamQuery, store as ls,
  type AuthConfig, type Citation, type Evidence, type Health, type Me, type QueryResponse, type SourceInfo, type TokenUsage,
} from "./api"

/* ── Stages ────────────────────────────────────────────────────────────── */

export type StageName = "routing" | "decompose" | "retrieval" | "grading" | "generation" | "faithfulness"
export type StageStatus = "pending" | "running" | "done" | "skipped" | "failed"
export interface Stage { status: StageStatus; ms?: number; detail?: string }

/** Order, colour family (blue = retrieval, ochre = model) and label. */
export const STAGES: { name: StageName; kind: "ret" | "llm"; label: string }[] = [
  { name: "routing", kind: "llm", label: "route" },
  { name: "decompose", kind: "llm", label: "decompose" },
  { name: "retrieval", kind: "ret", label: "retrieve" },
  { name: "grading", kind: "llm", label: "grade" },
  { name: "generation", kind: "llm", label: "generate" },
  { name: "faithfulness", kind: "llm", label: "check" },
]

const freshStages = (): Record<StageName, Stage> =>
  Object.fromEntries(STAGES.map((s) => [s.name, { status: "pending" }])) as Record<StageName, Stage>

/* ── Strength ──────────────────────────────────────────────────────────── */

export type StrengthKind = "good" | "warn" | "bad" | "none"
// `pending` marks a verdict that is still being computed, so the badge can
// pulse rather than assert. It is not a kind: the colour of a verdict that
// does not exist yet would be a claim about it.
export interface Strength { label: string; kind: StrengthKind; note?: string; pending?: boolean }

/**
 * The one place a verdict becomes a badge.
 *
 * Both paths route through it — the non-streaming response via
 * `strengthFrom`, and the streaming `verdict` event directly — because the
 * badge is the project's whole claim and two copies of these thresholds
 * would eventually disagree about what "Supported" means.
 */
export function strengthOf(v: {
  classification?: string
  hasSelectedEvidence: boolean
  score: number | null
  isFaithful: boolean | null
  graderRetries: number
}): Strength {
  const s = v.score
  if (v.classification === "out_of_scope") return { label: "Out of scope", kind: "none" }
  if (!v.hasSelectedEvidence) return { label: "Unsupported", kind: "bad", note: "no references" }
  if (s == null) return { label: "Unchecked", kind: "none" }
  const n = s.toFixed(2)
  if (v.isFaithful && s >= 0.8 && !v.graderRetries) return { label: "Supported", kind: "good", note: n }
  if (v.isFaithful && (s >= 0.5 || v.graderRetries)) return { label: "Mixed", kind: "warn", note: n }
  if (s >= 0.3) return { label: "Weak", kind: "warn", note: n }
  return { label: "Unsupported", kind: "bad", note: n }
}

export function strengthFrom(j: QueryResponse): Strength {
  return strengthOf({
    classification: j.classification,
    hasSelectedEvidence: Boolean(j.evidence?.some((e) => e.selected)),
    score: j.faithfulness_score,
    isFaithful: j.is_faithful,
    graderRetries: j.grader_retries,
  })
}

/* ── Errors ────────────────────────────────────────────────────────────── */

export interface Failure { what: string; why: string; next: string }

// The model provider refused for lack of credit: a paused demo, not a fault.
export const DEMO_PAUSED: Failure = {
  what: "Demo paused.",
  why: "The model provider's prepaid credit has run out, so Atlas cannot write new answers.",
  next: "Questions answered before still load. Try again later.",
}

export function failureFrom(e: unknown): Failure {
  const err = e instanceof ApiError ? e : new ApiError(-1, e instanceof Error ? e.message : String(e))
  const detail = err.detail as { code?: unknown; sheet?: unknown } | undefined
  if (err.status === 503 && detail?.code === "demo_paused") return DEMO_PAUSED
  if (detail?.code === "signed_out")
    return { what: "You are signed out.", why: "Your account no longer has access to this Atlas, or an admin removed it.", next: "Sign in again, or ask your organisation's admin." }
  if (detail?.code === "workspace_not_found")
    return { what: "Not a sheet you can open.", why: String((detail as { message?: unknown }).message ?? "No sheet by that name."), next: "Pick a sheet from the list, or ask an admin for access." }
  if (detail?.code === "forbidden")
    return { what: "Your access does not allow this.", why: String((detail as { message?: unknown }).message ?? ""), next: "Ask an admin of your organisation for editor access." }
  // Refusals of keyless questions: the server allows them on one sheet only.
  if (detail?.code === "key_required")
    return { what: "This sheet needs a key.", why: `Without a key, Atlas answers questions about sheet "${String(detail.sheet ?? "duckdb")}" only.`, next: "Switch to that sheet, or add a key under Settings." }
  if (detail?.code === "demo_cap")
    return { what: "Today's free questions are used up.", why: "Questions without a key share a small daily allowance, and it has run out.", next: "It starts again at midnight UTC. Questions answered before still load." }
  if (detail?.code === "sheet_cap")
    return { what: "This sheet has used today's spending limit.", why: "Your organisation's admin set a daily limit for this sheet, and it has been reached.", next: "It starts again at midnight UTC (5:30 am in India). Questions answered before still load, and other sheets still answer." }
  if (detail?.code === "daily_cap")
    return { what: "Atlas has used today's spending limit.", why: "All sheets together share one daily limit, and it has been reached.", next: "It starts again at midnight UTC (5:30 am in India). Questions answered before still load." }
  if (detail?.code === "demo_rate")
    return { what: "Too many questions in a minute.", why: "Without a key, each visitor can ask a few questions a minute.", next: "Wait a minute and ask again." }
  if (err.status === 401 || err.status === 403)
    return { what: "Not authorised.", why: "This sheet needs you signed in, or an API key, and neither was accepted.", next: "Sign in, or add a key under Settings." }
  if (err.status === 429)
    return { what: "Rate limited.", why: "This key has used its requests-per-minute budget.", next: "Wait a minute, or use a key with a higher limit." }
  if (err.status >= 500)
    return { what: "Atlas could not complete the survey.", why: err.message, next: "Check `make health`; if Qdrant or OpenAI is down the survey cannot run." }
  if (err.status === 0)
    return { what: "Could not reach Atlas.", why: err.message, next: "Check the API base under Settings, and that the server is running." }
  return { what: "Query failed.", why: err.message, next: "Try again." }
}

/* ── Store ─────────────────────────────────────────────────────────────── */

export type RunPhase = "idle" | "running" | "done" | "refused" | "failed"

export interface RunState {
  phase: RunPhase
  question: string
  // The sheet this run searched, captured when it started. Not read off the
  // top-level `sheet` at export time: switching sheets after a run would
  // then relabel the answer with a corpus it never touched.
  sheet: string
  answer: string          // raw text; may still be streaming
  streaming: boolean
  // Whether this run used the streaming path, which `streaming` cannot say
  // once the run has finished -- it goes false either way. The export needs
  // it to explain why faithfulness and token counts are absent.
  streamed: boolean
  stages: Record<StageName, Stage>
  evidence: Evidence[]
  citations: Citation[]
  numberToChunk: Record<number, string>
  strength: Strength | null
  claims: string[]
  failure: Failure | null
  startedAt: number
  totalMs: number | null
  tokens: TokenUsage | null
  cached: boolean
}

interface AtlasState {
  // corpus
  sheet: string
  sheets: string[]
  sources: SourceInfo[]
  sourcesLoading: boolean
  totals: { sources: number; chunks: number } | null
  // Set when the keyword index and the vector store disagree on this sheet,
  // so the counts above are not quietly presented as searchable.
  indexWarning: string | null
  // Null while unknown. The sentence the router is told about this sheet,
  // set only when the sheet is the described corpus -- which is also the one
  // the ingest endpoints refuse. The pane uses it to turn the drop zone off
  // *and* to say why, which a 409 arriving after the file is chosen cannot.
  readOnlyBecause: string | null
  // The same sentence as `readOnlyBecause`, under its own name because the
  // answer pane makes a different claim with it: not "you cannot write here"
  // but "this is what the router was told this sheet holds". Null whenever no
  // description is specific enough to be worth quoting, which is every sheet
  // except the described one -- so the copy that uses it must degrade.
  sheetCovers: string | null
  health: Health["status"] | "unreachable" | "checking"
  // run
  run: RunState
  // ui
  surveyOpen: boolean
  evidenceOpen: boolean
  keyOpen: boolean
  settingsOpen: boolean
  // The API-key listing. `keyOpen` above is the colour legend, which DESIGN
  // calls "the key" — different thing, hence the different name.
  accessOpen: boolean
  // Held for this tab and never written to localStorage: it is the one
  // credential that can revoke every key, where an API key can only spend.
  adminSecret: string
  // Who is signed in (null: nobody), and whether this Atlas offers sign-in.
  me: Me | null
  authConfig: AuthConfig | null
  signInOpen: boolean
  membersOpen: boolean
  assistantsOpen: boolean
  // P1: a self-serve person's own files (upload, limits, delete).
  ownFilesOpen: boolean
  // The source whose readers are being changed (null: dialog closed).
  documentOpen: string | null
  paletteOpen: boolean
  // The first-visit orientation card. Persisted inverted -- a *dismissal* is
  // what gets stored, so a reader who has never seen it (no key, private
  // mode, storage blocked) is shown it rather than silently skipped past it.
  tourOpen: boolean
  flashChunk: string | null
  theme: "" | "light" | "dark"

  setTour: (open: boolean) => void

  boot: () => Promise<void>
  setSheet: (s: string) => void
  addSheet: (s: string) => void
  loadSources: () => Promise<void>
  ask: (q: string, opts: { top_k: number; stream: boolean }) => Promise<void>
  jumpTo: (chunkId: string) => void
  set: (patch: Partial<AtlasState>) => void
  setTheme: (t: "" | "light" | "dark") => void
}

const idleRun = (): RunState => ({
  phase: "idle", question: "", sheet: "", answer: "", streaming: false, streamed: false, stages: freshStages(), evidence: [],
  citations: [], numberToChunk: {}, strength: null, claims: [], failure: null, startedAt: 0,
  totalMs: null, tokens: null, cached: false,
})

// The sheet a first-time visitor lands on. The demo corpus moved from the
// FastAPI docs to the DuckDB 2.0 docs on 2026-11-03; a returning visitor
// keeps whatever `atlas_sheet` holds, and `default` still exists, so an old
// pick stays valid rather than breaking.
export const DEFAULT_SHEET = "duckdb"

export function applyTheme(t: "" | "light" | "dark") {
  const dark = t === "dark" || (!t && matchMedia("(prefers-color-scheme: dark)").matches)
  document.documentElement.classList.toggle("dark", dark)
}

/*
 * The last description seen for a sheet, remembered so the answer pane can say
 * what the sheet holds at first paint.
 *
 * The sentence comes from the server, so on a cold load it is not known until
 * `/namespaces/<sheet>/sources` answers -- and the line used to appear a beat
 * after the rest of the pane, which on a slow connection is a glimpse of
 * exactly the subjectless box this whole change set out to remove. Seeding
 * from the last answer for *this* sheet makes the line present immediately for
 * anyone who has been here before; the fetch then overwrites it with the truth,
 * including overwriting it with nothing.
 *
 * Keyed per sheet and never shared between them: the one false reading to
 * avoid is captioning one sheet with another sheet's subject. A description
 * that changed on the server since the last visit is shown for the length of
 * one fetch and then corrected -- a stale sentence about the right sheet,
 * which is the smaller wrong of the two.
 */
const coversKey = (sheet: string) => `atlas_covers:${sheet}`
const rememberedCovers = (sheet: string): string | null => ls.get(coversKey(sheet)) || null

const initialSheet = ls.get("atlas_sheet") || DEFAULT_SHEET

export const useAtlas = create<AtlasState>((set, get) => ({
  sheet: initialSheet,
  sheets: [],
  sources: [],
  sourcesLoading: true,
  totals: null,
  indexWarning: null,
  readOnlyBecause: null,
  sheetCovers: rememberedCovers(initialSheet),
  health: "checking",
  run: idleRun(),
  surveyOpen: false,
  evidenceOpen: false,
  keyOpen: false,
  settingsOpen: false,
  accessOpen: false,
  adminSecret: "",
  me: null,
  authConfig: null,
  signInOpen: false,
  membersOpen: false,
  assistantsOpen: false,
  documentOpen: null,
  ownFilesOpen: false,
  paletteOpen: false,
  tourOpen: ls.get("atlas_oriented") !== "1",
  flashChunk: null,
  theme: (ls.get("atlas_theme") as "" | "light" | "dark") || "",

  set: (patch) => set(patch),

  setTheme: (t) => { ls.set("atlas_theme", t); applyTheme(t); set({ theme: t }) },

  // Dismissing is remembered; reopening from the palette is not, so the card
  // never comes back on its own after someone has closed it.
  setTour: (open) => { if (!open) ls.set("atlas_oriented", "1"); set({ tourOpen: open }) },

  boot: async () => {
    getHealth().then((h) => set({ health: h.status })).catch(() => set({ health: "unreachable" }))
    const [listed, me, authConfig] = await Promise.all([
      getSheets().catch(() => [] as string[]),
      getMe().catch(() => null),
      getAuthConfig().catch(() => null),
    ])
    const person = me?.kind === "user" ? me : null
    set({ me: person, authConfig })
    let names = listed
    const wanted = get().sheet
    if (person) {
      // A signed-in person's list is exactly what they may open. A remembered
      // sheet from before signing in would be a 404 waiting to happen, so it
      // gives way to their first one.
      if (names.length && !names.includes(wanted)) {
        set({ sheets: names })
        get().setSheet(names[0])
        return
      }
    } else {
      if (!names.length) names = [DEFAULT_SHEET]
      if (!names.includes(wanted)) names.unshift(wanted)
    }
    set({ sheets: names })
    await get().loadSources()
  },

  setSheet: (s) => {
    ls.set("atlas_sheet", s)
    // `sheetCovers` is replaced here and not in `loadSources`, which also runs
    // after an ingest on the sheet already shown. Held across a *switch* it
    // would caption the new sheet's name with the old sheet's description for
    // as long as the fetch takes, which is the one reading of it that is false.
    // What replaces it is the new sheet's own remembered sentence, or nothing.
    set({ sheet: s, sheetCovers: rememberedCovers(s) })
    void get().loadSources()
  },

  // Put a corpus in the picker before the server knows about it. A namespace
  // is a Qdrant collection, and the collection does not exist until something
  // is indexed into it -- so /namespaces cannot list a corpus you have only
  // named, and without this you could not select the thing you just created
  // in order to upload into it.
  addSheet: (s) => {
    const name = s.trim()
    if (!name) return
    const { sheets } = get()
    if (!sheets.includes(name)) set({ sheets: [...sheets, name] })
    get().setSheet(name)
  },

  loadSources: async () => {
    set({ sourcesLoading: true })
    // Captured before the await so the description is remembered against the
    // sheet it describes, even if the reader switches sheets mid-flight.
    const asked = get().sheet
    try {
      const j = await getSources(asked)
      // Written on success only. A fetch that failed says nothing about what
      // the sheet holds, so it must not erase what the last good one knew.
      ls.set(coversKey(asked), j.description ?? "")
      set({
        sources: j.sources,
        totals: { sources: j.total_sources, chunks: j.total_chunks },
        indexWarning: j.warning ?? null,
        // `writable !== false`, not `writable === true`: an older server
        // omits the field, and an absent answer must mean "as before".
        readOnlyBecause: j.writable === false ? (j.description ?? "a fixed corpus") : null,
        // No fallback here, unlike the line above: a read-only sheet with no
        // description can still be *called* a fixed corpus, but there is
        // nothing to quote as its subject, and the pane must say nothing
        // rather than something vague.
        sheetCovers: j.description ?? null,
        sourcesLoading: false,
      })
    } catch {
      // Counts are cleared, the subject is not. Source and chunk totals go
      // stale the moment an ingest lands, so a fetch that failed must not keep
      // asserting them; the description is a fixed property of the sheet that
      // changes only when the server is reconfigured. Dropping it here would
      // mean a reader on a connection slow enough to trip the 4s timeout --
      // the phone this line exists for -- sees no subject at all, which is
      // worse than the stale-by-one-deploy sentence they saw last time.
      set({ sources: [], totals: null, indexWarning: null, readOnlyBecause: null, sheetCovers: rememberedCovers(asked), sourcesLoading: false })
    }
  },

  jumpTo: (chunkId) => {
    set({ evidenceOpen: true, flashChunk: chunkId })
    setTimeout(() => set({ flashChunk: null }), 600)
  },

  ask: async (q, { top_k, stream }) => {
    const sheet = get().sheet
    const run: RunState = { ...idleRun(), phase: "running", question: q, sheet, streaming: stream, streamed: stream, startedAt: performance.now() }
    set({ run, evidenceOpen: false })

    const patch = (p: Partial<RunState>) => set((s) => ({ run: { ...s.run, ...p } }))
    const stage = (name: StageName, status: StageStatus, ms?: number, detail?: string) =>
      set((s) => {
        const cur = s.run.stages[name]
        return { run: { ...s.run, stages: { ...s.run.stages, [name]: { status, ms: ms ?? cur.ms, detail: detail ?? cur.detail } } } }
      })
    const skipRest = () => (["decompose", "retrieval", "grading", "generation", "faithfulness"] as StageName[]).forEach((n) => stage(n, "skipped"))
    const finish = (extra: Partial<RunState> = {}) =>
      patch({ totalMs: extra.totalMs ?? Math.round(performance.now() - run.startedAt), ...extra })

    try {
      if (!stream) {
        const j = await postQuery(q, sheet, top_k)
        const t = j.timings
        stage("routing", "done", t.routing_ms ?? undefined, j.classification)
        if (j.classification === "out_of_scope") {
          skipRest()
          finish({ phase: "refused", strength: strengthFrom(j), totalMs: t.total_ms })
          return
        }
        if (t.decompose_ms != null) stage("decompose", "done", t.decompose_ms, `${j.sub_queries.length} sub-queries`)
        else stage("decompose", "skipped")
        stage("retrieval", "done", t.retrieval_ms ?? undefined, `${j.evidence.filter((e) => e.selected).length} selected of ${j.evidence.length}`)
        stage("grading", "done", t.grading_ms ?? undefined, gradeDetail(j.grader_score, j.grader_retries))
        stage("generation", "done", t.generation_ms ?? undefined, `${fmt(j.token_usage.prompt_tokens)} in · ${fmt(j.token_usage.completion_tokens)} out`)
        stage("faithfulness", "done", t.faithfulness_ms ?? undefined, j.faithfulness_score != null ? `score ${j.faithfulness_score.toFixed(2)}` : "")
        const numberToChunk = Object.fromEntries(j.citations.map((c) => [c.number, c.chunk_id]))
        finish({
          phase: "done", answer: j.answer, evidence: j.evidence, citations: j.citations, numberToChunk,
          strength: strengthFrom(j), claims: j.unsupported_claims, tokens: j.token_usage, cached: j.cached, totalMs: t.total_ms,
        })
        return
      }

      let answer = ""
      let genStart = 0
      // A stream has to end in one of three ways: `done`, `error`, or the
      // body closing under us. Only the first two are endings the server
      // meant, so track whether one arrived — otherwise the loop exits
      // normally, nothing calls finish(), and the run spins for ever.
      let ended = false
      // Whether a `verdict` event is still coming after `done`. The loop does
      // not stop at `done` -- the stream runs to `[DONE]` -- so the verdict
      // is read by the same iteration that read the answer.
      let pendingVerdict = false
      for await (const ev of streamQuery(q, sheet, top_k)) {
        if (ev.type === "stage") {
          if (ev.status === "start") {
            stage(ev.name as StageName, "running")
            if (ev.name === "generation") genStart = performance.now()
            if (ev.name === "retrieval" && get().run.stages.decompose.status === "pending") stage("decompose", "skipped")
          } else if (ev.name === "routing") stage("routing", "done", ev.ms, ev.classification)
          else if (ev.name === "decompose") stage("decompose", "done", ev.ms, `${ev.sub_queries} sub-queries`)
          else if (ev.name === "retrieval") {
            stage("retrieval", "done", ev.ms, `${ev.evidence.filter((e) => e.selected).length} selected of ${ev.evidence.length}`)
            patch({ evidence: ev.evidence })
          } else if (ev.name === "grading") stage("grading", "done", ev.ms, gradeDetail(ev.score, 0, ev.sufficient))
        } else if (ev.type === "delta") {
          answer += ev.text
          patch({ answer })
        } else if (ev.type === "error") {
          ended = true
          for (const st of STAGES) if (get().run.stages[st.name].status === "running") stage(st.name, "failed")
          finish({
            phase: "failed", streaming: false, answer,
            failure: ev.code === "demo_paused" ? DEMO_PAUSED : {
              what: `Atlas stopped during ${ev.stage}.`,
              why: ev.error,
              next: "The stages above show how far it got. Re-run the query; if it fails at the same stage, check `make health`.",
            },
          })
          return
        } else if (ev.type === "done") {
          ended = true
          if (ev.classification === "out_of_scope") {
            skipRest()
            finish({ phase: "refused", strength: { label: "Out of scope", kind: "none" } })
            return
          }
          stage("generation", "done", genStart ? Math.round(performance.now() - genStart) : undefined, "tokens not tracked on stream")
          const numberToChunk = Object.fromEntries(ev.citations.map((c) => [c.number, c.chunk_id]))
          const byChunk = Object.fromEntries(ev.citations.map((c) => [c.chunk_id, c.number]))
          const evidence = get().run.evidence.map((e) => ({ ...e, citation: byChunk[e.chunk_id] ?? null }))
          // The answer is complete and readable here; the verdict is not.
          // Showing the answer now and the badge when it arrives is the
          // whole point -- the reader stops waiting on a check they are not
          // reading. A server that sends no verdict leaves this at
          // "Unchecked", which is what it used to say all along.
          pendingVerdict = ev.verdict_pending === true
          if (pendingVerdict) stage("faithfulness", "running")
          else stage("faithfulness", "skipped", undefined, "skipped while streaming")
          finish({
            phase: "done", streaming: false, answer, evidence, citations: ev.citations, numberToChunk,
            // Set on this path too, not only on the JSON one. A streamed
            // repeat is served from cache since 2026-11-03, and without this
            // the only visible difference is that it came back instantly --
            // which reads as the service being fast rather than as an answer
            // that may predate the corpus's newest document.
            cached: ev.cached === true,
            strength: pendingVerdict
              ? { label: "Checking", kind: "none", pending: true }
              : { label: "Unchecked", kind: "none", note: "streamed" },
          })
        } else if (ev.type === "verdict") {
          // Arrives after `done`, so the run is already finished and on
          // screen; this only replaces the badge. `totalMs` is re-stamped to
          // include the check, because the stage strip shows the check and a
          // total that excluded it would not add up.
          stage("faithfulness", "done", ev.ms, ev.score != null ? `score ${ev.score.toFixed(2)}` : "no verdict")
          const evidence = get().run.evidence
          patch({
            strength: strengthOf({
              hasSelectedEvidence: evidence.some((e) => e.selected),
              score: ev.score,
              isFaithful: ev.is_faithful,
              graderRetries: 0,
            }),
            claims: ev.unsupported_claims,
            totalMs: Math.round(performance.now() - run.startedAt),
          })
        }
      }
      // The stream ended with the badge still pulsing: `done` promised a
      // verdict and the connection closed before it came. Leaving it on
      // "Checking" would be a spinner that never resolves, so it falls back
      // to the honest reading -- nothing checked this answer.
      if (pendingVerdict && get().run.strength?.pending) {
        stage("faithfulness", "skipped", undefined, "no verdict received")
        patch({ strength: { label: "Unchecked", kind: "none", note: "no verdict" } })
      }
      if (!ended) {
        // The body closed without either ending. The server now always sends
        // one, so this is the network dropping, a proxy timing out, or Cloud
        // Run cutting the request — none of which the server can announce.
        for (const st of STAGES) if (get().run.stages[st.name].status === "running") stage(st.name, "failed")
        finish({
          phase: "failed", streaming: false, answer,
          failure: {
            what: "The connection closed before Atlas finished.",
            why: "The stream ended without a completion event, so the answer above may be cut short.",
            next: "Re-run the query. If it keeps happening on long answers, a proxy or gateway timeout is the usual cause.",
          },
        })
      }
    } catch (e) {
      const stages = get().run.stages
      for (const s of STAGES) if (stages[s.name].status === "running") stage(s.name, "failed")
      finish({ phase: "failed", streaming: false, failure: failureFrom(e) })
    }
  },
}))

function gradeDetail(score: number | null | undefined, retries?: number, sufficient?: boolean) {
  let d = score != null ? `score ${score.toFixed(2)}` : ""
  if (sufficient === false) d += " · insufficient"
  if (retries) d += ` · ↻ ${retries}`
  return d
}

export const fmt = (n: number | null | undefined) => (n == null ? "—" : n.toLocaleString("en-US"))
export const fmtScore = (k: string, v: number) => (k === "bm25" ? v.toFixed(1) : k === "rrf" ? v.toFixed(3) : v.toFixed(2))

