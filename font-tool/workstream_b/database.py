"""
FontSense workstream_b — SQLite 初始化与种子数据。

合并到主项目时：保留 `seed_db()` 与 `font_tags` 的写入约定即可。
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional

_DATA_DIR = Path(__file__).resolve().parent / "data"
SEED_JSON = _DATA_DIR / "seed_data.json"
DB_PATH = _DATA_DIR / "fonts.db"

# 任务 3：中文字体在 mood_tags 之外，按大类补充中文标签（与英文标签表并存）
CHINESE_TAG_BUNDLES = {
    "heiti": ["现代", "清晰", "中性"],
    "song": ["优雅", "古典", "正式"],
    "kai": ["书法", "传统", "温暖"],
    "display": ["创意", "个性", "装饰"],
}


def _is_chinese_font(font: Dict[str, Any]) -> bool:
    name = font.get("font_name") or ""
    fid = (font.get("font_id") or "").lower()
    if any("\u4e00" <= c <= "\u9fff" for c in name):
        return True
    for s in ("-sc", "noto-sans-sc", "noto-serif-sc", "noto-sans-mono-sc"):
        if s in fid:
            return True
    chinese_ids = {
        "alibaba-puhuiti",
        "wqy-microhei",
        "lxgwwenkai",
        "sarasa-gothic",
        "zcool-gaoduanhei",
        "zcool-kuaileti",
        "zcool-wenyi",
        "hanyi-qhei",
        "hanyi-wensong",
        "founder-heiti",
        "founder-shusong",
        "founder-kaiti",
        "pangmen-title",
        "youshe-title",
    }
    return fid in chinese_ids


def _chinese_tag_kind(font: Dict[str, Any]) -> Optional[str]:
    if not _is_chinese_font(font):
        return None
    name = font.get("font_name") or ""
    fid = font.get("font_id") or ""
    cls = font.get("classification") or ""

    if cls == "display" or any(
        k in name for k in ("高端黑", "快乐体", "文艺体", "标题体", "庞门", "优设")
    ):
        return "display"
    if "楷" in name or "文楷" in name or "kaiti" in fid.lower():
        return "kai"
    if (
        "宋" in name
        or "书宋" in name
        or "serif-sc" in fid.lower()
        or "shusong" in fid.lower()
        or "wensong" in fid.lower()
    ):
        return "song"
    if (
        ("黑" in name and "楷" not in name)
        or "微米黑" in name
        or "旗黑" in name
        or "普惠" in name
        or "sans-sc" in fid.lower()
        or "hei" in fid.lower()
        or "更纱" in name
        or fid == "sarasa-gothic"
    ):
        return "heiti"
    if cls == "serif":
        return "song"
    if cls == "handwriting":
        return "display"
    return "heiti"


def init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS fonts (
            font_id TEXT PRIMARY KEY,
            font_name TEXT NOT NULL,
            classification TEXT,
            designer TEXT,
            foundry TEXT,
            year TEXT,
            license TEXT,
            source_url TEXT,
            description TEXT,
            spirit TEXT,
            usage_advice TEXT,
            mood_tags TEXT,
            suitable_for TEXT,
            not_suitable_for TEXT,
            similar_fonts TEXT,
            pairing_suggestions TEXT
        );
        CREATE TABLE IF NOT EXISTS font_tags (
            font_id TEXT NOT NULL,
            tag TEXT NOT NULL,
            PRIMARY KEY (font_id, tag),
            FOREIGN KEY (font_id) REFERENCES fonts(font_id)
        );
        CREATE INDEX IF NOT EXISTS idx_font_tags_tag ON font_tags(tag);
        """
    )


