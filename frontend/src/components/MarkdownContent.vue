<script setup lang="ts">
/**
 * 聊天消息的 Markdown 渲染
 * 基于 @ant-design-x-vue/x-markdown：流式友好（未闭合语法降级显示 / 增量分段解析）
 */
import { computed, h } from 'vue'
import type { Component } from 'vue'
import { HighlightCode, XMarkdown } from '@ant-design-x-vue/x-markdown'
import type { ComponentProps, StreamingOption } from '@ant-design-x-vue/x-markdown'
import '@ant-design-x-vue/x-markdown/themes/light.css'

const props = defineProps<{
  content: string
  streaming?: boolean
}>()

/**
 * SSE 已经把内容逐段推过来，这里不再开打字机（typewriter）避免二次节流；
 * 只做增量分段解析 + 未闭合语法当完整文本显示 + 淡入。
 */
const streamingOption = computed<boolean | StreamingOption>(() =>
  props.streaming
    ? {
        hasNextChunk: true,
        // 流结束后整篇重渲染一次，避免中途“半截语法”的临时表现被保留下来
        incremental: { keepSectionsOnEnd: false },
        incompleteMarkdown: 'complete',
        enableAnimation: true,
      }
    : false
)

/** 取出代码块的纯文本内容 */
function textOf(children: unknown): string {
  if (typeof children === 'string') return children
  if (Array.isArray(children)) {
    return children.map((item) => (typeof item === 'string' ? item : '')).join('')
  }
  return ''
}

/** 从 class="language-ts" 里取出语言名 */
function languageOf(codeProps: ComponentProps): string {
  const className = String(codeProps.className || codeProps.class || '')
  return className.match(/language-(\w+)/)?.[1] || ''
}

/** 围栏代码交给 HighlightCode，行内代码保持 <code> */
const CodeBlock: Component = (codeProps: ComponentProps) => {
  const text = textOf(codeProps.children)
  if (!codeProps.block) {
    return h('code', { class: codeProps.className }, text)
  }
  return h(HighlightCode, { lang: languageOf(codeProps), children: text })
}

// 组件映射保持引用稳定，避免流式输出时反复重建
const components: Record<string, Component> = { code: CodeBlock }
</script>

<template>
  <XMarkdown
    class-name="x-markdown-light chat-markdown"
    :content="content"
    :streaming="streamingOption"
    :components="components"
    open-links-in-new-tab
  />
</template>

<style>
.chat-markdown {
  font-size: 14px;
  line-height: 1.7;
  word-break: break-word;
}

.chat-markdown > :first-child {
  margin-top: 0;
}

.chat-markdown > :last-child {
  margin-bottom: 0;
}

.chat-markdown table {
  display: block;
  max-width: 100%;
  overflow-x: auto;
  border-collapse: collapse;
}

.chat-markdown th,
.chat-markdown td {
  padding: 6px 10px;
  border: 1px solid #e9ebf0;
  white-space: nowrap;
}

.chat-markdown th {
  background: #fafbfc;
  font-weight: 600;
}

.chat-markdown blockquote {
  margin: 12px 0;
  padding: 4px 12px;
  border-left: 3px solid #d9dce3;
  color: #5c6270;
}

.chat-markdown ul,
.chat-markdown ol {
  padding-left: 1.4em;
}

.chat-markdown h1,
.chat-markdown h2,
.chat-markdown h3 {
  margin: 16px 0 8px;
  line-height: 1.35;
}
</style>
