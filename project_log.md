# AI Resume Builder — Project Log

## Developer background
9+ years software development. Strong in React, Angular, Node/NestJS, MongoDB, MS SQL.
Currently learning Python specifically for this AI project — not new to backend architecture,
just new to Python idioms, FastAPI, and the AI/embeddings layer.

## Stack decisions (locked in)
- Backend: FastAPI (Python)
- LLM: Groq (llama-3.3-70b-versatile) via AsyncGroq client
- Embeddings: sentence-transformers, local model "all-MiniLM-L6-v2" (384 dimensions)
- Database: MongoDB Atlas (M0 free tier) — dev already knows Mongo, Atlas has native
  $vectorSearch so no separate vector DB needed for v1
- Frontend: Angular (switched from originally-planned React this session — dev's
  strongest framework background is actually Angular/Node/NestJS; starting now,
  in parallel with/instead of the 2 remaining backend endpoints, since 7 of 9
  planned endpoints are already stable and enough to build a real working app
  around)
- Time budget: 15-20+ hrs/week, focused sprint pace

## Product scope
Resume builder app with these flows:
1. Upload existing resume → analyze for errors/weaknesses → suggest fixes → optionally
   auto-apply fixes → make ATS-friendly
2. Generate multiple targeted versions of one resume for different roles (e.g. "make
   this an AI Engineer resume" AND "make this a MEAN Stack Tech Lead resume" from the
   same base resume) — reuses the same base resume + retrieval
3. (NEW - added this session) Create a resume from scratch via a structured template
   flow (no upload required) — for users with no existing resume
4. (NEW) Auto-suggest additional skills/projects relevant to a target role, not just
   rewrite what's already there — a distinct capability from enhancement (which only
   improves existing content) and targeted generation (which only reorders/reweights
   existing content)
5. (NEW) Import profile data (education, skills, role history, contact info, experience)
   from LinkedIn/Naukri-style profile exports or pasted profile text - explicitly NOT
   live scraping (against ToS for both platforms, legally risky, and technically
   fragile against anti-bot measures). Users paste their exported/copied profile text
   and it's parsed the same way an uploaded resume is.
6. (NEW) Full React frontend, iterated on progressively as backend features stabilize

Core technical pattern: RAG (Retrieval-Augmented Generation) — parse resume → chunk text →
embed chunks → store in Atlas → on query, retrieve top-K relevant chunks via
$vectorSearch → feed retrieved chunks (not raw full text) into LLM prompt for grounded
generation. This part is fully built and verified working end-to-end.

Working philosophy going forward: dev wants to understand the "why" behind each design
choice as we build, not just receive finished code - so each new feature session should
walk through the reasoning (why this approach vs alternatives) before/alongside the
implementation, same as analysis/enhancement/generation were built.

## Current status (as of Week 5, in progress — ahead of original schedule)

DONE:
- FastAPI app skeleton with /generate-summary, /upload-resume, /search, /ask-resume
- PDF parsing (pypdf) and DOCX parsing (python-docx)
- Text chunking with sliding window (spilt_text_into_chunks.py) — ChunkModel +
  ProcessingResponse pydantic models
- Embedding generation (vectorizer.py) using sentence-transformers, handles both raw
  strings and ChunkModel objects via hasattr(chunk, "text") check
- MongoDB Atlas connected (migrated from local Mongo specifically to get $vectorSearch,
  which is Atlas-only, not available in local/Community MongoDB)
- Full persistence — /upload-resume saves resume doc (raw_text, chunks, embeddings) to
  Atlas resumes collection
- Atlas Vector Search index ("vector_index") created on chunks.embedding field,
  384 dims, cosine similarity, "bring your own embeddings" mode — status Active
- /search endpoint — real semantic search using $vectorSearch aggregation pipeline
  (retrieval.py), filtered by resume_id, verified working
- /ask-resume endpoint — real RAG loop: retrieves top-K chunks via $vectorSearch,
  feeds them into Groq prompt, returns grounded JSON answer. Verified working
  end-to-end with a real uploaded resume.
