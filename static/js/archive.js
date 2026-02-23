// Archive Page JavaScript

// DOM Elements
const loadingState = document.getElementById('loadingState');
const errorState = document.getElementById('errorState');
const errorMessage = document.getElementById('errorMessage');
const archiveContainer = document.getElementById('archiveContainer');
const prevWeekBtn = document.getElementById('prevWeekBtn');
const nextWeekBtn = document.getElementById('nextWeekBtn');
const weekRange = document.getElementById('weekRange');
const weekTopic = document.getElementById('weekTopic');
const devotionalList = document.getElementById('devotionalList');

// Modal elements
const devotionalModal = document.getElementById('devotionalModal');
const modalClose = document.getElementById('modalClose');
const modalTopic = document.getElementById('modalTopic');
const modalDate = document.getElementById('modalDate');
const modalImage = document.getElementById('modalImage');
const modalAudioPlayer = document.getElementById('modalAudioPlayer');
const modalAudioSource = document.getElementById('modalAudioSource');
const modalText = document.getElementById('modalText');
const modalVersesList = document.getElementById('modalVersesList');

// State
let currentWeekStart = null;
let availableWeeks = [];

// Initialize page
document.addEventListener('DOMContentLoaded', () => {
    initializeArchive();
    setupEventListeners();
});

// Setup event listeners
function setupEventListeners() {
    prevWeekBtn.addEventListener('click', navigateToPreviousWeek);
    nextWeekBtn.addEventListener('click', navigateToNextWeek);
    modalClose.addEventListener('click', closeModal);
    
    // Close modal on background click
    devotionalModal.addEventListener('click', (e) => {
        if (e.target === devotionalModal) {
            closeModal();
        }
    });
    
    // Close modal on Escape key
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && !devotionalModal.classList.contains('hidden')) {
            closeModal();
        }
    });
}

// Initialize archive with current week
async function initializeArchive() {
    try {
        showLoading();
        
        // Get available weeks
        const weeksResponse = await fetch('/api/archive/weeks');
        if (!weeksResponse.ok) {
            throw new Error('Failed to load archive weeks');
        }
        
        availableWeeks = await weeksResponse.json();
        
        // Start with most recent week or current week
        if (availableWeeks.length > 0) {
            currentWeekStart = availableWeeks[0];
        } else {
            currentWeekStart = getWeekStart(new Date());
        }
        
        await loadWeek(currentWeekStart);
        hideLoading();
        
    } catch (error) {
        console.error('Error initializing archive:', error);
        showError(error.message);
    }
}

// Load devotionals for a specific week
async function loadWeek(weekStartDate) {
    try {
        const response = await fetch(`/api/devotional/week/${weekStartDate}`);
        
        if (!response.ok) {
            throw new Error(`Failed to load week: ${response.statusText}`);
        }
        
        const data = await response.json();
        displayWeek(data);
        updateNavigationButtons();
        
    } catch (error) {
        console.error('Error loading week:', error);
        showError(error.message);
    }
}

// Display week information and devotionals
function displayWeek(weekData) {
    // Display week range
    const startDate = new Date(weekData.week_start);
    const endDate = new Date(weekData.week_end);
    weekRange.textContent = `${formatDateShort(startDate)} - ${formatDateShort(endDate)}`;
    
    // Display week topic
    if (weekData.topic) {
        weekTopic.textContent = `Topic: ${weekData.topic}`;
        weekTopic.classList.remove('hidden');
    } else {
        weekTopic.classList.add('hidden');
    }
    
    // Display devotional list
    displayDevotionalList(weekData.devotionals || []);
    
    // Show container
    archiveContainer.classList.remove('hidden');
}

// Display list of devotionals
function displayDevotionalList(devotionals) {
    devotionalList.innerHTML = '';
    
    if (devotionals.length === 0) {
        devotionalList.innerHTML = '<p style="text-align: center; color: var(--text-muted); padding: 2rem;">No devotionals available for this week.</p>';
        return;
    }
    
    devotionals.forEach(devotional => {
        const item = createDevotionalItem(devotional);
        devotionalList.appendChild(item);
    });
}

// Create devotional list item
function createDevotionalItem(devotional) {
    const item = document.createElement('div');
    item.className = 'devotional-item';
    
    const header = document.createElement('div');
    header.className = 'devotional-item-header';
    
    const date = document.createElement('span');
    date.className = 'devotional-item-date';
    date.textContent = formatDateShort(new Date(devotional.date));
    
    const duration = document.createElement('span');
    duration.className = 'devotional-item-duration';
    if (devotional.duration) {
        duration.textContent = formatDuration(devotional.duration);
    }
    
    header.appendChild(date);
    header.appendChild(duration);
    
    const preview = document.createElement('p');
    preview.className = 'devotional-item-preview';
    preview.textContent = devotional.preview || 'Click to view devotional';
    
    item.appendChild(header);
    item.appendChild(preview);
    
    // Add click handler to open modal
    if (devotional.has_audio) {
        item.addEventListener('click', () => openDevotionalModal(devotional.date));
    } else {
        item.style.opacity = '0.5';
        item.style.cursor = 'not-allowed';
    }
    
    return item;
}

