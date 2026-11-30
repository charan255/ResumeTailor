import os
import logging
from contextlib import asynccontextmanager
from typing import List, Optional

from fastapi import FastAPI, Request, HTTPException, Depends, status
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from app.db import (
    init_db,
    UserProfileRepo,
    ProjectRepo,
    SkillRepo,
    TailoredRunRepo
)
from app.schemas import (
    GenerateResumeRequest,
    GenerateResumeResponse,
    TailoredRunDetail,
    UserProfileBase,
    UserProfileResponse,
    ProjectBase,
    ProjectCreate,
    ProjectUpdate,
    ProjectResponse,
    SkillBase,
    SkillCreate,
    SkillUpdate,
    SkillResponse,
    ExtractedRequirements,
    IncludedProject,
    AddedSkill
)
from app.llm_service import extract_requirements_llm, analyze_and_tailor_profile
from app.docx_generator import generate_resume_docx
from app.pdf_converter import convert_docx_to_pdf

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("resumetailor")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: ensure tables and seed data exist
    logger.info("Initializing database and seed records...")
    init_db()
    os.makedirs("outputs/resumes", exist_ok=True)
    yield
    logger.info("Shutting down ResumeTailor service...")


app = FastAPI(
    title="ResumeTailor",
    description="Local-first ATS Resume Tailoring Engine & Companion Analyzer",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware for clean external integration (e.g. JobScout or custom frontends)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static and Templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


# -------------------------------------------------------------
# Web UI Endpoint
# -------------------------------------------------------------

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    profile = UserProfileRepo.get()
    projects = ProjectRepo.list_all(include_generated=True)
    skills = SkillRepo.list_all()
    runs = TailoredRunRepo.list_all()
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "profile": profile,
            "projects": projects,
            "skills": skills,
            "runs": runs
        }
    )


# -------------------------------------------------------------
# Core Resume Generation Pipeline Endpoint
# -------------------------------------------------------------

@app.post("/api/generate", response_model=GenerateResumeResponse)
async def generate_resume(req: GenerateResumeRequest):
    """
    Core pipeline endpoint:
    1. Extracts structured technical requirements from role & JD
    2. Ranks existing profile projects/skills and identifies missing skills
    3. Synthesizes 1-2 realistic, role-aligned projects if needed (flagged is_generated=True)
    4. Generates modern ATS-friendly .docx resume
    5. Optionally converts to .pdf (using docx2pdf or LibreOffice, failing gracefully)
    6. Persists run and returns full companion breakdown
    """
    logger.info(f"Initiating resume tailoring for target role: '{req.target_role}'")
    
    # 1. Fetch user profile
    profile = UserProfileRepo.get()
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User profile not initialized in database."
        )

    # 2. Extract Requirements
    requirements: ExtractedRequirements = await extract_requirements_llm(
        target_role=req.target_role,
        job_description=req.job_description or ""
    )

    # 3. Gap Analysis, Project Ranking & Project Generation
    included_projects, added_skills, generated_db_projects = analyze_and_tailor_profile(
        requirements=requirements,
        target_role=req.target_role
    )

    # 4. Generate ATS .docx document
    docx_path = generate_resume_docx(
        profile=profile,
        target_role=req.target_role,
        requirements=requirements,
        included_projects=included_projects,
        added_skills=added_skills,
        output_dir="outputs/resumes"
    )

    # 5. Optional PDF conversion
    pdf_path = None
    pdf_warning = None
    if req.export_pdf:
        pdf_path, pdf_warning = convert_docx_to_pdf(docx_path)

    # 6. Record run in database
    selected_project_ids = [p.id for p in included_projects if p.id is not None]
    run_record = TailoredRunRepo.create({
        "target_role": req.target_role,
        "job_description": req.job_description,
        "extracted_requirements": requirements.model_dump(),
        "selected_project_ids": selected_project_ids,
        "added_skills": [s.model_dump() for s in added_skills],
        "generated_projects": [p.model_dump() for p in included_projects if p.is_generated],
        "docx_path": docx_path,
        "pdf_path": pdf_path
    })

    run_id = run_record["id"]
    docx_download_url = f"/api/download/{run_id}/docx"
    pdf_download_url = f"/api/download/{run_id}/pdf" if pdf_path else None

    # Also automatically save added_skills into skills table if not present (flagged added_for_role)
    existing_skills_lower = {s["name"].lower() for s in SkillRepo.list_all()}
    for askill in added_skills:
        if askill.name.lower() not in existing_skills_lower:
            SkillRepo.create({
                "name": askill.name,
                "category": askill.category,
                "proficiency_level": "added_for_role"
            })
            existing_skills_lower.add(askill.name.lower())

    return GenerateResumeResponse(
        run_id=run_id,
        target_role=req.target_role,
        docx_path=docx_path,
        pdf_path=pdf_path,
        pdf_warning=pdf_warning,
        docx_download_url=docx_download_url,
        pdf_download_url=pdf_download_url,
        included_projects=included_projects,
        added_skills=added_skills,
        extracted_requirements=requirements,
        created_at=run_record["created_at"]
    )


# -------------------------------------------------------------
# Download Endpoints
# -------------------------------------------------------------

