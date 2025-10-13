// BattleBots AI Theater - Web Interface
// Handles Claude's bouncing star and Laura's sprite animations

// Configuration
const CONFIG = {
    wsUrl: `${window.location.protocol === 'https:' ? 'wss:' : 'ws:'}//${window.location.host}/ws`,  // WebSocket proxied through scene_server
    apiUrl: `${window.location.protocol}//${window.location.host}`,  // HTTP to scene_server
    fps: 24,
    claude: {
        color: '#c04015',
        baseSize: 160,
        velocity: { x: 0.5, y: 0.5 },  // Reduced by 75%
        rotation: 0,
        rotationSpeed: 0.5  // CORRECT. Restore the default slow rotation.
    },
    laura: {
        basePath: '/agents/laura_agent_data/sprites'
    }
};

// Global state
const state = {
    sessionId: null,  // Session ID from server (for multi-user support)
    ws: null,
    claudeCanvas: null,
    lauraCanvas: null,
    claudeCtx: null,
    lauraCtx: null,
    animationFrame: null,
    audioUnlocked: false,
    currentAudio: null,  // Track current playing audio
    audioContext: null,  // Web Audio API context
    audioAnalyser: null, // Audio analyser for visualization
    claude: {
        x: 0,
        y: 0,
        vx: CONFIG.claude.velocity.x,
        vy: CONFIG.claude.velocity.y,
        size: CONFIG.claude.baseSize,
        color: CONFIG.claude.color,
        opacity: 1.0,
        rotation: 0,
        rotationSpeed: CONFIG.claude.rotationSpeed,
        effects: {},
        audioPulse: 0,  // Audio-reactive pulse amount
        activeIntervals: {  // Track active effect intervals for cleanup
            spinOut: null
        },
        activeTimeouts: {  // Track active effect timeouts for cancellation
            drill: null,
            shrink: null,
            color: null,
            opacity: null,
            corner_trap: null
        },
        eyes: {
            enabled: false,  // Googly eyes off by default (Laura can enable as tool)
            left: {
                angle: Math.PI / 2,  // Pupil angle (radians, 0=right, PI/2=down)
                velocity: 0          // Angular velocity
            },
            right: {
                angle: Math.PI / 2,
                velocity: 0
            }
        }
    },
    laura: {
        currentImage: null,
        talkingImage: null,
        idleImage: null
    },
    sceneActive: false
};

// Claude SVG Path
const CLAUDE_SVG_PATH = "m290.56,0c81.75.46,84.09,61.27,107.89,117.66,30.05,71.18,72.18,137.58,106.18,205.47,10.09,20.14,21.33,71.09,36.82,83.55l3.43-.85c16.5-16.85,5.12-57.54,9.42-85.26,5.71-35.52,11.42-71.05,17.13-106.57,9.42-69.87-12.17-188.73,60.8-195.24,101.64,2.86-26.39,304.8-14.56,353.82-1.05,1.06,9.19,18.29,19.69,26.43,49.18-12.79,67.76-83.55,83.06-127.03,29.77-39.15,57.83-78.33,92.48-112.54,62.64-78.69,144.9-29.88,106.18,63.95-47.66,53.76-86.78,114.27-131.01,170.51-55.81,95.17-118.49,112.58,23.97,73.32,61.22-17.12,133.51-15.67,191.81-39.21,49.14-6.7,106.58,25.9,47.95,70.76-13.98,1.7-26.82,3.05-41.96,5.11-12.63,4.9-24.32,12.41-37.68,15.35s-41.49,5.37-76.21,9.38c-42.94,9.77-61.54,18.31-85.63,23.02-19.81,3.87-77.62,6.73-86.48,18.76,14.78,13.57,33.84,11.88,59.08,15.35,47.09,7.39,118.33,5.75,166.12,11.94,36.42,4.71,64.74-2.09,88.2,12.79,15.52,9.84,49.33,21.35,39.39,54.57-6.27,20.94-44.55,35.1-75.35,28.99-15.29-3.03-35.06-13.64-47.95-17.05-54.26-6.88-110.68-15.42-160.12-34.96-10.86-4.41-79.06-18.69-82.2-10.23-6.07,16.32,39.32,42.52,47.95,51.16,50.93,50.9,108.88,95.26,158.41,147.5,12.88,13.59,66.91,51.22,34.25,77.59-32.02.18-49.84-26.75-69.36-40.92-57.19-41.54-133.79-110.08-183.24-159.43-4,1.42-2.85,1.99-6.85,3.41-4.93,20.95,118.75,174.1,131.87,206.33,11.59,28.47,19.41,73.37-15.41,81.85-34.43,8.38-48.28-26.65-59.94-43.48-35.66-51.46-74.37-103.99-109.6-156.88-33.98-75.56-60.52-101.17-61.65,5.97-7.26,52.15-12.32,120.12-19.69,168.81-2,26.71-4,53.43-5.99,80.14-3.51,9.02-34.81,30.08-49.66,25.58-41.57-13.35-29.92-90.13-13.70-125.33,2.28-19.89,4.56-39.79,6.85-59.68,4.28-13.07,8.56-26.15,12.84-39.22,5.15-24.24,6-53.05,11.99-75.03,5.64-20.69,21.58-83.25.86-86.96-16.15,11.47-21.49,34.91-33.39,51.16-21.82,29.77-49.13,58.89-71.07,88.67-24.87,28.79-143.72,224.51-178.96,143.24-7.12-25.21,47.55-80.62,59.94-96.35,41.18-52.3,78.94-103.95,119.02-157.73,11.12-14.92,49.77-42.17,53.09-59.68l-3.43-5.12c-24.19-5.3-44.57,25.75-63.36,34.10-42.47,18.89-76.18,54.51-114.74,76.73-28.5,16.42-56.11,28.97-81.35,48.6-96.97,61.75-149.24-14.44-38.53-65.64,21.79-16.35,44.68-34.88,68.5-49.45,19.9-12.18,40.46-16.43,59.94-28.99,16.36-10.54,38.24-25.49,56.51-33.25,21.29-9.04,83.12-34.99,71.93-53.71-11.19-18.72-72.04-3.45-107.03-7.67-77.26-9.32-154.96-1.62-223.49-12.79-38.06-6.2-103.93,8.54-93.33-45.19,7.06-35.78,82.33-9.52,113.88-11.94,21.74-1.67,38.34,4.10,56.51,6.82,58.26,5.54,107.77,5.82,164.40,7.67,24.52,3.31,61.72,17.51,82.2,8.53,9.7-26.43-65.76-61.85-85.63-73.32-63.41-36.63-123.31-87.18-183.24-127.89-15.26-10.37-45.77-21.74-55.66-35.81-12.05-17.14-16.10-54.06-5.14-71.62,28.63-41.92,89.46.98,113.88,23.87,35.05,24.15,71.65,46.75,101.04,78.44,16.08,11.54,33.83,18.26,48.81,30.69,11.05,9.17,48.45,49.86,60.8,44.33,7.74-25.08-21.9-52.81-29.97-72.47-28.94-70.56-69.10-126.28-104.47-191.83-31.94-44.8-54.79-97.69,11.99-135.56Z";

