import axios from 'axios'

// 创建 axios 实例
const apiClient = axios.create({
  baseURL: '/api', // 通过 Vite 代理转发到 http://localhost:8000/api
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// 请求拦截器
apiClient.interceptors.request.use(
  (config) => {
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// 响应拦截器
apiClient.interceptors.response.use(
  (response) => {
    return response.data
  },
  (error) => {
    if (error.response) {
      console.error('API Error:', error.response.status, error.response.data)
    } else if (error.request) {
      console.error('Network Error:', error.request)
    } else {
      console.error('Error:', error.message)
    }
    return Promise.reject(error)
  }
)

// ==================== 类型定义 ====================

export interface HealthResponse {
  status: string
  service: string
}

export interface PingResponse {
  message: string
}

export interface Session {
  id: string
  title: string
  created_at: string
}

export interface ChatMessage {
  role: 'user' | 'assistant'
  content: string
  image?: string | null
}

// ==================== API 接口 ====================

export const api = {
  /** 健康检查 */
  healthCheck: () => apiClient.get<any, HealthResponse>('/health'),

  /** Ping 检查 */
  ping: () => apiClient.get<any, PingResponse>('/ping'),

  /** 会话列表 */
  listSessions: () => apiClient.get<any, { sessions: Session[] }>('/sessions'),

  /** 新增会话 */
  createSession: (title?: string) =>
    apiClient.post<any, Session>('/sessions', { title }),

  /** 查询会话历史消息 */
  getMessages: (sessionId: string) =>
    apiClient.get<any, { messages: ChatMessage[] }>(
      `/sessions/${sessionId}/messages`
    ),
}

export default apiClient
