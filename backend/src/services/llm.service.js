import axios from 'axios';

class LLMService {
    constructor(config) {
        this.config = config;
        this.provider = config.provider || 'zhipu';
    }

    /**
     * 翻译并提炼视频字幕内容
     */
    async translateAndSummarize(transcript, videoTitle = '') {
        if (this.provider === 'zhipu') {
            return await this.processWithZhipu(transcript, videoTitle);
        } else if (this.provider === 'minimax') {
            return await this.processWithMinimax(transcript, videoTitle);
        } else {
            throw new Error(`不支持的 LLM 服务商: ${this.provider}`);
        }
    }

    /**
     * 使用智谱 AI 处理
     */
    async processWithZhipu(transcript, videoTitle) {
        const config = this.config.zhipu;
        if (!config?.apiKey) {
            throw new Error('智谱 AI 未配置，请在 config.yaml 中填入 API Key');
        }

        const prompt = this.buildPrompt(transcript, videoTitle);

        try {
            const response = await axios.post(
                'https://open.bigmodel.cn/api/paas/v4/chat/completions',
                {
                    model: config.model || 'glm-4-flash',
                    messages: [
                        {
                            role: 'user',
                            content: prompt
                        }
                    ],
                    temperature: 0.7,
                    max_tokens: 2000
                },
                {
                    headers: {
                        'Authorization': `Bearer ${config.apiKey}`,
                        'Content-Type': 'application/json'
                    }
                }
            );

            const content = response.data.choices[0]?.message?.content;
            if (!content) {
                throw new Error('LLM 返回内容为空');
            }

            return this.parseResponse(content);
        } catch (error) {
            console.error('智谱 AI 调用失败:', error.message);
            throw new Error(`智谱 AI 处理失败: ${error.message}`);
        }
    }

    /**
     * 使用 MiniMax 处理
     */
    async processWithMinimax(transcript, videoTitle) {
        const config = this.config.minimax;
        if (!config?.apiKey || !config?.groupId) {
            throw new Error('MiniMax 未配置，请在 config.yaml 中填入 API Key 和 Group ID');
        }

        const prompt = this.buildPrompt(transcript, videoTitle);

        try {
            const response = await axios.post(
                `https://api.minimax.chat/v1/text/chatcompletion_v2`,
                {
                    model: config.model || 'abab6.5s-chat',
                    messages: [
                        {
                            role: 'user',
                            content: prompt
                        }
                    ],
                    temperature: 0.7,
                    max_tokens: 2000
                },
                {
                    headers: {
                        'Authorization': `Bearer ${config.apiKey}`,
                        'Content-Type': 'application/json'
                    },
                    params: {
                        GroupId: config.groupId
                    }
                }
            );

            const content = response.data.choices[0]?.message?.content;
            if (!content) {
                throw new Error('LLM 返回内容为空');
            }

            return this.parseResponse(content);
        } catch (error) {
            console.error('MiniMax 调用失败:', error.message);
            throw new Error(`MiniMax 处理失败: ${error.message}`);
        }
    }

    /**
     * 构建 Prompt
     */
    buildPrompt(transcript, videoTitle) {
        return `你是一个专业的 AI 内容翻译和提炼助手。请将以下 YouTube 视频字幕翻译成中文，并提炼核心内容。

视频标题: ${videoTitle || '未知'}

字幕内容:
${transcript}

请按照以下 JSON 格式输出（只输出 JSON，不要其他内容）:
{
  "title": "视频标题的中文翻译",
  "summary": "详细的中文摘要，3-5段，每段2-3句话，全面概括视频的主要内容",
  "keyPoints": [
    "核心要点1：详细说明",
    "核心要点2：详细说明",
    "核心要点3：详细说明"
  ],
  "keywords": ["关键词1", "关键词2", "关键词3"]
}

要求:
1. 摘要要详细且有条理，不要过于简短
2. 核心要点要提炼出5-8个，每个要点要有详细说明
3. 关键词要准确反映视频主题
4. 翻译要准确流畅，符合中文表达习惯`;
    }

    /**
     * 解析 LLM 返回的 JSON 响应
     */
    parseResponse(content) {
        try {
            // 尝试提取 JSON（可能包含在 markdown 代码块中）
            let jsonStr = content.trim();

            // 移除可能的 markdown 代码块标记
            if (jsonStr.startsWith('```json')) {
                jsonStr = jsonStr.replace(/```json\n?/g, '').replace(/```\n?$/g, '');
            } else if (jsonStr.startsWith('```')) {
                jsonStr = jsonStr.replace(/```\n?/g, '');
            }

            const parsed = JSON.parse(jsonStr);

            // 验证必需字段
            if (!parsed.title || !parsed.summary || !parsed.keyPoints) {
                throw new Error('LLM 返回的 JSON 缺少必需字段');
            }

            return {
                success: true,
                data: {
                    title: parsed.title,
                    summary: parsed.summary,
                    keyPoints: Array.isArray(parsed.keyPoints) ? parsed.keyPoints : [],
                    keywords: Array.isArray(parsed.keywords) ? parsed.keywords : []
                }
            };
        } catch (error) {
            console.error('解析 LLM 响应失败:', error.message);
            console.error('原始内容:', content);

            // 返回失败但包含原始内容
            return {
                success: false,
                error: error.message,
                rawContent: content
            };
        }
    }
}

export default LLMService;
