import express from 'express';
import { loadConfig, saveConfig } from '../utils/config.js';

const router = express.Router();

/**
 * GET /api/config
 * 获取当前配置
 */
router.get('/', (req, res) => {
    try {
        const config = loadConfig();

        // 隐藏敏感信息
        const safeConfig = {
            ...config,
            llm: {
                ...config.llm,
                zhipu: {
                    ...config.llm.zhipu,
                    apiKey: config.llm.zhipu?.apiKey ? '***已配置***' : ''
                },
                minimax: {
                    ...config.llm.minimax,
                    apiKey: config.llm.minimax?.apiKey ? '***已配置***' : '',
                    groupId: config.llm.minimax?.groupId ? '***已配置***' : ''
                }
            }
        };

        res.json({
            success: true,
            config: safeConfig
        });
    } catch (error) {
        res.status(500).json({
            success: false,
            error: error.message
        });
    }
});

/**
 * PUT /api/config
 * 更新配置
 */
router.put('/', (req, res) => {
    try {
        const currentConfig = loadConfig();
        const updates = req.body;

        // 合并配置
        const newConfig = {
            ...currentConfig,
            ...updates
        };

        // 保存配置
        const saved = saveConfig(newConfig);

        if (saved) {
            res.json({
                success: true,
                message: '配置已更新，请重启服务以生效'
            });
        } else {
            res.status(500).json({
                success: false,
                error: '保存配置失败'
            });
        }
    } catch (error) {
        res.status(500).json({
            success: false,
            error: error.message
        });
    }
});

export default router;