// Initialize on load
window.addEventListener('load', init);

function init() {
    console.log('Initializing BattleBots AI Theater...');

    // Setup canvases
    state.claudeCanvas = document.getElementById('claude-canvas');
    state.lauraCanvas = document.getElementById('laura-canvas');
    state.claudeCtx = state.claudeCanvas.getContext('2d');
    state.lauraCtx = state.lauraCanvas.getContext('2d');

    // Set canvas sizes
    resizeCanvases();
    window.addEventListener('resize', resizeCanvases);

    // Initialize Claude's position
    state.claude.x = state.claudeCanvas.width / 2;
    state.claude.y = state.claudeCanvas.height / 2;

    // Load a random idle image for Laura on startup
    loadInitialLauraImage();

    // Connect WebSocket
    connectWebSocket();

    // Start animation loop
    animate();

    console.log('Initialization complete');
}

function resizeCanvases() {
    const claudeContainer = state.claudeCanvas.parentElement;
    const lauraContainer = state.lauraCanvas.parentElement;

    state.claudeCanvas.width = claudeContainer.clientWidth;
    state.claudeCanvas.height = claudeContainer.clientHeight;

    state.lauraCanvas.width = lauraContainer.clientWidth;
    state.lauraCanvas.height = lauraContainer.clientHeight;
}

function loadLauraImage(imagePath) {
    /**
     * Load a specific Laura image from the sprites directory
     * imagePath is like "talking/happy01.png" or "idle/smug02.png"
     */
    return new Promise((resolve, reject) => {
        const img = new Image();
        img.onload = () => resolve(img);
        img.onerror = reject;
        img.src = `${CONFIG.laura.basePath}/${imagePath}`;
    });
}

async function loadInitialLauraImage() {
    /**
     * Load a random idle image for Laura on page load
     */
    // List of actual idle images in the sprites directory
    const idleImages = [
        'idle/nuetral01.png',
        'idle/smug01.png',
        'idle/smug02.png',
        'idle/smug04.png',
        'idle/pout01.png',
        'idle/scheming01.png',
        'idle/suspicious01.png'
    ];

    // Pick a random one
    const randomIdle = idleImages[Math.floor(Math.random() * idleImages.length)];

    try {
        const img = await loadLauraImage(randomIdle);
        state.laura.currentImage = img;
        state.laura.idleImage = img;
        console.log('Loaded initial Laura image:', randomIdle);
    } catch (e) {
        console.error('Failed to load initial Laura image:', e);
    }
}

