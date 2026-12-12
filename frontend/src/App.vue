<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, useTemplateRef } from 'vue'
import ChallengeResult from './ChallengeResult.vue'
import GameTable from './GameTable.vue'
import RoundOpening from './RoundOpening.vue'
import VictoryResult from './VictoryResult.vue'
import WorldDrawer from './WorldDrawer.vue'
import { faces, type ChatMessage, type Player, type Reveal, type RoomAction, type Round, type RoundIntro, type Seat, type ServerEvent } from './game'
import './tavern.css'

const nickname = ref('')
const nicknameInput = useTemplateRef('nicknameInput')
const roomInput = ref('')
const agentName = ref('')
const playerId = ref('')
const roomId = ref('')
const ownerId = ref('')
const seats = ref<Seat[]>([])
const seatOrder = ref<string[]>([])
const me = computed(() => seats.value.find(p => p.id === playerId.value))
const isOwner = computed(() => ownerId.value === playerId.value && !!playerId.value)
const canStart = computed(() => isOwner.value && seats.value.length >= 2 && seats.value.every(p => p.is_ready))
const round = ref<Round | null>(null)
const opening = ref<RoundIntro | null>(null)
const reveal = ref<Reveal | null>(null)
const pendingWinner = ref('')
const onTableOverlay = computed(() => !!(opening.value || reveal.value || pendingWinner.value))
const winner = ref('')
const log = ref<string[]>([])
const chat = ref<ChatMessage[]>([])
const worldChat = ref<ChatMessage[]>([])
const notice = ref('')
const copied = ref(false)
const pending = ref<RoomAction | ''>('')
const connection = ref<'未连接' | '连接中' | '已连接' | '连接已断开'>('未连接')
const entering = computed(() => !!pending.value || connection.value === '连接中')
const connected = computed(() => connection.value === '已连接')
const locked = computed(() => !!pending.value || connection.value !== '已连接')
let socket: WebSocket | null = null
let copyTimer: number
let ownReady = false

function updateSeats(players: Player[]) {
  seats.value = players.map(p => ({ ...p, alive: true, count: 0, pulls: 0 }))
  ownReady = !!me.value?.is_ready
}

function resetRoom() {
  ownReady = false
  roomId.value = ''
  roomInput.value = ''
  ownerId.value = ''
  seats.value = []
  seatOrder.value = []
  round.value = null
  opening.value = null
  reveal.value = null
  pendingWinner.value = ''
  winner.value = ''
  log.value = []
  chat.value = []
  copied.value = false
  pending.value = ''
  notice.value = ''
}

function finishVictory() {
  winner.value = pendingWinner.value
  pendingWinner.value = ''
}

function returnToRoom() {
  seatOrder.value = []
  round.value = null
  winner.value = ''
  log.value = []
}

