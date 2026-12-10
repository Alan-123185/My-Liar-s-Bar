<script setup lang="ts">
import { nextTick, onMounted, onUnmounted, ref, useTemplateRef, watch } from 'vue'
import { faces, type Card, type Reveal } from './game'

const props = defineProps<{ result: Reveal; winner: string; autoContinue: boolean }>()
const emit = defineEmits<{ continue: [] }>()
const holes = [[60, 28], [87.7, 44], [87.7, 76], [60, 92], [32.3, 76], [32.3, 44]]
const stage = ref<'reveal' | 'draw' | 'done'>('reveal')
// 弹巢转两整圈，再停到本次扣动的那一膛，让指针（顶部）对准它
const spin = 720 - (props.result.pulls - 1) * 60
const button = useTemplateRef('continueButton')
let auto: number
let fallback: number
// 翻牌亮完自动扣扳机，不让玩家点
onMounted(() => { auto = window.setTimeout(pull, 2000) })
onUnmounted(() => { window.clearTimeout(auto); window.clearTimeout(fallback) })
watch(stage, async s => { if (s === 'done') { await nextTick(); button.value?.focus({ preventScroll: true }) } })
watch(() => stage.value === 'done' && props.autoContinue && !props.winner, (shouldContinue, _, onCleanup) => {
  if (!shouldContinue) return
  const timer = window.setTimeout(() => emit('continue'), 1800)
  onCleanup(() => window.clearTimeout(timer))
})

function mismatch(card: Card) {
  return props.result.target !== null && card.type !== 0 && card.type !== props.result.target
}

function pull() {
  stage.value = 'draw'
  fallback = window.setTimeout(() => { if (stage.value === 'draw') stage.value = 'done' }, 1800)
}

function settle() {
  if (stage.value === 'draw') stage.value = 'done'
}
</script>

<template>
  <main class="result-page">
    <section v-if="stage === 'reveal'" class="result-panel panel" aria-labelledby="result-heading">
      <div class="result-heading">
        <span class="eyebrow">质疑结算</span>
        <h1 id="result-heading">{{ result.challenger }} 质疑 {{ result.accused }}</h1>
        <p><template v-if="result.target !== null">本轮指定牌是{{ faces[result.target].name }}，</template>{{ result.accused }}打出的 {{ result.cards.length }} 张牌翻开了。</p>
      </div>
      <div class="revealed-cards">
        <div v-for="(card, i) in result.cards" :key="i" class="revealed">
          <div class="card-face reveal-face" :class="{ magic: card.type === 0, mismatch: mismatch(card) }" :style="{ animationDelay: 80 + i * 90 + 'ms' }">{{ faces[card.type].face }}</div>
          <span :class="{ 'bad-card': mismatch(card) }">
            {{ faces[card.type].name }}<template v-if="card.type === 0">，百搭</template><template v-else-if="result.target !== null">{{ mismatch(card) ? '，不符' : '，符合' }}</template>
          </span>
        </div>
      </div>
      <strong class="verdict" :class="{ honest: !result.lied }">{{ result.accused }}{{ result.lied ? ' 撒谎了' : ' 说的是真话' }}</strong>
      <p class="muted" role="status">扣动扳机…</p>
    </section>

    <section v-else class="draw-page">
      <div class="draw-stage" :class="{ shake: stage === 'done' && result.eliminated }">
        <div v-if="stage === 'done' && result.eliminated" class="muzzle-flash" aria-hidden="true"></div>
        <svg class="cylinder cylinder-spin" :class="{ spinning: stage === 'draw' }" :style="{ '--spin': spin + 'deg' }" viewBox="0 0 120 120" aria-hidden="true" @animationend="settle">
          <circle cx="60" cy="60" r="52" fill="#1d1510" stroke="#d9a441" stroke-width="4"/>
          <circle cx="60" cy="60" r="6" fill="#d9a441"/>
          <circle v-for="([cx, cy], i) in holes" :key="i" :cx="cx" :cy="cy" r="11"
            :class="{ latest: stage === 'done' && i === result.pulls - 1, fatal: stage === 'done' && result.eliminated && i === result.pulls - 1 }"/>
        </svg>
        <div v-if="stage === 'done'" class="judgment-copy draw-result" role="status">
          <span>{{ result.loser }} 对自己扣动扳机</span>
          <strong>{{ result.eliminated ? '砰！中弹淘汰' : '咔哒，空枪' }}</strong>
          <p>已扣 {{ result.pulls }} 次 · <template v-if="winner">{{ winner }} 赢得了本局</template><template v-else>下一轮由{{ result.next }}先出牌</template></p>
        </div>
      </div>
      <button v-if="stage === 'done'" ref="continueButton" class="primary continue-button" @click="$emit('continue')">继续</button>
    </section>
  </main>
</template>
