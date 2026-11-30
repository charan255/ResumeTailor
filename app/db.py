import os
import json
import sqlite3
from typing import Any, Dict, List, Optional
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

DB_TYPE = os.getenv("DB_TYPE", "sqlite").lower()
DB_PATH = os.getenv("DB_PATH", "resumetailor.db")


def get_db_connection():
    """
    Returns a database connection.
    Configured for SQLite with row factory and foreign keys enabled.
    Can be extended for MySQL if DB_TYPE is mysql.
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db():
    """Initializes tables and seeds initial data if database is empty."""
    with get_db_connection() as conn:
        cursor = conn.cursor()

        # 1. user_profile table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_profile (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL,
                phone TEXT NOT NULL,
                location TEXT NOT NULL,
                linkedin_url TEXT,
                github_url TEXT,
                education TEXT,
                base_summary TEXT
            );
        """)

        # 2. projects table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                domain TEXT NOT NULL,
                tech_stack TEXT NOT NULL,
                summary TEXT NOT NULL,
                bullets TEXT NOT NULL,
                is_generated INTEGER DEFAULT 0
            );
        """)

        # 3. skills table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS skills (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                proficiency_level TEXT NOT NULL
            );
        """)

        # 4. tailored_runs table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tailored_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                target_role TEXT NOT NULL,
                job_description TEXT,
                extracted_requirements TEXT,
                selected_project_ids TEXT,
                added_skills TEXT,
                generated_projects TEXT,
                docx_path TEXT NOT NULL,
                pdf_path TEXT,
                created_at TEXT NOT NULL
            );
        """)

        conn.commit()

    # Seed data if empty
    seed_initial_data()


def seed_initial_data():
    """Seeds realistic default user profile, projects, and skills if not present."""
    with get_db_connection() as conn:
        cursor = conn.cursor()

        # Check user profile
        cursor.execute("SELECT COUNT(*) as count FROM user_profile")
        if cursor.fetchone()["count"] == 0:
            education_data = [
                {
                    "institution": "University of California, Berkeley",
                    "degree": "B.S. in Computer Science",
                    "location": "Berkeley, CA",
                    "dates": "2018 - 2022",
                    "details": "Focus on Distributed Systems, Cloud Computing, and Operating Systems. GPA: 3.85."
                }
            ]
            cursor.execute(
                """
                INSERT INTO user_profile (
                    full_name, email, phone, location, linkedin_url, github_url, education, base_summary
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "Alex Chen",
                    "alex.chen@devmail.com",
                    "+1 (415) 890-1234",
                    "San Francisco, CA / Remote",
                    "https://linkedin.com/in/alexchen-eng",
                    "https://github.com/alexchen-dev",
                    json.dumps(education_data),
                    "Versatile Software Engineer with 4+ years of hands-on experience designing and scaling low-latency backend systems, cloud architectures, and modern web applications. Proven track record of optimizing microservice throughput, authoring maintainable APIs, and shipping production-grade solutions with rigorous automated testing."
                )
            )

        # Check projects
        cursor.execute("SELECT COUNT(*) as count FROM projects")
        if cursor.fetchone()["count"] == 0:
            seed_projects = [
                {
                    "title": "CloudScale Distributed Rate Limiter & Edge Gateway",
                    "domain": "Distributed Systems & Cloud Backend",
                    "tech_stack": ["Python", "FastAPI", "Redis", "Docker", "gRPC", "Prometheus"],
                    "summary": "High-throughput token-bucket rate limiter and reverse-proxy gateway safeguarding microservices from abusive traffic spikes.",
                    "bullets": [
                        "Architected an asynchronous distributed rate limiter handling 45,000+ requests/sec across 6 nodes using sliding-window Redis Lua scripts.",
                        "Decreased edge gateway p99 response latency by 38% by replacing synchronous HTTP forwarding with lightweight gRPC multiplexing.",
                        "Containerized multi-service deployment with Docker Compose and integrated Prometheus metrics for real-time traffic observability."
                    ],
                    "is_generated": 0
                },
                {
                    "title": "OmniSearch Real-Time Semantic Search & Retrieval Engine",
                    "domain": "AI/ML Systems & Backend",
                    "tech_stack": ["Python", "FastAPI", "PostgreSQL", "pgvector", "HuggingFace", "React"],
                    "summary": "Enterprise semantic vector search engine providing sub-50ms hybrid lexical and embedding-based document retrieval.",
                    "bullets": [
                        "Designed and deployed hybrid vector search combining BM25 keyword matching and dense embeddings over 500,000+ technical documents.",
                        "Optimized PostgreSQL pgvector HNSW indexing, reducing query retrieval latency from 180ms to 28ms while maintaining 94% recall.",
                        "Engineered background worker queue using asyncio and FastAPI for streaming asynchronous document ingestion and embedding generation."
                    ],
                    "is_generated": 0
                },
                {
                    "title": "FinPulse Automated Financial Analytics Dashboard",
                    "domain": "Full-Stack Web & Real-Time Analytics",
                    "tech_stack": ["TypeScript", "React", "Next.js", "Python", "Celery", "TimescaleDB"],
                    "summary": "Real-time market analytics platform aggregating portfolio performance and automated risk alerts for active traders.",
                    "bullets": [
                        "Built a dynamic Next.js frontend with Tailwind CSS and Recharts, delivering interactive visualizations for 20+ portfolio metrics.",
                        "Implemented distributed job scheduling with Celery and Redis to ingest real-time tick data across multiple market websocket feeds.",
                        "Structured continuous TimescaleDB hypertable rollups that accelerated complex multi-year risk aggregations by 4.2x."
                    ],
                    "is_generated": 0
                },
                {
                    "title": "SecureAuth Multi-Tenant OIDC Identity Provider",
                    "domain": "Cloud Security & Infrastructure",
                    "tech_stack": ["Go", "Python", "OAuth2/OIDC", "AWS KMS", "Terraform", "Docker"],
                    "summary": "Hardened OAuth2/OpenID Connect authentication service with role-based access control and tamper-evident audit logging.",
                    "bullets": [
                        "Implemented strict OAuth2 PKCE flows and JWT rotation encrypted with AWS KMS envelope encryption.",
                        "Authored Infrastructure as Code (Terraform) scripts provisioning multi-region AWS ECS clusters with automated zero-downtime blue/green rollouts.",
                        "Achieved 99.98% uptime and SOC-2 compliance readiness by enforcing automated security linting and immutable audit log streams."
                    ],
                    "is_generated": 0
                }
            ]

            for proj in seed_projects:
                cursor.execute(
                    """
                    INSERT INTO projects (title, domain, tech_stack, summary, bullets, is_generated)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        proj["title"],
                        proj["domain"],
                        json.dumps(proj["tech_stack"]),
                        proj["summary"],
                        json.dumps(proj["bullets"]),
                        proj["is_generated"]
                    )
                )

        # Check skills
        cursor.execute("SELECT COUNT(*) as count FROM skills")
        if cursor.fetchone()["count"] == 0:
            seed_skills = [
                ("Python", "Programming Languages", "known"),
                ("TypeScript", "Programming Languages", "known"),
                ("JavaScript", "Programming Languages", "known"),
                ("Go", "Programming Languages", "learning"),
                ("SQL", "Programming Languages", "known"),
                ("FastAPI", "Frameworks & Web", "known"),
                ("React", "Frameworks & Web", "known"),
                ("Next.js", "Frameworks & Web", "known"),
                ("Django", "Frameworks & Web", "known"),
                ("Flask", "Frameworks & Web", "known"),
                ("Node.js", "Frameworks & Web", "learning"),
                ("PostgreSQL", "Databases & Storage", "known"),
                ("Redis", "Databases & Storage", "known"),
                ("SQLite", "Databases & Storage", "known"),
                ("TimescaleDB", "Databases & Storage", "learning"),
                ("MongoDB", "Databases & Storage", "known"),
                ("Docker", "Cloud & DevOps", "known"),
                ("Kubernetes", "Cloud & DevOps", "learning"),
                ("AWS (S3, EC2, ECS, Lambda)", "Cloud & DevOps", "known"),
                ("Terraform", "Cloud & DevOps", "learning"),
                ("CI/CD (GitHub Actions)", "Cloud & DevOps", "known"),
                ("Git", "Cloud & DevOps", "known"),
                ("REST APIs", "Architecture & Protocols", "known"),
                ("GraphQL", "Architecture & Protocols", "learning"),
                ("gRPC", "Architecture & Protocols", "known"),
                ("Microservices", "Architecture & Protocols", "known"),
                ("Distributed Systems", "Architecture & Protocols", "known"),
                ("System Design", "Architecture & Protocols", "known"),
                ("Unit Testing / Pytest", "Engineering Practices", "known")
            ]

            for name, category, prof in seed_skills:
                cursor.execute(
                    "INSERT INTO skills (name, category, proficiency_level) VALUES (?, ?, ?)",
                    (name, category, prof)
                )

        conn.commit()


# ==========================================
# Repository Layer (Clean Data Access Objects)
# ==========================================

class UserProfileRepo:
    @staticmethod
    def get() -> Optional[Dict[str, Any]]:
        with get_db_connection() as conn:
            row = conn.execute("SELECT * FROM user_profile ORDER BY id ASC LIMIT 1").fetchone()
            if not row:
                return None
            res = dict(row)
            res["education"] = json.loads(res["education"]) if res.get("education") else []
            return res

    @staticmethod
    def update(data: Dict[str, Any]) -> Dict[str, Any]:
        education_str = json.dumps(data.get("education", [])) if isinstance(data.get("education"), (list, dict)) else data.get("education")
        with get_db_connection() as conn:
            existing = conn.execute("SELECT id FROM user_profile ORDER BY id ASC LIMIT 1").fetchone()
            if existing:
                conn.execute(
                    """
                    UPDATE user_profile SET
                        full_name = ?, email = ?, phone = ?, location = ?,
                        linkedin_url = ?, github_url = ?, education = ?, base_summary = ?
                    WHERE id = ?
                    """,
                    (
                        data.get("full_name", ""),
                        data.get("email", ""),
                        data.get("phone", ""),
                        data.get("location", ""),
                        data.get("linkedin_url", ""),
                        data.get("github_url", ""),
                        education_str,
                        data.get("base_summary", ""),
                        existing["id"]
                    )
                )
            else:
                conn.execute(
                    """
                    INSERT INTO user_profile (
                        full_name, email, phone, location, linkedin_url, github_url, education, base_summary
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        data.get("full_name", ""),
                        data.get("email", ""),
                        data.get("phone", ""),
                        data.get("location", ""),
                        data.get("linkedin_url", ""),
                        data.get("github_url", ""),
                        education_str,
                        data.get("base_summary", "")
                    )
                )
            conn.commit()
        return UserProfileRepo.get()


