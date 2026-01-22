# 日志系统说明

## 日志配置

系统已配置完整的日志记录功能,日志会同时输出到控制台和文件。

### 日志文件

所有日志文件保存在 `logs/` 目录下:

- **logs/app.log** - 所有级别的日志(INFO, WARNING, ERROR)
- **logs/error.log** - 仅错误日志(ERROR 及以上)

### 日志轮转

日志文件采用自动轮转机制:
- 单个日志文件最大 **10MB**
- 保留最近 **5个** 备份文件
- 超过大小限制时自动创建新文件,旧文件重命名为 `.1`, `.2` 等

示例:
```
logs/
├── app.log          # 当前日志
├── app.log.1        # 第1个备份
├── app.log.2        # 第2个备份
├── error.log        # 当前错误日志
└── error.log.1      # 错误日志备份
```

### 日志格式

```
2026-01-12 20:45:30 - app.services.youtube - INFO - 正在获取视频 dQw4w9WgXcQ 的字幕...
2026-01-12 20:45:32 - app.services.llm - INFO - 调用 Kimi API, model=moonshot-v1-128k
2026-01-12 20:45:45 - app.routers.process - ERROR - LLM 处理失败: 超时
```

格式说明:
- 时间戳
- 模块名称
- 日志级别
- 日志消息

### 查看日志

**实时查看所有日志**:
```bash
tail -f logs/app.log
```

**实时查看错误日志**:
```bash
tail -f logs/error.log
```

**查看最近100行**:
```bash
tail -n 100 logs/app.log
```

**搜索特定内容**:
```bash
grep "字幕获取" logs/app.log
grep "ERROR" logs/app.log
```

**查看特定时间段**:
```bash
grep "2026-01-12 20:" logs/app.log
```

### 日志级别

- **INFO** - 一般信息(字幕获取、LLM调用、保存成功等)
- **WARNING** - 警告信息(缓存失败、配置问题等)
- **ERROR** - 错误信息(API调用失败、处理失败等)

### 清理日志

如果日志文件占用空间过大,可以手动清理:

```bash
# 清空当前日志
> logs/app.log
> logs/error.log

# 删除所有备份
rm logs/*.log.*

# 删除所有日志
rm -rf logs/
```

### 注意事项

1. 日志文件会自动创建,无需手动创建 `logs/` 目录
2. 日志文件已添加到 `.gitignore`,不会提交到版本控制
3. 生产环境建议定期备份重要日志
4. 可以通过修改 `app/main.py` 中的 `maxBytes` 和 `backupCount` 调整轮转策略
