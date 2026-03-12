"""Entry point for SSE transcript streaming server."""
import uvicorn
from src.server.app import app


def main():
    """Run the SSE server."""
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8999,
        log_level="info"
    )


if __name__ == "__main__":
    main()