@app.get("/api/download/{run_id}/docx")
async def download_docx(run_id: int):
    run = TailoredRunRepo.get_by_id(run_id)
    if not run or not os.path.exists(run["docx_path"]):
        raise HTTPException(status_code=404, detail="DOCX file not found for this run.")
    filename = os.path.basename(run["docx_path"])
    return FileResponse(
        path=run["docx_path"],
        filename=filename,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )


@app.get("/api/download/{run_id}/pdf")
async def download_pdf(run_id: int):
    run = TailoredRunRepo.get_by_id(run_id)
    if not run or not run.get("pdf_path") or not os.path.exists(run["pdf_path"]):
        raise HTTPException(
            status_code=404,
            detail="PDF was not generated for this run or converter was unavailable. Use DOCX download."
        )
    filename = os.path.basename(run["pdf_path"])
    return FileResponse(
        path=run["pdf_path"],
        filename=filename,
        media_type="application/pdf"
    )


# -------------------------------------------------------------
# Tailored Runs History
# -------------------------------------------------------------

@app.get("/api/runs", response_model=List[TailoredRunDetail])
async def list_runs():
    runs = TailoredRunRepo.list_all()
    results = []
    for r in runs:
        results.append(
            TailoredRunDetail(
                id=r["id"],
                target_role=r["target_role"],
                job_description=r.get("job_description", ""),
                extracted_requirements=ExtractedRequirements(**r.get("extracted_requirements", {})),
                selected_project_ids=r.get("selected_project_ids", []),
                added_skills=[AddedSkill(**s) for s in r.get("added_skills", [])],
                generated_projects=[IncludedProject(**p) for p in r.get("generated_projects", [])],
                docx_path=r["docx_path"],
                pdf_path=r.get("pdf_path"),
                created_at=r["created_at"]
            )
        )
    return results


@app.get("/api/runs/{run_id}", response_model=TailoredRunDetail)
async def get_run(run_id: int):
    r = TailoredRunRepo.get_by_id(run_id)
    if not r:
        raise HTTPException(status_code=404, detail="Run not found.")
    return TailoredRunDetail(
        id=r["id"],
        target_role=r["target_role"],
        job_description=r.get("job_description", ""),
        extracted_requirements=ExtractedRequirements(**r.get("extracted_requirements", {})),
        selected_project_ids=r.get("selected_project_ids", []),
        added_skills=[AddedSkill(**s) for s in r.get("added_skills", [])],
        generated_projects=[IncludedProject(**p) for p in r.get("generated_projects", [])],
        docx_path=r["docx_path"],
        pdf_path=r.get("pdf_path"),
        created_at=r["created_at"]
    )


# -------------------------------------------------------------
# Profile CRUD
# -------------------------------------------------------------

@app.get("/api/profile", response_model=UserProfileResponse)
async def get_profile():
    profile = UserProfileRepo.get()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found.")
    return profile


@app.post("/api/profile", response_model=UserProfileResponse)
@app.put("/api/profile", response_model=UserProfileResponse)
async def update_profile(data: UserProfileBase):
    updated = UserProfileRepo.update(data.model_dump())
    return updated


# -------------------------------------------------------------
# Projects CRUD
# -------------------------------------------------------------

@app.get("/api/projects", response_model=List[ProjectResponse])
async def list_projects(include_generated: bool = True):
    return ProjectRepo.list_all(include_generated=include_generated)


@app.post("/api/projects", response_model=ProjectResponse)
async def create_project(data: ProjectCreate):
    created = ProjectRepo.create(data.model_dump())
    return created


@app.get("/api/projects/{project_id}", response_model=ProjectResponse)
async def get_project(project_id: int):
    proj = ProjectRepo.get_by_id(project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found.")
    return proj


@app.put("/api/projects/{project_id}", response_model=ProjectResponse)
async def update_project(project_id: int, data: ProjectUpdate):
    updated = ProjectRepo.update(project_id, data.model_dump(exclude_unset=True))
    if not updated:
        raise HTTPException(status_code=404, detail="Project not found.")
    return updated


@app.delete("/api/projects/{project_id}")
async def delete_project(project_id: int):
    success = ProjectRepo.delete(project_id)
    if not success:
        raise HTTPException(status_code=404, detail="Project not found.")
    return {"message": "Project deleted successfully", "id": project_id}


# -------------------------------------------------------------
# Skills CRUD
# -------------------------------------------------------------

@app.get("/api/skills", response_model=List[SkillResponse])
async def list_skills():
    return SkillRepo.list_all()


@app.post("/api/skills", response_model=SkillResponse)
async def create_skill(data: SkillCreate):
    created = SkillRepo.create(data.model_dump())
    return created


@app.put("/api/skills/{skill_id}", response_model=SkillResponse)
async def update_skill(skill_id: int, data: SkillUpdate):
    updated = SkillRepo.update(skill_id, data.model_dump(exclude_unset=True))
    if not updated:
        raise HTTPException(status_code=404, detail="Skill not found.")
    return updated


@app.delete("/api/skills/{skill_id}")
async def delete_skill(skill_id: int):
    success = SkillRepo.delete(skill_id)
    if not success:
        raise HTTPException(status_code=404, detail="Skill not found.")
    return {"message": "Skill deleted successfully", "id": skill_id}
