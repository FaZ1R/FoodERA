import { createRouter, createWebHistory, RouteRecordRaw } from 'vue-router'

const routes: RouteRecordRaw[] = [
  // 根路径重定向登录
  {
    path: '/',
    redirect: '/login'
  },
  {
    path: '/login',
    component: () => import('@/views/Login.vue')
  },
  {
    path: '/register',
    component: () => import('@/views/Register.vue')
  },
  // 商家入驻（公开页面，无需登录）
  {
    path: '/merchant-register',
    component: () => import('@/views/MerchantRegister.vue')
  },
  // 学生端
  {
    path: '/user',
    component: () => import('@/views/user/UserLayout.vue'),
    children: [
      {
        path: '',
        redirect: '/user/home'
      },
      {
        path: 'home',
        name: '学生首页',
        component: () => import('@/views/user/Home.vue')
      },
      {
        path: 'history',
        name: '用餐历史',
        component: () => import('@/views/user/History.vue')
      },
      {
        path: 'profile',
        name: '个人中心',
        component: () => import('@/views/user/Profile.vue')
      },
      {
        path: 'dish/:id',
        name: '菜品详情',
        component: () => import('@/views/user/DishDetail.vue')
      },
      {
        path: 'survey',
        name: '满意度调研',
        component: () => import('@/views/user/Survey.vue')
      },
      {
        path: 'menu',
        name: '校园食谱',
        component: () => import('@/views/user/Menu.vue')
      },
      {
        path: 'community',
        name: '校园社区',
        component: () => import('@/views/user/Community.vue')
      }
    ]
  },
  // 管理端
  {
    path: '/admin',
    component: () => import('@/views/admin/AdminLayout.vue'),
    children: [
      {
        path: '', // /admin 空白子路由，访问/admin直接进首页
        redirect: '/admin/dashboard'
      },
      {
        path: 'dashboard',
        name: '数据总览',
        component: () => import('@/views/admin/Dashboard.vue')
      },
      {
        path: 'dishes',
        name: '菜品管理',
        component: () => import('@/views/admin/Dishes.vue')
      },
      {
        path: 'merchants',
        name: '商家管理',
        component: () => import('@/views/admin/Merchants.vue')
      },
      {
        path: 'evaluations',
        name: '用户评价',
        component: () => import('@/views/admin/Evaluations.vue')
      }
    ]
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

// 路由守卫：未登录强制跳登录
router.beforeEach((to, from, next) => {
  const token = window.localStorage.getItem('token')
  // 登录、注册和商家入驻页不需要鉴权
  if (to.path === '/login' || to.path === '/register' || to.path === '/merchant-register') {
    next()
    return
  }
  if (!token) {
    next('/login')
    return
  }
  // 管理员页面额外检查角色
  if (to.path.startsWith('/admin')) {
    const role = window.localStorage.getItem('role')
    if (role !== '1') {
      next('/user/home')
      return
    }
  }
  next()
})

export default router
