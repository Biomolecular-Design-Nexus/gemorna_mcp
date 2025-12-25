"""
Shared library for GEMORNA MCP scripts.

This module contains common functions extracted from the original GEMORNA repo
to minimize dependencies and provide a clean interface for MCP tools.
"""

from .io import *
from .utils import *

__version__ = "1.0.0"
__all__ = ["io", "utils"]