import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { runInNewContext } from "node:vm";
import { renderDashboard } from "../assets/js/dashboard.js";
import { buildResult, createQuizSession, renderQuiz, renderResult, setAnswer, submitCurrentAnswer } from "../assets/js/quiz.js";
import { searchPortal } from "../assets/js/search.js";
import { escapeHtml } from "../assets/js/study.js";
import { renderStudyMaterialSelection } from "../assets/js/study-selection.js";
import { renderPracticeTestsSelection } from "../assets/js/practice-tests.js";
import { renderMockTestsSelection } from "../assets/js/mock-tests.js";
import { renderQuickRevisionSelection, renderQuickRevisionSummary } from "../assets/js/quick-revision.js";

test("direct guide navigation is available without duplicating portal frame controls", () => {
  const source = readFileSync(new URL("../assets/js/guide-navigation.js", import.meta.url), "utf8");
  const toolbarFor = (embedded) => {
    const self = {};
    let toolbar;
    const document = {
      addEventListener: (_, callback) => callback(),
      createElement: () => ({}),
      body: { prepend: (element) => { toolbar = element; } }
    };
    runInNewContext(source, { document, window: { self, top: embedded ? {} : self } });
    return toolbar;
  };
  const toolbar = toolbarFor(false);
  assert.match(toolbar.innerHTML, /href="index\.html"/);
  assert.match(toolbar.innerHTML, /action="index\.html" method="get"/);
  assert.match(toolbar.innerHTML, /name="q"/);
  assert.equal(toolbarFor(true), undefined);

  const certs = JSON.parse(readFileSync(new URL("../data/certifications.json", import.meta.url)));
  for (const cert of certs) {
    const guide = readFileSync(new URL(`../Complete_Study_Guide_${cert.code}.html`, import.meta.url), "utf8");
    assert.match(guide, /src="assets\/js\/guide-navigation\.js"/, cert.code);
    assert.match(guide, /href="assets\/css\/guide-theme\.css\?v=20261216-navigation"/, cert.code);
  }
});

test("dashboard uses guide section counts and titles instead of legacy chapters", () => {
  const cert = {
    id: "sample", code: "EXAM", name: "Sample", description: "", contentAvailable: true,
    studyChapters: 2, questionCount: 1,
    studySections: [{ title: "First section" }, { title: "Second section" }]
  };
  const html = renderDashboard([cert], { chapters: [{ id: "old" }] }, { questions: [] },
    { results: [], completedChapters: [] }, { certificationId: "sample", domains: [{ name: "Unknown" }] });
  assert.match(html, /<strong>2<\/strong> guide sections/);
  assert.match(html, /First section/);
  assert.match(html, /Second section/);
  assert.doesNotMatch(html, /undefined%/);
});

test("results do not invent a passing threshold when it is missing", () => {
  const question = {
    id: "q1", type: "single", question: "Question", topic: "Topic",
    options: [{ id: "a", text: "Answer" }], correctAnswers: ["a"], explanation: "Explanation"
  };
  const session = createQuizSession([question]);
  setAnswer(session, "a");
  const noThreshold = { domains: [] };
  const result = buildResult(session, noThreshold);
  assert.equal(result.passed, null);
  assert.match(renderResult(result, noThreshold), /No practice passing threshold is configured/);
  assert.doesNotMatch(renderResult(result, noThreshold), /NaN/);

  const configured = buildResult(session, { domains: [], passingThreshold: 0.62 });
  assert.equal(configured.passed, true);
  assert.equal(configured.threshold, 0.62);
});

test("correct practice answers reveal feedback after the full selection", () => {
  const question = {
    id: "q", type: "multi", question: "Question", topic: "Topic",
    options: [{ id: "opt-a", text: "A" }, { id: "opt-b", text: "B" }, { id: "opt-c", text: "C" }],
    correctAnswers: ["opt-a", "opt-b"], explanation: "Why the answers are correct."
  };
  const session = createQuizSession([question]);
  setAnswer(session, "opt-a");
  assert.doesNotMatch(renderQuiz(session), /Why the answers are correct/);
  setAnswer(session, "opt-b");
  assert.match(renderQuiz(session), /Why the answers are correct/);
  assert.match(renderQuiz(session), /quiz-feedback correct/);

  const incorrect = createQuizSession([question]);
  setAnswer(incorrect, "opt-c");
  assert.doesNotMatch(renderQuiz(incorrect), /quiz-feedback/);
  submitCurrentAnswer(incorrect);
  assert.match(renderQuiz(incorrect), /quiz-feedback incorrect/);

  const exam = createQuizSession([question], { mode: "exam", kind: "mock" });
  setAnswer(exam, "opt-a");
  setAnswer(exam, "opt-b");
  assert.doesNotMatch(renderQuiz(exam), /Why the answers are correct/);
  assert.equal(Object.keys(exam.feedback).length, 0);
});

