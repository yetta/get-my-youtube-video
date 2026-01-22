from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()


async def daily_process_task():
    """每日定时处理任务"""
    logger.info("=" * 60)
    logger.info("⏰ 定时任务触发")
    logger.info(f"📅 执行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 60)
    
    try:
        from app.config import get_config
        from app.services.youtube import youtube_service
        from app.services.llm import create_llm_service
        from app.services.obsidian import create_obsidian_service
        from app.services.database import create_database_service
        
        config = get_config()
        
        if not config.channels:
            logger.warning("⚠️  没有配置频道，跳过处理")
            return
        
        # 初始化服务
        llm_service = create_llm_service(config.llm)
        obsidian_service = create_obsidian_service(config.obsidian.vault_path)
        db_service = create_database_service(config.database.path)
        
        # 统计
        total_processed = 0
        total_failed = 0
        
        # 处理每个频道
        for channel in config.channels:
            logger.info(f"\n📺 处理频道: {channel.name}")
            
            try:
                # 获取最近 7 天的视频
                start_date = datetime.now() - timedelta(days=7)
                videos_result = await youtube_service.get_channel_videos(
                    channel.id,
                    start_date=start_date,
                    max_results=10  # 每个频道最多处理 10 个视频
                )
                
                if not videos_result['success']:
                    logger.error(f"   ❌ 获取视频列表失败: {videos_result.get('error')}")
                    continue
                
                videos = videos_result['videos']
                logger.info(f"   找到 {len(videos)} 个视频")
                
                # 处理每个视频
                for video in videos:
                    video_id = video['video_id']
                    
                    # 检查是否已处理
                    if db_service.is_processed(video_id):
                        logger.info(f"   ⏭️  跳过已处理: {video['title']}")
                        continue
                    
                    logger.info(f"   🎬 处理: {video['title']}")
                    
                    try:
                        # 获取字幕(优先使用缓存)
                        transcript_result = await youtube_service.get_transcript(video_id, db_service=db_service)
                        if not transcript_result['success']:
                            logger.error(f"      ❌ 字幕获取失败: {transcript_result.get('error')}")
                            db_service.mark_as_processed({
                                'video_id': video_id,
                                'title': video['title'],
                                'channel_name': channel.name,
                                'channel_id': channel.id,
                                'status': 'failed',
                                'error_message': transcript_result.get('error')
                            })
                            total_failed += 1
                            continue
                        
                        # LLM 处理
                        llm_result = await llm_service.translate_and_summarize(
                            transcript_result['transcript'],
                            video['title']
                        )
                        
                        if not llm_result['success']:
                            logger.error(f"      ❌ LLM 处理失败: {llm_result.get('error')}")
                            db_service.mark_as_processed({
                                'video_id': video_id,
                                'title': video['title'],
                                'channel_name': channel.name,
                                'channel_id': channel.id,
                                'status': 'failed',
                                'error_message': llm_result.get('error')
                            })
                            total_failed += 1
                            continue
                        
                        # 保存到 Obsidian
                        video_info = {
                            'video_id': video_id,
                            'title': llm_result['data']['title'],
                            'author': channel.name,
                            'url': video['url']
                        }
                        
                        save_result = await obsidian_service.save_note(
                            video_info,
                            llm_result['data']
                        )
                        
                        if save_result['success']:
                            logger.info(f"      ✅ 处理成功: {save_result['filename']}")
                            db_service.mark_as_processed({
                                'video_id': video_id,
                                'title': llm_result['data']['title'],
                                'channel_name': channel.name,
                                'channel_id': channel.id,
                                'obsidian_path': save_result['file_path'],
                                'status': 'success'
                            })
                            total_processed += 1
                        else:
                            logger.error(f"      ❌ 保存失败: {save_result.get('error')}")
                            total_failed += 1
                    
                    except Exception as e:
                        logger.error(f"      ❌ 处理失败: {e}", exc_info=True)
                        total_failed += 1
            
            except Exception as e:
                logger.error(f"   ❌ 频道处理失败: {e}", exc_info=True)
        
        # 总结
        logger.info("\n" + "=" * 60)
        logger.info("📊 定时任务完成")
        logger.info(f"✅ 成功处理: {total_processed} 个视频")
        logger.info(f"❌ 处理失败: {total_failed} 个视频")
        logger.info("=" * 60)
    
    except Exception as e:
        logger.error(f"❌ 定时任务执行失败: {e}", exc_info=True)


def start_scheduler(config):
    """启动定时任务调度器"""
    if not config.scheduler.enabled:
        logger.info("定时任务已禁用")
        return
    
    # 添加定时任务
    trigger = CronTrigger(
        hour=config.scheduler.cron_hour,
        minute=config.scheduler.cron_minute
    )
    
    scheduler.add_job(
        daily_process_task,
        trigger=trigger,
        id='daily_process',
        name='每日视频处理任务',
        replace_existing=True
    )
    
    scheduler.start()
    logger.info(f"✅ 定时任务已启动")


def stop_scheduler():
    """停止调度器"""
    if scheduler.running:
        scheduler.shutdown()
        logger.info("定时任务已停止")
