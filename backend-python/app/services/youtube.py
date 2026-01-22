import yt_dlp
import re
from typing import Optional, List, Dict
from datetime import datetime
import logging
import json

logger = logging.getLogger(__name__)


class YouTubeService:
    """YouTube 字幕获取服务（使用 yt-dlp）"""
    
    @staticmethod
    def extract_video_id(url_or_id: str) -> str:
        """从 URL 或 ID 提取视频 ID"""
        # 如果已经是 ID 格式
        if re.match(r'^[a-zA-Z0-9_-]{11}$', url_or_id):
            return url_or_id
        
        # 从 URL 提取
        patterns = [
            r'(?:youtube\.com/watch\?v=|youtu\.be/)([a-zA-Z0-9_-]{11})',
            r'youtube\.com/embed/([a-zA-Z0-9_-]{11})',
            r'youtube\.com/v/([a-zA-Z0-9_-]{11})'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url_or_id)
            if match:
                return match.group(1)
        
        raise ValueError(f'无效的 YouTube 视频 URL 或 ID: {url_or_id}')
    
    async def get_transcript(
        self, 
        video_id: str, 
        languages: Optional[List[str]] = None,
        db_service = None
    ) -> Dict:
        """
        获取视频字幕（优先使用缓存）
        
        Args:
            video_id: 视频 ID 或 URL
            languages: 语言优先级列表
            db_service: 数据库服务实例（用于缓存）
        
        Returns:
            包含字幕内容的字典
        """
        if languages is None:
            languages = ['en', 'zh-Hans', 'zh-Hant', 'zh']
        
        try:
            vid = self.extract_video_id(video_id)
            
            # 1. 尝试从缓存读取
            if db_service:
                cached = db_service.get_transcript(vid)
                if cached:
                    logger.info(f"✅ 使用缓存的字幕: {vid}")
                    return {
                        'success': True,
                        'video_id': vid,
                        'transcript': cached['original_transcript'],
                        'language': cached['original_language'],
                        'from_cache': True
                    }
            
            # 2. 缓存未命中，调用 API 获取
            logger.info(f"正在从 API 获取视频 {vid} 的字幕...")
            
            # 配置 yt-dlp
            ydl_opts = {
                'skip_download': True,
                'writesubtitles': True,
                'writeautomaticsub': True,
                'subtitleslangs': languages,
                'quiet': True,
                'no_warnings': True
            }
            
            url = f'https://www.youtube.com/watch?v={vid}'
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
                
                # 获取字幕
                subtitles = info.get('subtitles', {})
                automatic_captions = info.get('automatic_captions', {})
                
                # 合并字幕源
                all_subs = {**automatic_captions, **subtitles}
                
                if not all_subs:
                    raise ValueError("该视频没有可用的字幕")
                
                # 按语言优先级选择字幕
                selected_lang = None
                selected_sub = None
                
                for lang in languages:
                    if lang in all_subs:
                        selected_lang = lang
                        selected_sub = all_subs[lang]
                        break
                
                # 如果没找到，使用第一个可用的
                if not selected_sub:
                    selected_lang = list(all_subs.keys())[0]
                    selected_sub = all_subs[selected_lang]
                
                logger.info(f"✅ 找到 {selected_lang} 字幕")
                
                # 下载字幕内容
                subtitle_url = None
                for fmt in selected_sub:
                    if fmt['ext'] in ['vtt', 'srv3', 'srv2', 'srv1']:
                        subtitle_url = fmt['url']
                        break
                
                if not subtitle_url:
                    raise ValueError("无法获取字幕 URL")
                
                # 下载字幕文本
                import httpx
                async with httpx.AsyncClient() as client:
                    response = await client.get(subtitle_url)
                    subtitle_text = response.text
                
                # 解析 VTT 格式
                transcript = self._parse_vtt(subtitle_text)
                full_text = ' '.join(transcript)
                
                logger.info(f"✅ 字幕获取成功，共 {len(transcript)} 个片段，总长度 {len(full_text)} 字符")
                
                result = {
                    'success': True,
                    'video_id': vid,
                    'transcript': full_text,
                    'segments': transcript,
                    'language': selected_lang,
                    'from_cache': False
                }
                
                # 3. 保存到缓存
                if db_service:
                    try:
                        db_service.save_transcript({
                            'video_id': vid,
                            'original_transcript': full_text,
                            'original_language': selected_lang,
                            'segments': json.dumps(transcript, ensure_ascii=False)
                        })
                    except Exception as e:
                        logger.warning(f"保存字幕缓存失败: {e}")
                
                return result
                
        except Exception as e:
            logger.error(f"获取字幕失败: {e}", exc_info=True)
            return {
                'success': False,
                'video_id': self.extract_video_id(video_id),
                'error': str(e)
            }
    
    def _parse_vtt(self, vtt_content: str) -> List[str]:
        """解析 VTT 格式字幕"""
        lines = vtt_content.split('\n')
        transcript = []
        
        for line in lines:
            line = line.strip()
            # 跳过时间戳和空行
            if not line or line.startswith('WEBVTT') or '-->' in line or line.isdigit():
                continue
            # 移除 HTML 标签
            line = re.sub(r'<[^>]+>', '', line)
            if line:
                transcript.append(line)
        
        return transcript
    
    async def get_channel_videos(
        self,
        channel_id: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        max_results: int = 50
    ) -> Dict:
        """
        获取频道视频列表（支持日期过滤）
        
        Args:
            channel_id: 频道 ID
            start_date: 开始日期
            end_date: 结束日期
            max_results: 最大结果数
        
        Returns:
            包含视频列表的字典
        """
        try:
            logger.info(f"正在获取频道 {channel_id} 的视频列表...")
            
            # 构建日期过滤参数
            date_filter = ''
            if start_date and end_date:
                # yt-dlp 支持日期范围过滤
                date_filter = f'&dateafter={start_date.strftime("%Y%m%d")}&datebefore={end_date.strftime("%Y%m%d")}'
            elif start_date:
                date_filter = f'&dateafter={start_date.strftime("%Y%m%d")}'
            elif end_date:
                date_filter = f'&datebefore={end_date.strftime("%Y%m%d")}'
            
            ydl_opts = {
                'extract_flat': True,
                'quiet': True,
                'no_warnings': True,
                'playlistend': max_results
            }
            
            url = f'https://www.youtube.com/channel/{channel_id}/videos'
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
                
                if not info or 'entries' not in info:
                    return {
                        'success': False,
                        'error': '无法获取频道视频列表'
                    }
                
                videos = []
                for entry in info['entries']:
                    if not entry:
                        continue
                    
                    # 获取视频发布日期
                    upload_date = entry.get('upload_date')
                    if upload_date:
                        try:
                            video_date = datetime.strptime(upload_date, '%Y%m%d')
                            
                            # 日期过滤
                            if start_date and video_date < start_date:
                                continue
                            if end_date and video_date > end_date:
                                continue
                        except:
                            pass
                    
                    videos.append({
                        'video_id': entry.get('id'),
                        'title': entry.get('title', 'Unknown'),
                        'url': entry.get('url', f"https://www.youtube.com/watch?v={entry.get('id')}"),
                        'upload_date': upload_date
                    })
                
                logger.info(f"✅ 找到 {len(videos)} 个视频")
                
                return {
                    'success': True,
                    'channel_id': channel_id,
                    'videos': videos
                }
                
        except Exception as e:
            logger.error(f"获取频道视频失败: {e}", exc_info=True)
            return {
                'success': False,
                'channel_id': channel_id,
                'error': str(e)
            }


# 单例
youtube_service = YouTubeService()
