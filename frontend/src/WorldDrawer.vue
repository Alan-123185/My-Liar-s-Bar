<script setup lang="ts">
import { computed, ref, useTemplateRef, watch } from 'vue'
import type { ChatMessage, WorldPlayer } from './game'

const props = defineProps<{
  messages: ChatMessage[]
  playerId: string
  connected: boolean
  connecting: boolean
  inRoom: boolean
}>()
const emit = defineEmits<{ send: [content: string]; connect: [] }>()
const drawer = useTemplateRef('drawer')
const history = useTemplateRef('history')
const open = ref(false)
const tab = ref<'chat' | 'players'>('chat')
const draft = ref('')
const unread = ref(false)
const reading = computed(() => open.value && tab.value === 'chat')
const players = ref<WorldPlayer[]>([])
const loading = ref(false)
const failed = ref(false)
const status = { idle: '空闲', in_room: '房间中', playing: '游戏中' }

function show() {
  drawer.value?.showModal()
  open.value = true
}

function send() {
  const content = draft.value.trim()
  if (!props.connected || !content) return
  emit('send', content)
  draft.value = ''
}

function avatarColor(name: string) {
  return name.charCodeAt(0) % 4
}

watch(() => props.playerId, () => {
  draft.value = ''
  unread.value = false
})

watch([reading, () => props.messages.at(-1)], ([visible, last], [, previous]) => {
  if (visible) {
    unread.value = false
    if (history.value) history.value.scrollTop = history.value.scrollHeight
  } else if (last && last !== previous && last.player_id !== props.playerId) {
    unread.value = true
  }
}, { flush: 'post' })

// 只在查看在线名单时请求。切走或开局后停止刷新，丢弃未完成的结果。
watch(() => open.value && tab.value === 'players', (visible, _, onCleanup) => {
  if (!visible) return
  const controller = new AbortController()
  const { signal } = controller
  let timer: number
  async function refresh() {
    try {
      const response = await fetch('/world', { method: 'POST', signal })
      if (!response.ok) throw new Error()
      const data: { player_list: WorldPlayer[] } | WorldPlayer[] = await response.json()
      if (signal.aborted) return
      const list = Array.isArray(data) ? data : data.player_list
      players.value = list.map(({ id, status }) => ({ id, status }))
      failed.value = false
    } catch {
      if (!signal.aborted) failed.value = true
    } finally {
      if (!signal.aborted) {
        loading.value = false
        timer = window.setTimeout(refresh, 5000)
      }
    }
  }
  loading.value = true
  void refresh()
  onCleanup(() => {
    controller.abort()
    window.clearTimeout(timer)
  })
})
</script>

