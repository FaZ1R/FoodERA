<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import http from '../api/http'

const router = useRouter()
const loading = ref(false)

const form = reactive({
  username: '',
  nickname: '',
  password: '',
  password2: '',
  gender: 0,
  height_cm: '' as string | number,
  weight_kg: '' as string | number,
  allergy: '',
  taste_prefer: '',
  health_goal: '普通'
})

async function submit() {
  if (!form.username.trim()) { ElMessage.warning('请输入账号'); return }
  if (!form.nickname.trim()) { ElMessage.warning('请输入昵称'); return }
  if (!form.password) { ElMessage.warning('请输入密码'); return }
  if (form.password !== form.password2) { ElMessage.warning('两次密码不一致'); return }

  loading.value = true
  try {
    await http.post('/users/register/', {
      username: form.username.trim(),
      nickname: form.nickname.trim(),
      password: form.password,
      gender: form.gender,
      height_cm: form.height_cm ? Number(form.height_cm) : null,
      weight_kg: form.weight_kg ? Number(form.weight_kg) : null,
      allergy: form.allergy.trim(),
      taste_prefer: form.taste_prefer.trim(),
      health_goal: form.health_goal
    })
    ElMessage.success('注册成功')
    router.push('/login')
  } catch { /* http interceptor already shows error */ }
  finally { loading.value = false }
}

function toLogin() {
  router.push('/login')
}
</script>

<template>
  <div class="reg-page">
    <el-card class="reg-card" shadow="hover">
      <h2>创建账号</h2>
      <el-form :model="form" label-width="80px" size="default">
        <el-form-item label="账号"><el-input v-model="form.username" placeholder="学号/用户名" /></el-form-item>
        <el-form-item label="昵称"><el-input v-model="form.nickname" placeholder="你的昵称" /></el-form-item>
        <el-form-item label="密码"><el-input v-model="form.password" type="password" show-password /></el-form-item>
        <el-form-item label="确认密码"><el-input v-model="form.password2" type="password" show-password /></el-form-item>
        <el-form-item label="性别">
          <el-radio-group v-model="form.gender">
            <el-radio :value="0">未知</el-radio>
            <el-radio :value="1">男</el-radio>
            <el-radio :value="2">女</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="身高(cm)"><el-input v-model="form.height_cm" type="number" placeholder="例: 175" /></el-form-item>
        <el-form-item label="体重(kg)"><el-input v-model="form.weight_kg" type="number" placeholder="例: 65.5" /></el-form-item>
        <el-form-item label="过敏原"><el-input v-model="form.allergy" placeholder="例: 花生,海鲜" /></el-form-item>
        <el-form-item label="口味偏好"><el-input v-model="form.taste_prefer" placeholder="例: 辣,清淡" /></el-form-item>
        <el-form-item label="健康目标">
          <el-select v-model="form.health_goal" style="width:100%">
            <el-option label="普通" value="普通" />
            <el-option label="减脂" value="减脂" />
            <el-option label="增肌" value="增肌" />
          </el-select>
        </el-form-item>
        <el-button type="primary" :loading="loading" @click="submit" style="width:100%">注册</el-button>
        <el-button text style="width:100%;margin-top:8px" @click="toLogin">已有账号？去登录</el-button>
      </el-form>
    </el-card>
  </div>
</template>

<style scoped>
.reg-page { display:flex;align-items:center;justify-content:center;min-height:100vh;background:#f5f7fa;padding:40px 0 }
.reg-card { width:420px;padding:28px 32px }
h2 { text-align:center;margin:0 0 24px;color:#303133;font-size:20px }
</style>
