/**
 * Profile Management Module
 * Handles profile CRUD operations
 */

/**
 * Load profiles list
 */
async function loadProfiles() {
    if (!window.API_UTILS.isAuthenticated()) return;

    try {
        const { response, data } = await window.API_UTILS.apiRequest('/api/me/profiles/');

        if (response.ok) {
            // Remove profile view layout classes and search column
            const mainContainer = document.querySelector('.main-container');
            if (mainContainer) {
                mainContainer.classList.remove('profile-view-layout');
            }
            
            const uiBlock = document.querySelector('.ui-block');
            if (uiBlock) {
                uiBlock.classList.remove('profile-view');
            }
            
            const searchColumn = document.querySelector('.search-column');
            if (searchColumn) {
                searchColumn.remove();
            }
            
            const profiles = data.results || data;
            let profilesHtml = '<h3>Your Profiles</h3>';
            
            if (profiles.length === 0) {
                profilesHtml += '<p>No profiles found.</p>';
            } else {
                profilesHtml += '<ul>';
                profiles.forEach(profile => {
                    const tagsHtml = profile.tags && profile.tags.length > 0 
                        ? ` <span style="font-size: 11px; color: #666;">[${profile.tags.map(t => t.name).join(', ')}]</span>`
                        : '';
                    profilesHtml += `<li><a onclick="viewProfile(${profile.id})"><strong>${profile.name}</strong> (@${profile.username}) - ID: ${profile.public_id}${tagsHtml}</a></li>`;
                });
                profilesHtml += '</ul>';
            }
            
            // Add profile creation form
            profilesHtml += window.UI_UTILS.createFormSection('Create New Profile', `
                <div class="form-group">
                    <label>Profile Name:</label>
                    <input type="text" id="newProfileName" placeholder="e.g., Work Profile, Dating Profile">
                </div>
                <div class="form-group">
                    <label>Username:</label>
                    <input type="text" id="newProfileUsername" placeholder="e.g., john_work">
                </div>
                ${window.UI_UTILS.createActionButtons('<button class="btn btn-small" onclick="createProfile()">Create Profile</button>')}
            `);
            
            
            // Update UI
            window.UI_UTILS.updateElementContent('profileInfo', profilesHtml + 
                window.UI_UTILS.createNavigationLinks('<a class="link" onclick="loadDashboard()">← back</a> | <a class="link" onclick="logout()">logout</a>'));
            
            // Update API methods to show profiles-related endpoints
            window.UI_UTILS.updateApiMethods(true, 'profiles');
        }
    } catch (error) {
        window.API_UTILS.handleApiError(error, 'loading profiles');
    }
}

/**
 * Create new profile
 */
async function createProfile() {
    if (!window.API_UTILS.isAuthenticated()) return;

    const name = document.getElementById('newProfileName').value.trim();
    const username = document.getElementById('newProfileUsername').value.trim();

    if (!name || !username) {
        alert('Please fill in both name and username');
        return;
    }

    try {
        const { response, data } = await window.API_UTILS.apiRequest('/api/me/profiles/', {
            method: 'POST',
            body: { name, username }
        });

        if (response.ok) {
            // Clear form
            document.getElementById('newProfileName').value = '';
            document.getElementById('newProfileUsername').value = '';
            
            // Reload profiles
            loadProfiles();
        } else {
            alert('Error creating profile: ' + (data.detail || JSON.stringify(data)));
        }
    } catch (error) {
        window.API_UTILS.handleApiError(error, 'creating profile');
    }
}

/**
 * View specific profile
 */
