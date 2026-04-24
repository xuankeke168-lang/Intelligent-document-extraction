/**
 * 文档智能抽取系统 - 前端逻辑
 */

const API_BASE = "/api/v1";
let selectedFiles = [];
let selectedTaskIds = new Set();
let currentPage = 1;
let currentResultTaskId = null;

// ============ DOM元素 ============
const uploadZone = document.getElementById("uploadZone");
const fileInput = document.getElementById("fileInput");
const uploadBtn = document.getElementById("uploadBtn");
const clearBtn = document.getElementById("clearBtn");
const selectedFilesEl = document.getElementById("selectedFiles");
const tasksList = document.getElementById("tasksList");
const statusFilter = document.getElementById("statusFilter");
const refreshBtn = document.getElementById("refreshBtn");
const resultSection = document.getElementById("resultSection");
const resultInfo = document.getElementById("resultInfo");
const resultFields = document.getElementById("resultFields");
const closeResultBtn = document.getElementById("closeResultBtn");
const exportBtn = document.getElementById("exportBtn");
const exportJsonBtn = document.getElementById("exportJsonBtn");
const toast = document.getElementById("toast");
const loadingOverlay = document.getElementById("loadingOverlay");
const loadingText = document.getElementById("loadingText");

// ============ 初始化 ============
document.addEventListener("DOMContentLoaded", () => {
  initUploadZone();
  initEventListeners();
  loadTasks();
});

// ============ 事件监听 ============
function initEventListeners() {
  // 上传按钮
  uploadBtn.addEventListener("click", uploadFiles);
  clearBtn.addEventListener("click", clearSelectedFiles);

  // 文件选择
  fileInput.addEventListener("change", (e) => {
    addFiles(Array.from(e.target.files));
  });

  // 刷新
  refreshBtn.addEventListener("click", loadTasks);

  // 清空所有任务
  document
    .getElementById("clearAllBtn")
    .addEventListener("click", clearAllTasks);

  // 导出选中
  document
    .getElementById("exportSelectedBtn")
    .addEventListener("click", exportSelectedResults);

  // 状态筛选
  statusFilter.addEventListener("change", () => {
    currentPage = 1;
    loadTasks();
  });

  // 关闭结果
  closeResultBtn.addEventListener("click", () => {
    resultSection.style.display = "none";
    currentResultTaskId = null;
  });

  // 导出
  exportBtn.addEventListener("click", () => exportResults("excel"));
  exportJsonBtn.addEventListener("click", () => exportResults("json"));
}

// ============ 上传区域 ============
function initUploadZone() {
  // 点击上传
  uploadZone.addEventListener("click", () => {
    fileInput.click();
  });

  // 拖拽上传
  uploadZone.addEventListener("dragover", (e) => {
    e.preventDefault();
    uploadZone.classList.add("dragover");
  });

  uploadZone.addEventListener("dragleave", () => {
    uploadZone.classList.remove("dragover");
  });

  uploadZone.addEventListener("drop", (e) => {
    e.preventDefault();
    uploadZone.classList.remove("dragover");
    const files = Array.from(e.dataTransfer.files);
    addFiles(files);
  });
}

function addFiles(files) {
  for (const file of files) {
    if (!selectedFiles.find((f) => f.name === file.name)) {
      selectedFiles.push(file);
    }
  }
  renderSelectedFiles();
}

function renderSelectedFiles() {
  if (selectedFiles.length === 0) {
    selectedFilesEl.innerHTML = "";
    uploadBtn.disabled = true;
    return;
  }

  uploadBtn.disabled = false;
  selectedFilesEl.innerHTML = selectedFiles
    .map(
      (file, index) => `
        <div class="file-item">
            <span class="file-name">
                📄 ${file.name}
                <span style="color: var(--text-muted); font-size: 0.75rem;">
                    (${formatFileSize(file.size)})
                </span>
            </span>
            <span class="file-remove" onclick="removeFile(${index})">✕</span>
        </div>
    `,
    )
    .join("");
}

