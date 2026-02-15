/**
 * Cinematic Multi-Agent Narrative System
 * FIXED VERSION - With clearer speech and synchronized text
 */

const API_BASE = 'http://localhost:5000';

// Avatar images mapping
const AVATAR_IMAGES = {
    boy: 'https://api.dicebear.com/7.x/avataaars/svg?seed=boy&backgroundColor=b6e3f4',
    girl: 'https://api.dicebear.com/7.x/avataaars/svg?seed=girl&backgroundColor=ffdfbf',
    man: 'https://api.dicebear.com/7.x/avataaars/svg?seed=man&backgroundColor=c0aede',
    woman: 'https://api.dicebear.com/7.x/avataaars/svg?seed=woman&backgroundColor=ffd5dc',
    oldlady: 'https://api.dicebear.com/7.x/avataaars/svg?seed=elderly&backgroundColor=d1d4f9',
    king: 'https://api.dicebear.com/7.x/avataaars/svg?seed=king&backgroundColor=ffd700',
    queen: 'https://api.dicebear.com/7.x/avataaars/svg?seed=queen&backgroundColor=ffb6c1',
    thief: 'https://api.dicebear.com/7.x/avataaars/svg?seed=thief&backgroundColor=696969',
    peasant: 'https://api.dicebear.com/7.x/avataaars/svg?seed=peasant&backgroundColor=deb887',
    warrior: 'https://api.dicebear.com/7.x/avataaars/svg?seed=warrior&backgroundColor=dc143c'
};

// State
let state = {
    mode: 'template',
    templates: [],
    selectedTemplate: null,
    characters: [],
    settings: {
        max_turns: 25,
        temperature: 0.7,
        min_actions_required: 5
    },
    currentStory: null,
    executionTime: 0,
    player: {
        playing: false,
        currentEventIndex: 0,
        speed: 1000,
        playInterval: null
    }
};

// Selected background
let selectedBackground = 'village';
let selectedAvatarStyle = 'queen';
let editingCharacterIndex = null;
let tempSelectedAvatar = 'warrior';

// Speech synthesis voices - loaded after page load
let availableVoices = [];

// Initialize
document.addEventListener('DOMContentLoaded', init);

async function init() {
    setupEventListeners();
    await loadTemplates();
    await loadConfiguration();
    await loadVoices(); // Wait for voices to load
    console.log('✅ App fully initialized');
}

/**
 * ✅ Load and cache available voices - PROPERLY wait for them
 */
function loadVoices() {
    return new Promise((resolve) => {
        if ('speechSynthesis' in window) {
            const voices = window.speechSynthesis.getVoices();
            
            if (voices.length > 0) {
                availableVoices = voices;
                console.log(`✓ Loaded ${availableVoices.length} voices immediately`);
                resolve();
            } else {
                // Voices not loaded yet - wait for them
                window.speechSynthesis.onvoiceschanged = () => {
                    availableVoices = window.speechSynthesis.getVoices();
                    console.log(`✓ Loaded ${availableVoices.length} voices after delay`);
                    resolve();
                };
                
                // Fallback timeout in case onvoiceschanged never fires
                setTimeout(() => {
                    if (availableVoices.length === 0) {
                        availableVoices = window.speechSynthesis.getVoices();
                        console.log(`✓ Loaded ${availableVoices.length} voices via timeout`);
                    }
                    resolve();
                }, 1000);
            }
        } else {
            console.warn('Speech synthesis not supported');
            resolve();
        }
    });
}

/**
 * ✅ Get the best quality voice - enhanced selection
 */
function getBestVoice(isNarrator = false) {
    if (availableVoices.length === 0) {
        availableVoices = window.speechSynthesis.getVoices();
    }
    
    console.log(`🎭 Selecting voice for ${isNarrator ? 'NARRATOR' : 'CHARACTER'} from ${availableVoices.length} available voices`);
    
    // Filter for English voices only
    const englishVoices = availableVoices.filter(v => 
        v.lang.startsWith('en-') || v.lang === 'en'
    );
    
    console.log(`   Found ${englishVoices.length} English voices`);
    
    if (englishVoices.length === 0) {
        console.warn('   No English voices found, using default');
        return availableVoices[0] || null;
    }
    
    // Different voice preferences for narrator vs characters
    let preferredVoiceNames;
    
    if (isNarrator) {
        // Narrator: Deep, authoritative voices
        preferredVoiceNames = [
            'Google UK English Male',
            'Google US English Male',
            'Microsoft David',
            'Alex',
            'Daniel',
            'Google UK English Female',
            'Google US English Female'
        ];
    } else {
        // Characters: Clear, expressive voices
        preferredVoiceNames = [
            'Google UK English Female',
            'Google US English Female', 
            'Samantha',
            'Karen',
            'Microsoft Zira',
            'Victoria',
            'Google UK English Male',
            'Google US English'
        ];
    }
    
    // Try to find preferred voices
    for (const voiceName of preferredVoiceNames) {
        const voice = englishVoices.find(v => v.name.includes(voiceName));
        if (voice) {
            console.log(`   ✓ Selected: ${voice.name} (${voice.lang})`);
            return voice;
        }
    }
    
    // Fallback: Use first local English voice (better quality)
    const localVoice = englishVoices.find(v => v.localService === true);
    if (localVoice) {
        console.log(`   ✓ Selected local voice: ${localVoice.name}`);
        return localVoice;
    }
    
    // Last resort: first English voice
    console.log(`   ✓ Selected fallback: ${englishVoices[0].name}`);
    return englishVoices[0];
}