async function viewProfile(profileId) {
    if (!window.API_UTILS.isAuthenticated()) return;

    try {
        const { response, data } = await window.API_UTILS.apiRequest(`/api/me/profiles/${profileId}/`);

        if (response.ok) {
            // Apply profile view layout class to main container
            const mainContainer = document.querySelector('.main-container');
            if (mainContainer) {
                mainContainer.classList.add('profile-view-layout');
            }
            
            // Apply profile view layout class to UI block
            const uiBlock = document.querySelector('.ui-block');
            if (uiBlock) {
                uiBlock.classList.add('profile-view');
            }
            
            // Create search column
            if (mainContainer && !document.querySelector('.search-column')) {
                const searchColumn = document.createElement('div');
                searchColumn.className = 'search-column';
                searchColumn.innerHTML = `
                    <h2>Search</h2>
                    <div class="form-group">
                        <label>Search Profiles:</label>
                        <input type="text" id="profileSearchInput" placeholder="Enter username, public ID, or tag...">
                    </div>
                    <div class="form-group">
                        <button class="btn btn-small" onclick="searchByUsername(${profileId})">By Username</button>
                        <button class="btn btn-small" onclick="searchByPublicId(${profileId})">By Public ID</button>
                        <button class="btn btn-small" onclick="searchByTag(${profileId})">By Tag</button>
                    </div>
                    <div id="searchResults">
                        <!-- Search results will appear here -->
                    </div>
                `;
                mainContainer.appendChild(searchColumn);
            }
            
            let profileHtml = `
                <h2>User Interface</h2>
                ${window.UI_UTILS.createListItem(data.name, `
                    <p><strong>Username:</strong> @${data.username}</p>
                    <p><strong>Public ID:</strong> ${data.public_id}</p>
                    <p><strong>Created:</strong> ${window.API_UTILS.formatDate(data.created_at)}</p>
                `)}
                
                ${window.UI_UTILS.createFormSection('Edit Profile', `
                    <div class="form-group">
                        <label>Profile Name:</label>
                        <input type="text" id="editProfileName" value="${data.name}">
                    </div>
                    <div class="form-group">
                        <label>Username:</label>
                        <input type="text" id="editProfileUsername" value="${data.username}">
                    </div>
                    ${window.UI_UTILS.createActionButtons(`
                        <button class="btn btn-small" onclick="updateProfile(${profileId})">Update Profile</button>
                        <button class="btn btn-small" onclick="deleteProfile(${profileId})" style="background: #f8d7da; color: #721c24;">Delete Profile</button>
                    `)}
                `)}
                
                ${window.UI_UTILS.createFormSection('Tags', `
                    <div id="tagsList">
                        ${renderTags(data.tags || [], profileId)}
                    </div>
                    
                    <div class="form-group">
                        <label>Create New Tag:</label>
                        <div style="display: flex; gap: 10px; align-items: end; margin-bottom: 10px;">
                            <div style="flex: 1;">
                                <input type="text" id="newTagName" placeholder="Tag name (e.g., work, social)..." style="width: 100%;">
                            </div>
                            <div style="flex: 1;">
                                <input type="text" id="newTagDescription" placeholder="Description (optional)..." style="width: 100%;">
                            </div>
                            <div style="flex: 1;">
                                <select id="newTagType" style="width: 100%;">
                                    <option value="public">Public Tag</option>
                                    <option value="private">Private Tag</option>
                                </select>
                            </div>
                            <button class="btn btn-small" onclick="createNewTag(${profileId})">Create Tag</button>
                        </div>
                    </div>
                    
                    <div class="form-group">
                        <label>Search & Add Existing Tags:</label>
                        <div style="display: flex; gap: 10px; align-items: end; margin-bottom: 10px;">
                            <div style="flex: 2;">
                                <input type="text" id="tagSearchInput" placeholder="Search by tag name..." style="width: 100%;">
                            </div>
                            <div style="flex: 1;">
                                <input type="text" id="creatorSearchInput" placeholder="Creator public_id..." style="width: 100%;">
                            </div>
                            <div style="flex: 1;">
                                <select id="tagTypeFilter" style="width: 100%;">
                                    <option value="">All Types</option>
                                    <option value="public">Public</option>
                                    <option value="private">Private</option>
                                </select>
                            </div>
                            <button class="btn btn-small" onclick="searchTags(${profileId})">Search</button>
                        </div>
                        <div id="tagSearchResults" style="max-height: 200px; overflow-y: auto; border: 1px solid #ddd; padding: 10px; margin-bottom: 10px; display: none;">
                            <!-- Search results will appear here -->
                        </div>
                    </div>
                `)}
                
                ${window.UI_UTILS.createFormSection('Custom Attributes', `
                    <div id="customAttributesList">
                        ${renderCustomAttributes(data.custom_attributes || {}, profileId)}
                    </div>
                    <div class="form-group">
                        <label>Add New Attribute:</label>
                        <div style="display: flex; gap: 10px; align-items: end;">
                            <div style="flex: 1;">
                                <input type="text" id="newAttributeKey" placeholder="Attribute name (e.g., phone, email, skills)">
                            </div>
                            <div style="flex: 1;">
                                <input type="text" id="newAttributeValue" placeholder="Attribute value">
                            </div>
                            <button class="btn btn-small" onclick="addCustomAttribute(${profileId})">Add</button>
                        </div>
                    </div>
                `)}
                
                ${window.UI_UTILS.createFormSection('Tag Requests', `
                    <div style="margin-bottom: 15px;">
                        <button class="btn btn-small" onclick="viewTagRequests(${profileId})">View Sent Requests</button>
                        <button class="btn btn-small" onclick="viewTagRequestInbox(${profileId})">View Incoming Requests</button>
                    </div>
                `)}
                
                ${window.UI_UTILS.createFormSection('Profile Actions', `
                    ${window.UI_UTILS.createActionButtons(`
                        <button class="btn btn-small" onclick="viewConnections(${profileId})">View Connections</button>
                        <button class="btn btn-small" onclick="viewVisibility(${profileId})">Hide Attributes</button>
                        <button class="btn btn-small" onclick="viewInformationRequests(${profileId})">View Information Requests</button>
                    `)}
                `)}
            `;
            
            window.UI_UTILS.updateElementContent('profileInfo', profileHtml + 
                window.UI_UTILS.createNavigationLinks(`<a class="link" onclick="loadProfiles()">← back to profiles</a> | <a class="link" onclick="logout()">logout</a>`));
            
            // Store current profile data for later use
            window.currentProfileData = data;
        }
    } catch (error) {
        window.API_UTILS.handleApiError(error, 'loading profile');
    }
}

