"""Playwright locators paired with concise element-identification metadata.

See [doc/locator-metadata.md](../../../../doc/locator-metadata.md) for field
semantics and future MCP-assisted locator repair guidance for the OpenCode
coding agent.
"""

from dataclasses import dataclass

from playwright.sync_api import Locator


@dataclass(frozen=True)
class LocatorSpec:
    """A live Playwright locator with concise hints describing its intended element."""

    locator: Locator
    name: str
    description: str
    element_type: str
    identity: str
