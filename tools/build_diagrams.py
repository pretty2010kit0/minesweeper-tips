#!/usr/bin/env python3
"""生成《扫雷技巧手记》的全部局部示意图（纯 Python 标准库）。

运行：
    python tools/build_diagrams.py

图形语言：
    底部米白格   已经翻开的数字格；○ 表示已经翻开的空白格
    顶部 W1…Wn  贴着数字的未知墙格，自左向右编号
    红色“雷”    必为雷        青色“✓”  必安全
    黄色“?”     局部仍不能确定 灰色“○” 已翻开或边界（前提条件）
"""

from __future__ import annotations

from dataclasses import dataclass
from html import escape
from pathlib import Path
import sys

try:
    from verify_patterns import Case, forced, layouts
except ImportError:  # 作为 tools 包导入时
    from .verify_patterns import Case, forced, layouts


OUT = Path(__file__).resolve().parent.parent / "diagrams"

CELL, GAP = 60, 8
GRID_TOP = 44
MIN_WIDTH = 360
FONT = "Segoe UI, Microsoft YaHei, PingFang SC, Noto Sans SC, sans-serif"

BG = "#FAF7EF"
INK = "#1C2A39"
MUTED = "#6F6A60"
PAPER = "#FFFCF5"
PAPER_LINE = "#DCD1BD"
OPEN = "#EEE7DA"
OPEN_LINE = "#D8CCB8"

STYLE = {
    "mine": {"fill": "#D95044", "stroke": "#BC3F35", "text": "#FFFFFF"},
    "safe": {"fill": "#128779", "stroke": "#0C6D63", "text": "#FFFFFF"},
    "unknown": {"fill": "#F5BE4F", "stroke": "#DCA536", "text": "#432E08"},
    "open": {"fill": OPEN, "stroke": OPEN_LINE, "text": "#837B6D"},
}
CLUE_COLORS = {
    1: "#2463C4",
    2: "#0E8A5F",
    3: "#D1453C",
    4: "#6B46C1",
    5: "#9A4D1C",
    6: "#007D8A",
    7: "#2B2F3A",
    8: "#6B7280",
}
PRIMARY_LABEL = {"mine": "雷", "safe": "✓", "unknown": "?", "open": "○"}
PRIMARY_SIZE = {"mine": 23, "safe": 27, "unknown": 27, "open": 21}
STATUS_NAMES = {"M": "必为雷", "S": "必安全", "?": "未确定"}
LEGEND = (("mine", "雷=必雷"), ("safe", "✓=必安"), ("unknown", "?=未定"), ("open", "○=已开"))


def tile(x: int, y: int, kind: str, value: int | str | None = None, w_index: str | None = None) -> str:
    """画一个圆角格。kind 为 clue 时 value 是数字，其余 kind 用约定的状态图标。"""
    colors = STYLE.get(kind, {"fill": PAPER, "stroke": PAPER_LINE, "text": CLUE_COLORS.get(value, INK)})
    parts = [
        f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="11" '
        f'fill="{colors["fill"]}" stroke="{colors["stroke"]}" stroke-width="1.5"/>'
    ]
    if w_index:
        parts.append(
            f'<text x="{x + 8}" y="{y + 15}" font-size="10.5" font-weight="700" '
            f'text-anchor="start" fill="{colors["text"]}" opacity="0.72">{escape(w_index)}</text>'
        )
    if kind == "clue":
        parts.append(
            f'<text x="{x + CELL / 2:.0f}" y="{y + 32}" font-size="32" font-weight="800" '
            f'text-anchor="middle" dominant-baseline="central" fill="{colors["text"]}">{escape(str(value))}</text>'
        )
    else:
        # 顶部带 W 编号的格子，主图标略向下，给左上角的编号留白。
        cy = y + (36 if w_index else 31)
        parts.append(
            f'<text x="{x + CELL / 2:.0f}" y="{cy}" font-size="{PRIMARY_SIZE[kind]}" font-weight="700" '
            f'text-anchor="middle" dominant-baseline="central" fill="{colors["text"]}">{PRIMARY_LABEL[kind]}</text>'
        )
    return "".join(parts)