/**
 * Update profile
 */
async function updateProfile(profileId) {
    if (!window.API_UTILS.isAuthenticated()) return;

    const name = document.getElementById('editProfileName').value.trim();
    const username = document.getElementById('editProfileUsername').value.trim();

    if (!name || !username) {
        alert('Please fill in both name and username');
        return;
    }

    try {
        const { response, data } = await window.API_UTILS.apiRequest(`/api/me/profiles/${profileId}/`, {
            method: 'PATCH',
            body: { name, username }
        });

        if (response.ok) {
            // Reload profile view
            viewProfile(profileId);
        } else {
            alert('Error updating profile: ' + (data.detail || JSON.stringify(data)));
        }
    } catch (error) {
        window.API_UTILS.handleApiError(error, 'updating profile');
    }
}

/**
 * Delete profile
 */
async function deleteProfile(profileId) {
    if (!window.API_UTILS.isAuthenticated()) return;

    if (!window.UI_UTILS.confirmAction('Are you sure you want to delete this profile? This action cannot be undone.')) {
        return;
    }

    try {
        const { response } = await window.API_UTILS.apiRequest(`/api/me/profiles/${profileId}/`, {
            method: 'DELETE'
        });

        if (response.ok) {
            // Go back to profiles list
            loadProfiles();
        } else {
            const data = await response.json();
            alert('Error deleting profile: ' + (data.detail || JSON.stringify(data)));
        }
    } catch (error) {
        window.API_UTILS.handleApiError(error, 'deleting profile');
    }
}


/**
 * Render custom attributes list
 */
function renderCustomAttributes(customAttributes, profileId) {
    if (!customAttributes || Object.keys(customAttributes).length === 0) {
        return '<p>No custom attributes defined.</p>';
    }
    
    let html = '';
    for (const [key, value] of Object.entries(customAttributes)) {
        html += `
            <div style="display: flex; gap: 10px; align-items: center; margin-bottom: 8px; padding: 5px 0;">
                <div style="flex: 1; font-size: 14px;">
                    <span style="font-size: 12px; color: #666;">${key}:</span> ${value}
                </div>
                <div style="display: flex; gap: 5px;">
                    <button class="btn btn-small" onclick="editCustomAttribute('${key}', '${value}', ${profileId})">Edit</button>
                    <button class="btn btn-small" onclick="deleteCustomAttribute('${key}', ${profileId})" style="background: #f8d7da; color: #721c24;">Delete</button>
                </div>
            </div>
        `;
    }
    return html;
}

/**
 * Add new custom attribute
 */
async function addCustomAttribute(profileId) {
    if (!window.API_UTILS.isAuthenticated()) return;

    const key = document.getElementById('newAttributeKey').value.trim();
    const value = document.getElementById('newAttributeValue').value.trim();

    if (!key || !value) {
        alert('Please fill in both attribute name and value');
        return;
    }

    try {
        // Get current profile data
        const { response: getResponse, data: profileData } = await window.API_UTILS.apiRequest(`/api/me/profiles/${profileId}/`);
        
        if (!getResponse.ok) {
            alert('Error loading profile data');
            return;
        }

        // Update custom attributes
        const currentAttributes = profileData.custom_attributes || {};
        currentAttributes[key] = value;

        const { response } = await window.API_UTILS.apiRequest(`/api/me/profiles/${profileId}/`, {
            method: 'PATCH',
            body: { custom_attributes: currentAttributes }
        });

        if (response.ok) {
            // Clear form and reload profile
            document.getElementById('newAttributeKey').value = '';
            document.getElementById('newAttributeValue').value = '';
            viewProfile(profileId);
        } else {
            const data = await response.json();
            alert('Error adding attribute: ' + (data.detail || JSON.stringify(data)));
        }
    } catch (error) {
        window.API_UTILS.handleApiError(error, 'adding custom attribute');
    }
}

/**
 * Edit custom attribute
 */
function editCustomAttribute(key, currentValue, profileId) {
    const newValue = prompt(`Edit ${key}:`, currentValue);
    if (newValue !== null && newValue !== currentValue) {
        // This will be handled by the updateCustomAttribute function
        updateCustomAttribute(key, newValue, profileId);
    }
}

/**
 * Update custom attribute
 */
