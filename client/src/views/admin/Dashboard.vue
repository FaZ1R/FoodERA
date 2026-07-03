<script setup lang="ts">
import { onMounted, ref, watch, nextTick } from 'vue'
import * as echarts from 'echarts'
import http from '../../api/http'

const data = ref<any>({})
const chartEl = ref<HTMLDivElement>()

onMounted(async () => {
  data.value = await http.get('/stats/dashboard/')
  await nextTick()
  renderChart()
})

function renderChart() {
  if (!chartEl.value) return
  const chart = echarts.init(chartEl.value)
  chart.setOption({
    title: { text: '最近 7 日推荐量' },
    xAxis: { type: 'category', data: data.value.trend.map((t:any)=>t.date) },
    yAxis: { type: 'value' },
    series: [{ type: 'line', smooth: true, data: data.value.trend.map((t:any)=>t.count) }],
  })
}
</script>

<template>
  <div>
    <el-row :gutter="16">
      <el-col :span="6"><el-card><h4>学生总数</h4><h1>{{ data.student_cnt }}</h1></el-card></el-col>
      <el-col :span="6"><el-card><h4>菜品总数</h4><h1>{{ data.dish_cnt }}</h1></el-card></el-col>
      <el-col :span="6"><el-card><h4>24h 推荐次数</h4><h1>{{ data.rec_24h }}</h1></el-card></el-col>
      <el-col :span="6">
        <el-card><h4>本周 TOP 菜</h4>
          <div v-for="t in data.top_dishes" :key="t.name">
            {{ t.name }} × {{ t.count }}
          </div>
        </el-card>
      </el-col>
    </el-row>
    <el-card style="margin-top:16px"><div ref="chartEl" style="height:320px"></div></el-card>
  </div>
</template>