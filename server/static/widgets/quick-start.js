/**
 * Quick Start Widget
 * Displays quick start examples for testing the agent
 */

(function() {
  const quickStartWidget = document.getElementById('quick-start-widget');
  
  if (!quickStartWidget) return;
  
  // Get base URL dynamically
  function getBaseUrl() {
    return `${window.location.protocol}//${window.location.host}`;
  }
  
  const baseUrl = getBaseUrl();
  
  quickStartWidget.innerHTML = `
    <section class="personal-info">
      <h2 class="section-title">Quick Start: Test the Agent</h2>
      <p class="section-description">
        Test the Copilot Server Agent using either the streaming AG-UI protocol or the task-based A2A protocol.
      </p>

      <!-- Option 1: AG-UI Protocol (Streaming) -->
      <h3 style="margin-top: 24px; font-size: 18px; color: #2e2e38; font-weight: 600;">Option 1: AG-UI Protocol (Real-time Streaming)</h3>
      <p style="margin: 8px 0 12px 0; color: #666; font-size: 14px;">
        Stream responses in real-time using Server-Sent Events (SSE). Compatible with CopilotKit and other AG-UI clients.
      </p>
      
      <div class="code-block-container">
        <div class="code-block-header">
          <span>AG-UI Streaming Request</span>
          <button class="copy-btn" onclick="window.copyAguiCommand()">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect>
              <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path>
            </svg>
            <span>Copy</span>
          </button>
        </div>
        <pre class="code-block" id="agui-command">curl -X POST ${baseUrl}/agui \\
-H "Content-Type: application/json" \\
-H "Accept: text/event-stream" \\
-d '{
  "messages": [
    {"role": "user", "content": "Explain quantum computing in simple terms"}
  ],
  "threadId": "conversation-123"
}'</pre>
      </div>

      <div class="info-box" style="margin-top: 12px;">
        <strong>Response Format:</strong> Server-Sent Events (SSE)<br>
        <pre style="background: #2e2e38; color: #4ade80; padding: 12px; border-radius: 4px; margin-top: 8px; font-size: 13px;">event: run_started
data: {"threadId":"conversation-123","runId":"..."}

event: text_message_content
data: {"messageId":"...","delta":"Quantum computing..."}

event: run_finished
data: {"threadId":"conversation-123"}</pre>
      </div>

      <!-- Option 2: A2A Protocol (Task-based) -->
      <h3 style="margin-top: 32px; font-size: 18px; color: #2e2e38; font-weight: 600;">Option 2: A2A Protocol (Task-based)</h3>
      <p style="margin: 8px 0 12px 0; color: #666; font-size: 14px;">
        Submit a task and poll for results using the standard A2A protocol. Returns a task ID for status tracking.
      </p>

      <div class="code-block-container">
        <div class="code-block-header">
          <span>A2A Task Request</span>
          <button class="copy-btn" onclick="window.copyCurlCommand()">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect>
              <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path>
            </svg>
            <span id="copy-text">Copy</span>
          </button>
        </div>
        <pre class="code-block" id="curl-command">curl -X POST ${baseUrl}/invoke \\
-H "Content-Type: application/json" \\
-d '{
  "input": {
    "message": "Explain quantum computing in simple terms"
  }
}'</pre>
      </div>

      <div class="info-box" style="margin-top: 12px;">
        <strong>Response:</strong><br>
        <pre id="response-example" style="background: #2e2e38; color: #4ade80; padding: 12px; border-radius: 4px; margin-top: 8px; font-size: 13px;">{
  "task_id": "abc-123...",
  "task_url": "${baseUrl}/tasks/abc-123...",
  "status": {"state": "running"}
}</pre>
        <strong>Next Step:</strong> Click or curl the <code>task_url</code> to check status and get results.
      </div>
    </section>
    <br>
  `;
  
  // Copy functions
  window.copyAguiCommand = function() {
    const aguiCommand = document.getElementById('agui-command').textContent;
    navigator.clipboard.writeText(aguiCommand).then(() => {
      console.log('AG-UI command copied!');
    }).catch(err => {
      console.error('Failed to copy:', err);
    });
  };
  
  window.copyCurlCommand = function() {
    const curlCommand = document.getElementById('curl-command').textContent;
    const copyButton = document.querySelector('#curl-command').parentElement.querySelector('.copy-btn');
    const copyText = document.getElementById('copy-text');
    
    navigator.clipboard.writeText(curlCommand).then(() => {
      copyButton.classList.add('copied');
      copyText.textContent = 'Copied!';
      
      setTimeout(() => {
        copyButton.classList.remove('copied');
        copyText.textContent = 'Copy';
      }, 2000);
    }).catch(err => {
      console.error('Failed to copy:', err);
      copyText.textContent = 'Failed';
    });
  };
})();