class ProjectRepo:
    @staticmethod
    def list_all(include_generated: bool = True) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            if include_generated:
                rows = conn.execute("SELECT * FROM projects ORDER BY id DESC").fetchall()
            else:
                rows = conn.execute("SELECT * FROM projects WHERE is_generated = 0 ORDER BY id DESC").fetchall()
            
            result = []
            for r in rows:
                item = dict(r)
                item["tech_stack"] = json.loads(item["tech_stack"]) if item.get("tech_stack") else []
                item["bullets"] = json.loads(item["bullets"]) if item.get("bullets") else []
                item["is_generated"] = bool(item.get("is_generated", 0))
                result.append(item)
            return result

    @staticmethod
    def get_by_id(project_id: int) -> Optional[Dict[str, Any]]:
        with get_db_connection() as conn:
            row = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
            if not row:
                return None
            item = dict(row)
            item["tech_stack"] = json.loads(item["tech_stack"]) if item.get("tech_stack") else []
            item["bullets"] = json.loads(item["bullets"]) if item.get("bullets") else []
            item["is_generated"] = bool(item.get("is_generated", 0))
            return item

    @staticmethod
    def create(data: Dict[str, Any]) -> Dict[str, Any]:
        tech_stack_str = json.dumps(data.get("tech_stack", []))
        bullets_str = json.dumps(data.get("bullets", []))
        is_gen = 1 if data.get("is_generated") else 0

        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO projects (title, domain, tech_stack, summary, bullets, is_generated)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    data["title"],
                    data.get("domain", "General Software"),
                    tech_stack_str,
                    data.get("summary", ""),
                    bullets_str,
                    is_gen
                )
            )
            new_id = cursor.lastrowid
            conn.commit()
        return ProjectRepo.get_by_id(new_id)

    @staticmethod
    def update(project_id: int, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        existing = ProjectRepo.get_by_id(project_id)
        if not existing:
            return None
        tech_stack_str = json.dumps(data.get("tech_stack", existing["tech_stack"]))
        bullets_str = json.dumps(data.get("bullets", existing["bullets"]))
        is_gen = 1 if data.get("is_generated", existing["is_generated"]) else 0

        with get_db_connection() as conn:
            conn.execute(
                """
                UPDATE projects SET
                    title = ?, domain = ?, tech_stack = ?, summary = ?, bullets = ?, is_generated = ?
                WHERE id = ?
                """,
                (
                    data.get("title", existing["title"]),
                    data.get("domain", existing["domain"]),
                    tech_stack_str,
                    data.get("summary", existing["summary"]),
                    bullets_str,
                    is_gen,
                    project_id
                )
            )
            conn.commit()
        return ProjectRepo.get_by_id(project_id)

    @staticmethod
    def delete(project_id: int) -> bool:
        with get_db_connection() as conn:
            cursor = conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))
            conn.commit()
            return cursor.rowcount > 0


