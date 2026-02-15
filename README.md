# Multi-Agent Narrative System

> An AI-powered storytelling platform where autonomous characters interact, make decisions, and create dynamic narratives through conversation and actions.

## 📖 Overview

This project features a **full-stack application** with:
- **Backend**: Python Flask API with multi-agent narrative engine
- **Frontend**: Interactive web interface for story visualization
- **AI Integration**: Ollama-powered LLM (Llama 2) for character intelligence

Characters autonomously decide between dialogue and actions, maintain memory, build relationships, and drive story progression through 25 turns of interaction.

---

## 🏗️ Project Structure

```
HxD-hackthon/
├── backend/              # Flask API server + narrative engine
│   ├── main.py          # API endpoints
│   ├── director.py      # Story orchestration
│   ├── character.py     # Character agents with memory
│   ├── story_state.py   # Global state management
│   └── config.json      # Story configuration
├── frontend/            # Web interface (UI)
│   └── [React/Vue/HTML files]
├── venv/                # Python virtual environment
├── testlamma.py         # LLM testing script
├── nohup.out           # Background process logs
└── README.md           # This file
```

---

## ✨ Features

### Core Capabilities
- **🎭 Dynamic Characters**: Each character has unique personas, goals, memory, and decision-making
- **💬 Intelligent Dialogue**: Characters converse naturally based on context and relationships
- **⚡ Action System**: 10 predefined actions (SEARCH, TRADE, MOVE, GRAB, BETRAY, etc.)
- **🧠 Memory & Relationships**: Characters remember conversations and evolve relationships
- **🎮 Turn-Based Narrative**: Director orchestrates 25-turn stories with action requirements
- **📊 Real-time Monitoring**: Frontend displays story progression live

### Technical Features
- RESTful API with JSON responses
- Configurable story seeds and characters
- LLM prompt logging for debugging
- Complete narrative output files

---

## 🚀 Quick Start

### Prerequisites

**Required:**
- Python 3.8+
- Node.js 14+ (if frontend uses React/Vue)
- Ollama with Llama 2 model
- 8-12GB RAM

**Install Ollama:**
```bash
# Download from https://ollama.com
# Then pull the model:
ollama pull llama2:7b-chat
```

---

### Backend Setup

1. **Create and activate virtual environment:**
```bash
python -m venv venv

# On Linux/Mac:
source venv/bin/activate

# On Windows:
venv\Scripts\activate
```

2. **Install Python dependencies:**
```bash
cd backend
pip install -r requirements.txt
```

3. **Start Ollama service:**
```bash
# In a separate terminal:
ollama serve
```

4. **Configure your story (optional):**

Edit `backend/config.json` to customize:
```json
{
  "story_seed": {
    "title": "Your Story Title",
    "description": "Opening scene description",
    "setting": "Location and context"
  },
  "characters": [
    {
      "name": "Character Name",
      "persona": "Personality description",
      "goals": ["Goal 1", "Goal 2"],
      "inventory": ["item1", "item2"],
      "traits": ["trait1", "trait2"]
    }
  ],
  "simulation_settings": {
    "max_turns": 25,
    "temperature": 0.7,
    "min_actions_required": 5
  }
}
```

5. **Run the backend server:**
```bash
python main.py
```

Server starts at `http://localhost:5000`

---

### Frontend Setup

1. **Navigate to frontend directory:**
```bash
cd frontend
```

2. **Install dependencies:**
```bash
# If using npm:
npm install

# If using yarn:
yarn install
```

3. **Start the frontend:**
```bash
# If using npm:
npm start

# If using yarn:
yarn start
```

Frontend typically runs at `http://localhost:3000`

---

## 🎮 Usage

### Option 1: Via Frontend UI
1. Open `http://localhost:3000` in your browser
2. Configure story settings or use defaults
3. Click "Start Simulation"
4. Watch the narrative unfold in real-time

### Option 2: Via API Directly

**Start a simulation:**
```bash
curl -X POST http://localhost:5000/start \
  -H "Content-Type: application/json"
```

