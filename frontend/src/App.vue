<script setup lang="ts">
import { XProvider, zh_CN } from 'ant-design-x-vue'
import Chat from './views/Chat.vue'

const theme = {
  token: {
    colorPrimary: '#646cff',
    borderRadius: 10,
    fontFamily:
      "Inter, -apple-system, BlinkMacSystemFont, 'PingFang SC', 'Microsoft YaHei', system-ui, sans-serif",
  },
}
</script>

<template>
  <XProvider :locale="zh_CN" :theme="theme">
    <Chat />
  </XProvider>
</template>
