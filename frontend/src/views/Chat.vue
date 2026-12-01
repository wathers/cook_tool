<script setup lang="ts">
import { computed, h, onMounted, ref } from 'vue'
import {
  Attachments,
  Bubble,
  Conversations,
  Sender,
  XRequest,
} from 'ant-design-x-vue'
import { api, type Session } from '@/api/client'

interface MsgItem {
  key: number
  role: 'user' | 'ai'
  content: string
  image?: string | null
  loading?: boolean
}

const sessions = ref<Session[]>([])
const activeKey = ref<string>('')
const messages = ref<MsgItem[]>([])
const inputValue = ref('')
const fileList = ref<any[]>([])
const loading = ref(false)
const loadingHistory = ref(false)

let idSeed = 0
const nextId = () => ++idSeed

// 当前流式请求实例，用于中止
let currentRequest: any = null

const conversationItems = computed(() =>
  sessions.value.map((s) => ({ key: s.id, label: s.title }))
)

const bubbleItems = computed(() =>
  messages.value.map((m) => ({
    key: m.key,
    role: m.role,
    placement: (m.role === 'user' ? 'end' : 'start') as 'end' | 'start',
    loading: m.loading,
    content: renderContent(m),
  }))
)

function renderContent(m: MsgItem) {
  if (m.image) {
    return h('div', { class: 'msg-body' }, [
      h('img', { src: m.image, class: 'msg-img' }),
      m.content ? h('div', { class: 'msg-text' }, m.content) : null,
    ])
  }
  return m.content
}

function fileToBase64(file: File): Promise<{ base64: string; mime: string }> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => {
      const result = String(reader.result || '')
      const mime = result.match(/^data:(.*?);/)?.[1] || file.type || 'image/jpeg'
      const base64 = result.slice(result.indexOf(',') + 1)
      resolve({ base64, mime })
    }
    reader.onerror = reject
    reader.readAsDataURL(file)
  })
}

async function loadSessions() {
  const res = await api.listSessions()
  sessions.value = res.sessions
}

async function selectSession(key: string) {
  activeKey.value = key
  messages.value = []
  loadingHistory.value = true
  try {
    const res = await api.getMessages(key)
    messages.value = res.messages.map((m) => ({
      key: nextId(),
      role: m.role === 'user' ? 'user' : 'ai',
      content: m.content || '',
      image: m.image || null,
    }))
  } catch (err) {
    console.error('加载历史消息失败:', err)
  } finally {
    loadingHistory.value = false
  }
}

async function handleCreate() {
  try {
    const session = await api.createSession()
    sessions.value.unshift(session)
    await selectSession(session.id)
  } catch (err) {
    console.error('新建会话失败:', err)
  }
}

function handleActiveChange(key: string) {
  if (key && key !== activeKey.value) {
    selectSession(key)
  }
}

function handleInputChange(value: string) {
  inputValue.value = value
}

function handleAttachChange(info: any) {
  fileList.value = info.fileList || []
}

function handleCancel() {
  currentRequest?.abort?.()
  loading.value = false
  const last = messages.value[messages.value.length - 1]
  if (last && last.role === 'ai' && last.loading) {
    last.loading = false
    if (!last.content) last.content = '（已停止）'
  }
}

