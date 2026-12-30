"""Create a disposable screening-room Library and verify the installed note CLI."""

import argparse
import json
import subprocess
from pathlib import Path
from typing import Any

import pymupdf


def require(condition: bool) -> None:
    if not condition:
        raise RuntimeError("unexpected note receipt")


def exercise(binary: Path, work: Path) -> dict[str, Any]:
    work.mkdir()
    forms = work / "forms"
    forms.mkdir()
    db = work / "screening.sqlite"
    sources = {
        "入场": "凭纸票从东侧入座。",
        "座位": "手语席前须留出通道。",
        "放映": "闭幕短片结束后可关闭字幕屏。",
        "遥控器": "闭幕短片结束后可关闭字幕屏的按键在第二排。",
        "问答": "仅限周六夜场，短片结束后可关闭的字幕屏须保留至问答结束。",
        "加场": "周日加场，字幕屏须保留至观众全部离场。",
    }
    for name, text in sources.items():
        with pymupdf.open() as pdf:
            page = pdf.new_page(width=530, height=320)
            page.insert_text((34, 56), "社区影厅    /    " + name, fontname="china-s", fontsize=22)
            page.draw_line((34, 79), (496, 79), color=(0.02, 0.4, 0.3), width=2)
            page.insert_text((34, 130), text, fontname="china-s", fontsize=15)
            pdf.save(forms / f"{name}.pdf")

    def call(*args: str, stdin: str = "", code: int = 0) -> dict[str, Any]:
        run = subprocess.run(
            [binary, "--db", db, *args, "--json"],
            input=stdin,
            text=True,
            capture_output=True,
            timeout=30,
        )
        require(run.returncode == code and bool(run.stdout.strip()))
        require("交接意见" not in run.stdout + run.stderr)
        return json.loads(run.stdout.splitlines()[-1])

    def ingest(name: str) -> None:
        call("ingest", str(forms / f"{name}.pdf"))

    for name in ("入场", "座位", "放映", "遥控器"):
        ingest(name)
    hits = [
        hit
        for term, name in (("纸票", "入场"), ("手语", "座位"), ("闭幕", "放映"))
        for hit in call("revisit", "--all-active", "--literal", term)["hits"]
        if hit["name"] == name + ".pdf"
    ]
    require([h["text"] for h in hits] == list(sources.values())[:3])
    a, b, c = [h["note"] for h in hits]
    text = "\n\n".join(("交接意见：夜场照旧，散场前再核一次。", a, b, c))
    broken = text.replace(b, b[:-14])
    altered = text.replace("须留出通道", "可以堆放纸箱")
    for filename, note in (("note", text), ("broken", broken), ("edited", altered)):
        (work / f"{filename}.txt").write_text(note, encoding="utf-8")

    def read(note: str, *scope: str, code: int = 0) -> dict[str, Any]:
        result = call(
            "revisit", *(scope or ("--all-active",)), "--note", "-", stdin=note, code=code
        )
        require(result["schema_version"] == "mke.note.v1" and result["total"] == 3)
        return result

    before = read(text)
    ingest("问答")
    after = read(text)
    last = after["items"][2]
    require(all(i["available"] == 0 for i in after["items"][:2]))
    require(before["items"][2]["available"] == 1 and last["available"] == 2)
    candidate = last["candidates"][1]
    require(candidate["name"] == "问答.pdf" and not candidate["query_hit"])
    require(candidate["quotation"]["text"] == sources["问答"])
    strict = call("revisit", "--all-active", "--reference", "-", stdin=c)
    require(strict["candidates"][1]["evidence"] == candidate["evidence"])
    require(strict["scope"]["snapshot"] == last["snapshot"])
    damaged = read(broken, code=3)
    require(damaged["resolved"] == 2 and damaged["items"][2] == last)
    mismatch = read(altered, code=3)["items"][1]
    require(mismatch["presentation"] == "mismatch" and mismatch["citation"] == hits[1])
    scope = [
        arg for hit in (hits[0], hits[2]) for arg in ("--source-id", hit["evidence"]["source_id"])
    ]
    narrow = read(text, *scope, code=3)
    require(narrow["items"][1]["status"] == "unavailable")
    require(narrow["scope"]["scanned"] == 2 and narrow["items"][2]["available"] == 0)
    require("座位.pdf" not in str(narrow) and "问答.pdf" not in str(narrow))
    return dict(
        status="passed",
        resolved=after["resolved"],
        broken_resolved=damaged["resolved"],
        candidate_position=[3, 2],
        query_hit=candidate["query_hit"],
        restricted_scanned=narrow["scope"]["scanned"],
        strict_matches=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mke-bin", type=Path, required=True)
    parser.add_argument("--work-dir", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(exercise(args.mke_bin.resolve(strict=True), args.work_dir.resolve())))
