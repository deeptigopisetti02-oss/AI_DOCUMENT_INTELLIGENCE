
import React from "react";
import { Link } from "react-router-dom";
import "./Home.css";

function Home() {
  return (
    <div className="home-page">

      {/* NAVBAR */}
      <nav className="home-navbar">
        <Link to="/" className="home-logo">
          <span className="logo-icon">D</span>
          <span>DocuMind <strong>AI</strong></span>
        </Link>

        <div className="home-nav-links">
          <a href="#features">Features</a>
          <a href="#how-it-works">How It Works</a>
          <a href="#about">About</a>
        </div>

        <div className="home-nav-buttons">
          <Link to="/login" className="nav-login">
            Login
          </Link>
          <Link to="/register" className="nav-register">
            Get Started →
          </Link>
        </div>
      </nav>

      {/* HERO SECTION */}
      <section className="home-hero">

        <div className="hero-content">
          <span className="hero-label">
            ✦ INTELLIGENT DOCUMENT ANALYSIS
          </span>

          <h1>
            Your Documents,
            <span> Now Smarter.</span>
          </h1>

          <p>
            Discover a smarter way to work with documents.
            Upload, analyze, summarize and extract meaningful
            insights with the power of Artificial Intelligence.
          </p>

          <div className="hero-buttons">
            <Link to="/register" className="hero-primary">
              Start Exploring →
            </Link>

            <a href="#features" className="hero-secondary">
              Explore Features
            </a>
          </div>

          <div className="hero-trust">
            <span>✓ Smart Document Analysis</span>
            <span>✓ AI-Powered Insights</span>
          </div>
        </div>

        {/* DOCUMENT PREVIEW */}
        <div className="hero-visual">
          <div className="document-back"></div>

          <div className="document-card">
            <div className="document-top">
              <span className="pdf-icon">PDF</span>
              <span className="document-status">Ready to Analyze</span>
            </div>

            <div className="document-heading">
              <div className="document-line large"></div>
              <div className="document-line medium"></div>
              <div className="document-line small"></div>
            </div>

            <div className="document-section">
              <h3>Document Overview</h3>
              <div className="document-line full"></div>
              <div className="document-line full"></div>
              <div className="document-line medium"></div>
            </div>

            <div className="document-ai-box">
              <div className="ai-symbol">✦</div>
              <div>
                <strong>AI Insights</strong>
                <p>Important information extracted successfully.</p>
              </div>
            </div>

            <div className="document-bottom">
              <span>DocuMind AI</span>
              <span>Smart Analysis</span>
            </div>
          </div>

          <div className="floating-note">
            <span>✦</span>
            AI Summary Generated
          </div>
        </div>

      </section>

      {/* FEATURES */}
      <section className="home-features" id="features">

        <div className="section-heading">
          <span>WHAT WE OFFER</span>
          <h2>Everything Your Documents Need</h2>
          <p>
            Powerful AI tools to make document handling
            simple, fast and intelligent.
          </p>
        </div>

        <div className="feature-grid">

          <div className="feature-card">
            <div className="feature-icon blue">📄</div>
            <h3>Document Analysis</h3>
            <p>
              Extract useful information and understand
              your documents easily.
            </p>
          </div>

          <div className="feature-card">
            <div className="feature-icon purple">✦</div>
            <h3>AI Summarization</h3>
            <p>
              Convert lengthy documents into clear
              and meaningful summaries.
            </p>
          </div>

          <div className="feature-card">
            <div className="feature-icon gold">💬</div>
            <h3>Ask Your Document</h3>
            <p>
              Ask questions about your files and
              get AI-generated answers.
            </p>
          </div>

          <div className="feature-card">
            <div className="feature-icon green">📊</div>
            <h3>Smart Insights</h3>
            <p>
              Discover important patterns and insights
              from your uploaded data.
            </p>
          </div>

        </div>
      </section>

      {/* HOW IT WORKS */}
      <section className="how-section" id="how-it-works">

        <div className="section-heading">
          <span>SIMPLE PROCESS</span>
          <h2>How DocuMind AI Works</h2>
          <p>Three simple steps to smarter documents.</p>
        </div>

        <div className="steps-grid">

          <div className="step-card">
            <div className="step-number">01</div>
            <h3>Upload</h3>
            <p>Upload your PDF or supported document.</p>
          </div>

          <div className="step-card">
            <div className="step-number">02</div>
            <h3>Analyze</h3>
            <p>Let AI read and understand your document.</p>
          </div>

          <div className="step-card">
            <div className="step-number">03</div>
            <h3>Discover</h3>
            <p>Get summaries, answers and useful insights.</p>
          </div>

        </div>
      </section>

      {/* ABOUT / CTA */}
      <section className="home-cta" id="about">
        <span>YOUR SMART DOCUMENT ASSISTANT</span>
        <h2>Make Every Document More Meaningful.</h2>
        <p>
          Start exploring a smarter document experience
          with DocuMind AI.
        </p>
        <Link to="/register" className="hero-primary">
          Create Your Account →
        </Link>
      </section>

      {/* FOOTER */}
      <footer className="home-footer">
        <Link to="/" className="home-logo">
          <span className="logo-icon">D</span>
          <span>DocuMind <strong>AI</strong></span>
        </Link>

        <p>© 2026 DocuMind AI. All rights reserved.</p>
      </footer>

    </div>
  );
}

export default Home;
