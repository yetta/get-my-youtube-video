# 如何获取 YouTube API Key

## 步骤 1: 创建 Google Cloud 项目

1. 访问 [Google Cloud Console](https://console.cloud.google.com/)
2. 点击顶部的项目下拉菜单
3. 点击 "新建项目"
4. 输入项目名称（例如：`youtube-transcript-app`）
5. 点击 "创建"

## 步骤 2: 启用 YouTube Data API v3

1. 在左侧菜单中，点击 "API 和服务" → "库"
2. 搜索 "YouTube Data API v3"
3. 点击搜索结果中的 "YouTube Data API v3"
4. 点击 "启用" 按钮

## 步骤 3: 创建 API 密钥

1. 在左侧菜单中，点击 "API 和服务" → "凭据"
2. 点击顶部的 "+ 创建凭据"
3. 选择 "API 密钥"
4. API 密钥将自动生成并显示
5. **复制这个 API 密钥**（类似：`AIzaSyXXXXXXXXXXXXXXXXXXXXXXXXXXXX`）

## 步骤 4: 配置 API 密钥（可选但推荐）

为了安全，建议限制 API 密钥的使用：

1. 在 API 密钥创建后，点击 "限制密钥"
2. 在 "应用限制" 部分，选择 "IP 地址"
3. 添加您的服务器 IP 地址
4. 在 "API 限制" 部分，选择 "限制密钥"
5. 选择 "YouTube Data API v3"
6. 点击 "保存"

## 步骤 5: 将 API 密钥添加到配置文件

编辑 `backend/config/default.yaml` 文件：

\`\`\`yaml
# YouTube API 配置
youtube:
  apiKey: "YOUR_API_KEY_HERE"  # 粘贴您的 API 密钥
\`\`\`

## 免费配额说明

YouTube Data API v3 的免费配额：
- **每日配额**: 10,000 单位
- **字幕下载**: 每次约 200 单位
- **估算**: 每天可以处理约 50 个视频

如果超出配额，系统会自动回退到 RSS 方式获取频道视频列表（不消耗配额）。

## 注意事项

⚠️ **重要限制**：
- YouTube API 的 `captions.download` 方法**仅限视频所有者**使用
- 这意味着您只能下载自己上传的视频的字幕
- 对于其他人的视频，即使有公开字幕，API 也会返回 403 错误

## 替代方案

由于官方 API 的限制，建议使用以下方案之一：

### 方案 A: 手动下载字幕
1. 使用浏览器扩展（如 "YouTube Subtitle Downloader"）
2. 或访问在线工具（如 downsub.com）
3. 下载 SRT 或 TXT 格式的字幕文件
4. 修改系统支持本地文件处理

### 方案 B: 使用第三方服务
考虑使用专门的字幕提取服务（可能需要付费）

### 方案 C: 继续优化爬虫方案
尝试使用代理或其他技术手段绕过限制（不推荐，可能违反 ToS）

## 推荐做法

鉴于 YouTube API 的限制，我建议：
1. 先申请 API Key（用于获取频道视频列表）
2. 字幕部分使用手动下载或第三方工具
3. 系统专注于翻译和内容提炼功能

这样可以充分利用系统的核心价值（AI 翻译和提炼），同时避开字幕获取的技术限制。
