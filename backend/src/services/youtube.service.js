import { google } from 'googleapis';
import axios from 'axios';

class YouTubeService {
    constructor() {
        this.youtube = null;
    }

    /**
     * 初始化 YouTube API 客户端
     */
    initYouTubeAPI(apiKey) {
        if (!this.youtube && apiKey) {
            this.youtube = google.youtube({
                version: 'v3',
                auth: apiKey
            });
        }
        return this.youtube;
    }

    /**
     * 从视频 URL 或 ID 提取视频 ID
     */
    extractVideoId(urlOrId) {
        // 如果已经是 ID 格式，直接返回
        if (/^[a-zA-Z0-9_-]{11}$/.test(urlOrId)) {
            return urlOrId;
        }

        // 从 URL 中提取 ID
        const patterns = [
            /(?:youtube\.com\/watch\?v=|youtu\.be\/)([a-zA-Z0-9_-]{11})/,
            /youtube\.com\/embed\/([a-zA-Z0-9_-]{11})/,
            /youtube\.com\/v\/([a-zA-Z0-9_-]{11})/
        ];

        for (const pattern of patterns) {
            const match = urlOrId.match(pattern);
            if (match) {
                return match[1];
            }
        }

        throw new Error('无效的 YouTube 视频 URL 或 ID');
    }

    /**
     * 获取视频字幕（使用官方 YouTube API）
     */
    async getVideoTranscript(videoId, language = 'en', apiKey = null) {
        try {
            const id = this.extractVideoId(videoId);
            console.log(`正在获取视频 ${id} 的字幕...`);

            if (!apiKey) {
                throw new Error('YouTube API Key 未配置，请在 config.yaml 中添加 youtube.apiKey');
            }

            // 初始化 API 客户端
            const youtube = this.initYouTubeAPI(apiKey);

            // 1. 获取字幕列表
            const captionsResponse = await youtube.captions.list({
                part: ['snippet'],
                videoId: id
            });

            const captions = captionsResponse.data.items;

            if (!captions || captions.length === 0) {
                throw new Error('该视频没有可用的字幕');
            }

            console.log(`找到 ${captions.length} 个字幕轨道`);

            // 2. 选择字幕轨道
            let selectedCaption = captions.find(cap =>
                cap.snippet.language === language || cap.snippet.language.startsWith(language)
            );

            if (!selectedCaption) {
                selectedCaption = captions[0];
                console.log(`未找到 ${language} 字幕，使用 ${selectedCaption.snippet.language} 字幕`);
            } else {
                console.log(`使用 ${selectedCaption.snippet.language} 字幕`);
            }

            // 3. 下载字幕
            const downloadResponse = await youtube.captions.download({
                id: selectedCaption.id,
                tfmt: 'srt'  // 使用 SRT 格式
            });

            const srtContent = downloadResponse.data;

            // 4. 解析 SRT 格式
            const segments = this.parseSRT(srtContent);
            const fullText = segments.join(' ');

            console.log(`✅ 字幕获取成功，共 ${segments.length} 个片段，总长度 ${fullText.length} 字符`);

            return {
                success: true,
                videoId: id,
                transcript: fullText,
                segments: segments,
                language: selectedCaption.snippet.language
            };
        } catch (error) {
            console.error('获取字幕失败:', error.message);

            // 提供更友好的错误信息
            let errorMessage = error.message;
            if (error.message.includes('API Key')) {
                errorMessage = 'YouTube API Key 未配置或无效';
            } else if (error.message.includes('quotaExceeded')) {
                errorMessage = 'YouTube API 配额已用完，请明天再试';
            } else if (error.message.includes('forbidden')) {
                errorMessage = '无权限下载该视频的字幕（仅限视频所有者）';
            }

            return {
                success: false,
                videoId: this.extractVideoId(videoId),
                error: errorMessage
            };
        }
    }

    /**
     * 解析 SRT 格式字幕
     */
    parseSRT(srtContent) {
        const lines = srtContent.split('\n');
        const segments = [];
        let currentText = '';

        for (let i = 0; i < lines.length; i++) {
            const line = lines[i].trim();

            // 跳过序号和时间戳
            if (/^\d+$/.test(line) || /\d{2}:\d{2}:\d{2}/.test(line)) {
                continue;
            }

            // 空行表示一个字幕块结束
            if (line === '') {
                if (currentText) {
                    segments.push(currentText);
                    currentText = '';
                }
            } else {
                currentText += (currentText ? ' ' : '') + line;
            }
        }

        // 添加最后一个片段
        if (currentText) {
            segments.push(currentText);
        }

        return segments;
    }

