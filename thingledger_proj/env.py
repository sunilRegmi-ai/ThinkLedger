"""
Environment variable loader for ThingLedger
Loads configuration from .env file
"""
import os
from pathlib import Path

def load_env_file(env_path=None):
    """
    Load environment variables from .env file
    
    Args:
        env_path: Path to .env file. If None, looks for .env in BASE_DIR
    """
    if env_path is None:
        # Get BASE_DIR (project root)
        base_dir = Path(__file__).resolve().parent.parent
        env_path = base_dir / '.env'
    
    if not os.path.exists(env_path):
        return
    
    with open(env_path) as f:
        for line in f:
            line = line.strip()
            # Skip empty lines and comments
            if not line or line.startswith('#'):
                continue
            
            # Parse key=value
            if '=' in line:
                key, value = line.split('=', 1)
                key = key.strip()
                value = value.strip()
                
                # Remove quotes if present
                if value.startswith('"') and value.endswith('"'):
                    value = value[1:-1]
                elif value.startswith("'") and value.endswith("'"):
                    value = value[1:-1]
                
                # Set environment variable if not already set
                if key not in os.environ:
                    os.environ[key] = value

def get_env(key, default=None, required=False, cast=str):
    """
    Get environment variable with optional type casting
    
    Args:
        key: Environment variable name
        default: Default value if not found
        required: If True, raises ValueError when variable is missing
        cast: Type to cast the value to (str, int, bool, list)
    
    Returns:
        Casted environment variable value or default
    """
    value = os.environ.get(key)
    
    if value is None:
        if required:
            raise ValueError(f"Required environment variable '{key}' is not set")
        return default
    
    # Type casting
    if cast == bool:
        return value.lower() in ('true', '1', 'yes', 'on')
    elif cast == int:
        return int(value)
    elif cast == float:
        return float(value)
    elif cast == list:
        # Comma-separated list
        return [item.strip() for item in value.split(',') if item.strip()]
    else:
        return value
