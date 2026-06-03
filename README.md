# Universal-Drop

只要连着同一个 WiFi，在电脑上点一下，手机立刻收到文件

## 文件自动分类整理工具

一个命令行工具，自动将桌面或任意目录中的文件按类型分类到不同文件夹中。

### 支持的分类

| 文件夹 | 包含类型 |
|--------|----------|
| 图片 | jpg, png, gif, svg, webp, heic ... |
| 文档 | pdf, doc, xlsx, ppt, txt, csv ... |
| 视频 | mp4, avi, mkv, mov, wmv ... |
| 音乐 | mp3, wav, flac, aac, ogg ... |
| 压缩包 | zip, rar, 7z, tar, gz ... |
| 程序 | exe, dmg, deb, msi ... |
| 代码 | py, js, java, go, html, css ... |
| 其他 | 未匹配到的文件 |

### 使用方法

```bash
# 整理桌面文件（默认）
python file_organizer.py

# 整理指定目录
python file_organizer.py -d ~/Downloads

# 预览模式，查看分类结果但不移动文件
python file_organizer.py --preview

# 复制模式，保留原文件
python file_organizer.py --copy

# 添加自定义分类规则
python file_organizer.py -r .psd 图片 -r .sketch 设计
```

### 特性

- 跨平台支持 (Windows / macOS / Linux)
- 预览模式：先看效果再操作
- 复制模式：保留原文件
- 自定义规则：灵活添加新的分类映射
- 重名处理：自动追加时间戳避免覆盖
- 安全确认：操作前需手动确认
