/**
 * Information Requests Module
 * Handles information request system (send, respond, view)
 */

/**
 * View information requests for a profile
 */
async function viewInformationRequests(profileId) {
    if (!window.API_UTILS.isAuthenticated()) return;

    try {
        const { response, data } = await window.API_UTILS.apiRequest(`/api/me/profiles/${profileId}/information-requests/`);

        if (response.ok) {
            let requestsHtml = `
                <h3>Information Requests</h3>
                
                ${window.UI_UTILS.createFormSection('Send Information Request', `
                    <div class="form-group">
                        <label>Target Profile (Public ID):</label>
                        <input type="text" id="requestTarget" placeholder="e.g., AbC123XyZ">
                    </div>
                    <div class="form-group">
                        <label>Requested Attribute:</label>
                        <input type="text" id="requestAttribute" placeholder="e.g., phone, email, skills">
                    </div>
                    <div class="form-group">
                        <label>Template:</label>
                        <select id="requestTemplate">
                            <option value="custom">Custom Request</option>
                            <option value="job_application">Job Application</option>
                            <option value="project_collaboration">Project Collaboration</option>
                            <option value="business_inquiry">Business Inquiry</option>
                            <option value="networking">Networking</option>
                        </select>
                    </div>
                    <div class="form-group">
                        <label>Message:</label>
                        <textarea id="requestMessage" placeholder="Optional message explaining the request"></textarea>
                    </div>
                    ${window.UI_UTILS.createActionButtons(`<button class="btn btn-small" onclick="sendInformationRequest(${profileId})">Send Request</button>`)}
                `)}
                
                <div id="requestsList">
                    <!-- Information requests will be loaded here -->
                </div>
            `;
            
            window.UI_UTILS.updateElementContent('profileInfo', requestsHtml + 
                window.UI_UTILS.createNavigationLinks(`<a class="link" onclick="viewProfile(${profileId})">← back to profile</a> | <a class="link" onclick="logout()">logout</a>`));
            
            // Load information requests
            loadInformationRequests(profileId);
        }
    } catch (error) {
        window.API_UTILS.handleApiError(error, 'loading information requests');
    }
}

/**
 * Load information requests
 */
async function loadInformationRequests(profileId) {
    if (!window.API_UTILS.isAuthenticated()) return;

    try {
        const { response, data } = await window.API_UTILS.apiRequest(`/api/me/profiles/${profileId}/information-requests/`);

        if (response.ok) {
            console.log('Information requests data:', data);
            // The API returns {requests: [...], count: N, filters: {...}}
            const requests = data.requests || [];
            console.log('Processed requests:', requests);
            let requestsHtml = '<h4>Current Requests</h4>';
            
            if (requests.length === 0) {
                requestsHtml += '<p>No information requests found.</p>';
            } else {
                requests.forEach(request => {
                    console.log('Processing request:', request);
                    const statusBadge = window.UI_UTILS.createStatusBadge(request.status);
                    const actions = getRequestActions(request, profileId);
                    
                    // Determine the display name based on the current user's profile
                    const displayName = request.requester_profile_name || request.receiver_profile_name || 'Unknown';
                    
                    let details = `
                        <p><strong>Attribute:</strong> ${request.requested_attribute || 'Unknown'}</p>
                        <p><strong>Template:</strong> ${request.template || 'Unknown'}</p>
                        <p><strong>Status:</strong> ${statusBadge}</p>
                        <p><strong>Message:</strong> ${request.message || 'No message'}</p>
                        <p><strong>Created:</strong> ${request.created_at ? window.API_UTILS.formatDate(request.created_at) : 'Unknown'}</p>
                    `;
                    
                    if (request.response_data) {
                        details += `<p><strong>Response:</strong> ${JSON.stringify(request.response_data)}</p>`;
                    }
                    
                    // Create clickable link to specific request (only if request.id exists)
                    const requestTitle = request.id ? 
                        `<a class="link" onclick="viewSpecificRequest(${request.id}, ${profileId})">${displayName}</a>` : 
                        displayName;
                    
                    requestsHtml += window.UI_UTILS.createListItem(
                        requestTitle,
                        details,
                        actions
                    );
                });
            }
            
            window.UI_UTILS.updateElementContent('requestsList', requestsHtml);
        }
    } catch (error) {
        window.API_UTILS.handleApiError(error, 'loading information requests');
    }
}

