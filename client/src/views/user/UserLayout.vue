<script setup lang="ts">
import { useRouter } from 'vue-router'
const router = useRouter()
function logout() {
  localStorage.clear(); router.push('/login')
}
</script>

<template>
  <el-container style="height:100vh">
    <el-header style="background:#409eff;color:#fff;display:flex;align-items:center">
      <div style="flex:1;display:flex;align-items:center;gap:10px">
        <img src="/src/assets/logo.png" alt="logo" style="height:46px;width:auto;border-radius:6px" />
        <div>
          <div style="font-size:17px;font-weight:600;line-height:1.2">🍚 学生午餐推荐</div>
          <div style="font-size:11px;opacity:.9;letter-spacing:.5px;margin-top:2px">告别选择困难，吃出健康未来</div>
        </div>
      </div>
      <router-link to="/user/home" style="color:#fff;margin-right:12px">首页</router-link>
      <router-link to="/user/menu" style="color:#fff;margin-right:12px">食谱</router-link>
      <router-link to="/user/community" style="color:#fff;margin-right:12px">社区</router-link>
      <router-link to="/user/history" style="color:#fff;margin-right:12px">用餐历史</router-link>
      <router-link to="/user/profile" style="color:#fff;margin-right:12px">我的资料</router-link>
      <a href="/merchant-register"
         style="color:#ffe58f;margin-right:16px;font-weight:600;text-decoration:none"
         @mouseenter="(e:any) => e.target.style.color='#ffd666'"
         @mouseleave="(e:any) => e.target.style.color='#ffe58f'">🏪 商家入驻</a>
      <el-button size="small" @click="logout">退出</el-button>
    </el-header>
    <el-main><router-view /></el-main>
  </el-container>
</template>