function removeFile(index) {
  selectedFiles.splice(index, 1);
  renderSelectedFiles();
}

function clearSelectedFiles() {
  selectedFiles = [];
  fileInput.value = "";
  renderSelectedFiles();
}

// ============ 上传文件 ============
async function uploadFiles() {
  if (selectedFiles.length === 0) return;

  const totalFiles = selectedFiles.length;
  const results = [];
  let successCount = 0;
  let failCount = 0;

  showLoading(`上传中 0/${totalFiles}...`);

  try {
    // 批量上传
    const formData = new FormData();
    for (const file of selectedFiles) {
      formData.append("files", file);
    }

    // 使用批量上传API
    const response = await fetch(`${API_BASE}/upload/batch`, {
      method: "POST",
      body: formData,
    });

    const result = await response.json();

    if (result.success && result.data.tasks.length > 0) {
      // 批量启动处理
      showLoading(`处理中 0/${result.data.tasks.length}...`);

      for (const task of result.data.tasks) {
        try {
          const processResponse = await startProcessing(task.task_id);
          if (processResponse && processResponse.success) {
            successCount++;
            results.push({ filename: task.filename, status: "ok" });
          } else {
            failCount++;
            results.push({ filename: task.filename, status: "fail" });
          }
        } catch (e) {
          failCount++;
          results.push({ filename: task.filename, status: "fail" });
        }
      }

      clearSelectedFiles();
      loadTasks();

      if (failCount === 0) {
        showToast(`🎉 ${successCount} 个文件上传成功，解析中...`, "success");
      } else {
        showToast(`⚠️ ${successCount} 个成功，${failCount} 个失败`, "warning");
      }

      // 开始轮询等待处理完成
      waitForCompletion();
    } else {
      showToast(result.error || "上传失败", "error");
    }
  } catch (error) {
    showToast("上传失败: " + error.message, "error");
  } finally {
    hideLoading();
  }
}

async function startProcessing(taskId) {
  try {
    const response = await fetch(`${API_BASE}/tasks/${taskId}/process`, {
      method: "POST",
    });
    return await response.json();
  } catch (error) {
    console.error("启动处理失败:", error);
    return { success: false, error: error.message };
  }
}

// 等待任务处理完成
let completionChecker = null;
let lastCheckTime = Date.now();

function waitForCompletion() {
  if (completionChecker) clearInterval(completionChecker);

  completionChecker = setInterval(async () => {
    try {
      // 直接从API获取最新状态
      const response = await fetch(`${API_BASE}/tasks?page=1&limit=10`);
      const result = await response.json();

      if (result.success && result.data.tasks) {
        const tasks = result.data.tasks;

        // 检查是否有处理中的任务
        const processingTasks = tasks.filter((t) => t.status === "processing");
        const completedTasks = tasks.filter((t) => t.status === "completed");
        const failedTasks = tasks.filter((t) => t.status === "failed");

        if (processingTasks.length > 0) {
          // 有任务正在处理
          console.log(`正在处理 ${processingTasks.length} 个任务...`);
        } else if (completedTasks.length > 0) {
          // 有任务完成了
          clearInterval(completionChecker);
          completionChecker = null;
          showToast(`🎉 ${completedTasks.length} 个文件处理完成！`, "success");
          loadTasks();
        } else if (failedTasks.length > 0) {
          // 有任务失败了
          clearInterval(completionChecker);
          completionChecker = null;
          showToast(
            `⚠️ ${failedTasks.length} 个文件处理失败，请检查配置`,
            "error",
          );
        }
      }
    } catch (error) {
      console.error("检查任务状态失败:", error);
    }
  }, 3000); // 每3秒检查一次
}

// ============ 任务列表 ============
async function clearAllTasks() {
  if (!confirm("确定要清空所有任务吗？此操作不可撤销。")) return;

  showLoading("清空中...");

  try {
    const response = await fetch(`${API_BASE}/tasks/clear-all`, {
      method: "DELETE",
    });

    const result = await response.json();

    if (result.success) {
      showToast("🗑️ 所有任务已清空", "success");
      loadTasks();
      resultSection.style.display = "none";
      currentResultTaskId = null;
    } else {
      showToast(result.error || "清空失败", "error");
    }
  } catch (error) {
    showToast("清空失败: " + error.message, "error");
  } finally {
    hideLoading();
  }
}

