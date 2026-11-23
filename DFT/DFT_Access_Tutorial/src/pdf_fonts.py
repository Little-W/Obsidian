"""Prepare embedded TrueType subsets for Chinese tutorial PDFs.

The CJK source fonts remain on the local system. Subsets retain the original
copyright, license and attribution name records and use a distinct family name.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import os
import string

import fontTools
from fontTools import subset
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont


SOURCES = {
    "regular": Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
    "bold": Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"),
}
MONO = Path("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf")
EXTRA_TEXT = (
    string.printable
    + "目录正文参考文献图表附录教程测试协议边界扫描访问控制第页共"
    + "上一章下一章返回学习目标本章示例练习答案中文英文数字年月日"
    + "，。；：？！、（）【】《》“”‘’·…→←↑↓≤≥≠±×÷−–—√∞"
)
CONVERSION_VERSION = "dft-cjk-cff-glyf-1"


def _file_digest(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _convert_font(source_path: Path, destination: Path, codepoints: set[int],
                  style: str, cache_key: str) -> dict:
    source = TTFont(str(source_path), fontNumber=2, lazy=False)
    try:
        source_names = deepcopy(source["name"])
        original_cmap = source.getBestCmap()
        available = codepoints.intersection(original_cmap)
        missing = sorted(codepoints.difference(original_cmap))
        missing = [codepoint for codepoint in missing
                   if not chr(codepoint).isspace() and codepoint >= 32]

        options = subset.Options()
        options.layout_features = []
        options.hinting = False
        options.desubroutinize = True
        options.recalc_timestamp = False
        options.notdef_glyph = True
        options.notdef_outline = True
        subsetter = subset.Subsetter(options=options)
        subsetter.populate(unicodes=available)
        subsetter.subset(source)

        glyph_order = source.getGlyphOrder()
        glyph_set = source.getGlyphSet()
        glyphs = {}
        for glyph_name in glyph_order:
            pen = TTGlyphPen(glyph_set)
            converter = Cu2QuPen(pen, max_err=1.0, reverse_direction=True)
            glyph_set[glyph_name].draw(converter)
            glyphs[glyph_name] = pen.glyph()

        builder = FontBuilder(source["head"].unitsPerEm, isTTF=True)
        builder.setupGlyphOrder(glyph_order)
        builder.setupCharacterMap(source.getBestCmap())
        builder.setupGlyf(glyphs)
        builder.setupHorizontalMetrics({name: source["hmtx"].metrics[name]
                                        for name in glyph_order})
        builder.setupHorizontalHeader(
            ascent=source["hhea"].ascent,
            descent=source["hhea"].descent,
            lineGap=source["hhea"].lineGap,
        )
        os2 = source["OS/2"]
        builder.setupOS2(
            usWeightClass=os2.usWeightClass,
            usWidthClass=os2.usWidthClass,
            fsType=os2.fsType,
            fsSelection=os2.fsSelection,
            sTypoAscender=os2.sTypoAscender,
            sTypoDescender=os2.sTypoDescender,
            sTypoLineGap=os2.sTypoLineGap,
            usWinAscent=os2.usWinAscent,
            usWinDescent=os2.usWinDescent,
            sxHeight=getattr(os2, "sxHeight", 0),
            sCapHeight=getattr(os2, "sCapHeight", 0),
        )
        builder.setupPost(
            italicAngle=source["post"].italicAngle,
            underlinePosition=source["post"].underlinePosition,
            underlineThickness=source["post"].underlineThickness,
            isFixedPitch=source["post"].isFixedPitch,
        )
        builder.setupHead(macStyle=source["head"].macStyle)

        family = "DFT Tutorial CJK"
        style_name = "Bold" if style == "bold" else "Regular"
        names = {
            1: family,
            2: style_name,
            3: f"DFT Tutorial CJK {style_name} {cache_key}",
            4: f"{family} {style_name}",
            6: f"DFTTutorialCJK-{style_name}-{cache_key[:12]}",
            16: family,
            17: style_name,
        }
        builder.font["name"] = source_names
        name_table = builder.font["name"]
        for record in list(name_table.names):
            if record.nameID in names:
                name_table.setName(names[record.nameID], record.nameID,
                                   record.platformID, record.platEncID, record.langID)
        for name_id, value in names.items():
            name_table.setName(value, name_id, 3, 1, 0x409)

        temporary = destination.with_name(f".{destination.name}.{os.getpid()}.tmp")
        try:
            builder.save(str(temporary))
            with TTFont(str(temporary)) as verified:
                assert "glyf" in verified and "CFF " not in verified
                assert available.issubset(verified.getBestCmap())
                for name_id in (0, 13, 14):
                    assert verified["name"].getDebugName(name_id) == source_names.getDebugName(name_id)
            temporary.replace(destination)
        finally:
            temporary.unlink(missing_ok=True)
        return {"glyphs": len(glyph_order), "characters": len(available),
                "missing_codepoints": missing}
    finally:
        source.close()


def prepare_fonts(text: str, cache_dir: Path) -> dict:
    """Return regular, bold, and mono TrueType paths for the supplied text.

    The cache key includes the character set, source font contents and metadata,
    fontTools version, selected Simplified Chinese face, and conversion version.
    """
    cache_dir = Path(cache_dir).resolve()
    cache_dir.mkdir(parents=True, exist_ok=True)
    codepoints = {ord(character) for character in text + EXTRA_TEXT}
    sources = {}
    for style, path in SOURCES.items():
        info = path.stat()
        sources[style] = {"path": str(path), "size": info.st_size,
                          "mtime_ns": info.st_mtime_ns, "sha256": _file_digest(path),
                          "face": 2}
    fingerprint = {"characters": sorted(codepoints), "sources": sources,
                   "converter": CONVERSION_VERSION, "fontTools": fontTools.__version__}
    cache_key = sha256(json.dumps(fingerprint, sort_keys=True).encode("utf-8")).hexdigest()
    paths = {style: cache_dir / f"dft_cjk_{style}_{cache_key[:20]}.ttf"
             for style in SOURCES}
    metadata_path = cache_dir / f"dft_cjk_{cache_key[:20]}.json"
    if all(path.is_file() and path.stat().st_size > 0 for path in paths.values()) and metadata_path.is_file():
        metadata = json.loads(metadata_path.read_text())
        if metadata.get("cache_key") == cache_key:
            return {**{style: str(path) for style, path in paths.items()}, "mono": str(MONO)}

    generated = {}
    for style, path in paths.items():
        generated[style] = _convert_font(SOURCES[style], path, codepoints, style, cache_key)
    metadata = {"cache_key": cache_key, "inputs": fingerprint, "fonts": generated}
    metadata_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n")
    if not MONO.is_file():
        raise FileNotFoundError(MONO)
    return {**{style: str(path) for style, path in paths.items()}, "mono": str(MONO)}
