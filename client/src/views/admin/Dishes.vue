<script setup lang="ts">
import { ref, onMounted, computed, nextTick } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Edit, Close } from '@element-plus/icons-vue'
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

// ---------- inline edit state ----------
const editingPriceId = ref<number | null>(null)
const editingTasteId = ref<number | null>(null)
const editPriceVal = ref('')
const editTasteVal = ref('')
let priceInputRef: HTMLInputElement | null = null
let tasteInputRef: HTMLInputElement | null = null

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

// ---------- inline editing ----------
function startEditPrice(row: Dish) {
  editingPriceId.value = row.id
  editPriceVal.value = String(row.price || '')
  nextTick(() => { priceInputRef?.focus(); priceInputRef?.select() })
}
function cancelEditPrice() { editingPriceId.value = null }

async function savePrice(row: Dish) {
  const val = parseFloat(editPriceVal.value)
  if (isNaN(val) || val < 0) { ElMessage.warning('请输入有效价格'); return }
  try {
    await http.patch(`/diet/dishes/${row.id}/`, { price: val })
    row.price = val; editingPriceId.value = null
    ElMessage.success('价格已更新')
  } catch { /* interceptor handles */ }
}

async function clearPrice(row: Dish) {
  try {
    await ElMessageBox.confirm(`清空「${row.name}」的价格？`, '提示', { type: 'info' })
    await http.patch(`/diet/dishes/${row.id}/`, { price: 0 })
    row.price = 0; editingPriceId.value = null
    ElMessage.success('价格已清空')
  } catch { /* cancelled */ }
}

function startEditTaste(row: Dish) {
  editingTasteId.value = row.id
  editTasteVal.value = row.taste || ''
  nextTick(() => { tasteInputRef?.focus(); tasteInputRef?.select() })
}
function cancelEditTaste() { editingTasteId.value = null }

async function saveTaste(row: Dish) {
  const val = editTasteVal.value.trim()
  try {
    await http.patch(`/diet/dishes/${row.id}/`, { taste: val || null })
    row.taste = val || null; editingTasteId.value = null
    ElMessage.success('风味已更新')
  } catch { /* interceptor handles */ }
}

async function clearTaste(row: Dish) {
  try {
    await ElMessageBox.confirm(`清空「${row.name}」的风味？`, '提示', { type: 'info' })
    await http.patch(`/diet/dishes/${row.id}/`, { taste: null })
    row.taste = null; editingTasteId.value = null
    ElMessage.success('风味已清空')
  } catch { /* cancelled */ }
}

// ---------- dialog ----------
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
      <el-table-column label="口味" width="150">
        <template #default="{ row }">
          <div class="inline-cell" v-if="editingTasteId === row.id">
            <el-input
              v-model="editTasteVal"
              size="small"
              style="width:90px"
              @keyup.enter="saveTaste(row)"
              @keyup.escape="cancelEditTaste"
              @blur="saveTaste(row)"
            />
            <el-button :icon="Close" size="small" circle @click="cancelEditTaste" />
          </div>
          <div v-else class="inline-cell display">
            <span class="cell-text" @click="startEditTaste(row)">{{ row.taste || '-' }}</span>
            <el-button
              v-if="row.taste"
              :icon="Close"
              size="small"
              circle
              class="clear-btn"
              @click.stop="clearTaste(row)"
              title="清空风味"
            />
            <el-button :icon="Edit" size="small" circle class="edit-btn" @click.stop="startEditTaste(row)" title="编辑风味" />
          </div>
        </template>
      </el-table-column>
      <el-table-column label="热量" width="70">
        <template #default="{ row }">{{ row.calorie ? row.calorie + 'kcal' : '-' }}</template>
      </el-table-column>
      <el-table-column label="价格" width="150">
        <template #default="{ row }">
          <div class="inline-cell" v-if="editingPriceId === row.id">
            <el-input
              v-model="editPriceVal"
              size="small"
              style="width:80px"
              @keyup.enter="savePrice(row)"
              @keyup.escape="cancelEditPrice"
              @blur="savePrice(row)"
            />
            <el-button :icon="Close" size="small" circle @click="cancelEditPrice" />
          </div>
          <div v-else class="inline-cell display">
            <span class="cell-text price-text" @click="startEditPrice(row)">¥{{ row.price }}</span>
            <el-button
              v-if="row.price > 0"
              :icon="Close"
              size="small"
              circle
              class="clear-btn"
              @click.stop="clearPrice(row)"
              title="清空价格"
            />
            <el-button :icon="Edit" size="small" circle class="edit-btn" @click.stop="startEditPrice(row)" title="编辑价格" />
          </div>
        </template>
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

/* inline edit cells */
.inline-cell { display: flex; align-items: center; gap: 4px }
.inline-cell.display .cell-text { cursor: pointer; border-radius: 4px; padding: 2px 6px; transition: background .15s }
.inline-cell.display .cell-text:hover { background: #ecf5ff; color: #409eff }
.inline-cell .price-text { font-weight: 600; color: #e6a23c }
.edit-btn, .clear-btn { opacity: 0; transition: opacity .15s }
.inline-cell.display:hover .edit-btn { opacity: 1 }
.inline-cell.display:hover .clear-btn { opacity: 1 }
.clear-btn { color: #f56c6c !important; border-color: #f56c6c !important }
</style>