- db.py loads .env via load_dotenv() internally (called before any os.getenv() in that
  file), so it's self-contained regardless of import order elsewhere
- search_engine.py (numpy cosine similarity) kept as a fallback/local-dev utility, no
  longer used in the live /search or /ask-resume paths but still valid for testing
  chunking/embedding quality offline without Atlas
- /analyze-resume endpoint — hybrid analysis engine, verified working end-to-end
  against real uploaded resumes:
  - rule_checks.py (utils/) — deterministic, zero-cost checks over raw full text:
    contact info (email/phone regex), core section headers present (Experience/
    Education/Skills), work-history dates present, resume length (word count),
    weak/passive phrases ("responsible for", "worked on", etc.), clichés
    ("references available upon request", etc.). Produces issues + two category
    scores: ats_fit, formatting.
  - llm_checks.py (utils/) — single narrow Groq call (llama-3.3-70b-versatile,
    JSON mode) scoped ONLY to clarity and impact (writing quality, vague language,
    quantified achievements vs task-only bullets). Explicitly instructed not to
    touch anything rule_checks.py already covers, to avoid duplicate/contradictory
    findings and keep the prompt (and cost) small.
  - /analyze-resume endpoint (app.py) — fetches raw_text via a plain
    resumes_collection.find_one (NOT retrieve_top_chunks/$vectorSearch — analysis
    needs the whole document, not a similarity-ranked slice), runs rule_checks +
    llm_checks, merges issues, averages the 4 category scores into overall_score.
    Returns resume_id, overall_score, category_scores, issues, word_count.
  - Unit-tested rule_checks.py standalone against 3 sample resumes (strong/weak/
    short) before wiring into the endpoint — confirmed issues and score deltas
    move in the correct direction for each category.
- Schemas refactored out of app.py into a schemas/ package, split by feature domain
  (summary.py, search.py, analysis.py, enhancement.py) with __init__.py re-exporting
  everything so app.py imports stay a single clean `from schemas import (...)` block.
  app.py is now just imports + security dependency + endpoints — no inline Pydantic
  models. Swagger/OpenAPI docs unaffected (model location doesn't matter to FastAPI's
  schema generation, only the imported object references do).
- Issue schema (schemas/analysis.py) gained a `source_text: Optional[str] = None`
  field — the exact line/snippet an issue refers to, so enhancement has something
  concrete to rewrite. Populated two ways:
  - rule_checks.py: for weak-phrase/cliché issues, a new _extract_snippet() helper
    finds the actual line containing the flagged phrase (line-based, not a raw
    character window — an earlier window-based version was buggy, it crossed line
    breaks and pulled in unrelated text; fixed and verified via manual test).
    Whole-document issues (missing email/phone/dates, length) correctly leave
    source_text as None since they aren't tied to one line.
  - llm_checks.py: prompt now explicitly requires the model to return the exact
    verbatim original line as source_text for every clarity/impact issue it flags.
