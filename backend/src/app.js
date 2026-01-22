import express from 'express';
import cors from 'cors';
import { loadConfig } from './utils/config.js';
import { schedulerService } from './routes/process.route.js';
import processRoute from './routes/process.route.js';
import configRoute from './routes/config.route.js';
import channelsRoute from './routes/channels.route.js';

const app = express();

// 中间件
app.use(cors());
app.use(express.json());
app.use(express.urlencoded({ extended: true }));

// 请求日志
app.use((req, res, next) => {
  console.log(`${new Date().toISOString()} - ${req.method} ${req.path}`);
  next();
});

// API 路由
app.use('/api/process', processRoute);
app.use('/api/config', configRoute);
app.use('/api/channels', channelsRoute);

// 健康检查
app.get('/health', (req, res) => {
  res.json({
    status: 'ok',
    timestamp: new Date().toISOString()
  });
});

// 根路径
app.get('/', (req, res) => {
  res.json({
    name: 'YouTube 视频字幕翻译自动化系统',
    version: '1.0.0',
    endpoints: {
      health: '/health',
      process: '/api/process/*',
      config: '/api/config',
      channels: '/api/channels'
    }
  });
});

// 错误处理
app.use((err, req, res, next) => {
  console.error('服务器错误:', err);
  res.status(500).json({
    success: false,
    error: err.message || '服务器内部错误'
  });
});

// 启动服务器
async function startServer() {
  try {
    const config = loadConfig();
    const port = config.server?.port || 3000;
    const host = config.server?.host || 'localhost';

    app.listen(port, host, () => {
      console.log('\n' + '='.repeat(60));
      console.log('🚀 YouTube 视频字幕翻译自动化系统');
      console.log('='.repeat(60));
      console.log(`📡 服务器运行在: http://${host}:${port}`);
      console.log(`📝 API 文档: http://${host}:${port}/`);
      console.log('='.repeat(60) + '\n');

      // 启动定时任务
      if (schedulerService) {
        schedulerService.start();
      }
    });
  } catch (error) {
    console.error('启动服务器失败:', error.message);
    process.exit(1);
  }
}

// 优雅关闭
process.on('SIGINT', () => {
  console.log('\n正在关闭服务器...');
  if (schedulerService) {
    schedulerService.stop();
  }
  process.exit(0);
});

process.on('SIGTERM', () => {
  console.log('\n正在关闭服务器...');
  if (schedulerService) {
    schedulerService.stop();
  }
  process.exit(0);
});

// 启动
startServer();
