#!/usr/bin/env python3
"""按作者把 Packages 里的包归入两个分类。

规则：Author / Maintainer 中任意一个作者名去掉邮箱后为 jumping 或 jumping8
（不区分大小写）的包归入「本源自创」，其余归入「其他插件备份」。
分类写入 Packages 的 Section 字段，sections.json 负责在客户端展示这两个分类。
"""

import re

ORIGINAL_SECTION = "本源自创"
BACKUP_SECTION = "其他插件备份"
OWNERS = {"jumping", "jumping8"}


def normalize_people(value):
    """逐个取出作者名，去掉 <email>，统一小写。"""
    if not value:
        return []
    names = re.sub(r"<[^>]*>", "", value).split(",")
    return [name.strip().lower() for name in names if name.strip()]


def is_original(block):
    fields = {}
    for line in block.split("\n"):
        if not line or line.startswith(" "):
            continue
        key, sep, value = line.partition(":")
        if sep and key not in fields:
            fields[key] = value.strip()
    return any(
        name in OWNERS
        for key in ("Author", "Maintainer")
        for name in normalize_people(fields.get(key))
    )


def main():
    with open("Packages", encoding="utf-8") as f:
        text = f.read()

    changed = 0
    out = []
    for block in text.split("\n\n"):
        if not block.strip():
            out.append(block)
            continue

        section = ORIGINAL_SECTION if is_original(block) else BACKUP_SECTION
        lines = block.split("\n")
        replaced = False
        result = []
        for line in lines:
            if line.startswith("Section:"):
                if not replaced:
                    result.append("Section: " + section)
                    replaced = True
                    if line.strip() != "Section: " + section:
                        changed += 1
            else:
                result.append(line)
        if not replaced:
            # 没有 Section 字段时插到 Package 行后面
            for i, line in enumerate(result):
                if line.startswith("Package:"):
                    result.insert(i + 1, "Section: " + section)
                    changed += 1
                    break
        out.append("\n".join(result))

    with open("Packages", "w", encoding="utf-8") as f:
        f.write("\n\n".join(out))
    print("sections applied, changed:", changed)


if __name__ == "__main__":
    main()
