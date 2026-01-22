import cron from 'node-cron';
import youtubeService from './youtube.service.js';
import LLMService from './llm.service.js';
import ObsidianService from './obsidian.service.js';
import DatabaseService from './database.service.js';

class SchedulerService {
    constructor(config) {
        this.config = config;
        this.isRunning = false;
        this.task = null;

        // 初始化服务
        this.llmService = new LLMService(config.llm);
        this.obsidianService = new ObsidianService(config.obsidian.vaultPath);
        this.dbService = new DatabaseService(config.database.path);
    }

    /**
     * 启动定时任务
     */
    start() {
        if (!this.config.scheduler.enabled) {
            console.log('⏸️  定时任务已禁用');
            return;
        }

        const cronExpression = this.config.scheduler.cron;

        this.task = cron.schedule(cronExpression, async () => {
            console.log(`\n⏰ 定时任务触发 - ${new Date().toLocaleString('zh-CN')}`);
            await this.processAllChannels();
        });

        console.log(`✅ 定时任务已启动，执行时间: ${cronExpression}`);
        this.isRunning = true;
    }

    /**
     * 停止定时任务
     */
    stop() {
        if (this.task) {
            this.task.stop();
            this.isRunning = false;
            console.log('⏹️  定时任务已停止');
        }
    }

    /**
     * 处理所有配置的频道
     */
    async processAllChannels() {
        const channels = this.config.channels || [];

        if (channels.length === 0) {
            console.log('⚠️  没有配置任何频道');
            return {
                success: false,
                message: '没有配置任何频道'
            };
        }

        console.log(`\n📺 开始处理 ${channels.length} 个频道...\n`);

        const results = [];
        for (const channel of channels) {
            const result = await this.processChannel(channel);
            results.push(result);
        }

        const summary = {
            total: results.length,
            success: results.filter(r => r.success).length,
            failed: results.filter(r => !r.success).length,
            processedVideos: results.reduce((sum, r) => sum + (r.processedCount || 0), 0)
        };

        console.log(`\n✅ 所有频道处理完成:`);
        console.log(`   - 成功: ${summary.success}/${summary.total}`);
        console.log(`   - 处理视频数: ${summary.processedVideos}`);

        return summary;
    }

    /**
     * 处理单个频道
     */
    async processChannel(channel, maxVideos = 5) {
        console.log(`\n📺 处理频道: ${channel.name} (${channel.id})`);

        try {
            // 获取频道最新视频
            const videosResult = await youtubeService.getChannelVideos(channel.id, maxVideos);

            if (!videosResult.success) {
                console.error(`❌ 获取频道视频失败: ${videosResult.error}`);
                return {
                    success: false,
                    channelId: channel.id,
                    error: videosResult.error
                };
            }

            const videos = videosResult.videos;
            console.log(`   找到 ${videos.length} 个视频`);

            let processedCount = 0;
            let skippedCount = 0;

            for (const video of videos) {
                // 检查是否已处理
                if (this.dbService.isProcessed(video.videoId)) {
                    console.log(`   ⏭️  跳过已处理: ${video.title}`);
                    skippedCount++;
                    continue;
                }

                // 处理视频
                const result = await this.processVideo(video.videoId, channel);
                if (result.success) {
                    processedCount++;
                }
            }

            console.log(`   ✅ 频道处理完成: 新处理 ${processedCount} 个，跳过 ${skippedCount} 个`);

            return {
                success: true,
                channelId: channel.id,
                channelName: channel.name,
                processedCount,
                skippedCount
            };
        } catch (error) {
            console.error(`❌ 处理频道失败: ${error.message}`);
            return {
                success: false,
                channelId: channel.id,
                error: error.message
            };
        }
    }