function connectWebSocket() {
    console.log('Connecting to WebSocket:', CONFIG.wsUrl);

    try {
        state.ws = new WebSocket(CONFIG.wsUrl);

        state.ws.onopen = () => {
            console.log('WebSocket connected');
            document.getElementById('ws-status').className = 'status-indicator connected';
            document.getElementById('ws-text').textContent = 'Connected';

            // Register as web client after a small delay to ensure connection is fully open
            // Include session_id if we have one
            setTimeout(() => {
                if (state.ws && state.ws.readyState === WebSocket.OPEN) {
                    const registration = {
                        type: 'device_registration',
                        speaker: 'web_client'
                    };

                    // Include session_id if we have one from a previous startScene call
                    if (state.sessionId) {
                        registration.session_id = state.sessionId;
                        console.log('Registering with existing session:', state.sessionId.substring(0, 8) + '...');
                    } else {
                        console.log('Registering without session (will create new session on start)');
                    }

                    state.ws.send(JSON.stringify(registration));
                }
            }, 100);
        };

        state.ws.onmessage = (event) => {
            try {
                const message = JSON.parse(event.data);
                handleWebSocketMessage(message);
            } catch (e) {
                console.error('Failed to parse WebSocket message:', e);
            }
        };

        state.ws.onerror = (error) => {
            console.error('WebSocket error:', error);
            document.getElementById('ws-status').className = 'status-indicator disconnected';
            document.getElementById('ws-text').textContent = 'Error';
        };

        state.ws.onclose = () => {
            console.log('WebSocket closed, reconnecting in 3s...');
            document.getElementById('ws-status').className = 'status-indicator disconnected';
            document.getElementById('ws-text').textContent = 'Disconnected';
            setTimeout(connectWebSocket, 3000);
        };
    } catch (e) {
        console.error('Failed to create WebSocket:', e);
        setTimeout(connectWebSocket, 3000);
    }
}

function handleWebSocketMessage(message) {
    console.log('WS Message:', message);

    try {
        switch (message.type) {
            case 'registration_confirmed':
                console.log('Registration confirmed:', message.session_id?.substring(0, 8) + '...');
                break;
            case 'dialogue':
                handleDialogue(message);
                break;
            case 'star_manipulation':
                handleStarManipulation(message);
                break;
            case 'conversation_reset':
                resetScene();
                break;
            case 'scene_complete':
                handleSceneComplete();
                break;
            case 'error':
                console.error('WebSocket error from server:', message.message);
                showStatus(`Error: ${message.message}`, 'error');
                break;
            default:
                console.log('Unknown message type:', message.type);
        }
    } catch (e) {
        console.error('Error handling WebSocket message:', e);
        console.error('Message was:', message);
    }
}

async function handleDialogue(message) {
    try {
        const speaker = message.speaker;
        const text = message.text;

        console.log(`${speaker}: ${text}`);

        // Make both dialogue boxes visible
        document.getElementById('claude-dialogue').classList.add('active');
        document.getElementById('laura-dialogue').classList.add('active');

        // Update current speaker's box with text
        const dialogueBox = document.getElementById(`${speaker}-dialogue`);
        dialogueBox.textContent = text;

    // Load and display Laura's images if this is her turn (non-blocking)
    if (speaker === 'laura') {
        if (message.speaking_image) {
            loadLauraImage(message.speaking_image).then(img => {
                state.laura.talkingImage = img;
                state.laura.currentImage = img;
                console.log('Loaded talking image:', message.speaking_image);
            }).catch(e => {
                console.error('Failed to load talking image:', e);
            });
        }

        if (message.idle_image) {
            loadLauraImage(message.idle_image).then(img => {
                state.laura.idleImage = img;
                console.log('Loaded idle image:', message.idle_image);
            }).catch(e => {
                console.error('Failed to load idle image:', e);
            });
        }
    }

    // Request audio from ElevenLabs TTS service
    await playElevenLabsAudio(text, speaker, message.turn);

    // Switch Laura to idle image after talking
    if (speaker === 'laura' && state.laura.idleImage) {
        state.laura.currentImage = state.laura.idleImage;
    }
    } catch (e) {
        console.error('Error handling dialogue:', e);
    }
}

