<script setup lang="ts">
import { computed, h, onMounted, ref } from 'vue'
import { Bubble, Conversations, Sender, Welcome, XRequest } from 'ant-design-x-vue'
import { Button, Upload, message } from 'ant-design-vue'
import { api, type Session } from '@/api/client'
import MarkdownContent from '@/components/MarkdownContent.vue'

interface MsgItem {
  key: string
  role: 'user' | 'ai'
  content: string
  image?: string | null
  loading?: boolean
}

interface PickedImage {
  uid: string
  name: string
  dataUrl: string
  base64: string
  mime: string
}

const MAX_IMAGE_SIZE = 8 * 1024 * 1024

const sessions = ref<Session[]>([])
const activeKey = ref<string>('')
const messages = ref<MsgItem[]>([])
const inputValue = ref('')
const pendingImages = ref<PickedImage[]>([])
const sending = ref(false)
const loadingHistory = ref(false)

let idSeed = 0
const nextId = () => `msg-${++idSeed}`

let currentRequest: { run: (p?: any) => boolean; abort: () => void } | null = null
// 用户主动中断时，忽略随之而来的 abort 错误
let cancelRequested = false

const conversationItems = computed(() =>
  sessions.value.map((s) => ({ key: s.session_id, label: s.title }))
)

const canSend = computed(
  () => (inputValue.value.trim().length > 0 || pendingImages.value.length > 0) && !sending.value
)

const bubbleItems = computed(() =>
  messages.value.map((m) => ({
    key: m.key,
    role: m.role,
    placement: (m.role === 'user' ? 'end' : 'start') as 'end' | 'start',
    variant: (m.role === 'user' ? 'filled' : 'outlined') as 'filled' | 'outlined',
    loading: m.loading,
    content: messageContent(m),
  }))
)

/**
 * 把后端的图片字段统一成可直接用于 <img src> 的 data URL
 * - 已是 data:image/...;base64,... → 原样使用
 * - 纯 base64 字符串 → 补上前缀
 */
function toDataUrl(raw: string, mime = 'image/jpeg'): string {
  const value = raw.trim()
  if (!value) return ''
  if (value.startsWith('data:')) return value
  return `data:${mime};base64,${value}`
}

/**
 * 解析历史消息的 content：取出文本 + 还原图片
 *
 * 兼容几种常见多模态结构：
 * - { type: 'text', text }
 * - { type: 'context', context }（早期非流式接口用的）
 * - { type: 'image_url', image_url: { url } } / { image_url: 'data:...' }
 * - { type: 'image', base64, mime_type } / { source: { type: 'base64', media_type, data } }
 */
function parseHistoryContent(content: unknown): { text: string; image: string | null } {
  if (typeof content === 'string') return { text: content, image: null }
  if (!Array.isArray(content)) {
    return { text: content == null ? '' : String(content), image: null }
  }

  const texts: string[] = []
  let image: string | null = null

  const setImage = (raw: unknown, mime?: string) => {
    if (image || typeof raw !== 'string' || !raw.trim()) return
    image = toDataUrl(raw, mime || 'image/jpeg')
  }

  for (const part of content) {
    if (typeof part === 'string') {
      texts.push(part)
      continue
    }
    if (!part || typeof part !== 'object') continue

    const p = part as Record<string, any>
    switch (p.type) {
      case 'text':
        if (typeof p.text === 'string') texts.push(p.text)
        break
      case 'context':
        if (typeof p.context === 'string') texts.push(p.context)
        break
      case 'image_url': {
        const url = typeof p.image_url === 'string' ? p.image_url : p.image_url?.url
        setImage(url)
        break
      }
      case 'image': {
        const mime = p.mime_type || p.mimeType || p.source?.media_type
        setImage(p.base64 || p.data || p.source?.data, mime)
        break
      }
      default:
        if (typeof p.text === 'string') texts.push(p.text)
    }
  }

  return { text: texts.filter(Boolean).join('\n'), image }
}

/**
 * 后端历史消息形如 { human: '...' } / { ai: '...' }（LangChain message.type），
 * 也会兼容 { role, content } 的结构
 */
