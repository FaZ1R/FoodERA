<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import http from '../../api/http'

interface MealRecord {
  id: number
  user_id: number
  dish_id: number
  eaten_at: string
  rating: number | null
  feedback: string | null
}

interface Dish {
  id: number
  name: string
  calorie: number
  price: number
}

const records = ref<MealRecord[]>([])
const dishes = ref<Dish[]>([])
const loading = ref(false)
const adding = ref(false)

const newForm = ref({ dish_id: null as number | null, rating: null as number | null, feedback: '' })

const dishMap = computed(() => {
  const m: Record<number, Dish> = {}
  dishes.value.forEach(d => { m[d.id] = d })
  return m
})

onMounted(fetchData)

async function fetchData() {
  loading.value = true
  try {
    const [h, d] = await Promise.all([
      http.get<any[]>('/diet/history/'),
      http.get<any[]>('/diet/dishes/')
    ])
    records.value = Array.isArray(h) ? h : (h as any).results || []
    dishes.value = Array.isArray(d) ? d : (d as any).results || []
  } finally { loading.value = false }
}

async function addRecord() {
  if (!newForm.value.dish_id) { ElMessage.warning('请选择菜品'); return }
  adding.value = true
  try {
    await http.post('/diet/history/', {
      dish_id: newForm.value.dish_id,
      rating: newForm.value.rating,
      feedback: newForm.value.feedback || undefined
    })
    ElMessage.success('已记录')
    newForm.value = { dish_id: null, rating: null, feedback: '' }
    await fetchData()
  } catch { /* handled by interceptor */ }
  finally { adding.value = false }
}

async function rate(id: number, val: number) {
  await http.put(`/diet/history/${id}/`, { rating: val })
  const r = records.value.find(r => r.id === id)
  if (r) r.rating = val
}

async function editFeedback(record: MealRecord) {
  try {
    const { value } = await ElMessageBox.prompt('用餐反馈', '编辑', {
      inputValue: record.feedback || '',
      inputType: 'textarea',
      confirmButtonText: '保存',
      cancelButtonText: '取消'
    })
    await http.put(`/diet/history/${record.id}/`, { feedback: value })
    record.feedback = value as string
  } catch { /* cancelled */ }
}

async function remove(id: number) {
  try {
    await ElMessageBox.confirm('确定删除这条记录？', '提示', { type: 'warning' })
    await http.delete(`/diet/history/${id}/`)
    records.value = records.value.filter(r => r.id !== id)
    ElMessage.success('已删除')
  } catch { /* cancelled */ }
}

function fmt(d: string) {
  return new Date(d).toLocaleString('zh-CN', { month:'numeric', day:'numeric', hour:'2-digit', minute:'2-digit' })
}
</script>

<template>
  <div class="history-page">
    <!-- header bar -->
    <div class="bar">
      <h2>用餐记录</h2>
      <span style="margin-left:auto;margin-right:16px;color:#909399" v-if="!loading">
        共 {{ records.length }} 条
      </span>
    </div>

    <!-- add form -->
    <el-card shadow="never" style="margin-bottom:16px">
      <el-row :gutter="12" align="middle">
        <el-col :span="8">
          <el-select v-model="newForm.dish_id" placeholder="选择菜品" filterable style="width:100%">
            <el-option v-for="d in dishes" :key="d.id" :label="d.name" :value="d.id" />
          </el-select>
        </el-col>
        <el-col :span="4">
          <el-rate v-model="newForm.rating" :max="5" show-score />
        </el-col>
        <el-col :span="7">
          <el-input v-model="newForm.feedback" placeholder="简单评价（可选）" />
        </el-col>
        <el-col :span="5">
          <el-button type="primary" :loading="adding" @click="addRecord">记一笔</el-button>
        </el-col>
      </el-row>
    </el-card>

    <!-- table -->
    <el-table :data="records" v-loading="loading" stripe size="default" empty-text="还没有用餐记录，去首页让 AI 推荐吧">
      <el-table-column label="菜品" min-width="140">
        <template #default="{ row }">
          {{ dishMap[row.dish_id]?.name ?? `#${row.dish_id}` }}
        </template>
      </el-table-column>
      <el-table-column label="热量" width="80">
        <template #default="{ row }">
          <span v-if="dishMap[row.dish_id]">{{ dishMap[row.dish_id].calorie }}kcal</span>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="时间" width="120">
        <template #default="{ row }">{{ fmt(row.eaten_at) }}</template>
      </el-table-column>
      <el-table-column label="评分" width="160">
        <template #default="{ row }">
          <el-rate v-model="row.rating" :max="5" size="small" @change="(v:number)=>rate(row.id,v)" />
        </template>
      </el-table-column>
      <el-table-column label="反馈" min-width="180">
        <template #default="{ row }">
          <span v-if="row.feedback" class="fb-text" @click="editFeedback(row)">{{ row.feedback }}</span>
          <el-button v-else text type="primary" size="small" @click="editFeedback(row)">写反馈</el-button>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="70" fixed="right">
        <template #default="{ row }">
          <el-button text type="danger" size="small" @click="remove(row.id)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<style scoped>
.history-page { padding: 24px }
.bar { display:flex;align-items:center;margin-bottom:16px }
.bar h2 { margin:0;font-size:18px;color:#303133 }
.fb-text { cursor:pointer;color:#409eff;max-width:200px;display:inline-block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;vertical-align:middle }
.fb-text:hover { text-decoration:underline }
</style>