/**
 * Setup all event listeners
 */
function setupEventListeners() {
    // Tab navigation
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            if (!btn.disabled) {
                switchTab(btn.dataset.tab);
            }
        });
    });

    // Mode buttons
    document.querySelectorAll('.mode-btn').forEach(btn => {
        btn.addEventListener('click', () => switchMode(btn.dataset.mode));
    });

    // Template selector
    document.getElementById('template-selector').addEventListener('change', onTemplateSelect);

    // Character management
    document.getElementById('add-character-btn').addEventListener('click', () => openCharacterModal());
    
    // Settings sliders
    document.getElementById('max-turns').addEventListener('input', (e) => {
        state.settings.max_turns = parseInt(e.target.value);
        document.getElementById('turns-value').textContent = e.target.value;
    });
    
    document.getElementById('temperature').addEventListener('input', (e) => {
        state.settings.temperature = parseFloat(e.target.value);
        document.getElementById('temp-value').textContent = e.target.value;
    });
    
    document.getElementById('min-actions').addEventListener('input', (e) => {
        state.settings.min_actions_required = parseInt(e.target.value);
        document.getElementById('actions-value').textContent = e.target.value;
    });

    // Start simulation
    document.getElementById('start-simulation-btn').addEventListener('click', startGeneration);

    // Video controls
    document.getElementById('play-btn').addEventListener('click', playStory);
    document.getElementById('pause-btn').addEventListener('click', pauseStory);
    document.getElementById('restart-btn').addEventListener('click', restartStory);
    document.getElementById('speed-selector').addEventListener('change', changeSpeed);

    // Character form
    document.getElementById('character-form').addEventListener('submit', saveCharacter);

    // Modal close
    document.querySelector('.modal-close').addEventListener('click', closeCharacterModal);

    // Downloads
    document.getElementById('download-story').addEventListener('click', downloadStoryJSON);
    document.getElementById('download-text').addEventListener('click', downloadStoryText);
    document.getElementById('watch-again-btn').addEventListener('click', () => switchTab('watch'));
    document.getElementById('reset-btn').addEventListener('click', resetApp);
    document.getElementById('cancel-generation-btn').addEventListener('click', () => {
        if (confirm('Cancel story generation?')) {
            location.reload();
        }
    });

    // Background Selection
    document.querySelectorAll('.background-option').forEach(option => {
        option.addEventListener('click', () => {
            document.querySelectorAll('.background-option').forEach(opt => {
                opt.classList.remove('active');
            });
            option.classList.add('active');
            selectedBackground = option.dataset.background;
            console.log('✓ Background selected:', selectedBackground);
        });
    });

    // Global Avatar Style Selection
    document.querySelectorAll('.avatar-option').forEach(option => {
        option.addEventListener('click', () => {
            document.querySelectorAll('.avatar-option').forEach(opt => {
                opt.classList.remove('active');
            });
            option.classList.add('active');
            selectedAvatarStyle = option.dataset.avatar;
            console.log('✓ Avatar style selected:', selectedAvatarStyle);
        });
    });

    // Avatar selection in modal
    document.querySelectorAll('.avatar-option-modal').forEach(option => {
        option.addEventListener('click', () => {
            document.querySelectorAll('.avatar-option-modal').forEach(opt => {
                opt.classList.remove('selected');
            });
            option.classList.add('selected');
            tempSelectedAvatar = option.dataset.avatar;
            console.log('✓ Avatar selected:', tempSelectedAvatar);
        });
    });
}

function switchTab(tabName) {
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.remove('active');
        if (btn.dataset.tab === tabName) {
            btn.classList.add('active');
        }
    });

    document.querySelectorAll('.tab-pane').forEach(pane => {
        pane.classList.remove('active');
    });
    document.getElementById(`${tabName}-tab`).classList.add('active');
}

