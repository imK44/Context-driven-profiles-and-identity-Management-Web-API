/**
 * UI Utilities Module
 * Handles DOM manipulation, navigation, and UI updates
 */

/**
 * Update API methods display based on user state and current view
 */
function updateApiMethods(isLoggedIn = false, currentView = 'profile') {
    const apiMethodsContainer = document.getElementById('apiMethodsContainer');
    if (!apiMethodsContainer) return;
    
    if (!isLoggedIn) {
        apiMethodsContainer.innerHTML = `
            <div class="api-method">
                <h3>/api/token/</h3>
                <p><span class="method-badge">POST</span> Authenticate user and get JWT token</p>
                <p>Body: username, password</p>
            </div>

            <div class="api-method">
                <h3>/api/register/</h3>
                <p><span class="method-badge">POST</span> Create new user account</p>
                <p>Body: username, password, password_confirm, email</p>
            </div>

            <div class="api-method">
                <h3>/api/token/refresh/</h3>
                <p><span class="method-badge">POST</span> Refresh JWT token</p>
                <p>Body: refresh token</p>
            </div>
        `;
    } else if (currentView === 'profiles') {
        apiMethodsContainer.innerHTML = `
            <div class="api-method">
                <h3>/api/me/profiles/</h3>
                <p><span class="method-badge">GET</span> List user's profiles</p>
                <p><span class="method-badge">POST</span> Create new profile</p>
                <p>Auth: Bearer token required</p>
            </div>

            <div class="api-method">
                <h3>/api/me/profiles/{id}/</h3>
                <p><span class="method-badge">GET</span> Get specific profile</p>
                <p><span class="method-badge">PATCH</span> Update profile</p>
                <p><span class="method-badge">DELETE</span> Delete profile</p>
                <p>Auth: Bearer token required</p>
            </div>

            <div class="api-method">
                <h3>/api/me/profiles/{id}/connections/</h3>
                <p><span class="method-badge">GET</span> Get profile connections</p>
                <p><span class="method-badge">POST</span> Create connection</p>
                <p>Query params: ?status=pending&type=incoming&search=name</p>
                <p>Auth: Bearer token required</p>
            </div>

            <div class="api-method">
                <h3>/api/me/profiles/{id}/connections/{connection_id}/</h3>
                <p><span class="method-badge">GET</span> Get specific connection</p>
                <p><span class="method-badge">PATCH</span> Update connection status</p>
                <p><span class="method-badge">DELETE</span> Delete connection</p>
                <p>Auth: Bearer token required</p>
            </div>

            <div class="api-method">
                <h3>/api/me/profiles/{id}/visibility/</h3>
                <p><span class="method-badge">GET</span> Get visibility rules</p>
                <p><span class="method-badge">POST</span> Create visibility rule</p>
                <p>Auth: Bearer token required</p>
            </div>

            <div class="api-method">
                <h3>/api/me/profiles/{id}/visibility/{rule_id}/</h3>
                <p><span class="method-badge">GET</span> Get specific visibility rule</p>
                <p><span class="method-badge">PATCH</span> Update visibility rule</p>
                <p><span class="method-badge">DELETE</span> Delete visibility rule</p>
                <p>Auth: Bearer token required</p>
            </div>

            <div class="api-method">
                <h3>/api/me/profiles/{id}/information-requests/</h3>
                <p><span class="method-badge">GET</span> Get information requests</p>
                <p><span class="method-badge">POST</span> Create information request</p>
                <p>Auth: Bearer token required</p>
            </div>

            <div class="api-method">
                <h3>/api/me/profiles/{id}/information-requests/{request_id}/</h3>
                <p><span class="method-badge">GET</span> Get specific information request</p>
                <p><span class="method-badge">PATCH</span> Respond to information request</p>
                <p><span class="method-badge">DELETE</span> Cancel information request</p>
                <p>Auth: Bearer token required</p>
            </div>

            <div class="api-method">
                <h3>/api/me/profiles/{id}/search/</h3>
                <p><span class="method-badge">GET</span> Search profiles from profile context</p>
                <p>Query params: ?username=search_term</p>
                <p>Auth: Bearer token required</p>
            </div>
        `;
    } else {
        apiMethodsContainer.innerHTML = `
            <div class="api-method">
                <h3>/api/me/</h3>
                <p><span class="method-badge">GET</span> Get current user info</p>
                <p>Auth: Bearer token required</p>
            </div>

            <div class="api-method">
                <h3>/api/me/profiles/</h3>
                <p><span class="method-badge">GET</span> List user's profiles</p>
                <p><span class="method-badge">POST</span> Create new profile</p>
                <p>Auth: Bearer token required</p>
            </div>
        `;
    }
}