function normalizeHistory(raw: unknown): MsgItem[] {
  if (!Array.isArray(raw)) return []
  return raw.map((item) => {
    let role: 'user' | 'ai' = 'ai'
    let content: unknown = ''

    if (item && typeof item === 'object' && !Array.isArray(item)) {
      const record = item as Record<string, unknown>
      if ('role' in record || 'content' in record) {
        role = record.role === 'user' || record.role === 'human' ? 'user' : 'ai'
        content = record.content ?? ''
      } else {
        const [key] = Object.keys(record)
        if (key) {
          role = key === 'human' || key === 'user' ? 'user' : 'ai'
          content = record[key]
        }
      }
    } else {
      content = item
    }

    const { text, image } = parseHistoryContent(content)

    return {
      key: nextId(),
      role,
      content: text,
      image,
    }
  })
}

/** 消息正文：AI 消息走 Markdown 流式渲染，用户消息带图片时渲染缩略图 + 文本 */
function messageContent(m: MsgItem) {
  if (!m.image) {
    if (m.role === 'ai') {
      return h(MarkdownContent, { content: m.content || '', streaming: !!m.loading })
    }
    return m.content
  }
  return h('div', { class: 'msg-body' }, [
    h('img', { src: m.image, class: 'msg-img', alt: '食材图片' }),
    m.content ? h('div', { class: 'msg-text' }, m.content) : null,
  ])
}

/* ---------------- 图片 ---------------- */

function fileToBase64(file: File): Promise<{ base64: string; mime: string; dataUrl: string }> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => {
      const dataUrl = String(reader.result || '')
      const mime = dataUrl.match(/^data:(.*?);/)?.[1] || file.type || 'image/jpeg'
      resolve({ dataUrl, mime, base64: dataUrl.slice(dataUrl.indexOf(',') + 1) })
    }
    reader.onerror = reject
    reader.readAsDataURL(file)
  })
}

/** 后端一次只接收一张图片，后选的会替换前一张 */
async function addImage(file: File) {
  if (!file.type.startsWith('image/')) {
    message.warning('只能上传图片文件')
    return
  }
  if (file.size > MAX_IMAGE_SIZE) {
    message.warning('图片大小不能超过 8MB')
    return
  }
  const { dataUrl, base64, mime } = await fileToBase64(file)
  pendingImages.value = [
    { uid: `img-${Date.now()}`, name: file.name || '图片', dataUrl, base64, mime },
  ]
}

function removeImage(uid: string) {
  pendingImages.value = pendingImages.value.filter((img) => img.uid !== uid)
}

/** 点击回形针选图：返回 LIST_IGNORE，交给自己的预览管理，不上传到 Upload 内部列表 */
function beforeUpload(file: File) {
  addImage(file)
  return Upload.LIST_IGNORE as unknown as boolean
}

/** 支持直接从剪贴板粘贴图片 */
function handlePasteFile(files: FileList) {
  const file = Array.from(files || [])[0]
  if (file) addImage(file)
}

/** 支持拖拽图片到输入框 */
function handleDrop(event: DragEvent) {
  const file = event.dataTransfer?.files?.[0]
  if (file) addImage(file)
}

/* ---------------- 会话 ---------------- */

async function loadSessions() {
  const res = await api.listSessions()
  sessions.value = res.sessions
}

async function ensureSession(): Promise<string> {
  if (activeKey.value) return activeKey.value
  const session = await api.createSession()
  sessions.value = [session, ...sessions.value.filter((s) => s.session_id !== session.session_id)]
  activeKey.value = session.session_id
  return session.session_id
}

async function selectSession(key: string) {
  activeKey.value = key
  messages.value = []
  loadingHistory.value = true
  try {
    const res = await api.getMessages(key)
    messages.value = normalizeHistory(res.messages)
  } catch (err) {
    console.error('加载历史消息失败:', err)
    message.error('加载历史消息失败')
  } finally {
    loadingHistory.value = false
  }
}

async function handleCreate() {
  if (sending.value) handleCancel()
  try {
    const session = await api.createSession()
    sessions.value = [session, ...sessions.value.filter((s) => s.session_id !== session.session_id)]
    activeKey.value = session.session_id
    messages.value = []
    pendingImages.value = []
    inputValue.value = ''
  } catch (err) {
    console.error('新建会话失败:', err)
    message.error('新建会话失败')
  }
}

function handleActiveChange(key: string | number) {
  const next = String(key || '')
  if (next && next !== activeKey.value) {
    if (sending.value) handleCancel()
    selectSession(next)
  }
}

/* ---------------- 发送 ---------------- */

function patchAiMessage(aiKey: string, patch: Partial<MsgItem>) {
  const msg = messages.value.find((m) => m.key === aiKey)
  if (msg) Object.assign(msg, patch)
}

