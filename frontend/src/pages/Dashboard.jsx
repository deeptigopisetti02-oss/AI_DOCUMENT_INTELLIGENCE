import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import "./Dashboard.css";

const API = "http://127.0.0.1:5000";

const menuItems = [
  { id: "dashboard", icon: "🏠", label: "Dashboard" },
  { id: "upload", icon: "📁", label: "Upload Document" },
  { id: "summary", icon: "📄", label: "PDF Summary" },
  { id: "ask", icon: "💬", label: "Ask AI" },
  { id: "extract", icon: "🔍", label: "Smart Extraction" },
  { id: "insights", icon: "📊", label: "Dataset Insights" },
  { id: "audio", icon: "🔊", label: "Audio Summary" },
  { id: "compare", icon: "⚖️", label: "PDF Comparison" },
  { id: "history", icon: "📚", label: "Document History" },
  { id: "resume", icon: "📝", label: "Resume Analyzer" },
  { id: "job", icon: "🎯", label: "Job Matcher" },
  { id: "version", icon: "🔄", label: "Version Tracking" },
  { id: "risk", icon: "🛡️", label: "Risk Checker" },
  { id: "quiz", icon: "🧠", label: "AI Generated Questions" },
  { id: "export", icon: "📥", label: "Export Reports" },
  { id: "profile", icon: "👤", label: "User Profile" },
];

