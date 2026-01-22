import os
from pathlib import Path
from datetime import datetime
from typing import Dict
import logging

logger = logging.getLogger(__name__)


class ObsidianService:
    """Obsidian 笔记生成和保存服务"""
    
    def __init__(self, vault_path: str):
        self.vault_path = Path(vault_path)
        self._ensure_directory_exists()
    
    def _ensure_directory_exists(self):
        """确保目录存在"""
        self.vault_path.mkdir(parents=True, exist_ok=True)
        logger.info(f"Obsidian 目录: {self.vault_path}")
    
    def generate_markdown(
        self, 
        video_info: Dict, 
        processed_content: Dict
    ) -> str:
        """生成 NotebookLM 风格的 Markdown 笔记"""
        video_id = video_info['video_id']
        title = video_info['title']
        author = video_info.get('author', '未知频道')
        url = video_info['url']
        
        # 新的数据结构
        translated_title = processed_content['title']
        introduction = processed_content.get('introduction', '')
        thematic_analysis = processed_content.get('thematicAnalysis', [])
        insights = processed_content.get('insights', [])
        metaphor_summary = processed_content.get('metaphorSummary', '')
        keywords = processed_content.get('keywords', [])
        actionable_steps = processed_content.get('actionableSteps', [])
        resources = processed_content.get('resources', [])
        
        # 当前时间
        now = datetime.now()
        date_str = now.strftime('%Y-%m-%d')
        time_str = now.strftime('%Y-%m-%d %H:%M:%S')
        
        # YAML frontmatter
        frontmatter = f"""---
title: {translated_title}
date: {date_str}
channel: {author}
video_id: {video_id}
video_url: {url}
tags: [YouTube, {', '.join(keywords[:5]) if keywords else ''}]
---"""
        
        # 主题化分析格式化
        thematic_sections = ""
        if thematic_analysis:
            for i, item in enumerate(thematic_analysis, 1):
                theme = item.get('theme', f'主题 {i}')
                content = item.get('content', '')
                thematic_sections += f"""
### {i}. {theme}

{content}

"""
        
        # 洞察提炼格式化
        insights_section = ""
        if insights:
            insights_text = '\n\n'.join([f"**{i+1}.** {insight}" for i, insight in enumerate(insights)])
            insights_section = f"""
## 💡 深度洞察

{insights_text}

"""
        
        # 比喻总结格式化
        metaphor_section = ""
        if metaphor_summary:
            metaphor_section = f"""
## 🎭 总结升华

> {metaphor_summary}

"""
        
        # 操作步骤格式化
        steps_section = ""
        if actionable_steps and len(actionable_steps) > 0:
            steps_text = '\n\n'.join([
                f"**步骤 {i+1}**: {step}" 
                for i, step in enumerate(actionable_steps)
            ])
            steps_section = f"""
## 🛠️ 操作步骤

{steps_text}

"""
        
        # 资源链接格式化
        resources_section = ""
        if resources and len(resources) > 0:
            resources_text = '\n'.join([f"- {resource}" for resource in resources])
            resources_section = f"""
## 📚 相关资源

{resources_text}

"""
        
        # 主要内容
        content = f"""
# {translated_title}

> 📺 **频道**: {author}  
> 📅 **日期**: {date_str}  
> 🏷️ **标签**: {', '.join(keywords) if keywords else 'YouTube'}

---

## 📖 引言

{introduction}

---

## 🎯 主题分析

{thematic_sections}
{insights_section}{metaphor_section}{steps_section}{resources_section}

---

## 🔗 原文链接

[🎬 观看视频]({url})

---

<div align="center">
  <sub>📅 处理时间: {time_str}</sub><br>
  <sub>🤖 由 AI 自动翻译和提炼（NotebookLM 风格）</sub>
</div>
"""
        
        return frontmatter + '\n' + content
    
    async def save_note(
        self, 
        video_info: Dict, 
        processed_content: Dict
    ) -> Dict:
        """保存笔记到 Obsidian"""
        try:
            markdown = self.generate_markdown(video_info, processed_content)
            
            # 生成文件名
            date_str = datetime.now().strftime('%Y-%m-%d')
            title = processed_content.get('title', video_info['title'])
            sanitized_title = self._sanitize_filename(title)
            filename = f"{date_str}-{sanitized_title}.md"
            file_path = self.vault_path / filename
            
            # 写入文件
            file_path.write_text(markdown, encoding='utf-8')
            
            logger.info(f"✅ 笔记已保存: {filename}")
            
            return {
                'success': True,
                'file_path': str(file_path),
                'filename': filename
            }
            
        except Exception as e:
            logger.error(f"保存笔记失败: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _sanitize_filename(self, filename: str) -> str:
        """清理文件名"""
        # 移除非法字符
        illegal_chars = '<>:"/\\|?*'
        for char in illegal_chars:
            filename = filename.replace(char, '')
        
        # 空格替换为连字符
        filename = filename.replace(' ', '-')
        
        # 限制长度
        return filename[:100]


def create_obsidian_service(vault_path: str) -> ObsidianService:
    """创建 Obsidian 服务实例"""
    return ObsidianService(vault_path)
