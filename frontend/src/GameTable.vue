<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, useTemplateRef, watch } from 'vue'
import ChamberMeter from './ChamberMeter.vue'
import { faces, type Round, type Seat } from './game'

const props = defineProps<{
  round: Round
  seats: Seat[]
  me: Seat
  log: string[]
  winner: string
  locked: boolean
}>()
const emit = defineEmits<{ play: [indices: number[]]; challenge: [] }>()
const selection = ref<number[]>([])
const opponents = computed(() => props.seats.filter(p => p.id !== props.me.id))
const myTurn = computed(() => props.me.alive && !props.winner && props.round.turn === props.me.id)
const canAct = computed(() => myTurn.value && !props.locked)
const mustChallenge = computed(() => myTurn.value && !!props.round.lastPlayer &&
  opponents.value.every(p => !p.alive || p.count === 0))
const now = ref(Date.now())
const seconds = computed(() => Math.max(0, Math.round(props.round.deadline - now.value / 1000)))
watch(() => props.round.deadline, () => { now.value = Date.now() }, { flush: 'sync' })
let timer: number
onMounted(() => { timer = window.setInterval(() => { now.value = Date.now() }, 250) })
onUnmounted(() => window.clearInterval(timer))

const history = useTemplateRef('history')
watch(() => props.log.at(-1), () => {
  if (history.value) history.value.scrollTop = history.value.scrollHeight
}, { flush: 'post', immediate: true })
watch(() => [props.round.number, props.round.hand.length, props.winner], () => { selection.value = [] })

function pick(i: number) {
  if (selection.value.includes(i)) selection.value = selection.value.filter(n => n !== i)
  else if (selection.value.length < 3) selection.value.push(i)
}
</script>

<template>
  <main class="game-layout">
    <div class="game-column">
      <section class="opponents" aria-label="其他玩家">
        <article v-for="p in opponents" :key="p.id" class="opponent panel" :class="{ out: !p.alive }">
          <div class="identity">
            <span class="avatar" :data-seat="seats.indexOf(p)">{{ Array.from(p.id).at(-1) }}</span>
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
          <div class="card-face target-face" :aria-label="round.target !== null ? faces[round.target].name : '未知'">{{ round.target !== null ? faces[round.target].face : '？' }}</div>
        </div>
        <div class="felt-group pile">
          <span>{{ round.lastPlayer ? round.lastPlayer + ' 打出了 ' + round.lastCount + ' 张牌' : '等待首位玩家出牌' }}</span>
          <div class="pile-cards" aria-hidden="true">
            <i v-if="!round.lastCount" class="empty-pile"></i>
            <i v-for="n in round.lastCount" :key="n" class="card-back"></i>
          </div>
          <small>桌面共 {{ round.total }} 张</small>
        </div>
      </section>

      <section class="hand-panel panel" aria-label="你的手牌">
        <div class="hand-heading">
          <div class="identity">
            <span class="avatar" :data-seat="seats.indexOf(me)">{{ Array.from(me.id).at(-1) }}</span>
            <strong>{{ me.id }}（你）</strong>
            <span class="turn-badge" :class="{ active: myTurn || winner }">{{ winner ? winner + ' 获胜' : !me.alive ? '已淘汰 · 观战中' : myTurn ? '轮到你了' : '等待 ' + round.turn }}</span>
          </div>
          <ChamberMeter :pulls="me.pulls" />
        </div>
        <div v-if="me.alive && !winner" class="hand-controls">
          <div class="hand-cards">
            <button v-for="(card, i) in round.hand" :key="i" class="card-face hand-card"
              :class="{ magic: card.type === 0, selected: selection.includes(i) }"
              :aria-label="faces[card.type].name" :aria-pressed="selection.includes(i)"
              :disabled="locked || mustChallenge || (selection.length >= 3 && !selection.includes(i))" @click="pick(i)">
              <b>{{ faces[card.type].face }}</b><small>{{ faces[card.type].name }}</small>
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
      <h2>牌桌记录</h2>
      <ol ref="history" class="history" aria-label="牌桌记录">
        <li v-for="(line, i) in log" :key="i">{{ line }}</li>
      </ol>
      <div class="current-turn">
        <span role="status">{{ winner ? winner + ' 赢得了本局' : '轮到 ' + round.turn }}</span>
        <span v-if="!winner && !locked">{{ seconds }} 秒</span>
      </div>
    </aside>
  </main>
</template>
