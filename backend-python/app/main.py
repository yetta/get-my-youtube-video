from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from app.config import get_config
from app.routers import process, channels, config as config_router
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

# 配置日志
def setup_logging():
    """配置日志系统 - 同时输出到控制台和文件"""
    # 创建日志目录
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    
    # 创建根日志记录器
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    
    # 清除现有的处理器
    root_logger.handlers.clear()
    
    # 日志格式
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # 1. 控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)
    
    # 2. 文件处理器 - 所有日志
    file_handler = RotatingFileHandler(
        log_dir / "app.log",
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=5,
        encoding='utf-8'
    )
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(formatter)
    root_logger.addHandler(file_handler)
    
    # 3. 错误日志文件
    error_handler = RotatingFileHandler(
        log_dir / "error.log",
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=5,
        encoding='utf-8'
    )
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(formatter)
    root_logger.addHandler(error_handler)
    
    return root_logger

# 初始化日志
setup_logging()

logger = logging.getLogger(__name__)

# 创建 FastAPI 应用
app = FastAPI(
    title="YouTube 视频字幕翻译系统",
    description="自动获取 YouTube 视频字幕，翻译成中文并保存到 Obsidian",
    version="2.0.0"
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应限制具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(process.router, prefix="/api/process", tags=["处理任务"])
app.include_router(channels.router, prefix="/api/channels", tags=["频道管理"])
app.include_router(config_router.router, prefix="/api/config", tags=["配置管理"])


@app.on_event("startup")
async def startup_event():
    """启动时初始化"""
    logger.info("=" * 60)
    logger.info("🚀 YouTube 视频字幕翻译系统")
    logger.info("=" * 60)
    
    try:
        config = get_config()
        logger.info(f"📝 配置加载成功")
        logger.info(f"📡 服务器: http://{config.server.host}:{config.server.port}")
        logger.info(f"🤖 LLM 服务商: {config.llm.provider}")
        logger.info(f"📁 Obsidian 路径: {config.obsidian.vault_path}")
        logger.info(f"📄 日志文件: logs/app.log, logs/error.log")
        logger.info("=" * 60)
        
        # 初始化定时任务
        if config.scheduler.enabled:
            from app.services.scheduler import start_scheduler
            start_scheduler(config)
            logger.info(f"⏰ 定时任务已启动: 每日 {config.scheduler.cron_hour}:{config.scheduler.cron_minute:02d}")
        
    except Exception as e:
        logger.error(f"启动失败: {e}")
        raise


@app.get("/")
async def root():
    """根路径"""
    return {
        "name": "YouTube 视频字幕翻译系统",
        "version": "2.0.0",
        "status": "running",
        "endpoints": {
            "docs": "/docs",
            "health": "/health",
            "process": "/api/process/*",
            "channels": "/api/channels",
            "config": "/api/config"
        }
    }


@app.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "ok",
        "timestamp": datetime.now().isoformat()
    }


from datetime import datetime
