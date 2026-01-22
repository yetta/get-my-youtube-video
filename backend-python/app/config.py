import yaml
from pathlib import Path
from typing import List, Dict, Any
from pydantic import BaseModel
from pydantic_settings import BaseSettings


class LLMZhipuConfig(BaseModel):
    api_key: str = ""
    model: str = "glm-4-flash"


class LLMMinimaxConfig(BaseModel):
    api_key: str = ""
    group_id: str = ""
    model: str = "abab6.5s-chat"


class LLMKimiConfig(BaseModel):
    api_key: str = ""
    model: str = "moonshot-v1-128k"


class LLMConfig(BaseModel):
    provider: str = "zhipu"
    zhipu: LLMZhipuConfig = LLMZhipuConfig()
    minimax: LLMMinimaxConfig = LLMMinimaxConfig()
    kimi: LLMKimiConfig = LLMKimiConfig()


class ObsidianConfig(BaseModel):
    vault_path: str


class SchedulerConfig(BaseModel):
    enabled: bool = True
    cron_hour: int = 8
    cron_minute: int = 0


class DatabaseConfig(BaseModel):
    path: str = "./data/videos.db"


class ServerConfig(BaseModel):
    host: str = "0.0.0.0"
    port: int = 8000


class ChannelConfig(BaseModel):
    id: str
    name: str


class Config(BaseSettings):
    channels: List[ChannelConfig] = []
    llm: LLMConfig = LLMConfig()
    obsidian: ObsidianConfig
    scheduler: SchedulerConfig = SchedulerConfig()
    database: DatabaseConfig = DatabaseConfig()
    server: ServerConfig = ServerConfig()

    @classmethod
    def load_from_yaml(cls, config_path: str = "config.yaml"):
        """从 YAML 文件加载配置"""
        config_file = Path(config_path)
        if not config_file.exists():
            raise FileNotFoundError(f"配置文件不存在: {config_path}")
        
        with open(config_file, 'r', encoding='utf-8') as f:
            config_dict = yaml.safe_load(f)
        
        return cls(**config_dict)
    
    def reload(self):
        """重新加载配置"""
        new_config = self.load_from_yaml()
        self.channels = new_config.channels
        self.llm = new_config.llm
        self.obsidian = new_config.obsidian
        self.scheduler = new_config.scheduler
        self.database = new_config.database
        self.server = new_config.server


# 全局配置实例
config: Config = None


def get_config() -> Config:
    """获取全局配置"""
    global config
    if config is None:
        config = Config.load_from_yaml()
    else:
        # 每次获取时重新加载，确保获取最新配置
        config.reload()
    return config
