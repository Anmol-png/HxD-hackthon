"""
Director (Orchestrator)
Manages narrative flow, turn-taking, and ensures story progression
"""

import random
from typing import List, Dict, Any
from character import Character
from story_state import StoryState


class Director:
    """
    The Director orchestrates the narrative simulation
    Responsibilities:
    - Turn-taking logic
    - Narrative pacing
    - Context management
    - Ensuring story progression
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.story_state = StoryState(config["story_seed"])
        self.characters: List[Character] = []
        self.prompts_log = []
        self.max_turns = config["simulation_settings"]["max_turns"]
        self.min_actions_required = config["simulation_settings"]["min_actions_required"]
        self.available_actions = config["predefined_actions"]
        
        # Initialize characters
        self._initialize_characters()
    
    def _initialize_characters(self):
        """Create character agents from config"""
        sim_settings = self.config["simulation_settings"]
        
        for char_data in self.config["characters"]:
            character = Character(
                character_data=char_data,
                model_name=sim_settings["model_name"],
                temperature=sim_settings["temperature"]
            )
            self.characters.append(character)
            self.story_state.initialize_character(char_data)
        
        print(f"Director initialized with {len(self.characters)} characters")
    
    def select_next_speaker(self, current_turn: int) -> Character:
        """
        Decide which character should act next
        Strategy: Rotate through characters with some randomness for natural flow
        """
        # Early turns: rotate systematically
        if current_turn < len(self.characters):
            return self.characters[current_turn % len(self.characters)]
        
        # Later turns: weighted random (characters who haven't spoken recently)
        # Count recent appearances
        recent_events = self.story_state.get_recent_events(5)
        recent_speakers = [e.get('speaker') for e in recent_events if e.get('speaker')]
        
        # Weight characters inversely to recent appearances
        weights = []
        for char in self.characters:
            # Skip characters who have fled
            char_state = self.story_state.get_character_state(char.name)
            if char_state.get("status") == "fled":
                weights.append(0)
                continue
            
            recent_count = recent_speakers.count(char.name)
            weight = max(1, 5 - recent_count)  # Higher weight for less recent speakers
            weights.append(weight)
        
        # If all weights are 0 (all fled), return None
        if sum(weights) == 0:
            return None
        
        return random.choices(self.characters, weights=weights)[0]
    
    def should_force_action(self, current_turn: int) -> bool:
        """
        Determine if an action should be forced to meet minimum action requirement
        """
        actions_so_far = self.story_state.total_actions
        turns_remaining = self.max_turns - current_turn
        actions_needed = self.min_actions_required - actions_so_far
        
        # If we need more actions and running out of turns, force action
        if actions_needed > 0 and turns_remaining <= actions_needed * 2:
            return True
        
        # Random chance to encourage actions (20% chance)
        return random.random() < 0.2
    
    def run_turn(self, turn_number: int) -> bool:
        """
        Execute a single turn of the narrative
        Returns: True if story should continue, False if it should end
        """
        self.story_state.current_turn = turn_number
        
        # Select next character to act
        character = self.select_next_speaker(turn_number)
        if not character:
            self.story_state.conclusion_reason = "No active characters remaining"
            return False
        
        # Get context for the character
        context = self.story_state.get_context_for_character(character.name)
        
        # Character reasoning: Should they talk or act?
        reasoning = character.reason_about_situation(
            context, 
            [action['name'] for action in self.available_actions]
        )
        
        # Determine if character will talk or act
        should_act = "ACT" in reasoning.upper() or self.should_force_action(turn_number)
        
        if should_act:
            # Generate and execute action
            action_name, parameters = character.generate_action(
                context,
                self.available_actions,
                self.prompts_log
            )
            
            # Apply action effects to story state
            action_result = self.story_state.apply_action_effects(
                action_name,
                character.name,
                parameters
            )
            
            # Record action event
            self.story_state.add_event(
                event_type="action",
                content=action_result,
                speaker=character.name,
                action_details={
                    "action": action_name,
                    "parameters": parameters
                },
                turn=turn_number
            )
            
            print(f"Turn {turn_number} - {character.name} [ACTION]: {action_name}")
            
        else:
            # Generate dialogue
            dialogue = character.generate_dialogue(context, self.prompts_log)
            
            # Record dialogue event
            self.story_state.add_event(
                event_type="dialogue",
                content=dialogue,
                speaker=character.name,
                turn=turn_number
            )
            
            # Update other characters' memory about this dialogue
            for other_char in self.characters:
                if other_char.name != character.name:
                    other_char.update_memory("dialogue", f"{character.name}: {dialogue}")
            
            print(f"Turn {turn_number} - {character.name}: {dialogue[:60]}...")
        
        # Check if story should conclude
        return not self.story_state.check_story_completion()
    
    def run_simulation(self) -> Dict[str, Any]:
        """
        Run the complete narrative simulation
        Returns: Final story output dictionary
        """
        print(f"\n{'='*60}")
        print(f"Starting Simulation: {self.story_state.story_seed['title']}")
        print(f"{'='*60}\n")
        
        # Add opening narration
        opening = f"{self.story_state.story_seed['description']}"
        self.story_state.add_event(
            event_type="narration",
            content=opening,
            turn=0
        )
        
        # Run turns
        for turn in range(1, self.max_turns + 1):
            should_continue = self.run_turn(turn)
            
            if not should_continue:
                print(f"\nStory concluded at turn {turn}: {self.story_state.conclusion_reason}")
                break
        
        # Final check: Did we meet minimum action requirement?
        if self.story_state.total_actions < self.min_actions_required:
            print(f"\nWarning: Only {self.story_state.total_actions} actions performed "
                  f"(minimum required: {self.min_actions_required})")
        
        print(f"\n{'='*60}")
        print(f"Simulation Complete")
        print(f"Total Turns: {self.story_state.current_turn}")
        print(f"Total Actions: {self.story_state.total_actions}")
        print(f"{'='*60}\n")
        
        return self.story_state.export_to_json()
    
    def get_prompts_log(self) -> List[Dict[str, Any]]:
        """Return the complete prompts log for debugging/audit"""
        return self.prompts_log