function onEvent(data: ServerEvent) {
  switch (data.type) {
    case 'error':
      notice.value = data.message
      pending.value = ''
      break
    case 'create_room':
      roomId.value = data.room_id
      ownerId.value = playerId.value
      updateSeats([{ id: playerId.value, is_ready: ownReady }])
      pending.value = ''
      break
    case 'join_room':
      if (!roomId.value) {
        ownerId.value = data.player_list[0]?.id ?? ''
        pending.value = ''
      }
      if (pending.value === 'add_agent') pending.value = ''
      roomId.value = data.room_id
      updateSeats(data.player_list)
      break
    case 'ready_game':
      updateSeats(data.player_list)
      if (data.player_id === playerId.value) pending.value = ''
      break
    case 'leave_room':
      if (data.player_id === playerId.value) resetRoom()
      else {
        updateSeats(data.player_list ?? [])
        if (data.player_id === ownerId.value) ownerId.value = data.player_list?.[0]?.id ?? ''
      }
      break
    case 'start_game':
    case 'new_turn': {
      if (data.type === 'start_game') seatOrder.value = data.seat_order
      const number = data.turn ?? (data.type === 'start_game' ? 1 : (round.value?.number ?? 0) + 1)
      const handCount = data.type === 'new_turn' ? data.hand_count ?? data.current_cards.length : data.current_cards.length
      round.value = {
        number, hand: data.current_cards, target: data.target_type, turn: data.current_turn,
        deadline: data.turn_deadline, lastPlayer: '', lastCount: 0, total: 0,
      }
      seats.value.forEach(p => { p.count = p.alive ? handCount : 0 })
      opening.value = { number, target: data.target_type, handCount }
      log.value.push(`第 ${number} 轮开始，指定牌为${faces[data.target_type].name}`)
      pending.value = ''
      break
    }
    case 'play_cards': {
      const table = round.value
      if (!table) return
      const count = 'card' in data ? data.card.length : data.card_count
      const player = seats.value.find(p => p.id === data.player_id)
      if (player) player.count = Math.max(0, player.count - count)
      if ('card' in data) {
        for (const card of data.card) {
          const index = table.hand.findIndex(c => c.type === card.type)
          if (index >= 0) table.hand.splice(index, 1)
        }
        pending.value = ''
      }
      table.lastPlayer = data.player_id
      table.lastCount = count
      table.total += count
      table.turn = data.current_turn
      table.deadline = data.turn_deadline
      log.value.push(`${data.player_id} 打出 ${count} 张牌`)
      break
    }
    case 'challenge': {
      const table = round.value
      if (!table) return
      opening.value = null
      const loser = data.result ? table.lastPlayer : data.player_id
      const player = seats.value.find(p => p.id === loser)
      if (player) {
        player.pulls++
        player.alive = !data.judge_result
        if (!player.alive) player.count = 0
      }
      // 下一轮的私有发牌消息可能紧接着到达，翻牌画面使用本轮快照。
      reveal.value = {
        round: table.number,
        challenger: data.player_id, accused: table.lastPlayer, target: table.target,
        cards: data.really_cards, lied: data.result, loser, pulls: player?.pulls ?? 1,
        eliminated: data.judge_result, next: data.current_turn,
      }
      log.value.push(`${data.player_id} 质疑 ${table.lastPlayer}，质疑${data.result ? '成功' : '失败'}，${loser}${data.judge_result ? ' 中弹淘汰' : ' 空枪存活'}`)
      table.turn = data.current_turn
      table.deadline = data.turn_deadline
      table.lastPlayer = ''
      table.lastCount = 0
      table.total = 0
      pending.value = ''
      break
    }
    case 'game_over':
      if (pendingWinner.value || winner.value) break
      opening.value = null
      // 先播完最后一次质疑和胜利动画，再在牌桌上公布赢家。
      pendingWinner.value = data.winner_id
      for (const seat of seats.value) seat.is_ready = false
      ownReady = false
      log.value.push(`${data.winner_id} 赢得了本局`)
      pending.value = ''
      break
    case 'chat':
      chat.value.push({ player_id: data.player_id, content: data.content })
      break
    case 'world_chat':
      worldChat.value.push({ player_id: data.player_id, content: data.content })
      if (worldChat.value.length > 200) worldChat.value.shift()
      break
    case 'snapshot': {
      // 断线重连后，用服务端的全量快照覆盖本地状态
      const snap = data.snapshot
      opening.value = null
      reveal.value = null
      pendingWinner.value = ''
      winner.value = ''
      if (!snap.is_start) log.value = []
      roomId.value = snap.room_id ?? ''
      ownerId.value = snap.owner_id ?? ''
      seatOrder.value = snap.seat_order
      seats.value = snap.players.map(p => ({
        id: p.id, is_ready: p.is_ready, alive: p.is_alive ?? true,
        count: p.is_alive === false ? 0 : p.hand_count, pulls: p.pulls,
      }))
      if (snap.is_start && snap.current_turn) {
        round.value = {
          number: snap.turn ?? round.value?.number ?? 1,
          hand: me.value?.alive ? data.current_cards ?? [] : [], target: snap.target_type,
          turn: snap.current_turn, deadline: snap.turn_deadline ?? 0,
          lastPlayer: snap.last_count ? snap.last_player ?? '' : '', lastCount: snap.last_count,
          total: snap.last_count,
        }
      } else {
        round.value = null
      }
      pending.value = ''
      notice.value = ''
      break
    }
  }
}

