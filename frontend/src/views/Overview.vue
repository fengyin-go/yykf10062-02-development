<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { loadOverview } from '@/api/backend-service'
import { MODULES } from '@/data/modules'
import type { OverviewResult } from '@/data/types'
const overview = ref<OverviewResult>()
const error = ref('')
onMounted(async () => {
  try { overview.value = await loadOverview() }
  catch { error.value = '运营概览读取失败，请检查服务后重试' }
})
</script>
<template>
  <section><h2>运营概览</h2><p v-if="error">{{error}}</p>
    <template v-if="overview">
      <div class="totals"><b v-for="card in overview.cards" :key="card.label">{{card.label}} {{card.value}}</b></div>
      <table><thead><tr><th>业务模块</th><th>记录数</th><th>待处理</th><th>异常</th></tr></thead>
        <tbody><tr v-for="row in overview.modules" :key="row.name"><td><RouterLink :to="'/' + row.name">{{MODULES.find(m=>m.key===row.name)?.name ?? row.name}}</RouterLink></td><td>{{row.created}}</td><td>{{row.pending}}</td><td>{{row.abnormal}}</td></tr></tbody>
      </table>
    </template>
  </section>
</template>
<style scoped>.totals{display:flex;gap:2rem;margin:1rem 0}table{width:100%;text-align:left;background:white}td,th{padding:9px 16px;border-bottom:1px solid #e5ebef}a{color:#195c8a}</style>
