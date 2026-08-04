from fastapi import FastAPI, Depends, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import json
from groq import AsyncGroq
import uuid
import asyncio
from datetime import datetime, timezone

import pypdf
import docx
import io

# Custom Utility and Layer Imports
from utils.spilt_text_into_chunks import split_text_into_chunks
from utils.resume_storage import save_resume_version, list_versions

from utils.retrieval import retrieve_top_chunks
from utils.vectorizer import generate_embeddings_for_chunks
from db import resumes_collection  # <-- Handles environment variables safely now!

from utils.rule_checks import run_rule_checks
from utils.llm_checks import run_llm_checks
from utils.enhancement import run_enhancement

from utils.targeted_generation import generate_multi_role_resumes
from utils.suggestions import suggest_additions

import uuid
from datetime import datetime, timezone
from utils.auth import hash_password, verify_password, create_access_token, get_current_user
from db import resumes_collection, users_collection

from utils.scratch_generation import generate_resume_from_scratch
from utils.resume_formatter import format_structured_resume

from utils.resume_extraction import extract_structured_resume
from utils.resume_formatter import format_structured_resume

from utils.resume_field_locator import locate_field_path

from utils.resume_field_locator import apply_field_update
from utils.resume_storage import persist_structured_update


# --- Pydantic Schemas ---
from schemas import (
    ExperienceRequest,
    ExperienceResponse,
    PremiumSummaryResponse,
    SearchRequest,
    SearchResponse,
    AskResumeRequest,
    AskResumeResponse,
    AnalyzeResumeRequest,
    AnalyzeResumeResponse,
    EnhanceIssueInput,
    EnhanceResumeRequest,
    EnhancedItem,
    EnhanceResumeResponse,
    ProcessingResponse,
    ChunkModel,
    GenerateTargetedResumeRequest,
    EmphasisChange,
    GenerateTargetedResumeResponse,
    SuggestAdditionsRequest,
    SkillSuggestion,
    ProjectSuggestion,
    SuggestAdditionsResponse,
    ResumeVersionSummary,
    ListVersionsResponse,
    SignupRequest,
    LoginRequest,
    UserResponse,
    AuthResponse,
    CreateResumeFromScratchRequest,
    CreateResumeFromScratchResponse,
    ResumeDetailResponse,
    StructuredResume,
    ProjectItem,
    FieldUpdate,
    ApplyResumeUpdatesRequest,
    ApplyResumeUpdatesResponse,
    AcceptSkillSuggestionRequest,
    AcceptProjectSuggestionRequest,
    AcceptSuggestionResponse,
    SkillGroup,
    AwardItem,
    LanguageItem
)

import base64

MAX_PHOTO_BYTES = 2 * 1024 * 1024  # 2MB cap - keeps Mongo docs small
ALLOWED_PHOTO_TYPES = {"image/jpeg", "image/png", "image/webp"}

app = FastAPI()
ai_client = AsyncGroq()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:4200"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Security Dependency ---


async def verify_api_token():
    print("[SECURITY DEPENDENCY]: Checking incoming API credentials...")
    await asyncio.sleep(0.1)
    return "token_valid_xyz123"

# --- API Endpoints ---


async def get_owned_resume(resume_id: str, current_user: dict) -> dict:
    """
    Fetches a resume document, but only if it belongs to the requesting user.
    Raises 404 (not 403) deliberately - the response shouldn't let a caller
    distinguish "this resume_id doesn't exist" from "it exists but isn't
    yours", which would otherwise leak which IDs are valid to guess against.
    """
    resume_doc = await resumes_collection.find_one({
        "_id": resume_id,
        "user_id": current_user["_id"],
    })
    if not resume_doc:
        raise HTTPException(status_code=404, detail="Resume not found.")
    return resume_doc


@app.post("/generate-summary", response_model=PremiumSummaryResponse)
async def generate_ai_summary(payload: ExperienceRequest, authorized: bool = Depends(verify_api_token)):
    summary_id = str(uuid.uuid4())

    user_content = (
        f"Candidate Name: {payload.name}\n"
        f"Target Role: {payload.target_role}\n"
        f"Raw Experience: {payload.raw_experience}"
    )

    response = await ai_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        temperature=0.2,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": "You are an elite Tech Recruiter. Analyze the experience and return a JSON object containing two keys: 'executive_pitch' and 'key_metrics'. Do not return markdown prose, return ONLY raw JSON."},
            {"role": "user", "content": user_content}
        ]
    )

    ai_data = json.loads(response.choices[0].message.content)

    return PremiumSummaryResponse(
        summary_id=summary_id,
        executive_pitch=ai_data.get("executive_pitch", "No pitch generated."),
        key_metrics=ai_data.get("key_metrics", [])
    )