async function playElevenLabsAudio(text, speaker, turn) {
    try {
        // Request audio from server
        const response = await fetch(`${CONFIG.apiUrl}/api/tts?text=${encodeURIComponent(text)}&speaker=${speaker}`);

        if (!response.ok) {
            console.error('TTS request failed:', response.statusText);
            // Send playback_complete anyway to prevent blocking
            if (state.ws && state.ws.readyState === WebSocket.OPEN) {
                setTimeout(() => {
                    state.ws.send(JSON.stringify({
                        type: 'playback_complete',
                        turn: turn
                    }));
                    console.log(`Sent playback_complete for turn ${turn} (TTS failed)`);
                }, 1000);
            }
            return;
        }

        const data = await response.json();
        const audioUrl = data.audio_url;

        console.log(`Playing audio for turn ${turn}: ${audioUrl}`);

        // Create and play audio
        const audio = new Audio(audioUrl);
        state.currentAudio = audio;

        // Set up audio analysis for Claude's audio only
        if (speaker === 'claude') {
            setupAudioAnalysis(audio);
        }

        return new Promise((resolve) => {
            audio.onended = () => {
                console.log(`Audio playback complete for turn ${turn}`);
                state.currentAudio = null;
                state.claude.audioPulse = 0; // Reset pulse

                // Add natural pause between speakers (200ms)
                setTimeout(() => {
                    // Send playback_complete to hub via WebSocket
                    if (state.ws && state.ws.readyState === WebSocket.OPEN) {
                        state.ws.send(JSON.stringify({
                            type: 'playback_complete',
                            turn: turn
                        }));
                        console.log(`Sent playback_complete for turn ${turn} (after 200ms pause)`);
                    }

                    resolve();
                }, 200);
            };

            audio.onerror = (e) => {
                console.error('Audio playback error:', e);
                state.currentAudio = null;
                state.claude.audioPulse = 0;

                // Send playback_complete on error
                if (state.ws && state.ws.readyState === WebSocket.OPEN) {
                    state.ws.send(JSON.stringify({
                        type: 'playback_complete',
                        turn: turn
                    }));
                    console.log(`Sent playback_complete for turn ${turn} (audio error)`);
                }
                resolve();
            };

            audio.play().catch(e => {
                console.error('Failed to play audio:', e);
                state.currentAudio = null;
                state.claude.audioPulse = 0;

                // Send playback_complete on play failure
                if (state.ws && state.ws.readyState === WebSocket.OPEN) {
                    state.ws.send(JSON.stringify({
                        type: 'playback_complete',
                        turn: turn
                    }));
                    console.log(`Sent playback_complete for turn ${turn} (play failed)`);
                }
                resolve();
            });
        });
    } catch (e) {
        console.error('TTS generation error:', e);
    }
}

function setupAudioAnalysis(audio) {
    try {
        // Create audio context if needed
        if (!state.audioContext) {
            state.audioContext = new (window.AudioContext || window.webkitAudioContext)();
            console.log('Created Web Audio context for analysis');
        }

        // Create and connect analyser node (only once)
        if (!state.audioAnalyser) {
            state.audioAnalyser = state.audioContext.createAnalyser();
            state.audioAnalyser.fftSize = 256;  // Smaller FFT for faster analysis
            state.audioAnalyser.smoothingTimeConstant = 0.3;  // Less smoothing for responsive pulsing
            // Connect analyser to destination (only once)
            state.audioAnalyser.connect(state.audioContext.destination);
            console.log('Created audio analyser node');
        }

        // Create media element source and connect to analyser
        // Note: Each audio element can only have ONE source created from it
        const source = state.audioContext.createMediaElementSource(audio);
        source.connect(state.audioAnalyser);

        console.log('Connected audio to analyser for real-time pulsing');
    } catch (e) {
        console.warn('Audio analysis setup failed (this is expected if audio already connected):', e);
    }
}

function updateAudioPulse() {
    if (!state.audioAnalyser || !state.currentAudio || state.currentAudio.paused) {
        state.claude.audioPulse = 0;
        return;
    }

    // Use time domain data for RMS calculation (matches gameboy implementation)
    const bufferLength = state.audioAnalyser.fftSize;
    const dataArray = new Uint8Array(bufferLength);
    state.audioAnalyser.getByteTimeDomainData(dataArray);

    // Calculate RMS (Root Mean Square) amplitude like the gameboy version
    let sumSquares = 0;
    for (let i = 0; i < bufferLength; i++) {
        const normalized = (dataArray[i] - 128) / 128; // Convert from 0-255 to -1 to 1
        sumSquares += normalized * normalized;
    }
    const rms = Math.sqrt(sumSquares / bufferLength);

    // Apply scaling similar to gameboy: RMS_DIVISOR normalization + SCALE_MULTIPLIER
    // Max 80% size increase for dramatic pulsing (1.0x → 1.8x)
    const targetPulse = Math.min(rms * 1.5, 1.0) * 0.8; // Max 80% size increase

    // Apply smoothing for natural movement
    state.claude.audioPulse = state.claude.audioPulse * 0.7 + targetPulse * 0.3;
}

function handleSceneComplete() {
    console.log('Scene completed');
    showStatus('Scene completed!', 'success');

    // Re-enable start button, keep stop button enabled
    document.getElementById('start-btn').disabled = false;
    state.sceneActive = false;
}