async function updateCustomAttribute(key, newValue, profileId) {
    if (!window.API_UTILS.isAuthenticated()) return;

    try {
        // Get current profile data
        const { response: getResponse, data: profileData } = await window.API_UTILS.apiRequest(`/api/me/profiles/${profileId}/`);
        
        if (!getResponse.ok) {
            alert('Error loading profile data');
            return;
        }

        // Update custom attributes
        const currentAttributes = profileData.custom_attributes || {};
        currentAttributes[key] = newValue;

        const { response } = await window.API_UTILS.apiRequest(`/api/me/profiles/${profileId}/`, {
            method: 'PATCH',
            body: { custom_attributes: currentAttributes }
        });

        if (response.ok) {
            viewProfile(profileId);
        } else {
            const data = await response.json();
            alert('Error updating attribute: ' + (data.detail || JSON.stringify(data)));
        }
    } catch (error) {
        window.API_UTILS.handleApiError(error, 'updating custom attribute');
    }
}

/**
 * Delete custom attribute
 */
async function deleteCustomAttribute(key, profileId) {
    if (!window.API_UTILS.isAuthenticated()) return;

    try {
        // Get current profile data
        const { response: getResponse, data: profileData } = await window.API_UTILS.apiRequest(`/api/me/profiles/${profileId}/`);
        
        if (!getResponse.ok) {
            alert('Error loading profile data');
            return;
        }

        // Remove the attribute
        const currentAttributes = profileData.custom_attributes || {};
        delete currentAttributes[key];

        const { response } = await window.API_UTILS.apiRequest(`/api/me/profiles/${profileId}/`, {
            method: 'PATCH',
            body: { custom_attributes: currentAttributes }
        });

        if (response.ok) {
            viewProfile(profileId);
        } else {
            const data = await response.json();
            alert('Error deleting attribute: ' + (data.detail || JSON.stringify(data)));
        }
    } catch (error) {
        window.API_UTILS.handleApiError(error, 'deleting custom attribute');
    }
}

/**
 * Show profile details in a popup modal
 */
function showProfileModal(profileData) {
    // Create modal overlay
    const modalOverlay = document.createElement('div');
    modalOverlay.className = 'modal-overlay';
    
    // Dynamically generate content from API response
    let modalBodyContent = '';
    
    // Loop through all fields in the API response
    Object.entries(profileData).forEach(([key, value]) => {
        if (value !== null && value !== undefined) {
            // Format field names for display
            const displayKey = key.charAt(0).toUpperCase() + key.slice(1).replace(/_/g, ' ');
            
            if (key === 'custom_attributes' && typeof value === 'object') {
                // Handle custom attributes specially
                if (Object.keys(value).length > 0) {
                    modalBodyContent += `<p><strong>Custom Attributes:</strong></p>`;
                    Object.entries(value).forEach(([attrKey, attrValue]) => {
                        modalBodyContent += `<p style="margin-left: 20px;"><strong>${attrKey}:</strong> ${attrValue}</p>`;
                    });
                } else {
                    modalBodyContent += `<p><strong>Custom Attributes:</strong> None</p>`;
                }
            } else if (key === 'tags' && Array.isArray(value)) {
                // Handle tags specially
                if (value.length > 0) {
                    modalBodyContent += `<p><strong>Tags:</strong></p>`;
                    value.forEach(tag => {
                        modalBodyContent += `<p style="margin-left: 20px;"><span style="background: #e3f2fd; padding: 2px 8px; border-radius: 12px; font-size: 12px; color: #1976d2; border: 1px solid #bbdefb;">${tag}</span></p>`;
                    });
                } else {
                    modalBodyContent += `<p><strong>Tags:</strong> None</p>`;
                }
            } else if (key === 'visible_attributes' && typeof value === 'object') {
                // Handle visible attributes specially with better formatting
                if (Object.keys(value).length > 0) {
                    modalBodyContent += `<p><strong>Visible Attributes:</strong></p>`;
                    Object.entries(value).forEach(([attrKey, attrValue]) => {
                        if (Array.isArray(attrValue)) {
                            // Handle arrays (like skills)
                            modalBodyContent += `<p style="margin-left: 20px;"><strong>${attrKey}:</strong> ${attrValue.join(', ')}</p>`;
                        } else {
                            modalBodyContent += `<p style="margin-left: 20px;"><strong>${attrKey}:</strong> ${attrValue}</p>`;
                        }
                    });
                } else {
                    modalBodyContent += `<p><strong>Visible Attributes:</strong> None</p>`;
                }
            } else if (key === 'created_at' || key === 'updated_at') {
                // Format dates
                modalBodyContent += `<p><strong>${displayKey}:</strong> ${window.API_UTILS.formatDate(value)}</p>`;
            } else if (key === 'username') {
                // Add @ symbol for username
                modalBodyContent += `<p><strong>${displayKey}:</strong> @${value}</p>`;
            } else if (typeof value === 'object' && value !== null) {
                // Handle nested objects
                modalBodyContent += `<p><strong>${displayKey}:</strong> ${JSON.stringify(value, null, 2)}</p>`;
            } else {
                // Handle simple values
                modalBodyContent += `<p><strong>${displayKey}:</strong> ${value}</p>`;
            }
        }
    });
    
    modalOverlay.innerHTML = `
        <div class="modal-content">
            <div class="modal-header">
                <h3 class="modal-title">Profile Details</h3>
                <button class="modal-close" onclick="closeModal()">&times;</button>
            </div>
            <div class="modal-body">
                ${modalBodyContent}
            </div>
        </div>
    `;
    
    document.body.appendChild(modalOverlay);
}