@app.post("/search", response_model=SearchResponse)
async def search_resume_chunks(payload: SearchRequest, current_user: dict = Depends(get_current_user), ):

    await get_owned_resume(payload.resume_id, current_user)
    top_chunks = await retrieve_top_chunks(
        resume_id=payload.resume_id,
        query=payload.query,
        top_k=payload.top_k
    )

    return {
        "resume_id": payload.resume_id,
        "query": payload.query,
        "top_chunks": top_chunks
    }


@app.post("/ask-resume", response_model=AskResumeResponse)
async def ask_resume(payload: AskResumeRequest, current_user: dict = Depends(get_current_user)):

    await get_owned_resume(payload.resume_id, current_user)
    top_chunks = await retrieve_top_chunks(
        resume_id=payload.resume_id,
        query=payload.question,
        top_k=payload.top_k
    )

    if not top_chunks:
        raise HTTPException(
            status_code=404, detail="Resume not found or no matching chunks.")

    context_text = "\n\n".join(chunk["text"] for chunk in top_chunks)

    response = await ai_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        temperature=0.2,
        response_format={"type": "json_object"},
        messages=[
            {
                "role": "system",
                "content": (
                    "You are an expert recruiter. Answer the user's question based on the provided resume context. "
                    "You must return your response as a valid JSON object containing a single key: 'answer'. "
                    "The value of 'answer' must be a single string containing your full, detailed response."
                )
            },
            {"role": "user", "content": f"Context:\n{context_text}\n\nQuestion: {payload.question}"}
        ]
    )

    # 1. Parse the raw JSON string into a Python dict
    ai_payload = json.loads(response.choices[0].message.content)

    # 2. Defensive check: Did the LLM give us an 'answer' key or create random custom keys?
    if "answer" in ai_payload:
        raw_answer = ai_payload["answer"]
    else:
        # Fallback: if it bypassed 'answer' entirely, use the whole payload
        raw_answer = ai_payload

    # 3. If the answer is still a dict or list (nested structure), convert it into a readable string
    if isinstance(raw_answer, (dict, list)):
        ai_answer = json.dumps(raw_answer, indent=2)
    else:
        ai_answer = str(raw_answer)

    return {
        "resume_id": payload.resume_id,
        "question": payload.question,
        "answer": ai_answer,
        "chunks_used": [chunk["text"] for chunk in top_chunks]
    }


@app.get("/my-resumes")
async def list_my_resumes(current_user: dict = Depends(get_current_user)):
    cursor = resumes_collection.find(
        {"user_id": current_user["_id"]},
        {"chunks": 0},  # exclude heavy embedding data from the list view
    )
    resumes = await cursor.to_list(length=100)
    return [
        {
            "resume_id": r["_id"],
            "filename": r["filename"],
            "created_at": r["created_at"],
        }
        for r in resumes
    ]


@app.post("/analyze-resume", response_model=AnalyzeResumeResponse)
async def analyze_resume(payload: AnalyzeResumeRequest, current_user: dict = Depends(get_current_user)):
    resume_doc = await get_owned_resume(payload.resume_id, current_user)

    raw_text = resume_doc["raw_text"]
    rule_results = run_rule_checks(raw_text)
    llm_results = await run_llm_checks(ai_client, raw_text)

    all_issues = rule_results["issues"] + llm_results["issues"]

    # NEW: attach field_path so enhance/apply knows where each issue lives
    structured_obj = (
        StructuredResume(**resume_doc["structured_data"])
        if resume_doc.get("structured_data") else None
    )
    if structured_obj:
        for issue in all_issues:
            if issue.get("original_text"):
                issue["field_path"] = locate_field_path(
                    structured_obj, issue["original_text"])

    category_scores = {
        "ats_fit": rule_results["scores"]["ats_fit"],
        "formatting": rule_results["scores"]["formatting"],
        "clarity": llm_results["clarity_score"],
        "impact": llm_results["impact_score"],
    }
    overall_score = round(sum(category_scores.values()) / len(category_scores))

    return {
        "resume_id": payload.resume_id,
        "overall_score": overall_score,
        "category_scores": [{"category": k, "score": v} for k, v in category_scores.items()],
        "issues": all_issues,
        "word_count": rule_results["word_count"],
    }


