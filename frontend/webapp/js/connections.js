/**
 * Connection Management Module
 * Handles connection requests, status updates, and filtering
 */

/**
 * View connections for a profile
 */
async function viewConnections(profileId) {
    if (!window.API_UTILS.isAuthenticated()) return;

    try {
        const { response, data } = await window.API_UTILS.apiRequest(`/api/me/profiles/${profileId}/connections/`);

        if (response.ok) {
            let connectionsHtml = `
                <h3>Profile Connections</h3>
                ${window.UI_UTILS.createFilterTabs([
                    { label: 'All', onclick: `filterConnections(${profileId}, 'all')` },
                    { label: 'Incoming', onclick: `filterConnections(${profileId}, 'incoming')` },
                    { label: 'Outgoing', onclick: `filterConnections(${profileId}, 'outgoing')` },
                    { label: 'Connected', onclick: `filterConnections(${profileId}, 'connected')` },
                    { label: 'Pending', onclick: `filterConnections(${profileId}, 'pending')` },
                    { label: 'Rejected', onclick: `filterConnections(${profileId}, 'rejected')` },
                    { label: 'Blocked', onclick: `filterConnections(${profileId}, 'blocked')` }
                ])}
                
                ${window.UI_UTILS.createFormSection('Send Connection Request', `
                    <div class="form-group">
                        <label>Target Profile (Public ID):</label>
                        <input type="text" id="connectionTarget" placeholder="e.g., AbC123XyZ">
                    </div>
                    ${window.UI_UTILS.createActionButtons(`<button class="btn btn-small" onclick="sendConnectionRequest(${profileId})">Send Request</button>`)}
                `)}
                
                <div id="connectionsList">
                    <!-- Connections will be loaded here -->
                </div>
            `;
            
            window.UI_UTILS.updateElementContent('profileInfo', connectionsHtml + 
                window.UI_UTILS.createNavigationLinks(`<a class="link" onclick="viewProfile(${profileId})">← back to profile</a> | <a class="link" onclick="logout()">logout</a>`));
            
            // Load connections
            loadConnectionsList(profileId, 'all');
        }
    } catch (error) {
        window.API_UTILS.handleApiError(error, 'loading connections');
    }
}

/**
 * Load connections list with filtering
 */
async function loadConnectionsList(profileId, filter = 'all') {
    if (!window.API_UTILS.isAuthenticated()) return;

    try {
        let url = `/api/me/profiles/${profileId}/connections/`;
        if (filter !== 'all') {
            // Use query parameters for filtering
            if (filter === 'incoming' || filter === 'outgoing') {
                url += `?type=${filter}`;
            } else if (['pending', 'connected', 'rejected', 'blocked'].includes(filter)) {
                url += `?status=${filter}`;
            }
        }

        const { response, data } = await window.API_UTILS.apiRequest(url);

        if (response.ok) {
            // Debug: Log the actual API response
            console.log('Connections API Response:', data);
            
            // The API returns {profile: {...}, connections: {...}, recent_activity: [...]}
            // The actual connection objects are in recent_activity
            let connections = data.recent_activity || [];
            if (!Array.isArray(connections)) {
                console.log('Recent activity is not an array:', connections);
                connections = [];
            }
            
            console.log('Processed connections:', connections);
            
            let connectionsHtml = '<h4>Connections</h4>';
            
            if (connections.length === 0) {
                connectionsHtml += '<p>No connections found.</p>';
            } else {
                connections.forEach(connection => {
                    const statusBadge = window.UI_UTILS.createStatusBadge(connection.status);
                    const actions = getConnectionActions(connection, profileId);
                    
                    // Make profile name clickable
                    const clickableProfileName = `<a href="#" onclick="viewPublicProfile(${connection.profile_id}); return false;" style="color: black; text-decoration: underline; font-weight: bold;">${connection.profile_name}</a>`;
                    
                    connectionsHtml += window.UI_UTILS.createListItem(
                        clickableProfileName,
                        `
                            <p><strong>Username:</strong> @${connection.profile_username}</p>
                            <p><strong>Public ID:</strong> ${connection.profile_public_id}</p>
                            <p><strong>Status:</strong> ${statusBadge}</p>
                            <p><strong>Direction:</strong> ${connection.direction}</p>
                            <p><strong>Updated:</strong> ${window.API_UTILS.formatDate(connection.updated_at)}</p>
                        `,
                        actions
                    );
                });
            }
            
            window.UI_UTILS.updateElementContent('connectionsList', connectionsHtml);
            
            // Update active filter button
            updateActiveFilterButton(filter);
        }
    } catch (error) {
        window.API_UTILS.handleApiError(error, 'loading connections list');
    }
}

/**
 * Update active filter button
 */
function updateActiveFilterButton(activeFilter) {
    // Remove active class from all filter buttons
    const filterButtons = document.querySelectorAll('.filter-tabs .btn');
    filterButtons.forEach(button => {
        button.classList.remove('active');
    });
    
    // Add active class to the current filter button
    const activeButton = document.querySelector(`[onclick*="filterConnections"][onclick*="${activeFilter}"]`);
    if (activeButton) {
        activeButton.classList.add('active');
    }
}

