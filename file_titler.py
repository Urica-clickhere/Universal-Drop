#!/usr/bin/env python3
"""
文件内容识别与标题生成工具（子程序）
读取文件内容，调用 Claude API 为每个文件生成标题和归属类别，
结果保存到 .file_manifest.json 供主程序读取。
"""

import os
import sys
import json
import argparse
import platform
import mimetypes
from pathlib import Path

try:
    import anthropic
except ImportError:
    print("错误: 需要安装 anthropic SDK")
    print("  pip install anthropic")
    sys.exit(1)

MANIFEST_NAME = ".file_manifest.json"

TEXT_EXTENSIONS = {
    ".txt", ".md", ".csv", ".json", ".xml", ".yaml", ".yml", ".toml",
    ".py", ".js", ".ts", ".java", ".c", ".cpp", ".h", ".go", ".rs",
    ".rb", ".php", ".swift", ".kt", ".html", ".css", ".sql", ".sh",
    ".bat", ".log", ".ini", ".cfg", ".conf", ".env", ".gitignore",
    ".rst", ".tex", ".r", ".m", ".scala",
}

MAX_TEXT_CHARS = 3000
MAX_BINARY_DESC_CHARS = 500


def get_desktop_path() -> Path:
    system = platform.system()
    if system == "Windows":
        return Path(os.path.join(os.environ.get("USERPROFILE", ""), "Desktop"))
    elif system == "Darwin":
        return Path.home() / "Desktop"
    else:
        return Path.home() / "Desktop"


def read_file_content(filepath: Path) -> tuple[str, str]:
    """
    读取文件内容，返回 (content_snippet, content_type)。
    content_type: "text" | "binary_description"
    """
    ext = filepath.suffix.lower()

    if ext == ".pdf":
        return _read_pdf(filepath)
    if ext in (".docx",):
        return _read_docx(filepath)
    if ext in (".xlsx", ".xls"):
        return _read_excel(filepath)
    if ext in (".pptx",):
        return _read_pptx(filepath)
    if ext in TEXT_EXTENSIONS:
        return _read_text(filepath)

    mime, _ = mimetypes.guess_type(str(filepath))
    if mime and mime.startswith("text/"):
        return _read_text(filepath)

    return _describe_binary(filepath)


def _read_text(filepath: Path) -> tuple[str, str]:
    try:
        text = filepath.read_text(encoding="utf-8", errors="replace")[:MAX_TEXT_CHARS]
        return text, "text"
    except Exception as e:
        return f"[无法读取: {e}]", "binary_description"


def _read_pdf(filepath: Path) -> tuple[str, str]:
    try:
        import PyPDF2
        with open(filepath, "rb") as f:
            reader = PyPDF2.PdfReader(f)
            pages_text = []
            for page in reader.pages[:5]:
                pages_text.append(page.extract_text() or "")
            text = "\n".join(pages_text)[:MAX_TEXT_CHARS]
            return text if text.strip() else "[PDF 无可提取文本]", "text"
    except ImportError:
        return f"[PDF 文件, {filepath.stat().st_size} 字节, 需要 PyPDF2 库]", "binary_description"
    except Exception as e:
        return f"[PDF 读取失败: {e}]", "binary_description"


def _read_docx(filepath: Path) -> tuple[str, str]:
    try:
        import docx
        doc = docx.Document(str(filepath))
        text = "\n".join(p.text for p in doc.paragraphs[:50])[:MAX_TEXT_CHARS]
        return text if text.strip() else "[DOCX 无文本内容]", "text"
    except ImportError:
        return f"[Word 文档, {filepath.stat().st_size} 字节, 需要 python-docx 库]", "binary_description"
    except Exception as e:
        return f"[DOCX 读取失败: {e}]", "binary_description"


def _read_excel(filepath: Path) -> tuple[str, str]:
    try:
        import openpyxl
        wb = openpyxl.load_workbook(str(filepath), read_only=True)
        rows = []
        for sheet in wb.sheetnames[:3]:
            ws = wb[sheet]
            rows.append(f"[工作表: {sheet}]")
            for i, row in enumerate(ws.iter_rows(values_only=True)):
                if i >= 10:
                    break
                rows.append(" | ".join(str(c) if c is not None else "" for c in row))
        text = "\n".join(rows)[:MAX_TEXT_CHARS]
        return text if text.strip() else "[Excel 无数据]", "text"
    except ImportError:
        return f"[Excel 文件, {filepath.stat().st_size} 字节, 需要 openpyxl 库]", "binary_description"
    except Exception as e:
        return f"[Excel 读取失败: {e}]", "binary_description"


def _read_pptx(filepath: Path) -> tuple[str, str]:
    try:
        from pptx import Presentation
        prs = Presentation(str(filepath))
        texts = []
        for slide in prs.slides[:10]:
            for shape in slide.shapes:
                if shape.has_text_frame:
                    texts.append(shape.text)
        text = "\n".join(texts)[:MAX_TEXT_CHARS]
        return text if text.strip() else "[PPTX 无文本内容]", "text"
    except ImportError:
        return f"[PowerPoint 文件, {filepath.stat().st_size} 字节, 需要 python-pptx 库]", "binary_description"
    except Exception as e:
        return f"[PPTX 读取失败: {e}]", "binary_description"


def _describe_binary(filepath: Path) -> tuple[str, str]:
    stat = filepath.stat()
    mime, _ = mimetypes.guess_type(str(filepath))
    desc = f"文件名: {filepath.name}\n大小: {stat.st_size} 字节\nMIME: {mime or '未知'}\n扩展名: {filepath.suffix}"
    return desc[:MAX_BINARY_DESC_CHARS], "binary_description"