- /enhance-resume endpoint — verified working end-to-end:
  - schemas/enhancement.py — EnhanceIssueInput (description, suggestion,
    original_text), EnhanceResumeRequest (resume_id + list of issues),
    EnhancedItem (original/enhanced/description), EnhanceResumeResponse.
  - utils/enhancement.py — run_enhancement(), one BATCHED Groq call for all
    selected issues at once (not one call per issue) for cost/consistency.
    System prompt hard-enforces the no-fabrication rule from the decisions log:
    preserve every existing fact, strengthen verbs/wording only, never invent
    metrics/tools/titles not already present or implied.
  - Endpoint takes resume_id + a list of specific issues the user chose to fix
    (not "fix everything automatically", and not raw resume_id alone) — caller
    passes source_text (from /analyze-resume's Issue.source_text) as
    original_text. Returns before/after per issue so the user can accept/reject
    each rewrite individually rather than getting a silent full-resume rewrite.
- /generate-targeted-resume endpoint — verified working end-to-end:
  - schemas/generation.py — GenerateTargetedResumeRequest (resume_id +
    target_role), EmphasisChange (item/action/reason), GenerateTargetedResumeResponse
    (tailored_resume + emphasis_summary).
  - utils/targeted_generation.py — generate_targeted_resume(), single Groq call
    operating on raw full text via find_one (same reasoning as /analyze-resume:
    no natural query vector for "everything relevant to this role", so
    $vectorSearch/chunks are the wrong tool here). Returns a fully rewritten
    resume PLUS a human-readable emphasis_summary explaining what was
    emphasized/de-emphasized/reordered/reworded and why.
  - Same no-fabrication hard rule as enhancement: reorder/reword/trim freely,
    but never invent new employers, titles, dates, tools, or metrics not already
    present or implied in the original resume. Prompt explicitly instructs the
    model to say so honestly in emphasis_summary if the resume has little
    genuine relevance to the target role, rather than fabricating a fit.
  - v1 is generate-and-return only, NOT persisted back to Mongo yet — flagged as
    a likely fast-follow once generation quality is confirmed, since the product
    scope implies multiple saved versions per resume (e.g. "AI Engineer" version
    + "Backend Engineer" version, both retrievable later).
- Multi-role generation — extended /generate-targeted-resume from a single
  target_role to target_roles: list[str], verified working end-to-end:
  - generate_targeted_resume() (single-role, one Groq call) left completely
    UNCHANGED. Added generate_multi_role_resumes() as a thin orchestration layer
    on top, using asyncio.gather() to run one call per role CONCURRENTLY rather
    than sequentially in a for-loop - N roles takes roughly the same wall-clock
    time as 1 role, not N times as long, since the calls are fully independent.
  - Deliberately chose separate calls per role (not one batched prompt covering
    all roles) for quality: a single prompt juggling multiple role framings at
    once tends to produce mushier, hedged output for each, versus sharp, focused
    output per role from isolated calls. This is the opposite tradeoff from
    enhancement.py's batching decision, and for a different reason (enhancement
    batches short line-edits where tone consistency matters; here isolation
    matters more than the small cost/latency savings batching would give).
  - Response now wraps a list of TargetedResumeResult (one per requested role)
    under `results`, instead of one role's fields directly on the response body.
- /suggest-additions endpoint — verified working end-to-end:
  - schemas/suggestions.py — SuggestAdditionsRequest (resume_id only, general
    suggestions not tied to a specific target role), SkillSuggestion (skill +
    reason), ProjectSuggestion (title + description + reason),
    SuggestAdditionsResponse.
  - utils/suggestions.py — suggest_additions(), single Groq call, infers the
    candidate's field/seniority from their existing resume text and suggests
    adjacent skills/projects they DON'T currently have.
  - Fundamentally different risk profile from enhancement/targeted-generation:
    those two only ever rephrase/reorder things already true about the
    candidate. This is the first endpoint proposing things that AREN'T true
    yet, so the system prompt spends most of its length on FRAMING rules
    (never phrase a suggestion the way it would read if already an existing
    skill/achievement) rather than task instructions - a badly-framed
    suggestion here risks being copy-pasted into a resume as a fabricated
    qualification, which is a materially worse failure mode than a mediocre
    /analyze-resume issue description.
