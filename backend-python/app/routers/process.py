from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from app.config import get_config
from app.services.youtube import youtube_service
from app.services.llm import create_llm_service
from app.services.obsidian import create_obsidian_service
from app.services.database import create_database_service
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


class ManualProcessRequest(BaseModel):
    type: Optional[str] = 'video'  # 'video', 'channel', 'all'
    videoId: Optional[str] = None  # 兼容前端字段名
    video_id: Optional[str] = None
    channelId: Optional[str] = None  # 兼容前端字段名
    channel_id: Optional[str] = None
    startDate: Optional[str] = None  # 开始日期 YYYY-MM-DD
    endDate: Optional[str] = None    # 结束日期 YYYY-MM-DD


@router.post("/manual")
async def manual_process(request: ManualProcessRequest):
    """手动触发处理"""
    config = get_config()
    
    # 初始化服务
    llm_service = create_llm_service(config.llm)
    obsidian_service = create_obsidian_service(config.obsidian.vault_path)
    db_service = create_database_service(config.database.path)
    
    # 兼容前端字段名
    video_id = request.video_id or request.videoId
    channel_id = request.channel_id or request.channelId
    
    if request.type == 'video' and video_id:
        # 处理单个视频
        result = await process_single_video(
            video_id,
            llm_service,
            obsidian_service,
            db_service
        )
        return result
    
    elif request.type == 'channel' and channel_id:
        # 处理频道
        channel = next(
            (c for c in config.channels if c.id == channel_id),
            None
        )
        if not channel:
            raise HTTPException(status_code=404, detail="频道未找到")
        
        # 解析日期范围
        start_date = None
        end_date = None
        if request.startDate:
            try:
                from datetime import datetime
                start_date = datetime.strptime(request.startDate, '%Y-%m-%d')
            except:
                pass
        if request.endDate:
            try:
                from datetime import datetime
                end_date = datetime.strptime(request.endDate, '%Y-%m-%d')
            except:
                pass
        
        # 获取频道视频列表
        logger.info(f"获取频道 {channel.name} 的视频列表...")
        videos_result = await youtube_service.get_channel_videos(
            channel_id,
            start_date,
            end_date,
            max_results=50
        )
        
        if not videos_result['success']:
            return videos_result
        
        videos = videos_result['videos']
        if not videos:
            return {
                'success': False,
                'error': '该频道在指定日期范围内没有视频'
            }
        
        logger.info(f"找到 {len(videos)} 个视频，开始处理...")
        
        # 批量处理视频
        processed = 0
        failed = 0
        
        for video in videos[:10]:  # 限制一次最多处理 10 个视频
            try:
                result = await process_single_video(
                    video['video_id'],
                    llm_service,
                    obsidian_service,
                    db_service
                )
                if result['success']:
                    processed += 1
                else:
                    failed += 1
            except Exception as e:
                logger.error(f"处理视频 {video['video_id']} 失败: {e}")
                failed += 1
        
        return {
            'success': True,
            'processedVideos': processed,
            'failedVideos': failed,
            'totalVideos': len(videos)
        }
    
    else:
        raise HTTPException(
            status_code=400, 
            detail=f"缺少必需参数。type={request.type}, videoId={video_id}, channelId={channel_id}"
        )


async def process_single_video(
    video_id: str,
    llm_service,
    obsidian_service,
    db_service
):
    """处理单个视频"""
    logger.info(f"🎬 开始处理视频: {video_id}")
    
    try:
        # 1. 获取字幕(优先使用缓存)
        logger.info("正在获取字幕...")
        transcript_result = await youtube_service.get_transcript(video_id, db_service=db_service)
        
        if not transcript_result['success']:
            logger.error(f"字幕获取失败: {transcript_result.get('error')}")
            return transcript_result
        
        logger.info(f"✅ 字幕获取成功: {len(transcript_result['transcript'])} 字符")
        
        # 2. LLM 翻译和提炼
        logger.info("正在翻译和提炼内容...")
        llm_result = await llm_service.translate_and_summarize(
            transcript_result['transcript'],
            ""  # 视频标题可以从 oEmbed 获取
        )
        
        if not llm_result['success']:
            logger.error(f"LLM 处理失败: {llm_result.get('error')}")
            return llm_result
        
        logger.info("✅ 内容提炼完成")
        
        # 3. 保存到 Obsidian
        logger.info("正在保存笔记...")
        video_info = {
            'video_id': transcript_result['video_id'],
            'title': llm_result['data']['title'],
            'author': '未知频道',
            'url': f"https://www.youtube.com/watch?v={transcript_result['video_id']}"
        }
        
        save_result = await obsidian_service.save_note(
            video_info,
            llm_result['data']
        )
        
        if not save_result['success']:
            logger.error(f"保存笔记失败: {save_result.get('error')}")
            return save_result
        
        logger.info(f"✅ 笔记已保存: {save_result['filename']}")
        
        # 4. 记录到数据库
        db_service.mark_as_processed({
            'video_id': transcript_result['video_id'],
            'title': llm_result['data']['title'],
            'channel_name': '未知频道',
            'channel_id': '',
            'obsidian_path': save_result['file_path'],
            'status': 'success'
        })
        
        logger.info(f"✅ 视频处理完成: {save_result['filename']}")
        
        return {
            'success': True,
            'video_id': transcript_result['video_id'],
            'title': llm_result['data']['title'],
            'obsidian_path': save_result['file_path']
        }
        
    except Exception as e:
        logger.error(f"处理失败: {e}", exc_info=True)
        return {
            'success': False,
            'error': str(e)
        }


@router.get("/status")
async def get_status():
    """获取调度器状态"""
    config = get_config()
    return {
        'success': True,
        'is_running': True,  # TODO: 实际状态
        'enabled': config.scheduler.enabled,
        'cron_expression': f"{config.scheduler.cron_minute} {config.scheduler.cron_hour} * * *"
    }


@router.get("/history")
async def get_history(limit: int = 50, offset: int = 0):
    """获取处理历史"""
    config = get_config()
    db_service = create_database_service(config.database.path)
    
    history = db_service.get_processing_history(limit, offset)
    stats = db_service.get_stats()
    
    return {
        'success': True,
        'history': history,
        'stats': stats
    }
