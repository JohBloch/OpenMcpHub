import asyncio
import json
from typing import Any, Dict, Optional

import websockets


class McpProxyService:
    """Stateless proxy to forward MCP JSON-RPC calls to a downstream MCP server over WebSocket.

    This opens a fresh WS connection per request, performs a minimal initialize handshake,
    then issues the requested method and returns the JSON result.
    """

    def __init__(self, protocol_version: str = "2024-11-05") -> None:
        self.protocol_version = protocol_version

    async def _ws_call(self, ws_url: str, method: str, params: Optional[Dict[str, Any]] = None, timeout: float = 20.0) -> Dict[str, Any]:
        async with websockets.connect(ws_url, ping_interval=None) as ws:
            # initialize
            init_msg = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": self.protocol_version,
                    "capabilities": {},
                },
            }
            await ws.send(json.dumps(init_msg))
            init_resp = await asyncio.wait_for(ws.recv(), timeout=timeout)
            # Some servers might send extra notifications; we accept the first response as init ack
            try:
                init_obj = json.loads(init_resp)
                if "error" in init_obj:
                    raise RuntimeError(f"MCP init error: {init_obj['error']}")
            except json.JSONDecodeError:
                pass

            # Execute method
            req = {
                "jsonrpc": "2.0",
                "id": 2,
                "method": method,
                "params": params or {},
            }
            await ws.send(json.dumps(req))
            resp_raw = await asyncio.wait_for(ws.recv(), timeout=timeout)
            resp = json.loads(resp_raw)
            if "error" in resp:
                raise RuntimeError(resp["error"]) 
            return resp.get("result") or resp

    async def list_tools(self, ws_url: str) -> Dict[str, Any]:
        return await self._ws_call(ws_url, "tools/list", {})

    async def call_tool(self, ws_url: str, name: str, arguments: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        params = {"name": name, "arguments": arguments or {}}
        return await self._ws_call(ws_url, "tools/call", params)
