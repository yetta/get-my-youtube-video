<template>
  <div class="process-history">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>处理历史</span>
          <el-button @click="loadHistory">
            <el-icon><Refresh /></el-icon>
            刷新
          </el-button>
        </div>
      </template>

      <!-- 统计信息 -->
      <el-row :gutter="20" style="margin-bottom: 20px">
        <el-col :span="8">
          <el-statistic title="总处理数" :value="stats.total" />
        </el-col>
        <el-col :span="8">
          <el-statistic title="成功" :value="stats.success" />
        </el-col>
        <el-col :span="8">
          <el-statistic title="失败" :value="stats.failed" />
        </el-col>
      </el-row>

      <el-divider />

      <!-- 历史记录表格 -->
      <el-table :data="history" style="width: 100%">
        <el-table-column prop="title" label="视频标题" width="300" />
        <el-table-column prop="channel_name" label="频道" width="150" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 'success' ? 'success' : 'danger'">
              {{ row.status === 'success' ? '成功' : '失败' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="processed_at" label="处理时间" width="180" />
        <el-table-column label="操作" width="150">
          <template #default="{ row }">
            <el-button
              v-if="row.status === 'success' && row.obsidian_path"
              type="primary"
              size="small"
              @click="viewNote(row)"
            >
              查看笔记
            </el-button>
            <el-tooltip v-else-if="row.error_message" :content="row.error_message">
              <el-button type="info" size="small">查看错误</el-button>
            </el-tooltip>
          </template>
        </el-table-column>
      </el-table>

      <el-empty v-if="history.length === 0" description="暂无处理记录" />
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import api from '@/api'

const history = ref([])
const stats = ref({
  total: 0,
  success: 0,
  failed: 0
})

// 加载处理历史
const loadHistory = async () => {
  try {
    const res = await api.getProcessHistory({ limit: 50 })
    if (res.success) {
      history.value = res.history
      stats.value = res.stats
    }
  } catch (error) {
    ElMessage.error('加载历史记录失败')
  }
}

// 查看笔记
const viewNote = (row) => {
  ElMessage.info(`笔记路径: ${row.obsidian_path}`)
}

onMounted(() => {
  loadHistory()
})
</script>

<style scoped>
.process-history {
  max-width: 1200px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 18px;
  font-weight: 600;
}
</style>
