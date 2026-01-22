import Database from 'better-sqlite3';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';
import fs from 'fs';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

class DatabaseService {
  constructor(dbPath) {
    // 确保数据目录存在
    const dbDir = dirname(dbPath);
    if (!fs.existsSync(dbDir)) {
      fs.mkdirSync(dbDir, { recursive: true });
    }

    this.db = new Database(dbPath);
    this.initDatabase();
  }

  initDatabase() {
    // 创建视频处理记录表
    this.db.exec(`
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
    `);

    // 创建索引
    this.db.exec(`
      CREATE INDEX IF NOT EXISTS idx_video_id ON processed_videos(video_id);
      CREATE INDEX IF NOT EXISTS idx_channel_id ON processed_videos(channel_id);
      CREATE INDEX IF NOT EXISTS idx_processed_at ON processed_videos(processed_at);
    `);
  }

  /**
   * 检查视频是否已处理
   */
  isProcessed(videoId) {
    const stmt = this.db.prepare('SELECT id FROM processed_videos WHERE video_id = ?');
    const result = stmt.get(videoId);
    return !!result;
  }

  /**
   * 标记视频为已处理
   */
  markAsProcessed(videoData) {
    const stmt = this.db.prepare(`
      INSERT INTO processed_videos (video_id, title, channel_name, channel_id, obsidian_path, status, error_message)
      VALUES (?, ?, ?, ?, ?, ?, ?)
    `);
    
    return stmt.run(
      videoData.videoId,
      videoData.title,
      videoData.channelName,
      videoData.channelId,
      videoData.obsidianPath || null,
      videoData.status || 'success',
      videoData.errorMessage || null
    );
  }

  /**
   * 获取处理历史
   */
  getProcessingHistory(limit = 50, offset = 0) {
    const stmt = this.db.prepare(`
      SELECT * FROM processed_videos 
      ORDER BY processed_at DESC 
      LIMIT ? OFFSET ?
    `);
    return stmt.all(limit, offset);
  }

  /**
   * 获取频道的处理历史
   */
  getChannelHistory(channelId, limit = 20) {
    const stmt = this.db.prepare(`
      SELECT * FROM processed_videos 
      WHERE channel_id = ?
      ORDER BY processed_at DESC 
      LIMIT ?
    `);
    return stmt.all(channelId, limit);
  }

  /**
   * 获取统计信息
   */
  getStats() {
    const totalStmt = this.db.prepare('SELECT COUNT(*) as total FROM processed_videos');
    const successStmt = this.db.prepare('SELECT COUNT(*) as success FROM processed_videos WHERE status = "success"');
    const failedStmt = this.db.prepare('SELECT COUNT(*) as failed FROM processed_videos WHERE status = "failed"');
    
    return {
      total: totalStmt.get().total,
      success: successStmt.get().success,
      failed: failedStmt.get().failed
    };
  }

  /**
   * 关闭数据库连接
   */
  close() {
    this.db.close();
  }
}

export default DatabaseService;