def legend(width: int, cy: int) -> str:
    fs, gap = 12, 16
    total = sum(20 + len(label) * fs for _, label in LEGEND) + gap * (len(LEGEND) - 1)
    x = (width - total) / 2
    parts = ['<g aria-hidden="true">']
    for kind, label in LEGEND:
        c = STYLE[kind]
        parts.append(
            f'<rect x="{x:.1f}" y="{cy - 7:.1f}" width="14" height="14" rx="4" '
            f'fill="{c["fill"]}" stroke="{c["stroke"]}" stroke-width="1"/>'
        )
        parts.append(
            f'<text x="{x + 20:.1f}" y="{cy + 0.5:.1f}" font-size="{fs}" font-weight="600" '
            f'fill="{MUTED}" dominant-baseline="central">{escape(label)}</text>'
        )
        x += 20 + len(label) * fs + gap
    parts.append("</g>")
    return "".join(parts)


def svg_shell(width: int, height: int, title: str, desc: str, header: str, body: str, accent: str = "#F5BE4F") -> str:
    return "\n".join(
        (
            '<?xml version="1.0" encoding="UTF-8"?>',
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc" font-family="{FONT}">',
            f'<title id="title">{escape(title)}</title>',
            f'<desc id="desc">{escape(desc)}</desc>',
            f'<rect x="0.75" y="0.75" width="{width - 1.5}" height="{height - 1.5}" rx="20" fill="{BG}" stroke="#E9E1D2" stroke-width="1.5"/>',
            f'<rect x="{PAD_X}" y="15" width="7" height="7" rx="2" fill="{accent}"/>',
            f'<text x="{PAD_X + 14}" y="21.5" font-size="12.5" font-weight="700" letter-spacing="1" fill="{MUTED}">{escape(header)}</text>',
            body,
            "</svg>",
            "",
        )
    )


PAD_X = 30


@dataclass(frozen=True)
class Pattern:
    file: str
    numbers: tuple[int, ...]
    statuses: str  # 长度 = 数字个数 + 2；字符 S=安全、M=雷、?=未定
    anchors: tuple[int, ...] = ()  # 0 基下标：这些 W 格属于已翻开/边界的已知前提
    header: str = "开放平墙"


PATTERNS = (
    Pattern("pattern-12.svg", (1, 2), "S??M"),
    Pattern("pattern-121.svg", (1, 2, 1), "SMSMS"),
    Pattern("pattern-1221.svg", (1, 2, 2, 1), "SSMMSS"),
    Pattern("pattern-232.svg", (2, 3, 2), "SMMMS"),
    Pattern("pattern-212.svg", (2, 1, 2), "MSMSM"),
    Pattern("pattern-123.svg", (1, 2, 3), "SSMMM"),
    Pattern("pattern-11-anchored.svg", (1, 1), "S??S", (0,), "开放平墙 · W1 已翻开"),
    Pattern("pattern-111-closed.svg", (1, 1, 1), "SSMSS", (0, 4), "两端封口 · 外侧两格已翻开"),
    Pattern("pattern-111-open.svg", (1, 1, 1), "?????"),
    Pattern("pattern-221-closed.svg", (2, 2, 1), "SMMSS", (0, 4), "两端封口 · 外侧两格已翻开"),
    Pattern("pattern-221-open.svg", (2, 2, 1), "?M??S"),
)


