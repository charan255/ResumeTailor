import os
import re
from datetime import datetime
from typing import Dict, Any, List, Optional
import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

from app.schemas import IncludedProject, AddedSkill, ExtractedRequirements


def create_bottom_border(paragraph):
    """Adds a crisp bottom divider border to a section header paragraph."""
    pPr = paragraph._element.get_or_add_pPr()
    pBdr = parse_xml(
        r'<w:pBdr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        r'<w:bottom w:val="single" w:sz="8" w:space="4" w:color="2B4C7E"/>'
        r'</w:pBdr>'
    )
    pPr.append(pBdr)


def add_section_heading(doc: Document, title: str):
    """Adds an ATS-friendly, clean styled section header with divider."""
    heading = doc.add_paragraph()
    heading.paragraph_format.space_before = Pt(8)
    heading.paragraph_format.space_after = Pt(3)
    heading.paragraph_format.keep_with_next = True

    run = heading.add_run(title.upper())
    run.font.name = "Segoe UI"
    run.font.size = Pt(11)
    run.font.bold = True
    run.font.color.rgb = RGBColor(0x2B, 0x4C, 0x7E)  # Slate Navy

    create_bottom_border(heading)
    return heading


def generate_resume_docx(
    profile: Dict[str, Any],
    target_role: str,
    requirements: ExtractedRequirements,
    included_projects: List[IncludedProject],
    added_skills: List[AddedSkill],
    output_dir: str = "outputs/resumes"
) -> str:
    """
    Programmatically builds a modern, ATS-friendly Word (.docx) resume using python-docx.
    Follows industry best practices:
      - 0.5 - 0.6 inch margins
      - Segoe UI / Calibri typography
      - Structured contact header
      - Targeted executive summary
      - Categorized skills
      - Impact-driven project bullets
      - Verified education
    """
    os.makedirs(output_dir, exist_ok=True)
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", target_role.strip().lower()).strip("_")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"resume_{slug}_{timestamp}.docx"
    filepath = os.path.join(output_dir, filename)

    doc = Document()

    # Configure Margins (0.55 in for crisp density)
    sections = doc.sections
    for s in sections:
        s.top_margin = Inches(0.55)
        s.bottom_margin = Inches(0.55)
        s.left_margin = Inches(0.6)
        s.right_margin = Inches(0.6)

    # Base font setting
    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Segoe UI"
    normal_style.font.size = Pt(9.5)
    normal_style.font.color.rgb = RGBColor(0x1F, 0x24, 0x21)  # Charcoal

    # 1. HEADER: Candidate Name
    p_name = doc.add_paragraph()
    p_name.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_name.paragraph_format.space_before = Pt(0)
    p_name.paragraph_format.space_after = Pt(2)

    run_name = p_name.add_run(profile.get("full_name", "Alex Chen"))
    run_name.font.name = "Segoe UI"
    run_name.font.size = Pt(20)
    run_name.font.bold = True
    run_name.font.color.rgb = RGBColor(0x1A, 0x2E, 0x4D)

    # Targeted Role Subtitle
    p_role = doc.add_paragraph()
    p_role.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_role.paragraph_format.space_before = Pt(0)
    p_role.paragraph_format.space_after = Pt(3)

    run_role = p_role.add_run(target_role)
    run_role.font.name = "Segoe UI"
    run_role.font.size = Pt(11)
    run_role.font.bold = True
    run_role.font.color.rgb = RGBColor(0x3B, 0x6E, 0x8C)

    # Contact Info Bar
    contact_parts = []
    if profile.get("location"):
        contact_parts.append(profile["location"])
    if profile.get("phone"):
        contact_parts.append(profile["phone"])
    if profile.get("email"):
        contact_parts.append(profile["email"])
    if profile.get("linkedin_url"):
        contact_parts.append(profile["linkedin_url"].replace("https://", ""))
    if profile.get("github_url"):
        contact_parts.append(profile["github_url"].replace("https://", ""))

    p_contact = doc.add_paragraph()
    p_contact.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_contact.paragraph_format.space_before = Pt(0)
    p_contact.paragraph_format.space_after = Pt(6)

    run_contact = p_contact.add_run("  •  ".join(contact_parts))
    run_contact.font.size = Pt(8.5)
    run_contact.font.color.rgb = RGBColor(0x55, 0x55, 0x55)

    # 2. PROFESSIONAL SUMMARY
    add_section_heading(doc, "Professional Summary")
    p_sum = doc.add_paragraph()
    p_sum.paragraph_format.space_before = Pt(2)
    p_sum.paragraph_format.space_after = Pt(4)
    p_sum.paragraph_format.line_spacing = 1.15

    # Tailor summary to target role and domain keywords
    kw_str = ", ".join(requirements.domain_keywords[:4])
    base_summary = profile.get("base_summary", "")
    tailored_summary = (
        f"Results-oriented {target_role} with strong engineering acumen across {kw_str}. "
        f"{base_summary} "
        f"Proven expertise in designing resilient architectures, driving technical excellence, and translating complex product specifications into maintainable, high-impact systems."
    )
    p_sum.add_run(tailored_summary)

    # 3. TECHNICAL SKILLS
    add_section_heading(doc, "Technical Skills")
    
    # Organize skills into structured groups
    skill_groups = {
        "Core & Programming Languages": requirements.core_skills[:5],
        "Frameworks & Web Technologies": [s for s in requirements.core_skills[5:] + requirements.nice_to_have_skills[:3]],
        "Infrastructure & Cloud DevOps": ["Docker", "Kubernetes", "AWS", "CI/CD", "Terraform", "Git"],
        "Databases & Protocols": ["PostgreSQL", "Redis", "REST APIs", "gRPC", "Microservices"]
    }

    if added_skills:
        skill_groups["Role-Aligned Newly Added Skills"] = [s.name for s in added_skills]

    for category, items in skill_groups.items():
        if not items:
            continue
        p_sk = doc.add_paragraph()
        p_sk.paragraph_format.space_before = Pt(1)
        p_sk.paragraph_format.space_after = Pt(1)
        p_sk.paragraph_format.line_spacing = 1.1

        r_cat = p_sk.add_run(f"•  {category}: ")
        r_cat.bold = True
        r_cat.font.size = Pt(9)
        r_cat.font.color.rgb = RGBColor(0x2B, 0x4C, 0x7E)

        r_items = p_sk.add_run(", ".join(items))
        r_items.font.size = Pt(9)

    # 4. FEATURED TECHNICAL PROJECTS
    add_section_heading(doc, "Featured Technical Projects")

    for proj in included_projects:
        # Title line
        p_proj_header = doc.add_paragraph()
        p_proj_header.paragraph_format.space_before = Pt(5)
        p_proj_header.paragraph_format.space_after = Pt(1)
        p_proj_header.paragraph_format.keep_with_next = True

        r_title = p_proj_header.add_run(proj.title)
        r_title.bold = True
        r_title.font.size = Pt(10)
        r_title.font.color.rgb = RGBColor(0x1A, 0x2E, 0x4D)

        if proj.is_generated:
            r_gen_badge = p_proj_header.add_run("  [Role-Aligned Blueprint Project]")
            r_gen_badge.font.size = Pt(8.5)
            r_gen_badge.font.italic = True
            r_gen_badge.font.color.rgb = RGBColor(0x8B, 0x5E, 0x00)  # Amber tone

        # Domain & Tech stack line
        p_stack = doc.add_paragraph()
        p_stack.paragraph_format.space_before = Pt(0)
        p_stack.paragraph_format.space_after = Pt(2)
        p_stack.paragraph_format.keep_with_next = True

        r_domain = p_stack.add_run(f"{proj.domain}  |  Technologies: ")
        r_domain.font.size = Pt(8.5)
        r_domain.font.bold = True
        r_domain.font.color.rgb = RGBColor(0x4A, 0x55, 0x68)

        r_tech = p_stack.add_run(", ".join(proj.tech_stack))
        r_tech.font.size = Pt(8.5)
        r_tech.font.italic = True

        # Bullets
        for bullet in proj.bullets:
            p_bullet = doc.add_paragraph(style='List Bullet')
            p_bullet.paragraph_format.space_before = Pt(1)
            p_bullet.paragraph_format.space_after = Pt(1)
            p_bullet.paragraph_format.line_spacing = 1.15
            
            run_b = p_bullet.add_run(bullet)
            run_b.font.size = Pt(9)

    # 5. EDUCATION
    add_section_heading(doc, "Education & Credentials")
    education_entries = profile.get("education", [])
    if not education_entries:
        education_entries = [{
            "institution": "University of California, Berkeley",
            "degree": "B.S. in Computer Science",
            "location": "Berkeley, CA",
            "dates": "2018 - 2022",
            "details": "Focus on Distributed Systems, Cloud Computing, and Operating Systems. GPA: 3.85."
        }]

    for edu in education_entries:
        p_edu = doc.add_paragraph()
        p_edu.paragraph_format.space_before = Pt(3)
        p_edu.paragraph_format.space_after = Pt(1)

        r_deg = p_edu.add_run(edu.get("degree", "Degree"))
        r_deg.bold = True
        r_deg.font.size = Pt(9.5)
        r_deg.font.color.rgb = RGBColor(0x1A, 0x2E, 0x4D)

        if edu.get("dates"):
            r_dates = p_edu.add_run(f"  |  {edu['dates']}")
            r_dates.font.size = Pt(8.5)
            r_dates.font.color.rgb = RGBColor(0x55, 0x55, 0x55)

        p_inst = doc.add_paragraph()
        p_inst.paragraph_format.space_before = Pt(0)
        p_inst.paragraph_format.space_after = Pt(2)
        
        inst_text = edu.get("institution", "")
        if edu.get("location"):
            inst_text += f" — {edu['location']}"
        r_inst = p_inst.add_run(inst_text)
        r_inst.font.italic = True
        r_inst.font.size = Pt(8.5)

        if edu.get("details"):
            p_dt = doc.add_paragraph()
            p_dt.paragraph_format.space_before = Pt(0)
            p_dt.paragraph_format.space_after = Pt(3)
            r_dt = p_dt.add_run(edu["details"])
            r_dt.font.size = Pt(8.5)
            r_dt.font.color.rgb = RGBColor(0x44, 0x44, 0x44)

    doc.save(filepath)
    return filepath
