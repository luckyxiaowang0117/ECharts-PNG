<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from "vue";
import * as echarts from "echarts";
import logoUrl from "../logo.png";

const APP_VERSION = "V2.0";
const RENDER_WIDTH = 1180;
const RENDER_HEIGHT = 620;
const TRIM_PADDING = 10;

const exampleOption = `{
  "title": {
    "text": "超声波纵波在钢中传播的声压随距离衰减曲线",
    "left": "center",
    "top": "5px"
  },
  "tooltip": {
    "trigger": "axis"
  },
  "legend": {
    "top": "36px"
  },
  "xAxis": {
    "type": "category",
    "name": "传播距离 (mm)",
    "data": [0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100]
  },
  "yAxis": {
    "type": "value",
    "name": "归一化声压 (dB)"
  },
  "series": [
    {
      "name": "声压衰减",
      "type": "line",
      "data": [0, -1.5, -3.2, -5.1, -7.3, -9.8, -12.5, -15.4, -18.5, -21.8, -25.2],
      "label": {
        "show": true,
        "position": "top"
      }
    }
  ],
  "grid": {
    "left": "5%",
    "right": "5%",
    "top": "20%",
    "bottom": "8%",
    "containLabel": true
  }
}`;

const formatOptions = [
  { value: "png", label: "PNG 图片" },
  { value: "jpg", label: "JPG 图片" }
];

const qualityOptions = [
  { value: "standard", label: "标准（1x）" },
  { value: "high", label: "高清（2x）" },
  { value: "ultra", label: "超清（3x）" }
];

const state = reactive({
  jsonText: "",
  quality: "ultra",
  format: "png",
  status: "离线模式已就绪。请先粘贴 ECharts JSON 配置，再开始预览和导出。",
  statusTone: "muted",
  lastExportAt: "",
  parseMessage: ""
});

const windowState = reactive({
  maximized: false
});

const renderHost = ref(null);
const chart = ref(null);
const isRendering = ref(false);
const isPreviewOpen = ref(false);
const previewImageUrl = ref("");
const formatMenuOpen = ref(false);
const qualityMenuOpen = ref(false);
const renderVersion = ref(0);
const pendingRenderId = ref(0);
const renderSize = reactive({
  width: RENDER_WIDTH,
  height: RENDER_HEIGHT
});

const lineNumbers = computed(() => {
  const count = state.jsonText.split("\n").length;
  return Array.from({ length: count }, (_, index) => index + 1).join("\n");
});

const formatLabel = computed(
  () => formatOptions.find((item) => item.value === state.format)?.label ?? "PNG 图片"
);
const qualityLabel = computed(
  () => qualityOptions.find((item) => item.value === state.quality)?.label ?? "超清（3x）"
);
const pixelRatio = computed(() => {
  if (state.quality === "ultra") return 3;
  if (state.quality === "standard") return 1;
  return 2;
});
const currentToneText = computed(() => (isRendering.value ? "正在渲染" : "准备就绪"));

let renderTimer = null;
let renderChain = Promise.resolve();

onMounted(() => {
  chart.value = echarts.init(renderHost.value, null, { renderer: "canvas" });
  window.__chartStudio = {
    getChart: () => chart.value
  };

  window.addEventListener("click", handleWindowClick);
  syncWindowState();
});

onBeforeUnmount(() => {
  clearTimeout(renderTimer);
  chart.value?.dispose();
  window.removeEventListener("click", handleWindowClick);
  delete window.__chartStudio;
});

watch(
  () => state.jsonText,
  () => {
    clearTimeout(renderTimer);
    renderTimer = setTimeout(() => {
      renderChart({ announce: false });
    }, 260);
  }
);

function handleWindowClick(event) {
  const target = event.target;
  if (!(target instanceof HTMLElement)) {
    return;
  }

  if (!target.closest("[data-menu='format']")) {
    formatMenuOpen.value = false;
  }
  if (!target.closest("[data-menu='quality']")) {
    qualityMenuOpen.value = false;
  }
}

function toggleMenu(kind) {
  if (kind === "format") {
    formatMenuOpen.value = !formatMenuOpen.value;
    qualityMenuOpen.value = false;
    return;
  }

  qualityMenuOpen.value = !qualityMenuOpen.value;
  formatMenuOpen.value = false;
}

