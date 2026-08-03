# AI Resume Builder — Project Log

## Developer background
9+ years software development. Strong in React, Angular, Node/NestJS, MongoDB, MS SQL.
Learning Python specifically for this AI project (backend, FastAPI, AI/embeddings layer) —
not new to backend architecture or to Angular itself.

## Stack decisions (locked in)
- Backend: FastAPI (Python)
- LLM: Groq (llama-3.3-70b-versatile) via AsyncGroq client
- Embeddings: sentence-transformers, local model "all-MiniLM-L6-v2" (384 dimensions)
- Database: MongoDB Atlas (M0 free tier), native $vectorSearch, no separate vector DB
- Frontend: **Angular** (standalone components, signals-based) — switched from the
  original React plan; dev is more fluent in Angular and it's the better fit given
  the time budget
- Time budget: 15-20+ hrs/week, focused sprint pace

## Product scope
1. Upload existing resume → analyze for errors/weaknesses → suggest fixes → optionally
   auto-apply fixes → make ATS-friendly
2. Generate multiple targeted versions of one resume for different roles
3. Create a resume from scratch via a structured template flow (no upload required)
4. Auto-suggest additional skills/projects relevant to a target role (distinct from
   enhancement and targeted generation — this proposes NEW content, not a rewrite)
5. Import profile data from pasted LinkedIn/Naukri export text — NOT live scraping
   (ToS risk + technically fragile) — user pastes their own exported text instead
6. Full Angular frontend, built out feature-by-feature alongside the backend

Core technical pattern: RAG — parse resume → chunk text → embed chunks → store in
Atlas → on query, retrieve top-K relevant chunks via $vectorSearch → feed retrieved
chunks into LLM prompt for grounded generation. Fully built and verified working
end-to-end.

**Second core architectural pattern, added this session: structured resume data as
the source of truth.** Every resume document can carry a `structured_data` field
(contact, summary, education[], experience[] with bullets, skills[], projects[]) in
addition to `raw_text`. Critically, `raw_text` is no longer independently authored —
it is **deterministically regenerated from `structured_data`** via a pure Python
formatter (`utils/resume_formatter.py`, zero LLM calls) whenever `structured_data`
changes. `raw_text` still exists and still feeds chunking/embedding for `/search` and
`/ask-resume` — those two endpoints are entirely unaffected by this change. This is
what makes a real formatted resume preview and (eventually) clean PDF/DOCX export
possible, instead of guessing structure out of a flat text blob every time.

Not every resume has `structured_data` — extraction can fail, or a resume may predate
this architecture. Every endpoint that depends on it degrades gracefully (checks for
`None`, returns a clear 400, or falls back to a legacy text-only code path) rather
than crashing. This is a deliberate, bounded limitation, not a bug.

## Current status (as of this session — largest single session so far)

### Backend — DONE
- FastAPI skeleton, PDF/DOCX parsing, chunking, embeddings, Atlas persistence,
  $vectorSearch-based `/search` and `/ask-resume` — all from earlier sessions,
  unchanged and still verified working.
