<script setup lang="ts">
// 登录页 —— 学生 / 管理员共用
import { reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import http from '../api/http'

const router = useRouter()
const form = reactive({ username: '', password: '', remember: false })

onMounted(() => {
  // 始终恢复上次登录的账号
  const lastUser = localStorage.getItem('last_username')
  if (lastUser) form.username = lastUser

  // 如果之前勾选了记住密码，恢复密码
  const saved = localStorage.getItem('saved_password')
  if (saved) {
    form.password = saved
    form.remember = true
  }
})

async function submit() {
  const res: any = await http.post('/users/login/', {
    username: form.username,
    password: form.password,
  })

  // 始终记住账号
  localStorage.setItem('last_username', form.username)

  // 勾选记住密码 → 保存密码；否则清除
  if (form.remember) {
    localStorage.setItem('saved_password', form.password)
  } else {
    localStorage.removeItem('saved_password')
  }

  localStorage.setItem('token', res.token)
  localStorage.setItem('role',  String(res.user.role))
  router.push(res.user.role === 1 ? '/admin' : '/user/home')
}
</script>

<template>
  <div class="login-page">
    <el-card class="login-card">
      <h2>学生午餐推荐</h2>
      <el-form :model="form" label-width="60px">
        <el-form-item label="账号"><el-input v-model="form.username" /></el-form-item>
        <el-form-item label="密码"><el-input v-model="form.password" type="password" show-password /></el-form-item>
        <el-form-item>
          <el-checkbox v-model="form.remember">记住密码</el-checkbox>
        </el-form-item>
        <el-button type="primary" @click="submit" style="width:100%">登录</el-button>
        <router-link to="/register" style="display:block;margin-top:8px;text-align:center">注册</router-link>
      </el-form>
    </el-card>
  </div>
</template>

<style scoped>
.login-page { display:flex;align-items:center;justify-content:center;height:100vh;background:#f5f7fa }
.login-card { width:360px;padding:24px }
h2 { text-align:center;margin-bottom:20px;color:#409eff }
</style>