<script setup lang="ts">
import { ref, onUnmounted, nextTick } from 'vue';
import { ElMessage } from 'element-plus';

const extractType = ref('general');
const screenshotBase64 = ref('');
const previewImage = ref('');

const isCapturing = ref(false);
const videoRef = ref<HTMLVideoElement | null>(null);
const canvasRef = ref<HTMLCanvasElement | null>(null);
let mediaStream: MediaStream | null = null;

let startX = 0, startY = 0;
let isDrawing = false;

const startScreenCapture = async () => {
  try {
    mediaStream = await navigator.mediaDevices.getDisplayMedia({ video: true, audio: false });
    isCapturing.value = true;

    await nextTick();
    if (videoRef.value) {
      videoRef.value.srcObject = mediaStream;
      // 当视频元数据加载完成时，我们才能获取到视频的实际尺寸
      videoRef.value.onloadedmetadata = () => {
        if (videoRef.value && canvasRef.value) {
          // 关键：将canvas的绘图缓冲区尺寸设置为其在屏幕上的显示尺寸
          canvasRef.value.width = videoRef.value.clientWidth;
          canvasRef.value.height = videoRef.value.clientHeight;
        }
      };
      videoRef.value.play();
    }
    // 当用户通过浏览器UI停止共享时，我们也需要清理状态
    mediaStream.getVideoTracks()[0].onended = stopCapture;
  } catch (err) {
    ElMessage.error('您取消了屏幕共享或浏览器不支持');
    stopCapture();
  }
};

const stopCapture = () => {
  if (mediaStream) {
    mediaStream.getTracks().forEach(track => track.stop());
    mediaStream = null;
  }
  isCapturing.value = false;
  isDrawing = false;
};

// 鼠标在canvas上按下时，开始绘制
const onMouseDown = (e: MouseEvent) => {
  isDrawing = true;
  // e.offsetX/Y 提供了相对于canvas元素的坐标
  startX = e.offsetX;
  startY = e.offsetY;
};

// 鼠标移动时，实时绘制选框
const onMouseMove = (e: MouseEvent) => {
  if (!isDrawing || !canvasRef.value) return;
  const ctx = canvasRef.value.getContext('2d');
  if (!ctx) return;

  const currentX = e.offsetX;
  const currentY = e.offsetY;

  // 清空上一帧的矩形并绘制新的矩形
  ctx.clearRect(0, 0, canvasRef.value.width, canvasRef.value.height);
  ctx.strokeStyle = 'red';
  ctx.lineWidth = 2;
  ctx.strokeRect(startX, startY, currentX - startX, currentY - startY);
};

// 鼠标松开时，完成截图
const onMouseUp = (e: MouseEvent) => {
  if (!isDrawing || !videoRef.value || !canvasRef.value) return;
  isDrawing = false;

  const video = videoRef.value;
  const endX = e.offsetX;
  const endY = e.offsetY;

  // 计算在显示画布上的选区矩形
  const rectLeft = Math.min(startX, endX);
  const rectTop = Math.min(startY, endY);
  const rectWidth = Math.abs(endX - startX);
  const rectHeight = Math.abs(endY - startY);

  // 如果选区太小，则忽略
  if (rectWidth < 1 || rectHeight < 1) {
    stopCapture();
    return;
  }

  // 核心：计算缩放比例
  const scaleX = video.videoWidth / video.clientWidth;
  const scaleY = video.videoHeight / video.clientHeight;

  // 将显示画布上的选区坐标换算为原始视频流中的坐标
  const sourceX = rectLeft * scaleX;
  const sourceY = rectTop * scaleY;
  const sourceWidth = rectWidth * scaleX;
  const sourceHeight = rectHeight * scaleY;

  // 创建一个临时canvas用于绘制和导出最终的截图
  const tempCanvas = document.createElement('canvas');
  tempCanvas.width = sourceWidth;
  tempCanvas.height = sourceHeight;
  const ctx = tempCanvas.getContext('2d');

  if (ctx) {
    // 从原始视频流中，根据换算后的坐标，截取图像并绘制到临时canvas上
    ctx.drawImage(video, sourceX, sourceY, sourceWidth, sourceHeight, 0, 0, sourceWidth, sourceHeight);

    // 生成预览图和用于上传的base64数据
    previewImage.value = tempCanvas.toDataURL('image/png');
    screenshotBase64.value = previewImage.value.split(',')[1];
    ElMessage.success('截图成功！');
  }

  // 清理并关闭截图界面
  stopCapture();
};

const getOcrData = () => {
  if (!screenshotBase64.value) {
    ElMessage.warning('请先进行截图');
    return null;
  }
  return {
    jsonData: { base64_str: screenshotBase64.value },
    extractType: extractType.value,
  };
};

// 确保组件卸载时也停止捕获
onUnmounted(stopCapture);

defineExpose({ getOcrData });
</script>

<template>
  <div>
    <!-- 截图控制和预览 -->
    <el-form-item label="提取类型">
      <el-radio-group v-model="extractType">
        <el-radio label="general">通用文字</el-radio>
        <el-radio label="invoice">发票</el-radio>
        <el-radio label="resume">简历</el-radio>
      </el-radio-group>
    </el-form-item>
    <el-button type="primary" @click="startScreenCapture">开始截图</el-button>
    <div v-if="previewImage" class="screenshot-preview">
      <p>截图预览:</p>
      <el-image :src="previewImage" style="max-width: 100%; height: auto;" fit="contain" />
    </div>

    <!-- 全屏截图遮罩层 -->
    <div v-if="isCapturing" class="capture-overlay" @mouseup="onMouseUp">
      <video ref="videoRef" class="capture-video"></video>
      <canvas
        ref="canvasRef"
        class="capture-canvas"
        @mousedown="onMouseDown"
        @mousemove="onMouseMove"
      ></canvas>
      <div class="capture-tip">请在视频预览上拖拽鼠标选择截图区域</div>
    </div>
  </div>
</template>

<style scoped>
.screenshot-preview {
  margin-top: 20px;
  border: 1px dashed #d9d9d9;
  padding: 10px;
}

.capture-overlay {
  position: fixed;
  top: 0;
  left: 0;
  width: 100vw;
  height: 100vh;
  z-index: 9999;
  background-color: rgba(0, 0, 0, 0.2);
  display: grid;
  place-items: center;
}

.capture-video,
.capture-canvas {
  /* 这一行是关键，让两者在Grid布局中完美重叠 */
  grid-area: 1 / 1;
  /* 限制最大尺寸，避免超出视口 */
  max-width: 95vw;
  max-height: 95vh;
}

.capture-canvas {
  cursor: crosshair;
  z-index: 2; /* 确保canvas在video之上以接收事件 */
}

.capture-tip {
  grid-area: 1 / 1;
  align-self: start; /* 提示放在顶部 */
  margin-top: 20px;
  padding: 10px 20px;
  background-color: rgba(0, 0, 0, 0.7);
  color: white;
  border-radius: 8px;
  font-size: 16px;
  z-index: 3; /* 在最顶层 */
  pointer-events: none; /* 让鼠标事件穿透提示框 */
}
</style>