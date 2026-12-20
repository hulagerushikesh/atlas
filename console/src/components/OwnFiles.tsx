import { useCallback, useEffect, useRef, useState } from "react"
import { ArrowRight, CircleCheck, CircleX, FileText, Trash2, Upload } from "lucide-react"
import { toast } from "sonner"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { ApiError, clearMySheet, getMySheet, getSuggestions, messageOf, postUpload, store as ls, type MySheet, type RejectedUpload } from "@/lib/api"
import { fmt, useAtlas } from "@/lib/store"
import { cn } from "@/lib/utils"

/**
 * P1: a stranger's own sheet (docs/p1-own-documents.md §5). Shown in the
 * answer pane while the sheet is empty, so it works on a phone where the
 * corpus pane is hidden, and as a dialog from the account menu after that.
 * The server enforces every limit; this only says them first.
 */

const CONSENT = "atlas_own_consent"

interface Row { name: string; ok: boolean; note: string }

export function OwnFiles({ compact = false, onAsk }: { compact?: boolean; onAsk?: (q: string) => void }) {
  const { sheet, loadSources, ask, set } = useAtlas()
  const [mine, setMine] = useState<MySheet | null>(null)
  const [ideas, setIdeas] = useState<string[]>([])
  const [thinking, setThinking] = useState(false)
  const triedFor = useRef("")
  const [problem, setProblem] = useState<string | null>(null)
  const [consent, setConsent] = useState(() => ls.get(CONSENT) === "1")
  const [busy, setBusy] = useState(false)
  const [dragging, setDragging] = useState(false)
  const [rows, setRows] = useState<Row[]>([])
  const [confirming, setConfirming] = useState(false)
  const picker = useRef<HTMLInputElement>(null)

  const refresh = useCallback(() => {
    getMySheet().then((m) => { setMine(m); setProblem(null) })
      .catch((e: unknown) => setProblem(messageOf(e)))
  }, [])
  useEffect(refresh, [refresh])

  // B3: three questions from the person's own passages. Asked for once per
  // set of files; the server keeps them, so a reload is free.
  useEffect(() => {
    if (!mine?.sheet || !mine.files.length || mine.allowance?.stopped) { setIdeas([]); return }
    if (mine.suggestions?.length) { setIdeas(mine.suggestions); return }
    const key = mine.files.map((f) => `${f.name}:${f.pages}`).join("|")
    if (triedFor.current === key) return
    triedFor.current = key
    setThinking(true)
    getSuggestions().then((r) => setIdeas(r.suggestions)).catch(() => setIdeas([]))
      .finally(() => setThinking(false))
  }, [mine])

  const askIdea = (text: string) => {
    if (onAsk) { onAsk(text); return }
    set({ ownFilesOpen: false })
    void ask(text, { top_k: 5, stream: true })
  }

  const tick = (v: boolean) => { setConsent(v); ls.set(CONSENT, v ? "1" : "") }

  const upload = async (files: File[]) => {
    if (!files.length || busy || !consent || !mine?.sheet) return
    setBusy(true); setRows([])
    try {
      const r = await postUpload(files, mine.sheet)
      setRows([
        ...r.accepted.map((n) => ({ name: n, ok: true, note: "ready" })),
        ...r.rejected.map((x) => ({ name: x.filename, ok: false, note: x.reason })),
      ])
      if (r.documents_processed < r.accepted.length)
        toast.warning("Some files had no readable text", { description: "A scanned PDF holds pictures of pages, not text, so there is nothing to search." })
      void loadSources()
    } catch (e) {
      const refused = e instanceof ApiError ? (e.detail as { rejected?: RejectedUpload[] } | undefined)?.rejected : undefined
      if (refused?.length) setRows(refused.map((x) => ({ name: x.filename, ok: false, note: x.reason })))
      else setRows([{ name: files.length === 1 ? files[0].name : `${files.length} files`, ok: false, note: messageOf(e) }])
    } finally {
      setBusy(false)
      if (picker.current) picker.current.value = ""
      refresh()
    }
  }

  const clearAll = async () => {
    setConfirming(false); setBusy(true)
    try {
      const r = await clearMySheet()
      toast.success("Your files are deleted", { description: `${fmt(r.removed_files)} files · ${fmt(r.removed_passages)} passages · cached answers too` })
      setRows([])
      void loadSources()
    } catch (e) {
      toast.error("Delete failed", { description: messageOf(e) })
    } finally {
      setBusy(false); refresh()
    }
  }

  if (problem) return <Notice what="Your sheet could not be loaded." why={problem} next="Reload the page, or sign in again." />
  if (!mine) return <div className="label normal-case tracking-normal">Loading your sheet…</div>
  if (mine.full || !mine.sheet)
    return <Notice what="Uploads for new people are full for now." why="Atlas runs on a free search database with room for a fixed number of personal sheets." next="Try again in a few days. The DuckDB manual still answers questions without an account." />

  const L = mine.limits
  const a = mine.allowance
  const allowed = consent && !busy && (!a || !a.stopped)

  return (
    <div className={cn("space-y-4", compact ? "" : "max-w-[60ch]")}>
      {!compact && (
        <div>
          <h2 className="font-display text-[22px] font-semibold leading-tight">Try Atlas on your own files</h2>
          <p className="mt-1 text-[17px] leading-[1.55] text-ink-2">
            Add a few documents to your private sheet, then ask about them. Every answer cites the passage it came from. Only you can see this sheet.
          </p>
        </div>
      )}

      <div className="font-mono text-[11px] uppercase tracking-[0.06em] text-ink-3">
        {L.max_files} files · {L.max_pages} pages · {L.max_file_mb} MB a file · md txt pdf html
      </div>

      <label className="flex cursor-pointer items-start gap-2 text-[14px] leading-snug text-ink-2">
        <input type="checkbox" className="mt-0.5 size-4 accent-[var(--blue)]" checked={consent} onChange={(e) => tick(e.target.checked)} />
        <span>
          I won't upload confidential or personal data. Files are processed by Google's Gemini API and kept by Atlas until I delete them, or for 30 days after my last question. <a className="underline underline-offset-2" href="/privacy" target="_blank" rel="noreferrer">Privacy</a>
        </span>
      </label>

      <input ref={picker} type="file" multiple accept=".md,.markdown,.txt,.pdf,.html,.htm" className="sr-only"
        aria-label="Choose your files" onChange={(e) => void upload(Array.from(e.target.files ?? []))} />
      <div
        role="button" tabIndex={allowed ? 0 : -1} aria-disabled={!allowed}
        onKeyDown={(e) => { if (allowed && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); picker.current?.click() } }}
        onDragOver={(e) => { e.preventDefault(); if (allowed) setDragging(true) }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => { e.preventDefault(); setDragging(false); if (allowed) void upload(Array.from(e.dataTransfer.files)) }}
        onClick={() => { if (allowed) picker.current?.click() }}
        className={cn(
          "press flex flex-col items-center gap-1 rounded-md border border-dashed px-4 py-6 text-center transition-colors",
          allowed ? "cursor-pointer " + (dragging ? "border-blue bg-blue-soft" : "border-border hover:border-ink-3") : "cursor-not-allowed opacity-50",
        )}
      >
        <Upload className="size-5 text-ink-3" />
        <span className="text-[15px]">{busy ? "Reading your files…" : consent ? "Drop files here, or click to choose" : "Tick the box above first"}</span>
        <span className="font-mono text-[11px] text-ink-3">One upload a minute</span>
      </div>

      {rows.length > 0 && (
        <ul className="space-y-1 font-mono text-[12px]" aria-live="polite">
          {rows.map((r) => (
            <li key={r.name} className="flex items-start gap-2">
              {r.ok ? <CircleCheck className="mt-px size-3.5 shrink-0 text-good" /> : <CircleX className="mt-px size-3.5 shrink-0 text-bad" />}
              <span className="min-w-0 truncate">{r.name}</span>
              <span className="shrink-0 text-ink-3">· {r.note}</span>
            </li>
          ))}
        </ul>
      )}

      {(thinking || ideas.length > 0) && (
        <div className="space-y-1.5" aria-live="polite">
          <div className="label">Try asking</div>
          {thinking ? (
            <p className="font-mono text-[12px] text-ink-3">Writing three questions from your files…</p>
          ) : (
            <ul className="space-y-1">
              {ideas.map((idea) => (
                <li key={idea}>
                  <button type="button" onClick={() => askIdea(idea)}
                    className="press flex w-full items-start gap-1.5 rounded-md border px-2.5 py-1.5 text-left text-[15px] leading-snug transition-colors hover:border-ink-3 hover:bg-muted">
                    <ArrowRight className="mt-1 size-3.5 shrink-0 text-ink-3" />
                    <span>{idea}</span>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}

      <div className="space-y-2 border-t pt-3">
        <div className="flex items-center justify-between font-mono text-[12px] tabular-nums text-ink-2">
          <span className="label">Your files</span>
          <span>{fmt(mine.files.length)} of {L.max_files} · {fmt(mine.pages_used)} of {L.max_pages} pages</span>
        </div>
        {mine.files.length === 0 ? (
          <p className="text-[14px] text-ink-3">None yet.</p>
        ) : (
          <>
          {!compact && ideas.length === 0 && !thinking && <p className="text-[15px]">Ready. Ask about your files in the box below.</p>}
          <ul className="space-y-0.5 font-mono text-[12px] text-ink-2">
            {mine.files.map((f) => (
              <li key={f.name} className="flex items-center gap-2">
                <FileText className="size-3 shrink-0 text-ink-3" />
                <span className="min-w-0 flex-1 truncate" title={f.name}>{f.name}</span>
                <span className="tabular-nums text-ink-3">{f.pages} p</span>
              </li>
            ))}
          </ul>
          </>
        )}
        {a && (
          <div className="font-mono text-[12px] tabular-nums text-ink-3">
            Free allowance today: ₹{a.spent_today_inr.toFixed(2)} of ₹{a.daily_inr.toFixed(2)} used
            {a.stopped && <span className="text-warn"> · used up, resets 5:30 am IST</span>}
          </div>
        )}
        {mine.files.length > 0 && (
          confirming ? (
            <div className="flex flex-wrap items-center gap-2 text-[14px]">
              <span>Delete all {mine.files.length} files from {sheet === mine.sheet ? "this" : "your"} sheet?</span>
              <Button size="sm" variant="outline" className="press border-bad text-bad" disabled={busy} onClick={() => void clearAll()}>Delete</Button>
              <Button size="sm" variant="ghost" className="press" onClick={() => setConfirming(false)}>Cancel</Button>
            </div>
          ) : (
            <Button size="sm" variant="outline" className="press gap-1.5 border-bad text-bad" disabled={busy} onClick={() => setConfirming(true)}>
              <Trash2 className="size-3.5" /> Delete all my files
            </Button>
          )
        )}
      </div>
    </div>
  )
}

function Notice({ what, why, next }: { what: string; why: string; next: string }) {
  return (
    <div role="alert" className="max-w-[60ch] border-l-[3px] border-bad bg-bad-soft px-3 py-2 font-mono text-[13px]">
      <div>{what}</div>
      <div className="text-ink-2">{why}</div>
      <div className="text-ink-2">{next}</div>
    </div>
  )
}

export function OwnFilesDialog() {
  const { ownFilesOpen, set } = useAtlas()
  return (
    <Dialog open={ownFilesOpen} onOpenChange={(o) => set({ ownFilesOpen: o })}>
      <DialogContent className="grid-cols-[minmax(0,1fr)] sm:max-w-lg">
        <DialogHeader>
          <DialogTitle className="font-display text-[22px] font-semibold">Your files</DialogTitle>
          <DialogDescription>Your private sheet. Add, check or delete what Atlas answers from.</DialogDescription>
        </DialogHeader>
        {ownFilesOpen && <OwnFiles compact />}
      </DialogContent>
    </Dialog>
  )
}
