<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import http from '../../api/http'

interface Merchant {
  id: number
  name: string
  location: string | null
  open_time: string | null
  phone: string | null
  description: string | null
  is_active: number
  created_at: string
}

const merchants = ref<Merchant[]>([])
const loading = ref(false)
const saving = ref(false)
const showDialog = ref(false)
const isEdit = ref(false)

const emptyForm = (): Merchant => ({
  id: 0, name: '', location: null, open_time: null,
  phone: null, description: null, is_active: 1, created_at: ''
})

const form = ref<Merchant>(emptyForm())

onMounted(fetchMerchants)

async function fetchMerchants() {
  loading.value = true
  try {
    const res: any = await http.get('/diet/merchants/')
    merchants.value = Array.isArray(res) ? res : res.results || []
  } finally { loading.value = false }
}

function openAdd() {
  isEdit.value = false
  form.value = emptyForm()
  showDialog.value = true
}

function openEdit(m: Merchant) {
  isEdit.value = true
  form.value = { ...m }
  showDialog.value = true
}

async function save() {
  saving.value = true
  try {
    const payload: any = { ...form.value }
    if (isEdit.value) {
      await http.put(`/diet/merchants/${form.value.id}/`, payload)
      const idx = merchants.value.findIndex(m => m.id === form.value.id)
      if (idx >= 0) merchants.value[idx] = { ...form.value }
      ElMessage.success('已更新')
    } else {
      await http.post('/diet/merchants/', payload)
      await fetchMerchants()
      ElMessage.success('商家入驻成功！')
    }
    showDialog.value = false
  } catch { /* interceptor handles error */ }
  finally { saving.value = false }
}

async function removeMerchant(m: Merchant) {
  try {
    await ElMessageBox.confirm(`确定删除商家「${m.name}」？`, '警告', { type: 'warning' })
    await http.delete(`/diet/merchants/${m.id}/`)
    merchants.value = merchants.value.filter(x => x.id !== m.id)
    ElMessage.success('已删除')
  } catch { /* cancelled */ }
}
</script>

<template>
  <div class="merchants-page">
    <div class="bar">
      <h2>商家管理</h2>
      <div class="bar-right">
        <el-button type="primary" :icon="Plus" @click="openAdd">商家入驻</el-button>
      </div>
    </div>

    <el-table :data="merchants" v-loading="loading" stripe size="default" empty-text="暂无商家">
      <el-table-column prop="id" label="ID" width="60" />
      <el-table-column prop="name" label="商家名称" min-width="140" />
      <el-table-column label="位置" min-width="140">
        <template #default="{ row }">{{ row.location || '-' }}</template>
      </el-table-column>
      <el-table-column label="营业时间" width="120">
        <template #default="{ row }">{{ row.open_time || '-' }}</template>
      </el-table-column>
      <el-table-column label="电话" width="130">
        <template #default="{ row }">{{ row.phone || '-' }}</template>
      </el-table-column>
      <el-table-column label="简介" min-width="160" show-overflow-tooltip>
        <template #default="{ row }">{{ row.description || '-' }}</template>
      </el-table-column>
      <el-table-column label="状态" width="70">
        <template #default="{ row }">
          <el-tag :type="row.is_active ? 'success' : 'info'" size="small">{{ row.is_active ? '营业' : '停业' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="140" fixed="right">
        <template #default="{ row }">
          <el-button text type="primary" size="small" @click="openEdit(row)">编辑</el-button>
          <el-button text type="danger" size="small" @click="removeMerchant(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 入驻/编辑弹窗 -->
    <el-dialog v-model="showDialog" :title="isEdit ? '编辑商家' : '商家入驻'" width="480px" destroy-on-close>
      <el-form :model="form" label-width="80px" size="default">
        <el-form-item label="商家名称" required>
          <el-input v-model="form.name" placeholder="如：学一食堂 川味档口" />
        </el-form-item>
        <el-form-item label="位置">
          <el-input v-model="form.location" placeholder="如：学一食堂二楼东侧" />
        </el-form-item>
        <el-form-item label="营业时间">
          <el-input v-model="form.open_time" placeholder="如：06:00-21:00" />
        </el-form-item>
        <el-form-item label="联系电话">
          <el-input v-model="form.phone" placeholder="商家联系电话" />
        </el-form-item>
        <el-form-item label="商家简介">
          <el-input v-model="form.description" type="textarea" :rows="3" placeholder="介绍商家的特色和菜品风格" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showDialog = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="save">
          {{ isEdit ? '保存' : '确认入驻' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.merchants-page { padding: 24px }
.bar { display: flex; align-items: center; margin-bottom: 16px }
.bar h2 { margin: 0; font-size: 18px; color: #303133 }
.bar-right { margin-left: auto; display: flex; gap: 12px }
</style>