function selectFormat(value) {
  state.format = value;
  formatMenuOpen.value = false;
}

function selectQuality(value) {
  state.quality = value;
  qualityMenuOpen.value = false;
}

async function renderChart({ announce = true } = {}) {
  pendingRenderId.value += 1;
  const requestId = pendingRenderId.value;
  renderChain = renderChain.then(() => performRender(requestId, announce));
  return renderChain;
}

async function performRender(requestId, announce) {
  if (!chart.value) {
    return;
  }

  const sourceText = state.jsonText.trim();
  if (!sourceText) {
    state.parseMessage = "";
    chart.value.clear();
    state.status = "编辑区为空。请粘贴 ECharts JSON 配置。";
    state.statusTone = "muted";
    return;
  }

  let rawOption;
  try {
    rawOption = JSON.parse(sourceText);
    state.parseMessage = "";
  } catch (error) {
    state.parseMessage = error.message;
    state.status = "JSON 解析失败，预览未刷新。请先修复左侧配置。";
    state.statusTone = "error";
    return;
  }

  isRendering.value = true;
  const renderId = ++renderVersion.value;

  try {
    const prepared = prepareOption(rawOption);
    renderSize.width = prepared.renderWidth;
    renderSize.height = prepared.renderHeight;
    await nextTick();
    renderHost.value.style.width = `${prepared.renderWidth}px`;
    renderHost.value.style.height = `${prepared.renderHeight}px`;

    chart.value.resize({
      width: prepared.renderWidth,
      height: prepared.renderHeight
    });
    chart.value.clear();
    chart.value.setOption(prepared.option, true);
    await waitForChartReady(chart.value);

    if (renderId !== renderVersion.value || requestId !== pendingRenderId.value) {
      return;
    }

    state.status = announce
      ? "图表已重新渲染，当前预览即为导出基准。"
      : "预览已同步为当前导出基准。";
    state.statusTone = "ok";
  } catch (error) {
    if (requestId === pendingRenderId.value) {
      state.status = `渲染失败：${error.message}`;
      state.statusTone = "error";
    }
  } finally {
    if (requestId === pendingRenderId.value) {
      isRendering.value = false;
    }

    if (requestId !== pendingRenderId.value) {
      await nextTick();
      return performRender(pendingRenderId.value, false);
    }
  }
}

async function openPreview() {
  if (!state.jsonText.trim()) {
    state.status = "请先粘贴 ECharts JSON 配置，再执行预览。";
    state.statusTone = "error";
    return;
  }

  await renderChart({ announce: false });
  if (!chart.value || state.parseMessage) {
    return;
  }

  previewImageUrl.value = chart.value.getDataURL({
    type: "png",
    pixelRatio: 2,
    backgroundColor: "#FFFFFF",
    excludeComponents: ["toolbox"]
  });
  previewImageUrl.value = await trimImageWhitespace(previewImageUrl.value, "#FFFFFF", TRIM_PADDING);
  isPreviewOpen.value = true;
  state.status = "预览窗口已打开，当前显示为导出基准图。";
  state.statusTone = "ok";
}

function closePreview() {
  isPreviewOpen.value = false;
}

async function exportChart() {
  if (!state.jsonText.trim()) {
    state.status = "请先粘贴 ECharts JSON 配置，再执行导出。";
    state.statusTone = "error";
    return;
  }

  await renderChart({ announce: false });
  if (!chart.value || state.parseMessage) {
    return;
  }

  const dataUrl = chart.value.getDataURL({
    type: "png",
    pixelRatio: pixelRatio.value,
    backgroundColor: "#FFFFFF",
    excludeComponents: ["toolbox"]
  });
  const trimmedDataUrl = await trimImageWhitespace(dataUrl, "#FFFFFF", TRIM_PADDING);

  if (state.format === "jpg") {
    const jpgUrl = await convertPngToJpg(trimmedDataUrl, "#FFFFFF");
    await saveDataUrl(jpgUrl, `echarts-chart.${state.format}`);
  } else {
    await saveDataUrl(trimmedDataUrl, `echarts-chart.${state.format}`);
  }

  state.lastExportAt = new Date().toLocaleString("zh-CN");
  state.status = `${formatLabel.value} 已导出。`;
  state.statusTone = "ok";
}

