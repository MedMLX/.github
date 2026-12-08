from collections.abc import Callable

from _glyph_pen import GlyphPen

class SVGPathPen(GlyphPen):
    def __init__(self, glyphSet: None, ntos: Callable[[float], str] = ...) -> None: ...
    def getCommands(self) -> str: ...
