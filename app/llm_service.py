import os
import re
import json
import logging
from typing import Dict, Any, List, Tuple, Optional
import httpx
from dotenv import load_dotenv

from app.schemas import (
    ExtractedRequirements,
    AddedSkill,
    IncludedProject
)
from app.db import ProjectRepo, SkillRepo

load_dotenv()
logger = logging.getLogger("resumetailor.llm")

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "heuristic").lower()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3:latest")


# -------------------------------------------------------------
# Domain Knowledge Base for Heuristic Fallback & Enrichment
# -------------------------------------------------------------

ROLE_TAXONOMY = {
    "backend": {
        "core_skills": ["Python", "FastAPI", "PostgreSQL", "Redis", "Docker", "REST APIs", "Microservices"],
        "nice_to_have": ["Kafka", "gRPC", "Kubernetes", "AWS", "CI/CD", "Distributed Systems"],
        "responsibilities": [
            "Architect and maintain scalable low-latency backend microservices and RESTful endpoints.",
            "Design database schemas and optimize query indexing for high-volume transactions.",
            "Implement distributed caching, message queues, and rate-limiting to protect downstream services."
        ],
        "domain_keywords": ["scalability", "concurrency", "database optimization", "microservices", "asyncio", "caching"],
        "fallback_project": {
            "title": "[Suggested/Generated Project] High-Throughput Event-Driven Order Processing Engine",
            "domain": "Distributed Systems & Event-Driven Architecture",
            "tech_stack": ["Python", "FastAPI", "Apache Kafka", "PostgreSQL", "Redis", "Docker"],
            "summary": "Asynchronous microservices platform processing bursty e-commerce order streams with idempotency and distributed tracing.",
            "bullets": [
                "Architected event-driven ingestion pipeline with Kafka and FastAPI, processing 30,000+ orders/min with sub-100ms latency.",
                "Implemented distributed 2-phase commit and transactional outbox pattern to eliminate distributed state inconsistency.",
                "Integrated OpenTelemetry and Redis caching layer, reducing duplicate payment validation queries by 64%."
            ],
            "fit_rationale": "Demonstrates high-volume transaction processing, distributed consistency, and modern event-driven architecture."
        }
    },
    "machine learning": {
        "core_skills": ["Python", "PyTorch", "HuggingFace", "FastAPI", "Docker", "PostgreSQL", "Vector Databases"],
        "nice_to_have": ["Kubeflow", "MLflow", "LangChain", "vLLM", "Triton", "AWS SageMaker"],
        "responsibilities": [
            "Fine-tune, evaluate, and deploy production ML/LLM models behind scalable REST endpoints.",
            "Build automated data ingestion, validation, and feature storage pipelines.",
            "Optimize inference latency and batch throughput using quantization and model serving engines."
        ],
        "domain_keywords": ["embeddings", "vector search", "model serving", "fine-tuning", "rag", "inference latency"],
        "fallback_project": {
            "title": "[Suggested/Generated Project] Distributed LLM RAG & Guardrails Inference Service",
            "domain": "Applied AI & LLM Systems",
            "tech_stack": ["Python", "FastAPI", "Qdrant", "HuggingFace", "vLLM", "Docker"],
            "summary": "Low-latency retrieval-augmented generation engine with real-time semantic guardrails and vector index caching.",
            "bullets": [
                "Built an asynchronous RAG inference pipeline serving 1,200 requests/sec with quantized LLM checkpoints on vLLM.",
                "Designed hybrid vector index with dense embeddings and sparse BM25 reranking, boosting context accuracy by 27%.",
                "Developed low-overhead toxicity and PII guardrail filtering middleware with less than 12ms p95 latency overhead."
            ],
            "fit_rationale": "Fills critical enterprise LLM/AI requirement with production vector search, model serving, and guardrails."
        }
    },
    "devops": {
        "core_skills": ["Kubernetes", "Docker", "Terraform", "CI/CD", "AWS", "Linux", "Prometheus"],
        "nice_to_have": ["ArgoCD", "Helm", "Grafana", "Ansible", "Service Mesh (Istio)", "Security Linting"],
        "responsibilities": [
            "Maintain and orchestrate multi-region Kubernetes clusters with automated GitOps pipelines.",
            "Define Infrastructure-as-Code modules for cloud environments adhering to zero-trust security.",
            "Build observability dashboards, alerts, and SLO monitoring to sustain 99.99% system availability."
        ],
        "domain_keywords": ["gitops", "infrastructure as code", "cluster orchestration", "observability", "zero downtime"],
        "fallback_project": {
            "title": "[Suggested/Generated Project] Multi-Cluster GitOps & Observability Platform",
            "domain": "Cloud Infrastructure & SRE",
            "tech_stack": ["Kubernetes", "Terraform", "ArgoCD", "AWS EKS", "Prometheus", "Grafana"],
            "summary": "Enterprise Kubernetes platform automating blue/green application deployments and centralized multi-tenant telemetry.",
            "bullets": [
                "Automated end-to-end cloud infrastructure across 3 AWS regions using modular Terraform and GitHub Actions.",
                "Established declarative GitOps delivery with ArgoCD and Helm, reducing production rollout cycles from 45 to 4 minutes.",
                "Engineered unified Prometheus/Grafana monitoring stack with automated alert routing that dropped MTTR by 42%."
            ],
            "fit_rationale": "Directly exhibits production Kubernetes orchestration, declarative GitOps, and cloud infrastructure automation."
        }
    },
    "frontend": {
        "core_skills": ["TypeScript", "React", "Next.js", "Tailwind CSS", "HTML5/CSS3", "State Management", "Jest/Vitest"],
        "nice_to_have": ["GraphQL", "WebSockets", "Webpack/Vite", "Accessibility (a11y)", "Storybook", "PWA"],
        "responsibilities": [
            "Develop modular, accessible, and responsive user interfaces using modern React and TypeScript.",
            "Optimize frontend rendering performance, Core Web Vitals, and client-side caching.",
            "Collaborate with backend teams to establish clean REST/GraphQL schema contracts."
        ],
        "domain_keywords": ["responsive design", "core web vitals", "component library", "accessibility", "client performance"],
        "fallback_project": {
            "title": "[Suggested/Generated Project] Enterprise Design System & Micro-Frontend Hub",
            "domain": "Frontend Architecture & Design Systems",
            "tech_stack": ["TypeScript", "React", "Next.js", "Tailwind CSS", "Storybook", "Vitest"],
            "summary": "Modular, accessible component library and micro-frontend orchestrator powering multi-team web applications.",
            "bullets": [
                "Architected reusable design system of 50+ accessible components compliant with WCAG 2.1 AA standards.",
                "Optimized bundle size and code-splitting across Next.js routes, lifting Google Lighthouse Performance score from 68 to 96.",
                "Engineered optimistic UI updates and resilient offline caching using TanStack Query and indexedDB."
            ],
            "fit_rationale": "Validates deep mastery of modern TypeScript/React architectures, component libraries, and frontend performance."
        }
    },
    "fullstack": {
        "core_skills": ["Python", "TypeScript", "React", "FastAPI", "PostgreSQL", "Docker", "REST APIs"],
        "nice_to_have": ["Next.js", "Redis", "AWS", "CI/CD", "GraphQL", "Tailwind CSS"],
        "responsibilities": [
            "Deliver end-to-end features spanning responsive UI interfaces, backend APIs, and database migrations.",
            "Ensure system security, authentication, and cross-browser responsiveness across all product tiers.",
            "Write comprehensive automated tests across frontend components and backend services."
        ],
        "domain_keywords": ["full-stack", "end-to-end", "api integration", "database design", "responsive ui"],
        "fallback_project": {
            "title": "[Suggested/Generated Project] Collaborative Real-Time Workspace Platform",
            "domain": "Full-Stack Web & Real-Time Collaboration",
            "tech_stack": ["TypeScript", "React", "FastAPI", "PostgreSQL", "WebSockets", "Docker"],
            "summary": "Multi-tenant workspace enabling concurrent document editing, presence indicators, and role-based access controls.",
            "bullets": [
                "Built bidirectional real-time collaboration engine using FastAPI WebSockets and operational transformation conflict resolution.",
                "Developed responsive Next.js/Tailwind frontend with drag-and-drop workflow canvas and instantaneous optimistic rendering.",
                "Implemented secure OAuth2 multi-tenant authentication and automated database migrations with Alembic."
            ],
            "fit_rationale": "Showcases end-to-end product delivery, full-stack TypeScript/Python proficiency, and real-time synchronization."
        }
    }
}


