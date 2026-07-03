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
      <span style="flex:1">🍚 学生午餐推荐</span>
      <router-link to="/user/home" style="color:#fff;margin-right:12px">首页</router-link>
      <router-link to="/user/profile" style="color:#fff;margin-right:12px">我的资料</router-link>
      <router-link to="/user/history" style="color:#fff;margin-right:12px">用餐历史</router-link>
      <el-button size="small" @click="logout">退出</el-button>
    </el-header>
    <el-main><router-view /></el-main>
  </el-container>
</template>