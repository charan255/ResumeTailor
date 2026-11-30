from typing import List, Optional, Literal, Dict, Any
from pydantic import BaseModel, Field


# -------------------------------------------------------------
# User Profile Schemas
# -------------------------------------------------------------

class EducationItem(BaseModel):
    institution: str
    degree: str
    location: Optional[str] = ""
    dates: Optional[str] = ""
    details: Optional[str] = ""


class UserProfileBase(BaseModel):
    full_name: str
    email: str
    phone: str
    location: str
    linkedin_url: Optional[str] = ""
    github_url: Optional[str] = ""
    education: List[EducationItem] = Field(default_factory=list)
    base_summary: Optional[str] = ""


class UserProfileResponse(UserProfileBase):
    id: int


# -------------------------------------------------------------
# Project Schemas
# -------------------------------------------------------------

class ProjectBase(BaseModel):
    title: str
    domain: str
    tech_stack: List[str] = Field(default_factory=list)
    summary: str
    bullets: List[str] = Field(default_factory=list)
    is_generated: bool = False


class ProjectCreate(ProjectBase):
    pass


class ProjectUpdate(BaseModel):
    title: Optional[str] = None
    domain: Optional[str] = None
    tech_stack: Optional[List[str]] = None
    summary: Optional[str] = None
    bullets: Optional[List[str]] = None
    is_generated: Optional[bool] = None


class ProjectResponse(ProjectBase):
    id: int


# -------------------------------------------------------------
# Skill Schemas
# -------------------------------------------------------------

class SkillBase(BaseModel):
    name: str
    category: str
    proficiency_level: Literal["known", "learning", "added_for_role"] = "known"


class SkillCreate(SkillBase):
    pass


class SkillUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    proficiency_level: Optional[Literal["known", "learning", "added_for_role"]] = None


class SkillResponse(SkillBase):
    id: int


# -------------------------------------------------------------
# Requirement Extraction & Gap Analysis Schemas
# -------------------------------------------------------------

class ExtractedRequirements(BaseModel):
    core_skills: List[str] = Field(default_factory=list)
    nice_to_have_skills: List[str] = Field(default_factory=list)
    key_responsibilities: List[str] = Field(default_factory=list)
    domain_keywords: List[str] = Field(default_factory=list)
    must_have_projects_or_experience: List[str] = Field(default_factory=list)


class AddedSkill(BaseModel):
    name: str
    category: str
    priority: Literal["Critical", "Recommended"] = "Critical"
    reason: str
    prep_notes: str


class IncludedProject(BaseModel):
    id: Optional[int] = None
    title: str
    domain: str
    tech_stack: List[str] = Field(default_factory=list)
    summary: str
    bullets: List[str] = Field(default_factory=list)
    is_generated: bool = False
    source: Literal["Existing", "Generated"] = "Existing"
    fit_rationale: str = ""


# -------------------------------------------------------------
# Generation Request & Companion Breakdown Response
# -------------------------------------------------------------

class GenerateResumeRequest(BaseModel):
    target_role: str = Field(..., description="Target job title / role name (e.g. 'Senior Backend Engineer')")
    job_description: Optional[str] = Field(default="", description="Optional full job posting or requirements text")
    export_pdf: bool = Field(default=True, description="Attempt automated conversion from .docx to .pdf")


class GenerateResumeResponse(BaseModel):
    run_id: int
    target_role: str
    docx_path: str
    pdf_path: Optional[str] = None
    pdf_warning: Optional[str] = None
    docx_download_url: str
    pdf_download_url: Optional[str] = None
    included_projects: List[IncludedProject]
    added_skills: List[AddedSkill]
    extracted_requirements: ExtractedRequirements
    created_at: str


class TailoredRunDetail(BaseModel):
    id: int
    target_role: str
    job_description: Optional[str] = ""
    extracted_requirements: ExtractedRequirements
    selected_project_ids: List[int]
    added_skills: List[AddedSkill]
    generated_projects: List[IncludedProject]
    docx_path: str
    pdf_path: Optional[str] = None
    created_at: str