function switchMode(mode) {
    state.mode = mode;
    
    document.querySelectorAll('.mode-btn').forEach(btn => {
        btn.classList.remove('active');
        if (btn.dataset.mode === mode) {
            btn.classList.add('active');
        }
    });

    if (mode === 'template') {
        document.getElementById('template-mode').style.display = 'block';
        document.getElementById('custom-mode').style.display = 'none';
    } else {
        document.getElementById('template-mode').style.display = 'none';
        document.getElementById('custom-mode').style.display = 'block';
    }
}

async function loadTemplates() {
    try {
        const response = await fetch('../backend/example_stories.json');
        const templates = await response.json();
        
        state.templates = templates;
        
        const selector = document.getElementById('template-selector');
        selector.innerHTML = '<option value="">-- Choose a Template --</option>';
        
        Object.keys(templates).forEach(key => {
            const template = templates[key];
            const option = document.createElement('option');
            option.value = key;
            option.textContent = template.story_seed.title;
            selector.appendChild(option);
        });
        
    } catch (error) {
        console.error('Error loading templates:', error);
    }
}

function onTemplateSelect(e) {
    const templateKey = e.target.value;
    if (!templateKey) return;
    
    const template = state.templates[templateKey];
    state.selectedTemplate = template;
    
    const preview = document.getElementById('template-preview');
    preview.innerHTML = `
        <h3>${template.story_seed.title}</h3>
        <p><strong>Description:</strong> ${template.story_seed.description}</p>
        <p><strong>Setting:</strong> ${template.story_seed.setting}</p>
        <p><strong>Characters:</strong> ${template.characters.map(c => c.name).join(', ')}</p>
    `;
    
    state.characters = template.characters.map((char, i) => ({
        ...char,
        avatar: Object.keys(AVATAR_IMAGES)[i % Object.keys(AVATAR_IMAGES).length],
        color: `hsl(${i * 360 / template.characters.length}, 70%, 60%)`
    }));
    
    renderCharacters();
}

async function loadConfiguration() {
    try {
        const response = await fetch(`${API_BASE}/config`);
        const data = await response.json();
        
        if (data.success && data.config.characters.length > 0) {
            state.characters = data.config.characters.map((char, i) => ({
                ...char,
                avatar: char.avatar || Object.keys(AVATAR_IMAGES)[i % Object.keys(AVATAR_IMAGES).length],
                color: `hsl(${i * 360 / data.config.characters.length}, 70%, 60%)`
            }));
            
            renderCharacters();
        }
    } catch (error) {
        console.error('Error loading config:', error);
    }
}

function renderCharacters() {
    const container = document.getElementById('characters-editor');
    
    if (state.characters.length === 0) {
        container.innerHTML = '<p style="color: #999; text-align: center;">No characters yet. Click "Add Character" to create one.</p>';
        return;
    }
    
    container.innerHTML = state.characters.map((char, index) => `
        <div class="character-card" style="border-left-color: ${char.color}">
            <div style="display: flex; align-items: center; gap: 15px;">
                <img src="${AVATAR_IMAGES[char.avatar]}" alt="${char.name}" style="width: 60px; height: 60px; border-radius: 50%; border: 3px solid ${char.color};">
                <div class="character-info">
                    <h4>${char.name} <span style="font-size: 0.8rem; color: #999;">(${char.avatar})</span></h4>
                    <p>${char.persona}</p>
                    <p><small><strong>Goals:</strong> ${char.goals.join(', ')}</small></p>
                </div>
            </div>
            <div class="character-actions">
                <button class="btn-icon" onclick="editCharacter(${index})">
                    <i class="fas fa-edit"></i>
                </button>
                <button class="btn-icon" onclick="deleteCharacter(${index})">
                    <i class="fas fa-trash"></i>
                </button>
            </div>
        </div>
    `).join('');
}

function openCharacterModal(index = null) {
    editingCharacterIndex = index;
    const modal = document.getElementById('character-modal');
    modal.classList.add('active');
    
    if (index !== null) {
        const char = state.characters[index];
        document.getElementById('char-name').value = char.name;
        document.getElementById('char-persona').value = char.persona;
        document.getElementById('char-goals').value = char.goals.join('\n');
        document.getElementById('char-inventory').value = (char.inventory || []).join(', ');
        document.getElementById('char-color').value = char.color || '#667eea';
        tempSelectedAvatar = char.avatar || 'warrior';
        
        document.querySelectorAll('.avatar-option-modal').forEach(opt => {
            opt.classList.remove('selected');
            if (opt.dataset.avatar === tempSelectedAvatar) {
                opt.classList.add('selected');
            }
        });
    } else {
        document.getElementById('character-form').reset();
        document.getElementById('char-color').value = `hsl(${state.characters.length * 60}, 70%, 60%)`;
        tempSelectedAvatar = 'warrior';
        
        document.querySelectorAll('.avatar-option-modal').forEach(opt => {
            opt.classList.remove('selected');
            if (opt.dataset.avatar === 'warrior') {
                opt.classList.add('selected');
            }
        });
    }
}

