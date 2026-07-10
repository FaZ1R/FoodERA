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

function buildPayload() {
  // 安全转换：空字符串/NaN → null
  const h = form.height_cm !== '' && form.height_cm !== null ? Math.round(Number(form.height_cm)) : null
  const w = form.weight_kg !== '' && form.weight_kg !== null ? Number(form.weight_kg) : null
  return {
    username: form.username.trim(),
    nickname: form.nickname.trim(),
    password: form.password,
    gender: form.gender,
    height_cm: h && h >= 100 ? h : null,
    weight_kg: w && w > 0 ? w : null,
    allergy: form.allergy.trim(),
    taste_prefer: form.taste_prefer.trim(),
    health_goal: form.health_goal
  }
}

async function submit() {
  if (!form.username.trim())   { ElMessage.warning('请输入账号'); return }
  if (form.username.trim().length < 3) { ElMessage.warning('账号至少 3 个字符'); return }
  if (!form.nickname.trim())   { ElMessage.warning('请输入昵称'); return }
  if (!form.password)          { ElMessage.warning('请输入密码'); return }
  if (form.password.length < 6) { ElMessage.warning('密码至少 6 位'); return }
  if (form.password !== form.password2) { ElMessage.warning('两次密码不一致'); return }

  loading.value = true
  try {
    await http.post('/users/register/', buildPayload())
    ElMessage.success('注册成功')
    router.push('/login')
  } catch {
    // http 拦截器已根据服务端返回的 msg 弹具体错误（如"密码至少6位"）
  }
  finally { loading.value = false }
}

function toLogin() {
  router.push('/login')
}
</script>

<template>
  <div class="reg-page">
    <el-card class="reg-card" shadow="hover">
      <div style="text-align:center;margin-bottom:4px">
        <img src="/src/assets/logo.png" alt="logo" style="height:56px;width:auto;border-radius:8px" />
      </div>
      <h2>创建账号</h2>
      <p style="text-align:center;font-size:12px;color:#909399;margin-bottom:20px;letter-spacing:.5px">告别选择困难，吃出健康未来</p>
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
.reg-page { display:flex;align-items:center;justify-content:center;min-height:100vh;background:#f5f7fa;padding:40px 0 }
.reg-card { width:420px;padding:28px 32px }
h2 { text-align:center;margin:0 0 24px;color:#303133;font-size:20px }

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
