# YouTube 视频字幕翻译系统 - Python 后端

## 快速开始

### 1. 安装 Python 依赖

```bash
cd backend-python
pip3 install -r requirements.txt
```

### 2. 配置系统

编辑 `config.yaml`：

```yaml
# 添加 LLM API Key
llm:
  provider: "zhipu"
  zhipu:
    api_key: "your-api-key-here"
```

### 3. 启动后端

```bash
python3 run.py
```

后端将运行在 http://localhost:8000

### 4. 启动前端

```bash
cd frontend
npm run dev
```

前端将运行在 http://localhost:5173

## 测试字幕获取

访问 http://localhost:5173，在"手动处理"页面输入视频 URL 测试。

## API 文档

访问 http://localhost:8000/docs 查看完整的 API 文档。

## 项目结构

```
backend-python/
├── app/
│   ├── main.py              # FastAPI 应用
│   ├── config.py            # 配置管理
│   ├── routers/             # API 路由
│   └── services/            # 业务逻辑
│       ├── youtube.py       # 字幕获取 ✅
│       ├── llm.py           # LLM 处理 ✅
│       ├── obsidian.py      # 笔记生成 ✅
│       ├── database.py      # 数据库 ✅
│       └── scheduler.py     # 定时任务 ✅
├── config.yaml              # 配置文件
├── requirements.txt         # Python 依赖
└── run.py                   # 启动脚本
```

## 优势

- ✅ 原生支持 youtube-transcript-api
- ✅ 代码量减少 50%
- ✅ 性能更好
- ✅ 维护更简单