function closeCharacterModal() {
    document.getElementById('character-modal').classList.remove('active');
    editingCharacterIndex = null;
}

function saveCharacter(e) {
    e.preventDefault();
    
    const character = {
        name: document.getElementById('char-name').value,
        persona: document.getElementById('char-persona').value,
        goals: document.getElementById('char-goals').value.split('\n').filter(g => g.trim()),
        inventory: document.getElementById('char-inventory').value.split(',').map(i => i.trim()).filter(i => i),
        traits: [],
        avatar: tempSelectedAvatar,
        color: document.getElementById('char-color').value
    };
    
    if (editingCharacterIndex !== null) {
        state.characters[editingCharacterIndex] = character;
    } else {
        state.characters.push(character);
    }
    
    renderCharacters();
    closeCharacterModal();
}

function editCharacter(index) {
    openCharacterModal(index);
}

function deleteCharacter(index) {
    if (confirm(`Delete ${state.characters[index].name}?`)) {
        state.characters.splice(index, 1);
        renderCharacters();
    }
}

function buildConfiguration() {
    let storySeed;
    
    if (state.mode === 'template' && state.selectedTemplate) {
        storySeed = state.selectedTemplate.story_seed;
    } else {
        storySeed = {
            title: document.getElementById('custom-title').value || 'Untitled Story',
            description: document.getElementById('custom-description').value || 'A mysterious tale unfolds...',
            setting: document.getElementById('custom-setting').value || 'Unknown location'
        };
    }
    
    return {
        story_seed: storySeed,
        characters: state.characters,
        simulation_settings: {
            max_turns: state.settings.max_turns,
            temperature: state.settings.temperature,
            min_actions_required: state.settings.min_actions_required,
            model_name: 'llama2:7b-chat',
            max_context_length: 4096,
            max_tokens_per_prompt: 200
        }
    };
}

// Make functions global
window.editCharacter = editCharacter;
window.deleteCharacter = deleteCharacter;

/**
 * HARDCODED TEST STORY - Load instantly for testing
 */
function loadTestStory() {
    console.log('🧪 Loading test story...');
    
    const testStory = {
        "metadata": {
            "title": "The Enchanted Kitchen",
            "description": "Ava and Elias discover magic in their everyday kitchen",
            "total_turns": 12,
            "total_actions": 12
        },
        "events": [
            {
                "speaker": "Narrator",
                "content": "It was a quiet Sunday morning when Ava first noticed something unusual about the kitchen.",
                "type": "narration",
                "turn": 1
            },
            {
                "speaker": "Ava Rahman",
                "content": "Elias, did you see that? The teacup just moved by itself!",
                "type": "dialogue",
                "turn": 2
            },
            {
                "speaker": "Elias Ward",
                "content": "You must be imagining things. Teacups don't just move on their own.",
                "type": "dialogue",
                "turn": 3
            },
            {
                "speaker": "Narrator",
                "content": "But as Elias spoke, the cabinet doors began to gently swing open, revealing shelves filled with glowing ingredients.",
                "type": "narration",
                "turn": 4
            },
            {
                "speaker": "Ava Rahman",
                "content": "Look! The flour is sparkling like stardust, and the sugar is glowing!",
                "type": "action",
                "turn": 5
            },
            {
                "speaker": "Elias Ward",
                "content": "This is incredible! Maybe we should try mixing them together?",
                "type": "dialogue",
                "turn": 6
            },
            {
                "speaker": "Narrator",
                "content": "Ava carefully combined the magical ingredients. The mixture swirled with rainbow colors and began to float in the air.",
                "type": "narration",
                "turn": 7
            },
            {
                "speaker": "Ava Rahman",
                "content": "It's creating something! I can see shapes forming in the mixture.",
                "type": "action",
                "turn": 8
            },
            {
                "speaker": "Elias Ward",
                "content": "They look like tiny butterflies made of light! This kitchen has been enchanted all along!",
                "type": "dialogue",
                "turn": 9
            },
            {
                "speaker": "Narrator",
                "content": "The magical butterflies flew around the kitchen, leaving trails of sparkles. One landed on Ava's hand.",
                "type": "narration",
                "turn": 10
            },
            {
                "speaker": "Ava Rahman",
                "content": "I think the kitchen wants to share its magic with us. We just had to be patient enough to notice.",
                "type": "dialogue",
                "turn": 11
            },
            {
                "speaker": "Elias Ward",
                "content": "From now on, every meal we cook here will have a little bit of magic in it!",
                "type": "dialogue",
                "turn": 12
            }
        ],
        "conclusion": {
            "reason": "The kitchen revealed its magical nature to Ava and Elias, beginning their adventures in enchanted cooking."
        }
    };
    
    state.characters = [
        {
            name: "Ava Rahman",
            persona: "Curious and creative chef who notices details others miss",
            goals: ["Discover the magic in everyday things", "Learn to cook with enchanted ingredients"],
            avatar: "girl",
            color: "#e91e63",
            inventory: ["Magic whisk", "Cookbook of wonders"]
        },
        {
            name: "Elias Ward",
            persona: "Practical and scientific, but open to wonder",
            goals: ["Support Ava's discoveries", "Document magical phenomena"],
            avatar: "man",
            color: "#2196f3",
            inventory: ["Notebook", "Measuring tools"]
        }
    ];
    
    state.currentStory = testStory;
    selectedBackground = 'room';
    
    console.log('✅ Test story loaded!');
    
    enableTab('watch');
    preparePlayer();
    switchTab('watch');
    
    alert('✅ Test story loaded!\n\n12 events ready to play.\n\nClick Play to start!');
}