    /**
     * 获取频道的最新视频列表（使用 YouTube API）
     */
    async getChannelVideos(channelId, maxResults = 10, apiKey = null) {
        try {
            if (!apiKey) {
                // 如果没有 API Key，回退到 RSS 方式
                return await this.getChannelVideosViaRSS(channelId, maxResults);
            }

            const youtube = this.initYouTubeAPI(apiKey);

            // 获取频道的上传播放列表 ID
            const channelResponse = await youtube.channels.list({
                part: ['contentDetails'],
                id: channelId
            });

            if (!channelResponse.data.items || channelResponse.data.items.length === 0) {
                throw new Error('频道未找到');
            }

            const uploadsPlaylistId = channelResponse.data.items[0].contentDetails.relatedPlaylists.uploads;

            // 获取播放列表中的视频
            const playlistResponse = await youtube.playlistItems.list({
                part: ['snippet'],
                playlistId: uploadsPlaylistId,
                maxResults: maxResults
            });

            const videos = playlistResponse.data.items.map(item => ({
                videoId: item.snippet.resourceId.videoId,
                title: item.snippet.title,
                publishedAt: item.snippet.publishedAt,
                url: `https://www.youtube.com/watch?v=${item.snippet.resourceId.videoId}`
            }));

            return {
                success: true,
                channelId,
                videos
            };
        } catch (error) {
            console.error('获取频道视频失败:', error.message);

            // 如果 API 失败，回退到 RSS
            if (!apiKey || error.message.includes('quota')) {
                console.log('回退到 RSS 方式获取频道视频...');
                return await this.getChannelVideosViaRSS(channelId, maxResults);
            }

            return {
                success: false,
                channelId,
                error: error.message,
                videos: []
            };
        }
    }

    /**
     * 通过 RSS 获取频道视频（备用方案）
     */
    async getChannelVideosViaRSS(channelId, maxResults = 10) {
        try {
            if (channelId.startsWith('@')) {
                throw new Error('请使用频道 ID 而不是用户名');
            }

            if (!channelId.startsWith('UC')) {
                throw new Error('无效的频道 ID 格式');
            }

            const feedUrl = `https://www.youtube.com/feeds/videos.xml?channel_id=${channelId}`;
            const response = await axios.get(feedUrl);
            const xmlData = response.data;

            const videoPattern = /<yt:videoId>(.*?)<\/yt:videoId>/g;
            const titlePattern = /<title>(.*?)<\/title>/g;
            const publishedPattern = /<published>(.*?)<\/published>/g;

            const videoIds = [...xmlData.matchAll(videoPattern)].map(m => m[1]);
            const titles = [...xmlData.matchAll(titlePattern)].slice(1);
            const publishedDates = [...xmlData.matchAll(publishedPattern)];

            const videos = videoIds.slice(0, maxResults).map((id, index) => ({
                videoId: id,
                title: titles[index] ? titles[index][1] : 'Unknown',
                publishedAt: publishedDates[index] ? publishedDates[index][1] : null,
                url: `https://www.youtube.com/watch?v=${id}`
            }));

            return {
                success: true,
                channelId,
                videos
            };
        } catch (error) {
            return {
                success: false,
                channelId,
                error: error.message,
                videos: []
            };
        }
    }

    /**
     * 获取视频基本信息
     */
    async getVideoInfo(videoId) {
        try {
            const id = this.extractVideoId(videoId);
            const url = `https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v=${id}&format=json`;

            const response = await axios.get(url);
            return {
                success: true,
                videoId: id,
                title: response.data.title,
                author: response.data.author_name,
                thumbnailUrl: response.data.thumbnail_url
            };
        } catch (error) {
            console.error('获取视频信息失败:', error.message);
            return {
                success: false,
                videoId: this.extractVideoId(videoId),
                error: error.message
            };
        }
    }
}

export default new YouTubeService();
