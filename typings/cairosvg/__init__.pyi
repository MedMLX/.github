"""PNG conversion from SVG bytes used by the asset generator."""

from typing import overload

@overload
def svg2png(bytestring: bytes, *, scale: float = ..., write_to: str) -> None: ...
@overload
def svg2png(bytestring: bytes, *, scale: float = ..., write_to: None = ...) -> bytes: ...
