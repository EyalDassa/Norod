"""
Bright Data MCP client.

Launches @brightdata/mcp as a Node.js subprocess and communicates with it
via the MCP stdio protocol. All actual HTTP fetching goes through Bright Data's
Web Unlocker zone — our code never makes direct requests to yad2.co.il.
"""

import asyncio
import logging
import os
from contextlib import asynccontextmanager
from typing import Optional

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

logger = logging.getLogger(__name__)


class BrightDataMCPClient:
    """Persistent MCP client that wraps the @brightdata/mcp Node.js server."""

    def __init__(self, api_token: str, web_unlocker_zone: str = ""):
        self.api_token = api_token
        self.web_unlocker_zone = web_unlocker_zone
        self._session: Optional[ClientSession] = None
        self._lock = asyncio.Lock()
        self._context_stack = None

    def _build_server_params(self) -> StdioServerParameters:
        env = {
            **os.environ,
            "API_TOKEN": self.api_token,
        }
        if self.web_unlocker_zone:
            env["WEB_UNLOCKER_ZONE"] = self.web_unlocker_zone

        return StdioServerParameters(
            command="npx",
            args=["-y", "@brightdata/mcp"],
            env=env,
        )

    async def connect(self):
        """Start the MCP subprocess and initialize the session."""
        if self._session is not None:
            return

        params = self._build_server_params()
        logger.info("Starting Bright Data MCP server subprocess...")

        # We keep the async context manager alive by storing the context
        self._cm = stdio_client(params)
        read, write = await self._cm.__aenter__()
        self._session_cm = ClientSession(read, write)
        self._session = await self._session_cm.__aenter__()
        await self._session.initialize()

        # Log available tools so we know exactly what the installed version exposes
        try:
            tools_result = await self._session.list_tools()
            tool_names = [t.name for t in tools_result.tools]
            logger.info(f"Bright Data MCP available tools: {tool_names}")
        except Exception:
            pass

        logger.info("Bright Data MCP session initialized.")

    async def disconnect(self):
        """Cleanly shut down the MCP session and subprocess."""
        if self._session is not None:
            try:
                await self._session_cm.__aexit__(None, None, None)
            except Exception:
                pass
            try:
                await self._cm.__aexit__(None, None, None)
            except Exception:
                pass
            self._session = None
            logger.info("Bright Data MCP session closed.")

    async def scrape(self, url: str) -> str:
        """
        Scrape a URL via Bright Data's Web Unlocker and return the page as markdown.
        Reconnects automatically if the session was lost.
        """
        async with self._lock:
            if self._session is None:
                await self.connect()

        try:
            result = await self._session.call_tool(
                "scrape_as_markdown",
                {"url": url},
            )
            # MCP tool results are a list of content blocks
            if result and result.content:
                for block in result.content:
                    if hasattr(block, "text"):
                        return block.text
            return ""
        except Exception as e:
            logger.error(f"Bright Data scrape failed for {url}: {e}")
            # Attempt reconnect on next call
            await self.disconnect()
            raise

    async def scrape_html(self, url: str) -> str:
        """
        Scrape a URL and return content.
        Falls back to scrape_as_markdown since scrape_as_html may not be available
        in all versions of @brightdata/mcp.
        """
        return await self.scrape(url)


# Module-level singleton, initialized lazily
_client: Optional[BrightDataMCPClient] = None


def get_mcp_client(api_token: str = "", web_unlocker_zone: str = "") -> BrightDataMCPClient:
    """Return (or create) the module-level MCP client singleton."""
    global _client
    if _client is None or (api_token and _client.api_token != api_token):
        _client = BrightDataMCPClient(api_token=api_token, web_unlocker_zone=web_unlocker_zone)
    return _client


async def reset_mcp_client():
    """Disconnect and discard the singleton (e.g. after settings change)."""
    global _client
    if _client is not None:
        await _client.disconnect()
        _client = None
