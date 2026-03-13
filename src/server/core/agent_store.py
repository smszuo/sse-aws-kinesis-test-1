"""File-based agent audio processing status store."""
from pathlib import Path

DATA_FILE = Path(__file__).parent.parent.parent.parent / "data" / "agents.csv"


def _get_agent_data(agent_username: str) -> tuple[str, str] | None:
    """Get agent data (username, status) from the store."""
    if not DATA_FILE.exists():
        return None
    
    with DATA_FILE.open() as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            parts = line.split(",")
            if len(parts) >= 2 and parts[0] == agent_username:
                return (parts[0], parts[1])
    
    return None


def agent_exists(agent_username: str) -> bool:
    """Check if agent exists in the store."""
    return _get_agent_data(agent_username) is not None


def get_agent_status(agent_username: str) -> bool | None:
    """
    Get audio processing status for an agent.
    
    Returns True if enabled, False if disabled, None if agent not found.
    """
    data = _get_agent_data(agent_username)
    if data is None:
        return None
    return data[1] == "1"
