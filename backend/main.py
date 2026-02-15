"""
Multi-Agent Narrative System - Production Backend
Features: Progress Polling, Video Generation, Reduced Logging
"""

from flask import Flask, jsonify, request, send_file
from flask_cors import CORS
import json
import os
from datetime import datetime
from director import Director
import threading
import logging

app = Flask(__name__)
CORS(app)

# Reduce Flask logging noise
log = logging.getLogger('werkzeug')
log.setLevel(logging.ERROR)  # Only show errors

# Global state for progress tracking
simulation_state = {
    "running": False,
    "current_turn": 0,
    "total_turns": 0,
    "actions_count": 0,
    "status": "idle",
    "result": None,
    "error": None,
    "video_path": None
}

def load_config(config_path: str = "config.json") -> dict:
    """Load configuration from JSON file"""
    try:
        with open(config_path, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        raise Exception(f"Config file not found: {config_path}")
    except json.JSONDecodeError as e:
        raise Exception(f"Invalid JSON in config file: {e}")


def save_json_output(data: dict, filepath: str):
    """Save data to JSON file with pretty formatting"""
    with open(filepath, 'w') as f:
        json.dump(data, f, indent=2)
    print(f"✓ Saved: {filepath}")


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "service": "Multi-Agent Narrative API",
        "timestamp": datetime.now().isoformat()
    })


