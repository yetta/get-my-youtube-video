from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.config import get_config
from pathlib import Path
import yaml

router = APIRouter()


class ChannelModel(BaseModel):
    id: str
    name: str


def save_config(config_dict: dict):
    """保存配置到文件"""
    config_path = Path("config.yaml")
    with open(config_path, 'w', encoding='utf-8') as f:
        yaml.dump(config_dict, f, allow_unicode=True, default_flow_style=False)


@router.get("/")
async def get_channels():
    """获取频道列表"""
    config = get_config()
    return {
        'success': True,
        'channels': [{'id': c.id, 'name': c.name} for c in config.channels]
    }


@router.post("/")
async def add_channel(channel: ChannelModel):
    """添加频道"""
    try:
        # 读取当前配置
        config_path = Path("config.yaml")
        with open(config_path, 'r', encoding='utf-8') as f:
            config_dict = yaml.safe_load(f)
        
        # 检查频道是否已存在
        channels = config_dict.get('channels', [])
        if any(c['id'] == channel.id for c in channels):
            raise HTTPException(status_code=400, detail="频道已存在")
        
        # 添加新频道
        channels.append({'id': channel.id, 'name': channel.name})
        config_dict['channels'] = channels
        
        # 保存配置
        save_config(config_dict)
        
        # 重新加载配置
        from app.config import config as global_config
        global_config.__init__(**config_dict)
        
        return {
            'success': True,
            'message': '频道添加成功',
            'channel': {'id': channel.id, 'name': channel.name}
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"添加频道失败: {str(e)}")


@router.delete("/{channel_id}")
async def delete_channel(channel_id: str):
    """删除频道"""
    try:
        # 读取当前配置
        config_path = Path("config.yaml")
        with open(config_path, 'r', encoding='utf-8') as f:
            config_dict = yaml.safe_load(f)
        
        # 查找并删除频道
        channels = config_dict.get('channels', [])
        original_length = len(channels)
        channels = [c for c in channels if c['id'] != channel_id]
        
        if len(channels) == original_length:
            raise HTTPException(status_code=404, detail="频道未找到")
        
        config_dict['channels'] = channels
        
        # 保存配置
        save_config(config_dict)
        
        # 重新加载配置
        from app.config import config as global_config
        global_config.__init__(**config_dict)
        
        return {
            'success': True,
            'message': '频道删除成功'
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除频道失败: {str(e)}")
