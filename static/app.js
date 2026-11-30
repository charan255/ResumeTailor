// ResumeTailor Client Application
document.addEventListener("DOMContentLoaded", () => {
  initTabs();
  initTailorForm();
  initPresets();
  initProfileForm();
  initModals();
});

// Toast notification helper
function showToast(message, isError = false) {
  const toast = document.getElementById("toast");
  if (!toast) return;
  toast.textContent = message;
  toast.style.background = isError ? "#DC2626" : "#1E293B";
  toast.classList.add("show");
  setTimeout(() => {
    toast.classList.remove("show");
  }, 3500);
}

// -------------------------------------------------------------
// Tabs Navigation
// -------------------------------------------------------------
function initTabs() {
  const tabButtons = document.querySelectorAll(".tab-btn");
  const tabContents = document.querySelectorAll(".tab-content");

  tabButtons.forEach(btn => {
    btn.addEventListener("click", () => {
      const targetId = btn.getAttribute("data-tab");

      tabButtons.forEach(b => b.classList.remove("active"));
      tabContents.forEach(c => c.classList.remove("active"));

      btn.classList.add("active");
      const targetContent = document.getElementById(targetId);
      if (targetContent) targetContent.classList.add("active");
    });
  });
}

// -------------------------------------------------------------
// Quick Presets & Sample JD
// -------------------------------------------------------------
function initPresets() {
  const presetPills = document.querySelectorAll(".preset-pill");
  const targetRoleInput = document.getElementById("target_role");
  const jdTextarea = document.getElementById("job_description");
  const pasteSampleBtn = document.getElementById("btn-paste-sample");

  presetPills.forEach(pill => {
    pill.addEventListener("click", () => {
      const role = pill.getAttribute("data-role");
      const jd = pill.getAttribute("data-jd");
      if (role && targetRoleInput) targetRoleInput.value = role;
      if (jd && jdTextarea) jdTextarea.value = jd;
    });
  });

  if (pasteSampleBtn && jdTextarea) {
    pasteSampleBtn.addEventListener("click", () => {
      jdTextarea.value = `Senior Backend Engineer Responsibilities:
- Architect, build, and optimize high-throughput distributed microservices in Python (FastAPI/asyncio) and Go.
- Scale low-latency transactional PostgreSQL databases and Redis caching layers for 10M+ daily events.
- Implement robust rate-limiting, gRPC communication protocols, and message queues (Kafka / RabbitMQ).
- Drive cloud-native containerized deployments on AWS with Docker and Kubernetes.
- Partner with product and engineering teams to establish resilient system architectures and CI/CD pipelines.`;
    });
  }
}

// -------------------------------------------------------------
// Core Tailor Form Submission
// -------------------------------------------------------------
function initTailorForm() {
  const form = document.getElementById("tailor-form");
  if (!form) return;

  const btnSubmit = document.getElementById("btn-submit");
  const btnSpinner = document.getElementById("btn-spinner");
  const btnText = btnSubmit.querySelector(".btn-text");

  form.addEventListener("submit", async (e) => {
    e.preventDefault();

    const target_role = document.getElementById("target_role").value.trim();
    const job_description = document.getElementById("job_description").value.trim();
    const export_pdf = document.getElementById("export_pdf").checked;

    if (!target_role) {
      showToast("Please enter a target job role.", true);
      return;
    }

    // Set loading state
    btnSubmit.disabled = true;
    btnSpinner.style.display = "inline-block";
    btnText.textContent = "Analyzing Role & Tailoring Resume...";

    try {
      const response = await fetch("/api/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          target_role,
          job_description,
          export_pdf
        })
      });

      if (!response.ok) {
        const err = await response.json();
        throw new Error(err.detail || "Resume generation failed.");
      }

      const data = await response.json();
      renderBreakdown(data);
      showToast("Resume generated successfully!");
      refreshRunsTable();
    } catch (err) {
      console.error(err);
      showToast(`Error: ${err.message}`, true);
    } finally {
      btnSubmit.disabled = false;
      btnSpinner.style.display = "none";
      btnText.textContent = "Tailor Resume & Generate Breakdown";
    }
  });
}