/**
 * Close the modal
 */
function closeModal() {
    const modalOverlay = document.querySelector('.modal-overlay');
    if (modalOverlay) {
        modalOverlay.remove();
    }
}

// Make modal functions globally available
window.showProfileModal = showProfileModal;
window.closeModal = closeModal;

/**
 * Render tags list
 */
function renderTags(tags, profileId) {
    if (!tags || tags.length === 0) {
        return '<p>No tags assigned to this profile.</p>';
    }
    
    let html = '';
    tags.forEach(tag => {
        html += `
            <div style="display: flex; gap: 10px; align-items: center; margin-bottom: 8px; padding: 5px 0;">
                <div style="flex: 1; font-size: 14px;">
                    <span style="background: #e9ecef; padding: 2px 8px; border-radius: 12px; font-size: 12px; color: #495057;">${tag.name}</span>
                    <span style="font-size: 11px; color: #666; margin-left: 8px;">${tag.tag_type}</span>
                </div>
                <div style="display: flex; gap: 5px;">
                    <button class="btn btn-small" onclick="removeTagFromProfile(${tag.id}, ${profileId})" style="background: #f8d7da; color: #721c24;">Remove</button>
                </div>
            </div>
        `;
    });
    return html;
}


/**
 * Search tags using advanced search API
 */
async function searchTags(profileId) {
    if (!window.API_UTILS.isAuthenticated()) return;

    const searchQuery = document.getElementById('tagSearchInput').value.trim();
    const creatorQuery = document.getElementById('creatorSearchInput').value.trim();
    const typeFilter = document.getElementById('tagTypeFilter').value;
    const resultsContainer = document.getElementById('tagSearchResults');

    if (!searchQuery && !creatorQuery && !typeFilter) {
        alert('Please enter at least one search criteria');
        return;
    }

    try {
        // Build query parameters
        const params = new URLSearchParams();
        if (searchQuery) params.append('search', searchQuery);
        if (creatorQuery) params.append('creator', creatorQuery);
        if (typeFilter) params.append('type', typeFilter);

        const { response, data } = await window.API_UTILS.apiRequest(`/api/tags/advanced/?${params.toString()}`);

        if (response.ok) {
            displayTagSearchResults(data, profileId);
        } else {
            alert('Error searching tags: ' + (data.detail || JSON.stringify(data)));
        }
    } catch (error) {
        window.API_UTILS.handleApiError(error, 'searching tags');
    }
}

/**
 * Display tag search results
 */