# -------------------------------------------------------------
# Heuristic Extractor & Gap Analyzer
# -------------------------------------------------------------

def extract_requirements_heuristic(target_role: str, job_description: str = "") -> ExtractedRequirements:
    """
    Parses the target role and optional job description using natural language heuristic matching
    against comprehensive technical skills and role profiles.
    """
    combined_text = f"{target_role}\n{job_description}".lower()
    
    # Identify primary category
    matched_cat = "fullstack"
    if any(k in combined_text for k in ["ml", "machine learning", "ai", "artificial intelligence", "data scientist", "deep learning", "nlp", "llm"]):
        matched_cat = "machine learning"
    elif any(k in combined_text for k in ["devops", "sre", "platform", "cloud engineer", "infrastructure", "kubernetes"]):
        matched_cat = "devops"
    elif any(k in combined_text for k in ["frontend", "ui", "react", "angular", "vue", "web designer"]):
        matched_cat = "frontend"
    elif any(k in combined_text for k in ["backend", "distributed", "api", "systems", "server"]):
        matched_cat = "backend"

    base_profile = ROLE_TAXONOMY[matched_cat]
    
    # Common technical terms lexicon to search in JD
    common_skills = [
        "python", "typescript", "javascript", "go", "golang", "java", "c++", "rust", "c#",
        "fastapi", "django", "flask", "react", "next.js", "vue", "angular", "node.js", "express",
        "postgresql", "mysql", "sqlite", "mongodb", "redis", "cassandra", "kafka", "rabbitmq",
        "docker", "kubernetes", "helm", "terraform", "ansible", "aws", "gcp", "azure", "linux",
        "graphql", "grpc", "rest apis", "microservices", "ci/cd", "git", "github actions",
        "pytorch", "tensorflow", "huggingface", "langchain", "qdrant", "pinecone", "elasticsearch",
        "tailwind css", "html5", "css3", "vitest", "jest", "pytest", "celery", "timescaledb"
    ]

    # Extract matching skills with clean casing
    found_skills = []
    seen_found = set()
    for s in common_skills:
        pattern = r"\b" + re.escape(s) + r"\b"
        if re.search(pattern, combined_text):
            proper_name = s.title() if s.islower() else s
            if s == "fastapi":
                proper_name = "FastAPI"
            elif s == "postgresql":
                proper_name = "PostgreSQL"
            elif s == "sqlite":
                proper_name = "SQLite"
            elif s == "mongodb":
                proper_name = "MongoDB"
            elif s == "timescaledb":
                proper_name = "TimescaleDB"
            elif s == "ci/cd":
                proper_name = "CI/CD"
            elif s == "rest apis":
                proper_name = "REST APIs"
            elif s == "aws":
                proper_name = "AWS"
            elif s == "gcp":
                proper_name = "GCP"
            elif s == "grpc":
                proper_name = "gRPC"

            if proper_name.lower() not in seen_found:
                seen_found.add(proper_name.lower())
                found_skills.append(proper_name)

    # Core skills: Prioritize explicitly found skills, then base taxonomy
    combined_core = []
    for s in found_skills + base_profile["core_skills"]:
        if s.lower() not in [x.lower() for x in combined_core]:
            combined_core.append(s)

    core_skills = combined_core[:8]
    core_skills_lower = {s.lower() for s in core_skills}

    # Nice-to-have skills: Remaining found skills + base taxonomy nice_to_have
    remaining_found = [s for s in found_skills if s.lower() not in core_skills_lower]
    combined_nice = []
    for s in remaining_found + base_profile["nice_to_have"]:
        if s.lower() not in core_skills_lower and s.lower() not in [x.lower() for x in combined_nice]:
            combined_nice.append(s)

    nice_skills = combined_nice[:6]

    # Key responsibilities
    responsibilities = list(base_profile["responsibilities"])
    if job_description:
        # Extract potential requirement lines from JD
        lines = [line.strip("-•* \t") for line in job_description.split("\n") if len(line.strip()) > 25]
        for line in lines[:3]:
            if any(term in line.lower() for term in ["build", "design", "develop", "lead", "architect", "scale", "manage", "deploy"]):
                responsibilities.append(line)

    domain_keywords = list(dict.fromkeys(base_profile["domain_keywords"] + [matched_cat, "high availability"]))
    must_have_exp = [
        f"Demonstrated experience designing and maintaining production-grade {matched_cat} systems.",
        f"Hands-on expertise with core stack: {', '.join(core_skills[:4])}."
    ]

    return ExtractedRequirements(
        core_skills=core_skills,
        nice_to_have_skills=nice_skills,
        key_responsibilities=responsibilities[:5],
        domain_keywords=domain_keywords[:7],
        must_have_projects_or_experience=must_have_exp
    )