async function loadTasks() {
  const status = statusFilter.value;
  const limit = 20;

  try {
    const url = `${API_BASE}/tasks?page=${currentPage}&limit=${limit}${status ? "&status=" + status : ""}`;
    const response = await fetch(url);
    const result = await response.json();

    if (result.success) {
      renderTasks(result.data.tasks);
      renderPagination(result.data.pagination);
      updateExportButton();
    }
  } catch (error) {
    console.error("加载任务失败:", error);
  }
}

function toggleTaskSelection(taskId, event) {
  event.stopPropagation();
  if (selectedTaskIds.has(taskId)) {
    selectedTaskIds.delete(taskId);
  } else {
    selectedTaskIds.add(taskId);
  }
  updateTaskCheckboxes();
  updateExportButton();
}

function updateTaskCheckboxes() {
  document.querySelectorAll(".task-checkbox").forEach((checkbox) => {
    const taskId = checkbox.id.replace("task_", "");
    checkbox.checked = selectedTaskIds.has(taskId);
  });
  // Update task item styling
  document.querySelectorAll(".task-item").forEach((item) => {
    const checkbox = item.querySelector(".task-checkbox");
    if (checkbox) {
      const taskId = checkbox.id.replace("task_", "");
      item.classList.toggle("selected", selectedTaskIds.has(taskId));
    }
  });
}

function updateExportButton() {
  const exportBtn = document.getElementById("exportSelectedBtn");
  if (exportBtn) {
    exportBtn.disabled = selectedTaskIds.size === 0;
    exportBtn.textContent =
      selectedTaskIds.size > 0
        ? `📥 导出选中 (${selectedTaskIds.size})`
        : "📥 导出选中";
  }
}

function renderTasks(tasks) {
  if (tasks.length === 0) {
    tasksList.innerHTML = '<div class="empty-state">暂无任务</div>';
    return;
  }

  tasksList.innerHTML = tasks
    .map(
      (task) => `
        <div class="task-item ${task.status} ${selectedTaskIds.has(task.task_id) ? "selected" : ""}">
            <input type="checkbox"
                   class="task-checkbox"
                   id="task_${task.task_id}"
                   ${selectedTaskIds.has(task.task_id) ? "checked" : ""}
                   onclick="toggleTaskSelection('${task.task_id}', event)"
                   ${task.status !== "completed" ? "disabled" : ""}>
            <div class="task-info" onclick="viewResult('${task.task_id}')">
                <span class="filename">📄 ${task.filename}</span>
                <span class="meta">
                    ${task.document_type || "未知类型"}
                    ${task.processing_time_ms ? ` · ${task.processing_time_ms}ms` : ""}
                    · ${formatDate(task.created_at)}
                </span>
            </div>
            <span class="task-status ${task.status}">
                ${task.status === "processing" ? '<span class="spin-icon"></span>' : ""}${getStatusText(task.status)}
            </span>
        </div>
    `,
    )
    .join("");
}

function renderPagination(pagination) {
  const { total, page, total_pages } = pagination;

  if (total_pages <= 1) {
    document.getElementById("pagination").innerHTML = "";
    return;
  }

  let html = "";

  // 上一页
  if (page > 1) {
    html += `<button onclick="goToPage(${page - 1})">←</button>`;
  }

  // 页码
  for (let i = 1; i <= total_pages; i++) {
    if (i === 1 || i === total_pages || (i >= page - 2 && i <= page + 2)) {
      html += `<button onclick="goToPage(${i})" class="${i === page ? "active" : ""}">${i}</button>`;
    } else if (i === page - 3 || i === page + 3) {
      html += `<span style="padding: 0 0.5rem;">...</span>`;
    }
  }

  // 下一页
  if (page < total_pages) {
    html += `<button onclick="goToPage(${page + 1})">→</button>`;
  }

  document.getElementById("pagination").innerHTML = html;
}