function displayTagSearchResults(tags, profileId) {
    const resultsContainer = document.getElementById('tagSearchResults');
    if (!resultsContainer) return;

    if (!tags || tags.length === 0) {
        resultsContainer.innerHTML = '<p>No tags found matching your criteria.</p>';
        resultsContainer.style.display = 'block';
        return;
    }

    // Get current profile's tags to check if they're already added
    const currentProfileData = window.currentProfileData;
    const currentProfileTags = currentProfileData?.tags || [];
    const currentProfileTagNames = currentProfileTags.map(tag => tag.name.toLowerCase());

    let html = '<h4>Search Results:</h4>';
    tags.forEach(tag => {
        const isPrivate = tag.tag_type === 'private';
        const isAlreadyAdded = currentProfileTagNames.includes(tag.name.toLowerCase());
        
        // Check if current user is the owner by comparing with current profile data
        const currentProfileUsername = currentProfileData?.username;
        const currentProfileOwner = currentProfileData?.owner_username; // This should be the authenticated user
        
        // Use owner_username if available, otherwise fall back to profile username
        const authenticatedUsername = currentProfileOwner || currentProfileUsername;
        
        const isOwner = tag.owner_username && authenticatedUsername && 
                       tag.owner_username.toLowerCase() === authenticatedUsername.toLowerCase();
        const canAdd = !isPrivate || isOwner; // Can add public tags or own private tags
        
        // Debug logging
        console.log('Tag ownership check:', {
            tagName: tag.name,
            tagOwner: tag.owner_username,
            currentProfileUsername: currentProfileUsername,
            currentProfileOwner: currentProfileOwner,
            authenticatedUsername: authenticatedUsername,
            isOwner: isOwner,
            canAdd: canAdd,
            isAlreadyAdded: isAlreadyAdded,
            currentProfileTagNames: currentProfileTagNames,
            comparison: `${tag.owner_username} === ${authenticatedUsername}`,
            tagOwnerLower: tag.owner_username?.toLowerCase(),
            authenticatedLower: authenticatedUsername?.toLowerCase(),
            exactMatch: tag.owner_username?.toLowerCase() === authenticatedUsername?.toLowerCase()
        });
        
        // Determine button text and action
        let buttonHtml = '';
        if (isAlreadyAdded) {
            buttonHtml = '<span style="color: #28a745; font-weight: bold;">✓ Added</span>';
        } else if (canAdd) {
            buttonHtml = `<button class="btn btn-small" onclick="addSearchedTagToProfile('${tag.name}', ${profileId})">Add</button>`;
        } else {
            buttonHtml = `<button class="btn btn-small" onclick="requestPrivateTagDirect('${tag.name}', '${tag.owner_username}', '${tag.owner_public_id || ''}', ${tag.id}, ${profileId})" style="background: #fff3cd; color: #856404;">Request</button>`;
        }
        
        html += `
            <div style="display: flex; gap: 10px; align-items: center; margin-bottom: 8px; padding: 8px; border: 1px solid #eee; border-radius: 4px;">
                <div style="flex: 1;">
                    <div style="font-weight: bold;">${tag.name}</div>
                    <div style="font-size: 12px; color: #666;">
                        ${tag.description || 'No description'}
                        <br>
                        Type: ${tag.tag_type} | Usage: ${tag.usage_count} profiles
                        ${tag.owner_username ? ` | Owner: @${tag.owner_username} (${tag.owner_public_id || 'N/A'})` : ' | Public Tag'}
                    </div>
                </div>
                <div>
                    ${buttonHtml}
                </div>
            </div>
        `;
    });

    resultsContainer.innerHTML = html;
    resultsContainer.style.display = 'block';
}

/**
 * Add a searched tag to profile
 */
async function addSearchedTagToProfile(tagName, profileId) {
    if (!window.API_UTILS.isAuthenticated()) return;

    try {
        const { response, data } = await window.API_UTILS.apiRequest(`/api/me/profiles/${profileId}/tags/`, {
            method: 'POST',
            body: { tag_name: tagName }
        });

        if (response.ok) {
            // Reload profile view
            viewProfile(profileId);
        } else {
            alert('Error adding tag: ' + (data.detail || JSON.stringify(data)));
        }
    } catch (error) {
        window.API_UTILS.handleApiError(error, 'adding tag');
    }
}

/**
 * Request to add a private tag to profile (with popup)
 */
async function requestPrivateTag(tagName, ownerUsername, profileId) {
    if (!window.API_UTILS.isAuthenticated()) return;

    // Get the current profile's public_id from the profile data
    const currentProfileData = await getCurrentProfileData(profileId);
    if (!currentProfileData) {
        alert('Error: Could not get current profile data');
        return;
    }

    const message = prompt(`Optional message for the tag request to add "${tagName}" to this profile:`);

    try {
        const { response, data } = await window.API_UTILS.apiRequest(`/api/me/profiles/${profileId}/tag-requests/`, {
            method: 'POST',
            body: {
                target_profile_public_id_input: currentProfileData.public_id,
                tag_name_input: tagName,
                message: message || ''
            }
        });

        if (response.ok) {
            alert('Tag request sent successfully!');
        } else {
            alert('Error sending tag request: ' + (data.detail || JSON.stringify(data)));
        }
    } catch (error) {
        window.API_UTILS.handleApiError(error, 'sending tag request');
    }
}

/**
 * Request to add a private tag to profile (no popup)
 */
async function requestPrivateTagDirect(tagName, ownerUsername, ownerPublicId, tagId, profileId) {
    if (!window.API_UTILS.isAuthenticated()) return;

    // Get the current profile's public_id from the profile data
    const currentProfileData = await getCurrentProfileData(profileId);
    if (!currentProfileData) {
        alert('Error: Could not get current profile data');
        return;
    }

    // Check if this is the user's own private tag
    const currentProfileUsername = currentProfileData.username;
    const currentProfileOwner = currentProfileData.owner_username;
    const authenticatedUsername = currentProfileOwner || currentProfileUsername;
    
    // Debug logging
    console.log('Request ownership check:', {
        tagName: tagName,
        ownerUsername: ownerUsername,
        currentProfileUsername: currentProfileUsername,
        currentProfileOwner: currentProfileOwner,
        authenticatedUsername: authenticatedUsername,
        ownerLower: ownerUsername?.toLowerCase(),
        authenticatedLower: authenticatedUsername?.toLowerCase(),
        exactMatch: ownerUsername?.toLowerCase() === authenticatedUsername?.toLowerCase()
    });
    
    if (ownerUsername && authenticatedUsername && 
        ownerUsername.toLowerCase() === authenticatedUsername.toLowerCase()) {
        // This is the user's own private tag, add it directly instead of requesting
        console.log('Adding own private tag directly:', tagName);
        await addSearchedTagToProfile(tagName, profileId);
        return;
    }

    try {
        const { response, data } = await window.API_UTILS.apiRequest(`/api/me/profiles/${profileId}/tag-requests/`, {
            method: 'POST',
            body: {
                tag_id: tagId,  // We need to get this from the search results
                tag_owner: ownerPublicId,
                requesting_user: currentProfileData.public_id
            }
        });

        if (response.ok) {
            alert('Tag request sent successfully!');
        } else {
            alert('Error sending tag request: ' + (data.detail || JSON.stringify(data)));
        }
    } catch (error) {
        window.API_UTILS.handleApiError(error, 'sending tag request');
    }
}