async function handleSend(text: string) {
  if (loading.value) return
  if (!activeKey.value) await handleCreate()

  const question = (text || '').trim()
  if (!question && fileList.value.length === 0) return

  let imageBase64 = ''
  let imageMime = 'image/jpeg'
  const file = fileList.value[0]
  if (file?.originFileObj) {
    const r = await fileToBase64(file.originFileObj)
    imageBase64 = r.base64
    imageMime = r.mime
  }
  const imageDataUrl = imageBase64
    ? `data:${imageMime};base64,${imageBase64}`
    : null

  messages.value.push({
    key: nextId(),
    role: 'user',
    content: question,
    image: imageDataUrl,
  })

  const aiKey = nextId()
  messages.value.push({ key: aiKey, role: 'ai', content: '', loading: true })

  inputValue.value = ''
  fileList.value = []
  loading.value = true

  currentRequest = XRequest('/api/chat/stream', {
    method: 'POST',
    manual: true,
    headers: { 'Content-Type': 'application/json' },
    callbacks: {
      onUpdate(chunk: any) {
        const msg = messages.value.find((m) => m.key === aiKey)
        if (!msg) return
        try {
          const payload = JSON.parse(chunk.data)
          if (payload.type === 'text') {
            msg.content = (msg.content || '') + payload.text
            msg.loading = false
          } else if (payload.type === 'error') {
            msg.content = '出错了：' + payload.message
            msg.loading = false
          }
        } catch {
          // 忽略无法解析的 chunk
        }
      },
      onSuccess() {
        loading.value = false
        loadSessions().catch(() => {})
      },
      onError(err: any) {
        loading.value = false
        const msg = messages.value.find((m) => m.key === aiKey)
        if (msg) {
          msg.content =
            (msg.content ? msg.content + '\n' : '') +
            '请求失败：' +
            (err?.message || String(err))
          msg.loading = false
        }
      },
    },
  })

  currentRequest.run({
    session_id: activeKey.value,
    question,
    image_base64: imageBase64,
    image_mime: imageMime,
  })
}

onMounted(async () => {
  try {
    await loadSessions()
    if (sessions.value.length > 0) {
      await selectSession(sessions.value[0].id)
    } else {
      await handleCreate()
    }
  } catch (err) {
    console.error('初始化失败:', err)
  }
})
</script>

<template>
  <div class="chat-layout">
    <aside class="sidebar">
      <div class="sidebar-header">Cook Tool 🍳</div>
      <Conversations
        :items="conversationItems"
        :active-key="activeKey"
        :on-active-change="handleActiveChange"
        :creation="{ onClick: handleCreate }"
        class="conversations"
      />
    </aside>

    <main class="chat-main">
      <div class="chat-bubbles">
        <div v-if="loadingHistory" class="chat-tip">加载历史消息中...</div>
        <div v-else-if="messages.length === 0" class="chat-tip">
          开始对话吧，可以上传食材图片让我帮你推荐菜谱～
        </div>
        <Bubble.List
          v-else
          :items="bubbleItems"
          :auto-scroll="true"
          class="bubble-list"
        />
      </div>

      <div class="chat-input">
        <Attachments
          :items="fileList"
          :before-upload="() => false"
          :on-change="handleAttachChange"
          accept="image/*"
        />
        <Sender
          :value="inputValue"
          :loading="loading"
          :on-change="handleInputChange"
          :on-submit="handleSend"
          :on-cancel="handleCancel"
          placeholder="输入菜谱问题，或上传食材图片..."
          :auto-size="{ minRows: 1, maxRows: 4 }"
        />
      </div>
    </main>
  </div>
</template>

<style scoped>
.chat-layout {
  display: flex;
  width: 100%;
  height: 100%;
}

.sidebar {
  width: 260px;
  flex-shrink: 0;
  background: #fff;
  border-right: 1px solid #eee;
  display: flex;
  flex-direction: column;
}

.sidebar-header {
  padding: 16px;
  font-size: 18px;
  font-weight: 600;
  border-bottom: 1px solid #eee;
}

.conversations {
  flex: 1;
  overflow: auto;
  padding: 8px;
}

.chat-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
  background: #fff;
}

.chat-bubbles {
  flex: 1;
  overflow: auto;
  padding: 24px;
}

.bubble-list {
  max-width: 860px;
  margin: 0 auto;
}

.chat-tip {
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #999;
  font-size: 14px;
}

.chat-input {
  border-top: 1px solid #eee;
  padding: 12px 16px 16px;
  max-width: 860px;
  width: 100%;
  margin: 0 auto;
}

.msg-body {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.msg-img {
  max-width: 220px;
  max-height: 220px;
  border-radius: 8px;
  object-fit: cover;
}

.msg-text {
  white-space: pre-wrap;
  word-break: break-word;
}
</style>