// -------------------------------------------------------------
// Render Companion Breakdown
// -------------------------------------------------------------
function renderBreakdown(data) {
  const emptyState = document.getElementById("empty-state");
  const breakdownContent = document.getElementById("breakdown-content");

  if (emptyState) emptyState.style.display = "none";
  if (breakdownContent) breakdownContent.style.display = "block";

  // Header
  document.getElementById("res-run-id").textContent = data.run_id;
  document.getElementById("res-target-role").textContent = data.target_role;
  document.getElementById("res-timestamp").textContent = new Date(data.created_at).toLocaleString();

  // Downloads
  const btnDocx = document.getElementById("btn-download-docx");
  const btnPdf = document.getElementById("btn-download-pdf");

  btnDocx.href = data.docx_download_url;

  const pdfWarningBanner = document.getElementById("pdf-warning-banner");
  const pdfWarningText = document.getElementById("pdf-warning-text");

  if (data.pdf_download_url && data.pdf_path) {
    btnPdf.href = data.pdf_download_url;
    btnPdf.classList.remove("disabled");
    btnPdf.removeAttribute("title");
    pdfWarningBanner.style.display = "none";
  } else {
    btnPdf.classList.add("disabled");
    btnPdf.href = "#";
    btnPdf.title = data.pdf_warning || "PDF conversion unavailable.";
    pdfWarningBanner.style.display = "flex";
    pdfWarningText.textContent = data.pdf_warning || "PDF conversion requires Microsoft Word or LibreOffice. Your native Word resume (.docx) is ready.";
  }

  // 1. Included Projects
  const projectsList = document.getElementById("included-projects-list");
  projectsList.innerHTML = "";
  document.getElementById("meta-projects-count").textContent = `${data.included_projects.length} Projects Selected`;

  data.included_projects.forEach(proj => {
    const card = document.createElement("div");
    card.className = `project-card ${proj.is_generated ? "is-generated" : "is-existing"}`;

    const techTags = proj.tech_stack.map(t => `<span class="tech-tag">${escapeHtml(t)}</span>`).join("");
    const bullets = proj.bullets.map(b => `<li>${escapeHtml(b)}</li>`).join("");

    card.innerHTML = `
      <div class="proj-top">
        <h4>${escapeHtml(proj.title)}</h4>
        <span class="badge ${proj.is_generated ? 'badge-warning' : 'badge-primary'}">
          ${proj.is_generated ? 'Generated Blueprint' : 'Existing Project'}
        </span>
      </div>
      <div class="proj-domain">${escapeHtml(proj.domain)}</div>
      <div class="proj-fit-rationale"><strong>Fit Rationale:</strong> ${escapeHtml(proj.fit_rationale || 'High relevance to role requirements.')}</div>
      <div class="tags-container">${techTags}</div>
      <ul class="bullet-list">${bullets}</ul>
    `;
    projectsList.appendChild(card);
  });

  // 2. Added / Identified Skills
  const skillsList = document.getElementById("added-skills-list");
  skillsList.innerHTML = "";
  document.getElementById("meta-skills-count").textContent = `${data.added_skills.length} Skills Identified`;

  if (data.added_skills.length === 0) {
    skillsList.innerHTML = `<p style="font-size:0.85rem; color:#64748B;">All core and recommended skills are already well-represented in your master profile!</p>`;
  } else {
    data.added_skills.forEach(skill => {
      const card = document.createElement("div");
      card.className = "skill-card";
      card.innerHTML = `
        <div class="skill-card-top">
          <strong>${escapeHtml(skill.name)}</strong>
          <span class="badge ${skill.priority === 'Critical' ? 'badge-danger' : 'badge-warning'}">
            ${escapeHtml(skill.priority)}
          </span>
        </div>
        <div class="skill-card-cat">${escapeHtml(skill.category)}</div>
        <div class="skill-card-notes"><strong>Reason:</strong> ${escapeHtml(skill.reason)}</div>
        <div class="skill-card-notes"><strong>Prep:</strong> ${escapeHtml(skill.prep_notes)}</div>
      `;
      skillsList.appendChild(card);
    });
  }

  // 3. Extracted Requirements
  const req = data.extracted_requirements;
  renderTags("req-core-skills", req.core_skills);
  renderTags("req-nice-skills", req.nice_to_have_skills);
  renderTags("req-domain-keywords", req.domain_keywords);

  const respList = document.getElementById("req-responsibilities");
  respList.innerHTML = req.key_responsibilities.map(r => `<li>${escapeHtml(r)}</li>`).join("");
}

function renderTags(elementId, items) {
  const container = document.getElementById(elementId);
  if (!container) return;
  if (!items || items.length === 0) {
    container.innerHTML = `<span class="text-muted" style="font-size:0.75rem;">None specified</span>`;
    return;
  }
  container.innerHTML = items.map(item => `<span class="tech-tag">${escapeHtml(item)}</span>`).join("");
}

// -------------------------------------------------------------
// Candidate Profile Form
// -------------------------------------------------------------
function initProfileForm() {
  const form = document.getElementById("profile-form");
  if (!form) return;

  form.addEventListener("submit", async (e) => {
    e.preventDefault();

    let educationData = [];
    try {
      const rawEdu = document.getElementById("prof_education_json").value.trim();
      educationData = rawEdu ? JSON.parse(rawEdu) : [];
    } catch (err) {
      showToast("Invalid JSON in Education field. Please verify format.", true);
      return;
    }

    const payload = {
      full_name: document.getElementById("prof_full_name").value.trim(),
      email: document.getElementById("prof_email").value.trim(),
      phone: document.getElementById("prof_phone").value.trim(),
      location: document.getElementById("prof_location").value.trim(),
      linkedin_url: document.getElementById("prof_linkedin").value.trim(),
      github_url: document.getElementById("prof_github").value.trim(),
      base_summary: document.getElementById("prof_base_summary").value.trim(),
      education: educationData
    };

    try {
      const res = await fetch("/api/profile", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });
      if (!res.ok) throw new Error("Failed to update profile.");
      showToast("Candidate profile saved successfully!");
    } catch (err) {
      showToast(err.message, true);
    }
  });
}

