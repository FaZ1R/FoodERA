import axios, { InternalAxiosRequestConfig, AxiosResponse } from 'axios'
import { ElMessage } from 'element-plus'

const http = axios.create({
  baseURL: '/api',
  timeout: 60000
})

// 请求拦截器使用 InternalAxiosRequestConfig 匹配官方类型
http.interceptors.request.use(
  (cfg: InternalAxiosRequestConfig) => {
    const token = window.localStorage.getItem('token')
    if (token) {
      cfg.headers.Authorization = `Bearer ${token}`
    }
    return cfg
  },
  (err) => Promise.reject(err)
)

// 响应拦截剥离外层 AxiosResponse
http.interceptors.response.use(
  (res: AxiosResponse) => res.data,
  (err) => {
    const status = err?.response?.status
    // 401/403 先处理：清除登录态 + 跳转登录页，不弹错误提示
    if (status === 401 || status === 403) {
      window.localStorage.removeItem('token')
      window.localStorage.removeItem('role')
      window.localStorage.removeItem('uid')
      if (window.location.pathname !== '/login') {
        window.location.href = '/login'
      }
      return Promise.reject(err)
    }
    // 其他错误才弹 toast
    const msg = err?.response?.data?.msg || err?.response?.data?.detail || err.message
    ElMessage.error(msg)
    return Promise.reject(err)
  }
)

// 类型断言：对外暴露的方法直接返回后端数据，不再包裹 AxiosResponse
export default http as unknown as {
  get: <T>(url: string, config?: any) => Promise<T>
  post: <T>(url: string, data?: any, config?: any) => Promise<T>
  put: <T>(url: string, data?: any, config?: any) => Promise<T>
  delete: <T>(url: string, config?: any) => Promise<T>
}
