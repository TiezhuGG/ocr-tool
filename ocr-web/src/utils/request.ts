import axios from 'axios';
import { ElMessage, ElLoading } from 'element-plus';

const service = axios.create({
  baseURL: '/api', 
  timeout: 60000,
});

let loadingInstance: any = null;
let requestCount = 0;

const showLoading = () => {
  if (requestCount === 0) {
    loadingInstance = ElLoading.service({
      lock: true,
      text: '处理中，请稍候...',
      background: 'rgba(0, 0, 0, 0.7)',
    });
  }
  requestCount++;
};

const hideLoading = () => {
  requestCount--;
  if (requestCount === 0) {
    loadingInstance?.close();
  }
};

service.interceptors.request.use(
  (config) => {
    showLoading();
    return config;
  },
  (error) => {
    hideLoading();
    ElMessage.error('请求发送失败：' + error.message);
    return Promise.reject(error);
  }
);

service.interceptors.response.use(
  (response) => {
    hideLoading();
    const contentType = response.headers['content-type'];
    if (
      contentType &&
      (contentType.includes('application/octet-stream') ||
        contentType.includes('spreadsheetml'))
    ) {
      return response;
    }
    const res = response.data;
    if (res.code !== 200) {
      ElMessage.error(res.msg || '请求失败');
      return Promise.reject(new Error(res.msg || '请求失败'));
    }
    return res;
  },
  (error) => {
    hideLoading();
    ElMessage.error('网络错误：' + error.message);
    return Promise.reject(error);
  }
);

export default service;