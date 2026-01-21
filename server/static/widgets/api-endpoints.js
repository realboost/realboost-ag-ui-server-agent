/**
 * API Endpoints Widget
 * Displays available API endpoints and documentation links
 */

(function() {
  const apiEndpointsWidget = document.getElementById('api-endpoints-widget');
  
  if (!apiEndpointsWidget) return;
  
  apiEndpointsWidget.innerHTML = `
    <section class="personal-info">
      <h2 class="section-title">API Endpoints & Documentation</h2>
      <p class="section-description">
        Explore the A2A protocol endpoints, agent cards, and workflow orchestration APIs.
      </p>

      <div class="form-group">
        <div class="form-actions">
          <a href="/api" class="btn btn-primary" style="text-decoration: none;">API Documentation</a>
          <a href="/health" class="btn btn-secondary" style="text-decoration: none; margin-left: 10px;">Health Status</a>
          <a href="/.well-known/agent-card.json" class="btn btn-secondary" style="text-decoration: none; margin-left: 10px;" target="_blank">A2A Agent Card</a>
        </div>
      </div>
    </section>
    <br>
  `;
})();
