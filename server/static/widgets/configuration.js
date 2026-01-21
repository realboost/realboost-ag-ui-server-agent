/**
 * Configuration Widget
 * Displays configuration requirements and examples
 */

(function() {
  const configurationWidget = document.getElementById('configuration-widget');
  
  if (!configurationWidget) return;
  
  configurationWidget.innerHTML = `
    <section class="personal-info">
      <h2 class="section-title">Configuration</h2>
      <p class="section-description">
        Configure the Copilot Server Agent with Azure OpenAI credentials and optional services.
      </p>

      <div class="config-section">
        <h3 class="config-title">Required Environment Variables</h3>
        <p class="config-description">Configure these parameters to enable the agent:</p>
        
        <div class="param-table-container">
          <table class="param-table">
            <thead>
              <tr>
                <th>Parameter</th>
                <th>Required</th>
                <th>Default</th>
                <th>Description</th>
              </tr>
            </thead>
            <tbody>
              <!-- Azure OpenAI Configuration -->
              <tr class="section-header">
                <td colspan="4"><strong>Azure OpenAI Configuration</strong></td>
              </tr>
              <tr>
                <td><code>LLM_ENDPOINT</code></td>
                <td><span class="badge required">Required</span></td>
                <td><code>""</code></td>
                <td>Azure OpenAI endpoint URL (e.g., https://your-resource.openai.azure.com/)</td>
              </tr>
              <tr>
                <td><code>LLM_KEY</code></td>
                <td><span class="badge required">Required</span></td>
                <td><code>""</code></td>
                <td>Azure OpenAI API key for authentication</td>
              </tr>
              <tr>
                <td><code>LLM_DEPLOYMENT_NAME</code></td>
                <td><span class="badge optional">Optional</span></td>
                <td><code>gpt-4o</code></td>
                <td>Azure OpenAI deployment name</td>
              </tr>
              <tr>
                <td><code>LLM_VERSION</code></td>
                <td><span class="badge optional">Optional</span></td>
                <td><code>2024-02-01</code></td>
                <td>Azure OpenAI API version</td>
              </tr>
              
              <!-- Copilot SDK Configuration -->
              <tr class="section-header">
                <td colspan="4"><strong>Copilot SDK Configuration</strong></td>
              </tr>
              <tr>
                <td><code>AGENT_ID</code></td>
                <td><span class="badge optional">Optional</span></td>
                <td><code>agent1</code></td>
                <td>Unique agent identifier for orchestration</td>
              </tr>
              <tr>
                <td><code>AGENT_NAME</code></td>
                <td><span class="badge optional">Optional</span></td>
                <td><code>Assistant</code></td>
                <td>Display name for the agent</td>
              </tr>
              <tr>
                <td><code>A2A_ENABLED</code></td>
                <td><span class="badge optional">Optional</span></td>
                <td><code>true</code></td>
                <td>Enable A2A protocol for agent-to-agent communication</td>
              </tr>
              
              <!-- Server Configuration -->
              <tr class="section-header">
                <td colspan="4"><strong>Server Configuration</strong></td>
              </tr>
              <tr>
                <td><code>PORT</code></td>
                <td><span class="badge optional">Optional</span></td>
                <td><code>8080</code></td>
                <td>Server port (5020 for local development)</td>
              </tr>
              <tr>
                <td><code>HOST</code></td>
                <td><span class="badge optional">Optional</span></td>
                <td><code>0.0.0.0</code></td>
                <td>Server host address</td>
              </tr>
              <tr>
                <td><code>ENVIRONMENT</code></td>
                <td><span class="badge optional">Optional</span></td>
                <td><code>development</code></td>
                <td>Application environment (development, production)</td>
              </tr>
            </tbody>
          </table>
        </div>

        <h3 class="config-title" style="margin-top: 24px;">Example Configuration</h3>
        <div class="code-block-container">
          <div class="code-block-header">
            <span>.env file</span>
            <button class="copy-btn" onclick="window.copyEnvExample()">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect>
                <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path>
              </svg>
              <span id="copy-env-text">Copy</span>
            </button>
          </div>
          <pre class="code-block" id="env-example"># Azure OpenAI Configuration
LLM_ENDPOINT=https://your-openai.openai.azure.com/
LLM_KEY=your-api-key-here
LLM_DEPLOYMENT_NAME=gpt-4o

# Copilot SDK Configuration
AGENT_ID=copilot-agent-1
AGENT_NAME=Copilot Assistant
A2A_ENABLED=true

# Server Configuration
PORT=8080
ENVIRONMENT=production</pre>
        </div>
        
        <h3 class="config-title" style="margin-top: 24px;">Copilot SDK Integration</h3>
        <p class="config-description">
          This server is designed to work as a backend component for Copilot SDK implementations.
          The A2A protocol enables agent-to-agent orchestration, while AG-UI provides real-time streaming
          for interactive chat experiences.
        </p>
        
        <div class="info-box" style="margin-top: 16px;">
          <strong>Key Features:</strong>
          <ul style="margin: 8px 0 0 20px; line-height: 1.8;">
            <li><strong>A2A Protocol:</strong> Standard agent-to-agent communication for orchestration</li>
            <li><strong>AG-UI Streaming:</strong> Real-time Server-Sent Events for chat interfaces</li>
            <li><strong>Health Monitoring:</strong> Built-in health checks and status endpoints</li>
            <li><strong>Modular Architecture:</strong> Easy to extend with custom agents and workflows</li>
          </ul>
        </div>
      </div>
    </section>
    <br>
  `;
  
  // Copy function
  window.copyEnvExample = function() {
    const envExample = document.getElementById('env-example').textContent;
    const copyButton = document.querySelector('#env-example').parentElement.querySelector('.copy-btn');
    const copyText = document.getElementById('copy-env-text');
    
    navigator.clipboard.writeText(envExample).then(() => {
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
