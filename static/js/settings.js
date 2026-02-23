// Settings Page JavaScript

// DOM Elements
const loadingState = document.getElementById('loadingState');
const errorState = document.getElementById('errorState');
const errorMessage = document.getElementById('errorMessage');
const settingsContainer = document.getElementById('settingsContainer');
const settingsForm = document.getElementById('settingsForm');
const voiceSelect = document.getElementById('voiceSelect');
const devotionalLength = document.getElementById('devotionalLength');
const generationTime = document.getElementById('generationTime');
const musicFolder = document.getElementById('musicFolder');
const musicPostCount = document.getElementById('musicPostCount');
const topicAssignments = document.getElementById('topicAssignments');
const saveBtn = document.getElementById('saveBtn');
const cancelBtn = document.getElementById('cancelBtn');
const feedbackMessage = document.getElementById('feedbackMessage');

// State
let currentConfig = null;
let currentTopics = {};
let availableVoices = [];

// Initialize page
document.addEventListener('DOMContentLoaded', () => {
    initializeSettings();
    setupEventListeners();
});

// Setup event listeners
function setupEventListeners() {
    settingsForm.addEventListener('submit', handleFormSubmit);
    cancelBtn.addEventListener('click', () => {
        window.location.href = '/static/index.html';
    });
}

// Initialize settings page
async function initializeSettings() {
    try {
        showLoading();
        
        // Load configuration and voices in parallel
        await Promise.all([
            loadConfiguration(),
            loadVoices(),
            loadTopics()
        ]);
        
        populateForm();
        hideLoading();
        
    } catch (error) {
        console.error('Error initializing settings:', error);
        showError(error.message);
    }
}

// Load current configuration
async function loadConfiguration() {
    const response = await fetch('/api/config');
    
    if (!response.ok) {
        throw new Error('Failed to load configuration');
    }
    
    currentConfig = await response.json();
}

// Load available voices
async function loadVoices() {
    const response = await fetch('/api/config/voices');
    
    if (!response.ok) {
        throw new Error('Failed to load voices');
    }
    
    availableVoices = await response.json();
}

// Load topic assignments
async function loadTopics() {
    const response = await fetch('/api/topics');
    
    if (!response.ok) {
        throw new Error('Failed to load topics');
    }
    
    currentTopics = await response.json();
}

// Populate form with current values
function populateForm() {
    // Populate voice select
    populateVoiceSelect();
    
    // Set form values
    if (currentConfig) {
        devotionalLength.value = currentConfig.devotional_length_minutes || 15;
        generationTime.value = currentConfig.generation_time || '06:00';
        musicFolder.value = currentConfig.music_folder || '/data/music';
        musicPostCount.value = currentConfig.music_post_count || 2;
        voiceSelect.value = currentConfig.tts_voice || '';
    }
    
    // Populate topic assignments
    populateTopicAssignments();
    
    // Show container
    settingsContainer.classList.remove('hidden');
}

// Populate voice select dropdown
function populateVoiceSelect() {
    voiceSelect.innerHTML = '';
    
    if (availableVoices.length === 0) {
        const option = document.createElement('option');
        option.value = '';
        option.textContent = 'No voices available';
        voiceSelect.appendChild(option);
        return;
    }
    
    availableVoices.forEach(voice => {
        const option = document.createElement('option');
        option.value = voice.id;
        option.textContent = voice.name || voice.id;
        voiceSelect.appendChild(option);
    });
}

// Populate topic assignment fields (4 weeks ahead)
function populateTopicAssignments() {
    topicAssignments.innerHTML = '';
    
    const today = new Date();
    
    for (let i = 0; i < 4; i++) {
        const weekStart = getWeekStart(today, i);
        const weekStartISO = formatDateISO(weekStart);
        
        const item = document.createElement('div');
        item.className = 'topic-assignment-item';
        
        const label = document.createElement('label');
        label.textContent = `Week ${i + 1}`;
        label.htmlFor = `topic-${i}`;
        
        const input = document.createElement('input');
        input.type = 'text';
        input.id = `topic-${i}`;
        input.name = `topic-${weekStartISO}`;
        input.className = 'form-control';
        input.placeholder = `Topic for ${formatDateShort(weekStart)}`;
        input.value = currentTopics[weekStartISO] || '';
        input.dataset.weekStart = weekStartISO;
        
        item.appendChild(label);
        item.appendChild(input);
        topicAssignments.appendChild(item);
    }
}