@app.post("/enhance-resume", response_model=EnhanceResumeResponse)
async def enhance_resume(payload: EnhanceResumeRequest, current_user: dict = Depends(get_current_user),):
    # resume_doc = await resumes_collection.find_one({"_id": payload.resume_id})
    resume_doc = await get_owned_resume(payload.resume_id, current_user)
    if not resume_doc:
        raise HTTPException(status_code=404, detail="Resume not found.")

    if not payload.issues:
        raise HTTPException(
            status_code=400, detail="No issues provided to enhance.")

    enhanced_texts = await run_enhancement(ai_client, payload.issues)

    enhanced_items = [
        {
            "original_text": issue.original_text,
            "enhanced_text": enhanced_text,
            "description": issue.description,
            "field_path": issue.field_path,
        }
        for issue, enhanced_text in zip(payload.issues, enhanced_texts)
    ]

    return {
        "resume_id": payload.resume_id,
        "enhanced_items": enhanced_items,
    }


@app.post("/generate-targeted-resume", response_model=GenerateTargetedResumeResponse)
async def generate_targeted_resume_endpoint(
    payload: GenerateTargetedResumeRequest,
    current_user: dict = Depends(get_current_user),
):
    resume_doc = await get_owned_resume(payload.resume_id, current_user)

    if not payload.target_roles:
        raise HTTPException(
            status_code=400, detail="At least one target_role is required.")

    generated = await generate_multi_role_resumes(ai_client, resume_doc, payload.target_roles)

    results = []
    for item in generated:
        saved = await save_resume_version(
            raw_text=item["tailored_resume"],
            filename=f"{resume_doc['filename']} — {item['target_role']}",
            source_type="tailored",
            parent_resume_id=payload.resume_id,
            version_label=item["target_role"],
            user_id=current_user["_id"],
            # <-- new, None for legacy path
            structured_data=item["structured_data"],
        )
        results.append({
            "resume_id": saved["resume_id"],
            "target_role": item["target_role"],
            "tailored_resume": item["tailored_resume"],
            "structured_data": item["structured_data"],
            "emphasis_summary": item["emphasis_summary"],
        })

    return {"resume_id": payload.resume_id, "results": results}


@app.post("/suggest-additions", response_model=SuggestAdditionsResponse)
async def suggest_resume_additions(payload: SuggestAdditionsRequest, current_user: dict = Depends(get_current_user), ):
    resume_doc = await get_owned_resume(payload.resume_id, current_user)
    if not resume_doc:
        raise HTTPException(status_code=404, detail="Resume not found.")

    result = await suggest_additions(ai_client, resume_doc["raw_text"])

    return {
        "resume_id": payload.resume_id,
        "suggested_skills": result["suggested_skills"],
        "suggested_projects": result["suggested_projects"],
    }


@app.get("/resumes/{resume_id}/versions", response_model=ListVersionsResponse)
async def get_resume_versions(resume_id: str, current_user: dict = Depends(get_current_user)):
    await get_owned_resume(resume_id, current_user)
    versions = await list_versions(resume_id)
    return {
        "resume_id": resume_id,
        "versions": [
            {
                "resume_id": v["_id"],
                "filename": v["filename"],
                "source_type": v.get("source_type", "uploaded"),
                "version_label": v.get("version_label"),
                "parent_resume_id": v.get("parent_resume_id"),
                "created_at": v["created_at"],
            }
            for v in versions
        ],
    }


@app.post("/signup", response_model=AuthResponse)
async def signup(payload: SignupRequest):
    existing = await users_collection.find_one({"email": payload.email})
    if existing:
        raise HTTPException(
            status_code=400, detail="Email already registered.")

    user_id = str(uuid.uuid4())
    user_doc = {
        "_id": user_id,
        "email": payload.email,
        "name": payload.name,
        "hashed_password": hash_password(payload.password),
        "created_at": datetime.now(timezone.utc),
    }
    await users_collection.insert_one(user_doc)

    token = create_access_token(user_id)
    return AuthResponse(
        access_token=token,
        user=UserResponse(
            user_id=user_id, email=payload.email, name=payload.name),
    )


@app.post("/login", response_model=AuthResponse)
async def login(payload: LoginRequest):
    user = await users_collection.find_one({"email": payload.email})
    if not user or not verify_password(payload.password, user["hashed_password"]):
        raise HTTPException(
            status_code=401, detail="Invalid email or password.")

    token = create_access_token(user["_id"])
    return AuthResponse(
        access_token=token,
        user=UserResponse(user_id=user["_id"],
                          email=user["email"], name=user["name"]),
    )


@app.get("/me", response_model=UserResponse)
async def get_me(current_user: dict = Depends(get_current_user)):
    return UserResponse(
        user_id=current_user["_id"],
        email=current_user["email"],
        name=current_user["name"],
    )


