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
  session_id: string
  title: string
  created_at: string
  updated_at: string
}

export interface SessionCreate {
  title?: string
}

export interface SessionUpdate {
  title: string
}

export interface ChatMessage {
  role: 'user' | 'assistant'
  content: string
  image?: string | null
}

export interface ChatRequest {
  session_id: string
  question: string
  image_base64?: string
}

export interface ChatResponse {
  answer: string
}

export interface SessionsResponse {
  sessions: Session[]
}

export interface MessagesResponse {
  messages: ChatMessage[]
}

// ==================== API 接口 ====================

export const api = {
  // ========== 健康检查 ==========
  
  /** 健康检查 */
  healthCheck: () => 
    apiClient.get<any, HealthResponse>('/health'),

  /** Ping 检查 */
  ping: () => 
    apiClient.get<any, PingResponse>('/ping'),

  // ========== 会话管理 ==========

  /** 创建新会话 */
  createSession: (title?: string) =>
    apiClient.post<any, Session>('/sessions', { title: title || null }),

  /** 获取会话列表 */
  listSessions: (params?: { limit?: number; offset?: number }) =>
    apiClient.get<any, SessionsResponse>('/sessions', { params }),

  /** 获取单个会话信息 */
  getSession: (sessionId: string) =>
    apiClient.get<any, Session>(`/sessions/${sessionId}`),

  /** 更新会话标题 */
  updateSession: (sessionId: string, title: string) =>
    apiClient.put<any, { success: boolean; message: string }>(
      `/sessions/${sessionId}`,
      { title }
    ),

  /** 删除会话 */
  deleteSession: (sessionId: string) =>
    apiClient.delete<any, { success: boolean; message: string }>(
      `/sessions/${sessionId}`
    ),

  /** 获取会话历史消息 */
  getMessages: (sessionId: string) =>
    apiClient.get<any, MessagesResponse>(`/sessions/${sessionId}/messages`),

  // ========== 聊天功能 ==========

  /** 非流式聊天（一次性返回） */
  chat: (request: ChatRequest) =>
    apiClient.post<any, ChatResponse>('/chat', request),

  /** 流式聊天（SSE）- 需要手动处理 EventSource */
  // 注意：这个方法返回的是原始 URL，需要用 EventSource 或 fetch 处理
  getChatStreamUrl: () => '/api/chat/stream',
}

/**
 * 流式聊天辅助函数
 * 使用 EventSource 处理 SSE 流
 */
export const streamChat = (
  request: ChatRequest,
  callbacks: {
    onMessage: (text: string) => void
    onDone: () => void
    onError: (error: string) => void
  }
) => {
  // 使用 fetch + SSE 处理流式响应
  fetch('/api/chat/stream', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(request),
  }).then((response) => {
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }

    const reader = response.body?.getReader()
    const decoder = new TextDecoder()

    if (!reader) {
      callbacks.onError('无法读取响应流')
      return
    }

    const readStream = () => {
      reader.read().then(({ done, value }) => {
        if (done) {
          callbacks.onDone()
          return
        }

        // 解码并处理 SSE 数据
        const chunk = decoder.decode(value, { stream: true })
        const lines = chunk.split('\n')

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const data = JSON.parse(line.slice(6))

              if (data.type === 'text') {
                callbacks.onMessage(data.text)
              } else if (data.type === 'done') {
                callbacks.onDone()
                return
              } else if (data.type === 'error') {
                callbacks.onError(data.message)
                return
              }
            } catch (e) {
              console.error('解析 SSE 数据失败:', e)
            }
          }
        }

        // 继续读取
        readStream()
      }).catch((error) => {
        callbacks.onError(error.message || '流式请求失败')
      })
    }

    readStream()
  }).catch((error) => {
    callbacks.onError(error.message || '网络请求失败')
  })
}

export default apiClient
