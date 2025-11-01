"""Setup verification script for Self-Evolving Agent."""

import sys
from pathlib import Path

def check_imports():
    """Check if all required packages are installed."""
    print("Checking imports...")
    
    required_packages = [
        ('google.generativeai', 'google-generativeai'),
        ('dotenv', 'python-dotenv'),
        ('rich', 'rich'),
        ('yaml', 'pyyaml'),
        ('httpx', 'httpx'),
    ]
    
    missing = []
    for module, package in required_packages:
        try:
            __import__(module)
            print(f"  ✓ {package}")
        except ImportError:
            print(f"  ✗ {package} (missing)")
            missing.append(package)
    
    if missing:
        print(f"\nMissing packages: {', '.join(missing)}")
        print("Install with: uv pip install " + " ".join(missing))
        return False
    
    print("\n✓ All packages installed")
    return True


def check_config():
    """Check if configuration is properly set up."""
    print("\nChecking configuration...")
    
    # Check .env file
    if not Path('.env').exists():
        print("  ✗ .env file not found")
        print("  Create one with: cp .env.example .env")
        return False
    
    print("  ✓ .env file exists")
    
    # Check if GEMINI_API_KEY is set
    try:
        from config import Config
        if not Config.GEMINI_API_KEY:
            print("  ✗ GEMINI_API_KEY not set in .env")
            return False
        print("  ✓ GEMINI_API_KEY is set")
        print(f"  ✓ Using model: {Config.GEMINI_MODEL}")
    except ValueError as e:
        print(f"  ✗ Configuration error: {e}")
        return False
    except Exception as e:
        print(f"  ✗ Unexpected error: {e}")
        return False
    
    print("\n✓ Configuration is valid")
    return True


def check_directories():
    """Check if required directories exist."""
    print("\nChecking directories...")
    
    required_dirs = [
        'agents',
        'mcp',
        'mcp/templates',
        'mcp/generated',
        'utils',
    ]
    
    for dir_path in required_dirs:
        path = Path(dir_path)
        if path.exists():
            print(f"  ✓ {dir_path}")
        else:
            print(f"  ✗ {dir_path} (missing)")
            return False
    
    print("\n✓ All directories exist")
    return True


def check_files():
    """Check if required files exist."""
    print("\nChecking files...")
    
    required_files = [
        'main.py',
        'orchestrator.py',
        'config.py',
        'database.py',
        'agents/gemini_provider.py',
        'agents/worker_agent.py',
        'agents/evaluator_agent.py',
        'agents/prompt_manager_agent.py',
        'mcp/mcp_client.py',
        'mcp/mcp_manager.py',
        'mcp/mcp_generator.py',
        'mcp/mcp_validator.py',
        'utils/logger.py',
        'utils/display.py',
    ]
    
    missing = []
    for file_path in required_files:
        path = Path(file_path)
        if path.exists():
            print(f"  ✓ {file_path}")
        else:
            print(f"  ✗ {file_path} (missing)")
            missing.append(file_path)
    
    if missing:
        print(f"\nMissing files: {', '.join(missing)}")
        return False
    
    print("\n✓ All required files exist")
    return True


def main():
    """Run all checks."""
    print("=" * 60)
    print("Self-Evolving Agent Setup Verification")
    print("=" * 60)
    print()
    
    checks = [
        ("Imports", check_imports),
        ("Directories", check_directories),
        ("Files", check_files),
        ("Configuration", check_config),
    ]
    
    results = []
    for name, check_func in checks:
        try:
            result = check_func()
            results.append((name, result))
        except Exception as e:
            print(f"\n✗ Error during {name} check: {e}")
            results.append((name, False))
    
    print()
    print("=" * 60)
    print("Summary")
    print("=" * 60)
    
    all_passed = True
    for name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{name:20s}: {status}")
        if not result:
            all_passed = False
    
    print()
    if all_passed:
        print("✓ Setup verification complete! You can run the system with:")
        print("  python main.py")
        return 0
    else:
        print("✗ Setup verification failed. Please fix the issues above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())

