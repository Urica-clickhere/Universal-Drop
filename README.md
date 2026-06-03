# Universal-Drop

只要连着同一个 WiFi，在电脑上点一下，手机立刻收到文件

## 文件自动分类整理工具

两种分类模式：
- **扩展名模式**（默认）：按 `.pdf` `.jpg` 等文件类型分类
- **语义模式**（`--smart`）：读取文件内容，用 AI 理解内容后按项目/主题归档

### 快速开始

```bash
pip install -r requirements.txt
```

### 模式一：按扩展名分类

```bash
python file_organizer.py                    # 整理桌面
python file_organizer.py -d ~/Downloads     # 整理指定目录
python file_organizer.py --preview          # 预览，不移动
python file_organizer.py --copy             # 复制模式，保留原件
python file_organizer.py -r .psd 图片       # 自定义规则
```

### 模式二：按内容语义分类（两步走）

**第一步**：运行子程序 `file_titler.py`，读取文件内容并调用 Claude API 生成标题和类别

```bash
export ANTHROPIC_API_KEY=your-api-key
python file_titler.py -d ~/Desktop          # 分析桌面文件
```

输出清单示例：
```
📁 季度总结项目 (2 个文件)
   Q3季度报告.............. ← report_q3.pdf
   产品评审会议纪要......... ← meeting_notes.txt

📁 财务文件 (1 个文件)
   2024年度预算表........... ← budget_2024.xlsx
```

**第二步**：主程序读取清单，按语义类别归档

```bash
python file_organizer.py -d ~/Desktop --smart --preview   # 先预览
python file_organizer.py -d ~/Desktop --smart             # 确认后归档
python file_organizer.py -d ~/Desktop --smart --rename    # 归档 + 用AI标题重命名
```

### 支持读取的文件格式

| 格式 | 说明 |
|------|------|
| 纯文本 | .txt, .md, .csv, .json, .py, .js 等 |
| PDF | 提取前5页文本（需 PyPDF2） |
| Word | 提取段落文本（需 python-docx） |
| Excel | 提取前几行数据（需 openpyxl） |
| PPT | 提取幻灯片文本（需 python-pptx） |
| 其他 | 基于文件名、大小、MIME 类型描述 |

### 特性

- 跨平台支持 (Windows / macOS / Linux)
- 预览模式：先看效果再操作
- 复制模式：保留原文件
- AI 语义分类：按项目/主题智能归档
- AI 重命名：生成可读的中文标题
- 重名保护：自动追加时间戳避免覆盖
- 安全确认：操作前需手动确认
