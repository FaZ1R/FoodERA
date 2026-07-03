<script setup lang="ts">
import { onMounted, reactive } from 'vue'
import { ElMessage } from 'element-plus'
import http from '../../api/http'

const form = reactive<any>({})

onMounted(async () => Object.assign(form, await http.get('/users/profile/')))
async function save() {
  await http.put('/users/profile/', form)
  ElMessage.success('已保存')
}
</script>

<template>
  <el-card>
    <h3>我的资料（会影响推荐结果）</h3>
    <el-form :model="form" label-width="100px" style="max-width:500px">
      <el-form-item label="昵称"><el-input v-model="form.nickname" /></el-form-item>
      <el-form-item label="性别">
        <el-select v-model="form.gender">
          <el-option label="男" :value="1" /><el-option label="女" :value="2" />
        </el-select>
      </el-form-item>
      <el-form-item label="身高cm"><el-input-number v-model="form.height_cm" /></el-form-item>
      <el-form-item label="体重kg"><el-input-number v-model="form.weight_kg" :precision="1" /></el-form-item>
      <el-form-item label="过敏原">
        <el-input v-model="form.allergy" placeholder="逗号分隔，例：花生,海鲜" />
      </el-form-item>
      <el-form-item label="口味偏好">
        <el-input v-model="form.taste_prefer" placeholder="辣,甜,清淡…" />
      </el-form-item>
      <el-form-item label="健康目标">
        <el-select v-model="form.health_goal">
          <el-option label="减脂" value="减脂" />
          <el-option label="增肌" value="增肌" />
          <el-option label="普通" value="普通" />
        </el-select>
      </el-form-item>
      <el-button type="primary" @click="save">保存</el-button>
    </el-form>
  </el-card>
</template>