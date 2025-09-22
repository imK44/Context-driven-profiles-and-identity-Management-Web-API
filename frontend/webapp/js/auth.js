/**
 * Authentication Module
 * Handles user registration, login, logout, and authentication state
 */

/**
 * Initialize authentication system
 */
function initAuth() {
    // Check if user is already logged in
    if (window.API_UTILS.isAuthenticated()) {
        showDashboard();
        loadDashboard();
    } else {
        showLogin();
    }
}

/**
 * Show login form
 */
function showLogin() {
    document.getElementById('loginForm').classList.remove('hidden');
    document.getElementById('registerForm').classList.add('hidden');
    document.getElementById('dashboard').classList.add('hidden');
    
    // Update API methods for unauthenticated state
    window.UI_UTILS.updateApiMethods(false);
}

/**
 * Show registration form
 */
function showRegister() {
    document.getElementById('loginForm').classList.add('hidden');
    document.getElementById('registerForm').classList.remove('hidden');
    document.getElementById('dashboard').classList.add('hidden');
    
    // Update API methods for unauthenticated state
    window.UI_UTILS.updateApiMethods(false);
}

/**
 * Show dashboard
 */
function showDashboard() {
    document.getElementById('loginForm').classList.add('hidden');
    document.getElementById('registerForm').classList.add('hidden');
    document.getElementById('dashboard').classList.remove('hidden');
    
    // Update API methods for authenticated state
    window.UI_UTILS.updateApiMethods(true);
}

/**
 * User login
 */
async function login() {
    const username = document.getElementById('loginUsername').value.trim();
    const password = document.getElementById('loginPassword').value.trim();

    if (!username || !password) {
        document.getElementById('loginError').textContent = 'Please fill in all fields';
        return;
    }

    try {
        const { response, data } = await window.API_UTILS.apiRequest('/api/token/', {
            method: 'POST',
            body: { username, password },
            skipAuth: true  // Skip authentication for login
        });

        if (response.ok) {
            window.API_UTILS.setAuthToken(data.access);
            await loadDashboard();
            showDashboard();
        } else {
            document.getElementById('loginError').textContent = data.detail || 'Login failed';
        }
    } catch (error) {
        document.getElementById('loginError').textContent = 'Login failed: ' + error.message;
    }
}

/**
 * User registration
 */
async function register() {
    const username = document.getElementById('registerUsername').value.trim();
    const password = document.getElementById('registerPassword').value.trim();
    const passwordConfirm = document.getElementById('registerPasswordConfirm').value.trim();
    const email = document.getElementById('registerEmail').value.trim();

    if (!username || !password || !passwordConfirm || !email) {
        document.getElementById('registerError').textContent = 'Please fill in all fields';
        return;
    }

    if (password !== passwordConfirm) {
        document.getElementById('registerError').textContent = 'Passwords do not match';
        return;
    }

    try {
        const { response, data } = await window.API_UTILS.apiRequest('/api/register/', {
            method: 'POST',
            body: { username, password, password_confirm: passwordConfirm, email },
            skipAuth: true  // Skip authentication for registration
        });

        if (response.ok) {
            // Auto-login after successful registration
            window.API_UTILS.setAuthToken(data.access);
            await loadDashboard();
            showDashboard();
        } else {
            document.getElementById('registerError').textContent = data.detail || 'Registration failed';
        }
    } catch (error) {
        document.getElementById('registerError').textContent = 'Registration failed: ' + error.message;
    }
}

/**
 * User logout
 */
function logout() {
    window.API_UTILS.clearAuthToken();
    showLogin();
    
    // Clear any cached data
    document.getElementById('profileInfo').innerHTML = '';
}

/**
 * Load dashboard data
 */
async function loadDashboard() {
    if (!window.API_UTILS.isAuthenticated()) return;

    try {
        const { response, data } = await window.API_UTILS.apiRequest('/api/me/');

        if (response.ok) {
            const dashboardHtml = `
                <div class="dashboard-content">
                    <h3>Dashboard</h3>
                    <div class="stats">
                        <div class="stat-item">
                            <span class="stat-label">Profiles:</span>
                            <a class="link" onclick="window.PROFILES.loadProfiles()">${data.profile_count}</a>
                        </div>
                        <div class="stat-item">
                            <span class="stat-label">Connections:</span>
                            <span class="stat-value">${data.total_connections}</span>
                        </div>
                    </div>
                    <div class="user-info">
                        <p><strong>User:</strong> ${data.username}</p>
                        <p><strong>Email:</strong> ${data.email}</p>
                    </div>
                </div>
            `;
            
            window.UI_UTILS.updateElementContent('profileInfo', dashboardHtml + 
                window.UI_UTILS.createNavigationLinks(`<a class="link" onclick="logout()">logout</a>`));
        }
    } catch (error) {
        window.API_UTILS.handleApiError(error, 'loading dashboard');
    }
}

// Export functions for use in other modules
window.AUTH = {
    initAuth,
    showLogin,
    showRegister,
    showDashboard,
    login,
    register,
    logout,
    loadDashboard
};