function handleStarManipulation(message) {
    const action = message.action;
    const params = message.parameters || {};

    console.log('Star manipulation:', action, params);
    console.log('Action type:', typeof action, 'Action value:', JSON.stringify(action));

    // Update Laura tool debug display
    const debugEl = document.getElementById('laura-tool-debug');
    if (debugEl) {
        debugEl.textContent = `LAURA used \`${action}\` tool`;
    }

    switch (action) {
        case 'shrink':
            state.claude.size = CONFIG.claude.baseSize * 0.2;
            setTimeout(() => {
                state.claude.size = CONFIG.claude.baseSize;
            }, 15000);
            break;

        case 'spin_out':
            // Cancel drill if active (conflicting effect)
            if (state.claude.activeTimeouts.drill) {
                clearTimeout(state.claude.activeTimeouts.drill);
                state.claude.activeTimeouts.drill = null;
                // Restore rotation to normal before spin_out takes over
                state.claude.rotationSpeed = CONFIG.claude.rotationSpeed;
            }

            // Clear any existing spin_out effect and reset to clean state
            if (state.claude.activeIntervals.spinOut) {
                clearInterval(state.claude.activeIntervals.spinOut.ramp);
                clearInterval(state.claude.activeIntervals.spinOut.slow);
                state.claude.activeIntervals.spinOut = null;
            }

            // Always start from 1, regardless of previous state
            state.claude.rotationSpeed = 1;
            let rampTime = 0;
            const rampInterval = setInterval(() => {
                rampTime += 100;
                state.claude.rotationSpeed += 0.5;
                if (rampTime >= 2000) {
                    clearInterval(rampInterval);
                    setTimeout(() => {
                        const slowInterval = setInterval(() => {
                            state.claude.rotationSpeed *= 0.95;
                            if (state.claude.rotationSpeed < 0.1) {
                                clearInterval(slowInterval);
                                state.claude.rotationSpeed = CONFIG.claude.rotationSpeed;
                                state.claude.activeIntervals.spinOut = null;
                            }
                        }, 100);
                        state.claude.activeIntervals.spinOut = { ramp: null, slow: slowInterval };
                    }, 0);
                }
            }, 100);
            state.claude.activeIntervals.spinOut = { ramp: rampInterval, slow: null };
            break;

        case 'drill':
            // Cancel spin_out if active (conflicting effect)
            if (state.claude.activeIntervals.spinOut) {
                clearInterval(state.claude.activeIntervals.spinOut.ramp);
                clearInterval(state.claude.activeIntervals.spinOut.slow);
                state.claude.activeIntervals.spinOut = null;
            }

            const oldVx = state.claude.vx;
            const oldVy = state.claude.vy;
            state.claude.vx = 0;
            state.claude.vy = 0;
            state.claude.rotationSpeed = 10;

            // Eyes will naturally respond to the fast rotation via centrifugal force
            // No manual velocity setting needed - physics handles it!

            // Cancel any existing drill timeout
            if (state.claude.activeTimeouts.drill) {
                clearTimeout(state.claude.activeTimeouts.drill);
            }

            state.claude.activeTimeouts.drill = setTimeout(() => {
                state.claude.vx = oldVx;
                state.claude.vy = oldVy;
                state.claude.rotationSpeed = CONFIG.claude.rotationSpeed;
                state.claude.activeTimeouts.drill = null;
                // Pupils keep their momentum and slowly settle due to friction + gravity
            }, 3000);
            break;

        case 'color':
            state.claude.color = params.color || CONFIG.claude.color;
            setTimeout(() => {
                state.claude.color = CONFIG.claude.color;
            }, 15000);
            break;

        case 'opacity':
            state.claude.opacity = params.opacity !== undefined ? params.opacity : 1.0;
            console.log('Opacity set to:', state.claude.opacity);
            setTimeout(() => {
                state.claude.opacity = 1.0;
                console.log('Opacity reset to 1.0');
            }, 15000);
            break;

        case 'googly_eyes':
            const enabled = params.enabled !== undefined ? params.enabled : true;
            state.claude.eyes.enabled = enabled;
            console.log('Googly eyes:', enabled ? 'enabled' : 'disabled');
            break;

        case 'corner_trap':
            // Cancel any existing corner_trap timeout
            if (state.claude.activeTimeouts.corner_trap) {
                clearTimeout(state.claude.activeTimeouts.corner_trap);
            }

            // Find nearest corner
            const canvas = state.claudeCanvas;
            const corners = [
                { x: 50, y: 50 },                           // Top-left
                { x: canvas.width - 50, y: 50 },            // Top-right
                { x: 50, y: canvas.height - 50 },           // Bottom-left
                { x: canvas.width - 50, y: canvas.height - 50 }  // Bottom-right
            ];

            let nearestCorner = corners[0];
            let minDist = Infinity;
            for (const corner of corners) {
                const dist = Math.sqrt(
                    Math.pow(state.claude.x - corner.x, 2) +
                    Math.pow(state.claude.y - corner.y, 2)
                );
                if (dist < minDist) {
                    minDist = dist;
                    nearestCorner = corner;
                }
            }

            // Lock to corner with bouncing effect (save old velocity)
            const oldCornerVx = state.claude.vx;
            const oldCornerVy = state.claude.vy;
            state.claude.vx = 0;
            state.claude.vy = 0;

            // Create bouncing effect with interval
            state.claude.effects.corner_trap = {
                active: true,
                corner: nearestCorner,
                savedVx: oldCornerVx,
                savedVy: oldCornerVy,
                startTime: Date.now()
            };

            // Store timeout reference for cancellation
            state.claude.activeTimeouts.corner_trap = setTimeout(() => {
                if (state.claude.effects.corner_trap) {
                    state.claude.vx = state.claude.effects.corner_trap.savedVx;
                    state.claude.vy = state.claude.effects.corner_trap.savedVy;
                    state.claude.effects.corner_trap = null;
                }
                state.claude.activeTimeouts.corner_trap = null;
            }, 10000);
            break;
    }
}