function loadExample() {
  state.jsonText = exampleOption;
  state.status = "示例已载入。可以直接预览并导出。";
  state.statusTone = "ok";
}

function clearEditor() {
  state.jsonText = "";
  state.status = "编辑器已清空。";
  state.statusTone = "muted";
}

async function withWindowApi(callback) {
  if (!window.pywebview?.api) {
    return;
  }

  try {
    await callback(window.pywebview.api);
  } catch {
    // Ignore shell action failures to keep the editor responsive.
  }
}

async function minimizeWindow() {
  await withWindowApi((api) => api.minimize());
}

async function toggleMaximize() {
  await withWindowApi(async (api) => {
    const maximized = await api.toggle_maximize();
    windowState.maximized = Boolean(maximized);
  });
}

async function closeWindow() {
  await withWindowApi((api) => api.close());
}

async function syncWindowState() {
  await withWindowApi(async (api) => {
    const maximized = await api.is_maximized();
    windowState.maximized = Boolean(maximized);
  });
}

function ensureList(value) {
  if (value == null) {
    return [];
  }
  return Array.isArray(value) ? value : [value];
}

function prepareOption(rawOption) {
  const size = estimateRenderSize(rawOption);
  return {
    option: structuredClone(rawOption),
    renderWidth: size.width,
    renderHeight: size.height
  };
}

function estimateRenderSize(option) {
  const xAxes = ensureList(option?.xAxis);
  const yAxes = ensureList(option?.yAxis);
  const series = ensureList(option?.series);
  const legend = ensureList(option?.legend);
  const title = ensureList(option?.title);

  let width = RENDER_WIDTH;
  let height = RENDER_HEIGHT;
  let rightSafety = 0;

  for (const axis of xAxes) {
    if (!axis || typeof axis !== "object") continue;

    const axisName = String(axis.name || "");
    if (axisName) {
      const isEndAligned = !axis.nameLocation || axis.nameLocation === "end";
      width += isEndAligned ? Math.max(110, axisName.length * 24) : 0;
      if (isEndAligned) {
        rightSafety = Math.max(rightSafety, Math.min(280, 90 + axisName.length * 12));
      }
      height += axisName.length > 6 ? 12 : 0;
    }

    if (Array.isArray(axis.data)) {
      const longest = axis.data.reduce((max, item) => Math.max(max, String(item).length), 0);
      if (longest > 8) width += 40;
      if (axis.data.length >= 8) width += 40;
    }
  }

  for (const axis of yAxes) {
    if (!axis || typeof axis !== "object") continue;
    const axisName = String(axis.name || "");
    if (axisName) {
      width += Math.max(24, axisName.length * 8);
    }
  }

  if (series.some((item) => item?.label?.show)) {
    width += 40;
    height += 24;
    rightSafety = Math.max(rightSafety, 40);
  }

  if (legend.length) height += 20;
  if (title.some((item) => item?.text)) height += 16;

  width += rightSafety;

  return {
    width: Math.min(width, 1800),
    height: Math.min(height, 760)
  };
}

function waitForChartReady(chartInstance) {
  return new Promise((resolve) => {
    let settled = false;
    const finalize = () => {
      if (settled) return;
      settled = true;
      chartInstance.off("finished", finalize);
      requestAnimationFrame(() => requestAnimationFrame(resolve));
    };

    chartInstance.off("finished", finalize);
    chartInstance.on("finished", finalize);
    setTimeout(finalize, 400);
  });
}

async function saveDataUrl(dataUrl, fallbackName) {
  const blob = await (await fetch(dataUrl)).blob();
  if ("showSaveFilePicker" in window) {
    const extension = fallbackName.endsWith(".jpg") ? "jpg" : "png";
    const handle = await window.showSaveFilePicker({
      suggestedName: fallbackName,
      types: [
        {
          description: extension === "jpg" ? "JPEG 图片" : "PNG 图片",
          accept: {
            [extension === "jpg" ? "image/jpeg" : "image/png"]: [`.${extension}`]
          }
        }
      ]
    });
    const writable = await handle.createWritable();
    await writable.write(blob);
    await writable.close();
    return;
  }

  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = fallbackName;
  link.click();
  URL.revokeObjectURL(link.href);
}