/**
 * Get request action buttons based on status and context
 */
function getRequestActions(request, profileId) {
    let actions = '';
    
    // Only add actions if request.id exists
    if (!request.id) {
        return actions;
    }
    
    // In the general list, only show a "View Details" link
    // Action buttons (Accept/Deny/Cancel) will be shown in the specific request view
    actions += `<button class="btn btn-small" onclick="viewSpecificRequest(${request.id}, ${profileId})">View Details</button>`;
    
    return actions;
}

/**
 * Send information request
 */
async function sendInformationRequest(profileId) {
    if (!window.API_UTILS.isAuthenticated()) return;

    const target = document.getElementById('requestTarget').value.trim();
    const attribute = document.getElementById('requestAttribute').value.trim();
    const template = document.getElementById('requestTemplate').value;
    const message = document.getElementById('requestMessage').value.trim();

    if (!target || !attribute) {
        alert('Please fill in both target and attribute');
        return;
    }

    try {
        const { response, data } = await window.API_UTILS.apiRequest(`/api/me/profiles/${profileId}/information-requests/`, {
            method: 'POST',
            body: {
                receiver_profile_public_id: target,
                requested_attribute: attribute,
                template: template,
                message: message
            }
        });

        if (response.ok) {
            // Clear form
            document.getElementById('requestTarget').value = '';
            document.getElementById('requestAttribute').value = '';
            document.getElementById('requestTemplate').value = 'custom';
            document.getElementById('requestMessage').value = '';
            
            // Reload requests
            loadInformationRequests(profileId);
        } else {
            alert('Error sending information request: ' + (data.detail || JSON.stringify(data)));
        }
    } catch (error) {
        window.API_UTILS.handleApiError(error, 'sending information request');
    }
}

/**
 * Respond to information request (legacy function - kept for compatibility)
 */
async function respondToRequest(requestId, approved) {
    if (!window.API_UTILS.isAuthenticated()) return;

    const responseData = window.UI_UTILS.promptUser('Enter the information to share (or leave empty to deny):');
    if (responseData === null) return; // User cancelled

    try {
        const profileId = window.API_UTILS.getCurrentProfileId();
        const { response, data } = await window.API_UTILS.apiRequest(`/api/me/profiles/${profileId}/information-requests/${requestId}/`, {
            method: 'PATCH',
            body: {
                status: approved ? 'completed' : 'denied',
                response_data: responseData ? { value: responseData } : null
            }
        });

        if (response.ok) {
            // Reload requests
            if (profileId) {
                loadInformationRequests(profileId);
            }
        } else {
            alert('Error responding to request: ' + (data.detail || JSON.stringify(data)));
        }
    } catch (error) {
        window.API_UTILS.handleApiError(error, 'responding to request');
    }
}

/**
 * Respond to information request using UI form
 */
async function respondToRequestWithForm(requestId, profileId, approved) {
    if (!window.API_UTILS.isAuthenticated()) return;

    const responseDataElement = document.getElementById('responseData');
    const responseData = responseDataElement ? responseDataElement.value.trim() : '';

    // For approval, require response data
    if (approved && !responseData) {
        alert('Please enter the information to share before approving.');
        return;
    }

    try {
        const { response, data } = await window.API_UTILS.apiRequest(`/api/me/profiles/${profileId}/information-requests/${requestId}/`, {
            method: 'PATCH',
            body: {
                status: approved ? 'completed' : 'denied',
                response_data: responseData ? { value: responseData } : null
            }
        });

        if (response.ok) {
            // Reload the specific request view to show updated status
            viewSpecificRequest(requestId, profileId);
        } else {
            alert('Error responding to request: ' + (data.detail || JSON.stringify(data)));
        }
    } catch (error) {
        window.API_UTILS.handleApiError(error, 'responding to request');
    }
}

/**
 * View specific information request
 */
