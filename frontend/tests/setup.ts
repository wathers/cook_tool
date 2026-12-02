/**
 * Vitest 全局设置
 */
import { config } from '@vue/test-utils'

// 配置全局 mocks
config.global.mocks = {
  // 可以在这里添加全局 mock
}

// 配置全局 stubs
config.global.stubs = {
  // 对于一些复杂的第三方组件，可以在这里进行 stub
}