window.loadTestStory = loadTestStory;

/**
 * ✅ Test voice quality - call from console: testVoice()
 */
window.testVoice = function() {
    const testText = "Hello! This is a voice test. Can you hear me clearly?";
    const utterance = new SpeechSynthesisUtterance(testText);
    utterance.voice = getBestVoice(false);
    utterance.rate = 0.85;
    utterance.pitch = 1.1;
    utterance.volume = 1.0;
    
    console.log('🔊 Testing voice:', utterance.voice?.name);
    window.speechSynthesis.speak(utterance);
};

/**
 * ✅ List all available voices - call from console: listVoices()
 */
window.listVoices = function() {
    const voices = window.speechSynthesis.getVoices();
    console.log(`\n📢 Available Voices (${voices.length} total):\n`);
    voices.forEach((voice, i) => {
        console.log(`${i + 1}. ${voice.name}`);
        console.log(`   Language: ${voice.lang}`);
        console.log(`   Local: ${voice.localService ? 'Yes' : 'No'}`);
        console.log(`   Default: ${voice.default ? 'Yes' : 'No'}\n`);
    });
};

async function startGeneration() {
    if (state.characters.length < 2) {
        alert('Please add at least 2 characters!');
        return;
    }
    
    if (state.mode === 'custom') {
        const title = document.getElementById('custom-title').value;
        const desc = document.getElementById('custom-description').value;
        if (!title || !desc) {
            alert('Please fill in story title and description!');
            return;
        }
    }
    
    if (state.mode === 'template' && !state.selectedTemplate) {
        alert('Please select a template!');
        return;
    }
    
    switchTab('generating');
    enableTab('generating');
    
    const config = buildConfiguration();
    document.getElementById('gen-max-turn').textContent = config.simulation_settings.max_turns;
    document.getElementById('gen-current-turn').textContent = '0';
    document.getElementById('gen-action-count').textContent = '0';
    document.getElementById('gen-status').textContent = 'Starting...';
    document.getElementById('gen-progress-fill').style.width = '0%';
    
    try {
        const response = await fetch(`${API_BASE}/start`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ config_override: config })
        });
        
        const data = await response.json();
        
        if (data.success) {
            console.log('✓ Simulation started in background');
            pollProgress(config.simulation_settings.max_turns);
        } else {
            throw new Error(data.error);
        }
        
    } catch (error) {
        console.error('Generation error:', error);
        alert(`Generation failed: ${error.message}`);
        document.getElementById('gen-status').textContent = 'Error!';
    }
}

