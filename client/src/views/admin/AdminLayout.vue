<script setup lang="ts">
import { ElMessage } from 'element-plus'
import { useRouter } from 'vue-router'
import http from '../../api/http'

const router = useRouter()

// 定义接口返回类型，消除 any
interface RagResponse {
  msg: string
  code: number
}

async function rebuild() {
  const r = await http.post<RagResponse>('/rag/rebuild/')
  ElMessage.success(r.msg)
}

// 抽离退出函数，模板更干净，统一加 window.
function logout() {
  window.localStorage.clear()
  router.push('/login')
}
</script>

<template>
  <el-container style="height: 100vh">
    <el-aside width="200px" style="background:#304156;color:#fff">
      <div style="text-align:center;padding:16px 12px">
        <img src="/src/assets/logo.png" alt="logo" style="height:50px;width:auto;border-radius:8px" />
        <div style="font-size:13px;font-weight:500;margin-top:6px">管理员后台</div>
        <div style="font-size:10px;opacity:.7;margin-top:2px">告别选择困难，吃出健康未来</div>
      </div>
      <el-menu
        background-color="#304156"
        text-color="#fff"
        router
        :default-active="$route.path"
      >
        <el-menu-item index="/admin">📊 数据总览</el-menu-item>
        <el-menu-item index="/admin/dishes">🍜 菜品管理</el-menu-item>
        <el-menu-item index="/admin/merchants">🏪 商家管理</el-menu-item>
        <el-menu-item index="/admin/evaluations">📝 用户评价</el-menu-item>
      </el-menu>
      <div style="padding:12px">
        <el-button size="small" style="width:100%" @click="rebuild">重建向量索引</el-button>
        <el-button
          size="small"
          style="width:100%;margin-top:8px"
          @click="logout"
        >
          退出
        </el-button>
      </div>
    </el-aside>
    <el-main>
      <router-view />
    </el-main>
  </el-container>
</template>