@app.post("/create-resume-from-scratch", response_model=CreateResumeFromScratchResponse)
async def create_resume_from_scratch(
    payload: CreateResumeFromScratchRequest,
    current_user: dict = Depends(get_current_user),
):
    structured = await generate_resume_from_scratch(ai_client, payload)
    raw_text = format_structured_resume(structured)

    if not raw_text.strip():
        raise HTTPException(
            status_code=502, detail="Resume generation failed.")

    filename = f"{payload.contact.name} — Resume"
    saved = await save_resume_version(
        raw_text=raw_text,
        filename=filename,
        source_type="scratch",
        user_id=current_user["_id"],
        structured_data=structured,   # <-- new
    )

    return CreateResumeFromScratchResponse(
        resume_id=saved["resume_id"],
        filename=filename,
        raw_text=raw_text,
        structured_data=structured,
        total_chunks=saved["total_chunks"],
    )


@app.post("/upload-resume", response_model=ProcessingResponse)
async def upload_resume(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
):
    filename = file.filename
    file_byte = await file.read()
    extracted_text = ""

    if filename.endswith(".pdf"):
        pdf_reader = pypdf.PdfReader(io.BytesIO(file_byte))
        for page in pdf_reader.pages:
            extracted_text += page.extract_text() + "\n"
    elif filename.endswith(".docx"):
        doc = docx.Document(io.BytesIO(file_byte))
        for para in doc.paragraphs:
            text = para.text.strip()
            if text:
                extracted_text += text + "\n"
    else:
        raise HTTPException(
            status_code=400, detail="Unsupported file type. Please upload a PDF or DOCX file.")

    # Strip null bytes and other control characters that pypdf sometimes
    # injects when a PDF uses custom glyphs/ligatures (e.g. "+" rendered via
    # a symbol font comes back as "\x00"). Left in, these corrupt the text
    # the LLM sees and measurably increase extraction failures.
    extracted_text = extracted_text.replace("\x00", "")
    extracted_text = "".join(
        ch for ch in extracted_text if ch == "\n" or ch == "\t" or ord(ch) >= 32
    )
    print(
        f"[DEBUG] Contains null byte after cleaning: {chr(0) in extracted_text}")

    if not extracted_text.strip():
        raise HTTPException(
            status_code=422, detail="Could not extract any text from this file.")

    # NEW: extract structure from the messy parsed text, then regenerate
    # raw_text canonically from that structure instead of storing the raw
    # PDF/DOCX extraction verbatim (which is often poorly spaced/wrapped).
    try:
        structured = await extract_structured_resume(ai_client, extracted_text)
        clean_raw_text = format_structured_resume(structured)
    except Exception as e:
        # Extraction failed (bad LLM JSON, empty resume, etc.) - fall back to
        # the raw parsed text so upload doesn't hard-fail; structured_data
        # just stays None for this resume, same as before this phase existed.
        print(f"[WARN] Structured extraction failed for {filename}: {e}")
        structured = None
        clean_raw_text = extracted_text

    saved = await save_resume_version(
        raw_text=clean_raw_text,
        filename=filename,
        source_type="uploaded",
        user_id=current_user["_id"],
        structured_data=structured,
    )

    return {
        "resume_id": saved["resume_id"],
        "filename": filename,
        "total_chunks": saved["total_chunks"],
        "chunks": [chunk.model_dump() for chunk in saved["chunks"]],
    }


@app.get("/resumes/{resume_id}", response_model=ResumeDetailResponse)
async def get_resume(
    resume_id: str,
    current_user: dict = Depends(get_current_user),
):
    resume_doc = await get_owned_resume(resume_id, current_user)

    return ResumeDetailResponse(
        resume_id=resume_doc["_id"],
        filename=resume_doc["filename"],
        raw_text=resume_doc["raw_text"],
        structured_data=resume_doc.get("structured_data"),
        source_type=resume_doc.get("source_type", "uploaded"),
        version_label=resume_doc.get("version_label"),
        parent_resume_id=resume_doc.get("parent_resume_id"),
        created_at=resume_doc["created_at"],
    )