function pollProgress(maxTurns) {
    const pollInterval = setInterval(async () => {
        try {
            const response = await fetch(`${API_BASE}/progress`);
            const progress = await response.json();
            
            console.log(`Progress: Turn ${progress.current_turn}/${maxTurns}, Status: ${progress.status}`);
            
            document.getElementById('gen-current-turn').textContent = progress.current_turn;
            document.getElementById('gen-action-count').textContent = progress.actions_count;
            document.getElementById('gen-status').textContent = progress.status;
            
            const percentage = (progress.current_turn / maxTurns) * 100;
            document.getElementById('gen-progress-fill').style.width = `${percentage}%`;
            
            if (progress.status === 'complete') {
                clearInterval(pollInterval);
                
                console.log('✓ Simulation complete! Fetching result...');
                
                const resultResponse = await fetch(`${API_BASE}/result`);
                const resultData = await resultResponse.json();
                
                if (resultData.success) {
                    state.currentStory = resultData.story_output;
                    state.executionTime = 0;
                    
                    document.getElementById('gen-progress-fill').style.background = 'linear-gradient(90deg, #4caf50, #8bc34a)';
                    document.getElementById('gen-status').textContent = 'Complete!';
                    
                    console.log('✓ Story loaded successfully');
                    
                    preparePlayer();
                    
                    enableTab('watch');
                    enableTab('results');
                    
                    setTimeout(() => {
                        if (confirm('Story generated successfully! Watch it now?')) {
                            switchTab('watch');
                        }
                    }, 1000);
                } else {
                    throw new Error('Failed to fetch result');
                }
            } else if (progress.status === 'error') {
                clearInterval(pollInterval);
                document.getElementById('gen-status').textContent = `Error: ${progress.error}`;
                alert(`Generation failed: ${progress.error}`);
            }
            
        } catch (error) {
            console.error('Error polling progress:', error);
        }
    }, 1000);
}

/**
 * ✅ FIXED - Prepare player with background image
 */
function preparePlayer() {
    console.log('🎬 Preparing player...');
    
    if (!state.currentStory || !state.currentStory.events || state.currentStory.events.length === 0) {
        alert('⚠️ No story found! Generate story or click "Load Test Story".');
        return;
    }
    
    const stage = document.getElementById('player-stage');
    
    // Background images mapping
    const BACKGROUND_IMAGES = {
        room: 'https://images.unsplash.com/photo-1556912172-45b7abe8b7e1?w=1200&h=600&fit=crop',
        palace: 'https://images.unsplash.com/photo-1582719471137-c3967ca20f58?w=1200&h=600&fit=crop',
        garden: 'https://images.unsplash.com/photo-1585320806297-9794b3e4eeae?w=1200&h=600&fit=crop',
        forest: 'https://images.unsplash.com/photo-1511497584788-876760111969?w=1200&h=600&fit=crop',
        castle: 'https://images.unsplash.com/photo-1595265677860-9b2ca1855062?w=1200&h=600&fit=crop',
        village: 'https://images.unsplash.com/photo-1524492412937-b28074a5d7da?w=1200&h=600&fit=crop',
        market: 'https://images.unsplash.com/photo-1555396273-367ea4eb4db5?w=1200&h=600&fit=crop',
        desert: 'https://images.unsplash.com/photo-1509316785289-025f5b846b35?w=1200&h=600&fit=crop',
        battlefield: 'https://images.unsplash.com/photo-1518770660439-4636190af475?w=1200&h=600&fit=crop',
        mountain: 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=1200&h=600&fit=crop'
    };
    
    // Set background image
    const backgroundUrl = BACKGROUND_IMAGES[selectedBackground] || BACKGROUND_IMAGES.room;
    stage.style.backgroundImage = `url('${backgroundUrl}')`;
    stage.style.backgroundSize = 'cover';
    stage.style.backgroundPosition = 'center';
    stage.style.minHeight = '400px';
    stage.style.position = 'relative';
    
    console.log('✓ Background set:', selectedBackground);
    
    // Create character avatars positioned ON background
    stage.innerHTML = state.characters.map((char, i) => `
        <div class="character-avatar" id="player-avatar-${i}" style="position: absolute; bottom: 20px; left: ${(100 / (state.characters.length + 1)) * (i + 1)}%; transform: translateX(-50%);">
            <div class="avatar-circle" style="background: ${char.color}; padding: 5px; width: 100px; height: 100px; border-radius: 50%; display: flex; align-items: center; justify-content: center; box-shadow: 0 4px 12px rgba(0,0,0,0.3); transition: all 0.3s;">
                <img src="${AVATAR_IMAGES[char.avatar]}" alt="${char.name}" style="width: 90px; height: 90px; border-radius: 50%;">
            </div>
            <div class="avatar-name" style="margin-top: 10px; font-weight: 600; color: white; text-shadow: 2px 2px 4px rgba(0,0,0,0.8); text-align: center;">${char.name}</div>
        </div>
    `).join('');
    
    document.getElementById('total-events').textContent = state.currentStory.events.length;
    document.getElementById('current-event').textContent = '0';
    document.getElementById('player-narrative').innerHTML = '';
    
    state.player.currentEventIndex = 0;
    state.player.playing = false;
    
    console.log('✅ Player ready!');
}

function playStory() {
    if (state.player.playing) return;
    
    state.player.playing = true;
    document.getElementById('play-btn').style.display = 'none';
    document.getElementById('pause-btn').style.display = 'inline-flex';
    
    playNextEvent();
}

