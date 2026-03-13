"""Route modules for the server."""
from src.server.routes.web import router as web_router
from src.server.routes.ai import router as ai_router
from src.server.routes.lambda_ import router as lambda_router

__all__ = ["web_router", "ai_router", "lambda_router"]
