#!/usr/bin/env python3
"""为「本源自创」下除微信、xiaoai 两个插件外的描述追加付费 Pro 联系信息。

幂等：已包含该句时不会重复添加。
"""

from pathlib import Path

ORIGINAL_SECTION = "本源自创"
CONTACT_LINE = "付费pro版联系qq：2029813773"


def fields_of(block):
    fields = {}
    for line in block.split("\n"):
        if not line or line.startswith(" "):
            continue
        key, sep, value = line.partition(":")
        if sep and key not in fields:
            fields[key] = value.strip()
    return fields


def excluded(fields):
    name = fields.get("Name", "").strip()
    pkg = fields.get("Package", "").strip().lower()
    return (
        name.startswith("微信")
        or name.lower().startswith("xiaoai")
        or "wxcallmute" in pkg
        or "xiaoai" in pkg
    )


def main():
    path = Path("Packages")
    text = path.read_text(encoding="utf-8")
    changed = 0
    out = []
    for block in text.split("\n\n"):
        if not block.strip():
            out.append(block)
            continue
        fields = fields_of(block)
        if fields.get("Section") != ORIGINAL_SECTION or excluded(fields):
            out.append(block)
            continue
        lines = block.split("\n")
        if any(CONTACT_LINE in line for line in lines):
            out.append(block)
            continue
        # Description 的首行是 Description: ...，续行以单个空格开头
        desc_idx = next((i for i, line in enumerate(lines) if line.startswith("Description:")), None)
        if desc_idx is None:
            out.append(block)
            continue
        insert_at = desc_idx + 1
        while insert_at < len(lines) and lines[insert_at].startswith(" "):
            insert_at += 1
        lines.insert(insert_at, " " + CONTACT_LINE)
        changed += 1
        out.append("\n".join(lines))
    path.write_text("\n\n".join(out), encoding="utf-8")
    print("pro contact appended:", changed)


if __name__ == "__main__":
    main()
