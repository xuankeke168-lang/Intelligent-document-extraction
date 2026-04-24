/**
 * AI配置页面 - 前端逻辑
 */

const API_BASE = "/api/v1";
let currentProvider = "deepseek";
let configs = [];
let editingConfigId = null;
let providers = [];

// ============ 初始化 ============
document.addEventListener("DOMContentLoaded", () => {
  loadProviders();
  loadConfigs();

  document.getElementById("testBtn").addEventListener("click", testConnection);
  document.getElementById("configForm").addEventListener("submit", saveConfig);
  document
    .getElementById("toggleApiKey")
    .addEventListener("click", toggleApiKeyVisibility);
});

// ============ 加载提供商列表 ============
async function loadProviders() {
  try {
    const response = await fetch(`${API_BASE}/config/ai/providers`);

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }

    const result = await response.json();
    console.log("Providers loaded:", result);

    if (result.success && Array.isArray(result.data)) {
      providers = result.data;
      renderProviders();
    } else {
      throw new Error("数据格式错误");
    }
  } catch (error) {
    console.error("加载提供商失败:", error);
    const providerCards = document.getElementById("providerCards");
    if (providerCards) {
      providerCards.innerHTML = `
        <div style="text-align: center; padding: 40px; color: #666;">
          <div style="font-size: 48px; margin-bottom: 16px;">⚠️</div>
          <div style="font-size: 14px; margin-bottom: 8px;">加载失败</div>
          <div style="font-size: 12px; color: #999;">${error.message}</div>
          <button onclick="loadProviders()" style="margin-top: 16px; padding: 8px 24px; background: #0057FF; color: white; border: none; border-radius: 8px; cursor: pointer;">重试</button>
        </div>
      `;
    }
  }
}

function renderProviders() {
  const providerCards = document.getElementById("providerCards");
  if (!providerCards || providers.length === 0) return;

  providerCards.innerHTML = providers
    .map(
      (p, index) => `
    <div class="provider-card ${index === 0 ? "selected" : ""}"
         data-provider="${p.id}"
         onclick="selectProvider('${p.id}')"
         style="background: var(--bg); border: 1px solid var(--border); border-radius: var(--radius); padding: 24px; cursor: pointer; transition: all 0.2s; text-align: center; ${index === 0 ? "border-color: var(--accent); background: #F8FAFF;" : ""}">
        <div style="font-size: 24px; margin-bottom: 12px; opacity: 0.8;">${p.icon || "◆"}</div>
        <div style="font-weight: 600; font-size: 15px; margin-bottom: 6px;">${p.name}</div>
        <div style="font-size: 13px; color: var(--text-secondary); line-height: 1.5;">${p.description}</div>
    </div>
  `,
    )
    .join("");

  // 添加hover样式
  const style = document.createElement("style");
  style.id = "provider-hover-style";
  style.textContent = `.provider-card:hover { border-color: var(--accent) !important; }`;
  if (!document.getElementById("provider-hover-style")) {
    document.head.appendChild(style);
  }

  updateFormForProvider();
}

function selectProvider(providerId) {
  currentProvider = providerId;

  document.querySelectorAll(".provider-card").forEach((card, index) => {
    const isSelected = card.dataset.provider === providerId;
    card.style.borderColor = isSelected ? "var(--accent)" : "";
    card.style.background = isSelected ? "#F8FAFF" : "";
  });

  updateFormForProvider();
}

