#!/usr/bin/env python3
"""
文件自动分类整理工具
自动扫描指定目录（如桌面），按文件类型分类到不同文件夹中。
"""

import os
import sys
import shutil
import argparse
import platform
from pathlib import Path
from datetime import datetime

CATEGORY_MAP = {
    "图片": {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".webp", ".ico", ".tiff", ".tif", ".heic", ".raw"},
    "文档": {".pdf", ".doc", ".docx", ".txt", ".rtf", ".odt", ".xls", ".xlsx", ".csv", ".ppt", ".pptx", ".pages", ".numbers", ".key"},
    "视频": {".mp4", ".avi", ".mkv", ".mov", ".wmv", ".flv", ".webm", ".m4v", ".mpg", ".mpeg"},
    "音乐": {".mp3", ".wav", ".flac", ".aac", ".ogg", ".wma", ".m4a", ".opus"},
    "压缩包": {".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz", ".tgz"},
    "程序": {".exe", ".msi", ".dmg", ".app", ".deb", ".rpm", ".appimage", ".snap"},
    "代码": {".py", ".js", ".ts", ".java", ".c", ".cpp", ".h", ".go", ".rs", ".rb", ".php", ".swift", ".kt", ".html", ".css", ".json", ".xml", ".yaml", ".yml", ".toml", ".sql", ".sh", ".bat"},
    "字体": {".ttf", ".otf", ".woff", ".woff2", ".eot"},
    "3D模型": {".obj", ".fbx", ".stl", ".blend", ".3ds"},
    "数据库": {".db", ".sqlite", ".sqlite3", ".mdb"},
    "虚拟机": {".iso", ".img", ".vmdk", ".vdi", ".ova"},
}


def get_desktop_path() -> Path:
    system = platform.system()
    if system == "Windows":
        return Path(os.path.join(os.environ.get("USERPROFILE", ""), "Desktop"))
    elif system == "Darwin":
        return Path.home() / "Desktop"
    else:
        return Path.home() / "Desktop"


def get_category(ext: str) -> str:
    ext = ext.lower()
    for category, extensions in CATEGORY_MAP.items():
        if ext in extensions:
            return category
    return "其他"


def scan_directory(target_dir: Path) -> dict[str, list[Path]]:
    categorized: dict[str, list[Path]] = {}
    for item in target_dir.iterdir():
        if item.is_file() and not item.name.startswith("."):
            category = get_category(item.suffix)
            categorized.setdefault(category, []).append(item)
    return categorized


def organize_files(target_dir: Path, dry_run: bool = False, copy_mode: bool = False) -> dict[str, int]:
    if not target_dir.exists():
        print(f"错误: 目录不存在 - {target_dir}")
        sys.exit(1)
    if not target_dir.is_dir():
        print(f"错误: 路径不是目录 - {target_dir}")
        sys.exit(1)

    categorized = scan_directory(target_dir)
    if not categorized:
        print("该目录下没有需要整理的文件。")
        return {}

    stats: dict[str, int] = {}

    for category, files in sorted(categorized.items()):
        category_dir = target_dir / category
        stats[category] = len(files)

        if dry_run:
            print(f"\n📁 {category}/ ({len(files)} 个文件)")
            for f in files:
                print(f"   ← {f.name}")
            continue

        category_dir.mkdir(exist_ok=True)

        for f in files:
            dest = category_dir / f.name
            if dest.exists():
                stem = f.stem
                suffix = f.suffix
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                dest = category_dir / f"{stem}_{timestamp}{suffix}"

            if copy_mode:
                shutil.copy2(f, dest)
                print(f"  复制: {f.name} → {category}/{dest.name}")
            else:
                shutil.move(str(f), str(dest))
                print(f"  移动: {f.name} → {category}/{dest.name}")

    return stats


def print_summary(stats: dict[str, int], dry_run: bool):
    if not stats:
        return
    total = sum(stats.values())
    mode = "预览" if dry_run else "完成"
    print(f"\n{'='*40}")
    print(f"整理{mode}! 共 {total} 个文件，分为 {len(stats)} 类:")
    for cat, count in sorted(stats.items(), key=lambda x: -x[1]):
        print(f"  {cat}: {count} 个文件")
    print(f"{'='*40}")


def add_custom_rule(ext: str, category: str):
    ext = ext.lower()
    if not ext.startswith("."):
        ext = "." + ext
    CATEGORY_MAP.setdefault(category, set()).add(ext)
    print(f"已添加规则: {ext} → {category}")


def main():
    parser = argparse.ArgumentParser(
        description="文件自动分类整理工具 - 帮你管理电脑空间",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  %(prog)s                          整理桌面文件
  %(prog)s -d ~/Downloads           整理下载文件夹
  %(prog)s --preview                预览模式，不实际移动文件
  %(prog)s --copy                   复制模式，保留原文件
  %(prog)s -r .psd 图片              自定义规则：把 .psd 归入图片类
        """,
    )
    parser.add_argument("-d", "--directory", type=str, default=None, help="要整理的目录路径（默认为桌面）")
    parser.add_argument("--preview", action="store_true", help="预览模式：只显示分类结果，不移动文件")
    parser.add_argument("--copy", action="store_true", help="复制模式：复制文件而非移动")
    parser.add_argument("-r", "--rule", nargs=2, metavar=("EXT", "CATEGORY"), action="append", help="添加自定义分类规则，如: -r .psd 图片")

    args = parser.parse_args()

    if args.rule:
        for ext, category in args.rule:
            add_custom_rule(ext, category)

    if args.directory:
        target = Path(args.directory).expanduser().resolve()
    else:
        target = get_desktop_path()

    print(f"目标目录: {target}")
    if args.preview:
        print("[ 预览模式 - 不会移动任何文件 ]")
    elif args.copy:
        print("[ 复制模式 - 原文件将保留 ]")
    else:
        print("[ 移动模式 - 文件将被移入分类文件夹 ]")

    if not args.preview:
        answer = input(f"\n确认整理 {target} 中的文件？(y/n): ").strip().lower()
        if answer != "y":
            print("已取消操作。")
            return

    stats = organize_files(target, dry_run=args.preview, copy_mode=args.copy)
    print_summary(stats, dry_run=args.preview)


if __name__ == "__main__":
    main()