function handleChunk(chunk: any, aiKey: string) {
  const raw = typeof chunk === 'string' ? chunk : chunk?.data
  if (!raw || raw === '[DONE]') return
  let payload: any
  try {
    payload = JSON.parse(raw)
  } catch {
    return
  }
  const msg = messages.value.find((m) => m.key === aiKey)
  if (!msg) return

  switch (payload.type) {
    case 'text':
      msg.content = (msg.content || '') + (payload.text ?? '')
      msg.loading = false
      break
    case 'done':
      msg.loading = false
      break
    case 'error':
      msg.content = (msg.content ? `${msg.content}\n` : '') + `出错了：${payload.message}`
      msg.loading = false
      break
  }
}

async function handleSend(text: string) {
  if (sending.value) return
  const question = (text ?? '').trim()
  const image = pendingImages.value[0]
  if (!question && !image) return

  let sessionId: string
  try {
    sessionId = await ensureSession()
  } catch (err) {
    console.error('创建会话失败:', err)
    message.error('创建会话失败，请检查后端服务')
    return
  }

  messages.value.push({
    key: nextId(),
    role: 'user',
    content: question,
    image: image?.dataUrl ?? null,
  })

  const aiKey = nextId()
  messages.value.push({ key: aiKey, role: 'ai', content: '', loading: true })

  const payload = {
    session_id: sessionId,
    question: question || '请根据图片中的食材推荐菜谱',
    image_base64: image?.base64 ?? '',
    image_mime: image?.mime ?? 'image/jpeg',
  }

  inputValue.value = ''
  pendingImages.value = []
  sending.value = true

  const request = XRequest('/api/chat/stream', {
    method: 'POST',
    manual: true,
    headers: { 'Content-Type': 'application/json' },
    callbacks: {
      onUpdate: (chunk: any) => handleChunk(chunk, aiKey),
      onSuccess: () => {
        sending.value = false
        currentRequest = null
        if (cancelRequested) return
        patchAiMessage(aiKey, { loading: false })
        if (!messages.value.find((m) => m.key === aiKey)?.content) {
          patchAiMessage(aiKey, { content: '（没有收到回复，请重试）' })
        }
        loadSessions().catch(() => {})
      },
      onError: (err: Error) => {
        sending.value = false
        currentRequest = null
        if (cancelRequested) {
          patchAiMessage(aiKey, { loading: false })
          return
        }
        const msg = messages.value.find((m) => m.key === aiKey)
        patchAiMessage(aiKey, {
          loading: false,
          content: `${msg?.content ? `${msg.content}\n` : ''}请求失败：${err?.message || String(err)}`,
        })
      },
    },
  }) as unknown as { run: (p?: any) => boolean; abort: () => void }

  cancelRequested = false
  currentRequest = request
  request.run(payload)
}

function handleCancel() {
  cancelRequested = true
  currentRequest?.abort()
  currentRequest = null
  sending.value = false
  const last = [...messages.value].reverse().find((m) => m.role === 'ai')
  if (last && last.loading) {
    last.loading = false
    if (!last.content) last.content = '（已停止）'
  }
}

onMounted(async () => {
  try {
    await loadSessions()
    if (sessions.value.length > 0) {
      await selectSession(sessions.value[0].session_id)
    }
  } catch (err) {
    console.error('初始化失败:', err)
    message.error('无法连接后端服务，请确认已启动 http://localhost:8000')
  }
})
</script>

<template>
  <div class="chat-layout">
    <aside class="sidebar">
      <div class="sidebar-header">
        <span class="brand">Cook Tool</span>
        <span class="brand-emoji">🍳</span>
      </div>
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
        <Welcome
          v-else-if="messages.length === 0"
          variant="borderless"
          class="chat-welcome"
          title="今天想吃什么？"
          description="描述你想做的菜，或上传 / 粘贴 / 拖入食材图片，我来帮你出菜谱"
        >
          <template #icon>
            <span class="welcome-icon">🍲</span>
          </template>
        </Welcome>
        <Bubble.List v-else :items="bubbleItems" :auto-scroll="true" class="bubble-list" />
      </div>

      <div class="chat-input">
        <div class="composer" @dragover.prevent @drop.prevent="handleDrop">
          <div v-if="pendingImages.length > 0" class="composer-attachments">
            <div v-for="img in pendingImages" :key="img.uid" class="attachment-item">
              <img :src="img.dataUrl" class="attachment-thumb" :alt="img.name" />
              <button class="attachment-remove" title="移除图片" @click="removeImage(img.uid)">
                ×
              </button>
            </div>
            <span class="attachment-name">{{ pendingImages[0].name }}</span>
          </div>

          <Sender
            id="composer-sender"
            v-model:value="inputValue"
            :loading="sending"
            :send-disabled="!canSend"
            :on-submit="handleSend"
            :on-cancel="handleCancel"
            :on-paste-file="handlePasteFile"
            :auto-size="{ minRows: 1, maxRows: 6 }"
            placeholder="输入菜谱问题，或上传食材图片..."
            class="composer-sender"
          >
            <template #prefix>
              <Upload
                class="attach-upload"
                accept="image/*"
                :multiple="false"
                :show-upload-list="false"
                :before-upload="beforeUpload"
              >
                <Button type="text" shape="circle" class="attach-btn" title="上传食材图片">
                  <span class="attach-icon">📎</span>
                </Button>
              </Upload>
            </template>
          </Sender>

          <div class="composer-hint">
            Enter 发送 · Shift + Enter 换行 · 支持上传 / 粘贴 / 拖拽食材图片
          </div>
        </div>
      </div>
    </main>
  </div>