function animate() {
    updateAudioPulse();  // Update audio-reactive pulse
    updateClaude();
    drawClaude();
    drawLaura();

    requestAnimationFrame(animate);
}

function updateClaude() {
    const canvas = state.claudeCanvas;

    // Handle corner trap effect - override position with small bounce
    if (state.claude.effects.corner_trap && state.claude.effects.corner_trap.active) {
        const corner = state.claude.effects.corner_trap.corner;
        // Small random bounce around the corner (±20 pixels)
        state.claude.x = corner.x + (Math.random() - 0.5) * 40;
        state.claude.y = corner.y + (Math.random() - 0.5) * 40;
    } else {
        // Normal bouncing behavior
        // Update position and bounce off walls
        state.claude.x += state.claude.vx;
        state.claude.y += state.claude.vy;

        // Calculate radius accounting for audio pulse
        const pulsedSize = state.claude.size * (1 + state.claude.audioPulse);
        const radius = pulsedSize / 2;
        const padding = 4;

        if (state.claude.x - radius < padding || state.claude.x + radius > canvas.width - padding) {
            state.claude.vx *= -1;
            state.claude.x = Math.max(radius + padding, Math.min(canvas.width - padding - radius, state.claude.x));
        }
        if (state.claude.y - radius < padding || state.claude.y + radius > canvas.height) {
            state.claude.vy *= -1;
            state.claude.y = Math.max(radius + padding, Math.min(canvas.height - radius, state.claude.y));
        }
    }

    // Update star rotation
    state.claude.rotation += state.claude.rotationSpeed;

    // Skip eye physics if googly eyes are disabled
    if (!state.claude.eyes.enabled) {
        return;
    }

    // --- FINAL LOCAL-SPACE EYE PHYSICS WITH THRESHOLD ---

    const gravity = 0.008;
    const friction = 0.96;
    const spinThreshold = 2.0;
    const starRotRad = state.claude.rotation * Math.PI / 180;

    // Determine where "down" is from the eye's local point of view
    const localGravityTarget = (Math.PI / 2) - starRotRad;

    // Only apply centrifugal force if the star is spinning fast
    let centrifugalForce = 0;
    if (Math.abs(state.claude.rotationSpeed) > spinThreshold) {
        centrifugalForce = Math.abs(state.claude.rotationSpeed) * 0.05;
    }
    const leftLocalOutwardTarget = Math.PI; // "Left" from inside the eye
    const rightLocalOutwardTarget = 0;      // "Right" from inside the eye

    // --- LEFT EYE ---
    const leftEye = state.claude.eyes.left;
    let leftGravityDiff = localGravityTarget - leftEye.angle;
    while (leftGravityDiff > Math.PI) leftGravityDiff -= Math.PI * 2;
    while (leftGravityDiff < -Math.PI) leftGravityDiff += Math.PI * 2;
    let leftCentrifugalDiff = leftLocalOutwardTarget - leftEye.angle;
    while (leftCentrifugalDiff > Math.PI) leftCentrifugalDiff -= Math.PI * 2;
    while (leftCentrifugalDiff < -Math.PI) leftCentrifugalDiff += Math.PI * 2;
    leftEye.velocity += (leftGravityDiff * gravity) + (leftCentrifugalDiff * centrifugalForce);
    leftEye.velocity *= friction;
    leftEye.angle += leftEye.velocity;

    // --- RIGHT EYE ---
    const rightEye = state.claude.eyes.right;
    let rightGravityDiff = localGravityTarget - rightEye.angle;
    while (rightGravityDiff > Math.PI) rightGravityDiff -= Math.PI * 2;
    while (rightGravityDiff < -Math.PI) rightGravityDiff += Math.PI * 2;
    let rightCentrifugalDiff = rightLocalOutwardTarget - rightEye.angle;
    while (rightCentrifugalDiff > Math.PI) rightCentrifugalDiff -= Math.PI * 2;
    while (rightCentrifugalDiff < -Math.PI) rightCentrifugalDiff += Math.PI * 2;
    rightEye.velocity += (rightGravityDiff * gravity) + (rightCentrifugalDiff * centrifugalForce);
    rightEye.velocity *= friction;
    rightEye.angle += rightEye.velocity;
}

