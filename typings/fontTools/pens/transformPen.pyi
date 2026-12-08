from _glyph_pen import GlyphPen

class TransformPen(GlyphPen):
    def __init__(
        self, outPen: GlyphPen, transformation: tuple[float, float, float, float, float, float]
    ) -> None: ...