// Open devotional in modal
async function openDevotionalModal(date) {
    try {
        const response = await fetch(`/api/devotional/${date}`);
        
        if (!response.ok) {
            throw new Error('Failed to load devotional');
        }
        
        const devotional = await response.json();
        displayDevotionalInModal(devotional);
        devotionalModal.classList.remove('hidden');
        
        // Pause audio when modal opens
        modalAudioPlayer.pause();
        
    } catch (error) {
        console.error('Error loading devotional:', error);
        alert('Failed to load devotional. Please try again.');
    }
}

// Display devotional in modal
function displayDevotionalInModal(devotional) {
    modalTopic.textContent = devotional.topic || 'Daily Devotional';
    modalDate.textContent = formatDate(devotional.date);
    
    if (devotional.image_url) {
        modalImage.src = devotional.image_url;
        modalImage.alt = `${devotional.topic} devotional image`;
    }
    
    if (devotional.audio_url) {
        modalAudioSource.src = devotional.audio_url;
        modalAudioPlayer.load();
    }
    
    if (devotional.text) {
        modalText.textContent = devotional.text;
    }
    
    if (devotional.verses && devotional.verses.length > 0) {
        displayVersesInModal(devotional.verses);
    }
}

// Display verses in modal
function displayVersesInModal(verses) {
    modalVersesList.innerHTML = '';
    
    verses.forEach(verse => {
        const verseItem = document.createElement('div');
        verseItem.className = 'verse-item';
        
        const reference = document.createElement('span');
        reference.className = 'verse-reference';
        reference.textContent = verse.reference;
        
        const text = document.createElement('p');
        text.className = 'verse-text';
        text.textContent = verse.text;
        
        verseItem.appendChild(reference);
        verseItem.appendChild(text);
        modalVersesList.appendChild(verseItem);
    });
}

// Close modal
function closeModal() {
    devotionalModal.classList.add('hidden');
    modalAudioPlayer.pause();
}

// Navigate to previous week
function navigateToPreviousWeek() {
    const currentDate = new Date(currentWeekStart);
    currentDate.setDate(currentDate.getDate() - 7);
    currentWeekStart = formatDateISO(currentDate);
    loadWeek(currentWeekStart);
}

// Navigate to next week
function navigateToNextWeek() {
    const currentDate = new Date(currentWeekStart);
    currentDate.setDate(currentDate.getDate() + 7);
    currentWeekStart = formatDateISO(currentDate);
    loadWeek(currentWeekStart);
}

// Update navigation button states
function updateNavigationButtons() {
    const today = new Date();
    const currentWeek = new Date(currentWeekStart);
    
    // Disable next button if current week is this week or in the future
    const weekEnd = new Date(currentWeek);
    weekEnd.setDate(weekEnd.getDate() + 6);
    
    if (weekEnd >= today) {
        nextWeekBtn.disabled = true;
    } else {
        nextWeekBtn.disabled = false;
    }
}

// Format date for display (full)
function formatDate(dateString) {
    const date = new Date(dateString);
    const options = { 
        weekday: 'long', 
        year: 'numeric', 
        month: 'long', 
        day: 'numeric' 
    };
    return date.toLocaleDateString('en-US', options);
}

// Format date for display (short)
function formatDateShort(date) {
    const options = { 
        month: 'short', 
        day: 'numeric',
        year: 'numeric'
    };
    return date.toLocaleDateString('en-US', options);
}

// Format date to ISO string (YYYY-MM-DD)
function formatDateISO(date) {
    return date.toISOString().split('T')[0];
}

// Format duration in seconds to readable string
function formatDuration(seconds) {
    const minutes = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${minutes}:${secs.toString().padStart(2, '0')}`;
}

// Get week start (Monday) for a given date
function getWeekStart(date) {
    const d = new Date(date);
    const day = d.getDay();
    const diff = d.getDate() - day + (day === 0 ? -6 : 1); // Adjust when day is Sunday
    d.setDate(diff);
    return formatDateISO(d);
}

// Show loading state
function showLoading() {
    loadingState.classList.remove('hidden');
    errorState.classList.add('hidden');
    archiveContainer.classList.add('hidden');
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
    archiveContainer.classList.add('hidden');
}