# -------------------------------------------------------------
# LLM Integration (Gemini, OpenAI, Ollama)
# -------------------------------------------------------------

async def extract_requirements_llm(target_role: str, job_description: str = "") -> ExtractedRequirements:
    """Attempts LLM extraction via configured provider; falls back cleanly to heuristic."""
    provider = LLM_PROVIDER.lower()

    prompt = f"""
Analyze the target job role and optional job description below. Extract structured technical requirements.
Target Role: {target_role}
Job Description:
{job_description or "Standard responsibilities for this role."}

Return a valid JSON object strictly matching this schema:
{{
  "core_skills": ["List", "of", "vital", "skills"],
  "nice_to_have_skills": ["List", "of", "bonus", "skills"],
  "key_responsibilities": ["3-5", "action-oriented", "responsibilities"],
  "domain_keywords": ["5-7", "industry/technical", "keywords"],
  "must_have_projects_or_experience": ["1-3", "key", "project", "capabilities"]
}}
"""

    if provider == "openai" and OPENAI_API_KEY:
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                res = await client.post(
                    f"{OPENAI_BASE_URL.rstrip('/')}/chat/completions",
                    headers={"Authorization": f"Bearer {OPENAI_API_KEY}"},
                    json={
                        "model": OPENAI_MODEL,
                        "messages": [
                            {"role": "system", "content": "You are an ATS resume parsing expert. Return strictly valid JSON."},
                            {"role": "user", "content": prompt}
                        ],
                        "response_format": {"type": "json_object"},
                        "temperature": 0.2
                    }
                )
                if res.status_code == 200:
                    data = res.json()
                    content = data["choices"][0]["message"]["content"]
                    parsed = json.loads(content)
                    return ExtractedRequirements(**parsed)
        except Exception as e:
            logger.warning(f"OpenAI extraction failed ({e}), falling back to heuristic.")

    elif provider == "gemini" and GEMINI_API_KEY:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={GEMINI_API_KEY}"
            async with httpx.AsyncClient(timeout=15.0) as client:
                payload = {
                    "contents": [{"parts": [{"text": f"{prompt}\nReturn JSON only."}]}],
                    "generationConfig": {"response_mime_type": "application/json"}
                }
                res = await client.post(url, json=payload)
                if res.status_code == 200:
                    data = res.json()
                    raw_text = data["candidates"][0]["content"]["parts"][0]["text"]
                    parsed = json.loads(raw_text)
                    return ExtractedRequirements(**parsed)
        except Exception as e:
            logger.warning(f"Gemini extraction failed ({e}), falling back to heuristic.")

    elif provider == "ollama":
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                res = await client.post(
                    f"{OLLAMA_BASE_URL.rstrip('/')}/api/generate",
                    json={
                        "model": OLLAMA_MODEL,
                        "prompt": f"{prompt}\nOutput strictly valid JSON with no markdown formatting.",
                        "stream": False,
                        "format": "json"
                    }
                )
                if res.status_code == 200:
                    raw_text = res.json().get("response", "{}")
                    parsed = json.loads(raw_text)
                    return ExtractedRequirements(**parsed)
        except Exception as e:
            logger.warning(f"Ollama extraction failed ({e}), falling back to heuristic.")

    # Fallback heuristic
    return extract_requirements_heuristic(target_role, job_description)


