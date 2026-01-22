<template>
  <div class="manual-process">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>手动处理视频</span>
        </div>
      </template>

      <el-tabs v-model="activeTab">
        <!-- 单个视频 -->
        <el-tab-pane label="处理单个视频" name="video">
          <el-form :model="videoForm" label-width="120px">
            <el-form-item label="视频 URL/ID">
              <el-input
                v-model="videoForm.videoId"
                placeholder="输入 YouTube 视频 URL 或 ID"
                clearable
              />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" @click="processVideo" :loading="processing">
                <el-icon><VideoPlay /></el-icon>
                开始处理
              </el-button>
            </el-form-item>
          </el-form>
        </el-tab-pane>

        <!-- 频道 -->
        <el-tab-pane label="处理频道" name="channel">
          <el-form :model="channelForm" label-width="120px">
            <el-form-item label="选择频道">
              <el-select v-model="channelForm.channelId" placeholder="请选择频道" style="width: 100%">
                <el-option
                  v-for="channel in channels"
                  :key="channel.id"
                  :label="channel.name"
                  :value="channel.id"
                />
              </el-select>
            </el-form-item>
            
            <!-- 新增：日期范围选择 -->
            <el-form-item label="日期范围">
              <el-date-picker
                v-model="channelForm.dateRange"
                type="daterange"
                range-separator="至"
                start-placeholder="开始日期"
                end-placeholder="结束日期"
                format="YYYY-MM-DD"
                value-format="YYYY-MM-DD"
                style="width: 100%"
              />
              <div class="tip">留空则处理所有视频</div>
            </el-form-item>
            
            <el-form-item>
              <el-button type="primary" @click="processChannel" :loading="processing">
                <el-icon><List /></el-icon>
                处理频道
              </el-button>
            </el-form-item>
          </el-form>
        </el-tab-pane>

        <!-- 所有频道 -->
        <el-tab-pane label="处理所有频道" name="all">
          <el-form :model="allForm" label-width="120px">
            <!-- 新增：日期范围选择 -->
            <el-form-item label="日期范围">
              <el-date-picker
                v-model="allForm.dateRange"
                type="daterange"
                range-separator="至"
                start-placeholder="开始日期"
                end-placeholder="结束日期"
                format="YYYY-MM-DD"
                value-format="YYYY-MM-DD"
                style="width: 100%"
              />
              <div class="tip">留空则处理所有视频</div>
            </el-form-item>
            
            <el-form-item>
              <el-alert
                title="将处理所有配置的频道的视频"
                type="info"
                :closable="false"
                style="margin-bottom: 15px"
              />
              <el-button type="primary" @click="processAll" :loading="processing">
                <el-icon><Refresh /></el-icon>
                处理所有频道
              </el-button>
            </el-form-item>
          </el-form>
        </el-tab-pane>
      </el-tabs>

      <!-- 处理结果 -->
      <el-divider v-if="result" />
      <div v-if="result" class="result">
        <el-alert
          :title="result.success ? '处理成功' : '处理失败'"
          :type="result.success ? 'success' : 'error'"
          :closable="false"
        >
          <div v-if="result.success">
            <p v-if="result.title">视频: {{ result.title }}</p>
            <p v-if="result.obsidian_path">笔记路径: {{ result.obsidian_path }}</p>
            <p v-if="result.processedVideos">处理视频数: {{ result.processedVideos }}</p>
          </div>
          <div v-else>
            <p>{{ result.error }}</p>
          </div>
        </el-alert>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import api from '@/api'

const activeTab = ref('video')
const processing = ref(false)
const channels = ref([])
const result = ref(null)

const videoForm = ref({
  videoId: ''
})

const channelForm = ref({
  channelId: '',
  dateRange: null  // [startDate, endDate]
})

const allForm = ref({
  dateRange: null  // [startDate, endDate]
})

// 加载频道列表
const loadChannels = async () => {
  try {
    const res = await api.getChannels()
    if (res.success) {
      channels.value = res.channels
    }
  } catch (error) {
    ElMessage.error('加载频道列表失败')
  }
}

// 处理单个视频
const processVideo = async () => {
  if (!videoForm.value.videoId) {
    ElMessage.warning('请输入视频 URL 或 ID')
    return
  }

  processing.value = true
  result.value = null

  try {
    const res = await api.manualProcess({
      type: 'video',
      videoId: videoForm.value.videoId
    })
    result.value = res
    if (res.success) {
      ElMessage.success('视频处理成功')
    } else {
      ElMessage.error(res.error || '处理失败')
    }
  } catch (error) {
    ElMessage.error('处理失败: ' + error.message)
    result.value = { success: false, error: error.message }
  } finally {
    processing.value = false
  }
}

// 处理频道
const processChannel = async () => {
  if (!channelForm.value.channelId) {
    ElMessage.warning('请选择频道')
    return
  }

  processing.value = true
  result.value = null

  try {
    const data = {
      type: 'channel',
      channelId: channelForm.value.channelId
    }
    
    // 添加日期范围
    if (channelForm.value.dateRange && channelForm.value.dateRange.length === 2) {
      data.startDate = channelForm.value.dateRange[0]
      data.endDate = channelForm.value.dateRange[1]
    }
    
    const res = await api.manualProcess(data)
    result.value = res
    if (res.success) {
      ElMessage.success('频道处理成功')
    } else {
      ElMessage.error(res.error || '处理失败')
    }
  } catch (error) {
    ElMessage.error('处理失败: ' + error.message)
    result.value = { success: false, error: error.message }
  } finally {
    processing.value = false
  }
}

// 处理所有频道
const processAll = async () => {
  processing.value = true
  result.value = null

  try {
    const data = { type: 'all' }
    
    // 添加日期范围
    if (allForm.value.dateRange && allForm.value.dateRange.length === 2) {
      data.startDate = allForm.value.dateRange[0]
      data.endDate = allForm.value.dateRange[1]
    }
    
    const res = await api.manualProcess(data)
    result.value = res
    if (res.success !== false) {
      ElMessage.success('所有频道处理完成')
    } else {
      ElMessage.error(res.message || '处理失败')
    }
  } catch (error) {
    ElMessage.error('处理失败: ' + error.message)
    result.value = { success: false, error: error.message }
  } finally {
    processing.value = false
  }
}

onMounted(() => {
  loadChannels()
})
</script>

<style scoped>
.manual-process {
  max-width: 800px;
}

.card-header {
  font-size: 18px;
  font-weight: 600;
}

.result {
  margin-top: 20px;
}

.tip {
  font-size: 12px;
  color: #909399;
  margin-top: 5px;
}
</style>