test("Analytics practice choices include the restored source answers", () => {
  const { questions } = JSON.parse(readFileSync(new URL("../data/ad0-e207/questions.json", import.meta.url)));
  assert.ok(questions.every((question) => question.options.every((option) => option.text !== "[Missing option]")));
  assert.equal(questions[0].options[3].text, "The purchase is de-duplicated for 13 months only.");
  assert.equal(questions[32].options[1].text, "The event's Unique Event Recording set to Use Event ID.");
});

test("every indexed guide section and topic has a matching guide anchor", () => {
  const certifications = JSON.parse(readFileSync(new URL("../data/certifications.json", import.meta.url)));
  for (const cert of certifications) {
    const guide = readFileSync(new URL(`../Complete_Study_Guide_${cert.code}.html`, import.meta.url), "utf8");
    assert.equal(cert.studyChapters, cert.studySections.length, cert.code);
    assert.equal(cert.studyTopics, cert.studySections.reduce((sum, section) => sum + section.topics.length, 0), cert.code);
    for (const section of cert.studySections) {
      for (const item of [section, ...section.topics]) {
        assert.ok(guide.includes(`id="${item.id}"`), `${cert.code}: ${item.id}`);
      }
    }
  }
});

test("search covers guide text and questions across certifications", () => {
  const certs = JSON.parse(readFileSync(new URL("../data/certifications.json", import.meta.url)));
  const index = JSON.parse(readFileSync(new URL("../data/guide-search.json", import.meta.url)));
  const questionData = { "ad0-e613": { questions: { questions: [
    { id: "sample", topic: "Account journeys", question: "How do journey authors build buying groups?" }
  ] } } };
  const journey = searchPortal("  JoUrNeY  ", certs, index, questionData);
  assert.ok(journey.some((result) => result.certId === "ad0-e613" && result.type === "guide" && !result.anchor));
  assert.ok(journey.some((result) => result.certId === "ad0-e606" && result.type === "guide" && result.anchor));
  assert.ok(journey.some((result) => result.certId === "ad0-e613" && result.questionId === "sample"));
  const bodyOnly = searchPortal("over-stitch profiles", certs, index, {});
  assert.ok(bodyOnly.some((result) => result.certId === "ad0-e605" && result.anchor === "keys"));
  assert.deepEqual(searchPortal("  ", certs, index, questionData), []);
});

test("search entries link to real guide anchors", () => {
  const certs = JSON.parse(readFileSync(new URL("../data/certifications.json", import.meta.url)));
  const index = JSON.parse(readFileSync(new URL("../data/guide-search.json", import.meta.url)));
  for (const cert of certs) {
    const guide = readFileSync(new URL(`../Complete_Study_Guide_${cert.code}.html`, import.meta.url), "utf8");
    assert.ok(index[cert.id].length, cert.code);
    const anchors = new Set(index[cert.id].map((entry) => entry.id));
    for (const section of cert.studySections) {
      for (const item of [section, ...section.topics]) {
        assert.ok(anchors.has(item.id), `${cert.code}: missing search entry ${item.id}`);
      }
    }
    for (const entry of index[cert.id]) {
      assert.ok(guide.includes(`id="${entry.id}"`), `${cert.code}: ${entry.id}`);
    }
  }
});

