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
  localStorage.setItem('uid',   String(res.user.id))
  localStorage.setItem('role',  String(res.user.role))
  router.push(res.user.role === 1 ? '/admin' : '/user/home')
}
</script>

<template>
  <div class="login-page">
    <el-card class="login-card">
      <div style="text-align:center;margin-bottom:8px">
        <img src="/src/assets/logo.png" alt="logo" style="height:60px;width:auto;border-radius:8px" />
      </div>
      <h2>学生午餐推荐</h2>
      <p style="text-align:center;font-size:12px;color:#909399;margin-bottom:20px;letter-spacing:.5px">告别选择困难，吃出健康未来</p>
      <el-form :model="form" label-width="60px">
        <el-form-item label="账号"><el-input v-model="form.username" /></el-form-item>
        <el-form-item label="密码"><el-input v-model="form.password" type="password" show-password /></el-form-item>
        <el-form-item>
          <el-checkbox v-model="form.remember">记住密码</el-checkbox>
        </el-form-item>
        <el-button type="primary" @click="submit" style="width:100%">登录</el-button>
        <router-link to="/register" style="display:block;margin-top:8px;text-align:center">注册</router-link>
      </el-form>

      <!-- 商家入驻入口 -->
      <div class="merchant-cta">
        <div class="cta-divider"><span>或</span></div>
        <router-link to="/merchant-register" class="cta-link">
          <div class="cta-card">
            <span class="cta-icon">🏪</span>
            <div class="cta-text">
              <strong>我是商家，我要入驻</strong>
              <small>加入校园午餐平台，让更多学生品尝你的美味</small>
            </div>
            <span class="cta-arrow">→</span>
          </div>
        </router-link>
      </div>
    </el-card>
  </div>
</template>

<style scoped>
.login-page { display:flex;align-items:center;justify-content:center;height:100vh;background:#f5f7fa }
.login-card { width:380px;padding:24px 28px }
h2 { text-align:center;margin-bottom:20px;color:#409eff }

/* 商家入驻 CTA */
.merchant-cta { margin-top:24px }
.cta-divider {
  text-align:center;position:relative;margin-bottom:16px
}
.cta-divider::before,.cta-divider::after {
  content:'';position:absolute;top:50%;width:35%;height:1px;background:#e4e7ed
}
.cta-divider::before { left:0 }
.cta-divider::after { right:0 }
.cta-divider span { font-size:12px;color:#c0c4cc;padding:0 12px }
.cta-link { text-decoration:none }
.cta-card {
  display:flex;align-items:center;gap:12px;
  background:linear-gradient(135deg,#fff7e6 0%,#fffbe6 100%);
  border:1px solid #ffe58f;border-radius:10px;padding:14px 16px;
  transition:all .2s;cursor:pointer
}
.cta-card:hover {
  border-color:#ffa940;box-shadow:0 4px 16px rgba(250,173,20,.2);
  transform:translateY(-1px)
}
.cta-icon { font-size:28px }
.cta-text { flex:1;display:flex;flex-direction:column }
.cta-text strong { font-size:14px;color:#303133 }
.cta-text small { font-size:12px;color:#909399;margin-top:2px }
.cta-arrow { font-size:18px;color:#faad14 }
</style>