/**
 * Get connection action buttons based on status and context
 */
function getConnectionActions(connection, profileId) {
    let actions = '';
    
    // Debug: Log connection data
    console.log('Connection data for actions:', connection);
    
    // Use connection_id from the API response structure
    const connectionId = connection.connection_id || connection.id;
    console.log('Using connection ID:', connectionId);
    
    // Show action buttons based on connection status and user role
    if (connection.status === 'pending') {
        // For pending connections, show accept/reject/block buttons
        actions += `
            <button class="btn btn-small" onclick="updateConnectionStatus(${connectionId}, ${profileId}, 'connected')">Accept</button>
            <button class="btn btn-small" onclick="updateConnectionStatus(${connectionId}, ${profileId}, 'rejected')">Reject</button>
            <button class="btn btn-small" onclick="updateConnectionStatus(${connectionId}, ${profileId}, 'blocked')">Block</button>
        `;
    } else if (connection.status === 'connected') {
        // For connected connections, show block option
        actions += `
            <button class="btn btn-small" onclick="updateConnectionStatus(${connectionId}, ${profileId}, 'blocked')">Block</button>
        `;
    }
    
    // Always show delete button (except for blocked connections)
    if (connection.status !== 'blocked') {
        actions += `<button class="btn btn-small" onclick="deleteConnection(${connectionId}, ${profileId})" style="background: #f8d7da; color: #721c24;">Delete</button>`;
    }
    
    return actions;
}

/**
 * Filter connections
 */
function filterConnections(profileId, filter) {
    loadConnectionsList(profileId, filter);
}

/**
 * Send connection request
 */
async function sendConnectionRequest(profileId) {
    if (!window.API_UTILS.isAuthenticated()) return;

    const target = document.getElementById('connectionTarget').value.trim();
    if (!target) {
        alert('Please enter a target profile');
        return;
    }

    try {
        const { response, data } = await window.API_UTILS.apiRequest(`/api/me/profiles/${profileId}/connections/`, {
            method: 'POST',
            body: { to_profile: target }
        });

        if (response.ok) {
            document.getElementById('connectionTarget').value = '';
            loadConnectionsList(profileId, 'all');
        } else {
            alert('Error sending connection request: ' + (data.detail || JSON.stringify(data)));
        }
    } catch (error) {
        window.API_UTILS.handleApiError(error, 'sending connection request');
    }
}


/**
 * Delete connection
 */
async function deleteConnection(connectionId) {
    if (!window.API_UTILS.isAuthenticated()) return;

    if (!window.UI_UTILS.confirmAction('Are you sure you want to delete this connection?')) {
        return;
    }

    try {
        const { response } = await window.API_UTILS.apiRequest(`/api/me/connections/${connectionId}/`, {
            method: 'DELETE'
        });

        if (response.ok) {
            // Reload connections
            const profileId = window.API_UTILS.getCurrentProfileId();
            if (profileId) {
                loadConnectionsList(profileId, 'all');
            }
        } else {
            const data = await response.json();
            alert('Error deleting connection: ' + (data.detail || JSON.stringify(data)));
        }
    } catch (error) {
        window.API_UTILS.handleApiError(error, 'deleting connection');
    }
}

/**
 * Update connection status (PATCH)
 */
async function updateConnectionStatus(connectionId, profileId, newStatus) {
    if (!window.API_UTILS.isAuthenticated()) return;

    try {
        const { response, data } = await window.API_UTILS.apiRequest(`/api/me/profiles/${profileId}/connections/${connectionId}/`, {
            method: 'PATCH',
            body: { status: newStatus }
        });

        if (response.ok) {
            // Get current active filter to reload with same filter
            const activeButton = document.querySelector('.filter-tabs .btn.active');
            const currentFilter = activeButton ? activeButton.textContent.toLowerCase() : 'all';
            
            // Reload connections with current filter
            loadConnectionsList(profileId, currentFilter);
        } else {
            alert('Error updating connection status: ' + (data.detail || JSON.stringify(data)));
        }
    } catch (error) {
        window.API_UTILS.handleApiError(error, 'updating connection status');
    }
}

/**
 * Delete connection (DELETE)
 */
async function deleteConnection(connectionId, profileId) {
    if (!window.API_UTILS.isAuthenticated()) return;

    if (!window.UI_UTILS.confirmAction('Are you sure you want to delete this connection?')) {
        return;
    }

    try {
        const { response } = await window.API_UTILS.apiRequest(`/api/me/profiles/${profileId}/connections/${connectionId}/`, {
            method: 'DELETE'
        });

        if (response.ok) {
            // Reload connections
            loadConnectionsList(profileId, 'all');
        } else {
            const data = await response.json();
            alert('Error deleting connection: ' + (data.detail || JSON.stringify(data)));
        }
    } catch (error) {
        window.API_UTILS.handleApiError(error, 'deleting connection');
    }
}

// Export functions for use in other modules
window.CONNECTIONS = {
    viewConnections,
    loadConnectionsList,
    filterConnections,
    sendConnectionRequest,
    updateConnectionStatus,
    deleteConnection
};