def pattern_svg(p: Pattern) -> str:
    cols = len(p.statuses)
    assert cols == len(p.numbers) + 2
    grid_w = cols * CELL + (cols - 1) * GAP
    width = max(MIN_WIDTH, grid_w + 2 * PAD_X)
    x0 = (width - grid_w) / 2
    y_top = GRID_TOP
    y_bottom = GRID_TOP + CELL + GAP
    height = GRID_TOP + (2 * CELL + GAP) + 52

    top_kinds: list[str] = []
    for i, code in enumerate(p.statuses):
        if i in p.anchors:
            kind = "open"
        else:
            kind = {"S": "safe", "M": "mine", "?": "unknown"}[code]
        top_kinds.append(kind)

    cells = []
    for i, kind in enumerate(top_kinds):
        x = x0 + i * (CELL + GAP)
        cells.append(tile(x, y_top, kind, w_index=f"W{i + 1}"))
    bottom = [None, *p.numbers, None]
    for i, value in enumerate(bottom):
        x = x0 + i * (CELL + GAP)
        if value is None:
            cells.append(tile(x, y_bottom, "open"))
        else:
            cells.append(tile(x, y_bottom, "clue", value=value))

    code_text = " ".join(str(n) for n in p.numbers)
    reading = "、".join(
        ("已翻开" if i in p.anchors else {"safe": "必安全", "mine": "必为雷", "unknown": "未确定"}[kind])
        for i, kind in enumerate(top_kinds)
    )
    desc = (
        f"扫雷局部定式数字 {code_text}。{p.header}模型。下方米白格为已翻开的数字，"
        f"上方未知墙格 W1 到 W{cols} 自左向右依次为：{reading}。"
    )
    body = '<g id="tiles">' + "".join(cells) + "</g>" + legend(width, y_bottom + CELL + 27)
    return svg_shell(
        width,
        height,
        f"扫雷定式 {code_text}｜{p.header}",
        desc,
        p.header,
        body,
        accent=next((STYLE[kind]["fill"] for kind in top_kinds if kind != "open"), "#F5BE4F"),
    )


def neighborhood_svg() -> str:
    width = MIN_WIDTH
    grid_w = 3 * CELL + 2 * GAP
    x0 = (width - grid_w) / 2
    height = GRID_TOP + (3 * CELL + 2 * GAP) + 52
    #           安全   安全   雷
    #           安全   数字2  安全
    #           雷     安全   安全
    kinds = ["safe", "safe", "mine", "safe", "clue", "safe", "mine", "safe", "safe"]
    cells = []
    for i, kind in enumerate(kinds):
        row, col = divmod(i, 3)
        x = x0 + col * (CELL + GAP)
        y = GRID_TOP + row * (CELL + GAP)
        cells.append(tile(x, y, kind, value=2 if kind == "clue" else None))
    desc = (
        "扫雷基础规则示意：正中央翻开的数字是 2，围绕它的八个相邻格中恰有两格是雷，"
        "其余六格安全。示意中雷位于右上角和左下角；实际游戏中任何相邻位置都可能。"
    )
    body = '<g id="tiles">' + "".join(cells) + "</g>" + legend(width, GRID_TOP + 3 * CELL + 2 * GAP + 27)
    return svg_shell(
        width,
        height,
        "扫雷规则：数字 2 的八个邻居里恰有两颗雷",
        desc,
        "基础规则 · 数字只统计周围八格",
        body,
        accent="#2463C4",
    )


def main() -> None:
    # 画图前先用枚举器复核每张定式图的结论；图和模型不一致就不写文件。
    for pattern in PATTERNS:
        fixed = tuple((i, 0) for i in pattern.anchors)
        case = Case(pattern.file, pattern.numbers, pattern.statuses, 0, fixed)
        got = forced(layouts(case))
        if got != pattern.statuses:
            raise ValueError(f"{pattern.file}: 图示 {pattern.statuses} 与枚举结果 {got} 不一致")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "rule-neighborhood.svg").write_text(neighborhood_svg(), encoding="utf-8", newline="\n")
    for pattern in PATTERNS:
        (OUT / pattern.file).write_text(pattern_svg(pattern), encoding="utf-8", newline="\n")
    print(f"已写入 {len(PATTERNS) + 1} 张 SVG 到 {OUT}")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