function convertPngToJpg(dataUrl, fillColor) {
  return new Promise((resolve) => {
    const image = new Image();
    image.onload = () => {
      const canvas = document.createElement("canvas");
      canvas.width = image.width;
      canvas.height = image.height;
      const context = canvas.getContext("2d");
      context.fillStyle = fillColor;
      context.fillRect(0, 0, canvas.width, canvas.height);
      context.drawImage(image, 0, 0);
      resolve(canvas.toDataURL("image/jpeg", 0.95));
    };
    image.src = dataUrl;
  });
}

function trimImageWhitespace(dataUrl, backgroundColor = "#FFFFFF", padding = 10) {
  return new Promise((resolve) => {
    const image = new Image();
    image.onload = () => {
      const canvas = document.createElement("canvas");
      canvas.width = image.width;
      canvas.height = image.height;
      const context = canvas.getContext("2d", { willReadFrequently: true });
      context.drawImage(image, 0, 0);

      const { data, width, height } = context.getImageData(0, 0, canvas.width, canvas.height);
      const bg = hexToRgb(backgroundColor);
      let minX = width;
      let minY = height;
      let maxX = -1;
      let maxY = -1;

      for (let y = 0; y < height; y += 1) {
        for (let x = 0; x < width; x += 1) {
          const index = (y * width + x) * 4;
          const alpha = data[index + 3];
          if (alpha === 0) continue;

          const red = data[index];
          const green = data[index + 1];
          const blue = data[index + 2];
          const diff = Math.abs(red - bg.r) + Math.abs(green - bg.g) + Math.abs(blue - bg.b);

          if (diff > 18) {
            if (x < minX) minX = x;
            if (y < minY) minY = y;
            if (x > maxX) maxX = x;
            if (y > maxY) maxY = y;
          }
        }
      }

      if (maxX < 0 || maxY < 0) {
        resolve(dataUrl);
        return;
      }

      minX = Math.max(0, minX - padding);
      minY = Math.max(0, minY - padding);
      maxX = Math.min(width - 1, maxX + padding);
      maxY = Math.min(height - 1, maxY + padding);

      const cropWidth = maxX - minX + 1;
      const cropHeight = maxY - minY + 1;
      const trimmedCanvas = document.createElement("canvas");
      trimmedCanvas.width = cropWidth;
      trimmedCanvas.height = cropHeight;
      const trimmedContext = trimmedCanvas.getContext("2d");
      trimmedContext.drawImage(canvas, minX, minY, cropWidth, cropHeight, 0, 0, cropWidth, cropHeight);
      resolve(trimmedCanvas.toDataURL("image/png"));
    };
    image.src = dataUrl;
  });
}

function hexToRgb(value) {
  const normalized = value.replace("#", "");
  const full = normalized.length === 3
    ? normalized.split("").map((item) => item + item).join("")
    : normalized;

  return {
    r: Number.parseInt(full.slice(0, 2), 16),
    g: Number.parseInt(full.slice(2, 4), 16),
    b: Number.parseInt(full.slice(4, 6), 16)
  };
}
</script>