- Version persistence — verified working end-to-end:
  - Design: every version (uploaded, tailored, scratch, imported) is stored as
    its OWN full document in the same resumes collection, chunked + embedded
    like any other resume - not a nested array, not a separate collection.
    New fields: source_type ("uploaded"|"tailored"|"scratch"|"imported"),
    parent_resume_id (None for uploads/scratch/imports, set for derived
    versions), version_label (human-readable, e.g. the target_role).
  - Why this design: /search, /ask-resume, /analyze-resume, /enhance-resume all
    already just do resumes_collection.find_one({"_id": resume_id}) with zero
    awareness of "versions" as a concept - so any version created this way
    works with ALL of them immediately, unchanged. Verified by running
    /analyze-resume directly on a freshly-generated tailored resume_id with no
    code changes needed - confirmed working.
  - utils/resume_storage.py — save_resume_version() (chunk+embed+insert, shared
    by /upload-resume and /generate-targeted-resume, removing duplicated
    chunking logic that used to live inline in /upload-resume only) and
    list_versions() (find by parent_resume_id).
  - schemas/versioning.py — ResumeVersionSummary, ListVersionsResponse.
  - /upload-resume refactored to call save_resume_version() with
    source_type="uploaded" instead of inline chunk/embed/insert logic.
  - /generate-targeted-resume now persists EACH generated tailored version
    (source_type="tailored", parent_resume_id=original resume_id,
    version_label=target_role) and returns each version's new resume_id in
    TargetedResumeResult, instead of generate-and-discard.
  - New endpoint: GET /resumes/{resume_id}/versions — lists all versions
    derived from a given original resume_id.
  - Known limitation, documented on purpose: parent_resume_id is a flat,
    one-level link (a tailored version always points at an original, never at
    another tailored version) - fine for now, would need rethinking if
    "tailor a tailored resume" becomes a feature.

BUGS FIXED THIS SESSION:
- chucks_vector/chunks_vectors typo → renamed consistently to chunk_vectors
- Missing import of generate_embeddings_for_chunks in app.py (NameError on upload)
- vectorizer.py couldn't handle plain query strings (only ChunkModel objects) — fixed
  with hasattr(chunk, "text") branch, now accepts both
- load_dotenv() was called after `from db import resumes_collection`, so MONGO_URI env
  var wasn't loaded in time — silently fell back to local Mongo. Fixed by moving
  load_dotenv() inside db.py itself, before its os.getenv() calls
- /ask-resume's Groq system prompt didn't mention JSON or specify the 'answer' key —
  fixed prompt to explicitly require a JSON object with key 'answer'
- retrieve_top_chunks signature changed from taking a pre-fetched resume_doc to taking
  resume_id directly, since $vectorSearch must query the live collection, not an
  already-fetched document. Both /search and /ask-resume updated to match (removed
  their separate find_one calls)
- ServerSelectionTimeoutError / SSL: TLSV1_ALERT_INTERNAL_ERROR on /upload-resume —
  looked like a code/environment issue (Python 3.14 + pymongo/motor TLS stack) but
  root cause was actually simpler: home/dev machine's public IP had changed, so it
  fell outside Atlas's Network Access IP allow-list. Fixed by updating the allow-list
  entry in Atlas. Worth remembering: this class of error (all shard nodes fail
  identically with a TLS-layer error, nothing in the code changed) is a good signal
  to check Atlas Network Access / IP allow-list FIRST before chasing driver-version
  or Python-version theories.

NOT YET DONE (this is most of the remaining product):
- Template-based "create new resume from scratch" flow — structured input (contact,
  education, experience, skills, projects) instead of an uploaded file, for users
  with no existing resume.
- Profile import from pasted LinkedIn/Naukri export text — parse the same way
  /upload-resume parses PDF/DOCX, just with a different input format. Explicitly NOT
  live scraping (ToS risk on both platforms + technically fragile against anti-bot
  measures) - user pastes their own exported/copied text instead.
- No React frontend at all — zero frontend code exists yet
- No auth
- No export (PDF/DOCX output)
- No deployment
- $vectorSearch currently over-fetches (limit: top_k * 5) then filters by resume_id
  in a later $match stage, because per-document pre-filtering inside $vectorSearch
  itself requires resume_id to be a separately indexed filterable field — not set up
  yet. Fine for now with few resumes; revisit if this scales to many resumes/users.
- rule_checks.py scoring weights (ats_fit: -30 email/-15 phone/-20 dates;
  formatting: -20/missing section, -15 length, up to -20 weak phrases, up to -10
  clichés) are first-guess defaults, NOT yet tuned against real resumes. Testing
  showed a short resume missing both phone and dates still scored ats_fit: 65 —
  reasonable but worth revisiting once more real (non-synthetic) resumes have
  been run through it.