function updateFormForProvider() {
  const provider = providers.find((p) => p.id === currentProvider);
  if (!provider) return;

  const apiUrlInput = document.getElementById("apiUrl");
  const apiKeyInput = document.getElementById("apiKey");
  const modelNameInput = document.getElementById("modelName");
  const configTitle = document.getElementById("configTitle");
  const apiKeyHint = document.getElementById("apiKeyHint");
  const modelHint = document.getElementById("modelHint");
  const apiUrlHint = document.querySelector("#apiUrlGroup .hint");

  if (configTitle) configTitle.textContent = `${provider.name} 配置`;
  if (apiUrlInput) {
    apiUrlInput.value = provider.api_url || "";
    apiUrlInput.placeholder = provider.api_url || "";
  }
  if (modelNameInput) modelNameInput.value = provider.default_model || "";

  const hints = {
    deepseek: {
      url: "DeepSeek: https://api.deepseek.com/v1",
      key: '从 <a href="https://platform.deepseek.com/api_key" target="_blank">DeepSeek平台</a> 获取API Key',
      model: "推荐: deepseek-chat",
      keyNeeded: true,
    },
    minimax: {
      url: "MiniMax: https://api.minimax.chat/v1",
      key: '从 <a href="https://www.minimaxi.com/" target="_blank">MiniMax平台</a> 获取API Key',
      model: "推荐: abab6.5s-chat",
      keyNeeded: true,
    },
    zhipu: {
      url: "智谱AI: https://open.bigmodel.cn/api/paas/v4",
      key: '从 <a href="https://open.bigmodel.cn/" target="_blank">智谱AI平台</a> 获取API Key',
      model: "推荐: glm-4-flash",
      keyNeeded: true,
    },
    kimi: {
      url: "Kimi: https://api.moonshot.cn/v1",
      key: '从 <a href="https://platform.moonshot.cn/" target="_blank">Kimi平台</a> 获取API Key',
      model: "推荐: moonshot-v1-8k",
      keyNeeded: true,
    },
    qwen: {
      url: "通义千问: https://dashscope.aliyuncs.com/api/v1",
      key: '从 <a href="https://dashscope.console.aliyun.com/" target="_blank">阿里云百炼</a> 获取API Key',
      model: "推荐: qwen-plus",
      keyNeeded: true,
    },
    ollama: {
      url: "Ollama: http://localhost:11434",
      key: '本地运行无需API Key，<a href="https://ollama.com" target="_blank">了解更多</a>',
      model: "推荐: qwen2.5:7b",
      keyNeeded: false,
    },
  };

  const hint = hints[currentProvider] || hints.deepseek;

  if (apiUrlHint) apiUrlHint.textContent = hint.url;
  if (apiKeyHint) apiKeyHint.innerHTML = hint.key;
  if (modelHint) modelHint.textContent = hint.model;
  if (apiKeyInput) {
    apiKeyInput.placeholder = hint.keyNeeded
      ? "sk-xxxxxxxxxxxxxxxx"
      : "（本地模型无需API Key）";
  }
}

function toggleApiKeyVisibility() {
  const input = document.getElementById("apiKey");
  if (input) {
    input.type = input.type === "password" ? "text" : "password";
  }
}

// ============ 配置管理 ============
async function loadConfigs() {
  try {
    const response = await fetch(`${API_BASE}/config/ai`);
    const result = await response.json();

    if (result.success) {
      configs = result.data || [];
      renderConfigs();
    }
  } catch (error) {
    console.error("加载配置失败:", error);
    showToast("加载配置失败", "error");
  }
}

function renderConfigs() {
  const configsList = document.getElementById("configsList");
  if (!configsList) return;

  if (configs.length === 0) {
    configsList.innerHTML = '<div class="empty-state">暂无配置</div>';
    return;
  }

  configsList.innerHTML = `
    <div style="display: flex; flex-direction: column; gap: 0.75rem;">
      ${configs
        .map(
          (config) => `
        <div class="config-item" style="display: flex; align-items: center; justify-content: space-between; padding: 1rem 1.25rem; background: var(--bg); border: 1px solid var(--border); border-radius: var(--radius);">
          <div style="display: flex; flex-direction: column; gap: 0.25rem;">
            <div style="display: flex; align-items: center; gap: 0.75rem;">
              <span style="font-weight: 600;">${config.name}</span>
              ${config.is_default ? '<span style="background: #10B981; color: white; padding: 0.2rem 0.5rem; border-radius: 10px; font-size: 0.7rem; font-weight: 600;">默认</span>' : ""}
            </div>
            <span style="font-size: 0.8rem; color: var(--text-secondary);">
              ${config.provider === "deepseek" ? "DeepSeek" : config.provider}
              · ${config.model_name}
              ${config.has_api_key ? " · 已配置Key" : ""}
            </span>
          </div>
          <div style="display: flex; gap: 0.5rem;">
            <button class="btn btn-secondary btn-sm" onclick="editConfig(${config.id})">编辑</button>
            <button class="btn btn-danger btn-sm" onclick="deleteConfig(${config.id})">删除</button>
          </div>
        </div>
      `,
        )
        .join("")}
    </div>
  `;
}

function editConfig(configId) {
  const config = configs.find((c) => c.id === configId);
  if (!config) return;

  editingConfigId = configId;
  selectProvider(config.provider);

  const nameInput = document.getElementById("configName");
  const apiUrlInput = document.getElementById("apiUrl");
  const apiKeyInput = document.getElementById("apiKey");
  const modelNameInput = document.getElementById("modelName");
  const priorityInput = document.getElementById("priority");
  const configTitle = document.getElementById("configTitle");

  if (nameInput) nameInput.value = config.name;
  if (apiUrlInput) apiUrlInput.value = config.api_url || "";
  if (apiKeyInput) apiKeyInput.value = "";
  if (modelNameInput) modelNameInput.value = config.model_name;
  if (priorityInput) priorityInput.value = config.priority;
  if (configTitle) configTitle.textContent = "编辑配置";
}

