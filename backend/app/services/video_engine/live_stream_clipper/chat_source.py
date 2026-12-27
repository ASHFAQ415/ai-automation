"""Chat Source abstraction for live Twitch chat ingestion.

Supports:
1. Anonymous IRC (justinfan) - requires 0 API keys, completely free and instant.
2. TwitchIO EventSub / Authenticated IRC - optional for authenticated integrations.
"""
from __future__ import annotations

import asyncio
import logging
import os
import random
import re
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, AsyncIterator

logger = logging.getLogger(__name__)


@dataclass
class ChatMessage:
    """Standardized Twitch chat message."""
    timestamp: float  # Unix epoch timestamp (UTC)
    username: str
    text: str
    channel: str


class ChatSource(ABC):
    """Abstract base class for streaming chat sources."""

    @abstractmethod
    async def connect(self, channel: str) -> None:
        """Establish connection and join the target channel."""
        ...

    @abstractmethod
    def messages(self) -> AsyncIterator[ChatMessage]:
        """Asynchronous stream yielding ChatMessage instances."""
        ...

    def drain_messages(self) -> list[ChatMessage]:
        """Drain and return all queued messages synchronously without blocking."""
        msgs: list[ChatMessage] = []
        q = getattr(self, "_queue", None)
        if q:
            while not q.empty():
                try:
                    msgs.append(q.get_nowait())
                except asyncio.QueueEmpty:
                    break
        return msgs

    @abstractmethod
    async def close(self) -> None:
        """Gracefully disconnect and release resources."""
        ...


class AnonymousIRCChatSource(ChatSource):
    """Anonymous Twitch chat reader connecting via standard Twitch IRC as justinfan."""

    HOST = "irc.chat.twitch.tv"
    PORT = 6667

    def __init__(self):
        self._reader: asyncio.StreamReader | None = None
        self._writer: asyncio.StreamWriter | None = None
        self._channel = ""
        self._running = False
        self._queue: asyncio.Queue[ChatMessage] = asyncio.Queue()
        self._read_task: asyncio.Task | None = None

    async def connect(self, channel: str) -> None:
        self._channel = channel.lower().lstrip("#")
        nick = f"justinfan{random.randint(10000, 99999)}"
        logger.info("Connecting to Twitch IRC anonymously as %s for #%s...", nick, self._channel)

        self._reader, self._writer = await asyncio.open_connection(self.HOST, self.PORT)
        self._running = True

        init_commands = [
            "PASS SCHMOOPIIE",
            f"NICK {nick}",
            f"USER {nick} 0 * :{nick}",
            "CAP REQ :twitch.tv/tags twitch.tv/commands",
            f"JOIN #{self._channel}",
        ]
        for cmd in init_commands:
            self._writer.write((cmd + "\r\n").encode("utf-8"))
        await self._writer.drain()

        self._read_task = asyncio.create_task(self._listen_loop())
        logger.info("Anonymous Twitch IRC connected to #%s", self._channel)

    async def _listen_loop(self) -> None:
        privmsg_re = re.compile(
            r"(?:@(?P<tags>[^\s]+)\s+)?:(?P<user>[^!]+)![^\s]+\s+PRIVMSG\s+#(?P<chan>[^\s]+)\s+:(?P<msg>.*)"
        )

        while self._running and self._reader:
            try:
                line_bytes = await self._reader.readline()
                if not line_bytes:
                    break
                line = line_bytes.decode("utf-8", errors="replace").strip()

                if line.startswith("PING"):
                    if self._writer:
                        self._writer.write(b"PONG :tmi.twitch.tv\r\n")
                        await self._writer.drain()
                    continue

                m = privmsg_re.match(line)
                if m:
                    username = m.group("user")
                    text = m.group("msg")
                    msg = ChatMessage(
                        timestamp=time.time(),
                        username=username,
                        text=text,
                        channel=self._channel,
                    )
                    await self._queue.put(msg)
            except asyncio.CancelledError:
                break
            except Exception as exc:
                if self._running:
                    logger.error("IRC stream read error: %s", exc)
                break

    async def messages(self) -> AsyncIterator[ChatMessage]:
        while self._running:
            try:
                msg = await asyncio.wait_for(self._queue.get(), timeout=1.0)
                yield msg
            except asyncio.TimeoutError:
                continue
            except asyncio.CancelledError:
                break

    async def close(self) -> None:
        self._running = False
        if self._read_task and not self._read_task.done():
            self._read_task.cancel()
        if self._writer:
            try:
                self._writer.close()
                await self._writer.wait_closed()
            except Exception:
                pass
        self._writer = None
        self._reader = None
        logger.info("Anonymous IRC closed for #%s", self._channel)


class TwitchIOEventSubChatSource(ChatSource):
    """Authenticated chat reader via twitchio when OAuth credentials are present."""

    def __init__(self, oauth_token: str | None = None):
        self._token = oauth_token or os.environ.get("TWITCH_OAUTH_TOKEN")
        self._client: Any = None
        self._channel = ""
        self._queue: asyncio.Queue[ChatMessage] = asyncio.Queue()
        self._running = False
        self._client_task: asyncio.Task | None = None

    async def connect(self, channel: str) -> None:
        if not self._token:
            raise EnvironmentError("TWITCH_OAUTH_TOKEN not provided for TwitchIOEventSubChatSource")

        try:
            import twitchio
        except ImportError:
            raise ImportError("twitchio package is not installed.")

        self._channel = channel.lower().lstrip("#")
        self._running = True

        class _Bot(twitchio.Client):
            def __init__(self, token: str, initial_channels: list[str], parent_queue: asyncio.Queue):
                super().__init__(token=token, initial_channels=initial_channels)
                self.parent_queue = parent_queue

            async def event_message(self, message):
                if message.echo:
                    return
                await self.parent_queue.put(
                    ChatMessage(
                        timestamp=time.time(),
                        username=message.author.name if message.author else "unknown",
                        text=message.content,
                        channel=message.channel.name,
                    )
                )

        self._client = _Bot(token=self._token, initial_channels=[self._channel], parent_queue=self._queue)
        self._client_task = asyncio.create_task(self._client.start())
        logger.info("TwitchIO bot connecting to #%s", self._channel)

    async def messages(self) -> AsyncIterator[ChatMessage]:
        while self._running:
            try:
                msg = await asyncio.wait_for(self._queue.get(), timeout=1.0)
                yield msg
            except asyncio.TimeoutError:
                continue
            except asyncio.CancelledError:
                break

    async def close(self) -> None:
        self._running = False
        if self._client:
            try:
                await self._client.close()
            except Exception:
                pass
        if self._client_task and not self._client_task.done():
            self._client_task.cancel()
        logger.info("TwitchIO chat source closed")


def build_chat_source(cfg: dict[str, Any]) -> ChatSource:
    """Factory creating the appropriate ChatSource based on configuration and environment."""
    cs_cfg = cfg.get("chat_source", {})
    preferred = cs_cfg.get("preferred", "anonymous_irc")

    if preferred == "twitchio_eventsub":
        token_env = cs_cfg.get("oauth_token_env", "TWITCH_OAUTH_TOKEN")
        token = os.environ.get(token_env)
        if token:
            logger.info("Building TwitchIOEventSubChatSource with auth token")
            return TwitchIOEventSubChatSource(oauth_token=token)
        logger.warning(
            "TwitchIO preferred but %s not set. Gracefully falling back to AnonymousIRCChatSource.",
            token_env,
        )

    logger.info("Building AnonymousIRCChatSource (no credentials required)")
    return AnonymousIRCChatSource()