- overall_score in /analyze-resume is a plain unweighted average of the 4 category
  scores (ats_fit, formatting, clarity, impact). Intentionally simple for v1 — flagged
  as a likely place to introduce weighting later (e.g. impact/clarity weighted higher
  than formatting) once real usage data suggests it.

## Honest distance-to-goal assessment (as of this session)
Backend RAG infrastructure, the analysis engine, enhancement, and role-targeted
generation are all solid and verified working end-to-end — that core is genuinely
~50% of the ORIGINAL scope. But scope expanded this session (multi-role generation,
skill/project auto-suggestion, from-scratch creation, profile import, plus the
already-planned frontend/auth/export/deploy), so as a share of the NEW total scope,
completeness is closer to 35-40%. Realistic estimate from here: ~5-6 more weeks at
current pace — up from the earlier ~3-4 week estimate, specifically because of the
new backend surface area (auto-suggestion, from-scratch flow, profile import) added
on top of the frontend work, which was already the single biggest remaining chunk.

## Schedule
- Week 3 (DONE — see above)
- Week 4 (DONE — see above): resume analysis engine — /analyze-resume endpoint, hybrid
  rule-based + LLM checks, category scores + overall rollup, operates on raw full text.
  All three design decisions resolved: hybrid (not rule-only or LLM-only); category
  scores with overall rollup (not single score); raw full text (not retrieved chunks).
- Week 5 (in progress, scope expanded mid-week):
  - DONE: schemas/ package refactor (out of app.py, split by domain)
  - DONE: /enhance-resume endpoint, verified working end-to-end.
  - DONE: /generate-targeted-resume endpoint, verified working end-to-end (single
    target_role only, no persistence yet).
  - DONE: multi-role generation (target_roles: list[str], asyncio.gather concurrency,
    separate call per role). Verified working end-to-end.
  - DONE: /suggest-additions endpoint (skills + projects together, general not
    role-specific). Verified working end-to-end.
  - Week 5 backend scope now COMPLETE.
- Week 6 (in progress): 
  - DONE: version persistence — see DONE section above. save_resume_version()
    shared helper, source_type/parent_resume_id/version_label fields,
    /generate-targeted-resume now saves each tailored version, new
    GET /resumes/{resume_id}/versions endpoint.
  - PIVOT: decided to start the frontend now rather than finishing the last 2
    backend endpoints first (create-from-scratch, profile import). Reasoning:
    7 of 9 planned endpoints are stable and enough to build a real working app
    (upload, analyze, enhance, tailor, suggest, list versions) - starting the
    frontend against real working endpoints now surfaces integration issues
    (CORS, loading states, error shapes) earlier rather than saving all of it
    for after every endpoint exists. The 2 remaining endpoints are additive and
    can slot in later without disrupting frontend work.
  - Frontend framework switched to ANGULAR (not React) - full API reference
    documented as a comment block (endpoints, request/response shapes,
    frontend-specific notes) to build Angular services against - see
    "Full API Reference" note below, ask for the latest version if needed.
  - create-from-scratch and profile-import endpoints are PLANNED but not
    implemented - stubbed as comments only for now, deferred until after
    initial frontend build.
- Week 6-8: Angular frontend (started early, in Week 6) — upload flow, analysis
  display, tailored-versions UI, suggestions display, basic JWT auth. Create-new
  form builder and profile-import UI added once their backend endpoints exist.
- Week 9: export to PDF/DOCX, error handling, rate limiting, deploy (Railway/Render +
  Vercel + Atlas)
- Week 10: buffer / job-description matching feature (reuses similarity search — paste
  JD, score resume fit against it)

Note: original estimate was ~4-6 weeks from Week 4; expanded scope (multi-role,
auto-suggest, from-scratch creation, profile import) pushes realistic completion
out by roughly 2 weeks versus the pre-expansion plan.

