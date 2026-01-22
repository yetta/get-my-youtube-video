<template>
  <div class="channel-manage">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>频道管理</span>
          <el-button type="primary" @click="dialogVisible = true">
            <el-icon><Plus /></el-icon>
            添加频道
          </el-button>
        </div>
      </template>

      <el-table :data="channels" style="width: 100%">
        <el-table-column prop="name" label="频道名称" />
        <el-table-column prop="id" label="频道 ID" />
        <el-table-column label="操作" width="150">
          <template #default="{ row }">
            <el-button type="danger" size="small" @click="deleteChannel(row)">
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-empty v-if="channels.length === 0" description="暂无频道" />
    </el-card>

    <!-- 添加频道对话框 -->
    <el-dialog v-model="dialogVisible" title="添加频道" width="500px">
      <el-form :model="form" label-width="100px">
        <el-form-item label="频道 ID">
          <el-input v-model="form.id" placeholder="例如: UCbfYPyITQ-7l4upoX8nvctg" />
          <div class="tip">从频道页面 URL 中获取，以 UC 开头</div>
        </el-form-item>
        <el-form-item label="频道名称">
          <el-input v-model="form.name" placeholder="例如: Two Minute Papers" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="addChannel">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api'

const channels = ref([])
const dialogVisible = ref(false)
const form = ref({
  id: '',
  name: ''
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

// 添加频道
const addChannel = async () => {
  if (!form.value.id || !form.value.name) {
    ElMessage.warning('请填写完整信息')
    return
  }

  try {
    const res = await api.addChannel(form.value)
    if (res.success) {
      ElMessage.success('添加成功')
      dialogVisible.value = false
      form.value = { id: '', name: '' }
      loadChannels()
    } else {
      ElMessage.error(res.error || '添加失败')
    }
  } catch (error) {
    ElMessage.error('添加失败: ' + error.message)
  }
}

// 删除频道
const deleteChannel = async (channel) => {
  try {
    await ElMessageBox.confirm(`确定要删除频道 "${channel.name}" 吗?`, '提示', {
      type: 'warning'
    })

    const res = await api.deleteChannel(channel.id)
    if (res.success) {
      ElMessage.success('删除成功')
      loadChannels()
    } else {
      ElMessage.error(res.error || '删除失败')
    }
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败: ' + error.message)
    }
  }
}

onMounted(() => {
  loadChannels()
})
</script>

<style scoped>
.channel-manage {
  max-width: 1000px;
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