<template>
  <button class="world-trigger" aria-label="世界频道" title="世界频道" aria-haspopup="dialog"
    aria-controls="world-drawer" :aria-expanded="open" @click="show">
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
      <path d="M21 11c0 4.6-4 8-9 8a11 11 0 0 1-3.3-.5L3 21l1.5-5A7.4 7.4 0 0 1 3 11c0-4.6 4-8 9-8s9 3.4 9 8Z"/>
      <path d="M8 11h.1m3.9 0h.1m3.9 0h.1" stroke-width="2.5"/>
    </svg>
    <span>世界频道</span>
    <svg class="chevron" width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="m6 3 5 5-5 5"/></svg>
    <i v-if="unread" class="unread"></i>
  </button>

  <dialog id="world-drawer" ref="drawer" class="world-drawer" aria-labelledby="world-title"
    @close="open = false" @click.self="drawer?.close()">
    <div class="drawer-sheet">
      <header>
        <svg width="30" height="30" viewBox="0 0 32 32" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true">
          <circle cx="16" cy="16" r="13"/><ellipse cx="16" cy="16" rx="6" ry="13"/>
          <path d="M3 16h26M6 8.5Q16 13 26 8.5M6 23.5Q16 19 26 23.5"/>
        </svg>
        <h2 id="world-title">世界频道</h2>
        <button class="quiet close" aria-label="关闭世界频道" @click="drawer?.close()">
          <svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" aria-hidden="true"><path d="m4 4 12 12M16 4 4 16"/></svg>
        </button>
      </header>

      <div class="world-tabs" role="group" aria-label="切换频道内容">
        <button :aria-pressed="tab === 'chat'" @click="tab = 'chat'">世界聊天<i v-if="unread" class="unread"></i></button>
        <button :aria-pressed="tab === 'players'" @click="tab = 'players'">在线玩家</button>
      </div>

      <template v-if="tab === 'chat'">
        <div ref="history" class="scroll-area messages" role="log" aria-label="世界聊天记录">
          <div v-if="!messages.length" class="empty">
            <svg width="88" height="72" viewBox="0 0 88 72" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true">
              <g transform="rotate(-14 31 37)">
                <rect x="13" y="12" width="37" height="51" rx="5" fill="var(--panel)"/>
                <path d="M32 28a10 10 0 1 0 7 15 11 11 0 0 1-7-15Z" fill="currentColor" stroke="none"/>
              </g>
              <g transform="rotate(12 55 36)">
                <rect x="36" y="9" width="38" height="54" rx="5" fill="var(--panel)"/>
                <path d="m55 24 3 9 9 3-9 3-3 9-3-9-9-3 9-3Z" fill="currentColor" stroke="none"/>
                <path d="M42 16h3m20 40h3" stroke-linecap="round"/>
              </g>
            </svg>
            <strong>{{ connected ? '还没有新消息' : '来酒馆聊聊' }}</strong>
            <p>{{ connected ? '和大家打个招呼吧。' : inRoom ? '重新连接后即可聊天。' : '在大厅输入昵称，按 Enter 连接世界频道。' }}</p>
          </div>
          <article v-for="(msg, i) in messages" :key="i" :class="{ own: msg.player_id === playerId }">
            <span class="avatar" :data-seat="avatarColor(msg.player_id)" aria-hidden="true">{{ Array.from(msg.player_id).at(-1) }}</span>
            <div class="message-body">
              <strong>{{ msg.player_id === playerId ? '我' : msg.player_id }}</strong>
              <p>{{ msg.content }}</p>
            </div>
          </article>
        </div>
        <footer>
          <form v-if="connected" class="chat-form" @submit.prevent="send">
            <input v-model="draft" maxlength="200" aria-label="世界聊天内容" placeholder="和大家说点什么…" enterkeyhint="send" autocomplete="off">
            <button class="primary" :disabled="!draft.trim()">发送</button>
          </form>
          <button v-else class="outline" :disabled="connecting" @click="drawer?.close(); emit('connect')">
            {{ connecting ? '连接中…' : inRoom ? '重新连接' : '去大厅输入昵称' }}
          </button>
        </footer>
      </template>

      <div v-else class="scroll-area roster" aria-label="在线玩家列表">
        <p v-if="loading" role="status">正在获取在线名单…</p>
        <p v-else-if="failed" role="status">暂时无法获取在线名单，稍后自动重试。</p>
        <template v-else>
          <p class="roster-count"><i class="dot online"></i>{{ players.length }} 人在线</p>
          <ul>
            <li v-for="p in players" :key="p.id">
              <span class="avatar" :data-seat="avatarColor(p.id)" aria-hidden="true">{{ Array.from(p.id).at(-1) }}</span>
              <strong>{{ p.id }}<small v-if="connected && p.id === playerId">你</small></strong>
              <span class="player-status" :class="p.status">{{ status[p.status] }}</span>
            </li>
          </ul>
        </template>
      </div>
    </div>
  </dialog>
</template>