async function viewSpecificRequest(requestId, profileId) {
    if (!window.API_UTILS.isAuthenticated()) return;
    
    // Prevent calling with undefined requestId
    if (!requestId || requestId === 'undefined') {
        console.error('Cannot view request: requestId is undefined');
        return;
    }

    try {
        const { response, data } = await window.API_UTILS.apiRequest(`/api/me/profiles/${profileId}/information-requests/${requestId}/`);

        if (response.ok) {
            const request = data;
            const statusBadge = window.UI_UTILS.createStatusBadge(request.status);
            
            let details = `
                <h3>Information Request Details</h3>
                <div class="request-details">
                    <p><strong>Request ID:</strong> ${request.id || 'Unknown'}</p>
                    <p><strong>From:</strong> ${request.requester_profile_name || 'Unknown'}</p>
                    <p><strong>To:</strong> ${request.receiver_profile_name || 'Unknown'}</p>
                    <p><strong>Attribute:</strong> ${request.requested_attribute || 'Unknown'}</p>
                    <p><strong>Template:</strong> ${request.template || 'Unknown'}</p>
                    <p><strong>Status:</strong> ${statusBadge}</p>
                    <p><strong>Message:</strong> ${request.message || 'No message'}</p>
                    <p><strong>Created:</strong> ${request.created_at ? window.API_UTILS.formatDate(request.created_at) : 'Unknown'}</p>
            `;
            
            if (request.response_data) {
                details += `<p><strong>Response:</strong> ${JSON.stringify(request.response_data)}</p>`;
            }
            
            if (request.responded_at) {
                details += `<p><strong>Responded:</strong> ${window.API_UTILS.formatDate(request.responded_at)}</p>`;
            }
            
            details += `</div>`;
            
            // Add action buttons and response form for active requests
            let actionSection = '';
            if (request.status === 'active') {
                actionSection = `
                    <div class="request-actions">
                        <h4>Respond to Request</h4>
                        <div class="form-group">
                            <label>Response Data:</label>
                            <textarea id="responseData" placeholder="Enter the information to share (e.g., phone number, email, etc.)"></textarea>
                        </div>
                        <div class="action-buttons">
                            <button class="btn btn-small" onclick="respondToRequestWithForm(${request.id}, ${profileId}, true)">Approve & Send</button>
                            <button class="btn btn-small" onclick="respondToRequestWithForm(${request.id}, ${profileId}, false)">Deny</button>
                            <button class="btn btn-small" onclick="deleteInformationRequest(${request.id}, ${profileId})" style="background: #f8d7da; color: #721c24;">Cancel Request</button>
                        </div>
                    </div>
                `;
            }
            
            window.UI_UTILS.updateElementContent('profileInfo', details + actionSection + 
                window.UI_UTILS.createNavigationLinks(`<a class="link" onclick="viewInformationRequests(${profileId})">← back to requests</a> | <a class="link" onclick="logout()">logout</a>`));
        }
    } catch (error) {
        window.API_UTILS.handleApiError(error, 'loading specific information request');
    }
}

/**
 * Delete information request
 */
async function deleteInformationRequest(requestId, profileId = null) {
    if (!window.API_UTILS.isAuthenticated()) return;

    if (!window.UI_UTILS.confirmAction('Are you sure you want to cancel this information request?')) {
        return;
    }

    try {
        // Use provided profileId or get from current context
        const currentProfileId = profileId || window.API_UTILS.getCurrentProfileId();
        const { response } = await window.API_UTILS.apiRequest(`/api/me/profiles/${currentProfileId}/information-requests/${requestId}/`, {
            method: 'DELETE'
        });

        if (response.ok) {
            // If we're in the specific request view, go back to the list
            if (profileId) {
                viewInformationRequests(profileId);
            } else {
                // Reload requests list
                loadInformationRequests(currentProfileId);
            }
        } else {
            const data = await response.json();
            alert('Error deleting information request: ' + (data.detail || JSON.stringify(data)));
        }
    } catch (error) {
        window.API_UTILS.handleApiError(error, 'deleting information request');
    }
}

// Export functions for use in other modules
window.INFORMATION_REQUESTS = {
    viewInformationRequests,
    loadInformationRequests,
    sendInformationRequest,
    respondToRequest,
    respondToRequestWithForm,
    viewSpecificRequest,
    deleteInformationRequest
};
