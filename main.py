"""Entry point for SSE transcript streaming server."""
import uvicorn
from server.app import app


def main():
    """Run the SSE server."""
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8091,
        log_level="info"
    )


if __name__ == "__main__":
    main()
