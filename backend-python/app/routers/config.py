from fastapi import APIRouter
from app.config import get_config

router = APIRouter()


@router.get("/")
async def get_config_api():
    """获取配置"""
    config = get_config()
    
    # 隐藏敏感信息
    safe_config = {
        'llm': {
            'provider': config.llm.provider,
            'zhipu': {
                'api_key': '***已配置***' if config.llm.zhipu.api_key else '',
                'model': config.llm.zhipu.model
            },
            'minimax': {
                'api_key': '***已配置***' if config.llm.minimax.api_key else '',
                'model': config.llm.minimax.model
            }
        },
        'obsidian': {
            'vault_path': config.obsidian.vault_path
        },
        'scheduler': {
            'enabled': config.scheduler.enabled,
            'cron_hour': config.scheduler.cron_hour,
            'cron_minute': config.scheduler.cron_minute
        }
    }
    
    return {
        'success': True,
        'config': safe_config
    }
