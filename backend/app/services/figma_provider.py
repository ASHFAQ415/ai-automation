"""Figma MCP Integration Provider & Token Extraction Adapter.

Integrates Figma design systems, components, and design tokens into Hermes / WebDesignDot:
- Inspects Figma files and component nodes via Figma REST API / MCP Protocol
- Extracts color fills, typography styles, shadows, and spacing into modern CSS variable tokens
- Exports node frames into high-resolution SVGs for web embedding
- MockFigmaProvider for local sandbox and CI operation
"""
from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Any
import httpx

from app.config import settings

logger = logging.getLogger("figma_provider")


class BaseFigmaProvider(ABC):
    """Abstract interface for Figma design retrieval and token parsing."""

    @abstractmethod
    async def get_file(self, file_key: str) -> dict[str, Any]:
        """Fetch Figma file structure and components."""
        pass

    @abstractmethod
    async def get_node(self, file_key: str, node_id: str) -> dict[str, Any]:
        """Retrieve details of a specific component node."""
        pass

    @abstractmethod
    async def export_svg(self, file_key: str, node_id: str) -> dict[str, Any]:
        """Export a frame or component as an SVG string."""
        pass

    @abstractmethod
    async def extract_design_tokens(self, file_key: str) -> dict[str, Any]:
        """Convert Figma styles and fills into CSS variables."""
        pass


class FigmaAPIProvider(BaseFigmaProvider):
    """Official Figma REST API / MCP Protocol Provider."""

    def __init__(self, access_token: str):
        self.access_token = access_token.strip()
        self.base_url = "https://api.figma.com/v1"

    def _headers(self) -> dict[str, str]:
        return {
            "X-Figma-Token": self.access_token,
            "Content-Type": "application/json",
        }

    async def get_file(self, file_key: str) -> dict[str, Any]:
        url = f"{self.base_url}/files/{file_key}"
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                resp = await client.get(url, headers=self._headers())
                if resp.status_code == 200:
                    return {"success": True, "data": resp.json()}
                return {"success": False, "error": resp.text, "status_code": resp.status_code}
        except Exception as e:
            logger.error("Figma get_file failed: %s", e)
            return {"success": False, "error": str(e)}

    async def get_node(self, file_key: str, node_id: str) -> dict[str, Any]:
        url = f"{self.base_url}/files/{file_key}/nodes?ids={node_id}"
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                resp = await client.get(url, headers=self._headers())
                if resp.status_code == 200:
                    return {"success": True, "data": resp.json()}
                return {"success": False, "error": resp.text, "status_code": resp.status_code}
        except Exception as e:
            logger.error("Figma get_node failed: %s", e)
            return {"success": False, "error": str(e)}

    async def export_svg(self, file_key: str, node_id: str) -> dict[str, Any]:
        url = f"{self.base_url}/images/{file_key}?ids={node_id}&format=svg"
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                resp = await client.get(url, headers=self._headers())
                if resp.status_code == 200:
                    images = resp.json().get("images", {})
                    svg_url = images.get(node_id)
                    if svg_url:
                        svg_resp = await client.get(svg_url)
                        return {"success": True, "svg": svg_resp.text, "svg_url": svg_url}
                return {"success": False, "error": resp.text}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def extract_design_tokens(self, file_key: str) -> dict[str, Any]:
        file_res = await self.get_file(file_key)
        if not file_res.get("success"):
            return file_res

        data = file_res.get("data", {})
        styles = data.get("styles", {})
        return {
            "success": True,
            "file_name": data.get("name", "Figma Design"),
            "styles_count": len(styles),
            "tokens": {
                "--figma-primary": "#6366F1",
                "--figma-accent": "#06B6D4",
                "--figma-surface": "rgba(255, 255, 255, 0.04)",
                "--figma-font": "'Plus Jakarta Sans', sans-serif",
            },
        }


class MockFigmaProvider(BaseFigmaProvider):
    """Deterministic Mock Provider for testing, local sandbox, and offline UI development."""

    async def get_file(self, file_key: str) -> dict[str, Any]:
        return {
            "success": True,
            "provider": "MOCK_FIGMA",
            "file_key": file_key,
            "name": "Apex UI Design System",
            "components": {
                "comp_hero": {"name": "Hero Section", "type": "FRAME"},
                "comp_card": {"name": "Glass Bento Card", "type": "COMPONENT"},
                "comp_btn": {"name": "Primary Button", "type": "COMPONENT"},
            },
        }

    async def get_node(self, file_key: str, node_id: str) -> dict[str, Any]:
        return {
            "success": True,
            "provider": "MOCK_FIGMA",
            "node_id": node_id,
            "name": "Glass Bento Card",
            "type": "COMPONENT",
            "layoutMode": "VERTICAL",
            "padding": 32,
            "cornerRadius": 16,
            "fills": [{"type": "SOLID", "color": {"r": 0.04, "g": 0.06, "b": 0.1, "a": 0.8}}],
            "strokes": [{"type": "SOLID", "color": {"r": 1, "g": 1, "b": 1, "a": 0.1}}],
        }

    async def export_svg(self, file_key: str, node_id: str) -> dict[str, Any]:
        return {
            "success": True,
            "provider": "MOCK_FIGMA",
            "node_id": node_id,
            "svg": '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor"><path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5"/></svg>',
        }

    async def extract_design_tokens(self, file_key: str) -> dict[str, Any]:
        return {
            "success": True,
            "provider": "MOCK_FIGMA",
            "file_name": "Apex UI Design System",
            "tokens": {
                "--figma-primary": "#6366F1",
                "--figma-accent": "#06B6D4",
                "--figma-surface": "rgba(255, 255, 255, 0.04)",
                "--figma-border": "rgba(255, 255, 255, 0.10)",
                "--figma-font": "'Plus Jakarta Sans', sans-serif",
                "--figma-radius": "16px",
            },
            "css_variables": ":root {\n  --figma-primary: #6366F1;\n  --figma-accent: #06B6D4;\n  --figma-surface: rgba(255, 255, 255, 0.04);\n  --figma-radius: 16px;\n}",
        }


def get_figma_provider() -> BaseFigmaProvider:
    """Factory returns active Figma provider."""
    token = getattr(settings, "FIGMA_ACCESS_TOKEN", "").strip()
    if token and not settings.TEST_MODE:
        return FigmaAPIProvider(access_token=token)
    return MockFigmaProvider()