test("all updated AJO B2B questions retain supplied answers and explanations", () => {
  const source = readFileSync(new URL("../original-sources/AD4-E613_AJO_B2B_Practice_Exam.html", import.meta.url), "utf8");
  const qdata = source.match(/<script id="qdata" type="application\/json">([\s\S]*?)<\/script>/);
  assert.ok(qdata, "explained question data is present");
  const rows = JSON.parse(qdata[1]);
  const originalSource = readFileSync(new URL("../original-sources/AJO-B2B-Practice-Test-from-PDF.html", import.meta.url), "utf8");
  const originalArray = originalSource.match(/const Q=(\[[\s\S]*?\n\]);/);
  assert.ok(originalArray, "original PDF question array is present");
  const originalRows = JSON.parse(originalArray[1].replace(/`((?:\\.|[^`])*)`/g, (_, value) =>
    JSON.stringify(JSON.parse(`"${value.replace(/"/g, '\\"')}"`))));
  const bank = JSON.parse(readFileSync(new URL("../data/ad0-e613/questions.json", import.meta.url))).questions;
  const exam = JSON.parse(readFileSync(new URL("../data/ad0-e613/exam.json", import.meta.url)));
  const imported = bank.filter((question) => question.id.startsWith("ad0-e613-pdf-"));
  const certifications = JSON.parse(readFileSync(new URL("../data/certifications.json", import.meta.url)));
  const certification = certifications.find((item) => item.id === "ad0-e613");
  assert.equal(bank.length, 100);
  assert.equal(certification.questionCount, bank.length);
  assert.equal(imported.length, 50);
  assert.equal(new Set(bank.map((question) => question.id)).size, bank.length);
  for (const kind of ["practice", "mock"]) {
    const session = createQuizSession(bank, { kind, mode: kind === "mock" ? "exam" : "learning" });
    assert.equal(session.questions.length, bank.length);
    assert.equal(session.questions.filter((question) => question.id.startsWith("ad0-e613-pdf-")).length, 50);
  }
  const questionKey = (text) => text.replace(/[^\p{L}\p{N}]/gu, "").toLowerCase();
  const importedByStem = new Map(imported.map((question) => [questionKey(question.question), question]));
  const originalByStem = new Map(originalRows.map((item) => [questionKey(item[1]), item]));
  assert.equal(importedByStem.size, 50);
  for (const row of rows) {
    const question = importedByStem.get(questionKey(row.q));
    const original = originalByStem.get(questionKey(row.q));
    assert.ok(question, `imported question ${row.n}`);
    assert.ok(original, `original domain metadata for question ${row.n}`);
    const [domain, , , , verification] = original;
    assert.equal(question.question, row.q);
    assert.deepEqual(question.options.map((option) => option.text), row.o);
    assert.deepEqual(question.correctAnswers, row.a.map((answer) => `opt-${"abcdefghijklmnopqrstuvwxyz"[answer]}`));
    assert.equal(question.domainId, exam.domains[domain].id);
    assert.equal(question.type, row.a.length > 1 ? "multi" : "single");
    assert.equal(question.explanation, row.e);
    assert.equal(question.explanationSource, "AD4-E613_AJO_B2B_Practice_Exam.html");
    assert.equal(question.verification, verification);
    const session = createQuizSession([question]);
    question.correctAnswers.forEach((answer) => setAnswer(session, answer));
    assert.ok(submitCurrentAnswer(session));
    const result = buildResult(session, exam);
    assert.equal(result.correct, 1, question.id);
    if (verification) assert.ok(renderResult(result, exam).includes(escapeHtml(verification)));
  }
  const multi = imported.find((question) => question.type === "multi");
  const incomplete = createQuizSession([multi], { mode: "exam", kind: "mock" });
  setAnswer(incomplete, multi.correctAnswers[0]);
  assert.equal(buildResult(incomplete, exam).correct, 0);
});

test("all practice banks provide substantive feedback for correct answers", () => {
  const certs = JSON.parse(readFileSync(new URL("../data/certifications.json", import.meta.url)));
  const overrides = JSON.parse(readFileSync(new URL("../data/practice-explanations.json", import.meta.url)));
  const seen = new Set();
  for (const cert of certs.filter((item) => item.contentAvailable)) {
    const questions = JSON.parse(readFileSync(new URL(`../${cert.questionsFile}`, import.meta.url))).questions;
    for (const question of questions) {
      assert.ok(question.explanation?.trim(), question.id);
      assert.doesNotMatch(question.explanation, /^(See study guide section on|No explanation was provided|Answer key taken from the supplied PDF-derived test\. The source gives no rationale)/, question.id);
      if (overrides[question.id]) {
        assert.equal(question.explanation, overrides[question.id], question.id);
        seen.add(question.id);
      }
      const session = createQuizSession([question]);
      question.correctAnswers.forEach((answer) => setAnswer(session, answer));
      assert.ok(renderQuiz(session).includes(escapeHtml(question.explanation)), question.id);
    }
  }
  assert.equal(seen.size, Object.keys(overrides).length);
});