function pauseStory() {
    state.player.playing = false;
    document.getElementById('play-btn').style.display = 'inline-flex';
    document.getElementById('pause-btn').style.display = 'none';
    
    if (state.player.playInterval) {
        clearTimeout(state.player.playInterval);
        state.player.playInterval = null;
    }
    
    // Stop speech
    if ('speechSynthesis' in window) {
        window.speechSynthesis.cancel();
    }
}

function restartStory() {
    pauseStory();
    state.player.currentEventIndex = 0;
    document.getElementById('current-event').textContent = '0';
    document.getElementById('player-narrative').innerHTML = '';
    
    state.characters.forEach((char, i) => {
        const avatar = document.getElementById(`player-avatar-${i}`);
        if (avatar) {
            const circle = avatar.querySelector('.avatar-circle');
            if (circle) {
                circle.style.transform = 'scale(1)';
                circle.style.boxShadow = '0 4px 12px rgba(0,0,0,0.3)';
            }
        }
    });
}

function changeSpeed(e) {
    state.player.speed = parseInt(e.target.value);
}

/**
 * ✅ PROPERLY FIXED - Play events with perfect speech-text sync
 */
async function playNextEvent() {
    if (!state.player.playing) return;
    
    if (state.player.currentEventIndex >= state.currentStory.events.length) {
        pauseStory();
        enableTab('results');
        showResults();
        
        setTimeout(() => {
            if (confirm('Story playback complete! View results?')) {
                switchTab('results');
            }
        }, 1000);
        return;
    }
    
    const event = state.currentStory.events[state.player.currentEventIndex];
    
    state.player.currentEventIndex++;
    document.getElementById('current-event').textContent = state.player.currentEventIndex;
    
    // ✅ Start speech AND text together, wait for speech to complete
    await speakEventWithSync(event);
    
    // Wait 1.5 seconds before next event
    console.log(`⏱️ Pausing 1.5s before next event`);
    
    await new Promise(resolve => setTimeout(resolve, 1500));
    
    // Continue to next event
    playNextEvent();
}

/**
 * ✅ PROPERLY SYNCHRONIZED - Speak event and show text when speech ACTUALLY starts
 */
function speakEventWithSync(event) {
    return new Promise((resolve) => {
        if (!event.content || !('speechSynthesis' in window)) {
            // No speech - just show text and resolve immediately
            addEventToPlayer(event);
            if (event.speaker) {
                animateCharacter(event.speaker, event.type);
            }
            resolve();
            return;
        }
        
        // Cancel any ongoing speech
        window.speechSynthesis.cancel();
        
        // Small delay to ensure cancellation completes
        setTimeout(() => {
            const utterance = new SpeechSynthesisUtterance(event.content);
            
            // Determine if this is narrator or character
            const isNarrator = event.speaker === 'Narrator' || event.type === 'narration';
            
            // ✅ Use appropriate voice
            utterance.voice = getBestVoice(isNarrator);
            
            // ✅ Enhanced speech parameters for maximum clarity
            utterance.rate = 0.85;       // Slower = clearer
            utterance.pitch = isNarrator ? 0.9 : 1.1;  // Narrator: deeper, Characters: higher
            utterance.volume = 1.0;      // Full volume
            
            console.log(`🔊 Starting speech: "${event.content.substring(0, 60)}..."`);
            console.log(`   Voice: ${utterance.voice?.name || 'default'}, Rate: ${utterance.rate}, Pitch: ${utterance.pitch}`);
            
            // ✅ CRITICAL: Show text when speech ACTUALLY starts
            utterance.onstart = () => {
                console.log('   ✓ Speech started - displaying text NOW');
                addEventToPlayer(event);
                if (event.speaker) {
                    animateCharacter(event.speaker, event.type);
                }
            };
            
            // ✅ Resolve promise when speech ACTUALLY ends
            utterance.onend = () => {
                console.log('   ✓ Speech completed');
                resolve();
            };
            
            utterance.onerror = (error) => {
                console.error('   ✗ Speech error:', error);
                // Still show text if speech fails
                addEventToPlayer(event);
                if (event.speaker) {
                    animateCharacter(event.speaker, event.type);
                }
                resolve();
            };
            
            // Start speaking
            window.speechSynthesis.speak(utterance);
            
        }, 100); // Longer delay for clean cancellation
    });
}

/**
 * ✅ Display event text (called AFTER speech starts)
 */