function Dashboard() {
  const navigate = useNavigate();

  const [activePage, setActivePage] = useState("dashboard");

  const [mainFile, setMainFile] = useState(null);
  const [filename, setFilename] = useState("");

  const [question, setQuestion] = useState("");
  const [datasetQuestion, setDatasetQuestion] = useState(
    "Analyze this dataset and provide important insights."
  );

  const [compareFile1, setCompareFile1] = useState(null);
  const [compareFile2, setCompareFile2] = useState(null);

  const [resumeFile, setResumeFile] = useState(null);
  const [resumeFilename, setResumeFilename] = useState("");
  const [jobDescription, setJobDescription] = useState("");

  const [oldVersionFile, setOldVersionFile] = useState(null);
  const [newVersionFile, setNewVersionFile] = useState(null);
  const [riskFile, setRiskFile] = useState(null);

  const [history, setHistory] = useState([]);
  const [result, setResult] = useState(null);
  const [audioUrl, setAudioUrl] = useState("");

  const [loading, setLoading] = useState(false);
  const [status, setStatus] = useState("");
  const [error, setError] = useState("");

  const [user, setUser] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem("user") || "{}");
    } catch {
      return {};
    }
  });

  // Profile states
  const [profileName, setProfileName] = useState(user.name || "");
  const [profileEmail, setProfileEmail] = useState(user.email || "");
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");

  // Quiz states
  const [quizQuestions, setQuizQuestions] = useState([]);
  const [quizAnswers, setQuizAnswers] = useState({});
  const [quizSubmitted, setQuizSubmitted] = useState(false);
  const [quizCount, setQuizCount] = useState(5);

  // Export states
  const [selectedReportId, setSelectedReportId] = useState("");

  function authHeaders() {
    const token = localStorage.getItem("token");

    return {
      Authorization: `Bearer ${token}`,
    };
  }

  async function apiRequest(url, options = {}) {
    const response = await fetch(`${API}${url}`, options);

    let data;

    try {
      data = await response.json();
    } catch {
      throw new Error("Server returned an invalid response.");
    }

    if (!response.ok) {
      throw new Error(data.error || data.message || "Something went wrong.");
    }

    return data;
  }

  async function uploadFile(file) {
    if (!file) {
      throw new Error("Please select a file first.");
    }

    const formData = new FormData();
    formData.append("file", file);

    const data = await apiRequest("/upload", {
      method: "POST",
      body: formData,
    });

    if (!data.filename) {
      throw new Error(data.message || "Uploaded filename was not returned.");
    }

    return data.filename;
  }

  function showResult(title, content) {
    setResult({
      title,
      content:
        typeof content === "string"
          ? content
          : JSON.stringify(content, null, 2),
    });
  }

  async function runTask(title, task) {
    setLoading(true);
    setError("");
    setStatus("");
    setResult(null);
    setAudioUrl("");

    try {
      const data = await task();
      showResult(title, data);
      setStatus("Task completed successfully.");
    } catch (err) {
      setError(err.message || "Something went wrong.");
    } finally {
      setLoading(false);
    }
  }

  async function handleUpload() {
    await runTask("Upload Result", async () => {
      const uploadedFilename = await uploadFile(mainFile);
      setFilename(uploadedFilename);
      return `File uploaded successfully: ${uploadedFilename}`;
    });
  }

  async function handleSummary() {
    if (!filename) {
      setError("Please upload a document first.");
      return;
    }

    await runTask("PDF Summary", async () => {
      const data = await apiRequest(
        `/summarize/${encodeURIComponent(filename)}`,
        { method: "POST" }
      );

      return data.summary || data.result || data.message || data;
    });
  }

  async function handleExtract() {
    if (!filename) {
      setError("Please upload a document first.");
      return;
    }

    await runTask("Smart Information Extraction", async () => {
      const data = await apiRequest(
        `/smart-extract/${encodeURIComponent(filename)}`,
        { method: "POST" }
      );

      return data.extracted_information || data.extraction || data.result || data;
    });
  }

  async function handleAskAI() {
    if (!filename || !question.trim()) {
      setError("Upload a document and enter your question.");
      return;
    }

    await runTask("Ask AI Result", async () => {
      const data = await apiRequest(
        `/ask/${encodeURIComponent(filename)}`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ question }),
        }
      );

      return data.answer || data.response || data.result || data;
    });
  }

  async function handleInsights() {
    if (!filename || !datasetQuestion.trim()) {
      setError("Upload a dataset and enter your question.");
      return;
    }

    await runTask("Dataset Insights", async () => {
      const data = await apiRequest(
        `/insights/${encodeURIComponent(filename)}`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ question: datasetQuestion }),
        }
      );

      return data.insights || data.analysis || data.result || data;
    });
  }

  async function handleAudio(language) {
    if (!filename) {
      setError("Please upload a PDF first.");
      return;
    }

    setLoading(true);
    setError("");
    setStatus("");
    setResult(null);
    setAudioUrl("");

    try {
      const data = await apiRequest(
        `/audio-summary/${encodeURIComponent(filename)}`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ language }),
        }
      );

      setResult({
        title: "Audio Summary",
        content: data.summary || data.message || "Audio summary generated.",
      });

      if (data.audio_url) {
        setAudioUrl(`${API}${data.audio_url}`);
      }

      setStatus("Audio summary generated successfully.");
    } catch (err) {
      setError(err.message || "Audio generation failed.");
    } finally {
      setLoading(false);
    }
  }

  async function handleCompare() {
    if (!compareFile1 || !compareFile2) {
      setError("Please select both PDF files.");
      return;
    }

    await runTask("PDF Comparison", async () => {
      const file1 = await uploadFile(compareFile1);
      const file2 = await uploadFile(compareFile2);

      const formData = new FormData();
      formData.append("file1", file1);
      formData.append("file2", file2);

      const data = await apiRequest("/compare", {
        method: "POST",
        body: formData,
      });

      return data.comparison || data.result || data;
    });
  }

  async function handleHistory() {
    await runTask("Document History", async () => {
      const data = await apiRequest("/history");
      setHistory(data.history || []);
      return `Found ${(data.history || []).length} previous reports.`;
    });
  }

  async function openReport(reportId) {
    await runTask("Previous Report", async () => {
      const data = await apiRequest(`/report/${reportId}`);
      return data.content || data.report?.content || "No report content available.";
    });
  }

  async function handleResume() {
    if (!resumeFile && !resumeFilename) {
      setError("Please select your resume PDF.");
      return;
    }

    await runTask("Resume ATS Analysis", async () => {
      let uploadedFilename = resumeFilename;

      if (resumeFile) {
        uploadedFilename = await uploadFile(resumeFile);
        setResumeFilename(uploadedFilename);
      }

      const data = await apiRequest(
        `/resume-analyze/${encodeURIComponent(uploadedFilename)}`,
        { method: "POST" }
      );

      const score =
        data.ats_score !== null && data.ats_score !== undefined
          ? `Estimated ATS Score: ${data.ats_score}/100\n\n`
          : "ATS score was not detected in the response.\n\n";

      return score + (data.analysis || data.result || "");
    });
  }

  async function handleJobMatch() {
    if (!resumeFilename) {
      setError("Please analyze and upload your resume first.");
      return;
    }

    if (!jobDescription.trim()) {
      setError("Please enter the job description.");
      return;
    }

    await runTask("Job Description Match", async () => {
      const data = await apiRequest(
        `/job-match/${encodeURIComponent(resumeFilename)}`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ job_description: jobDescription }),
        }
      );

      const percentage =
        data.match_percentage !== null && data.match_percentage !== undefined
          ? `Estimated Job Match: ${data.match_percentage}%\n\n`
          : "Match percentage was not detected.\n\n";

      return percentage + (data.analysis || data.result || "");
    });
  }

  async function handleVersionCompare() {
    if (!oldVersionFile || !newVersionFile) {
      setError("Please select both old and new PDF versions.");
      return;
    }

    await runTask("Document Version Tracking", async () => {
      const oldName = await uploadFile(oldVersionFile);
      const newName = await uploadFile(newVersionFile);

      const formData = new FormData();
      formData.append("old_file", oldName);
      formData.append("new_file", newName);

      const data = await apiRequest("/compare-versions", {
        method: "POST",
        body: formData,
      });

      return data.comparison || data.text_difference || data.result || data;
    });
  }

  async function handleRiskCheck() {
    if (!riskFile) {
      setError("Please select a PDF document.");
      return;
    }

    await runTask("Document Risk Checker", async () => {
      const uploadedFilename = await uploadFile(riskFile);

      const data = await apiRequest(
        `/risk-check/${encodeURIComponent(uploadedFilename)}`,
        { method: "POST" }
      );

      return data.risk_analysis || data.analysis || data.result || data;
    });
  }

  // ==========================================
  // USER PROFILE
  // ==========================================

  async function loadProfile() {
    await runTask("User Profile", async () => {
      const data = await apiRequest("/profile", {
        headers: authHeaders(),
      });

      const profile = data.user || data.profile || data;

      setProfileName(profile.name || "");
      setProfileEmail(profile.email || "");

      return "Your profile details have been loaded.";
    });
  }

  async function updateProfile() {
    if (!profileName.trim() || !profileEmail.trim()) {
      setError("Please enter both name and email.");
      return;
    }

    await runTask("Profile Update", async () => {
      const data = await apiRequest("/profile", {
        method: "PUT",
        headers: {
          ...authHeaders(),
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          name: profileName,
          email: profileEmail,
        }),
      });

      const updatedUser = {
        ...user,
        name: profileName,
        email: profileEmail,
      };

      setUser(updatedUser);
      localStorage.setItem("user", JSON.stringify(updatedUser));

      return data.message || "Profile updated successfully.";
    });
  }

  async function changePassword() {
    if (!currentPassword || !newPassword) {
      setError("Please enter your current and new passwords.");
      return;
    }

    if (newPassword.length < 8) {
      setError("New password must contain at least 8 characters.");
      return;
    }

    await runTask("Change Password", async () => {
      const data = await apiRequest("/change-password", {
        method: "POST",
        headers: {
          ...authHeaders(),
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          current_password: currentPassword,
          new_password: newPassword,
        }),
      });

      setCurrentPassword("");
      setNewPassword("");

      return data.message || "Password changed successfully.";
    });
  }

  // ==========================================
  // AI GENERATED QUESTIONS
  // ==========================================

  async function generateQuiz() {
    if (!filename) {
      setError("Please upload a PDF document first.");
      return;
    }

    setLoading(true);
    setError("");
    setStatus("");
    setResult(null);
    setQuizQuestions([]);
    setQuizAnswers({});
    setQuizSubmitted(false);

    try {
      const data = await apiRequest(
        `/generate-quiz/${encodeURIComponent(filename)}`,
        {
          method: "POST",
          headers: {
            ...authHeaders(),
            "Content-Type": "application/json",
          },
          body: JSON.stringify({ count: Number(quizCount) }),
        }
      );

      const questions = data.questions || [];

      if (!questions.length) {
        throw new Error("No questions were returned. Please try again.");
      }

      setQuizQuestions(questions);
      setStatus(`${questions.length} questions generated successfully.`);
    } catch (err) {
      setError(err.message || "Quiz generation failed.");
    } finally {
      setLoading(false);
    }
  }

  function submitQuiz() {
    if (!quizQuestions.length) return;

    if (Object.keys(quizAnswers).length !== quizQuestions.length) {
      setError("Please answer all questions before submitting.");
      return;
    }

    setError("");
    setQuizSubmitted(true);
  }

  function getCorrectAnswer(question) {
    return (
      question.correct_answer ??
      question.answer ??
      question.correct ??
      ""
    );
  }

  function getQuestionOptions(question) {
    return Array.isArray(question.options) ? question.options : [];
  }

  function isCorrectAnswer(question, selectedAnswer) {
    const correctAnswer = getCorrectAnswer(question);

    if (typeof correctAnswer === "number") {
      return (
        selectedAnswer === String(correctAnswer) ||
        selectedAnswer === getQuestionOptions(question)[correctAnswer]
      );
    }

    return (
      String(selectedAnswer).trim().toLowerCase() ===
      String(correctAnswer).trim().toLowerCase()
    );
  }

  const quizScore = quizQuestions.reduce((score, question, index) => {
    return score + (isCorrectAnswer(question, quizAnswers[index]) ? 1 : 0);
  }, 0);

  // ==========================================
  // EXPORT REPORTS
  // ==========================================

  async function loadReportsForExport() {
    await runTask("Available Reports", async () => {
      const data = await apiRequest("/history");
      const reports = data.history || [];

      setHistory(reports);

      if (reports.length > 0) {
        setSelectedReportId(String(reports[0].id));
      }

      return `Loaded ${reports.length} reports.`;
    });
  }

  async function exportReport(format) {
    if (!selectedReportId) {
      setError("Please select a report first.");
      return;
    }

    setLoading(true);
    setError("");
    setStatus("");

    try {
      const response = await fetch(
        `${API}/export-report/${selectedReportId}/${format}`,
        {
          method: "GET",
          headers: authHeaders(),
        }
      );

      if (!response.ok) {
        let message = "Report export failed.";

        try {
          const data = await response.json();
          message = data.error || data.message || message;
        } catch {
          // Keep the default error message.
        }

        throw new Error(message);
      }

      const blob = await response.blob();
      const downloadUrl = window.URL.createObjectURL(blob);
      const link = document.createElement("a");

      link.href = downloadUrl;
      link.download =
        format === "pdf" ? "DocuMind_Report.pdf" : "DocuMind_Report.docx";

      document.body.appendChild(link);
      link.click();
      link.remove();

      window.URL.revokeObjectURL(downloadUrl);

      setStatus(`${format.toUpperCase()} report downloaded successfully.`);
    } catch (err) {
      setError(err.message || "Report export failed.");
    } finally {
      setLoading(false);
    }
  }

  function logout() {
    localStorage.removeItem("token");
    localStorage.removeItem("user");
    navigate("/login");
  }

  function selectPage(page) {
    setActivePage(page);
    setError("");
    setStatus("");
    setResult(null);
    setAudioUrl("");
  }

  function FileInput({ label, accept = ".pdf", file, onChange }) {
    return (
      <label className="file-picker">
        <span className="file-picker-icon">📁</span>
        <strong>{label}</strong>
        <span>Click to choose a file</span>
        <input
          type="file"
          accept={accept}
          onChange={(e) => onChange(e.target.files[0] || null)}
        />
        {file && <span className="selected-file">Selected: {file.name}</span>}
      </label>
    );
  }

  function ActionButton({ children, onClick, disabled = false }) {
    return (
      <button
        className="primary-button"
        onClick={onClick}
        disabled={disabled || loading}
      >
        {loading ? "Processing..." : children}
      </button>
    );
  }

  function PageHeading({ title, description }) {
    return (
      <div className="page-heading">
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
    );
  }

  function renderPage() {
    switch (activePage) {
      case "dashboard":
        return (
          <>
            <PageHeading
              title="Dashboard"
              description={`Welcome back, ${user.name || "User"}! Manage your documents with AI.`}
            />

            <div className="stats-grid">
              <div className="stat-card">
                <span>📁</span>
                <h2>{filename ? "1" : "0"}</h2>
                <p>Current Uploaded Document</p>
              </div>

              <div className="stat-card">
                <span>📚</span>
                <h2>{history.length}</h2>
                <p>Reports Loaded</p>
              </div>

              <div className="stat-card">
                <span>🤖</span>
                <h2>{menuItems.length - 1}</h2>
                <p>Available Tools</p>
              </div>

              <div className="stat-card">
                <span>⚡</span>
                <h2>{result ? "1" : "0"}</h2>
                <p>Latest Result</p>
              </div>
            </div>

            <section className="dashboard-panel">
              <h2>Quick Access</h2>
              <p>Select a tool to get started.</p>

              <div className="quick-grid">
                {menuItems.slice(1).map((item) => (
                  <button
                    className="quick-card"
                    key={item.id}
                    onClick={() => selectPage(item.id)}
                  >
                    <span>{item.icon}</span>
                    <strong>{item.label}</strong>
                    <small>Open tool →</small>
                  </button>
                ))}
              </div>
            </section>

            <section className="dashboard-panel">
              <h2>Current Document</h2>
              {filename ? (
                <p className="success-text">📄 {filename}</p>
              ) : (
                <p>No document uploaded yet. Select Upload Document from the menu.</p>
              )}
            </section>
          </>
        );

      case "upload":
        return (
          <>
            <PageHeading
              title="Upload Document"
              description="Upload PDF, Excel or CSV files to begin."
            />

            <section className="tool-panel">
              <FileInput
                label="Choose your document"
                accept=".pdf,.xlsx,.xls,.csv"
                file={mainFile}
                onChange={setMainFile}
              />

              <ActionButton onClick={handleUpload} disabled={!mainFile}>
                Upload Document
              </ActionButton>

              {filename && (
                <p className="success-text">Uploaded document: {filename}</p>
              )}
            </section>
          </>
        );

      case "summary":
        return (
          <>
            <PageHeading
              title="PDF Summary"
              description="Generate an easy-to-understand summary of your PDF."
            />
            <section className="tool-panel">
              <p>Current document: {filename || "No document uploaded"}</p>
              <ActionButton onClick={handleSummary} disabled={!filename}>
                Generate Summary
              </ActionButton>
            </section>
          </>
        );

      case "ask":
        return (
          <>
            <PageHeading
              title="Ask AI"
              description="Ask questions about the uploaded document."
            />
            <section className="tool-panel">
              <p>Current document: {filename || "No document uploaded"}</p>
              <textarea
                className="text-input"
                placeholder="Ask a question about your document..."
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
              />
              <ActionButton
                onClick={handleAskAI}
                disabled={!filename || !question.trim()}
              >
                Ask AI
              </ActionButton>
            </section>
          </>
        );

      case "extract":
        return (
          <>
            <PageHeading
              title="Smart Information Extraction"
              description="Extract important information from your PDF."
            />
            <section className="tool-panel">
              <p>Current document: {filename || "No document uploaded"}</p>
              <ActionButton onClick={handleExtract} disabled={!filename}>
                Extract Information
              </ActionButton>
            </section>
          </>
        );

      case "insights":
        return (
          <>
            <PageHeading
              title="Dataset Insights"
              description="Analyze Excel and CSV data with AI."
            />
            <section className="tool-panel">
              <p>Upload an Excel or CSV file in Upload Document first.</p>
              <textarea
                className="text-input"
                value={datasetQuestion}
                onChange={(e) => setDatasetQuestion(e.target.value)}
                placeholder="Enter your dataset analysis question."
              />
              <ActionButton
                onClick={handleInsights}
                disabled={!filename || !datasetQuestion.trim()}
              >
                Analyze Dataset
              </ActionButton>
            </section>
          </>
        );

      case "audio":
        return (
          <>
            <PageHeading
              title="Audio Summary"
              description="Listen to your document summary in English or Telugu."
            />
            <section className="tool-panel">
              <p>Current document: {filename || "No document uploaded"}</p>
              <div className="button-row">
                <ActionButton onClick={() => handleAudio("en")} disabled={!filename}>
                  Generate English Audio
                </ActionButton>
                <ActionButton onClick={() => handleAudio("te")} disabled={!filename}>
                  Generate Telugu Audio
                </ActionButton>
              </div>
            </section>
          </>
        );

      case "compare":
        return (
          <>
            <PageHeading
              title="PDF Comparison"
              description="Compare two PDF documents."
            />
            <section className="tool-panel">
              <FileInput
                label="Select First PDF"
                file={compareFile1}
                onChange={setCompareFile1}
              />
              <FileInput
                label="Select Second PDF"
                file={compareFile2}
                onChange={setCompareFile2}
              />
              <ActionButton
                onClick={handleCompare}
                disabled={!compareFile1 || !compareFile2}
              >
                Compare PDFs
              </ActionButton>
            </section>
          </>
        );

      case "history":
        return (
          <>
            <PageHeading
              title="Document History"
              description="View your previously generated AI reports."
            />
            <section className="tool-panel">
              <ActionButton onClick={handleHistory}>
                Load Document History
              </ActionButton>

              {history.map((item) => (
                <div className="history-item" key={item.id}>
                  <div>
                    <h3>{item.report_type}</h3>
                    <p>File: {item.filename || "N/A"}</p>
                    <small>{item.created_at}</small>
                  </div>
                  <button
                    className="secondary-button"
                    onClick={() => openReport(item.id)}
                  >
                    View Report
                  </button>
                </div>
              ))}
            </section>
          </>
        );

      case "resume":
        return (
          <>
            <PageHeading
              title="AI Resume Analyzer"
              description="Upload your resume to get an estimated ATS score and feedback."
            />
            <section className="tool-panel">
              <FileInput
                label="Select Resume PDF"
                file={resumeFile}
                onChange={setResumeFile}
              />
              <ActionButton
                onClick={handleResume}
                disabled={!resumeFile && !resumeFilename}
              >
                Analyze My Resume
              </ActionButton>
              <p className="helper-text">
                ATS score is an AI-generated estimate, not an actual employer ATS score.
              </p>
            </section>
          </>
        );

      case "job":
        return (
          <>
            <PageHeading
              title="Job Description Matcher"
              description="Compare your resume with a job description."
            />
            <section className="tool-panel">
              <p>
                Resume: {resumeFilename || "Please analyze your resume first."}
              </p>
              <textarea
                className="text-input"
                placeholder="Paste the job description here..."
                value={jobDescription}
                onChange={(e) => setJobDescription(e.target.value)}
              />
              <ActionButton
                onClick={handleJobMatch}
                disabled={!resumeFilename || !jobDescription.trim()}
              >
                Match Resume with Job
              </ActionButton>
            </section>
          </>
        );

      case "version":
        return (
          <>
            <PageHeading
              title="Document Version Tracking"
              description="Identify differences between two PDF versions."
            />
            <section className="tool-panel">
              <FileInput
                label="Select Old Version PDF"
                file={oldVersionFile}
                onChange={setOldVersionFile}
              />
              <FileInput
                label="Select New Version PDF"
                file={newVersionFile}
                onChange={setNewVersionFile}
              />
              <ActionButton
                onClick={handleVersionCompare}
                disabled={!oldVersionFile || !newVersionFile}
              >
                Compare Document Versions
              </ActionButton>
            </section>
          </>
        );

      case "risk":
        return (
          <>
            <PageHeading
              title="Document Risk Checker"
              description="Review a PDF for missing information, unclear statements and possible risks."
            />
            <section className="tool-panel">
              <FileInput
                label="Select PDF Document"
                file={riskFile}
                onChange={setRiskFile}
              />
              <ActionButton onClick={handleRiskCheck} disabled={!riskFile}>
                Check Document Risks
              </ActionButton>
              <p className="helper-text">
                AI-assisted review only. This is not professional legal advice.
              </p>
            </section>
          </>
        );

      // ========================================
      // AI QUIZ PAGE
      // ========================================

      case "quiz":
        return (
          <>
            <PageHeading
              title="AI Generated Questions"
              description="Generate multiple-choice questions from your uploaded PDF and test your knowledge."
            />

            <section className="tool-panel">
              <p>
                <strong>Current PDF:</strong>{" "}
                {filename || "No PDF uploaded yet."}
              </p>

              <label className="form-label">
                Number of Questions
              </label>

              <select
                className="text-input"
                value={quizCount}
                onChange={(e) => setQuizCount(Number(e.target.value))}
              >
                <option value={3}>3 Questions</option>
                <option value={5}>5 Questions</option>
                <option value={7}>7 Questions</option>
                <option value={10}>10 Questions</option>
              </select>

              <ActionButton
                onClick={generateQuiz}
                disabled={!filename}
              >
                Generate AI Questions
              </ActionButton>
            </section>

            {quizQuestions.length > 0 && (
              <section className="tool-panel">
                <h2>Practice Quiz</h2>
                <p>Choose one answer for each question.</p>

                {quizQuestions.map((item, index) => (
                  <div className="quiz-question" key={index}>
                    <h3>
                      {index + 1}. {item.question}
                    </h3>

                    <div className="quiz-options">
                      {getQuestionOptions(item).map((option, optionIndex) => {
                        const optionText =
                          typeof option === "object"
                            ? option.text || option.option || String(optionIndex + 1)
                            : option;

                        const optionValue = String(optionText);

                        const correct = isCorrectAnswer(
                          item,
                          optionValue
                        );

                        const selected =
                          quizAnswers[index] === optionValue;

                        let optionClass = "quiz-option";

                        if (quizSubmitted && correct) {
                          optionClass += " quiz-correct";
                        } else if (
                          quizSubmitted &&
                          selected &&
                          !correct
                        ) {
                          optionClass += " quiz-wrong";
                        }

                        return (
                          <label className={optionClass} key={optionIndex}>
                            <input
                              type="radio"
                              name={`question-${index}`}
                              value={optionValue}
                              checked={selected}
                              disabled={quizSubmitted}
                              onChange={() =>
                                setQuizAnswers((previous) => ({
                                  ...previous,
                                  [index]: optionValue,
                                }))
                              }
                            />
                            <span>{optionText}</span>
                          </label>
                        );
                      })}
                    </div>

                    {quizSubmitted && (
                      <div className="quiz-explanation">
                        <p>
                          <strong>
                            {isCorrectAnswer(item, quizAnswers[index])
                              ? "Correct answer!"
                              : `Correct answer: ${String(getCorrectAnswer(item))}`}
                          </strong>
                        </p>
                        <p>
                          {item.explanation || "No explanation available."}
                        </p>
                      </div>
                    )}
                  </div>
                ))}

                {!quizSubmitted ? (
                  <ActionButton onClick={submitQuiz}>
                    Submit Quiz
                  </ActionButton>
                ) : (
                  <div className="quiz-score">
                    <h2>
                      Your Score: {quizScore} / {quizQuestions.length}
                    </h2>
                    <p>
                      {quizScore === quizQuestions.length
                        ? "Excellent! All answers are correct."
                        : "Review the explanations and try again."}
                    </p>
                    <button
                      className="secondary-button"
                      onClick={() => {
                        setQuizAnswers({});
                        setQuizSubmitted(false);
                      }}
                    >
                      Try Again
                    </button>
                  </div>
                )}
              </section>
            )}
          </>
        );

      // ========================================
      // EXPORT REPORTS PAGE
      // ========================================

      case "export":
        return (
          <>
            <PageHeading
              title="Export Reports"
              description="Download your generated AI reports in PDF or Word format."
            />

            <section className="tool-panel">
              <h2>Choose a Report</h2>

              <ActionButton onClick={loadReportsForExport}>
                Load Available Reports
              </ActionButton>

              {history.length > 0 ? (
                <>
                  <label className="form-label">
                    Select Report
                  </label>

                  <select
                    className="text-input"
                    value={selectedReportId}
                    onChange={(e) => setSelectedReportId(e.target.value)}
                  >
                    {history.map((item) => (
                      <option key={item.id} value={item.id}>
                        {item.report_type} - {item.filename || "Document"}
                        {" "} (ID: {item.id})
                      </option>
                    ))}
                  </select>

                  <div className="button-row">
                    <ActionButton
                      onClick={() => exportReport("pdf")}
                      disabled={!selectedReportId}
                    >
                      📄 Download PDF
                    </ActionButton>

                    <ActionButton
                      onClick={() => exportReport("docx")}
                      disabled={!selectedReportId}
                    >
                      📝 Download Word
                    </ActionButton>
                  </div>
                </>
              ) : (
                <p className="helper-text">
                  Click Load Available Reports to see your reports here.
                </p>
              )}
            </section>
          </>
        );

      // ========================================
      // USER PROFILE PAGE
      // ========================================

      case "profile":
        return (
          <>
            <PageHeading
              title="User Profile"
              description="View and update your account details and password."
            />

            <section className="tool-panel">
              <h2>Personal Information</h2>

              <ActionButton onClick={loadProfile}>
                Load Profile Details
              </ActionButton>

              <label className="form-label">
                Full Name
              </label>
              <input
                className="text-input"
                type="text"
                placeholder="Enter your name"
                value={profileName}
                onChange={(e) => setProfileName(e.target.value)}
              />

              <label className="form-label">
                Email Address
              </label>
              <input
                className="text-input"
                type="email"
                placeholder="Enter your email"
                value={profileEmail}
                onChange={(e) => setProfileEmail(e.target.value)}
              />

              <ActionButton
                onClick={updateProfile}
                disabled={!profileName.trim() || !profileEmail.trim()}
              >
                Update Profile
              </ActionButton>
            </section>

            <section className="tool-panel">
              <h2>Change Password</h2>
              <p>Enter your current password and choose a new password.</p>

              <label className="form-label">
                Current Password
              </label>
              <input
                className="text-input"
                type="password"
                placeholder="Enter current password"
                value={currentPassword}
                onChange={(e) => setCurrentPassword(e.target.value)}
              />

              <label className="form-label">
                New Password
              </label>
              <input
                className="text-input"
                type="password"
                placeholder="Enter new password (minimum 8 characters)"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
              />

              <ActionButton
                onClick={changePassword}
                disabled={!currentPassword || !newPassword}
              >
                Change Password
              </ActionButton>
            </section>
          </>
        );

      default:
        return null;
    }
  }

  const activeItem = menuItems.find((item) => item.id === activePage);

  return (
    <div className="dashboard-layout">
      <aside className="sidebar">
        <div className="sidebar-brand">
          <div className="brand-icon">🧠</div>
          <div>
            <h2>DocuMind AI</h2>
            <span>Document Intelligence</span>
          </div>
        </div>

        <div className="sidebar-menu">
          <p className="menu-label">MAIN MENU</p>

          {menuItems.map((item) => (
            <button
              key={item.id}
              className={`sidebar-link ${activePage === item.id ? "active" : ""}`}
              onClick={() => selectPage(item.id)}
            >
              <span className="sidebar-icon">{item.icon}</span>
              <span>{item.label}</span>
            </button>
          ))}
        </div>

        <div className="sidebar-bottom">
          <div className="profile-mini">
            <div className="profile-avatar">
              {(user.name || "U").charAt(0).toUpperCase()}
            </div>
            <div className="profile-details">
              <strong>{user.name || "User"}</strong>
              <small>{user.email || "Account"}</small>
            </div>
          </div>

          <button className="logout-button" onClick={logout}>
            ↪ Logout
          </button>
        </div>
      </aside>

      <main className="dashboard-main">
        <header className="topbar">
          <div>
            <span className="topbar-label">WORKSPACE</span>
            <h2>{activeItem?.label || "Dashboard"}</h2>
          </div>

          <div className="topbar-user">
            <span>👤</span>
            <strong>{user.name || "User"}</strong>
          </div>
        </header>

        <div className="dashboard-content">
          {renderPage()}

          {loading && (
            <div className="message-card">
              <h3>Processing...</h3>
              <p>Please wait while DocuMind AI processes your request.</p>
            </div>
          )}

          {status && !loading && (
            <div className="success-message">{status}</div>
          )}

          {error && (
            <div className="error-message">
              <strong>Something went wrong</strong>
              <p>{error}</p>
            </div>
          )}

          {result && (
            <section className="result-panel">
              <h2>{result.title}</h2>
              <pre>{result.content}</pre>

              {audioUrl && (
                <audio className="audio-player" controls src={audioUrl}>
                  Your browser does not support audio playback.
                </audio>
              )}
            </section>
          )}
        </div>

        <footer className="dashboard-footer">
          DocuMind AI | AI-Powered Document Intelligence System
        </footer>
      </main>
    </div>
  );
}

export default Dashboard;