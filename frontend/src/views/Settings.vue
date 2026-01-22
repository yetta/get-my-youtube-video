<template>
  <div class="settings">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>系统设置</span>
        </div>
      </template>

      <el-form :model="config" label-width="150px">
        <!-- LLM 配置 -->
        <el-divider content-position="left">LLM 配置</el-divider>
        
        <el-form-item label="服务商">
          <el-radio-group v-model="config.llm.provider">
            <el-radio label="zhipu">智谱 AI</el-radio>
            <el-radio label="minimax">MiniMax</el-radio>
          </el-radio-group>
        </el-form-item>

        <template v-if="config.llm.provider === 'zhipu'">
          <el-form-item label="智谱 API Key">
            <el-input v-model="config.llm.zhipu.apiKey" type="password" show-password />
          </el-form-item>
          <el-form-item label="模型">
            <el-input v-model="config.llm.zhipu.model" />
            <div class="tip">推荐: glm-4-flash</div>
          </el-form-item>
        </template>

        <template v-if="config.llm.provider === 'minimax'">
          <el-form-item label="MiniMax API Key">
            <el-input v-model="config.llm.minimax.apiKey" type="password" show-password />
          </el-form-item>
          <el-form-item label="Group ID">
            <el-input v-model="config.llm.minimax.groupId" />
          </el-form-item>
          <el-form-item label="模型">
            <el-input v-model="config.llm.minimax.model" />
            <div class="tip">推荐: abab6.5s-chat</div>
          </el-form-item>
        </template>

        <!-- Obsidian 配置 -->
        <el-divider content-position="left">Obsidian 配置</el-divider>
        
        <el-form-item label="Vault 路径">
          <el-input v-model="config.obsidian.vaultPath" />
          <div class="tip">笔记保存的绝对路径</div>
        </el-form-item>

        <!-- 定时任务配置 -->
        <el-divider content-position="left">定时任务配置</el-divider>
        
        <el-form-item label="启用定时任务">
          <el-switch v-model="config.scheduler.enabled" />
        </el-form-item>

        <el-form-item label="执行时间">
          <el-input v-model="config.scheduler.cron" />
          <div class="tip">Cron 表达式，例如: 0 8 * * * (每日早上8点)</div>
        </el-form-item>

        <!-- 保存按钮 -->
        <el-form-item>
          <el-button type="primary" @click="saveConfig" :loading="saving">
            保存配置
          </el-button>
          <el-alert
            v-if="saved"
            title="配置已保存，请重启后端服务以生效"
            type="success"
            :closable="false"
            style="margin-top: 10px"
          />
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 调度器状态 -->
    <el-card style="margin-top: 20px">
      <template #header>
        <div class="card-header">
          <span>调度器状态</span>
          <el-button @click="loadStatus">
            <el-icon><Refresh /></el-icon>
            刷新
          </el-button>
        </div>
      </template>

      <el-descriptions :column="2" border>
        <el-descriptions-item label="运行状态">
          <el-tag :type="status.isRunning ? 'success' : 'info'">
            {{ status.isRunning ? '运行中' : '已停止' }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="是否启用">
          <el-tag :type="status.enabled ? 'success' : 'warning'">
            {{ status.enabled ? '已启用' : '已禁用' }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="Cron 表达式">
          {{ status.cronExpression }}
        </el-descriptions-item>
      </el-descriptions>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import api from '@/api'

const config = ref({
  llm: {
    provider: 'zhipu',
    zhipu: {
      apiKey: '',
      model: 'glm-4-flash'
    },
    minimax: {
      apiKey: '',
      groupId: '',
      model: 'abab6.5s-chat'
    }
  },
  obsidian: {
    vaultPath: ''
  },
  scheduler: {
    enabled: true,
    cron: '0 8 * * *'
  }
})

const status = ref({
  isRunning: false,
  enabled: false,
  cronExpression: ''
})

const saving = ref(false)
const saved = ref(false)

// 加载配置
const loadConfig = async () => {
  try {
    const res = await api.getConfig()
    if (res.success) {
      config.value = res.config
    }
  } catch (error) {
    ElMessage.error('加载配置失败')
  }
}

// 保存配置
const saveConfig = async () => {
  saving.value = true
  saved.value = false

  try {
    const res = await api.updateConfig(config.value)
    if (res.success) {
      ElMessage.success('配置已保存')
      saved.value = true
    } else {
      ElMessage.error(res.error || '保存失败')
    }
  } catch (error) {
    ElMessage.error('保存失败: ' + error.message)
  } finally {
    saving.value = false
  }
}

// 加载调度器状态
const loadStatus = async () => {
  try {
    const res = await api.getProcessStatus()
    if (res.success) {
      status.value = res
    }
  } catch (error) {
    ElMessage.error('加载状态失败')
  }
}

onMounted(() => {
  loadConfig()
  loadStatus()
})
</script>

<style scoped>
.settings {
  max-width: 800px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 18px;
  font-weight: 600;
}

.tip {
  font-size: 12px;
  color: #909399;
  margin-top: 5px;
}
</style>
