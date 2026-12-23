#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"
REPO_URL="${REPO_URL:-https://jumping8.github.io/}"; mkdir -p debs
command -v apt-ftparchive >/dev/null 2>&1 || { echo "缺少 apt-ftparchive"; exit 1; }
DEBS_ABS="$ROOT/debs"
if apt-ftparchive packages "$DEBS_ABS" >/dev/null 2>&1; then
  apt-ftparchive packages "$DEBS_ABS" | sed "s#^Filename: .*/#Filename: debs/#" > Packages
else
  SCAN="$(mktemp -d)/debs"; mkdir -p "$SCAN"; cp -f "$DEBS_ABS"/*.deb "$SCAN"/ 2>/dev/null || true
  apt-ftparchive packages "$SCAN" | sed "s#^Filename: .*/#Filename: debs/#" > Packages
fi
# 注意：脚本开启了 set -e，可选的 override 步骤必须用 if 包裹，
# 否则没有 overrides.json 时 [ -f ] 返回 1 会让整个脚本提前退出，
# 导致 Packages.gz / Release 停留在旧状态，源刷新时报哈希不匹配。
if [ -f overrides.json ] && command -v python3 >/dev/null 2>&1; then
  python3 scripts/apply-overrides.py || echo "(override 应用跳过)"
fi
# 按作者归类：本源自创 / 其他插件备份
if command -v python3 >/dev/null 2>&1; then
  python3 scripts/apply-sections.py || echo "(分类应用跳过)"
fi
# 本源自创插件追加付费 Pro 联系信息（排除微信、xiaoai）
if command -v python3 >/dev/null 2>&1; then
  python3 scripts/apply-pro-contact.py || echo "(联系信息应用跳过)"
fi
# 先清掉所有旧的压缩索引：任何“存在但没写进 Release 哈希”的索引文件
# 都会被 Sileo 优先选中，校验失败后整个源变空（分类刷不出来）。
rm -f Packages.gz Packages.bz2 Packages.xz Packages.lzma Packages.zst
# gzip / bzip2 必须紧跟 Packages 生成之后，且要确保产物是最新的
gzip -9 -c Packages > Packages.gz
if command -v bzip2 >/dev/null 2>&1; then
  bzip2 -9 -c Packages > Packages.bz2
fi
INDEX_FILES="Packages Packages.gz"
if [ -f Packages.bz2 ]; then INDEX_FILES="$INDEX_FILES Packages.bz2"; fi
gen_hashes(){ local alg="$1"; shift; local f; for f in "$@"; do [ -f "$f" ] || continue;
  local size; size=$(wc -c < "$f" | tr -d ' '); local h;
  case "$alg" in md5) h=$(md5sum "$f"|awk '{print $1}');; sha256) h=$(sha256sum "$f"|awk '{print $1}');; esac
  printf ' %s  %s %s\n' "$h" "$size" "$f"; done; }
{ echo "Origin: 爱8源"; echo "Label: 爱8源"; echo "Suite: stable"; echo "Version: 1.0";
  echo "Date: $(LC_ALL=C date -u '+%a, %d %b %Y %H:%M:%S UTC')";
  echo "Codename: ios"; echo "Architectures: iphoneos-arm64 iphoneos-arm64e"; echo "Components: main";
  echo "Description: 爱8源"; echo "Support: $REPO_URL";
  # Icon 必须写绝对地址：Sileo/Zebra 只认 Release 里的 Icon 行，不会自己去找 CydiaIcon.png
  echo "Icon: ${REPO_URL%/}/CydiaIcon.png";
  echo "MD5Sum:"; gen_hashes md5 $INDEX_FILES; echo "SHA256:"; gen_hashes sha256 $INDEX_FILES; } > Release
echo "索引完成: $(grep -c '^Package:' Packages) 个包"