</template>

<style scoped>
.chat-layout {
  display: flex;
  width: 100%;
  height: 100%;
  overflow: hidden;
  background: #f5f6f8;
}

/* ---------- 侧边栏 ---------- */
.sidebar {
  width: 260px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  background: #fff;
  border-right: 1px solid #eceef1;
}

.sidebar-header {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 18px 16px;
  font-size: 17px;
  font-weight: 600;
  color: #1f2329;
  border-bottom: 1px solid #f0f1f3;
}

.conversations {
  flex: 1;
  min-height: 0;
  overflow: auto;
  padding: 8px;
}

/* ---------- 消息区 ---------- */
.chat-main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  background: #f5f6f8;
}

.chat-bubbles {
  flex: 1;
  min-height: 0;
  padding: 24px 24px 8px;
  display: flex;
  flex-direction: column;
}

.bubble-list {
  flex: 1;
  min-height: 0;
  overflow: hidden;
  max-width: 860px;
  width: 100%;
  margin: 0 auto;
}

.chat-tip {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #9aa0a6;
  font-size: 14px;
}

.chat-welcome {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 auto;
  max-width: 640px;
}

.welcome-icon {
  font-size: 44px;
  line-height: 1;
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

/* ---------- 输入区 ---------- */
.chat-input {
  padding: 8px 24px 20px;
  background: linear-gradient(180deg, rgba(245, 246, 248, 0) 0%, #f5f6f8 40%);
}

.composer {
  max-width: 860px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.composer-attachments {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 10px;
  background: #fff;
  border: 1px solid #eceef1;
  border-radius: 12px;
}

.attachment-item {
  position: relative;
  flex-shrink: 0;
}

.attachment-thumb {
  width: 48px;
  height: 48px;
  border-radius: 8px;
  object-fit: cover;
  border: 1px solid #eceef1;
  display: block;
}

.attachment-remove {
  position: absolute;
  top: -6px;
  right: -6px;
  width: 18px;
  height: 18px;
  line-height: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  border: none;
  border-radius: 50%;
  background: rgba(0, 0, 0, 0.55);
  color: #fff;
  font-size: 13px;
  cursor: pointer;
  padding: 0;
}

.attachment-remove:hover {
  background: rgba(0, 0, 0, 0.75);
}

.attachment-name {
  font-size: 12px;
  color: #8a9099;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* 关键：给 Sender 明确的宽度约束，否则 textarea 会塌陷成 0 宽而无法输入 */
.composer-sender {
  display: block;
  width: 100%;
  min-width: 0;
  background: #fff;
  border-radius: 14px;
  border: 1px solid #eceef1;
  box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04);
}

.composer-sender:focus-within {
  border-color: #b6c2ff;
  box-shadow: 0 0 0 3px rgba(100, 108, 255, 0.1);
}

.composer-sender :deep(textarea) {
  min-height: 24px;
}

.attach-btn {
  color: #6b7280;
}

.attach-icon {
  font-size: 17px;
  line-height: 1;
}

.attach-upload :deep(.ant-upload) {
  display: block;
}

.composer-hint {
  text-align: center;
  font-size: 12px;
  color: #a6acb5;
  user-select: none;
}

@media (max-width: 768px) {
  .sidebar {
    display: none;
  }

  .chat-input {
    padding: 8px 12px 14px;
  }

  .chat-bubbles {
    padding: 12px 12px 0;
  }

  .composer-hint {
    display: none;
  }
}
</style>