@app.route('/config', methods=['GET'])
def get_config():
    """Get current configuration"""
    try:
        config = load_config()
        return jsonify({
            "success": True,
            "config": {
                "story_seed": config["story_seed"],
                "characters": config["characters"],
                "simulation_settings": config["simulation_settings"]
            }
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/progress', methods=['GET'])
def get_progress():
    """Get current simulation progress - Frontend polls this every second"""
    return jsonify({
        "running": simulation_state["running"],
        "current_turn": simulation_state["current_turn"],
        "total_turns": simulation_state["total_turns"],
        "actions_count": simulation_state["actions_count"],
        "status": simulation_state["status"],
        "error": simulation_state["error"],
        "video_ready": simulation_state["video_path"] is not None
    })


def run_simulation_background(config):
    """Run simulation in background thread with progress updates"""
    global simulation_state
    
    try:
        simulation_state["running"] = True
        simulation_state["status"] = "running"
        simulation_state["error"] = None
        simulation_state["current_turn"] = 0
        simulation_state["total_turns"] = config["simulation_settings"]["max_turns"]
        simulation_state["actions_count"] = 0
        simulation_state["video_path"] = None
        
        print("\n" + "="*60)
        print("🎬 Starting Simulation in Background")
        print("="*60)
        
        # Create director with progress callback
        director = Director(config)
        
        # Monkey-patch run_turn to update progress
        original_run_turn = director.run_turn
        def run_turn_with_progress(turn_number):
            simulation_state["current_turn"] = turn_number
            simulation_state["actions_count"] = director.story_state.total_actions
            return original_run_turn(turn_number)
        director.run_turn = run_turn_with_progress
        
        # Run simulation
        story_output = director.run_simulation()
        prompts_log = director.get_prompts_log()
        
        # Save outputs
        story_output_path = 'story_output.json'
        prompts_log_path = 'prompts_log.json'
        
        save_json_output(story_output, story_output_path)
        save_json_output(prompts_log, prompts_log_path)
        
        # Try to generate video (optional - won't crash if MoviePy missing)
        simulation_state["status"] = "generating_video"
        try:
            from video_generator import generate_story_video
            print("\n🎥 Generating video...")
            video_path = generate_story_video(story_output_path)
            simulation_state["video_path"] = video_path
            print(f"✓ Video generated: {video_path}")
        except ImportError:
            print("⚠ MoviePy not installed - skipping video generation")
            simulation_state["video_path"] = None
        except Exception as e:
            print(f"⚠ Video generation failed: {e}")
            print("  (Story is still available)")
            simulation_state["video_path"] = None
        
        # Store result
        simulation_state["result"] = {
            "story_output": story_output,
            "prompts_log_path": prompts_log_path,
            "video_path": simulation_state["video_path"]
        }
        simulation_state["status"] = "complete"
        
        print("\n" + "="*60)
        print("✅ Simulation Complete!")
        print(f"   Turns: {story_output['metadata']['total_turns']}")
        print(f"   Actions: {story_output['metadata']['total_actions']}")
        if simulation_state["video_path"]:
            print(f"   Video: {simulation_state['video_path']}")
        print("="*60 + "\n")
        
    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        print(f"\n❌ Error in simulation:\n{error_trace}")
        
        simulation_state["error"] = str(e)
        simulation_state["status"] = "error"
    finally:
        simulation_state["running"] = False


@app.route('/start', methods=['POST'])
def start_simulation():
    """
    Start narrative simulation in background
    Frontend can then poll /progress for updates
    """
    global simulation_state
    
    # Check if already running
    if simulation_state["running"]:
        return jsonify({
            "success": False,
            "error": "Simulation already running"
        }), 400
    
    try:
        # Load base config
        config = load_config()
        
        # Check if request has config overrides
        request_data = request.get_json() or {}
        config_override = request_data.get('config_override', {})
        
        # Apply overrides if provided
        if 'story_seed' in config_override:
            config['story_seed'] = config_override['story_seed']
            print("✓ Using custom story seed from frontend")
        
        if 'characters' in config_override:
            config['characters'] = config_override['characters']
            print(f"✓ Using custom characters ({len(config_override['characters'])} characters)")
        
        if 'simulation_settings' in config_override:
            config['simulation_settings'].update(config_override['simulation_settings'])
            print("✓ Using custom simulation settings")
        
        # Validate config
        if not config.get('characters'):
            return jsonify({
                "success": False,
                "error": "No characters defined in configuration"
            }), 400
        
        if len(config['characters']) < 2:
            return jsonify({
                "success": False,
                "error": "At least 2 characters required for narrative"
            }), 400
        
        # Start simulation in background thread
        thread = threading.Thread(target=run_simulation_background, args=(config,))
        thread.daemon = True
        thread.start()
        
        return jsonify({
            "success": True,
            "message": "Simulation started in background",
            "total_turns": config["simulation_settings"]["max_turns"]
        })
        
    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        print(f"\n❌ Error starting simulation:\n{error_trace}")
        
        return jsonify({
            "success": False,
            "error": str(e),
            "trace": error_trace
        }), 500


@app.route('/result', methods=['GET'])
def get_result():
    """Get final simulation result - Frontend calls this when status is 'complete'"""
    if simulation_state["result"]:
        result = simulation_state["result"]
        return jsonify({
            "success": True,
            "story_output": result["story_output"],
            "prompts_log_path": result["prompts_log_path"],
            "video_available": result["video_path"] is not None,
            "video_download_url": "/download-video" if result["video_path"] else None,
            "statistics": {
                "total_turns": result["story_output"]["metadata"]["total_turns"],
                "total_actions": result["story_output"]["metadata"]["total_actions"],
                "characters": len(result["story_output"]["final_character_states"]),
                "conclusion_reason": result["story_output"]["conclusion"]["reason"]
            }
        })
    else:
        return jsonify({
            "success": False,
            "error": "No result available yet"
        }), 404


@app.route('/download-video', methods=['GET'])
def download_video():
    """Download generated video (if available)"""
    if simulation_state["video_path"] and os.path.exists(simulation_state["video_path"]):
        return send_file(
            simulation_state["video_path"],
            as_attachment=True,
            download_name='story_video.mp4',
            mimetype='video/mp4'
        )
    else:
        return jsonify({
            "error": "Video not available",
            "message": "Video generation may have failed or MoviePy not installed"
        }), 404


@app.route('/validate-config', methods=['POST'])
def validate_config():
    """Validate a configuration without running simulation"""
    try:
        request_data = request.get_json()
        
        # Check required fields
        errors = []
        
        if 'story_seed' not in request_data:
            errors.append("Missing 'story_seed'")
        else:
            story_seed = request_data['story_seed']
            if 'title' not in story_seed:
                errors.append("story_seed missing 'title'")
            if 'description' not in story_seed:
                errors.append("story_seed missing 'description'")
        
        if 'characters' not in request_data:
            errors.append("Missing 'characters'")
        else:
            characters = request_data['characters']
            if len(characters) < 2:
                errors.append("At least 2 characters required")
            
            for i, char in enumerate(characters):
                if 'name' not in char:
                    errors.append(f"Character {i} missing 'name'")
                if 'persona' not in char:
                    errors.append(f"Character {i} missing 'persona'")
                if 'goals' not in char:
                    errors.append(f"Character {i} missing 'goals'")
        
        if errors:
            return jsonify({
                "valid": False,
                "errors": errors
            }), 400
        
        return jsonify({
            "valid": True,
            "message": "Configuration is valid"
        })
        
    except Exception as e:
        return jsonify({
            "valid": False,
            "error": str(e)
        }), 500


if __name__ == '__main__':
    # Check if Ollama is available
    try:
        import ollama
        ollama.list()
        print("✓ Ollama connection successful")
    except Exception as e:
        print(f"⚠ Warning: Cannot connect to Ollama: {e}")
        print("  Make sure Ollama is running: ollama serve")
    
    # Check if config exists
    if not os.path.exists('config.json'):
        print("⚠ Warning: config.json not found in current directory")
    else:
        print("✓ config.json found")
    
    # Check for video generation capability
    try:
        import moviepy
        print("✓ MoviePy available - video generation enabled")
    except ImportError:
        print("⚠ MoviePy not installed - video generation disabled")
        print("  To enable: pip install moviepy --break-system-packages")
    
    print("\n" + "="*60)
    print("Multi-Agent Narrative API Server")
    print("="*60)
    print("\nAvailable endpoints:")
    print("  GET  /health              - Health check")
    print("  GET  /config              - Get current configuration")
    print("  POST /start               - Start simulation (background)")
    print("  GET  /progress            - Get real-time progress ⭐")
    print("  GET  /result              - Get final result")
    print("  GET  /download-video      - Download video (if available)")
    print("  POST /validate-config     - Validate configuration")
    print("\n" + "="*60 + "\n")
    
    # Run Flask app
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=True,
        use_reloader=False  # Important for threading!
    )