def seed_db(conn: Optional[sqlite3.Connection] = None) -> None:
    """
    从 data/seed_data.json 写入 fonts 与 font_tags。
    对中文字体：在 mood_tags 基础上追加黑体/宋体/楷体/展示类的中文分类标签（去重）。
    """
    owns_conn = conn is None
    if owns_conn:
        _DATA_DIR.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(DB_PATH)

    try:
        init_schema(conn)
        conn.execute("DELETE FROM font_tags")
        conn.execute("DELETE FROM fonts")

        fonts: List[Dict[str, Any]] = json.loads(
            SEED_JSON.read_text(encoding="utf-8")
        )

        insert_font = """
            INSERT INTO fonts (
                font_id, font_name, classification, designer, foundry, year,
                license, source_url, description, spirit, usage_advice,
                mood_tags, suitable_for, not_suitable_for, similar_fonts,
                pairing_suggestions
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """

        for f in fonts:
            fid = f["font_id"]
            conn.execute(
                insert_font,
                (
                    fid,
                    f["font_name"],
                    f.get("classification"),
                    f.get("designer"),
                    f.get("foundry"),
                    f.get("year"),
                    f.get("license"),
                    f.get("source_url"),
                    f.get("description"),
                    f.get("spirit"),
                    f.get("usage_advice"),
                    json.dumps(f.get("mood_tags") or [], ensure_ascii=False),
                    json.dumps(f.get("suitable_for") or [], ensure_ascii=False),
                    json.dumps(f.get("not_suitable_for") or [], ensure_ascii=False),
                    json.dumps(f.get("similar_fonts") or [], ensure_ascii=False),
                    json.dumps(f.get("pairing_suggestions") or [], ensure_ascii=False),
                ),
            )

            seen_tags = set()
            for tag in f.get("mood_tags") or []:
                t = (tag or "").strip()
                if t and t not in seen_tags:
                    seen_tags.add(t)
                    conn.execute(
                        "INSERT INTO font_tags (font_id, tag) VALUES (?,?)",
                        (fid, t),
                    )

            kind = _chinese_tag_kind(f)
            if kind:
                for tag in CHINESE_TAG_BUNDLES.get(kind, []):
                    if tag not in seen_tags:
                        seen_tags.add(tag)
                        conn.execute(
                            "INSERT INTO font_tags (font_id, tag) VALUES (?,?)",
                            (fid, tag),
                        )

        conn.commit()
    finally:
        if owns_conn:
            conn.close()


def init_db() -> None:
    """确保 DB 文件与表结构存在（不写入数据）。"""
    _DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    try:
        init_schema(conn)
        conn.commit()
    finally:
        conn.close()


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _parse_json_field(val: str | None) -> list:
    if not val:
        return []
    try:
        return json.loads(val)
    except (json.JSONDecodeError, TypeError):
        return []


def get_font(font_id: str) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM fonts WHERE font_id = ?", (font_id,)).fetchone()
        if not row:
            return None
        d = dict(row)
        for field in ("mood_tags", "suitable_for", "not_suitable_for", "similar_fonts", "pairing_suggestions"):
            d[field] = _parse_json_field(d.get(field))
        return d
    finally:
        conn.close()


def search_fonts(query: str) -> List[Dict[str, Any]]:
    conn = get_connection()
    try:
        like = f"%{query}%"
        rows = conn.execute(
            "SELECT font_id, font_name, classification FROM fonts "
            "WHERE font_id LIKE ? OR font_name LIKE ? OR designer LIKE ? LIMIT 20",
            (like, like, like),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_all_fonts_with_tags() -> List[Dict[str, Any]]:
    conn = get_connection()
    try:
        rows = conn.execute("SELECT * FROM fonts").fetchall()
        result = []
        for row in rows:
            d = dict(row)
            for field in ("mood_tags", "suitable_for", "not_suitable_for", "similar_fonts", "pairing_suggestions"):
                d[field] = _parse_json_field(d.get(field))
            result.append(d)
        return result
    finally:
        conn.close()


if __name__ == "__main__":
    seed_db()
    print("Seeded", DB_PATH)
