/**
 * System Status Widget
 * Displays real-time system health and subsystem status
 */

(function() {
  const systemStatusWidget = document.getElementById('system-status-widget');
  
  if (!systemStatusWidget) return;
  
  systemStatusWidget.innerHTML = `
    <section class="personal-info">
      <h2 class="section-title">System Status Dashboard</h2>
      <p class="section-description">
        Live monitoring of all subsystems and services. Updates every 30 seconds.
      </p>

      <div id="status-loading" style="text-align: center; padding: 20px;">
        <div class="loading-spinner"></div>
        <p>Loading system status...</p>
      </div>

      <div id="status-dashboard" style="display: none;">
        <!-- Overall Status -->
        <div id="overall-status" class="status-card" style="margin-bottom: 20px;">
          <div style="display: flex; justify-content: space-between; align-items: center;">
            <div>
              <h3 style="margin: 0; font-size: 18px;">Overall Status</h3>
              <p id="status-timestamp" style="margin: 5px 0 0 0; color: #666; font-size: 12px;"></p>
            </div>
            <div id="overall-badge"></div>
          </div>
        </div>

        <!-- Subsystems Grid -->
        <div class="status-grid">
          <div id="azure-openai-card" class="subsystem-card"></div>
          <div id="embedding-card" class="subsystem-card"></div>
          <div id="database-card" class="subsystem-card"></div>
          <div id="agent-card" class="subsystem-card"></div>
        </div>
      </div>
    </section>
    <br>
  `;
  
  // System Status Functions
  async function fetchHealthStatus() {
    try {
      const response = await fetch('/health');
      const data = await response.json();
      
      document.getElementById('status-loading').style.display = 'none';
      document.getElementById('status-dashboard').style.display = 'block';
      
      updateOverallStatus(data);
      
      const azureOpenAIStatus = {...data.subsystems.azure_openai};
      if (!azureOpenAIStatus.endpoint_configured || !azureOpenAIStatus.api_key_configured) {
        azureOpenAIStatus.status = 'DEGRADED';
      }
      
      updateSubsystemCard('azure-openai-card', 'Azure OpenAI', azureOpenAIStatus, {
        'Endpoint': azureOpenAIStatus.endpoint_configured ? 'Configured' : 'Missing (LLM_ENDPOINT)',
        'API Key': azureOpenAIStatus.api_key_configured ? 'Configured' : 'Missing (LLM_KEY)',
        'Deployment': azureOpenAIStatus.deployment
      });
      
      const embeddingStatus = {...data.subsystems.embedding_service};
      if (!embeddingStatus.base_url_configured || !embeddingStatus.api_key_configured) {
        embeddingStatus.status = 'DEGRADED';
      }
      
      updateSubsystemCard('embedding-card', 'Embedding Service', embeddingStatus, {
        'Base URL': embeddingStatus.base_url_configured ? 'Configured' : 'Missing (EMBEDDING_BASE_URL)',
        'API Key': embeddingStatus.api_key_configured ? 'Configured' : 'Missing (EMBEDDING_API_KEY)',
        'Provider': embeddingStatus.provider
      });
      
      const databaseStatus = {...data.subsystems.database};
      if (!databaseStatus.password_configured) {
        databaseStatus.status = 'DEGRADED';
      }
      
      updateSubsystemCard('database-card', 'Database', databaseStatus, {
        'Host': databaseStatus.host,
        'Port': databaseStatus.port,
        'Password': databaseStatus.password_configured ? 'Configured' : 'Missing (DB_PASSWORD)'
      });
      
      const agentStatusUpdate = data.subsystems.agent || {status: 'UP'};
      
      updateSubsystemCard('agent-card', 'Agent Config', agentStatusUpdate, {
        'Agent ID': data.subsystems.agent.id,
        'Agent Name': data.subsystems.agent.name,
        'Timeout': data.subsystems.agent.timeout + 's'
      });
      
    } catch (error) {
      console.error('Error fetching health status:', error);
      document.getElementById('status-loading').innerHTML = 
        '<p style="color: #dc3545;">Failed to load system status</p>';
    }
  }
  
  function updateOverallStatus(data) {
    const badge = document.getElementById('overall-badge');
    const timestamp = document.getElementById('status-timestamp');
    
    const statusClass = data.status.toLowerCase();
    badge.innerHTML = `<span class="status-badge ${statusClass}">${data.status}</span>`;
    
    const date = new Date(data.timestamp);
    timestamp.textContent = `Last updated: ${date.toLocaleString()} • Version ${data.version} • ${data.environment}`;
  }
  
  function updateSubsystemCard(cardId, title, subsystem, details) {
    const card = document.getElementById(cardId);
    const statusClass = subsystem.status.toLowerCase();
    
    let detailsHtml = '';
    for (const [label, value] of Object.entries(details)) {
      detailsHtml += `
        <div class="status-detail">
          <span class="status-detail-label">${label}:</span>
          <span class="status-detail-value">${value}</span>
        </div>
      `;
    }
    
    card.innerHTML = `
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px;">
        <h4>${title}</h4>
        <span class="status-icon ${statusClass}"></span>
      </div>
      <div style="margin-bottom: 12px;">
        <span class="status-badge ${statusClass}">${subsystem.status}</span>
      </div>
      ${detailsHtml}
    `;
  }
  
  // Initial load
  fetchHealthStatus();
  
  // Auto-refresh every 30 seconds
  setInterval(fetchHealthStatus, 30000);
})();
