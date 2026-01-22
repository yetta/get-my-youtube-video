#!/usr/bin/env python3
"""
YouTube 视频字幕翻译系统 - 启动脚本
"""
import uvicorn
from app.config import get_config

if __name__ == "__main__":
    config = get_config()
    
    uvicorn.run(
        "app.main:app",
        host=config.server.host,
        port=config.server.port,
        reload=True,  # 开发模式自动重载
        log_level="info"
    )