- **Ownership lockdown**: every resume-scoped endpoint (`/analyze-resume`,
  `/enhance-resume`, `/generate-targeted-resume`, `/suggest-additions`, `/search`,
  `/ask-resume`, `GET /resumes/{id}/versions`, `GET /resumes/{id}`) now requires auth
  AND verifies the resume belongs to `current_user` via a shared `get_owned_resume()`
  helper (404, not 403, on mismatch — doesn't leak which IDs are valid). Previously
  several of these trusted a bare `resume_id` with no ownership check at all.
- **Structured resume architecture (Phases 1–6, all done this session):**
  - Phase 1 — `schemas/resume_structure.py` (canonical `StructuredResume`,
    `ContactInfo`, `EducationItem`, `ExperienceItem`, `ProjectItem`), and
    `utils/resume_formatter.py::format_structured_resume()` — the deterministic
    structured→text renderer. `save_resume_version()` gained a `structured_data`
    parameter (defaults `None`, fully backward-compatible).
  - Phase 2 — `utils/resume_extraction.py::extract_structured_resume()`: one LLM
    call (temp 0.1, low-variance transcription not creative writing) that parses
    messy PDF/DOCX-extracted text into `StructuredResume`, same no-fabrication
    discipline as everywhere else. `/upload-resume` now calls this, then rebuilds
    `raw_text` canonically via the formatter instead of storing the raw parsed text
    verbatim. Falls back gracefully (`structured_data: None`, keeps the raw parsed
    text) if extraction fails — upload never hard-fails because of this.
  - Phase 3 — `Issue` schema gained `field_path` (e.g. `"experience[1].bullets[2]"`).
    `utils/resume_field_locator.py::locate_field_path()` finds where an issue's
    `original_text` lives in `structured_data` via substring search. Known
    limitation: exact-substring matching means duplicate bullets or LLM
    paraphrasing can cause a miss (`field_path: null`) — frontend must handle that
    by not offering "apply" for that issue.
  - Phase 4 — `/enhance-resume` still returns before/after previews only (no
    persistence, same as originally designed — user reviews before committing).
    New endpoint `POST /apply-resume-updates` takes accepted
    `{field_path, new_text}` pairs and writes them into `structured_data` **in
    place** (not a new version — enhance corrects the current resume, Tailor is
    what forks a new one), via `utils/resume_field_locator.py::apply_field_update()`.
  - Phase 5 — `/generate-targeted-resume` now has a structured path
    (`generate_targeted_resume_structured()`) and a legacy text-only fallback
    (`generate_targeted_resume_from_text()`), chosen once per request based on
    whether the source resume has `structured_data`. Structured path returns a
    full new `StructuredResume` (reordered/reworded, same no-fabrication rules),
    so tailored versions get a real preview too, not just flat text.
  - Phase 6 — `POST /accept-skill-suggestion` and `POST /accept-project-suggestion`:
    turn a suggested skill/project into a real `structured_data` entry. Both 400
    cleanly if the resume has no `structured_data` to update.
  - Shared helper `utils/resume_storage.py::persist_structured_update()`: the
    "regenerate raw_text → re-chunk → re-embed → update_one" sequence, used by
    `/apply-resume-updates` and both accept-suggestion endpoints so this logic
    lives in exactly one place.
- **Bugs fixed this session:**
  - Duplicate `/upload-resume` route definitions in `app.py` — the old inline-insert
    version (no extraction, no `structured_data`) was silently shadowing the new one
    since FastAPI resolves duplicate routes by registration order. Old one deleted.
  - `save_resume_version()` was missing the `structured_data` parameter entirely on
    first pass — call sites passed it, function didn't accept it → `TypeError` at
    runtime. Fixed.
  - `save_resume_version()` never set `user_id` except in the old inline
    `/upload-resume` block — meant every tailored/scratch resume was invisible to
    `GET /my-resumes`. Fixed; `user_id` now threaded through every call site.
  - `utils/targeted_generation.py`: `generate_targeted_resume_from_text()`
    referenced `TARGETING_SYSTEM_PROMPT_TEXT`, which didn't exist (only
    `TARGETING_SYSTEM_PROMPT` did) — `NameError` on the legacy path. Also had
    `generate_multi_role_resumes()` defined twice (old raw-text signature +
    new resume_doc-based signature) and a dead unused single-role
    `generate_targeted_resume()`. Cleaned up to one definition of each.
  - `/apply-resume-updates` was duplicating the chunk/embed/update_one sequence
    inline instead of calling the newly-extracted `persist_structured_update()`
    helper — refactored to call it.

### Frontend — DONE (Angular, standalone components + signals)
- **Auth**: `Login`/`Signup` (reactive forms), `Auth` service, JWT stored and
  attached via an HTTP interceptor, `authGuard` (functional `CanActivateFn`)
  protecting every non-public route.
- **Real routing**, replacing an earlier manual signal-toggle pattern in the root
  `App` component: `/login`, `/signup`, `/home` (dashboard), `/resumes` (list),
  `/resumes/upload`, `/resumes/new` (scratch builder), and nested under
  `/resumes/:id`: `/analyze`, `/target`, `/ask`, `/search`, `/suggestions`,
  `/versions`. `App` is now a thin shell (`<app-navbar>` + `<router-outlet>`) —
  it no longer knows about any feature component directly.
- **`Navbar`**: persistent nav (Home / My Resumes / Upload / Logout), plus
  resume-scoped links (Analyze/Tailor/Ask/Search/Suggestions/Versions) that appear
  only when inside a specific resume's routes — derived by watching `NavigationEnd`
  and regex-matching the URL, since the navbar sits above `<router-outlet>` and has
  no `ActivatedRoute` param chain of its own.
- **`ResumeList`**: fetches `GET /my-resumes`, links into each resume's `/analyze`.
- **`Upload`**: unchanged upload flow, "Analyze Resume" button now `router.navigate`s
  into `/resumes/:id/analyze` instead of emitting an `@Output()` for a parent to catch.