## Schema sketch (Mongo — Atlas)
```
resumes collection:
{
  _id,
  filename,
  raw_text,
  chunks: [{ index, text, embedding }],  // embedding: 384-dim float array
  created_at
}
```
Vector index "vector_index" on chunks.embedding (384 dims, cosine similarity,
bring-your-own-embeddings mode).

## Decisions log
- Mongo over SQL: removes friction, dev already knows it, Atlas vector search built in
- Migrated local Mongo → Atlas specifically because $vectorSearch requires Atlas
  infrastructure (mongot), not available in local/Community MongoDB at all
- React over plain HTML/JS: dev will extend this into other projects later
- Keep /analyze (find errors) and /generate-summary (write pitch) as separate endpoints —
  different responsibilities
- Enhancement must rephrase/strengthen only, never invent metrics or experience not in
  source text
- load_dotenv() lives inside db.py itself (not just app.py) so env loading doesn't
  depend on import order in any file that imports db.py
- /analyze-resume uses hybrid checks (rules + LLM), not rule-only or LLM-only:
  keeps objective/deterministic checks free and instant, reserves the LLM call for
  genuinely subjective judgment (clarity, impact), and keeps that prompt narrow/cheap
  since it's told not to duplicate what rules already cover
- /analyze-resume returns category scores (ats_fit, formatting, clarity, impact) that
  roll up into one overall_score, not a single opaque score — category breakdown is
  what makes the result actionable for the user
- /analyze-resume operates on raw full resume text via find_one, not on
  $vectorSearch-retrieved chunks: chunking is the right tool for targeted Q&A
  (/ask-resume) but wrong for comprehensive scanning, since there's no natural query
  vector for "find every weakness" and chunk boundaries can split a bullet mid-sentence
- Schemas moved out of app.py into a schemas/ package split by feature domain, not one
  giant schemas.py — same reasoning as NestJS-style module organization the dev already
  uses; keeps app.py focused on routing/wiring as the app grows
- Issue gained source_text so /enhance-resume has a concrete line to rewrite, instead of
  only a human-readable description — closes the gap between "here's what's wrong" and
  "here's the exact text to fix"
- /enhance-resume takes resume_id + a caller-selected list of issues, not just resume_id
  (which would silently re-run analysis and fix everything) and not a single raw text
  blob (which loses the connection to analysis) — keeps the user in control of which
  fixes actually get applied
- /enhance-resume batches all selected issues into ONE Groq call rather than one call
  per issue — cheaper and keeps rewrite tone/style consistent across the resume
- /enhance-resume returns before/after per issue, not a full rewritten resume — lets the
  user accept/reject each change individually rather than trusting a silent full rewrite
- Profile import from LinkedIn/Naukri will NOT be built as live scraping: both platforms'
  ToS explicitly prohibit it, LinkedIn has pursued legal action against scrapers before,
  and scraping is technically fragile (breaks constantly against anti-bot changes).
  Instead: user pastes their own exported/copied profile text (e.g. LinkedIn's official
  "Download your data" export), parsed the same way /upload-resume already parses
  PDF/DOCX text. Same end-user value, none of the ToS/legal/fragility risk.

## Known bugs already caught and fixed (see BUGS FIXED THIS SESSION above for latest)
- Atlas connection failures that look like driver/TLS/Python-version bugs (e.g.
  ServerSelectionTimeoutError with SSL alerts on all shard nodes at once) are very
  often actually the Atlas Network Access IP allow-list being stale after a home/dev
  IP change — check that FIRST before chasing pymongo/motor/Python version theories.

## How to use this file
Paste this file's current contents at the start of any new session, or upload it directly
to a Claude.ai Project's knowledge base along with the current code files (app.py,
db.py, retrieval.py, search_engine.py, vectorizer.py, spilt_text_into_chunks.py,
rule_checks.py, llm_checks.py, enhancement.py, and the schemas/ package: __init__.py,
summary.py, search.py, analysis.py, enhancement.py).
Update and re-upload at the end of each session to keep it current.