// Handle form submission
async function handleFormSubmit(e) {
    e.preventDefault();
    
    try {
        saveBtn.disabled = true;
        saveBtn.textContent = 'Saving...';
        hideFeedback();
        
        // Validate form
        if (!validateForm()) {
            saveBtn.disabled = false;
            saveBtn.textContent = 'Save Settings';
            return;
        }
        
        // Save configuration
        await saveConfiguration();
        
        // Save topics
        await saveTopics();
        
        showFeedback('Settings saved successfully!', 'success');
        saveBtn.disabled = false;
        saveBtn.textContent = 'Save Settings';
        
        // Reload configuration to confirm
        setTimeout(() => {
            window.location.reload();
        }, 1500);
        
    } catch (error) {
        console.error('Error saving settings:', error);
        showFeedback(error.message, 'error');
        saveBtn.disabled = false;
        saveBtn.textContent = 'Save Settings';
    }
}

// Validate form inputs
function validateForm() {
    const length = parseInt(devotionalLength.value);
    const postCount = parseInt(musicPostCount.value);
    const time = generationTime.value;
    
    if (length < 5 || length > 60) {
        showFeedback('Devotional length must be between 5 and 60 minutes', 'error');
        return false;
    }
    
    if (postCount < 0 || postCount > 10) {
        showFeedback('Music post count must be between 0 and 10', 'error');
        return false;
    }
    
    if (!time || !time.match(/^\d{2}:\d{2}$/)) {
        showFeedback('Invalid generation time format', 'error');
        return false;
    }
    
    if (!voiceSelect.value) {
        showFeedback('Please select a voice', 'error');
        return false;
    }
    
    return true;
}

// Save configuration
async function saveConfiguration() {
    const config = {
        devotional_length_minutes: parseInt(devotionalLength.value),
        generation_time: generationTime.value,
        tts_voice: voiceSelect.value,
        music_folder: musicFolder.value,
        music_post_count: parseInt(musicPostCount.value)
    };
    
    const response = await fetch('/api/config', {
        method: 'PUT',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(config)
    });
    
    if (!response.ok) {
        const error = await response.json();
        throw new Error(error.error || 'Failed to save configuration');
    }
}

// Save topic assignments
async function saveTopics() {
    const topicInputs = topicAssignments.querySelectorAll('input[type="text"]');
    
    for (const input of topicInputs) {
        const weekStart = input.dataset.weekStart;
        const topic = input.value.trim();
        
        if (topic) {
            const response = await fetch(`/api/topics/${weekStart}`, {
                method: 'PUT',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ topic })
            });
            
            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.error || `Failed to save topic for ${weekStart}`);
            }
        }
    }
}

// Get week start (Monday) for N weeks from today
function getWeekStart(date, weeksAhead = 0) {
    const d = new Date(date);
    d.setDate(d.getDate() + (weeksAhead * 7));
    const day = d.getDay();
    const diff = d.getDate() - day + (day === 0 ? -6 : 1); // Adjust when day is Sunday
    d.setDate(diff);
    return d;
}

// Format date to ISO string (YYYY-MM-DD)
function formatDateISO(date) {
    return date.toISOString().split('T')[0];
}

// Format date for display (short)
function formatDateShort(date) {
    const options = { 
        month: 'short', 
        day: 'numeric'
    };
    return date.toLocaleDateString('en-US', options);
}

// Show feedback message
function showFeedback(message, type) {
    feedbackMessage.textContent = message;
    feedbackMessage.className = `feedback-message ${type}`;
    feedbackMessage.classList.remove('hidden');
}

// Hide feedback message
function hideFeedback() {
    feedbackMessage.classList.add('hidden');
}

// Show loading state
function showLoading() {
    loadingState.classList.remove('hidden');
    errorState.classList.add('hidden');
    settingsContainer.classList.add('hidden');
}

// Hide loading state
function hideLoading() {
    loadingState.classList.add('hidden');
}

// Show error state
function showError(message) {
    errorMessage.textContent = message;
    errorState.classList.remove('hidden');
    loadingState.classList.add('hidden');
    settingsContainer.classList.add('hidden');
}
