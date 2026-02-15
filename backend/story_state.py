"""
Story State Manager
Tracks global story state, character locations, events, and provides context to agents
"""

import json
from datetime import datetime
from typing import Dict, List, Any


class StoryState:
    """Manages the global state of the narrative simulation"""
    
    def __init__(self, story_seed: Dict[str, Any]):
        self.story_seed = story_seed
        self.current_turn = 0
        self.events = []  # List of all events (dialogue + actions)
        self.character_states = {}  # Track each character's current state
        self.action_count = 0
        self.total_actions = 0
        self.story_concluded = False
        self.conclusion_reason = None
        
        # Environmental state
        self.environment = {
            "location": story_seed.get("setting", "Unknown location"),
            "time_pressure": "The magical barrier is slowly closing",
            "available_objects": ["cursed artifact", "ancient pedestal", "vault door", "treasure chests"]
        }
    
    def initialize_character(self, character_data: Dict[str, Any]):
        """Initialize a character's state in the story"""
        name = character_data["name"]
        self.character_states[name] = {
            "name": name,
            "location": self.environment["location"],
            "inventory": character_data.get("inventory", []).copy(),
            "status": "active",
            "goals_achieved": [],
            "relationships": {},  # Trust/distrust levels with other characters
            "last_action": None
        }
    
    def add_event(self, event_type: str, content: str, speaker: str = None, 
                  action_details: Dict = None, turn: int = None):
        """Record an event in the story timeline"""
        event = {
            "turn": turn if turn is not None else self.current_turn,
            "type": event_type,  # "dialogue" or "action"
            "speaker": speaker,
            "content": content,
            "timestamp": datetime.now().isoformat()
        }
        
        if action_details:
            event["action_details"] = action_details
            self.total_actions += 1
        
        self.events.append(event)
    
    def update_character_state(self, character_name: str, updates: Dict[str, Any]):
        """Update a character's state (inventory, location, status, etc.)"""
        if character_name in self.character_states:
            self.character_states[character_name].update(updates)
    
    def add_to_inventory(self, character_name: str, item: str):
        """Add item to character's inventory"""
        if character_name in self.character_states:
            if item not in self.character_states[character_name]["inventory"]:
                self.character_states[character_name]["inventory"].append(item)
    
    def remove_from_inventory(self, character_name: str, item: str):
        """Remove item from character's inventory"""
        if character_name in self.character_states:
            if item in self.character_states[character_name]["inventory"]:
                self.character_states[character_name]["inventory"].remove(item)
    
    def get_character_state(self, character_name: str) -> Dict[str, Any]:
        """Get current state of a specific character"""
        return self.character_states.get(character_name, {})
    
    def get_recent_events(self, count: int = 5) -> List[Dict]:
        """Get the most recent events for context"""
        return self.events[-count:] if len(self.events) > count else self.events
    
    def get_context_for_character(self, character_name: str) -> str:
        """Generate contextual summary for a character's decision-making"""
        char_state = self.get_character_state(character_name)
        recent_events = self.get_recent_events(3)
        
        context = f"""
Current Situation:
- Location: {char_state.get('location', 'Unknown')}
- Your Inventory: {', '.join(char_state.get('inventory', [])) or 'None'}
- Turn: {self.current_turn}/25

Recent Events:
"""
        for event in recent_events:
            if event['type'] == 'dialogue':
                context += f"- {event['speaker']}: {event['content']}\n"
            elif event['type'] == 'action':
                context += f"- {event['speaker']} performed action: {event['content']}\n"
        
        return context.strip()
    
    def apply_action_effects(self, action_name: str, character_name: str, 
                           parameters: Dict[str, str]) -> str:
        """Apply effects of an action to the story state"""
        result = ""
        
        # Ensure parameters is a dict
        if not isinstance(parameters, dict):
            print(f"Warning: parameters is {type(parameters)}, converting to dict")
            if isinstance(parameters, list):
                parameters = {f"param{i}": v for i, v in enumerate(parameters)}
            else:
                parameters = {}
        
        if action_name == "SEARCH":
            target = parameters.get("target", "unknown")
            result = f"{character_name} searches {target} and finds nothing of immediate value."
        
        elif action_name == "TRADE":
            item = parameters.get("item")
            recipient = parameters.get("recipient")
            if item and recipient:
                self.remove_from_inventory(character_name, item)
                self.add_to_inventory(recipient, item)
                result = f"{character_name} trades {item} to {recipient}."
        
        elif action_name == "MOVE":
            location = parameters.get("location")
            self.update_character_state(character_name, {"location": location})
            result = f"{character_name} moves to {location}."
        
        elif action_name == "USE_ITEM":
            item = parameters.get("item")
            target = parameters.get("target", "")
            result = f"{character_name} uses {item} on {target}."
        
        elif action_name == "GRAB":
            obj = parameters.get("object")
            self.add_to_inventory(character_name, obj)
            result = f"{character_name} grabs the {obj}!"
        
        elif action_name == "UNLOCK":
            target = parameters.get("target")
            result = f"{character_name} attempts to unlock {target}."
        
        elif action_name == "BETRAY":
            target = parameters.get("target")
            method = parameters.get("method", "unknown means")
            result = f"{character_name} betrays {target} using {method}!"
        
        elif action_name == "FLEE":
            direction = parameters.get("direction", "unknown direction")
            self.update_character_state(character_name, {"status": "fled"})
            result = f"{character_name} flees towards {direction}!"
        
        elif action_name == "EXAMINE":
            target = parameters.get("target")
            result = f"{character_name} carefully examines {target}."
        
        elif action_name == "WAIT":
            result = f"{character_name} waits and observes the situation."
        
        else:
            result = f"{character_name} performs an unknown action."
        
        return result
    
    def check_story_completion(self) -> bool:
        """Check if story should end based on conditions"""
        # Check turn limit
        if self.current_turn >= 25:
            self.conclusion_reason = "Maximum turn limit reached"
            self.story_concluded = True
            return True
        
        # Check if key characters have fled
        fled_count = sum(1 for state in self.character_states.values() 
                        if state.get("status") == "fled")
        if fled_count >= len(self.character_states) - 1:
            self.conclusion_reason = "Most characters have fled the scene"
            self.story_concluded = True
            return True
        
        # Check if artifact has been claimed
        for char_name, state in self.character_states.items():
            if "cursed artifact" in state.get("inventory", []):
                self.conclusion_reason = f"{char_name} claimed the cursed artifact"
                self.story_concluded = True
                return True
        
        return False
    
    def export_to_json(self) -> Dict[str, Any]:
        """Export story state for the final output"""
        return {
            "metadata": {
                "title": self.story_seed.get("title", "Untitled Story"),
                "description": self.story_seed.get("description", ""),
                "total_turns": self.current_turn,
                "total_actions": self.total_actions
            },
            "events": self.events,
            "final_character_states": self.character_states,
            "conclusion": {
                "reason": self.conclusion_reason,
                "concluded": self.story_concluded
            }
        }