# -------------------------------------------------------------
# Gap Analysis & Profile Ranking Pipeline
# -------------------------------------------------------------

def score_project_relevance(project: Dict[str, Any], requirements: ExtractedRequirements) -> float:
    """Computes a relevance score between an existing project and extracted requirements."""
    score = 0.0
    text_corpus = f"{project['title']} {project['domain']} {' '.join(project.get('tech_stack', []))} {project.get('summary', '')} {' '.join(project.get('bullets', []))}".lower()

    # Core skill match (heavy weight)
    for skill in requirements.core_skills:
        if skill.lower() in text_corpus:
            score += 3.0

    # Nice to have skill match
    for skill in requirements.nice_to_have_skills:
        if skill.lower() in text_corpus:
            score += 1.5

    # Domain keywords match
    for kw in requirements.domain_keywords:
        if kw.lower() in text_corpus:
            score += 1.0

    return score


def analyze_and_tailor_profile(
    requirements: ExtractedRequirements,
    target_role: str
) -> Tuple[List[IncludedProject], List[AddedSkill], List[Dict[str, Any]]]:
    """
    Ranks existing projects and skills, identifies critical missing skills,
    and generates realistic, role-aligned projects when needed.
    """
    # 1. Fetch user projects and skills from database
    existing_projects = ProjectRepo.list_all(include_generated=False)
    known_skills = SkillRepo.list_all()

    known_skill_names_lower = {s["name"].lower(): s for s in known_skills}

    # 2. Identify missing skills & categorize
    added_skills: List[AddedSkill] = []
    
    # Check core skills
    for core in requirements.core_skills:
        if core.lower() not in known_skill_names_lower:
            added_skills.append(
                AddedSkill(
                    name=core,
                    category="Core Requirements",
                    priority="Critical",
                    reason=f"Mandatory requirement for '{target_role}' not present in primary profile.",
                    prep_notes=f"Review fundamentals of {core}, core APIs, common architectural patterns, and production trade-offs before interview."
                )
            )

    # Check nice-to-have skills (top 3)
    for nice in requirements.nice_to_have_skills[:3]:
        if nice.lower() not in known_skill_names_lower and nice.lower() not in [s.name.lower() for s in added_skills]:
            added_skills.append(
                AddedSkill(
                    name=nice,
                    category="Recommended Stack",
                    priority="Recommended",
                    reason=f"High-value differentiator for modern '{target_role}' roles.",
                    prep_notes=f"Familiarize with {nice} workflow, integration points with current stack, and standard tooling."
                )
            )

    # 3. Score and rank existing projects
    scored_projects = []
    for p in existing_projects:
        sc = score_project_relevance(p, requirements)
        scored_projects.append((sc, p))

    scored_projects.sort(key=lambda x: x[0], reverse=True)

    # Select top 2-3 existing projects
    selected_existing: List[IncludedProject] = []
    top_existing_count = min(3, len(scored_projects))
    for score, proj in scored_projects[:top_existing_count]:
        selected_existing.append(
            IncludedProject(
                id=proj["id"],
                title=proj["title"],
                domain=proj["domain"],
                tech_stack=proj["tech_stack"],
                summary=proj["summary"],
                bullets=proj["bullets"],
                is_generated=False,
                source="Existing",
                fit_rationale=f"High match ({score:.1f} pts) with role requirements including {', '.join(proj['tech_stack'][:3])}."
            )
        )

    # 4. Generate 1 realistic role-aligned project if key capabilities are missing or for targeted alignment
    generated_projects_db: List[Dict[str, Any]] = []
    included_generated: List[IncludedProject] = []

    # Check domain alignment: Does any selected project cover the primary role category?
    role_lower = target_role.lower()
    cat = "backend"
    if any(k in role_lower for k in ["ml", "machine learning", "ai", "artificial intelligence", "data"]):
        cat = "machine learning"
    elif any(k in role_lower for k in ["devops", "sre", "platform", "cloud"]):
        cat = "devops"
    elif any(k in role_lower for k in ["frontend", "ui"]):
        cat = "frontend"
    elif any(k in role_lower for k in ["fullstack", "full stack"]):
        cat = "fullstack"

    fallback_blueprint = ROLE_TAXONOMY[cat]["fallback_project"]

    # Synthesize project with explicit flags
    gen_proj_data = {
        "title": fallback_blueprint["title"],
        "domain": fallback_blueprint["domain"],
        "tech_stack": fallback_blueprint["tech_stack"],
        "summary": fallback_blueprint["summary"],
        "bullets": fallback_blueprint["bullets"],
        "is_generated": True
    }

    # Store into DB so it has an ID and is tracked
    saved_gen_proj = ProjectRepo.create(gen_proj_data)
    generated_projects_db.append(saved_gen_proj)

    included_generated.append(
        IncludedProject(
            id=saved_gen_proj["id"],
            title=saved_gen_proj["title"],
            domain=saved_gen_proj["domain"],
            tech_stack=saved_gen_proj["tech_stack"],
            summary=saved_gen_proj["summary"],
            bullets=saved_gen_proj["bullets"],
            is_generated=True,
            source="Generated",
            fit_rationale=fallback_blueprint["fit_rationale"]
        )
    )

    # Combine into final list of included projects: top 2 existing + 1 generated (or 3 existing + 1 generated)
    # Total 3-4 projects on the resume
    final_included = selected_existing[:2] + included_generated
    if len(selected_existing) > 2 and len(final_included) < 4:
        final_included.append(selected_existing[2])

    return final_included, added_skills, generated_projects_db
