import fs from 'fs';
import yaml from 'js-yaml';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

/**
 * 加载配置文件
 */
export function loadConfig() {
    const configPath = join(__dirname, '../../config/default.yaml');

    try {
        const fileContents = fs.readFileSync(configPath, 'utf8');
        const config = yaml.load(fileContents);

        // 验证必需配置
        validateConfig(config);

        return config;
    } catch (error) {
        console.error('加载配置文件失败:', error.message);
        throw new Error(`配置文件错误: ${error.message}`);
    }
}

/**
 * 验证配置
 */
function validateConfig(config) {
    // 检查 LLM 配置
    if (!config.llm || !config.llm.provider) {
        throw new Error('缺少 LLM 配置');
    }

    const provider = config.llm.provider;
    if (provider === 'zhipu' && !config.llm.zhipu?.apiKey) {
        console.warn('⚠️  警告: 智谱 AI API Key 未配置');
    } else if (provider === 'minimax' && (!config.llm.minimax?.apiKey || !config.llm.minimax?.groupId)) {
        console.warn('⚠️  警告: MiniMax API Key 或 Group ID 未配置');
    }

    // 检查 Obsidian 路径
    if (!config.obsidian?.vaultPath) {
        throw new Error('缺少 Obsidian vault 路径配置');
    }

    // 检查数据库路径
    if (!config.database?.path) {
        config.database = { path: './data/videos.db' };
    }

    return true;
}

/**
 * 保存配置文件
 */
export function saveConfig(config) {
    const configPath = join(__dirname, '../../config/default.yaml');

    try {
        const yamlStr = yaml.dump(config);
        fs.writeFileSync(configPath, yamlStr, 'utf8');
        return true;
    } catch (error) {
        console.error('保存配置文件失败:', error.message);
        return false;
    }
}