async function connect(name: string) {
  if (socket?.readyState === WebSocket.OPEN && playerId.value === name) return
  socket?.close()
  socket = null
  connection.value = '连接中'
  const response = await fetch('/login', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ player_id: name }),
  })
  if (!response.headers.get('content-type')?.includes('application/json')) {
    throw new Error('无法连接游戏服务器，请重试。')
  }
  const player = await response.json()
  if (!response.ok) throw new Error(player.message || '入座失败，请重试。')
  if (player.id !== playerId.value) {
    ownReady = !!player.is_ready
    worldChat.value = []
  }
  playerId.value = player.id
  localStorage.setItem('nickname', player.id)
  const url = new URL('/ws', location.href)
  url.protocol = location.protocol === 'https:' ? 'wss:' : 'ws:'
  url.searchParams.set('player_id', player.id)
  const ws = new WebSocket(url)
  socket = ws
  await new Promise<void>((resolve, reject) => {
    ws.onopen = () => {
      ws.send(JSON.stringify({ type: 'connect_world', data: {} }))
      connection.value = '已连接'
      resolve()
    }
    ws.onmessage = event => { if (ws === socket) onEvent(JSON.parse(event.data)) }
    ws.onerror = () => reject(new Error('无法连接游戏服务器，请重试。'))
    ws.onclose = () => {
      if (ws !== socket) return
      socket = null
      connection.value = '连接已断开'
      opening.value = null
      reveal.value = null
      pending.value = ''
      notice.value = roomId.value ? '连接已断开，牌桌已停止同步。' : '连接已断开，请重试。'
      reject(new Error(notice.value))
    }
  })
}

async function reconnect() {
  if (connection.value === '连接中') return
  try {
    await connect(playerId.value)
    notice.value = '连接已恢复，断线期间的消息无法补发。'
  } catch {
    connection.value = '连接已断开'
    notice.value = '重连失败，请检查服务器后重试。'
  }
}

function send(type: RoomAction, extra: Record<string, unknown> = {}) {
  if (socket?.readyState !== WebSocket.OPEN) throw new Error('连接已断开，请重试。')
  socket.send(JSON.stringify({ type, data: { player_id: playerId.value, room_id: roomId.value, ...extra } }))
}

// 昵称框回车只连接世界频道。创建和加入房间共用这条连接。
async function enter(type?: 'create_room' | 'join_room') {
  if (entering.value) return
  const name = nickname.value.trim()
  const code = roomInput.value.trim().toUpperCase()
  if (!name) { notice.value = '请先输入你的昵称。'; return }
  if (type === 'join_room' && !/^[A-Z0-9]{6}$/.test(code)) {
    notice.value = '请输入 6 位房间号。'
    return
  }
  nickname.value = name
  pending.value = type ?? ''
  notice.value = ''
  try {
    await connect(name)
    if (type) send(type, type === 'join_room' ? { room_id: code } : {})
  } catch (error) {
    if (connection.value === '连接中') connection.value = '未连接'
    notice.value = error instanceof Error ? error.message : '连接失败，请重试。'
    pending.value = ''
  }
}

function action(type: RoomAction, extra: Record<string, unknown> = {}) {
  if (locked.value || onTableOverlay.value) return
  pending.value = type
  notice.value = ''
  try { send(type, extra) }
  catch { pending.value = ''; notice.value = '发送失败，请检查连接。' }
}

function addAgent() {
  const name = agentName.value.trim()
  if (!name) { notice.value = '请先给 AI 玩家起个名字。'; return }
  if (name.length > 20) { notice.value = '名字最多 20 个字符。'; return }
  action('add_agent', { agent_name: name })
}

function say(content: string, channel: 'chat' | 'world_chat' = 'chat') {
  // 聊天与回合无关，不受 locked 限制
  try { send(channel, { content }) }
  catch { notice.value = '发送失败，请检查连接。' }
}

function play(indices: number[]) {
  const table = round.value
  if (table && table.turn === playerId.value && indices.length >= 1 && indices.length <= 3) {
    action('play_cards', { card: indices.map(i => table.hand[i]) })
  }
}

