<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import http from '../../api/http'

interface Dish {
  id: number
  merchant_id: number
  name: string
  category: string | null
  taste: string | null
  ingredients: string | null
  calorie: number | null
  protein_g: number | null
  fat_g: number | null
  carb_g: number | null
  price: number
  spicy_level: number
  is_vegetarian: number
  description: string | null
  image_url: string | null
  is_active: number
  created_at: string
}

const dishes = ref<Dish[]>([])
const loading = ref(false)
const keyword = ref('')
const saving = ref(false)
const showDialog = ref(false)
const isEdit = ref(false)

const emptyDish = (): Dish => ({
  id: 0, merchant_id: 0, name: '', category: null, taste: null, ingredients: null,
  calorie: null, protein_g: null, fat_g: null, carb_g: null, price: 0,
  spicy_level: 0, is_vegetarian: 0, description: null, image_url: null,
  is_active: 1, created_at: ''
})

const form = ref<Dish>(emptyDish())

const filtered = computed(() => {
  if (!keyword.value) return dishes.value
  const kw = keyword.value.toLowerCase()
  return dishes.value.filter(d =>
    d.name.toLowerCase().includes(kw) ||
    (d.category || '').toLowerCase().includes(kw) ||
    (d.taste || '').toLowerCase().includes(kw)
  )
})

onMounted(fetchDishes)

async function fetchDishes() {
  loading.value = true
  try {
    const res: any = await http.get('/diet/dishes/')
    dishes.value = Array.isArray(res) ? res : res.results || []
  } finally { loading.value = false }
}

function openAdd() {
  isEdit.value = false
  form.value = emptyDish()
  showDialog.value = true
}

function openEdit(dish: Dish) {
  isEdit.value = true
  form.value = { ...dish }
  showDialog.value = true
}

async function save() {
  saving.value = true
  try {
    const payload: any = { ...form.value }
    // clean empty strings to null for numeric fields
    if (payload.calorie === '' || payload.calorie === undefined) payload.calorie = null
    if (payload.price === '' || payload.price === undefined) payload.price = 0

    if (isEdit.value) {
      await http.put(`/diet/dishes/${form.value.id}/`, payload)
      const idx = dishes.value.findIndex(d => d.id === form.value.id)
      if (idx >= 0) dishes.value[idx] = { ...form.value }
      ElMessage.success('已更新')
    } else {
      const created: any = await http.post('/diet/dishes/', payload)
      // reload for accurate data
      await fetchDishes()
      ElMessage.success('已添加')
    }
    showDialog.value = false
  } catch { /* interceptor handles error */ }
  finally { saving.value = false }
}

async function removeDish(dish: Dish) {
  try {
    await ElMessageBox.confirm(`确定删除「${dish.name}」？`, '警告', { type: 'warning' })
    await http.delete(`/diet/dishes/${dish.id}/`)
    dishes.value = dishes.value.filter(d => d.id !== dish.id)
    ElMessage.success('已删除')
  } catch { /* cancelled */ }
}

function categoryColor(cat: string | null) {
  const map: Record<string, string> = { '主食': '', '荤菜': 'danger', '素菜': 'success', '汤品': 'warning', '小吃': 'info' }
  return map[cat || ''] || ''
}
</script>

<template>
  <div class="dishes-page">
    <div class="bar">
      <h2>菜品管理</h2>
      <div class="bar-right">
        <el-input v-model="keyword" placeholder="搜索菜名/分类/口味" clearable style="width:220px" />
        <el-button type="primary" @click="openAdd">+ 添加菜品</el-button>
      </div>
    </div>

    <el-table :data="filtered" v-loading="loading" stripe size="default" empty-text="暂无菜品">
      <el-table-column prop="id" label="ID" width="60" />
      <el-table-column prop="name" label="菜名" min-width="120" />
      <el-table-column label="分类" width="80">
        <template #default="{ row }">
          <el-tag v-if="row.category" :type="categoryColor(row.category)" size="small">{{ row.category }}</el-tag>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="口味" width="90">
        <template #default="{ row }">{{ row.taste || '-' }}</template>
      </el-table-column>
      <el-table-column label="热量" width="70">
        <template #default="{ row }">{{ row.calorie ? row.calorie + 'kcal' : '-' }}</template>
      </el-table-column>
      <el-table-column label="价格" width="80">
        <template #default="{ row }">¥{{ row.price }}</template>
      </el-table-column>
      <el-table-column label="状态" width="70">
        <template #default="{ row }">
          <el-tag :type="row.is_active ? 'success' : 'info'" size="small">{{ row.is_active ? '上架' : '下架' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="120" fixed="right">
        <template #default="{ row }">
          <el-button text type="primary" size="small" @click="openEdit(row)">编辑</el-button>
          <el-button text type="danger" size="small" @click="removeDish(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- add/edit dialog -->
    <el-dialog v-model="showDialog" :title="isEdit ? '编辑菜品' : '添加菜品'" width="520px" destroy-on-close>
      <el-form :model="form" label-width="80px" size="default">
        <el-form-item label="菜名"><el-input v-model="form.name" /></el-form-item>
        <el-form-item label="分类"><el-input v-model="form.category" placeholder="主食/荤菜/素菜/汤品/小吃" /></el-form-item>
        <el-form-item label="口味"><el-input v-model="form.taste" placeholder="辣/清淡/甜/酸" /></el-form-item>
        <el-form-item label="食材"><el-input v-model="form.ingredients" placeholder="主要食材，逗号分隔" /></el-form-item>
        <el-row :gutter="12">
          <el-col :span="8">
            <el-form-item label="热量" label-width="60px"><el-input v-model="form.calorie" type="number" placeholder="kcal" /></el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="价格" label-width="60px"><el-input v-model="form.price" type="number" placeholder="元" /></el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="辣度" label-width="60px">
              <el-input-number v-model="form.spicy_level" :min="0" :max="5" size="default" style="width:100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="12">
          <el-col :span="8">
            <el-form-item label="蛋白质" label-width="60px"><el-input v-model="form.protein_g" type="number" step="0.1" placeholder="g" /></el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="脂肪" label-width="60px"><el-input v-model="form.fat_g" type="number" step="0.1" placeholder="g" /></el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="碳水" label-width="60px"><el-input v-model="form.carb_g" type="number" step="0.1" placeholder="g" /></el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="素食">
          <el-switch v-model="form.is_vegetarian" :active-value="1" :inactive-value="0" />
        </el-form-item>
        <el-form-item label="图片URL"><el-input v-model="form.image_url" placeholder="http://..." /></el-form-item>
        <el-form-item label="描述"><el-input v-model="form.description" type="textarea" :rows="2" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showDialog = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="save">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.dishes-page { padding: 24px }
.bar { display:flex;align-items:center;margin-bottom:16px }
.bar h2 { margin:0;font-size:18px;color:#303133 }
.bar-right { margin-left:auto;display:flex;gap:12px }
</style>
