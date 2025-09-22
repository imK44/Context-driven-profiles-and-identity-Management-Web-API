/**
 * Visibility Rules Module
 * Handles attribute visibility management
 */

/**
 * View visibility rules for a profile
 */
async function viewVisibility(profileId) {
    if (!window.API_UTILS.isAuthenticated()) return;

    try {
        const { response, data } = await window.API_UTILS.apiRequest(`/api/me/profiles/${profileId}/visibility/`);

        if (response.ok) {
            let visibilityHtml = `
                <h3>Hide Attributes from Specific Profiles</h3>
                
                ${window.UI_UTILS.createFormSection('Hide Attribute from Profile', `
                    <div class="form-group">
                        <label>Profile Public ID:</label>
                        <input type="text" id="visibilityViewer" placeholder="e.g., AbC123XyZ">
                    </div>
                    <div class="form-group">
                        <label>Attribute to Hide:</label>
                        <input type="text" id="visibilityAttribute" placeholder="e.g., phone, email, skills">
                    </div>
                    ${window.UI_UTILS.createActionButtons(`<button class="btn btn-small" onclick="createVisibilityRule(${profileId})">Hide Attribute</button>`)}
                `)}
                
                <div id="visibilityList">
                    <!-- Visibility rules will be loaded here -->
                </div>
            `;
            
            window.UI_UTILS.updateElementContent('profileInfo', visibilityHtml + 
                window.UI_UTILS.createNavigationLinks(`<a class="link" onclick="viewProfile(${profileId})">← back to profile</a> | <a class="link" onclick="logout()">logout</a>`));
            
            // Load visibility rules
            loadVisibilityRules(profileId);
        }
    } catch (error) {
        window.API_UTILS.handleApiError(error, 'loading visibility rules');
    }
}

/**
 * Load visibility rules
 */
async function loadVisibilityRules(profileId) {
    if (!window.API_UTILS.isAuthenticated()) return;

    try {
        const { response, data } = await window.API_UTILS.apiRequest(`/api/me/profiles/${profileId}/visibility/`);

        if (response.ok) {
            const rules = data.results || data;
            let rulesHtml = '<h4>Current Rules</h4>';
            
            if (rules.length === 0) {
                rulesHtml += '<p>No hidden attributes found.</p>';
            } else {
                rulesHtml += '<h4>Currently Hidden Attributes:</h4>';
                rules.forEach(rule => {
                    const actions = `
                        <button class="btn btn-small" onclick="deleteVisibilityRule(${rule.id})" style="background: #f8d7da; color: #721c24;">Remove Hide</button>
                    `;
                    
                    rulesHtml += window.UI_UTILS.createListItem(
                        `${rule.attribute_name} hidden from @${rule.viewer_profile_username}`,
                        `
                            <p><strong>Profile:</strong> @${rule.viewer_profile_username} (${rule.viewer_profile_public_id})</p>
                            <p><strong>Hidden Attribute:</strong> ${rule.attribute_name}</p>
                            <p><strong>Created:</strong> ${window.API_UTILS.formatDate(rule.created_at)}</p>
                        `,
                        actions
                    );
                });
            }
            
            window.UI_UTILS.updateElementContent('visibilityList', rulesHtml);
        }
    } catch (error) {
        window.API_UTILS.handleApiError(error, 'loading visibility rules');
    }
}

/**
 * Create visibility rule
 */
async function createVisibilityRule(profileId) {
    if (!window.API_UTILS.isAuthenticated()) return;

    const viewer = document.getElementById('visibilityViewer').value.trim();
    const attribute = document.getElementById('visibilityAttribute').value.trim();

    if (!viewer || !attribute) {
        alert('Please fill in both profile public ID and attribute');
        return;
    }

    try {
        // First get the profile data to get the public_id
        const { response: profileResponse, data: profileData } = await window.API_UTILS.apiRequest(`/api/me/profiles/${profileId}/`);
        
        if (!profileResponse.ok) {
            alert('Error getting profile data');
            return;
        }

        const { response, data } = await window.API_UTILS.apiRequest(`/api/me/profiles/${profileId}/visibility/`, {
            method: 'POST',
            body: {
                profile_public_id: profileData.public_id,
                viewer_profile_public_id: viewer,
                attribute_name: attribute,
                is_visible: false  // Always hide the attribute
            }
        });

        if (response.ok) {
            // Clear form
            document.getElementById('visibilityViewer').value = '';
            document.getElementById('visibilityAttribute').value = '';
            
            // Reload rules
            loadVisibilityRules(profileId);
        } else {
            alert('Error creating visibility rule: ' + (data?.detail || JSON.stringify(data || {})));
        }
    } catch (error) {
        window.API_UTILS.handleApiError(error, 'creating visibility rule');
    }
}


/**
 * Delete visibility rule
 */
async function deleteVisibilityRule(ruleId) {
    if (!window.API_UTILS.isAuthenticated()) return;

    if (!window.UI_UTILS.confirmAction('Are you sure you want to stop hiding this attribute from this profile?')) {
        return;
    }

    try {
        const { response } = await window.API_UTILS.apiRequest(`/api/me/visibility/${ruleId}/`, {
            method: 'DELETE'
        });

        if (response.ok) {
            // Reload visibility rules
            const profileId = window.API_UTILS.getCurrentProfileId();
            if (profileId) {
                loadVisibilityRules(profileId);
            }
        } else {
            const data = await response.json();
            alert('Error deleting visibility rule: ' + (data.detail || JSON.stringify(data)));
        }
    } catch (error) {
        window.API_UTILS.handleApiError(error, 'deleting visibility rule');
    }
}

// Export functions for use in other modules
window.VISIBILITY = {
    viewVisibility,
    loadVisibilityRules,
    createVisibilityRule,
    deleteVisibilityRule
};

