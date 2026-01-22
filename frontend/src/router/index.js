import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
    history: createWebHistory(),
    routes: [
        {
            path: '/',
            redirect: '/manual'
        },
        {
            path: '/manual',
            name: 'ManualProcess',
            component: () => import('../views/ManualProcess.vue')
        },
        {
            path: '/channels',
            name: 'ChannelManage',
            component: () => import('../views/ChannelManage.vue')
        },
        {
            path: '/history',
            name: 'ProcessHistory',
            component: () => import('../views/ProcessHistory.vue')
        },
        {
            path: '/settings',
            name: 'Settings',
            component: () => import('../views/Settings.vue')
        }
    ]
})

export default router
