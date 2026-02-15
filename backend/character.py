"""
Character Agent
Autonomous agent with memory, reasoning, and action capabilities
"""

import ollama
import json
import re
from typing import Dict, List, Any, Tuple


class Character:
    """Represents an autonomous character agent in the narrative"""
    
    def __init__(self, character_data: Dict[str, Any], model_name: str, temperature: float):
        self.name = character_data["name"]
        self.persona = character_data["persona"]
        self.goals = character_data["goals"]
        self.initial_inventory = character_data.get("inventory", [])
        self.traits = character_data.get("traits", [])
        self.model_name = model_name
        self.temperature = temperature
        
        # Memory system
        self.memory = {
            "dialogue_history": [],  # What was said
            "knowledge": [],  # Facts learned about the world
            "relationships": {},  # Perceptions of other characters
            "emotional_state": "neutral",  # Current emotional state
            "plans": []  # Current plans or intentions
        }
    
    def update_memory(self, event_type: str, content: Any):
        """Update character's memory with new information"""
        if event_type == "dialogue":
            self.memory["dialogue_history"].append(content)
            # Keep only recent dialogue (last 10 exchanges)
            if len(self.memory["dialogue_history"]) > 10:
                self.memory["dialogue_history"] = self.memory["dialogue_history"][-10:]
        
        elif event_type == "knowledge":
            if content not in self.memory["knowledge"]:
                self.memory["knowledge"].append(content)
        
        elif event_type == "relationship":
            character_name = content.get("character")
            sentiment = content.get("sentiment")
            if character_name:
                self.memory["relationships"][character_name] = sentiment
    
    def reason_about_situation(self, story_context: str, available_actions: List[str]) -> str:
        """Internal reasoning process to decide next move"""
        reasoning_prompt = f"""You are {self.name}. {self.persona}

Your goals: {', '.join(self.goals)}
Your traits: {', '.join(self.traits)}

Current situation:
{story_context}

Your recent memory:
- Dialogue: {self.memory['dialogue_history'][-3:] if self.memory['dialogue_history'] else 'None'}
- Knowledge: {', '.join(self.memory['knowledge']) if self.memory['knowledge'] else 'None'}
- Relationships: {json.dumps(self.memory['relationships'])}

Think step by step:
1. What is happening right now?
2. What do I want to achieve?
3. Should I TALK (dialogue) or ACT (perform an action)?
4. If ACT, which action from {available_actions} makes sense?

Respond with ONLY:
DECISION: [TALK or ACT]
REASONING: [brief explanation]"""

        try:
            response = ollama.chat(
                model=self.model_name,
                messages=[{'role': 'user', 'content': reasoning_prompt}]
            )
            return response['message']['content']
        except Exception as e:
            print(f"Error in reasoning for {self.name}: {e}")
            return "DECISION: TALK\nREASONING: Default to dialogue"
    
    def generate_dialogue(self, story_context: str, prompts_log: List) -> str:
        """Generate character dialogue"""
        dialogue_prompt = f"""You are {self.name}. {self.persona}

Your goals: {', '.join(self.goals)}

{story_context}

Stay in character. Respond with what {self.name} would say in this situation.
Keep it concise (2-3 sentences max). Do not include action descriptions in asterisks or brackets.

{self.name} says:"""

        try:
            # Log the prompt
            prompt_entry = {
                "timestamp": self._get_timestamp(),
                "agent": self.name,
                "type": "dialogue_generation",
                "prompt": dialogue_prompt
            }
            
            response = ollama.chat(
                model=self.model_name,
                messages=[{'role': 'user', 'content': dialogue_prompt}],
                options={'temperature': self.temperature}
            )
            
            dialogue = response['message']['content'].strip()
            
            # Clean up dialogue (remove action markers if LLM added them)
            dialogue = re.sub(r'\*.*?\*', '', dialogue)  # Remove *actions*
            dialogue = re.sub(r'\[.*?\]', '', dialogue)  # Remove [actions]
            dialogue = dialogue.strip()
            
            # Log the response
            prompt_entry["response"] = dialogue
            prompts_log.append(prompt_entry)
            
            # Update memory
            self.update_memory("dialogue", f"{self.name}: {dialogue}")
            
            return dialogue
            
        except Exception as e:
            print(f"Error generating dialogue for {self.name}: {e}")
            return f"[{self.name} remains silent]"
    
    def generate_action(self, story_context: str, available_actions: List[Dict], 
                       prompts_log: List) -> Tuple[str, Dict]:
        """Decide and generate an action"""
        actions_list = "\n".join([f"- {act['name']}: {act['description']} (params: {act['parameters']})" 
                                  for act in available_actions])
        
        action_prompt = f"""You are {self.name}. {self.persona}

Your goals: {', '.join(self.goals)}

{story_context}

Available actions:
{actions_list}

Choose ONE action that best helps you achieve your goals.

Respond EXACTLY in this format:
ACTION: [action name]
PARAMETERS: {{"param1": "value1", "param2": "value2"}}
REASON: [why you chose this]"""

        try:
            # Log the prompt
            prompt_entry = {
                "timestamp": self._get_timestamp(),
                "agent": self.name,
                "type": "action_generation",
                "prompt": action_prompt
            }
            
            response = ollama.chat(
                model=self.model_name,
                messages=[{'role': 'user', 'content': action_prompt}],
                options={'temperature': self.temperature}
            )
            
            action_text = response['message']['content']
            prompt_entry["response"] = action_text
            prompts_log.append(prompt_entry)
            
            # Parse the action
            action_name = self._extract_field(action_text, "ACTION")
            params_str = self._extract_field(action_text, "PARAMETERS")
            reason = self._extract_field(action_text, "REASON")
            
            # Try to parse parameters as JSON
            parameters = {}
            if params_str:
                try:
                    parsed = json.loads(params_str)
                    # Ensure it's a dict, not a list
                    if isinstance(parsed, dict):
                        parameters = parsed
                    elif isinstance(parsed, list):
                        # If LLM returned a list, convert to dict with generic keys
                        parameters = {f"param{i}": v for i, v in enumerate(parsed)}
                    else:
                        parameters = {"value": str(parsed)}
                except Exception as e:
                    print(f"Warning: Could not parse parameters '{params_str}': {e}")
                    parameters = {}
            
            # Update memory
            self.update_memory("knowledge", f"I performed action: {action_name}")
            
            return action_name, parameters
            
        except Exception as e:
            print(f"Error generating action for {self.name}: {e}")
            return "WAIT", {}
    
    def _extract_field(self, text: str, field_name: str) -> str:
        """Extract a field value from formatted LLM response"""
        pattern = f"{field_name}:\\s*(.+?)(?:\\n|$)"
        match = re.search(pattern, text, re.IGNORECASE)
        return match.group(1).strip() if match else ""
    
    def _get_timestamp(self) -> str:
        """Get current timestamp for logging"""
        from datetime import datetime
        return datetime.now().isoformat()
    
    def get_memory_summary(self) -> str:
        """Get a summary of character's current memory state"""
        return {
            "recent_dialogue": self.memory["dialogue_history"][-5:],
            "knowledge": self.memory["knowledge"],
            "relationships": self.memory["relationships"],
            "emotional_state": self.memory["emotional_state"]
        }