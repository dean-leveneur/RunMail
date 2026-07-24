// --- Etat global ---
let isAuthenticated = false;
let isAutomationRunning = false;
let statsInterval = null;
let nextCheckTimer = null;

// --- Notifications ---
function showNotification(message, type = 'success') {
    const notification = document.getElementById('notification');
    const messageEl = document.getElementById('notification-message');
    const icon = notification.querySelector('i');
    messageEl.textContent = message;
    notification.className = `notification ${type} show`;
    icon.className = type === 'success' ? 'fas fa-check-circle' :
                        type === 'error' ? 'fas fa-exclamation-circle' :
                        'fas fa-exclamation-triangle';
    setTimeout(() => { notification.classList.remove('show'); }, 3000);
}

// --- Logs ---
function addLog(message, type = 'info') {
    const logArea = document.getElementById('logArea');
    const time = new Date().toLocaleTimeString('fr-FR');
    const entry = document.createElement('div');
    entry.className = `log-entry ${type}`;
    entry.innerHTML = `<span class="log-time">[${time}]</span><span>${message}</span>`;
    logArea.appendChild(entry);
    logArea.scrollTop = logArea.scrollHeight;
}
function clearLogs() {
    const logArea = document.getElementById('logArea');
    logArea.innerHTML = '';
    addLog('Journal effacé.', 'info');
}

// --- Authentification ---
async function checkAuthStatus() {
    try {
        const response = await fetch('/api/auth/status');
        const data = await response.json();
        setAuthenticated(data.authenticated);
    } catch (error) {
        setAuthenticated(false);
    }
}
function setAuthenticated(authenticated) {
    isAuthenticated = authenticated;
    const testButton = document.getElementById('testButton');
    const startButton = document.getElementById('startButton');
    const connectionStatus = document.getElementById('connectionStatus');
    if (authenticated) {
        testButton.disabled = true;
        startButton.disabled = false;
        connectionStatus.innerHTML = '<i class="fas fa-plug"></i> Connecté';
        connectionStatus.className = 'status-badge status-connected';
    } else {
        testButton.disabled = false;
        startButton.disabled = true;
        connectionStatus.innerHTML = '<i class="fas fa-plug"></i> Non connecté';
        connectionStatus.className = 'status-badge status-disconnected';
    }
}
async function testConnection() {
    try {
        addLog('Test de connexion à la messagerie...', 'info');
        const response = await fetch('/api/test-connection');
        const data = await response.json();
        if (data.success) {
            setAuthenticated(true);
            addLog('✅ Connexion à la messagerie réussie !', 'success');
            showNotification('Connexion réussie !', 'success');
        } else {
            setAuthenticated(false);
            addLog('❌ Échec de connexion: ' + data.message, 'error');
            showNotification('Échec de connexion', 'error');
        }
    } catch (error) {
        setAuthenticated(false);
        addLog(`Erreur test : ${error.message}`, 'error');
    }
}

// --- Automatisation ---
async function startAutomation() {
    try {
        addLog('Démarrage de l\'automatisation...', 'info');
        const response = await fetch('/api/automation/start', { method: 'POST' });
        const data = await response.json();
        if (data.success) {
            isAutomationRunning = true;
            updateAutomationUI();
            addLog('✅ Automatisation démarrée', 'success');
            showNotification('Automatisation démarrée', 'success');
            startStatsPolling();
            startNextCheckTimer();
        } else {
            addLog('Erreur démarrage : ' + data.message, 'error');
            showNotification('Erreur : ' + data.message, 'error');
        }
    } catch (error) {
        addLog(`Erreur démarrage : ${error.message}`, 'error');
        showNotification('Erreur de démarrage', 'error');
    }
}
async function stopAutomation() {
    try {
        addLog('Arrêt de l\'automatisation...', 'info');
        const response = await fetch('/api/automation/stop', { method: 'POST' });
        const data = await response.json();
        if (data.success) {
            isAutomationRunning = false;
            updateAutomationUI();
            addLog('⏹️ Automatisation arrêtée', 'info');
            showNotification('Automatisation arrêtée', 'warning');
            stopStatsPolling();
            clearTimeout(nextCheckTimer);
            document.getElementById('nextCheck').textContent = '-';
        } else {
            addLog('Erreur arrêt : ' + data.message, 'error');
        }
    } catch (error) {
        addLog(`Erreur arrêt : ${error.message}`, 'error');
    }
}
function updateAutomationUI() {
    const startButton = document.getElementById('startButton');
    const stopButton = document.getElementById('stopButton');
    const automationStatus = document.getElementById('automationStatus');
    if (isAutomationRunning) {
        startButton.disabled = true;
        stopButton.disabled = false;
        automationStatus.innerHTML = '<span style="color: #27ae60;">🟢 En cours d\'exécution</span>';
    } else {
        startButton.disabled = !isAuthenticated;
        stopButton.disabled = true;
        automationStatus.innerHTML = '<span style="color: #e74c3c;">🔴 Arrêté</span>';
    }
}
function startNextCheckTimer() {
    let seconds = 60;
    function updateTimer() {
        document.getElementById('nextCheck').textContent = `${seconds} secondes`;
        seconds--;
        if (seconds < 0) {
            seconds = 60;
            addLog('Vérification des nouveaux emails...', 'info');
        }
        nextCheckTimer = setTimeout(updateTimer, 1000);
    }
    updateTimer();
}

