function excerpt(text, terms) {
  const lower = text.toLowerCase();
  const positions = terms.map((term) => lower.indexOf(term)).filter((position) => position >= 0);
  const start = Math.max(0, (positions.length ? Math.min(...positions) : 0) - 45);
  const end = Math.min(text.length, start + 160);
  return `${start ? "…" : ""}${text.slice(start, end)}${end < text.length ? "…" : ""}`;
}

export function searchPortal(query, certifications, guideIndex, loadedData) {
  const terms = query.toLowerCase().trim().split(/\s+/).filter(Boolean);
  if (!terms.length) return [];
  const matches = (text) => terms.every((term) => text.toLowerCase().includes(term));
  const results = [];

  certifications.filter((cert) => cert.contentAvailable).forEach((cert) => {
    if (matches(`${cert.code} ${cert.name}`)) {
      results.push({ type: "guide", certId: cert.id, title: cert.name, text: "Open the complete study guide", rank: 0 });
    }
    (guideIndex[cert.id] || []).forEach((entry) => {
      const headings = `${entry.section} ${entry.title}`;
      if (!matches(`${headings} ${entry.text}`)) return;
      results.push({
        type: "guide", certId: cert.id, anchor: entry.id, title: entry.title,
        section: entry.section, text: excerpt(entry.text, terms), rank: matches(headings) ? 1 : 2
      });
    });
    (loadedData[cert.id]?.questions?.questions || []).forEach((question) => {
      if (!matches(`${question.topic} ${question.question}`)) return;
      results.push({
        type: "question", certId: cert.id, questionId: question.id, title: question.topic,
        text: excerpt(question.question, terms), rank: 3
      });
    });
  });
  return results.sort((a, b) => a.rank - b.rank);
}
