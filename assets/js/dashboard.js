import { escapeHtml, renderUpdatedDate } from "./study.js";

export function renderDashboard(certifications, chapters, questions, state, exam) {
  const attempted = state.results.reduce((total, result) => total + result.total, 0);
  const average = state.results.length
    ? Math.round(state.results.reduce((total, result) => total + result.percentage, 0) / state.results.length)
    : 0;
  const completed = state.completedChapters.length;
  
  // Find current certification being studied
  const currentCert = certifications.find(c => c.id === exam?.certificationId);
  const certName = currentCert ? `${currentCert.code} - ${currentCert.name}` : 'Current Certification';
  
  return `
    <section class="dashboard-hero">
      <div><p class="eyebrow">Your learning workspace</p><h1>Learn with focus.<br>Prepare with confidence.</h1><p>Study guides, practice tests, timed mock examinations and quick revision for Adobe certification exams.</p><button class="button primary" data-view="study">Continue studying <span aria-hidden="true">→</span></button></div>
    </section>
    <div class="disclaimer-section">
      <h3>📋 Educational Disclaimer</h3>
      <p>This study material is based on personal learning and preparation for Adobe certification examinations. It is an independent study resource and is not official Adobe training or examination content. Practice questions are independently created for learning and self-assessment and do not represent actual Adobe exam questions. I strongly recommend referring to the latest official Adobe exam guides and Adobe Experience League documentation as your primary study references. This project is not affiliated with or endorsed by Adobe Inc.</p>
    </div>
    <section class="author-section" aria-labelledby="author-heading">
      <div>
        <p class="eyebrow">About the author</p>
        <h2 id="author-heading">Created by Sainath Revankar</h2>
        <p>This independent study portal is created and maintained by Sainath Revankar to share learning resources and certification preparation materials.</p>
      </div>
      <a class="button primary" href="https://revankars.github.io/sainath-revankar-journal/certifications.html" target="_blank" rel="noopener noreferrer">Visit my portfolio <span aria-hidden="true">↗</span></a>
    </section>
    <div class="section-title"><h2>Your certification tracks</h2><span>${certifications.length} learning paths</span></div>
    <div class="course-grid" id="course-grid">${certifications.map((cert) => {
      const current = cert.id === exam?.certificationId;
      return `<article class="course-card" data-cert-id="${cert.id}">
        <div class="course-card-header">
          <div class="course-top"><span class="course-initial" title="Certification icon">${cert.icon || 'A'}</span><span class="badge ${cert.contentAvailable ? "ready" : ""}">${cert.contentAvailable ? "Study ready" : "Awaiting materials"}</span></div>
          <h3>${escapeHtml(cert.name)}</h3><p class="exam-code">${escapeHtml(cert.code)}</p>
        </div>
        <p class="course-description">${escapeHtml(cert.description)}</p>
        ${cert.contentNotice ? `<p class="callout">${escapeHtml(cert.contentNotice)}</p>` : ""}
        <p class="content-dates">${renderUpdatedDate("Study updated", cert.studyUpdated)}<br>${renderUpdatedDate("Practice updated", cert.practiceUpdated)}</p>
        <div class="course-meta"><span><strong>${cert.studyChapters ?? "—"}</strong> guide ${cert.studyChapters === 1 ? "section" : "sections"}</span><span><strong>${cert.questionCount ?? "—"}</strong> questions</span></div>
        <details class="course-sections"><summary>Guide sections</summary><ol>${(cert.studySections || []).map((section) => `<li>${escapeHtml(section.title)}</li>`).join("")}</ol></details>
        <button class="button primary" data-action="${current ? "open-study" : (cert.contentAvailable ? "load-certification" : "course-unavailable")}" data-cert-id="${cert.id}">${current ? "Study Material" : (cert.contentAvailable ? "Study Material" : "Content not added yet")}</button>
        ${cert.officialLinks ? `<div class="official-links">
          <p>Official Resources</p>
          <ul>
            ${cert.officialLinks.examDetails ? `<li><a href="${escapeHtml(cert.officialLinks.examDetails)}" target="_blank" rel="noopener noreferrer">📄 Exam Details & Objectives</a></li>` : ''}
            ${cert.officialLinks.examPrepGuide ? `<li><a href="${escapeHtml(cert.officialLinks.examPrepGuide)}" target="_blank" rel="noopener noreferrer">📚 Exam Prep Guide</a></li>` : ''}
            ${cert.officialLinks.overview ? `<li><a href="${escapeHtml(cert.officialLinks.overview)}" target="_blank" rel="noopener noreferrer">🎓 Certification Overview</a></li>` : ''}
            ${cert.officialLinks.certificationPortal ? `<li><a href="${escapeHtml(cert.officialLinks.certificationPortal)}" target="_blank" rel="noopener noreferrer">🌐 Certification Portal</a></li>` : ''}
            ${cert.officialLinks.practiceTest ? `<li><a href="${escapeHtml(cert.officialLinks.practiceTest)}" target="_blank" rel="noopener noreferrer">✏️ Practice Test</a></li>` : ''}
          </ul>
        </div>` : ''}
      </article>`;
    }).join("")}</div>
    <div class="two-column">
      <section><div class="section-title"><h2>Exam domain weighting</h2><span>${escapeHtml(certName)} · verify current objectives</span></div><div class="panel">${exam?.domains?.filter((domain) => typeof domain.weight === "number").map((domain) => `<div class="domain-row"><span>${escapeHtml(domain.name)}</span><div class="progress-track"><span style="width:${domain.weight}%"></span></div><strong>${domain.weight}%</strong></div>`).join("") || "<p>Domain weights are not configured for this certification.</p>"}</div></section>
    </div>`;
}

