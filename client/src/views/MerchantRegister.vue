<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import axios from 'axios'

const router = useRouter()
const loading = ref(false)
const submitted = ref(false)

const form = reactive({
  name: '',
  location: '',
  open_time: '',
  phone: '',
  description: ''
})

const rules = {
  name: [{ required: true, message: '请输入商家名称', trigger: 'blur' }],
  location: [{ required: true, message: '请输入位置', trigger: 'blur' }],
  phone: [
    { pattern: /^1[3-9]\d{9}$/, message: '请输入正确的手机号', trigger: 'blur' }
  ]
}

const formRef = ref()

async function submit() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  loading.value = true
  try {
    await axios.post('/api/diet/merchant/register/', {
      name: form.name.trim(),
      location: form.location.trim(),
      open_time: form.open_time.trim() || null,
      phone: form.phone.trim() || null,
      description: form.description.trim() || null,
    })
    submitted.value = true
    ElMessage.success('入驻申请已提交，我们会尽快审核！')
  } catch (err: any) {
    const msg = err?.response?.data
    if (msg && typeof msg === 'object') {
      ElMessage.error(Object.values(msg).flat().join('；'))
    } else {
      ElMessage.error('提交失败，请稍后重试')
    }
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="merchant-reg-page">
    <!-- 顶部横幅 -->
    <div class="hero-banner">
      <div class="banner-content">
        <h1>🏪 诚邀商家入驻</h1>
        <p>加入校园午餐平台，让更多学生品尝你的美味</p>
      </div>
    </div>

    <!-- 成功页 -->
    <div v-if="submitted" class="success-card">
      <div class="success-icon">✅</div>
      <h2>入驻申请已提交！</h2>
      <p>感谢你的信任，我们会在 1-3 个工作日内完成审核</p>
      <p class="hint">审核通过后，你可以在管理后台添加和管理菜品</p>
      <el-button type="primary" size="large" @click="router.push('/login')">
        返回登录
      </el-button>
      <el-button size="large" @click="submitted = false" style="margin-left:12px">
        继续入驻
      </el-button>
    </div>

    <!-- 表单卡片 -->
    <div v-else class="form-section">
      <!-- 优势卡片 -->
      <el-row :gutter="20" style="margin-bottom:32px">
        <el-col :span="8">
          <div class="advantage-card">
            <span class="adv-icon">📈</span>
            <h3>精准曝光</h3>
            <p>AI 智能推荐，精准触达目标学生群体</p>
          </div>
        </el-col>
        <el-col :span="8">
          <div class="advantage-card">
            <span class="adv-icon">📋</span>
            <h3>轻松管理</h3>
            <p>菜品一键上架，价格口味随时调整</p>
          </div>
        </el-col>
        <el-col :span="8">
          <div class="advantage-card">
            <span class="adv-icon">📊</span>
            <h3>数据反馈</h3>
            <p>学生评价与用餐数据，助力优化菜品</p>
          </div>
        </el-col>
      </el-row>

      <!-- 入驻表单 -->
      <el-card shadow="hover" class="register-card">
        <template #header>
          <h2 style="margin:0;font-size:20px">填写入驻信息</h2>
        </template>
        <el-form
          ref="formRef"
          :model="form"
          :rules="rules"
          label-width="90px"
          size="default"
          style="max-width:520px;margin:0 auto"
        >
          <el-form-item label="商家名称" prop="name" required>
            <el-input v-model="form.name" placeholder="如：学一食堂 川味档口" maxlength="64" />
          </el-form-item>
          <el-form-item label="所在位置" prop="location" required>
            <el-input v-model="form.location" placeholder="如：学一食堂二楼东侧" maxlength="128" />
          </el-form-item>
          <el-form-item label="营业时间">
            <el-input v-model="form.open_time" placeholder="如：06:00-21:00" maxlength="64" />
          </el-form-item>
          <el-form-item label="联系电话" prop="phone">
            <el-input v-model="form.phone" placeholder="11位手机号" maxlength="11" />
          </el-form-item>
          <el-form-item label="商家简介">
            <el-input
              v-model="form.description"
              type="textarea"
              :rows="4"
              placeholder="介绍一下你的特色菜品和经营风格吧~"
              maxlength="500"
              show-word-limit
            />
          </el-form-item>
          <el-form-item>
            <el-button
              type="primary"
              size="large"
              :loading="loading"
              @click="submit"
              style="width:100%"
            >
              🚀 立即入驻
            </el-button>
          </el-form-item>
        </el-form>
      </el-card>

      <!-- 底部链接 -->
      <div class="bottom-links">
        <span>已有账号？</span>
        <el-button text type="primary" @click="router.push('/login')">去登录</el-button>
        <span style="margin:0 8px;color:#dcdfe6">|</span>
        <span>学生用户？</span>
        <el-button text type="primary" @click="router.push('/register')">去注册</el-button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.merchant-reg-page {
  min-height: 100vh;
  background: linear-gradient(135deg, #f5f7fa 0%, #e8edf3 50%, #dce8f5 100%);
}

/* 顶部横幅 */
.hero-banner {
  background: linear-gradient(135deg, #409eff 0%, #337ecc 100%);
  padding: 56px 24px 48px;
  text-align: center;
  color: #fff;
}
.banner-content h1 {
  font-size: 32px;
  margin: 0 0 12px;
  font-weight: 700;
}
.banner-content p {
  font-size: 16px;
  opacity: 0.9;
  margin: 0;
}

/* 表单区域 */
.form-section {
  max-width: 960px;
  margin: -24px auto 0;
  padding: 0 24px 48px;
  position: relative;
  z-index: 1;
}

/* 优势卡片 */
.advantage-card {
  background: #fff;
  border-radius: 10px;
  padding: 28px 20px;
  text-align: center;
  box-shadow: 0 2px 12px rgba(0,0,0,0.06);
  transition: transform 0.2s, box-shadow 0.2s;
}
.advantage-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 6px 20px rgba(0,0,0,0.1);
}
.adv-icon {
  font-size: 36px;
  display: block;
  margin-bottom: 12px;
}
.advantage-card h3 {
  font-size: 16px;
  color: #303133;
  margin: 0 0 8px;
}
.advantage-card p {
  font-size: 13px;
  color: #909399;
  margin: 0;
  line-height: 1.6;
}

/* 入驻表单卡片 */
.register-card {
  border-radius: 12px;
  overflow: hidden;
}
.register-card :deep(.el-card__header) {
  background: #fafbfc;
  border-bottom: 1px solid #ebeef5;
  padding: 20px 24px;
}

/* 底部链接 */
.bottom-links {
  text-align: center;
  margin-top: 20px;
  font-size: 14px;
  color: #909399;
}

/* 成功卡片 */
.success-card {
  max-width: 480px;
  margin: 40px auto;
  background: #fff;
  border-radius: 16px;
  padding: 48px 40px;
  text-align: center;
  box-shadow: 0 4px 24px rgba(0,0,0,0.08);
}
.success-icon { font-size: 64px; margin-bottom: 16px }
.success-card h2 { font-size: 24px; color: #303133; margin: 0 0 12px }
.success-card p { font-size: 15px; color: #606266; margin: 0 0 8px }
.success-card .hint { color: #909399; font-size: 13px; margin-bottom: 24px }
</style>
