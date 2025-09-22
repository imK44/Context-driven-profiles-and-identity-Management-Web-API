/**
 * Search Module
 * Handles profile search functionality
 */

/**
 * Search public profiles by username
 */
async function searchByUsername(profileId = null) {
    if (!window.API_UTILS.isAuthenticated()) return;

    const query = document.getElementById('profileSearchInput').value.trim();
    if (!query) {
        alert('Please enter a username');
        return;
    }

    try {
        // Use profile-specific search endpoint if profileId is provided
        const endpoint = profileId ? 
            `/api/me/profiles/${profileId}/search/?username=${encodeURIComponent(query)}` :
            `/api/profiles/search/?username=${encodeURIComponent(query)}`;
        
        const { response, data } = await window.API_UTILS.apiRequest(endpoint);

        if (response.ok) {
            const profiles = data.results || data;
            displaySearchResults(profiles, query, 'username');
        }
    } catch (error) {
        window.API_UTILS.handleApiError(error, 'searching profiles by username');
    }
}

/**
 * Search public profiles by public ID
 */
async function searchByPublicId(profileId = null) {
    if (!window.API_UTILS.isAuthenticated()) return;

    const query = document.getElementById('profileSearchInput').value.trim();
    if (!query) {
        alert('Please enter a public ID');
        return;
    }

    try {
        // Use profile-specific search endpoint if profileId is provided
        const endpoint = profileId ? 
            `/api/me/profiles/${profileId}/search/?public_id=${encodeURIComponent(query)}` :
            `/api/profiles/search/?public_id=${encodeURIComponent(query)}`;
        
        const { response, data } = await window.API_UTILS.apiRequest(endpoint);

        if (response.ok) {
            const profiles = data.results || data;
            displaySearchResults(profiles, query, 'public_id');
        }
    } catch (error) {
        window.API_UTILS.handleApiError(error, 'searching profiles by public ID');
    }
}

/**
 * Search public profiles by tag (with fuzzy matching)
 */
async function searchByTag(profileId = null) {
    if (!window.API_UTILS.isAuthenticated()) return;

    const query = document.getElementById('profileSearchInput').value.trim();
    if (!query) {
        alert('Please enter a tag name');
        return;
    }

    try {
        // Use profile-specific search endpoint if profileId is provided
        const endpoint = profileId ? 
            `/api/me/profiles/${profileId}/search/?tag=${encodeURIComponent(query)}` :
            `/api/profiles/search/?tag=${encodeURIComponent(query)}`;
        
        const { response, data } = await window.API_UTILS.apiRequest(endpoint);

        if (response.ok) {
            const profiles = data.results || data;
            displaySearchResults(profiles, query, 'tag');
        }
    } catch (error) {
        window.API_UTILS.handleApiError(error, 'searching profiles by tag');
    }
}

/**
 * Display search results in the UI
 */
function displaySearchResults(profiles, query, searchType) {
    // Update ONLY the search results area in the Search column
    const searchResultsContainer = document.getElementById('searchResults');
    if (searchResultsContainer) {
        let searchResultsHtml = '';
        
        if (profiles.length === 0) {
            searchResultsHtml = `<p>No profiles found for ${searchType}: "${query}"</p>`;
        } else {
            searchResultsHtml = `<h4>Search Results by ${searchType.charAt(0).toUpperCase() + searchType.slice(1)}: "${query}"</h4>`;
            profiles.forEach(profile => {
                // Make profile name clickable
                const clickableName = `<a href="#" onclick="viewPublicProfile(${profile.id}); return false;" style="color: black; text-decoration: underline; font-weight: bold;">${profile.name}</a>`;
                
                // Format connection status
                const connectionStatus = formatConnectionStatus(profile.connection_status);
                
                // Format tags
                const tagsDisplay = profile.tags && profile.tags.length > 0 
                    ? `<p><strong>Tags:</strong> ${profile.tags.map(tag => `<span class="tag-badge">${tag}</span>`).join(' ')}</p>`
                    : '<p><strong>Tags:</strong> <span class="no-tags">None</span></p>';
                
                searchResultsHtml += `
                    <div class="search-result-item">
                        <h4>${clickableName}</h4>
                        <p><strong>Username:</strong> @${profile.username}</p>
                        <p><strong>Public ID:</strong> ${profile.public_id}</p>
                        <p><strong>Status:</strong> ${connectionStatus}</p>
                        ${tagsDisplay}
                    </div>
                `;
            });
        }
        
        searchResultsContainer.innerHTML = searchResultsHtml;
    }
}

/**
 * Format connection status for display
 */
function formatConnectionStatus(status) {
    const statusMap = {
        'unconnected': '<span style="color: #6c757d;">Unconnected</span>',
        'pending': '<span style="color: #ffc107;">Pending</span>',
        'connected': '<span style="color: #28a745;">Connected</span>',
        'rejected': '<span style="color: #dc3545;">Rejected</span>',
        'blocked': '<span style="color: #dc3545;">Blocked</span>'
    };
    
    return statusMap[status] || '<span style="color: #6c757d;">Unknown</span>';
}

/**
 * View public profile
 */
async function viewPublicProfile(profileId) {
    if (!window.API_UTILS.isAuthenticated()) return;

    try {
        const { response, data } = await window.API_UTILS.apiRequest(`/api/profiles/${profileId}/`);

        if (response.ok) {
            // Show profile details in a popup modal instead of changing the User Interface
            showProfileModal(data);
        }
    } catch (error) {
        window.API_UTILS.handleApiError(error, 'loading public profile');
    }
}

// Export functions for use in other modules
window.SEARCH = {
    searchByUsername,
    searchByPublicId,
    searchByTag,
    viewPublicProfile,
    formatConnectionStatus
};

// Make functions globally available for onclick handlers
window.searchByUsername = searchByUsername;
window.searchByPublicId = searchByPublicId;
window.searchByTag = searchByTag;
window.viewPublicProfile = viewPublicProfile;
window.formatConnectionStatus = formatConnectionStatus;

