import sqlite3
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional
import logging
import json

logger = logging.getLogger(__name__)


class DatabaseService:
    """SQLite 数据库服务"""
    
    def __init__(self, db_path: str):
        self.db_path = Path(db_path)
        self._ensure_directory_exists()
        self._init_database()
    
    def _ensure_directory_exists(self):
        """确保数据库目录存在"""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
    
    def _init_database(self):
        """初始化数据库"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 创建表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS processed_videos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                video_id TEXT UNIQUE NOT NULL,
                title TEXT,
                channel_name TEXT,
                channel_id TEXT,
                processed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                obsidian_path TEXT,
                status TEXT DEFAULT 'success',
                error_message TEXT
            )
        """)
        
        # 创建索引
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_video_id 
            ON processed_videos(video_id)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_processed_at 
            ON processed_videos(processed_at)
        """)
        
        # 创建字幕缓存表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS transcripts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                video_id TEXT UNIQUE NOT NULL,
                original_transcript TEXT NOT NULL,
                original_language TEXT,
                translated_transcript TEXT,
                segments TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_transcript_video_id 
            ON transcripts(video_id)
        """)
        
        conn.commit()
        conn.close()
        logger.info(f"数据库初始化完成: {self.db_path}")
    
    def is_processed(self, video_id: str) -> bool:
        """检查视频是否已处理"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id FROM processed_videos WHERE video_id = ?",
            (video_id,)
        )
        result = cursor.fetchone()
        conn.close()
        return result is not None
    
    def mark_as_processed(self, video_data: Dict):
        """标记视频为已处理"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                INSERT OR REPLACE INTO processed_videos 
                (video_id, title, channel_name, channel_id, obsidian_path, status, error_message)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                video_data['video_id'],
                video_data.get('title'),
                video_data.get('channel_name'),
                video_data.get('channel_id'),
                video_data.get('obsidian_path'),
                video_data.get('status', 'success'),
                video_data.get('error_message')
            ))
            conn.commit()
        except Exception as e:
            logger.error(f"数据库写入失败: {e}")
            conn.rollback()
        finally:
            conn.close()
    
    def get_processing_history(
        self, 
        limit: int = 50, 
        offset: int = 0
    ) -> List[Dict]:
        """获取处理历史"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM processed_videos 
            ORDER BY processed_at DESC 
            LIMIT ? OFFSET ?
        """, (limit, offset))
        
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]
    
    def get_stats(self) -> Dict:
        """获取统计信息"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM processed_videos")
        total = cursor.fetchone()[0]
        
        cursor.execute(
            "SELECT COUNT(*) FROM processed_videos WHERE status = 'success'"
        )
        success = cursor.fetchone()[0]
        
        cursor.execute(
            "SELECT COUNT(*) FROM processed_videos WHERE status = 'failed'"
        )
        failed = cursor.fetchone()[0]
        
        conn.close()
        
        return {
            'total': total,
            'success': success,
            'failed': failed
        }
    
    def save_transcript(self, transcript_data: Dict):
        """保存字幕到缓存"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                INSERT OR REPLACE INTO transcripts 
                (video_id, original_transcript, original_language, segments, updated_at)
                VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
            """, (
                transcript_data['video_id'],
                transcript_data['original_transcript'],
                transcript_data.get('original_language', 'en'),
                transcript_data.get('segments', '')
            ))
            conn.commit()
            logger.info(f"✅ 字幕已缓存: {transcript_data['video_id']}")
        except Exception as e:
            logger.error(f"保存字幕缓存失败: {e}")
            conn.rollback()
        finally:
            conn.close()
    
    def get_transcript(self, video_id: str) -> Optional[Dict]:
        """从缓存读取字幕"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT * FROM transcripts WHERE video_id = ?",
            (video_id,)
        )
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return dict(row)
        return None
    
    def update_translated_transcript(self, video_id: str, translated_text: str):
        """更新翻译后的字幕"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                UPDATE transcripts 
                SET translated_transcript = ?, updated_at = CURRENT_TIMESTAMP
                WHERE video_id = ?
            """, (translated_text, video_id))
            conn.commit()
            logger.info(f"✅ 翻译字幕已更新: {video_id}")
        except Exception as e:
            logger.error(f"更新翻译字幕失败: {e}")
            conn.rollback()
        finally:
            conn.close()
    
    def delete_transcript(self, video_id: str):
        """删除字幕缓存"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute("DELETE FROM transcripts WHERE video_id = ?", (video_id,))
            conn.commit()
            logger.info(f"字幕缓存已删除: {video_id}")
        except Exception as e:
            logger.error(f"删除字幕缓存失败: {e}")
            conn.rollback()
        finally:
            conn.close()


def create_database_service(db_path: str) -> DatabaseService:
    """创建数据库服务实例"""
    return DatabaseService(db_path)