// --- Statistiques ---
async function fetchStats() {
    try {
        const response = await fetch('/api/stats');
        if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
        const data = await response.json();
        document.getElementById('emailsProcessed').textContent = data.emails_processed || 0;
        document.getElementById('responsesGenerated').textContent = data.responses_generated || 0;
        document.getElementById('lastActivity').textContent = data.last_activity || 'Aucune';
        document.getElementById('lastError').textContent = data.last_error || 'Aucune';
        if (data.is_running !== undefined) {
            isAutomationRunning = data.is_running;
            updateAutomationUI();
        }
    } catch (error) {
        addLog('Erreur lors de la récupération des statistiques', 'error');
    }
}
function startStatsPolling() {
    fetchStats();
    statsInterval = setInterval(fetchStats, 2000);
}
function stopStatsPolling() {
    if (statsInterval) {
        clearInterval(statsInterval);
        statsInterval = null;
    }
}

// --- Paramètres (env + prompts) ---
async function loadEnvFields() {
    const fields = await fetch('/api/settings/env-fields').then(r=>r.json());
    const container = document.getElementById('envFields');
    container.innerHTML = "";
    fields.forEach(field => {
        let type = (field.key.toLowerCase().includes("password")) ? "password" : "text";
        let input = `<div class="env-field">
            <label>${field.label}</label>
            <input type="${type}" id="env_${field.key}" value="${field.value || ""}" autocomplete="off" />
        </div>`;
        container.innerHTML += input;
    });
}
async function loadPrompts() {
    let extraction = await fetch('/api/settings/prompt/extraction').then(r=>r.json());
    document.getElementById('extractionEditor').value = extraction.content || "";
    let generation = await fetch('/api/settings/prompt/generation').then(r=>r.json());
    document.getElementById('generationEditor').value = generation.content || "";
    let signature = await fetch('/api/settings/prompt/signature').then(r=>r.json());
    document.getElementById('signatureEditor').value = signature.content || "";
}
function openSettings() {
    document.getElementById('settingsPanel').style.display = 'block';
    document.getElementById('settingsOverlay').style.display = 'block';
    document.body.style.overflow = "hidden";
    loadEnvFields();
    loadPrompts();
}
function closeSettings() {
    document.getElementById('settingsPanel').style.display = 'none';
    document.getElementById('settingsOverlay').style.display = 'none';
    document.body.style.overflow = "";
}
async function saveEnvFields() {
    const fields = await fetch('/api/settings/env-fields').then(r=>r.json());
    let data = [];
    fields.forEach(field => {
        let value = document.getElementById('env_' + field.key).value;
        data.push({key: field.key, value: value});
    });
    await fetch('/api/settings/env-fields', {
        method: "POST",
        headers: {"Content-Type":"application/json"},
        body: JSON.stringify(data)
    });
    // Prompts
    await fetch('/api/settings/prompt/extraction', {
        method: "POST",
        headers: {"Content-Type":"application/json"},
        body: JSON.stringify({content: document.getElementById('extractionEditor').value})
    });
    await fetch('/api/settings/prompt/generation', {
        method: "POST",
        headers: {"Content-Type":"application/json"},
        body: JSON.stringify({content: document.getElementById('generationEditor').value})
    });
    await fetch('/api/settings/prompt/signature', {
        method: "POST",
        headers: {"Content-Type":"application/json"},
        body: JSON.stringify({content: document.getElementById('signatureEditor').value})
    });
    showNotification('Paramètres enregistrés !', 'success');
    closeSettings();
    setTimeout(()=>{ location.reload(); }, 1200);
}

// --- Initialisation ---
document.addEventListener('DOMContentLoaded', async () => {
    addLog('Application démarrée', 'info');
    await checkAuthStatus();
    await fetchStats();
    updateAutomationUI();
});
document.getElementById('settingsOverlay').addEventListener('click', closeSettings);
window.addEventListener('beforeunload', function(event) {
    // Arrêt de l'automatisation puis du serveur
    try {
        navigator.sendBeacon('/api/automation/stop');
        navigator.sendBeacon('/shutdown');
    } catch (e) {
        // fallback pour vieux navigateurs
        fetch('/api/automation/stop', {method: 'POST', keepalive: true});
        fetch('/shutdown', {method: 'POST', keepalive: true});
    }
});