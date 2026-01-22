import axios from 'axios'

const api = axios.create({
    baseURL: '/api',
    timeout: 60000
})

// 请求拦截器
api.interceptors.request.use(
    config => {
        return config
    },
    error => {
        return Promise.reject(error)
    }
)

// 响应拦截器
api.interceptors.response.use(
    response => {
        return response.data
    },
    error => {
        console.error('API 请求失败:', error)
        return Promise.reject(error)
    }
)

export default {
    // 频道管理
    getChannels() {
        return api.get('/channels')
    },
    addChannel(data) {
        return api.post('/channels', data)
    },
    deleteChannel(id) {
        return api.delete(`/channels/${id}`)
    },

    // 处理任务
    manualProcess(data) {
        return api.post('/process/manual', data)
    },
    getProcessStatus() {
        return api.get('/process/status')
    },
    getProcessHistory(params) {
        return api.get('/process/history', { params })
    },

    // 配置管理
    getConfig() {
        return api.get('/config')
    },
    updateConfig(data) {
        return api.put('/config', data)
    }
}