    /**
     * 处理单个视频
     */
    async processVideo(videoId, channelInfo = null) {
        console.log(`\n   🎬 处理视频: ${videoId}`);

        let videoInfo = null; // 在外层定义，确保 catch 块可以访问

        try {
            // 1. 获取视频信息
            videoInfo = await youtubeService.getVideoInfo(videoId);
            if (!videoInfo.success) {
                throw new Error(`获取视频信息失败: ${videoInfo.error}`);
            }

            console.log(`      标题: ${videoInfo.title}`);

            // 2. 获取字幕
            console.log(`      正在获取字幕...`);
            const transcriptResult = await youtubeService.getVideoTranscript(videoId, 'en', this.config.youtube?.apiKey);

            if (!transcriptResult.success) {
                // 记录失败（使用 try-catch 处理可能的重复插入）
                try {
                    this.dbService.markAsProcessed({
                        videoId,
                        title: videoInfo.title,
                        channelName: channelInfo?.name || videoInfo.author,
                        channelId: channelInfo?.id || '',
                        status: 'failed',
                        errorMessage: `无字幕: ${transcriptResult.error}`
                    });
                } catch (dbError) {
                    // 如果已存在记录，忽略错误
                    if (!dbError.message.includes('UNIQUE constraint')) {
                        console.error(`      数据库错误: ${dbError.message}`);
                    }
                }

                console.log(`      ⚠️  ${transcriptResult.error}`);
                return {
                    success: false,
                    videoId,
                    error: transcriptResult.error
                };
            }

            console.log(`      ✅ 字幕获取成功 (${transcriptResult.language})`);

            // 3. LLM 翻译和提炼
            console.log(`      正在翻译和提炼内容...`);
            const llmResult = await this.llmService.translateAndSummarize(
                transcriptResult.transcript,
                videoInfo.title
            );

            if (!llmResult.success) {
                throw new Error(`LLM 处理失败: ${llmResult.error}`);
            }

            console.log(`      ✅ 内容提炼完成`);

            // 4. 保存到 Obsidian
            console.log(`      正在保存笔记...`);
            const saveResult = await this.obsidianService.saveNote(
                {
                    videoId,
                    title: videoInfo.title,
                    author: channelInfo?.name || videoInfo.author,
                    url: `https://www.youtube.com/watch?v=${videoId}`
                },
                llmResult.data
            );

            if (!saveResult.success) {
                throw new Error(`保存笔记失败: ${saveResult.error}`);
            }

            console.log(`      ✅ 笔记已保存: ${saveResult.filename}`);

            // 5. 记录到数据库（使用 try-catch 处理可能的重复插入）
            try {
                this.dbService.markAsProcessed({
                    videoId,
                    title: videoInfo.title,
                    channelName: channelInfo?.name || videoInfo.author,
                    channelId: channelInfo?.id || '',
                    obsidianPath: saveResult.filePath,
                    status: 'success'
                });
            } catch (dbError) {
                // 如果已存在记录，只记录警告
                if (dbError.message.includes('UNIQUE constraint')) {
                    console.log(`      ⚠️  视频已在数据库中，跳过记录`);
                } else {
                    throw dbError; // 其他数据库错误继续抛出
                }
            }

            return {
                success: true,
                videoId,
                title: videoInfo.title,
                obsidianPath: saveResult.filePath
            };
        } catch (error) {
            console.error(`      ❌ 处理失败: ${error.message}`);

            // 记录失败（使用 try-catch 处理可能的重复插入）
            try {
                this.dbService.markAsProcessed({
                    videoId,
                    title: videoInfo?.title || 'Unknown',
                    channelName: channelInfo?.name || '',
                    channelId: channelInfo?.id || '',
                    status: 'failed',
                    errorMessage: error.message
                });
            } catch (dbError) {
                // 如果已存在记录，忽略错误
                if (!dbError.message.includes('UNIQUE constraint')) {
                    console.error(`      数据库错误: ${dbError.message}`);
                }
            }

            return {
                success: false,
                videoId,
                error: error.message
            };
        }
    }

    /**
     * 获取调度器状态
     */
    getStatus() {
        return {
            isRunning: this.isRunning,
            cronExpression: this.config.scheduler.cron,
            enabled: this.config.scheduler.enabled
        };
    }
}

export default SchedulerService;
