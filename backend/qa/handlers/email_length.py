import re
from typing import Any, Dict, Optional
from sqlmodel import Session
from services.mcp_service import McpServerService
from services.qa_service import QaService
from .base import BaseHandler


class EmailLengthHandler(BaseHandler):
    def can_handle(self, question: str) -> Optional[Dict[str, Any]]:
        q = question.strip()
        # Danish: "Hvor langt er Oles email?" — allow optional punctuation and e-mail variant
        m = re.search(r"hvor\s+(?:langt|mange\s+tegn)\s+er\s+([\wÆØÅæøå]+)(?:s|'s)\s+e-?mail(?:\s*(?:\?|!|\.|$))", q, flags=re.IGNORECASE)
        if m:
            return {"intent": "email_length", "name": m.group(1)}
        return None

    def execute(self, ctx: Dict[str, Any], payload: Dict[str, Any], session: Session, svc: McpServerService) -> Dict[str, Any]:
        name = ctx.get("name")
        if not name:
            return {"answered": False, "reason": "Missing name"}
        server_name = (payload or {}).get("server_name")
        limit = int((payload or {}).get("limit") or 5)

        db_servers = QaService.list_database_servers(session, svc, server_name)
        results, searched, errors = QaService.find_emails_for_name(session, db_servers, name, limit)
        if results and results[0].get("email"):
            elen = len(str(results[0]["email"]))
            return {
                "answered": True,
                "question": ctx.get("question"),
                "name": name,
                "answers": results,
                "answer_text": f"{name}'s email er {elen} tegn lang.",
                "searched_servers": searched,
            }
        else:
            return {
                "answered": False,
                "question": ctx.get("question"),
                "name": name,
                "answers": [],
                "searched_servers": searched,
                "errors": errors,
                "reason": "No matches found",
            }
