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
    // 可以在这里添加 token 等认证信息
    // const token = localStorage.getItem('token')
    // if (token) {
    //   config.headers.Authorization = `Bearer ${token}`
    // }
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
    // 统一错误处理
    if (error.response) {
      // 服务器返回错误状态码
      console.error('API Error:', error.response.status, error.response.data)
    } else if (error.request) {
      // 请求已发送但没有收到响应
      console.error('Network Error:', error.request)
    } else {
      // 其他错误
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

// ==================== API 接口 ====================

export const api = {
  /** 健康检查 */
  healthCheck: () => 
    apiClient.get<any, HealthResponse>('/health'),
  
  /** Ping 检查 */
  ping: () => 
    apiClient.get<any, PingResponse>('/ping'),
}

export default apiClient