- **`ScratchBuilder`**: full reactive form (contact, target role, summary blurb,
  dynamic `FormArray`s for education/experience/projects, comma/newline-parsed
  skills/bullets/technologies) → `POST /create-resume-from-scratch`.
- **Resume-scoped components** (`Analysis`, `TargetedGeneration`, `AskResume`,
  `Search`, `Suggestions`, `Versions`): all converted from `@Input() resumeId` to
  reading `resumeId` from `this.route.parent!.paramMap` (subscription, not a
  one-time snapshot read — needed since Angular reuses the component instance when
  only the `:id` param changes between two resumes on the same route).
- **`ResumePreview`** (shared component): renders `StructuredResume` as an actual
  formatted resume (header, sections, bullets) with real CSS, not `<pre>{{raw_text}}`.
- **Split-screen workspace shell** (`ResumeWorkspace`, mounted at `resumes/:id`):
  left panel is a `<router-outlet>` for whichever child page is active, right panel
  is `<app-resume-preview>` fed by a route-scoped `ResumeWorkspaceService`
  (`providers: [...]` on the shell component, not `providedIn: 'root'`, so each
  resume gets a fresh instance and nothing goes stale across navigations).
- **Live preview updates**: `Analysis`'s new "Apply Changes" step
  (`POST /apply-resume-updates`) and `Suggestions`'s "Add to Resume" buttons
  (`POST /accept-skill-suggestion` / `/accept-project-suggestion`) both call
  `workspace.applyLocalUpdate(...)` on success — the right-side preview updates
  immediately, no refetch, no reload.

### NOT YET DONE
- **PDF/DOCX export/download** — the actual "download your finished resume" button.
  Deferred until the workspace preview itself was confirmed correct; natural next
  step now that `structured_data` is reliable across every write path.
- **`/import-profile`** — no frontend or backend yet, still just a planned
  `source_type: "imported"` note.
- **Legacy/unstructured resumes in the workspace**: any resume without
  `structured_data` (extraction failed, or predates this architecture) shows a
  "no preview available" message in the split-screen right panel instead of a
  formatted resume — expected, not a bug, but a real gap for older test data.
- **`field_path` substring-matching fragility** (Phase 3/4) — works for the common
  case, silently fails to match on duplicate bullets or slightly-reworded LLM output.
  A more robust addressing scheme (e.g. stable per-bullet IDs) would fix this but
  wasn't built this session.
- ATS score is computed (`ats_fit` in `/analyze-resume`) but not yet surfaced
  prominently in the new workspace/preview UI — still only in the analysis issue list.
- Old scoring-weight and overall_score-averaging caveats from earlier sessions
  (rule_checks.py weights untuned, overall_score is a flat unweighted average)
  still stand, untouched this session.

## Decisions log (new entries this session)
- Switched frontend from React to Angular — dev fluency, not a technical necessity;
  the backend API contract doesn't care which frontend consumes it.
- `structured_data` is the source of truth; `raw_text` is *derived*, never
  independently written, via a pure deterministic formatter — chosen specifically
  so the two representations can never drift out of sync with each other. This was
  a deliberate escalation from an earlier "middle path" option (structured data for
  scratch-built resumes only) to full coverage across upload/enhance/tailor too,
  at real extra cost/complexity, in exchange for a genuinely reliable formatted
  preview and future export.
- `/enhance-resume` (preview) and `/apply-resume-updates` (persist) stay two
  separate calls, not one — preserves the original design intent (user reviews
  before committing) while still allowing the applied result to persist and
  propagate to the live preview.
- Enhance/Suggestions-accept edit the resume **in place** (`update_one`), while
  Tailor still creates a **new version** (`save_resume_version`) — different
  actions have genuinely different semantics (correcting vs. forking) and the
  persistence strategy reflects that rather than being uniform for its own sake.
- `ResumeWorkspaceService` is deliberately NOT a root singleton — provided at the
  `ResumeWorkspace` shell component level so Angular gives each resume a fresh
  instance and destroys it on navigation away, avoiding manual stale-state cleanup.
- Ownership checks (`get_owned_resume`) were retrofitted onto every resume-scoped
  endpoint that lacked them, once identified as a real gap — prioritized ahead of
  new features once found, rather than deferred.

## How to use this file
Paste this file's current contents at the start of any new session, or upload it
directly to a Claude.ai Project's knowledge base along with the current backend
files (app.py, db.py, the utils/ package, and the schemas/ package) and the Angular
frontend repo/URL. Update and re-upload at the end of each session to keep it current.