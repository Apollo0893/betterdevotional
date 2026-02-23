// Playback Page JavaScript

// DOM Elements
const loadingState = document.getElementById('loadingState');
const errorState = document.getElementById('errorState');
const errorMessage = document.getElementById('errorMessage');
const devotionalContainer = document.getElementById('devotionalContainer');
const devotionalTopic = document.getElementById('devotionalTopic');
const devotionalDate = document.getElementById('devotionalDate');
const devotionalImage = document.getElementById('devotionalImage');
const audioPlayer = document.getElementById('audioPlayer');
const audioSource = document.getElementById('audioSource');
const devotionalText = document.getElementById('devotionalText');
const versesList = document.getElementById('versesList');

// State
let currentDevotional = null;

// Initialize page
document.addEventListener('DOMContentLoaded', () => {
    loadTodayDevotional();
});

// Load today's devotional
async function loadTodayDevotional() {
    try {
        showLoading();
        
        const response = await fetch('/api/devotional/today');
        
        if (!response.ok) {
            if (response.status === 404) {
                throw new Error('No devotional available for today. Please check back later.');
            }
            throw new Error(`Failed to load devotional: ${response.statusText}`);
        }
        
        const data = await response.json();
        currentDevotional = data;
        
        displayDevotional(data);
        hideLoading();
        
    } catch (error) {
        console.error('Error loading devotional:', error);
        showError(error.message);
    }
}

// Display devotional content
function displayDevotional(devotional) {
    // Set topic and date
    devotionalTopic.textContent = devotional.topic || 'Daily Devotional';
    devotionalDate.textContent = formatDate(devotional.date);
    
    // Set image
    if (devotional.image_url) {
        devotionalImage.src = devotional.image_url;
        devotionalImage.alt = `${devotional.topic} devotional image`;
    }
    
    // Set audio source
    if (devotional.audio_url) {
        audioSource.src = devotional.audio_url;
        audioPlayer.load();
    }
    
    // Set devotional text
    if (devotional.text) {
        devotionalText.textContent = devotional.text;
    }
    
    // Display verses
    if (devotional.verses && devotional.verses.length > 0) {
        displayVerses(devotional.verses);
    }
    
    // Show container
    devotionalContainer.classList.remove('hidden');
}

// Display Bible verses
function displayVerses(verses) {
    versesList.innerHTML = '';
    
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
        versesList.appendChild(verseItem);
    });
}

// Format date for display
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

// Show loading state
function showLoading() {
    loadingState.classList.remove('hidden');
    errorState.classList.add('hidden');
    devotionalContainer.classList.add('hidden');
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
    devotionalContainer.classList.add('hidden');
}

// Audio player event listeners
audioPlayer.addEventListener('error', (e) => {
    console.error('Audio playback error:', e);
    showError('Failed to load audio. Please try again later.');
});

audioPlayer.addEventListener('loadedmetadata', () => {
    console.log('Audio loaded successfully');
});