/**
 * Get current profile data
 */
async function getCurrentProfileData(profileId) {
    try {
        const { response, data } = await window.API_UTILS.apiRequest(`/api/me/profiles/${profileId}/`);
        if (response.ok) {
            return data;
        }
    } catch (error) {
        console.error('Error getting profile data:', error);
    }
    return null;
}


/**
 * Create a new tag
 */
async function createNewTag(profileId) {
    if (!window.API_UTILS.isAuthenticated()) return;

    const tagName = document.getElementById('newTagName').value.trim();
    const tagDescription = document.getElementById('newTagDescription').value.trim();
    const tagType = document.getElementById('newTagType').value;

    if (!tagName) {
        alert('Please enter a tag name');
        return;
    }

    // Get current profile data to get the public_id
    const currentProfileData = await getCurrentProfileData(profileId);
    if (!currentProfileData) {
        alert('Error: Could not get current profile data');
        return;
    }

    try {
        // Build request body based on tag type
        const requestBody = {
            name: tagName,
            description: tagDescription,
            tag_type: tagType
        };
        
        // Only add profile_public_id for private tags
        if (tagType === 'private') {
            requestBody.profile_public_id = currentProfileData.public_id;
        }
        
        const { response, data } = await window.API_UTILS.apiRequest('/api/tags/', {
            method: 'POST',
            body: requestBody
        });

        if (response.ok) {
            alert('Tag created successfully!');
            // Clear the form
            document.getElementById('newTagName').value = '';
            document.getElementById('newTagDescription').value = '';
            // Reload profile view to show the new tag
            viewProfile(profileId);
        } else {
            alert('Error creating tag: ' + (data.detail || JSON.stringify(data)));
        }
    } catch (error) {
        window.API_UTILS.handleApiError(error, 'creating tag');
    }
}

/**
 * View sent tag requests
 */
async function viewTagRequests(profileId) {
    if (!window.API_UTILS.isAuthenticated()) return;

    try {
        const { response, data } = await window.API_UTILS.apiRequest(`/api/me/profiles/${profileId}/tag-requests/`);

        if (response.ok) {
            displayTagRequests(data, profileId, 'sent');
        } else {
            alert('Error loading tag requests: ' + (data.detail || JSON.stringify(data)));
        }
    } catch (error) {
        window.API_UTILS.handleApiError(error, 'loading tag requests');
    }
}

/**
 * View incoming tag requests
 */
async function viewTagRequestInbox(profileId) {
    if (!window.API_UTILS.isAuthenticated()) return;

    try {
        const { response, data } = await window.API_UTILS.apiRequest(`/api/me/profiles/${profileId}/tag-requests/inbox/`);

        if (response.ok) {
            displayTagRequests(data, profileId, 'incoming');
        } else {
            alert('Error loading tag requests: ' + (data.detail || JSON.stringify(data)));
        }
    } catch (error) {
        window.API_UTILS.handleApiError(error, 'loading tag requests');
    }
}

/**
 * Display tag requests
 */
