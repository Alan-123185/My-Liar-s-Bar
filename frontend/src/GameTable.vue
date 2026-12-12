<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, useTemplateRef, watch } from 'vue'
import ChamberMeter from './ChamberMeter.vue'
import { faces, type ChatMessage, type Round, type Seat } from './game'

const props = defineProps<{
  round: Round
  seats: Seat[]
  seatOrder: string[]
  me: Seat
  chat: ChatMessage[]
  winner: string
  locked: boolean
}>()
const emit = defineEmits<{ play: [indices: number[]]; challenge: []; chat: [content: string] }>()
const selection = ref<number[]>([])
const opponents = computed(() => {
  const { seats, seatOrder, me } = props
  const index = seatOrder?.indexOf(me.id) ?? -1
  if (index < 0) return seats.filter(p => p.id !== me.id)
  // 自己固定在下方，其余座位从下家开始，按行动方向从左到右排列。
  const ids = [...seatOrder.slice(index + 1), ...seatOrder.slice(0, index)]
  return ids.map(id => seats.find(p => p.id === id)).filter(p => p !== undefined)
})
const myTurn = computed(() => props.me.alive && !props.winner && props.round.turn === props.me.id)
const canAct = computed(() => myTurn.value && !props.locked)
const mustChallenge = computed(() => myTurn.value && !!props.round.lastPlayer &&
  opponents.value.every(p => !p.alive || p.count === 0))
const now = ref(Date.now())
const seconds = computed(() => Math.max(0, Math.round(props.round.deadline - now.value / 1000)))
const turnTotal = ref(30)
watch(() => props.round.deadline, () => { now.value = Date.now() }, { flush: 'sync' })
watch(() => props.round.deadline, d => { turnTotal.value = Math.max(1, Math.round(d - Date.now() / 1000)) }, { immediate: true })
// AI 回合不计时，前端不显示倒计时
const aiThinking = computed(() => !!props.seats.find(p => p.id === props.round.turn)?.is_agent)
const urgent = computed(() => !props.winner && !props.locked && !aiThinking.value && seconds.value <= 5)
let timer: number
onMounted(() => { timer = window.setInterval(() => { now.value = Date.now() }, 250) })
onUnmounted(() => window.clearInterval(timer))

const draft = ref('')
const chatBox = useTemplateRef('chatBox')
watch(() => props.chat.at(-1), () => {
  if (chatBox.value) chatBox.value.scrollTop = chatBox.value.scrollHeight
}, { flush: 'post', immediate: true })
watch(() => [props.round.number, props.round.hand.length, props.winner], () => { selection.value = [] })

function pick(i: number) {
  if (selection.value.includes(i)) selection.value = selection.value.filter(n => n !== i)
  else if (selection.value.length < 3) selection.value.push(i)
}

function say() {
  const content = draft.value.trim()
  if (!content || props.locked) return
  emit('chat', content)
  draft.value = ''
}
</script>

