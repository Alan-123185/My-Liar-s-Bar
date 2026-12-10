<script setup lang="ts">
import { onMounted, useTemplateRef } from 'vue'
import { faces, type Card, type Reveal } from './game'

const props = defineProps<{ result: Reveal; winner: string }>()
defineEmits<{ continue: [] }>()
const button = useTemplateRef('continueButton')
const holes = [[60, 28], [87.7, 44], [87.7, 76], [60, 92], [32.3, 76], [32.3, 44]]
onMounted(() => button.value?.focus({ preventScroll: true }))

function mismatch(card: Card) {
  return props.result.target !== null && card.type !== 0 && card.type !== props.result.target
}
</script>

<template>
  <main class="result-page">
    <section class="result-panel panel" aria-labelledby="result-heading">
      <div class="result-heading">
        <span class="eyebrow">质疑结算</span>
        <h1 id="result-heading">{{ result.challenger }} 质疑 {{ result.accused }}</h1>
        <p><template v-if="result.target !== null">本轮指定牌是{{ faces[result.target].name }}，</template>{{ result.accused }}打出的 {{ result.cards.length }} 张牌翻开了。</p>
      </div>
      <div class="revealed-cards">
        <div v-for="(card, i) in result.cards" :key="i" class="revealed">
          <div class="card-face reveal-face" :class="{ magic: card.type === 0, mismatch: mismatch(card) }">{{ faces[card.type].face }}</div>
          <span :class="{ 'bad-card': mismatch(card) }">
            {{ faces[card.type].name }}<template v-if="card.type === 0">，百搭</template><template v-else-if="result.target !== null">{{ mismatch(card) ? '，不符' : '，符合' }}</template>
          </span>
        </div>
      </div>
      <strong class="verdict" :class="{ honest: !result.lied }">{{ result.accused }}{{ result.lied ? ' 撒谎了' : ' 说的是真话' }}</strong>
      <div class="judgment">
        <svg class="cylinder" viewBox="0 0 120 120" aria-hidden="true">
          <circle cx="60" cy="60" r="52" fill="#1d1510" stroke="#d9a441" stroke-width="4"/>
          <circle cx="60" cy="60" r="6" fill="#d9a441"/>
          <circle v-for="([cx, cy], i) in holes" :key="i" :cx="cx" :cy="cy" r="11"
            :class="{ used: i < result.pulls, latest: i === result.pulls - 1, fatal: result.eliminated && i === result.pulls - 1 }"/>
        </svg>
        <div class="judgment-copy">
          <span>{{ result.loser }} 对自己扣动扳机</span>
          <strong>{{ result.eliminated ? '砰！中弹淘汰' : '咔哒，空枪' }}</strong>
          <p>已扣 {{ result.pulls }} 次 · <template v-if="winner">{{ winner }} 赢得了本局</template><template v-else>下一轮由{{ result.next }}先出牌</template></p>
        </div>
      </div>
      <button ref="continueButton" class="primary continue-button" @click="$emit('continue')">继续</button>
    </section>
  </main>
</template>