function goToPage(page) {
  currentPage = page;
  loadTasks();
}

// ============ 结果查看 ============
async function viewResult(taskId) {
  try {
    const response = await fetch(`${API_BASE}/tasks/${taskId}/result`);
    const result = await response.json();

    if (result.success) {
      currentResultTaskId = taskId;
      renderResult(result.data);
      resultSection.style.display = "block";
      resultSection.scrollIntoView({ behavior: "smooth" });
    }
  } catch (error) {
    showToast("加载结果失败", "error");
  }
}

function renderResult(data) {
  // 状态图标
  const statusIcon = data.fields.length > 0 ? "✅" : "⚠️";
  const statusText = data.fields.length > 0 ? "提取成功" : "未提取到字段";

  // 结果信息
  resultInfo.innerHTML = `
        <div class="info-item">
            <div class="info-label">文档类型</div>
            <div class="info-value">${getDocTypeText(data.document_type)}</div>
        </div>
        <div class="info-item">
            <div class="info-label">状态</div>
            <div class="info-value">${statusIcon} ${statusText}</div>
        </div>
        <div class="info-item">
            <div class="info-label">置信度</div>
            <div class="info-value">${(data.confidence_score * 100).toFixed(0)}%</div>
        </div>
        <div class="info-item">
            <div class="info-label">提取字段</div>
            <div class="info-value">${data.fields.length} 个</div>
        </div>
    `;

  // 字段列表
  if (data.fields.length === 0) {
    resultFields.innerHTML = `
      <div class="empty-state">
        <p>⚠️ 未提取到字段</p>
        <p style="font-size: 0.8rem; color: #666; margin-top: 0.5rem;">
          可能原因：图片不清晰、文件类型不支持、或AI未正确配置
        </p>
      </div>
    `;
  } else {
    // 按类别分组显示
    const groupedFields = groupFieldsByCategory(data.fields);

    resultFields.innerHTML = `
      <div class="result-summary">
        <h4>📊 提取结果</h4>
        ${Object.entries(groupedFields)
          .map(
            ([category, fields]) => `
          <div style="margin-bottom: 20px;">
            <div style="font-size: 13px; font-weight: 600; color: var(--text-secondary); margin-bottom: 12px; text-transform: uppercase; letter-spacing: 0.5px;">${category}</div>
            ${fields
              .map(
                (f) => `
              <div style="display: flex; justify-content: space-between; padding: 10px 16px; border-bottom: 1px solid var(--border); font-size: 14px;">
                <span style="color: var(--text-secondary);">${getFieldNameText(f.field_name)}</span>
                <span style="font-weight: 500;">${f.field_value || "-"}</span>
              </div>
            `,
              )
              .join("")}
          </div>
        `,
          )
          .join("")}
      </div>
      ${
        data.raw_text
          ? `
        <div class="raw-text-preview">
          <h4>📄 原始文本预览</h4>
          <pre>${escapeHtml(data.raw_text.substring(0, 500))}${data.raw_text.length > 500 ? "..." : ""}</pre>
        </div>
      `
          : ""
      }
    `;
  }
}

function groupFieldsByCategory(fields) {
  const categories = {
    基本信息: [
      "invoice_number",
      "invoice_code",
      "contract_number",
      "receipt_number",
    ],
    日期信息: [
      "issue_date",
      "signing_date",
      "effective_date",
      "expiration_date",
      "receipt_date",
    ],
    金额信息: ["total_amount", "tax_amount", "total_value", "amount"],
    销售方: ["seller_name", "seller_tax_id"],
    购买方: ["buyer_name", "buyer_tax_id"],
    合同双方: ["party_a", "party_b"],
    其他人员: ["payer", "payee", "reason"],
  };

  const grouped = {};
  const unmatched = [];

  fields.forEach((f) => {
    let placed = false;
    for (const [cat, names] of Object.entries(categories)) {
      if (names.includes(f.field_name)) {
        if (!grouped[cat]) grouped[cat] = [];
        grouped[cat].push(f);
        placed = true;
        break;
      }
    }
    if (!placed) unmatched.push(f);
  });

  if (unmatched.length > 0) {
    grouped["其他信息"] = unmatched;
  }

  return grouped;
}

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text;
  return div.innerHTML;
}