async function saveConfig(e) {
  e.preventDefault();

  const nameInput = document.getElementById("configName");
  const apiUrlInput = document.getElementById("apiUrl");
  const apiKeyInput = document.getElementById("apiKey");
  const modelNameInput = document.getElementById("modelName");
  const priorityInput = document.getElementById("priority");

  const name = nameInput?.value.trim() || "";
  const apiUrl = apiUrlInput?.value.trim() || "";
  const apiKey = apiKeyInput?.value || "";
  const modelName = modelNameInput?.value.trim() || "";
  const priority = parseInt(priorityInput?.value) || 0;

  if (!name) {
    showToast("请输入配置名称", "error");
    return;
  }

  const needKey = currentProvider !== "ollama";
  if (needKey && !apiKey && !editingConfigId) {
    const provider = providers.find((p) => p.id === currentProvider);
    showToast(`${provider?.name || currentProvider}需要API Key`, "error");
    return;
  }

  showLoading("保存中...");

  try {
    const response = await fetch(`${API_BASE}/config/ai`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        provider: currentProvider,
        name: name,
        api_url: apiUrl,
        api_key: apiKey,
        model_name: modelName,
        priority: priority,
        is_enabled: true,
        is_default: true,
      }),
    });

    const result = await response.json();

    if (result.success) {
      showToast("配置保存成功", "success");
      editingConfigId = null;
      const provider = providers.find((p) => p.id === currentProvider);
      const configTitle = document.getElementById("configTitle");
      if (configTitle)
        configTitle.textContent = (provider?.name || currentProvider) + " 配置";
      if (apiKeyInput) apiKeyInput.value = "";
      loadConfigs();
    } else {
      showToast(result.error || "保存失败", "error");
    }
  } catch (error) {
    showToast("保存失败: " + error.message, "error");
  } finally {
    hideLoading();
  }
}

async function deleteConfig(configId) {
  if (!confirm("确定要删除这个配置吗？")) return;

  try {
    const response = await fetch(`${API_BASE}/config/ai/${configId}`, {
      method: "DELETE",
    });
    const result = await response.json();

    if (result.success) {
      showToast("配置已删除", "success");
      loadConfigs();
    } else {
      showToast(result.error || "删除失败", "error");
    }
  } catch (error) {
    showToast("删除失败: " + error.message, "error");
  }
}

// ============ 测试连接 ============
async function testConnection() {
  const apiUrlInput = document.getElementById("apiUrl");
  const apiKeyInput = document.getElementById("apiKey");
  const modelNameInput = document.getElementById("modelName");
  const testResultEl = document.getElementById("testResult");
  const testResultContent = document.getElementById("testResultContent");

  const apiUrl = apiUrlInput?.value.trim() || "";
  const apiKey = apiKeyInput?.value || "";
  const modelName = modelNameInput?.value.trim() || "";
  const provider = providers.find((p) => p.id === currentProvider);
  const providerName = provider?.name || currentProvider;

  const needKey = currentProvider !== "ollama";
  if (needKey && !apiKey) {
    showToast(`${providerName}需要API Key`, "error");
    return;
  }

  showLoading("测试连接中...");
  if (testResultEl) testResultEl.style.display = "none";

  try {
    const response = await fetch(`${API_BASE}/config/ai/test`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        provider: currentProvider,
        api_url: apiUrl,
        api_key: apiKey,
        model_name: modelName,
      }),
    });

    const result = await response.json();
    hideLoading();

    if (result.connected) {
      if (testResultEl && testResultContent) {
        testResultEl.style.display = "block";
        testResultEl.className = "test-result-box success";
        testResultContent.innerHTML = `✅ ${providerName}连接成功！响应时间: ${result.response_time_ms}ms`;
      }
      showToast(`${providerName}连接成功！可以保存配置了`, "success");
    } else {
      const errMsg = result.message || "请检查API Key和网络连接";
      if (testResultEl && testResultContent) {
        testResultEl.style.display = "block";
        testResultEl.className = "test-result-box error";
        testResultContent.innerHTML = `❌ ${providerName}连接失败: ${errMsg}`;
      }
      showToast(`${providerName}连接失败，请检查API Key是否正确`, "error");
    }
  } catch (error) {
    hideLoading();
    const errMsg = error?.message || String(error) || "网络错误";
    if (testResultEl && testResultContent) {
      testResultEl.style.display = "block";
      testResultEl.className = "test-result-box error";
      testResultContent.innerHTML = `❌ ${providerName}连接失败: ${errMsg}`;
    }
    showToast(`${providerName}连接失败，请检查网络`, "error");
  }
}

// ============ 工具函数 ============
function showLoading(text = "处理中...") {
  const loadingOverlay = document.getElementById("loadingOverlay");
  const loadingText = document.getElementById("loadingText");
  if (loadingText) loadingText.textContent = text;
  if (loadingOverlay) loadingOverlay.style.display = "flex";
}

function hideLoading() {
  const loadingOverlay = document.getElementById("loadingOverlay");
  if (loadingOverlay) loadingOverlay.style.display = "none";
}

function showToast(message, type = "info") {
  const toast = document.getElementById("toast");
  if (toast) {
    toast.textContent = message;
    toast.className = "toast show " + type;
    setTimeout(() => toast.classList.remove("show"), 3000);
  }
}
