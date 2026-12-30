"""Generate two editions and a late notice. No database or subprocess access."""

import sys
from pathlib import Path

import pymupdf


def form(path: Path, right: bool, footer: str = "01") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with pymupdf.open() as doc:
        page = doc.new_page(width=500, height=520)
        ink = (0.07, 0.18, 0.26)
        page.insert_text(
            (38, 44), "器材周转站     /     回场指引", fontname="china-s", fontsize=20, color=ink
        )
        page.draw_line((38, 65), (462, 65), color=ink, width=1.8)
        for x, label in [(48, "按行办理"), (264, "整组暂停")]:
            page.draw_rect((x, 96, x + 20, 116), color=ink)
            page.insert_text((x + 32, 113), label, fontname="china-s", fontsize=16, color=ink)
        x = 264 if right else 48
        page.draw_polyline(
            [(x + 3, 105), (x + 9, 112), (x + 23, 91)], color=(0.7, 0.18, 0.08), width=3
        )
        page.draw_rect((38, 152, 462, 258), color=ink)
        page.insert_text((50, 181), "器材   /   操作", fontname="china-s", fontsize=14, color=ink)
        page.draw_line((38, 196), (462, 196), color=ink)
        page.insert_text(
            (50, 232),
            "灯架、灯具入库扫码后，可自动恢复可租状态。",
            fontname="china-s",
            fontsize=16,
            color=ink,
        )
        page.insert_text((38, 478), "DEPOT    /    " + footer, fontsize=11, color=ink)
        doc.save(path)


def generate(root: Path) -> None:
    root.mkdir()
    form(root / "甲" / "指引.pdf", False)
    form(root / "乙" / "指引.pdf", True)
    form(root / "丙" / "指引.pdf", False, "02")
    for name, lines in [
        ("补充", ["南仓户外回场灯具须经检测台确认后才恢复可租。", "灯架和室内灯具照旧。"]),
        ("通行", ["绿牌已验，可直接入场。"]),
        ("南门", ["雨天的南门不可直接入场。"]),
        ("场务", ["东区散场交接", "末场结束，收回座号卡。"]),
        ("临时安排", ["东区散场交接", "仅限周六，座号卡暂交服务台。"]),
        ("餐厅", ["取餐时请扫码。"]),
        ("改写", ["露天用的照明设备先验完再出借。"]),
    ]:
        with pymupdf.open() as doc:
            page = doc.new_page(width=500, height=520)
            for i, line in enumerate([name, *lines]):
                page.insert_text((38, 58 + 54 * i), line, fontname="china-s", fontsize=17)
            doc.save(root / f"{name}.pdf")


if __name__ == "__main__":
    generate(Path(sys.argv[1]))
