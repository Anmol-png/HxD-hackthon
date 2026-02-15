"""
Setup Verification Script
Run this to verify your backend is configured correctly before starting
"""

import sys
import json

def check_python_version():
    """Check Python version"""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print("❌ Python 3.8+ required")
        print(f"   Current version: {version.major}.{version.minor}.{version.micro}")
        return False
    print(f"✓ Python version: {version.major}.{version.minor}.{version.micro}")
    return True

def check_ollama():
    """Check if Ollama is available"""
    try:
        import ollama
        models = ollama.list()
        print("✓ Ollama connection successful")
        
        # Check if llama2 model is available
        model_names = [m['name'] for m in models.get('models', [])]
        if any('llama2' in name for name in model_names):
            print("✓ llama2 model found")
        else:
            print("⚠ llama2 model not found")
            print("  Run: ollama pull llama2:7b-chat")
            return False
        return True
    except ImportError:
        print("❌ Ollama package not installed")
        print("   Run: pip install ollama")
        return False
    except Exception as e:
        print(f"❌ Cannot connect to Ollama: {e}")
        print("   Make sure Ollama is running: ollama serve")
        return False

def check_flask():
    """Check if Flask is installed"""
    try:
        import flask
        print(f"✓ Flask installed (v{flask.__version__})")
        return True
    except ImportError:
        print("❌ Flask not installed")
        print("   Run: pip install flask flask-cors")
        return False

def check_config():
    """Check if config.json exists and is valid"""
    try:
        with open('config.json', 'r') as f:
            config = json.load(f)
        
        # Validate required fields
        errors = []
        
        if 'story_seed' not in config:
            errors.append("Missing 'story_seed'")
        if 'characters' not in config:
            errors.append("Missing 'characters'")
        elif len(config['characters']) < 2:
            errors.append("Need at least 2 characters")
        if 'simulation_settings' not in config:
            errors.append("Missing 'simulation_settings'")
        
        if errors:
            print("❌ config.json has errors:")
            for error in errors:
                print(f"   - {error}")
            return False
        
        print("✓ config.json valid")
        print(f"  - Story: {config['story_seed']['title']}")
        print(f"  - Characters: {len(config['characters'])}")
        return True
        
    except FileNotFoundError:
        print("❌ config.json not found")
        print("   Make sure config.json is in the backend directory")
        return False
    except json.JSONDecodeError as e:
        print(f"❌ config.json invalid JSON: {e}")
        return False

def check_files():
    """Check if all required Python files exist"""
    required_files = [
        'main.py',
        'director.py',
        'character.py',
        'story_state.py',
        'config.json'
    ]
    
    missing = []
    for file in required_files:
        try:
            with open(file, 'r'):
                pass
        except FileNotFoundError:
            missing.append(file)
    
    if missing:
        print("❌ Missing required files:")
        for file in missing:
            print(f"   - {file}")
        return False
    
    print("✓ All required files present")
    return True

def test_quick_generation():
    """Test a quick LLM generation"""
    print("\nTesting LLM generation (this may take 30-60 seconds)...")
    try:
        import ollama
        response = ollama.chat(
            model='llama2:7b-chat',
            messages=[{'role': 'user', 'content': 'Say "Setup test successful!" and nothing else.'}]
        )
        result = response['message']['content'].strip()
        print(f"✓ LLM response: {result[:50]}")
        return True
    except Exception as e:
        print(f"❌ LLM test failed: {e}")
        return False

def main():
    print("="*60)
    print("Multi-Agent Narrative Backend - Setup Verification")
    print("="*60)
    print()
    
    checks = [
        ("Python Version", check_python_version),
        ("Required Files", check_files),
        ("Flask Installation", check_flask),
        ("Ollama Connection", check_ollama),
        ("Configuration File", check_config),
    ]
    
    results = []
    for name, check_func in checks:
        print(f"\nChecking {name}...")
        results.append(check_func())
    
    # Optional: Quick generation test
    print("\n" + "="*60)
    if all(results):
        print("All checks passed! ✓")
        
        user_input = input("\nRun quick LLM test? (y/n): ").strip().lower()
        if user_input == 'y':
            test_quick_generation()
        
        print("\n" + "="*60)
        print("Setup complete! You can now:")
        print("1. Edit config.json to customize your story")
        print("2. Run: python main.py")
        print("3. Send POST request to http://localhost:5000/start")
        print("="*60)
    else:
        print("⚠ Some checks failed. Please fix the issues above.")
        print("="*60)

if __name__ == "__main__":
    main()