test("CJA practice and mock sessions score all supplied questions and support search", () => {
  const certs = JSON.parse(readFileSync(new URL("../data/certifications.json", import.meta.url)));
  const index = JSON.parse(readFileSync(new URL("../data/guide-search.json", import.meta.url)));
  const questions = JSON.parse(readFileSync(new URL("../data/ad0-e604/questions.json", import.meta.url))).questions;
  const exam = JSON.parse(readFileSync(new URL("../data/ad0-e604/exam.json", import.meta.url)));
  const cert = certs.find((item) => item.id === "ad0-e604");
  assert.equal(questions.length, 102);
  assert.equal(cert.questionCount, questions.length);
  assert.equal(new Set(questions.map((question) => question.id)).size, questions.length);
  for (const kind of ["practice", "mock"]) {
    const session = createQuizSession(questions, { kind, mode: kind === "mock" ? "exam" : "learning" });
    for (let i = 0; i < session.questions.length; i++) {
      session.index = i;
      const question = session.questions[i];
      question.correctAnswers.forEach((answer) => setAnswer(session, answer));
      assert.ok(submitCurrentAnswer(session), question.id);
    }
    const result = buildResult(session, exam);
    assert.equal(result.correct, 102);
    assert.equal(result.percentage, 100);
    assert.equal(result.domainScores.reduce((total, domain) => total + domain.total, 0), 102);
  }
  const results = searchPortal("persistent ID coverage", certs, index,
    { "ad0-e604": { questions: { questions } } });
  assert.ok(results.some((result) => result.certId === "ad0-e604" && result.type === "guide"));
  assert.ok(results.some((result) => result.certId === "ad0-e604" && result.questionId));
});

test("CJA professional practice and mock sessions score both question sets", () => {
  const certs = JSON.parse(readFileSync(new URL("../data/certifications.json", import.meta.url)));
  const questions = JSON.parse(readFileSync(new URL("../data/ad0-e610/questions.json", import.meta.url))).questions;
  const exam = JSON.parse(readFileSync(new URL("../data/ad0-e610/exam.json", import.meta.url)));
  const cert = certs.find((item) => item.id === "ad0-e610");
  const supplied = questions.filter((question) => question.id.startsWith("ad0-e610-supplied-"));
  assert.equal(questions.length, 100);
  assert.equal(cert.questionCount, 100);
  assert.equal(cert.practiceNotice, undefined);
  assert.equal(supplied.length, 50);
  assert.equal(new Set(questions.map((question) => question.id)).size, 100);
  assert.equal(supplied.filter((question) => question.type === "multi").length, 7);
  for (const kind of ["practice", "mock"]) {
    const session = createQuizSession(questions, { kind, mode: kind === "mock" ? "exam" : "learning" });
    for (let i = 0; i < session.questions.length; i++) {
      session.index = i;
      session.questions[i].correctAnswers.forEach((answer) => setAnswer(session, answer));
      assert.ok(submitCurrentAnswer(session));
    }
    const result = buildResult(session, exam);
    assert.equal(result.correct, 100);
    assert.equal(result.domainScores.reduce((total, domain) => total + domain.total, 0), 100);
    assert.match(renderResult(result, exam), /PDF answer key was hidden/);
  }
  const multi = supplied.find((question) => question.type === "multi");
  const incomplete = createQuizSession([multi]);
  setAnswer(incomplete, multi.correctAnswers[0]);
  assert.equal(buildResult(incomplete, exam).correct, 0);
  const results = searchPortal(supplied[0].question, certs, {}, { [cert.id]: { questions: { questions } } });
  assert.ok(results.some((result) => result.questionId === supplied[0].id));
});