<style scoped>
.world-trigger {
  position: fixed; z-index: 2; left: 0; top: 50%; transform: translateY(-50%);
  display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 12px;
  width: 44px; padding: 16px 0 12px; color: var(--gold); font-weight: 700; font-size: 15px;
  border: 1px solid #73502b; border-left: 0; border-radius: 0 12px 12px 0;
  background: linear-gradient(90deg, #291c12, #342316); box-shadow: 2px 4px 12px #0003;
}
.world-trigger:hover { color: var(--bright); border-color: var(--gold) }
.world-trigger span { writing-mode: vertical-rl; letter-spacing: 3px }
.unread {
  position: absolute; right: 4px; top: 8px; width: 9px; height: 9px;
  border-radius: 50%; background: var(--bright); box-shadow: 0 0 0 2px var(--panel);
}
.world-drawer {
  position: fixed; inset: 0 auto 0 0; margin: 0; padding: 0; width: min(414px, 100%);
  height: 100%; height: 100dvh; max-height: none; max-width: none;
  color: var(--ink); background: var(--inset); border: 0; border-right: 1px solid #694729;
  box-shadow: 12px 0 48px #0006; transform: translateX(-100%);
  transition: transform .3s ease, display .3s allow-discrete, overlay .3s allow-discrete;
}
.world-drawer[open] { transform: none }
.world-drawer::backdrop {
  background: #0b0704a6; opacity: 0;
  transition: opacity .3s, display .3s allow-discrete, overlay .3s allow-discrete;
}
.world-drawer[open]::backdrop { opacity: 1 }
@starting-style {
  .world-drawer[open] { transform: translateX(-100%) }
  .world-drawer[open]::backdrop { opacity: 0 }
}
:global(html:has(.world-drawer[open])) { overflow: hidden }
.drawer-sheet { display: flex; flex-direction: column; height: 100% }
header, .world-tabs, footer { flex: none; background: var(--panel) }
header {
  display: flex; align-items: center; gap: 12px; padding: max(20px, env(safe-area-inset-top)) 20px 12px 24px;
  color: var(--gold);
}
h2 { flex: 1; color: var(--ink); font: 700 24px/1.4 var(--serif); letter-spacing: 2px }
.close { display: grid; place-items: center; min-height: 38px; width: 38px; padding: 0; color: var(--soft) }
.world-tabs { display: flex; padding: 0 20px; gap: 12px; border-bottom: 1px solid var(--edge) }
.world-tabs button {
  position: relative; flex: 1; padding: 14px 0; border: none; background: transparent;
  font-size: 16px; font-weight: 700; color: var(--muted);
}
.world-tabs button[aria-pressed=true], .world-tabs button:hover { color: var(--bright) }
.world-tabs button[aria-pressed=true]::after {
  content: ''; position: absolute; inset: auto 0 -1px; height: 3px; border-radius: 3px 3px 0 0; background: var(--gold);
}
.world-tabs .unread { right: calc(50% - 48px); top: 17px }
.scroll-area {
  flex: 1; min-height: 0; overflow: auto; overscroll-behavior: contain;
  scrollbar-width: thin; scrollbar-color: var(--edge) transparent; padding: 22px 20px;
}
.empty {
  min-height: 100%; display: flex; align-items: center; justify-content: center; flex-direction: column;
  text-align: center; color: var(--muted); gap: 8px; font-size: 14px; line-height: 1.6;
}
.empty strong { color: var(--soft); font: 700 19px/1.5 var(--serif); letter-spacing: 1px }
.empty svg { color: var(--gold); margin-bottom: 10px }
article, .roster li { display: flex; gap: 12px; align-items: flex-start; overflow-wrap: anywhere }
article + article { margin-top: 20px }
.avatar { width: 38px; height: 38px; font-size: 16px }
.message-body { display: grid; gap: 6px; max-width: 78%; justify-items: start }
.message-body strong { font-size: 13px; color: var(--muted) }
.message-body p {
  white-space: pre-wrap; padding: 10px 14px; border: 1px solid var(--line); border-radius: 3px 12px 12px;
  font-size: 15px; line-height: 1.6; background: #2b2019;
}
article.own { flex-direction: row-reverse }
.own .message-body { justify-items: end }
.own strong { color: var(--gold) }
.own p { background: #3c2b17; border-color: #684924; border-radius: 12px 3px 12px 12px }
footer { padding: 16px 20px max(18px, env(safe-area-inset-bottom)); border-top: 1px solid var(--line) }
.chat-form { padding: 0; border: none }
.chat-form input { font-size: 16px; padding: 0 12px }
footer .outline { width: 100%; min-height: 44px }
.roster p { color: var(--muted); font-size: 14px }
.roster-count { display: flex; align-items: center; gap: 8px }
.roster ul { margin: 6px 0 0; list-style: none; padding: 0 }
.roster li { align-items: center; padding: 16px 0; border-bottom: 1px solid var(--line) }
.roster strong { flex: 1; min-width: 0; font-size: 16px }
.roster small { margin-left: 8px; color: var(--gold) }
.player-status { flex: none; font-size: 13px; color: var(--muted) }
.idle { color: #96cca6 }
.playing { color: var(--gold) }
@media (max-width: 1080px) {
  .world-trigger {
    position: relative; top: auto; transform: none; width: 40px; height: 40px;
    padding: 0; border-radius: 9px; border-left: 1px solid #73502b;
  }
  .world-trigger span, .chevron { display: none }
  .world-trigger .unread { top: 4px }
}
@media (prefers-reduced-motion: reduce) {
  .world-drawer, .world-drawer::backdrop { transition: none }
}
</style>