@app.post("/apply-resume-updates", response_model=ApplyResumeUpdatesResponse)
async def apply_resume_updates(
    payload: ApplyResumeUpdatesRequest,
    current_user: dict = Depends(get_current_user),
):
    resume_doc = await get_owned_resume(payload.resume_id, current_user)
    if not resume_doc.get("structured_data"):
        raise HTTPException(
            status_code=400, detail="This resume has no structured data to update.")

    structured = StructuredResume(**resume_doc["structured_data"])

    for update in payload.updates:
        try:
            structured = apply_field_update(
                structured, update.field_path, update.new_text)
        except (ValueError, IndexError):
            raise HTTPException(
                status_code=400, detail=f"Invalid field_path: {update.field_path}")

    new_raw_text = await persist_structured_update(payload.resume_id, structured)

    return ApplyResumeUpdatesResponse(
        resume_id=payload.resume_id,
        structured_data=structured,
        raw_text=new_raw_text,
    )


@app.post("/accept-skill-suggestion", response_model=AcceptSuggestionResponse)
async def accept_skill_suggestion(
    payload: AcceptSkillSuggestionRequest,
    current_user: dict = Depends(get_current_user),
):
    resume_doc = await get_owned_resume(payload.resume_id, current_user)
    if not resume_doc.get("structured_data"):
        raise HTTPException(
            status_code=400, detail="This resume has no structured data to update.")

    structured = StructuredResume(**resume_doc["structured_data"])

    # Add to the first skill_group if one exists, else create a default one
    if structured.skill_groups:
        if payload.skill not in structured.skill_groups[0].items:
            structured.skill_groups[0].items.append(payload.skill)
    else:
        structured.skill_groups.append(SkillGroup(
            category="Skills", items=[payload.skill]))

    new_raw_text = await persist_structured_update(payload.resume_id, structured)

    return AcceptSuggestionResponse(
        resume_id=payload.resume_id,
        structured_data=structured,
        raw_text=new_raw_text,
    )


@app.post("/accept-project-suggestion", response_model=AcceptSuggestionResponse)
async def accept_project_suggestion(
    payload: AcceptProjectSuggestionRequest,
    current_user: dict = Depends(get_current_user),
):
    resume_doc = await get_owned_resume(payload.resume_id, current_user)
    if not resume_doc.get("structured_data"):
        raise HTTPException(
            status_code=400, detail="This resume has no structured data to update.")

    structured = StructuredResume(**resume_doc["structured_data"])
    structured.projects.append(ProjectItem(
        title=payload.title,
        description=payload.description,
        technologies=payload.technologies,
    ))

    new_raw_text = await persist_structured_update(payload.resume_id, structured)

    return AcceptSuggestionResponse(
        resume_id=payload.resume_id,
        structured_data=structured,
        raw_text=new_raw_text,
    )


@app.post("/resumes/{resume_id}/photo", response_model=AcceptSuggestionResponse)
async def upload_resume_photo(
    resume_id: str,
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
):
    resume_doc = await get_owned_resume(resume_id, current_user)
    if not resume_doc.get("structured_data"):
        raise HTTPException(
            status_code=400, detail="This resume has no structured data to attach a photo to.")

    if file.content_type not in ALLOWED_PHOTO_TYPES:
        raise HTTPException(
            status_code=400, detail="Photo must be a JPEG, PNG, or WEBP image.")

    photo_bytes = await file.read()
    if len(photo_bytes) > MAX_PHOTO_BYTES:
        raise HTTPException(
            status_code=400, detail="Photo must be under 2MB.")

    encoded = base64.b64encode(photo_bytes).decode("utf-8")
    data_uri = f"data:{file.content_type};base64,{encoded}"

    structured = StructuredResume(**resume_doc["structured_data"])
    structured.contact.photo_url = data_uri

    new_raw_text = await persist_structured_update(resume_id, structured)

    return AcceptSuggestionResponse(
        resume_id=resume_id,
        structured_data=structured,
        raw_text=new_raw_text,
    )


@app.delete("/resumes/{resume_id}/photo", response_model=AcceptSuggestionResponse)
async def remove_resume_photo(
    resume_id: str,
    current_user: dict = Depends(get_current_user),
):
    resume_doc = await get_owned_resume(resume_id, current_user)
    if not resume_doc.get("structured_data"):
        raise HTTPException(
            status_code=400, detail="This resume has no structured data.")

    structured = StructuredResume(**resume_doc["structured_data"])
    structured.contact.photo_url = None

    new_raw_text = await persist_structured_update(resume_id, structured)

    return AcceptSuggestionResponse(
        resume_id=resume_id,
        structured_data=structured,
        raw_text=new_raw_text,
    )

"""

============================================================
NOT YET BUILT (commented for later, no implementation):
============================================================



POST /import-profile  [PLANNED]
Pasted LinkedIn/Naukri export text → parsed into structured resume data →
saved via save_resume_version() with source_type: "imported".
NOT live scraping — user pastes their own exported/copied text.
"""
