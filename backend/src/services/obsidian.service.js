import fs from 'fs';
import path from 'path';

class ObsidianService {
    constructor(vaultPath) {
        this.vaultPath = vaultPath;
        this.ensureDirectoryExists();
    }

    /**
     * 确保 Obsidian 目录存在
     */
    ensureDirectoryExists() {
        if (!fs.existsSync(this.vaultPath)) {
            fs.mkdirSync(this.vaultPath, { recursive: true });
            console.log(`创建 Obsidian 目录: ${this.vaultPath}`);
        }
    }

    /**
     * 生成 Markdown 笔记
     */
    generateMarkdown(videoInfo, processedContent) {
        const { videoId, title, author, url } = videoInfo;
        const { title: translatedTitle, summary, keyPoints, keywords } = processedContent;

        const now = new Date();
        const dateStr = now.toISOString().split('T')[0]; // YYYY-MM-DD
        const timeStr = now.toLocaleString('zh-CN', { timeZone: 'Asia/Shanghai' });

        // 构建 YAML frontmatter
        const frontmatter = `---
title: ${translatedTitle || title}
date: ${dateStr}
channel: ${author || '未知频道'}
video_id: ${videoId}
video_url: ${url}
tags: [YouTube, AI${keywords.length > 0 ? ', ' + keywords.join(', ') : ''}]
---`;

        // 构建主要内容
        const content = `
# ${translatedTitle || title}

## 📝 摘要

${summary}

## 🎯 核心要点

${keyPoints.map((point, index) => `${index + 1}. ${point}`).join('\n\n')}

## 🔗 原文链接

[观看视频](${url})

---

*📅 处理时间: ${timeStr}*  
*🤖 由 AI 自动翻译和提炼*
`;

        return frontmatter + '\n' + content;
    }

    /**
     * 保存笔记到 Obsidian
     */
    async saveNote(videoInfo, processedContent) {
        try {
            const markdown = this.generateMarkdown(videoInfo, processedContent);

            // 生成文件名（使用日期 + 视频标题）
            const dateStr = new Date().toISOString().split('T')[0];
            const sanitizedTitle = this.sanitizeFilename(processedContent.title || videoInfo.title);
            const filename = `${dateStr}-${sanitizedTitle}.md`;
            const filePath = path.join(this.vaultPath, filename);

            // 检查文件是否已存在
            if (fs.existsSync(filePath)) {
                console.log(`文件已存在，将覆盖: ${filename}`);
            }

            // 写入文件
            fs.writeFileSync(filePath, markdown, 'utf-8');

            console.log(`✅ 笔记已保存: ${filePath}`);

            return {
                success: true,
                filePath,
                filename
            };
        } catch (error) {
            console.error('保存笔记失败:', error.message);
            return {
                success: false,
                error: error.message
            };
        }
    }

    /**
     * 清理文件名（移除非法字符）
     */
    sanitizeFilename(filename) {
        return filename
            .replace(/[<>:"/\\|?*]/g, '') // 移除非法字符
            .replace(/\s+/g, '-') // 空格替换为连字符
            .substring(0, 100); // 限制长度
    }

    /**
     * 获取已保存的笔记列表
     */
    getSavedNotes(limit = 20) {
        try {
            const files = fs.readdirSync(this.vaultPath)
                .filter(file => file.endsWith('.md'))
                .map(file => ({
                    filename: file,
                    path: path.join(this.vaultPath, file),
                    createdAt: fs.statSync(path.join(this.vaultPath, file)).birthtime
                }))
                .sort((a, b) => b.createdAt - a.createdAt)
                .slice(0, limit);

            return {
                success: true,
                notes: files
            };
        } catch (error) {
            console.error('获取笔记列表失败:', error.message);
            return {
                success: false,
                error: error.message,
                notes: []
            };
        }
    }
}

export default ObsidianService;
