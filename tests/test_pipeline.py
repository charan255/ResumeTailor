import os
import pytest
from fastapi.testclient import TestClient
from docx import Document

from app.db import (
    init_db,
    get_db_connection,
    UserProfileRepo,
    ProjectRepo,
    SkillRepo,
    TailoredRunRepo
)
from app.schemas import ExtractedRequirements
from app.llm_service import (
    extract_requirements_heuristic,
    analyze_and_tailor_profile,
    score_project_relevance
)
from app.docx_generator import generate_resume_docx
from app.pdf_converter import convert_docx_to_pdf
from app.main import app

client = TestClient(app)


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    """Ensure database is initialized and seeded before tests run."""
    init_db()


def test_database_seed_and_repositories():
    """Verify default profile, projects, and skills are seeded properly."""
    profile = UserProfileRepo.get()
    assert profile is not None
    assert profile["full_name"] == "Alex Chen"
    assert "Berkeley" in str(profile["education"])

    projects = ProjectRepo.list_all(include_generated=False)
    assert len(projects) >= 4
    for p in projects:
        assert isinstance(p["tech_stack"], list)
        assert isinstance(p["bullets"], list)
        assert p["is_generated"] is False

    skills = SkillRepo.list_all()
    assert len(skills) >= 15
    skill_names = [s["name"] for s in skills]
    assert "Python" in skill_names
    assert "FastAPI" in skill_names


def test_heuristic_requirement_extraction():
    """Test natural language extraction of skills and responsibilities."""
    req = extract_requirements_heuristic(
        target_role="Senior Backend Distributed Systems Engineer",
        job_description="Architect scalable services with Python, Redis, Kafka, and PostgreSQL. Experience with Docker and microservices required."
    )
    assert isinstance(req, ExtractedRequirements)
    assert len(req.core_skills) > 0
    assert any("python" in s.lower() for s in req.core_skills)
    assert any("redis" in s.lower() or "kafka" in s.lower() for s in req.core_skills + req.nice_to_have_skills)
    assert len(req.domain_keywords) > 0


def test_gap_analysis_and_project_generation():
    """Verify gap analysis identifies missing skills and synthesizes realistic role-aligned projects."""
    req = ExtractedRequirements(
        core_skills=["Python", "Apache Kafka", "Kubernetes", "FastAPI"],
        nice_to_have_skills=["Terraform", "gRPC"],
        key_responsibilities=["Scale event-driven streaming architectures."],
        domain_keywords=["distributed systems", "streaming", "concurrency"],
        must_have_projects_or_experience=["Experience with high-throughput event queues."]
    )

    included_projects, added_skills, generated_db = analyze_and_tailor_profile(
        requirements=req,
        target_role="Senior Event-Driven Systems Architect"
    )

    # 1. Projects checks
    assert len(included_projects) >= 3
    has_generated = any(p.is_generated for p in included_projects)
    assert has_generated is True

    for p in included_projects:
        assert len(p.bullets) >= 2
        assert len(p.tech_stack) >= 2
        if p.is_generated:
            assert "[Suggested/Generated Project]" in p.title or "Suggested" in p.title
            assert p.source == "Generated"
            assert len(p.fit_rationale) > 5

    # 2. Missing skills checks
    assert len(added_skills) > 0
    for s in added_skills:
        assert s.priority in ("Critical", "Recommended")
        assert len(s.reason) > 5
        assert len(s.prep_notes) > 5


def test_docx_resume_generation(tmp_path):
    """Test generating a valid .docx resume with python-docx and inspect document structure."""
    profile = UserProfileRepo.get()
    req = extract_requirements_heuristic("Senior Backend Engineer")
    included_projects, added_skills, _ = analyze_and_tailor_profile(req, "Senior Backend Engineer")

    out_dir = str(tmp_path)
    docx_file = generate_resume_docx(
        profile=profile,
        target_role="Senior Backend Engineer",
        requirements=req,
        included_projects=included_projects,
        added_skills=added_skills,
        output_dir=out_dir
    )

    assert os.path.exists(docx_file)
    assert os.path.getsize(docx_file) > 1000

    # Read back document and verify headings & content
    doc = Document(docx_file)
    text_content = "\n".join([p.text for p in doc.paragraphs])

    assert profile["full_name"] in text_content
    assert "SENIOR BACKEND ENGINEER" in text_content.upper()
    assert "PROFESSIONAL SUMMARY" in text_content.upper()
    assert "TECHNICAL SKILLS" in text_content.upper()
    assert "FEATURED TECHNICAL PROJECTS" in text_content.upper()
    assert "EDUCATION & CREDENTIALS" in text_content.upper()


