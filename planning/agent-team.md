# Atlas agent team — proposal (not started)

Status: **approved by the owner, 2026-12-30 ("go").** Agent files in `.claude/agents/`; templates in `planning/requirements/` and `planning/specs/`. First trial: the per-question tables script for the test-set runs.

## 1. The team

| Role | Who | What it does | What it may touch | Model |
|---|---|---|---|---|
| **Team lead** | The main Claude session (the one you talk to) | Splits work into tasks, assigns them, reviews every result, runs the checks, opens and merges PRs, asks you for spend and laptop time, sends you the one reply | Everything it can touch today | Opus |
| **Product owner** | Agent | Turns your message plus the plan, decisions and feedback into a one-page requirement: the goal, who it is for, what "done" means, what is out of scope | Reads everything; writes only `planning/requirements/` | Opus |
| **Business analyst** | Agent | Turns the requirement into a spec: acceptance criteria, edge cases, test cases, the files likely involved, and the risks (money, laptop, live site, privacy) | Reads everything; writes only `planning/specs/` | Sonnet |
| **Dev: answer pipeline** | Agent, own git worktree | Backend work in `src/atlas` (retrieval, generator, API) | Its worktree only | Sonnet |
| **Dev: research and evaluation** | Agent, own git worktree | Study scripts, metrics, analysis, figures, tables in `scripts/`, `src/atlas/evaluation`, `docs/research` | Its worktree only | Opus |
| **Dev: console and docs** | Agent, own git worktree | The web console, the quickstart, the README | Its worktree only | Sonnet |
| **QA reviewer** | Agent, fresh eyes | Reviews each dev's change against the spec without seeing the dev's reasoning; runs the tests; reports bugs | Read and test only, no edits | Opus |
| **Paper writer** (week 2 only) | Agent | Drafts paper sections from stored results; every number must point to a file | `paper/` only | Opus |

## 2. How one piece of work flows

1. You send a message to the team lead.
2. The team lead hands your message to the **product owner**, which writes the requirement.
3. The **business analyst** turns that requirement into a spec with acceptance criteria.
4. The team lead splits the spec into tasks. Tasks that don't touch the same files run **in parallel**, each dev in its own copy of the repo.
5. The **QA reviewer** checks each finished task against the spec. Anything that fails goes back to the dev once. A task that fails twice comes to the team lead.
6. The team lead runs lint, typecheck and tests, opens one PR, merges it after CI passes, and sends you **one reply** in the usual format.

The requirement and spec are saved files, so a later session (or you) can read why something was built.

## 3. Rules every agent follows (same as today)

- **Only the team lead talks to you.** It alone asks for spend or laptop time, pushes, merges and replies. Agents never deploy.
- **No paid calls inside agents.** Gemini runs (₹) and the release check stay with the team lead, after your approval.
- **Laptop limit (D-0120):** at most **2 dev agents at once**. No Ollama, Docker or long jobs inside an agent; those are asked for by the team lead as today.
- **Secrets:** agents never read `.env`, key files or Google secrets.
- The frozen test set and the analysis plan are read-only for every agent.

## 4. Where it speeds things up, and where it doesn't

Faster: independent pieces running side by side. For example, in week 2 the analysis script, the figures, the reproducibility package and drafts of two paper sections could all run at once. Review is also better, because the QA reviewer doesn't share the dev's blind spots.

Not faster: anything waiting on you (spend approvals, labelling 60 answers, the deploy), on Gemini runs, on the laptop being free, or on CI. That waiting is most of the current two-day slip. Small one-file changes also get slower, so the team lead skips the product owner and analyst for those.

Cost: a task done by the full team uses roughly **3–5 times more of your Claude plan's usage** than one session doing it alone. It costs no ₹ on Google.

## 5. What gets built when you say go

- Six agent definition files in `.claude/agents/` (product owner, analyst, three devs, QA reviewer), each with its role, allowed files, tools and model. The paper writer is added in week 2.
- `planning/requirements/` and `planning/specs/` with one-page templates.
- A note in `planning/PLAN.md` describing the flow.
- A trial on one real task, such as the closed-book analysis script, so you can judge whether it's actually faster before it becomes the default.