class SkillRepo:
    @staticmethod
    def list_all() -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            rows = conn.execute("SELECT * FROM skills ORDER BY category ASC, name ASC").fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def get_by_id(skill_id: int) -> Optional[Dict[str, Any]]:
        with get_db_connection() as conn:
            row = conn.execute("SELECT * FROM skills WHERE id = ?", (skill_id,)).fetchone()
            return dict(row) if row else None

    @staticmethod
    def create(data: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO skills (name, category, proficiency_level) VALUES (?, ?, ?)",
                (data["name"], data.get("category", "General"), data.get("proficiency_level", "known"))
            )
            new_id = cursor.lastrowid
            conn.commit()
        return SkillRepo.get_by_id(new_id)

    @staticmethod
    def update(skill_id: int, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        existing = SkillRepo.get_by_id(skill_id)
        if not existing:
            return None
        with get_db_connection() as conn:
            conn.execute(
                "UPDATE skills SET name = ?, category = ?, proficiency_level = ? WHERE id = ?",
                (
                    data.get("name", existing["name"]),
                    data.get("category", existing["category"]),
                    data.get("proficiency_level", existing["proficiency_level"]),
                    skill_id
                )
            )
            conn.commit()
        return SkillRepo.get_by_id(skill_id)

    @staticmethod
    def delete(skill_id: int) -> bool:
        with get_db_connection() as conn:
            cursor = conn.execute("DELETE FROM skills WHERE id = ?", (skill_id,))
            conn.commit()
            return cursor.rowcount > 0


class TailoredRunRepo:
    @staticmethod
    def create(data: Dict[str, Any]) -> Dict[str, Any]:
        ext_req_str = json.dumps(data.get("extracted_requirements", {}))
        sel_proj_str = json.dumps(data.get("selected_project_ids", []))
        added_skills_str = json.dumps(data.get("added_skills", []))
        gen_proj_str = json.dumps(data.get("generated_projects", []))
        created_at_str = data.get("created_at") or datetime.now().isoformat()

        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO tailored_runs (
                    target_role, job_description, extracted_requirements,
                    selected_project_ids, added_skills, generated_projects,
                    docx_path, pdf_path, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    data["target_role"],
                    data.get("job_description", ""),
                    ext_req_str,
                    sel_proj_str,
                    added_skills_str,
                    gen_proj_str,
                    data["docx_path"],
                    data.get("pdf_path"),
                    created_at_str
                )
            )
            run_id = cursor.lastrowid
            conn.commit()
        return TailoredRunRepo.get_by_id(run_id)

    @staticmethod
    def get_by_id(run_id: int) -> Optional[Dict[str, Any]]:
        with get_db_connection() as conn:
            row = conn.execute("SELECT * FROM tailored_runs WHERE id = ?", (run_id,)).fetchone()
            if not row:
                return None
            res = dict(row)
            res["extracted_requirements"] = json.loads(res["extracted_requirements"]) if res.get("extracted_requirements") else {}
            res["selected_project_ids"] = json.loads(res["selected_project_ids"]) if res.get("selected_project_ids") else []
            res["added_skills"] = json.loads(res["added_skills"]) if res.get("added_skills") else []
            res["generated_projects"] = json.loads(res["generated_projects"]) if res.get("generated_projects") else []
            return res

    @staticmethod
    def list_all() -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            rows = conn.execute("SELECT * FROM tailored_runs ORDER BY id DESC").fetchall()
            results = []
            for r in rows:
                item = dict(r)
                item["extracted_requirements"] = json.loads(item["extracted_requirements"]) if item.get("extracted_requirements") else {}
                item["selected_project_ids"] = json.loads(item["selected_project_ids"]) if item.get("selected_project_ids") else []
                item["added_skills"] = json.loads(item["added_skills"]) if item.get("added_skills") else []
                item["generated_projects"] = json.loads(item["generated_projects"]) if item.get("generated_projects") else []
                results.append(item)
            return results
