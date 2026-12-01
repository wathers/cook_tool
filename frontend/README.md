# Cook Tool Frontend

Vue 3 + TypeScript + Vite 前端应用

## 技术栈

- Vue 3.5+ (Composition API)
- TypeScript 5.7+
- Vite 6.0+
- Axios (HTTP 客户端)
- Pinia (状态管理)

## 开发

```bash
# 安装依赖
npm install

# 启动开发服务器
npm run dev

# 类型检查
npm run type-check

# 构建生产版本
npm run build

# 预览生产构建
npm run preview
```

## 项目结构

```
src/
├── api/              # API 接口定义
│   └── client.ts    # Axios 客户端配置
├── components/      # 可复用组件
├── views/           # 页面组件
│   └── Home.vue    # 首页
├── App.vue         # 根组件
├── main.ts         # 应用入口
├── style.css       # 全局样式
└── vite-env.d.ts   # 类型声明
```

## 开发指南

### 添加新页面

1. 在 `src/views/` 创建新的 `.vue` 文件
2. 在 `App.vue` 或路由中引入

### 添加 API 接口

在 `src/api/client.ts` 中添加新的接口：

```typescript
export const api = {
  // 新接口
  getUsers: () => apiClient.get<any, User[]>('/users'),
}
```

### 状态管理

项目使用 Pinia 进行状态管理。创建 store：

```typescript
// src/stores/user.ts
import { defineStore } from 'pinia'

export const useUserStore = defineStore('user', () => {
  const name = ref('')
  
  return { name }
})
```

## 环境变量

创建 `.env` 文件配置环境变量：

```env
VITE_API_BASE_URL=http://localhost:8000
```

## 注意事项

- API 请求通过 Vite 代理转发到后端，避免 CORS 问题
- 开发时后端服务需要在 `http://localhost:8000` 运行
- 生产环境需要配置 Nginx 反向代理或 API 网关