// -------------------------------------------------------------
// Modals & Project/Skill CRUD
// -------------------------------------------------------------
function initModals() {
  const btnOpenProject = document.getElementById("btn-open-add-project");
  const btnOpenSkill = document.getElementById("btn-open-add-skill");

  if (btnOpenProject) {
    btnOpenProject.addEventListener("click", () => {
      document.getElementById("modal-project").style.display = "flex";
    });
  }

  if (btnOpenSkill) {
    btnOpenSkill.addEventListener("click", () => {
      document.getElementById("modal-skill").style.display = "flex";
    });
  }

  // Add project form
  const addProjectForm = document.getElementById("add-project-form");
  if (addProjectForm) {
    addProjectForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const techStack = document.getElementById("m_proj_tech").value.split(",").map(s => s.trim()).filter(Boolean);
      const bullets = document.getElementById("m_proj_bullets").value.split("\n").map(s => s.trim()).filter(Boolean);

      const payload = {
        title: document.getElementById("m_proj_title").value.trim(),
        domain: document.getElementById("m_proj_domain").value.trim(),
        tech_stack: techStack,
        summary: document.getElementById("m_proj_summary").value.trim(),
        bullets: bullets,
        is_generated: false
      };

      try {
        const res = await fetch("/api/projects", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload)
        });
        if (!res.ok) throw new Error("Failed to create project.");
        showToast("New project added to library!");
        closeModals();
        setTimeout(() => window.location.reload(), 600);
      } catch (err) {
        showToast(err.message, true);
      }
    });
  }

  // Add skill form
  const addSkillForm = document.getElementById("add-skill-form");
  if (addSkillForm) {
    addSkillForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const payload = {
        name: document.getElementById("m_skill_name").value.trim(),
        category: document.getElementById("m_skill_category").value.trim(),
        proficiency_level: document.getElementById("m_skill_prof").value
      };

      try {
        const res = await fetch("/api/skills", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload)
        });
        if (!res.ok) throw new Error("Failed to create skill.");
        showToast("New skill added to database!");
        closeModals();
        setTimeout(() => window.location.reload(), 600);
      } catch (err) {
        showToast(err.message, true);
      }
    });
  }
}

function closeModals() {
  document.getElementById("modal-project").style.display = "none";
  document.getElementById("modal-skill").style.display = "none";
}

// Global delete functions
async function deleteProject(id) {
  if (!confirm(`Are you sure you want to delete project #${id}?`)) return;
  try {
    const res = await fetch(`/api/projects/${id}`, { method: "DELETE" });
    if (!res.ok) throw new Error("Failed to delete project.");
    showToast("Project deleted.");
    setTimeout(() => window.location.reload(), 500);
  } catch (err) {
    showToast(err.message, true);
  }
}

async function deleteSkill(id) {
  if (!confirm(`Are you sure you want to delete skill #${id}?`)) return;
  try {
    const res = await fetch(`/api/skills/${id}`, { method: "DELETE" });
    if (!res.ok) throw new Error("Failed to delete skill.");
    showToast("Skill deleted.");
    setTimeout(() => window.location.reload(), 500);
  } catch (err) {
    showToast(err.message, true);
  }
}

// Refresh runs table
async function refreshRunsTable() {
  try {
    const res = await fetch("/api/runs");
    if (!res.ok) return;
    const runs = await res.json();
    const tbody = document.getElementById("runs-table-body");
    if (!tbody) return;

    tbody.innerHTML = runs.map(r => `
      <tr>
        <td>#${r.id}</td>
        <td><strong>${escapeHtml(r.target_role)}</strong></td>
        <td>${r.created_at.substring(0, 19)}</td>
        <td>${r.selected_project_ids.length} selected</td>
        <td>${r.added_skills.length} added</td>
        <td class="download-cell">
          <a href="/api/download/${r.id}/docx" class="text-btn" download>DOCX</a>
          ${r.pdf_path ? `<a href="/api/download/${r.id}/pdf" class="text-btn red-btn" download>PDF</a>` : `<span class="text-muted">No PDF</span>`}
        </td>
      </tr>
    `).join("");
  } catch (err) {
    console.error("Failed to refresh runs table", err);
  }
}

function escapeHtml(str) {
  if (!str) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}
