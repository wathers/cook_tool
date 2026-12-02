import { describe, it, expect, beforeEach } from 'vitest'
import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import App from '@/App.vue'

describe('App.vue', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
  })

  it('renders properly', () => {
    const wrapper = mount(App, {
      global: {
        plugins: [createPinia()],
        stubs: {
          Chat: {
            template: '<div class="chat-stub">Chat Component</div>'
          }
        }
      }
    })
    
    expect(wrapper.exists()).toBe(true)
  })

  it('contains Chat component', () => {
    const wrapper = mount(App, {
      global: {
        plugins: [createPinia()],
        stubs: {
          Chat: {
            template: '<div class="chat-stub">Chat Component</div>'
          }
        }
      }
    })
    
    expect(wrapper.find('.chat-stub').exists()).toBe(true)
  })
})
