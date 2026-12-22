"""Rendering pipeline and theme management.

Current features:
* Pluggable renderer system supporting multiple backends.
* HTML and PDF rendering via HTMLRenderer
* Optional RenderCV integration for high-quality PDF generation
"""

from hired.base import (
    Renderer,
    RenderingConfig,
    register_renderer,
    get_renderer_registry,
)
from hired.renderers.html import HTMLRenderer

# Optional RenderCV renderer
try:
    from hired.renderers.rendercv import RenderCVRenderer

    RENDERCV_AVAILABLE = True
except ImportError:
    RENDERCV_AVAILABLE = False


# Initialize and register default renderers
def _initialize_default_renderers():
    """Register built-in renderers with the global registry."""
    registry = get_renderer_registry()

    # HTMLRenderer serves both html and pdf; RenderCV only when available
    defaults = {"html": HTMLRenderer, "pdf": HTMLRenderer}
    if RENDERCV_AVAILABLE:
        defaults.update(dict.fromkeys(("pdf-rendercv", "rendercv"), RenderCVRenderer))

    # Fill the gaps only: a renderer the caller registered first stays
    for format_name, renderer_class in defaults.items():
        if not registry.is_registered(format_name):
            registry.register(format_name, renderer_class)


def _get_renderer_for_format(format: str) -> Renderer:
    """Get renderer for specified format from the registry.

    Raises ``ValueError`` if no renderer is registered for ``format``.
    """
    _initialize_default_renderers()
    return get_renderer_registry().get_renderer(format)


# NOTE: do not register renderers at import time to avoid surprising side
# effects. _get_renderer_for_format will lazily initialize the defaults when
# needed (see call above).