<template>
  <div class="shell">
    <div class="ambient ambient-a"></div>
    <div class="ambient ambient-b"></div>

    <header class="titlebar pywebview-drag-region">
      <div class="titlebar-brand">
        <div class="brand-mark">
          <img :src="logoUrl" alt="logo" />
        </div>
        <div class="brand-copy">
          <strong>ECharts 图表导出图片工具</strong>
          <span>Version {{ APP_VERSION }}</span>
        </div>
      </div>

      <div class="titlebar-actions">
        <button class="titlebar-button" @click="minimizeWindow" title="最小化">一</button>
        <button class="titlebar-button" @click="toggleMaximize" :title="windowState.maximized ? '还原' : '最大化'">
          {{ windowState.maximized ? "❐" : "□" }}
        </button>
        <button class="titlebar-button danger" @click="closeWindow" title="关闭">×</button>
      </div>
    </header>

    <section class="hero-strip">
      <div>
        <p class="eyebrow">桌面图表工作台</p>
        <h1>一键粘贴配置，稳定导出图表图片</h1>
      </div>
      <div class="hero-status">
        <div class="status-pill">
          <span>状态</span>
          <strong :class="`tone-${state.statusTone}`">{{ currentToneText }}</strong>
        </div>
        <div class="status-pill">
          <span>默认清晰度</span>
          <strong>超清（3x）</strong>
        </div>
      </div>
    </section>

    <main class="workspace">
      <section class="editor-panel panel">
        <div class="panel-head">
          <div>
            <p class="panel-kicker">配置输入</p>
            <h2>JSON 配置编辑区</h2>
          </div>
          <div class="head-actions">
            <button class="ghost" @click="loadExample">加载示例</button>
            <button class="ghost" @click="clearEditor">清空</button>
            <button class="solid" @click="renderChart()">刷新预览</button>
          </div>
        </div>

        <div class="editor-shell">
          <pre class="line-numbers">{{ lineNumbers }}</pre>
          <textarea
            v-model="state.jsonText"
            class="code-editor"
            spellcheck="false"
            placeholder="在这里粘贴 ECharts JSON 配置..."
          ></textarea>
        </div>

        <div class="editor-footer">
          <div class="status-stack">
            <p class="status-copy" :class="`tone-${state.statusTone}`">{{ state.status }}</p>
            <p class="status-meta">最近导出：{{ state.lastExportAt || "尚未导出" }}</p>
          </div>
          <p v-if="state.parseMessage" class="error-copy">JSON 错误：{{ state.parseMessage }}</p>
        </div>
      </section>

      <aside class="inspector panel">
        <div class="panel-head compact">
          <div>
            <p class="panel-kicker">导出控制</p>
            <h2>导出控制台</h2>
          </div>
        </div>

        <div class="control-group">
          <label>导出格式</label>
          <div class="select-shell" data-menu="format">
            <button class="select-trigger" @click="toggleMenu('format')">
              <span>{{ formatLabel }}</span>
              <span class="select-arrow" :class="{ open: formatMenuOpen }">⌄</span>
            </button>
            <div v-if="formatMenuOpen" class="select-menu">
              <button
                v-for="option in formatOptions"
                :key="option.value"
                class="select-option"
                :class="{ active: state.format === option.value }"
                @click="selectFormat(option.value)"
              >
                {{ option.label }}
              </button>
            </div>
          </div>
        </div>

        <div class="control-group">
          <label>清晰度</label>
          <div class="select-shell" data-menu="quality">
            <button class="select-trigger" @click="toggleMenu('quality')">
              <span>{{ qualityLabel }}</span>
              <span class="select-arrow" :class="{ open: qualityMenuOpen }">⌄</span>
            </button>
            <div v-if="qualityMenuOpen" class="select-menu">
              <button
                v-for="option in qualityOptions"
                :key="option.value"
                class="select-option"
                :class="{ active: state.quality === option.value }"
                @click="selectQuality(option.value)"
              >
                {{ option.label }}
              </button>
            </div>
          </div>
        </div>

        <div class="action-cluster">
          <button class="ghost preview-button" @click="openPreview">预览图表</button>
          <button class="export-button" @click="exportChart">导出 {{ state.format === "png" ? "PNG" : "JPG" }}</button>
        </div>

        <div class="summary-block">
          <div class="summary-row">
            <span>输出背景</span>
            <strong>白底导出</strong>
          </div>
          <div class="summary-row">
            <span>导出策略</span>
            <strong>原始配置渲染</strong>
          </div>
          <div class="summary-row">
            <span>预览方式</span>
            <strong>弹窗完整查看</strong>
          </div>
        </div>

        <div class="note-block">
          <h3>使用提醒</h3>
          <p>右侧控制台已固定，不会因左侧粘贴数据而跳动。预览和导出始终基于当前编辑区中的 JSON。</p>
        </div>
      </aside>
    </main>

    <div v-if="isPreviewOpen" class="preview-modal" @click.self="closePreview">
      <div class="preview-dialog">
        <div class="preview-dialog-head">
          <div>
            <p class="panel-kicker">图表预览</p>
            <h2>图表预览</h2>
          </div>
          <button class="ghost close-button" @click="closePreview">关闭</button>
        </div>
        <div class="preview-dialog-body">
          <img :src="previewImageUrl" alt="图表预览" class="preview-image" />
        </div>
        <div class="preview-dialog-foot">
          <span>预览窗口已按比例缩放适配</span>
          <strong>{{ renderSize.width }} × {{ renderSize.height }}</strong>
        </div>
      </div>
    </div>

    <div class="render-surface-shell" aria-hidden="true">
      <div ref="renderHost" class="render-surface"></div>
    </div>
  </div>
</template>