function drawClaude() {
    const ctx = state.claudeCtx;
    const canvas = state.claudeCanvas;

    // Clear canvas
    ctx.fillStyle = '#000';
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    // Draw star body
    ctx.save();
    ctx.translate(state.claude.x, state.claude.y);
    ctx.rotate(state.claude.rotation * Math.PI / 180);
    const pulseSize = state.claude.size * (1 + state.claude.audioPulse);
    ctx.scale(pulseSize / 1104.33, pulseSize / 1080);
    ctx.translate(-1104.33 / 2, -1080 / 2);
    ctx.globalAlpha = state.claude.opacity;
    ctx.fillStyle = state.claude.color;
    ctx.fill(new Path2D(CLAUDE_SVG_PATH));
    ctx.restore();

    // Skip drawing eyes if googly eyes are disabled
    if (!state.claude.eyes.enabled) {
        return;
    }

    // --- DRAW GOOGLY EYES WITH CORRECT COORDINATE CONVERSION ---
    const eyeSize = state.claude.size * 0.06;
    const pupilSize = eyeSize * 0.5;
    const eyeSpacing = eyeSize * 2.5;  // Increased from 1.5 to 2.5 for more separation
    const starRotRad = state.claude.rotation * Math.PI / 180;

    // Calculate WORLD positions for the white eye sockets
    const leftEyeX = state.claude.x - (eyeSpacing / 2) * Math.cos(starRotRad);
    const leftEyeY = state.claude.y - (eyeSpacing / 2) * Math.sin(starRotRad);
    const rightEyeX = state.claude.x + (eyeSpacing / 2) * Math.cos(starRotRad);
    const rightEyeY = state.claude.y + (eyeSpacing / 2) * Math.sin(starRotRad);

    // Draw left eye white
    ctx.globalAlpha = state.claude.opacity;
    ctx.fillStyle = '#fff';
    ctx.beginPath();
    ctx.arc(leftEyeX, leftEyeY, eyeSize, 0, Math.PI * 2);
    ctx.fill();

    // Convert the pupil's LOCAL angle to a WORLD angle for drawing
    const leftPupilWorldAngle = state.claude.eyes.left.angle + starRotRad;
    const leftPupilDist = eyeSize - pupilSize - 2;
    const leftPupilX = leftEyeX + Math.cos(leftPupilWorldAngle) * leftPupilDist;
    const leftPupilY = leftEyeY + Math.sin(leftPupilWorldAngle) * leftPupilDist;
    ctx.fillStyle = '#000';
    ctx.beginPath();
    ctx.arc(leftPupilX, leftPupilY, pupilSize, 0, Math.PI * 2);
    ctx.fill();

    // Draw right eye white
    ctx.fillStyle = '#fff';
    ctx.beginPath();
    ctx.arc(rightEyeX, rightEyeY, eyeSize, 0, Math.PI * 2);
    ctx.fill();

    // Convert the pupil's LOCAL angle to a WORLD angle for drawing
    const rightPupilWorldAngle = state.claude.eyes.right.angle + starRotRad;
    const rightPupilDist = eyeSize - pupilSize - 2;
    const rightPupilX = rightEyeX + Math.cos(rightPupilWorldAngle) * rightPupilDist;
    const rightPupilY = rightEyeY + Math.sin(rightPupilWorldAngle) * rightPupilDist;
    ctx.fillStyle = '#000';
    ctx.beginPath();
    ctx.arc(rightPupilX, rightPupilY, pupilSize, 0, Math.PI * 2);
    ctx.fill();

    ctx.globalAlpha = 1.0;
}

function drawLaura() {
    const ctx = state.lauraCtx;
    const canvas = state.lauraCanvas;

    // Clear
    ctx.fillStyle = '#000';
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    // Draw current image if loaded
    if (state.laura.currentImage) {
        // Center and scale the image to fit the canvas
        const img = state.laura.currentImage;
        const scale = Math.min(canvas.width / img.width, canvas.height / img.height) * 0.8;
        const scaledWidth = img.width * scale;
        const scaledHeight = img.height * scale;
        const x = (canvas.width - scaledWidth) / 2;
        const y = (canvas.height - scaledHeight) / 2;

        ctx.drawImage(img, x, y, scaledWidth, scaledHeight);
    }
}

// API Functions
function unlockAudio() {
    // Set audio unlocked state
    state.audioUnlocked = true;

    // Update button
    const btn = document.getElementById('unlock-audio-btn');
    btn.textContent = '✅ Audio Enabled';
    btn.disabled = true;

    // Enable start button
    document.getElementById('start-btn').disabled = false;

    showStatus('Audio enabled! You can now start a scene.', 'success');
    console.log('Audio permissions granted by user click');
}