**With custom config:**
```bash
curl -X POST http://localhost:5000/start \
  -H "Content-Type: application/json" \
  -d '{
    "config_override": {
      "story_seed": {
        "title": "The Heist",
        "description": "Three thieves plan a daring robbery...",
        "setting": "Downtown museum, midnight"
      },
      "characters": [
        {
          "name": "Alex",
          "persona": "Expert safecracker with trust issues",
          "goals": ["Crack the vault", "Avoid betrayal"],
          "inventory": ["lockpicks", "blueprint"],
          "traits": ["paranoid", "skilled", "cautious"]
        }
      ]
    }
  }'
```

---

## 📡 API Reference

### Base URL
```
http://localhost:5000
```

### Endpoints

#### `GET /health`
Health check
```json
{
  "status": "healthy",
  "service": "Multi-Agent Narrative API",
  "timestamp": "2025-02-14T10:30:00"
}
```

#### `GET /config`
Get current configuration
```json
{
  "success": true,
  "config": {
    "story_seed": {...},
    "characters": [...],
    "simulation_settings": {...}
  }
}
```

#### `POST /start`
Run narrative simulation

**Response:**
```json
{
  "success": true,
  "story_output": {
    "metadata": {
      "title": "Story Title",
      "total_turns": 25,
      "total_actions": 7
    },
    "events": [
      {
        "turn": 1,
        "character": "Alex",
        "type": "TALK",
        "content": "We need to move fast..."
      }
    ],
    "conclusion": {
      "reason": "min_actions_reached",
      "final_state": {...}
    }
  },
  "execution_time": 245.67
}
```

#### `POST /validate-config`
Validate configuration without running

---

## 🎭 Character System

### Character Memory
Each character maintains:
- **Dialogue History**: Last 10 conversations
- **Knowledge Base**: Facts learned during story
- **Relationship Map**: Perceptions of other characters
- **Emotional State**: Current mood and reactions
- **Action Log**: Past decisions and outcomes

### Decision Making
Characters use reasoning to choose between:
- **TALK**: Engage in dialogue (most common)
- **ACT**: Perform physical action (less frequent)

Decision factors:
- Current goals
- Relationships with others
- Items in inventory
- Story context and urgency

---

## ⚡ Available Actions

1. **SEARCH** - Search location for items
2. **TRADE** - Exchange items with another character
3. **MOVE** - Change location
4. **USE_ITEM** - Utilize inventory item
5. **GRAB** - Take object forcefully
6. **UNLOCK** - Open/access something
7. **BETRAY** - Hostile action against character
8. **FLEE** - Escape the scene
9. **EXAMINE** - Inspect something closely
10. **WAIT** - Observe without acting

---

## 📁 Output Files

After each simulation, two files are generated in the backend directory:

### `story_output.json`
Complete narrative record:
- Metadata (title, turns, statistics)
- All events (dialogue + actions)
- Final character states
- Story conclusion

### `prompts_log.json`
Debug/audit log:
- Every prompt sent to LLM
- All responses received
- Timestamps and character names

---

## 🛠️ Configuration Examples

### Sci-Fi Adventure
```json
{
  "story_seed": {
    "title": "Derelict Station",
    "description": "A crew investigates an abandoned space station with power failures and strange readings",
    "setting": "Space Station Omega-7, outer rim, 2287"
  },
  "characters": [
    {
      "name": "Commander Chen",
      "persona": "Veteran officer, cautious but curious",
      "goals": ["Investigate power failure", "Ensure crew safety"],
      "inventory": ["scanner", "emergency beacon"],
      "traits": ["analytical", "protective", "experienced"]
    },
    {
      "name": "Dr. Rivera",
      "persona": "Xenobiologist with a reckless streak",
      "goals": ["Find evidence of alien life", "Collect samples"],
      "inventory": ["sample kit", "bio-scanner"],
      "traits": ["curious", "impulsive", "brilliant"]
    },
    {
      "name": "Engineer Kowalski",
      "persona": "Pragmatic tech specialist who trusts machines over people",
      "goals": ["Restore station power", "Document technology"],
      "inventory": ["multi-tool", "repair kit"],
      "traits": ["cynical", "skilled", "solitary"]
    }
  ]
}
```