/**
 * Create status badge HTML
 */
function createStatusBadge(status) {
    const statusClass = `status-${status}`;
    return `<span class="status-badge ${statusClass}">${status}</span>`;
}

/**
 * Create list item HTML
 */
function createListItem(title, details, actions = '') {
    return `
        <div class="list-item">
            <h5>${title}</h5>
            ${details}
            ${actions ? `<div class="action-buttons">${actions}</div>` : ''}
        </div>
    `;
}

/**
 * Create form section HTML
 */
function createFormSection(title, formHtml) {
    return `
        <div class="form-section">
            <h4>${title}</h4>
            ${formHtml}
        </div>
    `;
}

/**
 * Create form group HTML
 */
function createFormGroup(label, inputHtml) {
    return `
        <div class="form-group">
            <label>${label}</label>
            ${inputHtml}
        </div>
    `;
}

/**
 * Create action buttons HTML
 */
function createActionButtons(buttons) {
    return `
        <div class="action-buttons">
            ${buttons}
        </div>
    `;
}

/**
 * Create navigation links HTML
 */
function createNavigationLinks(links) {
    return `
        <div class="links">
            ${links}
        </div>
    `;
}

/**
 * Show error message
 */
function showError(elementId, message) {
    const element = document.getElementById(elementId);
    if (element) {
        element.textContent = message;
    }
}

/**
 * Clear error messages
 */
function clearErrors() {
    const errorElements = document.querySelectorAll('.error');
    errorElements.forEach(element => {
        element.textContent = '';
    });
}

/**
 * Show confirmation dialog
 */
function confirmAction(message) {
    return confirm(message);
}

/**
 * Show prompt dialog
 */
function promptUser(message, defaultValue = '') {
    return prompt(message, defaultValue);
}

/**
 * Update element content safely
 */
function updateElementContent(elementId, content) {
    const element = document.getElementById(elementId);
    if (element) {
        element.innerHTML = content;
    }
}

/**
 * Get form data as object
 */
function getFormData(formId) {
    const form = document.getElementById(formId);
    if (!form) return {};
    
    const formData = new FormData(form);
    const data = {};
    
    for (let [key, value] of formData.entries()) {
        data[key] = value;
    }
    
    return data;
}

/**
 * Set form data from object
 */
function setFormData(formId, data) {
    const form = document.getElementById(formId);
    if (!form) return;
    
    Object.keys(data).forEach(key => {
        const input = form.querySelector(`[name="${key}"]`);
        if (input) {
            if (input.type === 'checkbox') {
                input.checked = data[key];
            } else {
                input.value = data[key];
            }
        }
    });
}

/**
 * Create filter tabs HTML
 */
function createFilterTabs(tabs) {
    return `
        <div class="filter-tabs">
            ${tabs.map(tab => `<button class="btn btn-small" onclick="${tab.onclick}">${tab.label}</button>`).join('')}
        </div>
    `;
}

/**
 * Create search section HTML
 */
function createSearchSection(placeholder, onSearchFunction) {
    return `
        <div class="search-section">
            <label>Search:</label> 
            <input type="text" id="searchInput" placeholder="${placeholder}" onkeyup="${onSearchFunction}(this.value)">
        </div>
    `;
}

// Export functions for use in other modules
window.UI_UTILS = {
    updateApiMethods,
    createStatusBadge,
    createListItem,
    createFormSection,
    createFormGroup,
    createActionButtons,
    createNavigationLinks,
    showError,
    clearErrors,
    confirmAction,
    promptUser,
    updateElementContent,
    getFormData,
    setFormData,
    createFilterTabs,
    createSearchSection
};

