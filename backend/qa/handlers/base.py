from typing import Any, Dict, Optional
from sqlmodel import Session
from services.mcp_service import McpServerService


class BaseHandler:
    """Base interface for Q&A handlers."""
    def can_handle(self, question: str) -> Optional[Dict[str, Any]]:
        raise NotImplementedError

    def execute(self, ctx: Dict[str, Any], payload: Dict[str, Any], session: Session, svc: McpServerService) -> Dict[str, Any]:
        raise NotImplementedError