### Mystery Thriller
```json
{
  "story_seed": {
    "title": "The Last Witness",
    "description": "Three people trapped in a safe house realize one of them is the killer",
    "setting": "Remote cabin, snowed in, winter night"
  },
  "characters": [
    {
      "name": "Detective Morgan",
      "persona": "Sharp investigator hiding a secret",
      "goals": ["Identify the killer", "Survive the night"],
      "inventory": ["case files", "radio"],
      "traits": ["observant", "secretive", "determined"]
    },
    {
      "name": "Sarah Chen",
      "persona": "Witness protection candidate with amnesia",
      "goals": ["Remember what she saw", "Trust someone"],
      "inventory": ["locket", "phone"],
      "traits": ["confused", "vulnerable", "intuitive"]
    },
    {
      "name": "Marcus Vale",
      "persona": "Former soldier now private security, loyal but violent",
      "goals": ["Protect the witness", "Follow protocol"],
      "inventory": ["weapon", "first aid kit"],
      "traits": ["protective", "aggressive", "disciplined"]
    }
  ]
}
```

---

## 🐛 Troubleshooting

### Backend Issues

**"Cannot connect to Ollama"**
```bash
# Ensure Ollama is running:
ollama serve

# Check if model is available:
ollama list
```

**"Model not found"**
```bash
ollama pull llama2:7b-chat
```

**Slow response times**
- Normal on CPU: 30-60 seconds per turn
- Consider using a smaller model:
```bash
ollama pull phi3:mini
# Update config.json: "model_name": "phi3:mini"
```

**Characters not taking actions**
- Increase `temperature` in config (0.8-0.9 for more risk-taking)
- Make character goals more action-oriented
- Reduce `min_actions_required` temporarily

### Frontend Issues

**CORS errors**
- Ensure backend is running first
- Check frontend is configured to connect to correct backend URL

**"Cannot connect to backend"**
- Verify backend is running on port 5000
- Check firewall settings

---

## 📊 Performance Benchmarks

**Typical on CPU (8-12GB RAM):**
- Turn processing: 30-60 seconds
- Full simulation (25 turns): 10-20 minutes
- Memory usage: 3-5GB
- LLM inference: ~2-3 seconds per response

**Optimization tips:**
- Use `phi3:mini` for faster responses
- Reduce max_turns for quicker tests
- Lower temperature for more predictable output

---

## 🧪 Testing

### Test the LLM connection:
```bash
python testlamma.py
```

### Test a minimal simulation:
```bash
# Edit config.json to set max_turns: 5
python main.py
# In another terminal:
curl -X POST http://localhost:5000/start
```

---

## 🎓 Architecture Details

### Backend Components

**Director** (`director.py`)
- Orchestrates turn-taking between characters
- Enforces story rules (turn limits, action requirements)
- Manages simulation flow

**Character Agent** (`character.py`)
- Maintains character memory and state
- Makes decisions (TALK vs ACT)
- Generates dialogue and actions via LLM

**Story State** (`story_state.py`)
- Tracks global narrative state
- Records all events chronologically
- Manages character locations and inventory

**Main API** (`main.py`)
- Flask endpoints
- Configuration management
- Output file generation

### Frontend Components
- Story visualization interface
- Real-time event display
- Configuration editor
- Simulation controls

---

## 🤝 Contributing

To extend the system:

**Add new actions:**
1. Edit `config.json` → `predefined_actions`
2. Update `Character` class to handle new action logic

**Add new character traits:**
1. Extend `Character.memory` structure
2. Update LLM prompts to consider new traits

**Add story completion conditions:**
1. Modify `StoryState.check_story_completion()`

---

## 📄 License

Built for Hackfest x Datathon 2026 - Generative AI Module

---

## 🎯 Hackathon Compliance Checklist

✅ Multi-agent system with autonomous characters  
✅ Story seed defines narrative world  
✅ Character memory and state tracking  
✅ Action system with state updates  
✅ Reasoning layer (TALK vs ACT decisions)  
✅ 25-turn limit with minimum 5 actions  
✅ JSON outputs (story_output.json + prompts_log.json)  
✅ Director orchestrates turn-taking  
✅ Character consistency via personas and goals  
✅ Complete API documentation  
✅ Full-stack implementation with UI

---

## 📞 Support

For issues or questions:
1. Check the troubleshooting section above
2. Review `prompts_log.json` for LLM interaction details
3. Ensure all prerequisites are installed correctly
4. Verify Ollama service is running

---

**Happy Storytelling! 🎭✨**
