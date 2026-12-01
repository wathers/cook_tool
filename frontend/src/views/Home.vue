<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { api } from '@/api/client'

const healthStatus = ref<string>('')
const loading = ref(false)
const error = ref<string | null>(null)
const lastCheckTime = ref<string>('')

// 健康检查
const checkHealth = async () => {
  loading.value = true
  error.value = null
  try {
    const response = await api.healthCheck()
    healthStatus.value = response.status
    lastCheckTime.value = new Date().toLocaleString('zh-CN')
  } catch (err) {
    error.value = '无法连接到后端服务，请检查后端是否启动'
    healthStatus.value = 'unhealthy'
    console.error('Error checking health:', err)
  } finally {
    loading.value = false
  }
}

// 组件挂载时检查健康状态
onMounted(() => {
  checkHealth()
})
</script>

<template>
  <div class="home">
    <h1>Cook Tool 🍳</h1>
    <p class="subtitle">Vue 3 + TypeScript + FastAPI</p>

    <div class="card">
      <h2>系统状态</h2>
      
      <div v-if="loading" class="loading">检查中...</div>
      
      <div v-else-if="error" class="status-box error-box">
        <div class="status-icon">❌</div>
        <div class="status-text">
          <strong>连接失败</strong>
          <p>{{ error }}</p>
        </div>
      </div>
      
      <div v-else class="status-box success-box">
        <div class="status-icon">✅</div>
        <div class="status-text">
          <strong>系统运行正常</strong>
          <p>状态: {{ healthStatus }}</p>
          <p class="time">最后检查: {{ lastCheckTime }}</p>
        </div>
      </div>

      <button @click="checkHealth" class="refresh-btn">
        刷新状态
      </button>
    </div>

    <div class="card info-card">
      <h3>🚀 快速开始</h3>
      <p>后端 API 已经准备就绪，你可以开始添加新的路由了。</p>
      
      <div class="links">
        <a href="http://localhost:8000/docs" target="_blank" class="link-btn">
          📚 API 文档
        </a>
        <a href="http://localhost:8000/redoc" target="_blank" class="link-btn">
          📖 ReDoc
        </a>
      </div>
    </div>

    <div class="card">
      <h3>📝 添加新路由</h3>
      <div class="steps">
        <div class="step">
          <div class="step-number">1</div>
          <div class="step-content">
            <strong>创建路由文件</strong>
            <code>src/cook_tool/routers/your_route.py</code>
          </div>
        </div>
        <div class="step">
          <div class="step-number">2</div>
          <div class="step-content">
            <strong>在 main.py 中注册</strong>
            <code>app.include_router(your_route.router, prefix="/api")</code>
          </div>
        </div>
        <div class="step">
          <div class="step-number">3</div>
          <div class="step-content">
            <strong>在前端调用</strong>
            <code>src/api/client.ts</code>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.home {
  width: 100%;
  max-width: 800px;
  margin: 0 auto;
}

.subtitle {
  color: #888;
  font-size: 1.2em;
  margin-top: -1em;
}

.loading {
  color: #646cff;
  font-size: 1.2em;
  padding: 2rem;
}

.status-box {
  display: flex;
  align-items: center;
  gap: 1.5rem;
  padding: 1.5rem;
  border-radius: 8px;
  margin: 1.5rem 0;
}

.success-box {
  background-color: rgba(76, 175, 80, 0.1);
  border: 2px solid rgba(76, 175, 80, 0.3);
}

.error-box {
  background-color: rgba(255, 107, 107, 0.1);
  border: 2px solid rgba(255, 107, 107, 0.3);
}

.status-icon {
  font-size: 3em;
  line-height: 1;
}

.status-text {
  flex: 1;
  text-align: left;
}

.status-text strong {
  font-size: 1.2em;
  display: block;
  margin-bottom: 0.5rem;
}

.status-text p {
  margin: 0.3rem 0;
  color: #aaa;
}

.time {
  font-size: 0.9em;
  color: #888;
}

.refresh-btn {
  margin-top: 1rem;
  width: 100%;
}

.info-card {
  background: linear-gradient(135deg, rgba(100, 108, 255, 0.1) 0%, rgba(100, 108, 255, 0.05) 100%);
}

.links {
  display: flex;
  gap: 1rem;
  margin-top: 1rem;
  justify-content: center;
}

.link-btn {
  display: inline-block;
  padding: 0.6em 1.2em;
  background-color: rgba(100, 108, 255, 0.1);
  border: 1px solid rgba(100, 108, 255, 0.3);
  border-radius: 6px;
  color: #646cff;
  text-decoration: none;
  transition: all 0.2s;
}

.link-btn:hover {
  background-color: rgba(100, 108, 255, 0.2);
  border-color: #646cff;
  transform: translateY(-2px);
}

.steps {
  margin-top: 1rem;
  text-align: left;
}

.step {
  display: flex;
  gap: 1rem;
  margin-bottom: 1rem;
  align-items: flex-start;
}

.step-number {
  width: 32px;
  height: 32px;
  background-color: #646cff;
  color: white;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: bold;
  flex-shrink: 0;
}

.step-content {
  flex: 1;
}

.step-content strong {
  display: block;
  margin-bottom: 0.3rem;
}

.step-content code {
  display: block;
  background-color: rgba(0, 0, 0, 0.1);
  padding: 0.5em;
  border-radius: 4px;
  font-size: 0.9em;
  margin-top: 0.3rem;
  word-break: break-all;
}

@media (prefers-color-scheme: light) {
  .status-text p {
    color: #666;
  }

  .time {
    color: #999;
  }

  .step-content code {
    background-color: rgba(0, 0, 0, 0.05);
  }
}
</style>