test("content dates distinguish study and practice updates", () => {
  const certs = JSON.parse(readFileSync(new URL("../data/certifications.json", import.meta.url)));
  const cert = certs.find((item) => item.id === "ad0-e610");
  const dashboard = renderDashboard([cert], { chapters: [] }, { questions: [] },
    { results: [], completedChapters: [] }, { certificationId: cert.id, domains: [] });
  assert.equal((dashboard.match(/class="date-badge"/g) || []).length, 2);
  assert.equal((dashboard.match(/class="date-badge-icon"[^>]*aria-hidden="true"/g) || []).length, 2);
  assert.match(dashboard, /Study updated: <time datetime="2026-12-16">2026-12-16<\/time>/);
  assert.match(dashboard, /Practice updated: <time datetime="2026-12-19">2026-12-19<\/time>/);
  assert.match(renderStudyMaterialSelection([cert]), /Study updated: <time datetime="2026-12-16"/);
  assert.match(renderPracticeTestsSelection([cert]), /Practice updated: <time datetime="2026-12-19"/);
  assert.match(renderMockTestsSelection([cert]), /Practice updated: <time datetime="2026-12-19"/);
  const unknown = { ...cert, studyUpdated: undefined, practiceUpdated: undefined };
  assert.match(renderStudyMaterialSelection([unknown]), /Study updated: Not recorded/);
  assert.match(renderPracticeTestsSelection([unknown]), /Practice updated: Not recorded/);
});

test("CX Coworker track supports practice, mock, revision and search", () => {
  const certs = JSON.parse(readFileSync(new URL("../data/certifications.json", import.meta.url)));
  const index = JSON.parse(readFileSync(new URL("../data/guide-search.json", import.meta.url)));
  const questions = JSON.parse(readFileSync(new URL("../data/ad2-e905/questions.json", import.meta.url))).questions;
  const exam = JSON.parse(readFileSync(new URL("../data/ad2-e905/exam.json", import.meta.url)));
  const revision = JSON.parse(readFileSync(new URL("../data/ad2-e905/quick-revision.json", import.meta.url)));
  const cert = certs.find((item) => item.id === "ad2-e905");
  assert.equal(questions.length, 30);
  assert.equal(cert.questionCount, 30);
  assert.equal(revision.parts.length, 5);
  for (const kind of ["practice", "mock"]) {
    const session = createQuizSession(questions, { kind, mode: kind === "mock" ? "exam" : "learning" });
    for (let i = 0; i < session.questions.length; i++) {
      session.index = i;
      setAnswer(session, session.questions[i].correctAnswers[0]);
      assert.ok(submitCurrentAnswer(session));
    }
    const result = buildResult(session, exam);
    assert.equal(result.correct, 30);
    assert.equal(result.threshold, null);
    assert.equal(result.domainScores.length, 5);
    assert.equal(result.domainScores.reduce((total, domain) => total + domain.total, 0), 30);
  }
  const results = searchPortal("Localization Profile", certs, index,
    { "ad2-e905": { questions: { questions } } });
  assert.ok(results.some((result) => result.certId === cert.id && result.type === "guide" && result.anchor));
  assert.ok(results.some((result) => result.certId === cert.id && result.questionId));
  assert.match(renderStudyMaterialSelection([cert]), /AD2-E905/);
  assert.match(renderPracticeTestsSelection([cert]), /AD2-E905/);
  assert.match(renderMockTestsSelection([cert]), /AD2-E905/);
  assert.match(renderQuickRevisionSelection([cert], { [cert.id]: revision }), /AD2-E905/);
});

test("CJA dashboard displays all four official resources", () => {
  const certs = JSON.parse(readFileSync(new URL("../data/certifications.json", import.meta.url)));
  const cert = certs.find((item) => item.id === "ad0-e604");
  const html = renderDashboard([cert], { chapters: [] }, { questions: [] },
    { results: [], completedChapters: [] }, { certificationId: cert.id, domains: [] });
  for (const [label, url] of Object.entries({
    "Exam Details & Objectives": "https://certification.adobe.com/certification/customer-journey-analytics-developer-expert/197?tab=certificate1",
    "Exam Prep Guide": "https://certification.adobe.com/courses/1182",
    "Certification Portal": "https://certification.adobe.com/courses/197",
    "Practice Test": "https://certification.adobe.com/courses/1009",
  })) {
    assert.ok(html.includes(url), url);
    assert.ok(html.includes(label), label);
  }
});

test("AJO Developer dashboard displays the official prep guide and practice test", () => {
  const certs = JSON.parse(readFileSync(new URL("../data/certifications.json", import.meta.url)));
  const cert = certs.find((item) => item.id === "ad0-e606");
  const html = renderDashboard([cert], { chapters: [] }, { questions: [] },
    { results: [], completedChapters: [] }, { certificationId: cert.id, domains: [] });
  assert.match(html, /href="https:\/\/certification\.adobe\.com\/courses\/1193"[^>]*>📚 Exam Prep Guide/);
  assert.match(html, /href="https:\/\/certification\.adobe\.com\/courses\/1029"[^>]*>✏️ Practice Test/);
});

