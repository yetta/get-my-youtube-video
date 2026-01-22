# YouTube 视频字幕翻译自动化系统

一个基于 Vue 3 + Vite + Node.js 的自动化系统，用于获取 YouTube 订阅频道的视频字幕，翻译成中文并提炼核心内容，最后保存到 Obsidian 笔记中。

## ✨ 功能特性

- 🎬 **自动获取字幕**: 使用合规方式获取 YouTube 公开视频字幕
- 🤖 **AI 翻译提炼**: 支持智谱 AI 和 MiniMax 双 LLM 服务商
- 📝 **Obsidian 集成**: 自动生成格式化的 Markdown 笔记
- ⏰ **定时任务**: 支持每日定时自动处理
- 🖥️ **Web 管理界面**: 友好的 Vue 3 前端界面
- 📊 **处理历史**: 完整的处理记录和统计信息

## 🏗️ 技术栈

### 后端
- Node.js + Express
- youtube-transcript (字幕获取)
- 智谱 AI / MiniMax (LLM)
- SQLite (数据存储)
- node-cron (定时任务)

### 前端
- Vue 3
- Vite
- Element Plus
- Vue Router
- Axios

## 📦 安装

### 1. 克隆项目

```bash
cd get-my-youtube-video
```

### 2. 安装后端依赖

```bash
cd backend
npm install
```

### 3. 安装前端依赖

```bash
cd frontend
npm install
```

## ⚙️ 配置

编辑 `backend/config/default.yaml` 文件：

```yaml
# YouTube 频道配置
channels:
  - id: "UCbfYPyITQ-7l4upoX8nvctg"  # 频道 ID
    name: "Two Minute Papers"        # 频道名称

# LLM 配置
llm:
  provider: "zhipu"  # zhipu 或 minimax
  zhipu:
    apiKey: "your-api-key"
    model: "glm-4-flash"
  minimax:
    apiKey: "your-api-key"
    groupId: "your-group-id"
    model: "abab6.5s-chat"

# Obsidian 配置
obsidian:
  vaultPath: "/Users/xuye/Documents/NoteBook/ObsidianVault/Videos/YouToBe"

# 定时任务配置
scheduler:
  enabled: true
  cron: "0 8 * * *"  # 每日早上8点
```

### 获取频道 ID

1. 访问 YouTube 频道页面
2. 查看页面源代码或 URL
3. 找到以 `UC` 开头的频道 ID

## 🚀 运行

### 开发模式

```bash
# 启动后端（终端1）
cd backend
npm run dev

# 启动前端（终端2）
cd frontend
npm run dev
```

访问: http://localhost:5173

### 生产模式

```bash
# 构建前端
cd frontend
npm run build

# 启动后端
cd backend
npm start
```

## 📖 使用方法

### 1. 配置频道

在 "频道管理" 页面添加您订阅的 YouTube 频道。

### 2. 手动处理

在 "手动处理" 页面：
- 处理单个视频：输入视频 URL 或 ID
- 处理频道：选择已配置的频道
- 处理所有频道：一键处理所有频道的最新视频

### 3. 查看历史

在 "处理历史" 页面查看所有处理记录和统计信息。

### 4. 系统设置

在 "系统设置" 页面配置：
- LLM 服务商和 API Key
- Obsidian 笔记路径
- 定时任务设置

## 📝 生成的笔记格式

```markdown
---
title: 视频标题（中文）
date: 2026-01-10
channel: 频道名称
video_id: dQw4w9WgXcQ
video_url: https://www.youtube.com/watch?v=dQw4w9WgXcQ
tags: [YouTube, AI, 关键词]
---

# 视频标题

## 📝 摘要
详细的中文摘要...

## 🎯 核心要点
1. 要点1
2. 要点2
...

## 🔗 原文链接
[观看视频](https://www.youtube.com/watch?v=dQw4w9WgXcQ)

---
*由 AI 自动翻译和提炼*
```

## 🔧 API 接口

### 处理任务
- `POST /api/process/manual` - 手动触发处理
- `GET /api/process/status` - 获取调度器状态
- `GET /api/process/history` - 获取处理历史

### 频道管理
- `GET /api/channels` - 获取频道列表
- `POST /api/channels` - 添加频道
- `DELETE /api/channels/:id` - 删除频道

### 配置管理
- `GET /api/config` - 获取配置
- `PUT /api/config` - 更新配置

## ⚠️ 注意事项

1. **字幕可用性**: 只能处理有公开字幕的视频
2. **API 配额**: LLM API 调用会消耗配额
3. **处理时间**: 每个视频处理需要 10-30 秒
4. **网络要求**: 需要稳定的网络连接访问 YouTube

## 🐛 常见问题

### 1. 无法获取字幕
- 确认视频有公开字幕（CC 按钮可用）
- 检查网络连接

### 2. LLM 调用失败
- 检查 API Key 是否正确
- 确认 API 配额充足

### 3. 定时任务未执行
- 检查 `scheduler.enabled` 是否为 `true`
- 确认 cron 表达式正确

## 📄 许可证

MIT License

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！
