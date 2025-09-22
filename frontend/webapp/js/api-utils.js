/**
 * API Utilities Module
 * Handles API communication, logging, and common functions
 */

// API Configuration
const API_BASE = 'http://localhost:8000';

// Global state
let authToken = localStorage.getItem('authToken');

/**
 * Log API calls to the UI
 */
function logApiCall(method, url, status, body = null, response = null) {
    const logContainer = document.getElementById('apiLog');
    if (!logContainer) return;

    const timestamp = new Date().toLocaleTimeString();
    const statusColor = status === 'ERROR' ? '#721c24' : 
                       status >= 200 && status < 300 ? '#155724' : 
                       status >= 400 ? '#721c24' : '#856404';

    const newLogEntry = document.createElement('div');
    newLogEntry.className = 'log-entry';
    newLogEntry.innerHTML = `
        <div>
            <span class="log-method" style="color: ${statusColor}">[${method}]</span>
            <span style="color: ${statusColor}">${status}</span>
            <span>${url}</span>
        </div>
        ${body ? `<div class="log-body">Body: ${JSON.stringify(body)}</div>` : ''}
        ${response ? `<div class="log-body">Response: ${JSON.stringify(response)}</div>` : ''}
        <div class="log-body">Time: ${timestamp}</div>
    `;

    // Insert at the top
    logContainer.insertBefore(newLogEntry, logContainer.firstChild);

    // Keep only last 15 entries
    while (logContainer.children.length > 15) {
        logContainer.removeChild(logContainer.lastChild);
    }
}

/**
 * Make authenticated API request
 */
async function apiRequest(url, options = {}) {
    const defaultOptions = {
        headers: {
            'Content-Type': 'application/json',
        }
    };

    // Only add authorization header if we have a token and it's not explicitly disabled
    if (authToken && options.skipAuth !== true) {
        defaultOptions.headers['Authorization'] = `Bearer ${authToken}`;
    }

    const finalOptions = { ...defaultOptions, ...options };
    if (finalOptions.body && typeof finalOptions.body === 'object') {
        finalOptions.body = JSON.stringify(finalOptions.body);
    }

    try {
        const response = await fetch(`${API_BASE}${url}`, finalOptions);
        const data = await response.json().catch(() => null);
        
        logApiCall(
            options.method || 'GET', 
            url, 
            response.status, 
            options.body, 
            data
        );

        return { response, data };
    } catch (error) {
        logApiCall(options.method || 'GET', url, 'ERROR', options.body, { error: error.message });
        throw error;
    }
}

/**
 * Set authentication token
 */
function setAuthToken(token) {
    authToken = token;
    if (token) {
        localStorage.setItem('authToken', token);
    } else {
        localStorage.removeItem('authToken');
    }
}

/**
 * Clear authentication token
 */
function clearAuthToken() {
    authToken = null;
    localStorage.removeItem('authToken');
}

/**
 * Get current authentication token
 */
function getAuthToken() {
    return authToken;
}

/**
 * Check if user is authenticated
 */
function isAuthenticated() {
    return !!authToken;
}

/**
 * Handle API errors
 */
function handleApiError(error, context = '') {
    console.error(`API Error ${context}:`, error);
    const message = error.message || 'An unexpected error occurred';
    alert(`Error ${context}: ${message}`);
}

/**
 * Get current profile ID from context
 */
function getCurrentProfileId() {
    const profileInfo = document.getElementById('profileInfo');
    if (!profileInfo) return null;
    
    const links = profileInfo.querySelectorAll('a[onclick*="viewProfile"]');
    if (links.length > 0) {
        const onclick = links[0].getAttribute('onclick');
        const match = onclick.match(/viewProfile\((\d+)\)/);
        return match ? parseInt(match[1]) : null;
    }
    return null;
}

/**
 * Format date for display
 */
function formatDate(dateString) {
    return new Date(dateString).toLocaleDateString();
}

/**
 * Show loading state
 */
function showLoading(elementId) {
    const element = document.getElementById(elementId);
    if (element) {
        element.innerHTML = '<p>Loading...</p>';
    }
}

/**
 * Clear form fields
 */
function clearForm(formId) {
    const form = document.getElementById(formId);
    if (form) {
        const inputs = form.querySelectorAll('input, textarea, select');
        inputs.forEach(input => {
            if (input.type === 'checkbox') {
                input.checked = false;
            } else {
                input.value = '';
            }
        });
    }
}

// Export functions for use in other modules
window.API_UTILS = {
    API_BASE,
    logApiCall,
    apiRequest,
    setAuthToken,
    clearAuthToken,
    getAuthToken,
    isAuthenticated,
    handleApiError,
    getCurrentProfileId,
    formatDate,
    showLoading,
    clearForm
};