async function copyCode() {
  try {
    await navigator.clipboard.writeText(roomId.value)
    copied.value = true
    clearTimeout(copyTimer)
    copyTimer = window.setTimeout(() => { copied.value = false }, 2000)
  } catch { notice.value = '请选中房间号，手动复制。' }
}

onUnmounted(() => { clearTimeout(copyTimer); socket?.close(); socket = null })

// 刷新后自动用上次的昵称重新登录并重连，后端会推快照恢复牌桌
onMounted(async () => {
  const saved = localStorage.getItem('nickname')
  if (!saved) return
  nickname.value = saved
  try { await connect(saved) }
  catch { connection.value = '未连接' }
})
</script>

<template>
  <div v-if="notice && (!roomId || connection === '已连接')" role="alert" class="notice">
    {{ notice }}<button aria-label="关闭提示" @click="notice = ''">×</button>
  </div>
  <div v-if="roomId && connection !== '已连接'" class="connection-bar">
    <span role="status">{{ connection === '连接中' ? '正在重新连接…' : notice || '与牌桌的连接已断开' }}</span>
    <button class="quiet" :disabled="connection === '连接中'" @click="reconnect">重新连接</button>
  </div>
  <div class="tavern">
    <header class="topbar" :class="{ 'game-bar': round, 'lobby-bar': !roomId }" :inert="onTableOverlay">
      <div class="brand-group">
        <WorldDrawer v-if="!round" :messages="worldChat" :player-id="playerId" :connected="connected"
          :connecting="connection === '连接中'" :in-room="!!roomId"
          @send="say($event, 'world_chat')" @connect="roomId ? reconnect() : nicknameInput?.focus()" />
        <div class="brand"><img v-if="!round" src="/tavern.svg" alt="" width="28" height="28"><span>骗子酒馆</span></div>
        <span v-if="round" class="room-chip">房间 {{ roomId }}</span>
      </div>
      <div class="header-actions">
        <div v-if="!round" class="network" role="status" :class="{ connected }">
          <i class="dot" :class="{ online: connected }"></i>
          <span>{{ connection }}</span>
          <strong v-if="connected" :title="playerId">{{ playerId }}</strong>
        </div>
        <span v-if="round">第 {{ round.number }} 轮</span>
        <button v-if="winner" class="primary" :disabled="locked" @click="returnToRoom">再来一局</button>
        <button v-if="roomId" class="quiet" :disabled="locked || (!!round && !winner)" :title="round && !winner ? '对局进行中，无法离开房间' : undefined" @click="action('leave_room', { target_player_id: playerId })">{{ winner ? '返回大厅' : '离开房间' }}</button>
      </div>
    </header>

    <main v-if="!roomId" class="lobby">
      <section class="lobby-intro">
        <h1>骗子酒馆</h1>
        <p class="tagline">出牌，吹牛，质疑。<br>输的人，扣动扳机。</p>
        <ol class="rules">
          <li><div><strong>盖牌出牌</strong>每次打出 1 到 3 张，声称它们都是本轮的指定牌。</div></li>
          <li><div><strong>质疑上家</strong>不信他？翻开他刚打出的牌，看看是不是在撒谎。</div></li>
          <li><div><strong>扣动扳机</strong>输的人对自己扣一次左轮，活到最后的人获胜。</div></li>
        </ol>
      </section>
      <section class="entry panel" aria-label="进入房间">
        <form class="field" @submit.prevent="enter()">
          <label for="nick">你的昵称</label>
          <div class="nickname-control">
            <input id="nick" ref="nicknameInput" v-model="nickname" maxlength="20" placeholder="输入昵称" autocomplete="nickname"
              enterkeyhint="go" :disabled="entering">
            <button v-if="!connected || nickname.trim() !== playerId" type="submit" :disabled="entering" title="按 Enter 连接世界频道">
              {{ connection === '连接中' ? '连接中…' : '连接世界' }}
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="M20 5v10H4m6-6-6 6 6 6"/></svg>
            </button>
          </div>
        </form>
        <button class="primary" :disabled="entering" @click="enter('create_room')">{{ pending === 'create_room' ? '正在创建…' : '创建房间' }}</button>
        <div class="separator">或者加入朋友的房间</div>
        <form class="field" @submit.prevent="enter('join_room')">
          <label for="code">房间号</label>
          <div class="join-controls"><input id="code" v-model="roomInput" class="code-input" placeholder="6 位房间号" maxlength="6" autocomplete="off" spellcheck="false" :disabled="entering">
            <button class="outline" :disabled="entering">{{ pending === 'join_room' ? '正在加入…' : '加入房间' }}</button>
          </div>
        </form>
      </section>
    </main>

    <main v-else-if="!round" class="waiting">
      <div class="waiting-heading"><h1>等待玩家加入</h1><p>所有人准备后，房主点击开始即可发牌。</p></div>
      <div class="waiting-columns">
        <section class="invite panel" aria-label="邀请朋友">
          <span>房间号</span><strong class="invite-code">{{ roomId }}</strong>
          <button class="outline" @click="copyCode">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15V6a2 2 0 0 1 2-2h9"/></svg>
            {{ copied ? '已复制' : '复制房间号' }}
          </button>
          <p>把房间号发给朋友，他们在大厅输入即可加入。</p>
        </section>
        <section class="seats-panel panel">
          <div class="seats-heading"><h2>座位</h2><span>{{ seats.length }} / 4 人</span></div>
          <div v-for="(p, i) in seats" :key="p.id" class="seat" :class="{ own: p.id === playerId }">
            <span class="avatar" :data-seat="i">{{ Array.from(p.id).at(-1) }}</span>
            <div class="name-block"><strong>{{ p.id }}</strong><small v-if="p.id === playerId">你</small></div>
            <span v-if="p.is_agent" class="ai-badge">AI</span>
            <span v-if="p.id === ownerId" class="host-badge"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="m3 8 4 4 5-7 5 7 4-4-2 11H5z"/></svg>房主</span>
            <span class="ready-status"><i class="dot" :class="{ online: p.is_ready }"></i>{{ p.is_ready ? '已准备' : '未准备' }}</span>
          </div>
          <div v-for="n in 4 - seats.length" :key="'empty' + n" class="seat vacant"><span class="avatar"></span>等待加入…</div>
          <form v-if="isOwner && seats.length < 4" class="field agent-add" @submit.prevent="addAgent">
            <label for="agent-name">添加 AI 玩家</label>
            <div class="join-controls">
              <input id="agent-name" v-model="agentName" maxlength="20" placeholder="AI 玩家名字" :disabled="locked">
              <button class="outline" :disabled="locked || !agentName.trim()">{{ pending === 'add_agent' ? '正在添加…' : '添加 AI' }}</button>
            </div>
          </form>
          <div class="waiting-actions">
            <button :class="isOwner ? 'outline' : 'primary'" :disabled="locked" @click="action('ready_game')">{{ me?.is_ready ? '取消准备' : '准备' }}</button>
            <button v-if="isOwner" class="primary" :disabled="locked || !canStart" @click="action('start_game')">{{ pending === 'start_game' ? '正在发牌…' : '开始游戏' }}</button>
          </div>
          <small>至少需要 2 人，全员准备后由房主开始。</small>
        </section>
      </div>
    </main>
    <GameTable v-else-if="me" :round="round" :me="me" :seats="seats" :seat-order="seatOrder" :chat="chat" :winner="winner"
      :locked="locked || onTableOverlay" :inert="onTableOverlay" :class="{ 'opening-underlay': opening }"
      @play="play" @challenge="action('challenge')" @chat="say" />
    <ChallengeResult v-if="reveal" :key="reveal.round" :result="reveal"
      :next-scene="pendingWinner ? 'victory' : opening ? 'round' : null" @continue="reveal = null" />
    <VictoryResult v-else-if="pendingWinner" :winner="pendingWinner" @finish="finishVictory" />
    <RoundOpening v-else-if="opening" :key="opening.number" :intro="opening" @finish="opening = null" />
  </div>
</template>