async function startScene() {
    const topic = document.getElementById('topic').value;
    const intensity = document.getElementById('intensity').value;
    const maxTurns = parseInt(document.getElementById('max_turns').value);

    if (!topic) {
        showStatus('Please enter a topic', 'error');
        return;
    }

    const payload = {
        topic: topic,
        participants: ['claude', 'laura'],
        intensity: intensity,
        max_turns: maxTurns
    };

    console.log('Starting scene:', payload);

    try {
        const response = await fetch(`${CONFIG.apiUrl}/scene/start`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload),
            credentials: 'include'  // Include cookies for session management
        });

        const data = await response.json();

        if (response.ok) {
            // Store session_id returned from server
            if (data.session_id) {
                state.sessionId = data.session_id;
                console.log('Session ID received:', state.sessionId.substring(0, 8) + '...');

                // Re-register WebSocket with session_id
                if (state.ws && state.ws.readyState === WebSocket.OPEN) {
                    state.ws.send(JSON.stringify({
                        type: 'device_registration',
                        speaker: 'web_client',
                        session_id: state.sessionId
                    }));
                }
            }

            showStatus('Scene started successfully!', 'success');
            document.getElementById('start-btn').disabled = true;
            document.getElementById('stop-btn').disabled = false;
            state.sceneActive = true;
        } else {
            showStatus(`Error: ${data.detail || data.message || 'Unknown error'}`, 'error');
        }
    } catch (e) {
        showStatus(`Failed to start scene: ${e.message}`, 'error');
    }
}

async function stopScene() {
    try {
        const response = await fetch(`${CONFIG.apiUrl}/scene/stop`, {
            method: 'POST',
            credentials: 'include'  // Include cookies for session management
        });

        const data = await response.json();
        showStatus('Scene stopped', 'success');

        document.getElementById('start-btn').disabled = false;
        state.sceneActive = false;
    } catch (e) {
        showStatus(`Failed to stop scene: ${e.message}`, 'error');
    }
}

async function continueScene() {
    const additionalTurns = parseInt(document.getElementById('max_turns').value);
    const currentTopic = document.getElementById('topic').value;  // Get current topic from UI

    showStatus('Continuing scene...', 'success');

    try {
        const response = await fetch(`${CONFIG.apiUrl}/scene/continue`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            credentials: 'include',  // Include cookies for session management
            body: JSON.stringify({
                additional_turns: additionalTurns,
                current_topic: currentTopic  // Send current topic for Director comparison
            })
        });

        const data = await response.json();

        if (response.ok) {
            const directorNote = data.director_involved ? ' (Director guidance applied)' : '';
            showStatus(`Scene continued!${directorNote}`, 'success');
            document.getElementById('start-btn').disabled = true;
            state.sceneActive = true;
        } else {
            showStatus(`Failed to continue: ${data.message || 'Unknown error'}`, 'error');
        }
    } catch (e) {
        showStatus(`Failed to continue scene: ${e.message}`, 'error');
    }
}

function manualToolTrigger() {
    const selectedAction = document.querySelector('input[name="tool-action"]:checked').value;
    const params = {};

    if (selectedAction === 'color') {
        let colorInput = document.getElementById('color-input').value.trim();

        // Ensure hex color has # prefix
        if (colorInput && !colorInput.startsWith('#')) {
            colorInput = '#' + colorInput;
        }

        // Default to original color if empty
        if (!colorInput) {
            colorInput = CONFIG.claude.color;
        }

        params.color = colorInput;
    } else if (selectedAction === 'opacity') {
        params.opacity = parseFloat(document.getElementById('opacity-input').value);
    } else if (selectedAction === 'googly_eyes') {
        params.enabled = document.getElementById('googly-eyes-input').value === 'true';
    }

    console.log('Manual tool trigger:', selectedAction, params);

    // Trigger the star manipulation directly
    handleStarManipulation({
        action: selectedAction,
        parameters: params
    });
}

function resetScene() {
    // Clear dialogues
    document.getElementById('claude-dialogue').textContent = '';
    document.getElementById('laura-dialogue').textContent = '';
    document.getElementById('claude-dialogue').classList.remove('active');
    document.getElementById('laura-dialogue').classList.remove('active');

    // Reset Claude state
    state.claude.x = state.claudeCanvas.width / 2;
    state.claude.y = state.claudeCanvas.height / 2;
    state.claude.vx = CONFIG.claude.velocity.x;
    state.claude.vy = CONFIG.claude.velocity.y;
    state.claude.size = CONFIG.claude.baseSize;
    state.claude.color = CONFIG.claude.color;
    state.claude.rotation = 0;
    state.claude.rotationSpeed = 0;

    // Reset Laura state
    state.laura.isTalking = false;
    CONFIG.laura.currentFrame = 0;

    showStatus('Display reset', 'success');
}

async function checkStatus() {
    try {
        const response = await fetch(`${CONFIG.apiUrl}/scene/status`, {
            credentials: 'include'  // Include cookies for session management
        });
        const data = await response.json();

        // Display session info if available
        const sessionInfo = data.session_id
            ? ` | Session: ${data.session_id.substring(0, 8)}... (${data.active_sessions}/${data.max_sessions})`
            : '';
        showStatus(`Status: ${data.state}${sessionInfo}`, 'success');
    } catch (e) {
        showStatus(`Failed to check status: ${e.message}`, 'error');
    }
}


function showStatus(message, type) {
    const statusEl = document.getElementById('status-message');
    statusEl.textContent = message;
}

// Initialize on page load
document.addEventListener('DOMContentLoaded', init);