def test_pdf_conversion_graceful_handling(tmp_path):
    """Verify PDF converter executes cleanly without crashing, returning either a path or informative warning."""
    profile = UserProfileRepo.get()
    req = extract_requirements_heuristic("Senior Platform Engineer")
    included_projects, added_skills, _ = analyze_and_tailor_profile(req, "Senior Platform Engineer")

    docx_file = generate_resume_docx(
        profile=profile,
        target_role="Senior Platform Engineer",
        requirements=req,
        included_projects=included_projects,
        added_skills=added_skills,
        output_dir=str(tmp_path)
    )

    pdf_path, warning = convert_docx_to_pdf(docx_file)
    if pdf_path:
        assert os.path.exists(pdf_path)
        assert warning is None
    else:
        assert warning is not None
        assert "Microsoft Word" in warning or "LibreOffice" in warning


# -------------------------------------------------------------
# FastAPI Endpoint Integration Tests
# -------------------------------------------------------------

def test_api_home_page():
    res = client.get("/")
    assert res.status_code == 200
    assert "ResumeTailor" in res.text
    assert "Tailor Resume" in res.text


def test_api_generate_and_downloads():
    payload = {
        "target_role": "Senior Cloud Distributed Engineer",
        "job_description": "We need someone to build high-scale microservices using Python, FastAPI, Docker, and Redis.",
        "export_pdf": True
    }
    res = client.post("/api/generate", json=payload)
    assert res.status_code == 200
    data = res.json()

    assert "run_id" in data
    assert data["target_role"] == payload["target_role"]
    assert os.path.exists(data["docx_path"])
    assert data["docx_download_url"].startswith("/api/download/")
    assert len(data["included_projects"]) >= 3
    assert len(data["extracted_requirements"]["core_skills"]) > 0

    run_id = data["run_id"]

    # Test DOCX download
    dl_res = client.get(f"/api/download/{run_id}/docx")
    assert dl_res.status_code == 200
    assert dl_res.headers["content-type"] == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    assert len(dl_res.content) > 1000

    # Test PDF download (if generated) or 404 with clear message
    pdf_res = client.get(f"/api/download/{run_id}/pdf")
    if data["pdf_path"]:
        assert pdf_res.status_code == 200
        assert pdf_res.headers["content-type"] == "application/pdf"
    else:
        assert pdf_res.status_code == 404


def test_api_runs_endpoints():
    res = client.get("/api/runs")
    assert res.status_code == 200
    runs = res.json()
    assert isinstance(runs, list)
    assert len(runs) >= 1

    first_id = runs[0]["id"]
    single_res = client.get(f"/api/runs/{first_id}")
    assert single_res.status_code == 200
    assert single_res.json()["id"] == first_id


def test_api_profile_crud():
    res = client.get("/api/profile")
    assert res.status_code == 200
    p = res.json()
    assert p["full_name"] == "Alex Chen"

    # Update profile
    p["base_summary"] = "Updated test summary for automated test verification."
    put_res = client.post("/api/profile", json=p)
    assert put_res.status_code == 200
    assert put_res.json()["base_summary"] == "Updated test summary for automated test verification."


def test_api_projects_crud():
    new_proj = {
        "title": "Automated Load Testing Grid",
        "domain": "Performance Engineering",
        "tech_stack": ["Python", "Locust", "Docker", "FastAPI"],
        "summary": "Distributed stress-testing harness simulating 50k concurrent simulated agents.",
        "bullets": [
            "Coordinated 10 worker nodes generating burst load across staging clusters.",
            "Visualized latency percentiles in real time via Prometheus and Grafana."
        ],
        "is_generated": False
    }
    create_res = client.post("/api/projects", json=new_proj)
    assert create_res.status_code == 200
    created = create_res.json()
    proj_id = created["id"]
    assert created["title"] == new_proj["title"]

    # Delete project
    del_res = client.delete(f"/api/projects/{proj_id}")
    assert del_res.status_code == 200
    assert del_res.json()["id"] == proj_id


def test_api_skills_crud():
    new_skill = {
        "name": "Apache Flink",
        "category": "Stream Processing",
        "proficiency_level": "learning"
    }
    create_res = client.post("/api/skills", json=new_skill)
    assert create_res.status_code == 200
    created = create_res.json()
    skill_id = created["id"]
    assert created["name"] == "Apache Flink"

    # Delete skill
    del_res = client.delete(f"/api/skills/{skill_id}")
    assert del_res.status_code == 200
    assert del_res.json()["id"] == skill_id