function displayTagRequests(requests, profileId, type) {
    let html = `<h3>${type === 'sent' ? 'Sent Tag Requests' : 'Incoming Tag Requests'}</h3>`;
    
    if (!requests || requests.length === 0) {
        html += '<p>No tag requests found.</p>';
    } else {
        html += '<div style="max-height: 400px; overflow-y: auto;">';
        requests.forEach(request => {
            const statusColor = {
                'pending': '#fff3cd',
                'approved': '#d4edda',
                'rejected': '#f8d7da'
            }[request.status] || '#e9ecef';
            
            html += `
                <div style="border: 1px solid #ddd; margin-bottom: 10px; padding: 15px; border-radius: 4px; background: ${statusColor};">
                    <div style="display: flex; justify-content: space-between; align-items: start;">
                        <div style="flex: 1;">
                            <div style="font-weight: bold; margin-bottom: 5px;">
                                Tag: ${request.tag_name} (${request.tag_type})
                            </div>
                            <div style="font-size: 14px; margin-bottom: 5px;">
                                ${type === 'sent' ? 
                                    `To: ${request.target_profile_name} (@${request.target_profile_username})` :
                                    `From: ${request.requester_profile_name} (@${request.requester_profile_username})`
                                }
                            </div>
                            <div style="font-size: 12px; color: #666; margin-bottom: 5px;">
                                Status: ${request.status} | Created: ${window.API_UTILS.formatDate(request.created_at)}
                                ${request.responded_at ? ` | Responded: ${window.API_UTILS.formatDate(request.responded_at)}` : ''}
                            </div>
                            ${request.message ? `<div style="font-size: 12px; color: #555; font-style: italic;">"${request.message}"</div>` : ''}
                        </div>
                        <div style="margin-left: 10px;">
                            ${type === 'incoming' && request.status === 'pending' ? `
                                <button class="btn btn-small" onclick="respondToTagRequest(${profileId}, ${request.id}, 'approved')" style="background: #d4edda; color: #155724; margin-right: 5px;">Approve</button>
                                <button class="btn btn-small" onclick="respondToTagRequest(${profileId}, ${request.id}, 'rejected')" style="background: #f8d7da; color: #721c24;">Reject</button>
                            ` : ''}
                            ${request.status === 'pending' ? `
                                <button class="btn btn-small" onclick="cancelTagRequest(${profileId}, ${request.id})" style="background: #f8d7da; color: #721c24; margin-left: 5px;">Cancel</button>
                            ` : ''}
                        </div>
                    </div>
                </div>
            `;
        });
        html += '</div>';
    }
    
    html += `<div style="margin-top: 15px;">
        <button class="btn btn-small" onclick="viewProfile(${profileId})">← Back to Profile</button>
    </div>`;
    
    window.UI_UTILS.updateElementContent('profileInfo', html);
}

/**
 * Respond to a tag request
 */
async function respondToTagRequest(profileId, requestId, status) {
    if (!window.API_UTILS.isAuthenticated()) return;

    // Generate a default message based on the status
    const defaultMessage = status === 'approved' ? 'Request approved' : 'Request rejected';

    try {
        const { response, data } = await window.API_UTILS.apiRequest(`/api/me/profiles/${profileId}/tag-requests/${requestId}/respond/`, {
            method: 'PATCH',
            body: {
                status: status,
                message: defaultMessage
            }
        });

        if (response.ok) {
            alert(`Tag request ${status} successfully!`);
            // If approved, refresh the profile view to show the newly added tag
            if (status === 'approved') {
                viewProfile(profileId);
            } else {
                viewTagRequestInbox(profileId);
            }
        } else {
            alert('Error responding to tag request: ' + (data.detail || JSON.stringify(data)));
        }
    } catch (error) {
        window.API_UTILS.handleApiError(error, 'responding to tag request');
    }
}

/**
 * Cancel a tag request
 */
async function cancelTagRequest(profileId, requestId) {
    if (!window.API_UTILS.isAuthenticated()) return;

    if (!confirm('Are you sure you want to cancel this tag request?')) return;

    try {
        const { response, data } = await window.API_UTILS.apiRequest(`/api/me/profiles/${profileId}/tag-requests/${requestId}/`, {
            method: 'DELETE'
        });

        if (response.ok) {
            alert('Tag request cancelled successfully!');
            viewTagRequests(profileId);
        } else {
            alert('Error cancelling tag request: ' + (data.detail || JSON.stringify(data)));
        }
    } catch (error) {
        window.API_UTILS.handleApiError(error, 'cancelling tag request');
    }
}


/**
 * Remove tag from profile
 */
async function removeTagFromProfile(tagId, profileId) {
    if (!window.API_UTILS.isAuthenticated()) return;

    if (!confirm('Are you sure you want to remove this tag from the profile?')) {
        return;
    }

    try {
        const { response } = await window.API_UTILS.apiRequest(`/api/me/profiles/${profileId}/tags/${tagId}/`, {
            method: 'DELETE'
        });

        if (response.ok) {
            // Reload profile view
            viewProfile(profileId);
        } else {
            const data = await response.json();
            alert('Error removing tag: ' + (data.detail || JSON.stringify(data)));
        }
    } catch (error) {
        window.API_UTILS.handleApiError(error, 'removing tag');
    }
}

// Export functions for use in other modules
window.PROFILES = {
    loadProfiles,
    createProfile,
    viewProfile,
    updateProfile,
    deleteProfile,
    addCustomAttribute,
    editCustomAttribute,
    updateCustomAttribute,
    deleteCustomAttribute,
    showProfileModal,
    closeModal,
    renderTags,
    removeTagFromProfile,
    searchTags,
    displayTagSearchResults,
    addSearchedTagToProfile,
    requestPrivateTag,
    requestPrivateTagDirect,
    viewTagRequests,
    viewTagRequestInbox,
    displayTagRequests,
    respondToTagRequest,
    cancelTagRequest,
    getCurrentProfileData,
    createNewTag
};