function addEventToPlayer(event) {
    const narrative = document.getElementById('player-narrative');
    
    // Remove highlight from previous events
    document.querySelectorAll('.narrative-event').forEach(ev => ev.classList.remove('playing'));
    
    const eventDiv = document.createElement('div');
    eventDiv.className = `narrative-event ${event.type} playing`;
    
    let icon = '💬';
    if (event.type === 'action') icon = '⚡';
    if (event.type === 'narration') icon = '📖';
    
    eventDiv.innerHTML = `
        <div class="event-header">
            <span class="event-speaker">${icon} ${event.speaker || 'Narrator'}</span>
            <span class="event-turn">Turn ${event.turn || 0}</span>
        </div>
        <div class="event-content">${event.content}</div>
    `;
    
    narrative.appendChild(eventDiv);
    narrative.scrollTop = narrative.scrollHeight;
}

/**
 * ✅ FIXED - Animate with WHITE GLOW
 */
function animateCharacter(characterName, eventType) {
    const charIndex = state.characters.findIndex(c => c.name === characterName);
    if (charIndex === -1) return;

    // Remove glow from ALL characters
    state.characters.forEach((char, i) => {
        const avatar = document.getElementById(`player-avatar-${i}`);
        if (avatar) {
            const circle = avatar.querySelector('.avatar-circle');
            if (circle) {
                circle.style.transform = 'scale(1)';
                circle.style.boxShadow = '0 4px 12px rgba(0,0,0,0.3)';
            }
        }
    });

    const avatar = document.getElementById(`player-avatar-${charIndex}`);
    if (!avatar) return;

    const circle = avatar.querySelector('.avatar-circle');
    if (!circle) return;

    // Add glow effect
    if (eventType === 'dialogue' || eventType === 'action') {
        circle.style.transform = 'scale(1.2)';
        circle.style.boxShadow = '0 0 30px rgba(255, 255, 255, 0.9), 0 0 60px rgba(255, 255, 255, 0.6)';
        
        setTimeout(() => {
            circle.style.transform = 'scale(1)';
            circle.style.boxShadow = '0 4px 12px rgba(0,0,0,0.3)';
        }, 1000);
    }
}

function showResults() {
    if (!state.currentStory) return;
    
    document.getElementById('final-turns').textContent = state.currentStory.metadata.total_turns;
    document.getElementById('final-actions').textContent = state.currentStory.metadata.total_actions;
    document.getElementById('final-time').textContent = `${state.executionTime.toFixed(1)}s`;
    
    const completeStory = document.getElementById('complete-story');
    completeStory.innerHTML = state.currentStory.events.map(event => {
        let icon = '💬';
        if (event.type === 'action') icon = '⚡';
        if (event.type === 'narration') icon = '📖';
        
        return `
            <div style="margin-bottom: 15px; padding: 12px; background: #f9f9f9; border-radius: 8px;">
                <strong>${icon} ${event.speaker || 'Narrator'}</strong> (Turn ${event.turn || 0})<br>
                ${event.content}
            </div>
        `;
    }).join('');
    
    if (state.currentStory.conclusion) {
        completeStory.innerHTML += `
            <div style="margin-top: 20px; padding: 15px; background: #e8f5e9; border-radius: 8px; border-left: 4px solid #4caf50;">
                <strong>🎬 Story Conclusion:</strong> ${state.currentStory.conclusion.reason}
            </div>
        `;
    }
}

function enableTab(tabName) {
    document.querySelectorAll('.tab-btn').forEach(btn => {
        if (btn.dataset.tab === tabName) {
            btn.disabled = false;
        }
    });
}

function downloadStoryJSON() {
    if (!state.currentStory) {
        alert('No story to download!');
        return;
    }
    
    const dataStr = JSON.stringify(state.currentStory, null, 2);
    const blob = new Blob([dataStr], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    
    const a = document.createElement('a');
    a.href = url;
    a.download = `story_${Date.now()}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
}

function downloadStoryText() {
    if (!state.currentStory) {
        alert('No story to download!');
        return;
    }
    
    let text = `${state.currentStory.metadata.title}\n`;
    text += `${'='.repeat(50)}\n\n`;
    text += `${state.currentStory.metadata.description}\n\n`;
    text += `${'='.repeat(50)}\n\n`;
    
    state.currentStory.events.forEach(event => {
        const speaker = event.speaker || 'Narrator';
        const type = event.type === 'action' ? '[ACTION]' : event.type === 'narration' ? '[NARRATION]' : '';
        text += `Turn ${event.turn || 0} - ${speaker} ${type}:\n`;
        text += `${event.content}\n\n`;
    });
    
    if (state.currentStory.conclusion) {
        text += `${'='.repeat(50)}\n`;
        text += `CONCLUSION: ${state.currentStory.conclusion.reason}\n`;
    }
    
    const blob = new Blob([text], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    
    const a = document.createElement('a');
    a.href = url;
    a.download = `story_${Date.now()}.txt`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
}

function resetApp() {
    if (confirm('Start a new story? Current story will be lost.')) {
        location.reload();
    }
}