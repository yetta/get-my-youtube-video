import express from 'express';
import SchedulerService from '../services/scheduler.service.js';
import { loadConfig } from '../utils/config.js';

const router = express.Router();
let schedulerService;

// 初始化调度器
try {
    const config = loadConfig();
    schedulerService = new SchedulerService(config);
} catch (error) {
    console.error('初始化调度器失败:', error.message);
}

/**
 * POST /api/process/manual
 * 手动触发处理
 */
router.post('/manual', async (req, res) => {
    try {
        const { videoId, channelId, type = 'video' } = req.body;

        if (!schedulerService) {
            return res.status(500).json({
                success: false,
                error: '调度器未初始化'
            });
        }

        let result;

        if (type === 'video' && videoId) {
            // 处理单个视频
            console.log(`\n🎬 手动处理视频: ${videoId}`);
            result = await schedulerService.processVideo(videoId);
        } else if (type === 'channel' && channelId) {
            // 处理频道
            const config = loadConfig();
            const channel = config.channels.find(c => c.id === channelId);

            if (!channel) {
                return res.status(404).json({
                    success: false,
                    error: '频道未找到'
                });
            }

            console.log(`\n📺 手动处理频道: ${channel.name}`);
            result = await schedulerService.processChannel(channel);
        } else if (type === 'all') {
            // 处理所有频道
            console.log(`\n📺 手动处理所有频道`);
            result = await schedulerService.processAllChannels();
        } else {
            return res.status(400).json({
                success: false,
                error: '缺少必需参数: videoId 或 channelId'
            });
        }

        res.json(result);
    } catch (error) {
        console.error('手动处理失败:', error);
        res.status(500).json({
            success: false,
            error: error.message
        });
    }
});

/**
 * GET /api/process/status
 * 获取处理状态
 */
router.get('/status', (req, res) => {
    try {
        if (!schedulerService) {
            return res.status(500).json({
                success: false,
                error: '调度器未初始化'
            });
        }

        const status = schedulerService.getStatus();
        res.json({
            success: true,
            ...status
        });
    } catch (error) {
        res.status(500).json({
            success: false,
            error: error.message
        });
    }
});

/**
 * GET /api/process/history
 * 获取处理历史
 */
router.get('/history', (req, res) => {
    try {
        const limit = parseInt(req.query.limit) || 50;
        const offset = parseInt(req.query.offset) || 0;

        if (!schedulerService) {
            return res.status(500).json({
                success: false,
                error: '调度器未初始化'
            });
        }

        const history = schedulerService.dbService.getProcessingHistory(limit, offset);
        const stats = schedulerService.dbService.getStats();

        res.json({
            success: true,
            history,
            stats
        });
    } catch (error) {
        res.status(500).json({
            success: false,
            error: error.message
        });
    }
});

export default router;
export { schedulerService };
