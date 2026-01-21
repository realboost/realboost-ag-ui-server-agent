/**
 * Main JavaScript for Copilot Server Agent
 * Handles global utilities and initialization
 */

// Generate dynamic base URL from current location
function getBaseUrl() {
  return `${window.location.protocol}//${window.location.host}`;
}

// Initialize on page load
document.addEventListener('DOMContentLoaded', function() {
  console.log('Copilot Server Agent initialized');
  console.log('Base URL:', getBaseUrl());
});

// Global utility functions
window.formatTimestamp = function(timestamp) {
  return new Date(timestamp).toLocaleString();
};

window.copyToClipboard = function(text) {
  return navigator.clipboard.writeText(text);
};