test("updated Real-Time CDP track retains its content without the preparation notice", () => {
  const certs = JSON.parse(readFileSync(new URL("../data/certifications.json", import.meta.url)));
  const cert = certs.find((item) => item.id === "ad0-e605");
  const exam = JSON.parse(readFileSync(new URL("../data/ad0-e605/exam.json", import.meta.url)));
  const questions = JSON.parse(readFileSync(new URL("../data/ad0-e605/questions.json", import.meta.url))).questions;
  const revision = JSON.parse(readFileSync(new URL("../data/ad0-e605/quick-revision.json", import.meta.url)));
  assert.equal(cert.code, "AD0-E615");
  assert.equal(exam.code, cert.code);
  assert.equal(questions.length, 126);
  assert.equal(cert.questionCount, questions.length);
  assert.equal(exam.domains.filter((domain) => domain.weight).reduce((sum, domain) => sum + domain.weight, 0), 100);
  const pages = [
    renderDashboard([cert], { chapters: [] }, { questions: [] },
      { results: [], completedChapters: [] }, { certificationId: cert.id, domains: [] }),
    renderStudyMaterialSelection([cert]),
    renderPracticeTestsSelection([cert]),
    renderMockTestsSelection([cert]),
    renderQuickRevisionSelection([cert], { [cert.id]: revision }),
    renderQuickRevisionSummary(cert, revision),
  ];
  assert.equal(cert.contentNotice, undefined);
  const notice = /inherited from the earlier AD0-E605 track/i;
  pages.forEach((page) => assert.doesNotMatch(page, notice));
  const guide = readFileSync(new URL("../Complete_Study_Guide_AD0-E615.html", import.meta.url), "utf8");
  assert.doesNotMatch(guide, notice);
  for (const url of ["https://certification.adobe.com/certification/developer-expert2/1348",
    "https://certification.adobe.com/courses/1354", "https://certification.adobe.com/courses/1349"]) {
    assert.ok(pages[0].includes(url));
  }
  const session = createQuizSession(questions);
  const result = buildResult(session, exam);
  assert.equal(result.domainScores.reduce((sum, domain) => sum + domain.total, 0), 126);
});

test("AJO Developer PDF questions score fully and retain code and verification notes", () => {
  const certs = JSON.parse(readFileSync(new URL("../data/certifications.json", import.meta.url)));
  const questions = JSON.parse(readFileSync(new URL("../data/ad0-e606/questions.json", import.meta.url))).questions;
  const exam = JSON.parse(readFileSync(new URL("../data/ad0-e606/exam.json", import.meta.url)));
  const pdf = questions.filter((question) => question.id.startsWith("ad0-e606-pdf-"));
  assert.equal(questions.length, 65);
  assert.equal(pdf.length, 50);
  assert.equal(certs.find((cert) => cert.id === "ad0-e606").questionCount, 65);
  assert.equal(pdf.filter((question) => question.type === "multi").length, 4);
  for (const kind of ["practice", "mock"]) {
    const session = createQuizSession(questions, { kind, mode: kind === "mock" ? "exam" : "learning" });
    for (let i = 0; i < session.questions.length; i++) {
      session.index = i;
      const question = session.questions[i];
      question.correctAnswers.forEach((answer) => setAnswer(session, answer));
      assert.ok(submitCurrentAnswer(session));
    }
    const result = buildResult(session, exam);
    assert.equal(result.correct, 65);
    assert.equal(result.domainScores.reduce((total, domain) => total + domain.total, 0), 65);
    const review = renderResult(result, exam);
    const flagged = pdf.find((question) => question.verification);
    assert.ok(review.includes(escapeHtml(flagged.verification)));
    assert.ok(review.includes(escapeHtml(flagged.options[2].text)));
    session.index = session.questions.findIndex((question) => question.id === flagged.id);
    assert.match(renderQuiz(session), /answer-option code-option/);
  }
  const multi = pdf.find((question) => question.type === "multi");
  const incomplete = createQuizSession([multi]);
  setAnswer(incomplete, multi.correctAnswers[0]);
  assert.equal(buildResult(incomplete, exam).correct, 0);
});
