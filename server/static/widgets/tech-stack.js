/**
 * Tech Stack Widget
 * Displays technology information about the Copilot Server Agent
 */

(function() {
  const techStackWidget = document.getElementById('tech-stack-widget');
  
  if (!techStackWidget) return;
  
  techStackWidget.innerHTML = `
    <section class="design-section">
      <div class="section-label">Technology</div>
      
      <!-- Microsoft Agent Framework Logo and Title -->
      <div style="display: flex; align-items: center; gap: 16px; margin-bottom: 16px;">
        <img src="/static/af-logo.png" alt="Agent Framework" style="width: 150px; ">
        <div>
          <h3 class="design-title" style="margin: 0;">Built with Python & Microsoft Agent Framework</h3>
          <p style="margin: 4px 0 0 0; color: #666; font-size: 14px;">A2A Protocol + AG-UI Streaming Support</p>
        </div>
      </div>
      
      <p class="design-description">
        Built with <strong>Python</strong> and powered by the <strong>Microsoft Agent Framework</strong>, 
        this server enables seamless agent-to-agent communication using the standardized A2A protocol plus 
        real-time AG-UI streaming. Implemented with <strong>FastAPI</strong>, the official A2A SDK, and 
        Azure OpenAI integration, it provides intelligent RAG agent responses with comprehensive health monitoring.
      </p>
      
      <p class="design-description">
        Provides a <strong>simple RAG agent</strong> with direct Azure OpenAI integration for 
        intelligent responses. The agent supports both A2A Protocol for agent-to-agent communication 
        and AG-UI Protocol for real-time streaming chat experiences with comprehensive health monitoring.
      </p>
      
      <div style="display: flex; gap: 12px; margin-top: 16px; flex-wrap: wrap;">
        <a href="https://www.python.org" target="_blank" class="tech-link">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M12 2C8 2 6 4 6 6v2h6v1H6c-2 0-4 1-4 4s2 4 4 4h1v-2c0-2 2-4 4-4h4c2 0 3-1 3-3V6c0-2-2-4-6-4z"/>
            <path d="M12 22c4 0 6-2 6-4v-2h-6v-1h6c2 0 4-1 4-4s-2-4-4-4h-1v2c0 2-2 4-4 4h-4c-2 0-3 1-3 3v3c0 2 2 4 6 4z"/>
          </svg>
          Python
        </a>
        <a href="https://github.com/microsoft/agent-framework" target="_blank" class="tech-link">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
            <path d="M12 0C5.37 0 0 5.37 0 12c0 5.31 3.435 9.795 8.205 11.385.6.105.825-.255.825-.57 0-.285-.015-1.23-.015-2.235-3.015.555-3.795-.735-4.035-1.41-.135-.345-.72-1.41-1.23-1.695-.42-.225-1.02-.78-.015-.795.945-.015 1.62.87 1.845 1.23 1.08 1.815 2.805 1.305 3.495.99.105-.78.42-1.305.765-1.605-2.67-.3-5.46-1.335-5.46-5.925 0-1.305.465-2.385 1.23-3.225-.12-.3-.54-1.53.12-3.18 0 0 1.005-.315 3.3 1.23.96-.27 1.98-.405 3-.405s2.04.135 3 .405c2.295-1.56 3.3-1.23 3.3-1.23.66 1.65.24 2.88.12 3.18.765.84 1.23 1.905 1.23 3.225 0 4.605-2.805 5.625-5.475 5.925.435.375.81 1.095.81 2.22 0 1.605-.015 2.895-.015 3.3 0 .315.225.69.825.57A12.02 12.02 0 0024 12c0-6.63-5.37-12-12-12z"/>
          </svg>
          Agent Framework
        </a>
        <a href="https://microsoft.github.io/agent-protocol/" target="_blank" class="tech-link">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <circle cx="12" cy="12" r="3"/>
            <path d="M12 1v6m0 6v6M1 12h6m6 0h6"/>
            <circle cx="12" cy="12" r="10"/>
          </svg>
          A2A Protocol
        </a>
        <a href="https://docs.ag-ui.com/introduction" target="_blank" class="tech-link">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M21 12a9 9 0 01-9 9m9-9a9 9 0 00-9-9m9 9H3m9 9a9 9 0 01-9-9m9 9c1.657 0 3-4.03 3-9s-1.343-9-3-9m0 18c-1.657 0-3-4.03-3-9s1.343-9 3-9m-9 9a9 9 0 019-9"/>
          </svg>
          AG-UI Protocol
        </a>
        <a href="https://learn.microsoft.com/en-us/agent-framework/" target="_blank" class="tech-link">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/>
            <path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/>
          </svg>
          Documentation
        </a>
      </div>
    </section>
    <br>
  `;
})();