<template>
  <main class="game-layout">
    <div class="game-column">
      <section class="opponents" aria-label="其他玩家">
        <article v-for="p in opponents" :key="p.id" class="opponent panel" :class="{ out: !p.alive }">
          <div class="identity">
            <span class="avatar" :data-seat="seats.indexOf(p)" :class="{ acting: !winner && p.alive && round.turn === p.id }">{{ Array.from(p.id).at(-1) }}</span>
            <div class="name-block">
              <strong>{{ p.id }}</strong>
              <small>{{ !p.alive ? '已淘汰' : winner ? '对局结束' : round.turn === p.id ? '正在行动' : round.lastPlayer === p.id ? '刚出牌' : '等待中' }}</small>
            </div>
          </div>
          <div class="opponent-hand">
            <div class="mini-backs" aria-hidden="true"><i v-for="n in p.count" :key="n"></i></div>
            <span>{{ p.count }} 张</span>
          </div>
          <ChamberMeter :pulls="p.pulls" />
        </article>
      </section>

      <section class="felt" aria-label="牌桌">
        <div class="felt-group">
          <span>本轮指定牌</span>
          <div class="card-face target-face">
            <img v-if="round.target !== null" :src="faces[round.target].image" :alt="faces[round.target].name">
            <span v-else aria-label="未知">？</span>
          </div>
        </div>
        <div class="felt-group pile">
          <span>{{ round.lastPlayer ? round.lastPlayer + ' 打出了 ' + round.lastCount + ' 张牌' : '等待首位玩家出牌' }}</span>
          <div class="pile-cards" aria-hidden="true">
            <i v-if="!round.lastCount" class="empty-pile"></i>
            <i v-for="n in round.lastCount" :key="n" class="card-back" :style="{ animationDelay: (n - 1) * 60 + 'ms' }"></i>
          </div>
          <small>桌面共 {{ round.total }} 张</small>
        </div>
      </section>

      <section class="hand-panel panel" aria-label="你的手牌">
        <div class="hand-heading">
          <div class="identity">
            <span class="avatar" :data-seat="seats.indexOf(me)" :class="{ acting: myTurn }">{{ Array.from(me.id).at(-1) }}</span>
            <strong>{{ me.id }}（你）</strong>
            <span class="turn-badge" :class="{ active: myTurn || winner }">{{ winner ? winner + ' 获胜' : !me.alive ? '已淘汰 · 观战中' : myTurn ? '轮到你了' : '等待 ' + round.turn }}</span>
          </div>
          <ChamberMeter :pulls="me.pulls" />
        </div>
        <div v-if="me.alive && !winner" class="hand-controls">
          <div :key="round.number" class="hand-cards">
            <button v-for="(card, i) in round.hand" :key="i" class="card-face hand-card"
              :class="{ magic: card.type === 0, selected: selection.includes(i) }"
              :aria-label="faces[card.type].name" :aria-pressed="selection.includes(i)"
              :disabled="locked || mustChallenge || (selection.length >= 3 && !selection.includes(i))" @click="pick(i)">
              <img :src="faces[card.type].image" alt="" draggable="false">
            </button>
            <p v-if="!round.hand.length" class="muted">手牌已出完</p>
          </div>
          <div class="hand-actions">
            <button class="primary" :disabled="!canAct || !selection.length || mustChallenge" @click="emit('play', [...selection])">
              {{ mustChallenge ? '本回合必须质疑' : selection.length ? '出牌（' + selection.length + ' / 3）' : '先选 1 到 3 张牌' }}
            </button>
            <button class="danger" :disabled="!canAct || !round.lastPlayer || round.lastPlayer === me.id" @click="emit('challenge')">质疑 {{ round.lastPlayer }}</button>
          </div>
        </div>
      </section>
    </div>
    <aside class="history-panel panel">
      <h2>聊天室</h2>
      <ul ref="chatBox" class="history chat-log" aria-label="聊天室">
        <li v-for="(msg, i) in chat" :key="i" :class="{ own: msg.player_id === me.id }">
          <strong>{{ msg.player_id === me.id ? '我' : msg.player_id }}</strong>
          <span>{{ msg.content }}</span>
        </li>
        <li v-if="!chat.length" class="muted">还没有人说话，打个招呼吧。</li>
      </ul>
      <form class="chat-form" @submit.prevent="say">
        <input v-model="draft" maxlength="200" placeholder="说点什么…" :disabled="locked" aria-label="聊天内容">
        <button class="primary" :disabled="locked || !draft.trim()">发送</button>
      </form>
      <div class="current-turn">
        <span role="status">{{ winner ? winner + ' 赢得了本局' : '轮到 ' + round.turn }}</span>
        <span v-if="!winner && !locked && aiThinking" class="countdown">AI 思考中…</span>
        <span v-else-if="!winner && !locked" class="countdown" :class="{ urgent }">{{ seconds }} 秒</span>
      </div>
      <div v-if="!winner && !locked && !aiThinking" class="turn-progress" :class="{ urgent }" aria-hidden="true">
        <i :style="{ width: Math.min(100, Math.max(0, seconds / turnTotal * 100)) + '%' }"></i>
      </div>
    </aside>
  </main>
</template>
