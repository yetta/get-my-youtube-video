import express from 'express';
import { loadConfig, saveConfig } from '../utils/config.js';

const router = express.Router();

/**
 * GET /api/channels
 * 获取频道列表
 */
router.get('/', (req, res) => {
    try {
        const config = loadConfig();
        res.json({
            success: true,
            channels: config.channels || []
        });
    } catch (error) {
        res.status(500).json({
            success: false,
            error: error.message
        });
    }
});

/**
 * POST /api/channels
 * 添加频道
 */
router.post('/', (req, res) => {
    try {
        const { id, name } = req.body;

        if (!id || !name) {
            return res.status(400).json({
                success: false,
                error: '缺少必需参数: id 和 name'
            });
        }

        const config = loadConfig();

        // 检查是否已存在
        if (config.channels.some(c => c.id === id)) {
            return res.status(400).json({
                success: false,
                error: '频道已存在'
            });
        }

        // 添加频道
        config.channels.push({ id, name });
        saveConfig(config);

        res.json({
            success: true,
            message: '频道已添加',
            channel: { id, name }
        });
    } catch (error) {
        res.status(500).json({
            success: false,
            error: error.message
        });
    }
});

/**
 * DELETE /api/channels/:id
 * 删除频道
 */
router.delete('/:id', (req, res) => {
    try {
        const { id } = req.params;
        const config = loadConfig();

        const index = config.channels.findIndex(c => c.id === id);
        if (index === -1) {
            return res.status(404).json({
                success: false,
                error: '频道未找到'
            });
        }

        config.channels.splice(index, 1);
        saveConfig(config);

        res.json({
            success: true,
            message: '频道已删除'
        });
    } catch (error) {
        res.status(500).json({
            success: false,
            error: error.message
        });
    }
});

export default router;