// ============ 导出 ============
async function exportSelectedResults() {
  if (selectedTaskIds.size === 0) {
    showToast("请先选择要导出的任务", "error");
    return;
  }

  showLoading("导出中...");

  try {
    const response = await fetch(`${API_BASE}/export`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        task_ids: Array.from(selectedTaskIds),
        format: "excel",
      }),
    });

    const blob = await response.blob();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "extraction_results.xlsx";
    document.body.appendChild(a);
    a.click();
    window.URL.revokeObjectURL(url);
    document.body.removeChild(a);

    showToast(`成功导出 ${selectedTaskIds.size} 个文件的结果`, "success");
  } catch (error) {
    showToast("导出失败: " + error.message, "error");
  } finally {
    hideLoading();
  }
}

async function exportResults(format) {
  if (!currentResultTaskId) {
    showToast("请先选择一个任务", "error");
    return;
  }

  showLoading("导出中...");

  try {
    const response = await fetch(`${API_BASE}/export`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        task_ids: [currentResultTaskId],
        format: format,
      }),
    });

    // 获取文件名
    const contentDisposition = response.headers.get("Content-Disposition");
    let filename = `extraction_result.${format === "excel" ? "xlsx" : format}`;
    if (contentDisposition) {
      const match = contentDisposition.match(/filename=(.+)/);
      if (match) filename = match[1];
    }

    const blob = await response.blob();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    window.URL.revokeObjectURL(url);
    document.body.removeChild(a);

    showToast("导出成功", "success");
  } catch (error) {
    showToast("导出失败: " + error.message, "error");
  } finally {
    hideLoading();
  }
}

// ============ 工具函数 ============
function showLoading(text = "处理中...") {
  loadingText.textContent = text;
  loadingOverlay.style.display = "flex";
}

function hideLoading() {
  loadingOverlay.style.display = "none";
}

function showToast(message, type = "info") {
  toast.textContent = message;
  toast.className = "toast show " + type;
  setTimeout(() => {
    toast.classList.remove("show");
  }, 3000);
}

function formatFileSize(bytes) {
  if (bytes < 1024) return bytes + " B";
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + " KB";
  return (bytes / (1024 * 1024)).toFixed(1) + " MB";
}

function formatDate(dateStr) {
  if (!dateStr) return "-";
  const date = new Date(dateStr);
  return date.toLocaleString("zh-CN");
}

function getStatusText(status) {
  const map = {
    pending: "等待中",
    processing: "处理中",
    completed: "已完成",
    failed: "失败",
  };
  return map[status] || status;
}

function getDocTypeText(type) {
  const map = {
    invoice: "发票",
    contract: "合同",
    receipt: "收据",
    unknown: "未知",
  };
  return map[type] || type;
}

function getFieldNameText(name) {
  // 字段名映射
  const map = {
    invoice_number: "发票号码",
    invoice_code: "发票代码",
    issue_date: "开票日期",
    seller_name: "销售方",
    seller_tax_id: "销售方税号",
    buyer_name: "购买方",
    buyer_tax_id: "购买方税号",
    total_amount: "价税合计",
    tax_amount: "税额",
    currency: "币种",
    contract_number: "合同编号",
    party_a: "甲方",
    party_b: "乙方",
    signing_date: "签订日期",
    effective_date: "生效日期",
    expiration_date: "到期日期",
    total_value: "合同金额",
    receipt_number: "收据编号",
    receipt_date: "日期",
    payer: "付款人",
    payee: "收款人",
    amount: "金额",
    reason: "事由",
  };
  return map[name] || name;
}

// 轮询处理状态
setInterval(() => {
  const taskItems = document.querySelectorAll(".task-item.processing");
  if (taskItems.length > 0) {
    loadTasks();
  }
}, 3000);