def generate_titles(files_with_content: list[dict], client: anthropic.Anthropic) -> list[dict]:
    """
    批量调用 Claude API，为一组文件生成标题和类别。
    每次最多处理 20 个文件以控制 token 用量。
    """
    results = []
    batch_size = 20

    for i in range(0, len(files_with_content), batch_size):
        batch = files_with_content[i:i + batch_size]
        prompt = _build_prompt(batch)

        print(f"  正在分析第 {i+1}-{min(i+batch_size, len(files_with_content))} 个文件...")

        message = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=4096,
            messages=[{"role": "user", "content": prompt}],
        )

        response_text = message.content[0].text
        parsed = _parse_response(response_text, batch)
        results.extend(parsed)

    return results


def _build_prompt(batch: list[dict]) -> str:
    file_descriptions = []
    for idx, item in enumerate(batch):
        file_descriptions.append(
            f"--- 文件 {idx+1} ---\n"
            f"原始文件名: {item['filename']}\n"
            f"内容类型: {item['content_type']}\n"
            f"内容片段:\n{item['content']}\n"
        )

    files_text = "\n".join(file_descriptions)

    return f"""你是一个文件整理助手。下面是从用户电脑中扫描到的一批文件信息。
请为每个文件：
1. 根据内容生成一个简洁的中文标题（10字以内），能概括文件的核心内容
2. 判断该文件属于哪个项目或类别（如"XX项目"、"学习资料"、"财务报表"、"日常杂项"等）

请严格按以下 JSON 格式输出，不要输出其他内容：
[
  {{"file_index": 1, "title": "标题", "category": "类别"}},
  ...
]

以下是文件信息：

{files_text}"""


def _parse_response(response_text: str, batch: list[dict]) -> list[dict]:
    start = response_text.find("[")
    end = response_text.rfind("]") + 1
    if start == -1 or end == 0:
        return [
            {"filename": item["filename"], "title": item["filename"], "category": "未分类"}
            for item in batch
        ]

    try:
        parsed = json.loads(response_text[start:end])
    except json.JSONDecodeError:
        return [
            {"filename": item["filename"], "title": item["filename"], "category": "未分类"}
            for item in batch
        ]

    results = []
    for item in parsed:
        idx = item.get("file_index", 0) - 1
        if 0 <= idx < len(batch):
            results.append({
                "filename": batch[idx]["filename"],
                "title": item.get("title", batch[idx]["filename"]),
                "category": item.get("category", "未分类"),
            })

    for i, b in enumerate(batch):
        if not any(r["filename"] == b["filename"] for r in results):
            results.append({"filename": b["filename"], "title": b["filename"], "category": "未分类"})

    return results


def scan_and_title(target_dir: Path, client: anthropic.Anthropic) -> list[dict]:
    files_with_content = []

    for item in sorted(target_dir.iterdir()):
        if not item.is_file() or item.name.startswith("."):
            continue
        print(f"  读取: {item.name}")
        content, content_type = read_file_content(item)
        files_with_content.append({
            "filename": item.name,
            "filepath": str(item),
            "content": content,
            "content_type": content_type,
        })

    if not files_with_content:
        print("该目录下没有需要分析的文件。")
        return []

    print(f"\n共 {len(files_with_content)} 个文件，正在调用 AI 分析内容...\n")
    results = generate_titles(files_with_content, client)
    return results


def save_manifest(target_dir: Path, results: list[dict]):
    manifest_path = target_dir / MANIFEST_NAME
    manifest = {
        "directory": str(target_dir),
        "generated_at": __import__("datetime").datetime.now().isoformat(),
        "files": results,
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n清单已保存: {manifest_path}")


def print_results(results: list[dict]):
    if not results:
        return

    categories: dict[str, list[dict]] = {}
    for r in results:
        categories.setdefault(r["category"], []).append(r)

    print(f"\n{'='*50}")
    print(f"分析完成! 共 {len(results)} 个文件，归为 {len(categories)} 个类别:")
    print(f"{'='*50}")

    for cat, files in sorted(categories.items()):
        print(f"\n📁 {cat} ({len(files)} 个文件)")
        for f in files:
            print(f"   {f['title']:.<20s} ← {f['filename']}")


def main():
    parser = argparse.ArgumentParser(
        description="文件内容识别与标题生成工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  %(prog)s                        分析桌面文件
  %(prog)s -d ~/Downloads         分析下载文件夹
  %(prog)s -d ./project --save    分析并保存清单供主程序使用

环境变量:
  ANTHROPIC_API_KEY    Claude API 密钥（必需）
        """,
    )
    parser.add_argument("-d", "--directory", type=str, default=None, help="要分析的目录路径（默认为桌面）")
    parser.add_argument("--save", action="store_true", default=True, help="保存清单文件（默认开启）")
    parser.add_argument("--no-save", action="store_true", help="不保存清单，仅显示结果")

    args = parser.parse_args()

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("错误: 请设置环境变量 ANTHROPIC_API_KEY")
        print("  export ANTHROPIC_API_KEY=your-api-key")
        sys.exit(1)

    client = anthropic.Anthropic(api_key=api_key)

    if args.directory:
        target = Path(args.directory).expanduser().resolve()
    else:
        target = get_desktop_path()

    if not target.exists() or not target.is_dir():
        print(f"错误: 目录不存在 - {target}")
        sys.exit(1)

    print(f"目标目录: {target}")
    print(f"正在扫描文件并读取内容...\n")

    results = scan_and_title(target, client)
    print_results(results)

    if not args.no_save:
        save_manifest(target, results)
        print("\n提示: 现在可以运行主程序进行归档:")
        print(f"  python file_organizer.py -d {target} --smart")


if __name__ == "__main__":
    main()
