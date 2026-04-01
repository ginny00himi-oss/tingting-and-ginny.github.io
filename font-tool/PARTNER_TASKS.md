# 同伴任务说明（第二轮）— FontSense 字体识别工具

## 项目当前状态

上一轮你完成的任务已成功合并，效果很好！现在项目功能已包括：
- ✅ 拍照/上传识别字体（本地视觉模型 moondream + qwen2.5）
- ✅ 字体科普（56 个字体的本地知识库 + LLM 生成兜底）
- ✅ 设计推荐（根据项目描述推荐字体）
- ✅ 字体预览（Google Fonts 动态加载）
- ✅ 摄像头拍照弹窗

**本轮重点：我们正在接入云端视觉 AI API 来提升识别准确度。**

---

## ⭐ 最优先任务：申请一个视觉 AI 的 API Key

目前本地的小模型（moondream）识别准确度不够，我们需要接入更强的云端 AI。
**请按下面的顺序尝试，申请到任何一个就行**，拿到 Key 后发给我。

### 方案 A（推荐）：通义千问 API（阿里云，国内直接可用）

1. 打开 https://dashscope.console.aliyun.com/
2. 用支付宝或阿里云账号登录
3. 点击「开通 DashScope」（免费额度很多）
4. 进入「API-KEY 管理」→「创建新的 API-KEY」
5. 复制 Key 发给我

> 通义千问的 `qwen-vl-max` 模型视觉识别能力很强，而且**新用户有大量免费额度**。

### 方案 B：智谱 AI（清华系，国内可用）

1. 打开 https://open.bigmodel.cn/
2. 注册账号
3. 进入「API Keys」页面，创建一个 Key
4. 复制 Key 发给我

> 智谱的 `glm-4v` 模型也支持图片理解，有免费试用额度。

### 方案 C：OpenAI（需要科学上网）

如果你能访问国际网络：

1. 打开 https://platform.openai.com/api-keys
2. 注册/登录 OpenAI 账号
3. 点击「Create new secret key」
4. 复制 Key 发给我

> GPT-4o-mini 非常便宜（约 ¥0.01/张图），识别准确度最高。

### 方案 D：硅基流动 SiliconFlow（国内可用，有免费额度）

1. 打开 https://cloud.siliconflow.cn/
2. 注册账号
3. 进入控制台，创建 API Key
4. 复制 Key 发给我

> SiliconFlow 可以调用多种开源视觉模型，兼容 OpenAI 格式。

---

**发给我时请注明是哪个平台的 Key**，例如：
```
平台：通义千问
API Key：sk-xxxxxxxxxxxxx
```

---

## 其他任务

### 任务 1：为字体库添加「字体配对」数据（重要）

**文件**: `workstream_b/data/seed_data.json`

当前 56 个字体的 `pairing_suggestions` 字段大多为空或只有 1 条。请为**每个字体**补充 **2-3 条** 高质量的配对建议。

**要求格式**：
```json
"pairing_suggestions": [
    "思源黑体标题 + 思源宋体正文，经典中文排版组合",
    "思源黑体 + Roboto，适合中英混排的科技产品界面",
    "思源黑体 + 霞鹜文楷，现代与传统的对比搭配"
]
```

**配对原则**（告诉你的伙伴参考）：
- 衬线 + 无衬线 = 经典搭配（如 Playfair Display + Roboto）
- 同家族不同字重 = 统一感（如 思源黑体标题 + 思源黑体细体正文）
- 中文 + 英文配对 = 中英混排场景（如 思源黑体 + Inter）
- 展示体 + 正文体 = 海报/标题场景（如 Bebas Neue + Open Sans）
- 手写体 + 无衬线 = 温暖但不凌乱（如 Dancing Script + Lato）

---

### 任务 2：新增「字体对比」页面的前端布局

**文件**: `frontend/index.html` 和 `frontend/css/style.css`

在现有三个 Tab（拍照识字体、字体库、设计推荐）的基础上，新增第四个 Tab：**「字体对比」**。

**HTML 部分** — 在 `index.html` 中添加：

1. 在 `<nav class="tabs">` 里增加第 4 个按钮：
```html
<button class="tab" data-tab="compare">字体对比</button>
```

2. 在最后一个 `</main>` 后、`</div><!-- .app -->` 前添加新面板：
```html
<!-- ========== Tab 4: 字体对比 ========== -->
<main class="panel" id="panel-compare">
    <h2 class="compare-title">选择两个字体进行对比</h2>
    <div class="compare-selectors">
        <div class="compare-col">
            <label>字体 A</label>
            <select id="compare-font-a" class="compare-select">
                <option value="">选择字体...</option>
            </select>
        </div>
        <div class="compare-vs">VS</div>
        <div class="compare-col">
            <label>字体 B</label>
            <select id="compare-font-b" class="compare-select">
                <option value="">选择字体...</option>
            </select>
        </div>
    </div>
    <div class="compare-preview-area">
        <div class="compare-side" id="compare-preview-a">
            <div class="compare-sample-text">请先选择字体</div>
        </div>
        <div class="compare-side" id="compare-preview-b">
            <div class="compare-sample-text">请先选择字体</div>
        </div>
    </div>
    <div id="compare-details" class="compare-details hidden"></div>
</main>
```

**CSS 部分** — 在 `frontend/css/style.css` 的 `@media` 之前添加：

```css
/* ── Compare Tab ── */
.compare-title {
    text-align: center;
    margin-bottom: 24px;
    font-size: 1.3rem;
}
.compare-selectors {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 20px;
    margin-bottom: 32px;
}
.compare-col {
    flex: 1;
    max-width: 280px;
    display: flex;
    flex-direction: column;
    gap: 6px;
}
.compare-col label {
    font-size: .85rem;
    color: var(--text-secondary);
    font-weight: 500;
}
.compare-select {
    padding: 10px 14px;
    border-radius: var(--radius-sm);
    border: 1px solid var(--border);
    background: var(--surface);
    color: var(--text);
    font-size: .95rem;
    font-family: var(--font);
    cursor: pointer;
}
.compare-select:focus {
    outline: none;
    border-color: var(--accent);
}
.compare-vs {
    font-size: 1.5rem;
    font-weight: 700;
    color: var(--accent);
    padding-top: 20px;
}
.compare-preview-area {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 20px;
    margin-bottom: 24px;
}
.compare-side {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 24px;
    min-height: 200px;
}
.compare-sample-text {
    color: var(--text-secondary);
    font-size: 1.1rem;
    text-align: center;
    padding: 60px 20px;
}
.compare-details {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 20px;
}
.compare-detail-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 20px;
}
.compare-detail-card h4 {
    font-size: 1rem;
    margin-bottom: 12px;
    color: var(--accent);
}
.compare-row {
    display: flex;
    justify-content: space-between;
    padding: 6px 0;
    border-bottom: 1px solid var(--border);
    font-size: .88rem;
}
.compare-row:last-child { border-bottom: none; }
.compare-label { color: var(--text-secondary); }
.compare-value { color: var(--text); font-weight: 500; }
```

**注意**：
- 只负责 HTML 和 CSS 部分，JS 逻辑我来写
- 样式变量（`--surface`, `--accent` 等）已经定义好了，直接用即可
- 保持和现有暗色主题风格一致

---

### 任务 3：美化加载/等待状态的 UI

**文件**: `frontend/css/style.css`

当前识别等待界面比较简陋（只有一个旋转圆圈和文字）。请美化：

1. 添加一个**脉冲动画**效果，让等待体验更好：

在 CSS 中找到 `.spinner-lg`（如果没有就新建），添加以下样式：

```css
/* 识别中的脉冲动画 */
.recog-status {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 16px;
    padding: 40px 20px;
    text-align: center;
}

.spinner-lg {
    width: 48px;
    height: 48px;
    border: 3px solid var(--border);
    border-top: 3px solid var(--accent);
    border-radius: 50%;
    animation: spin 1s linear infinite;
}

@keyframes spin {
    to { transform: rotate(360deg); }
}

/* 脉冲光环 */
.recog-status::before {
    content: '';
    width: 80px;
    height: 80px;
    border-radius: 50%;
    background: var(--accent-soft);
    animation: pulse 2s ease-in-out infinite;
    position: absolute;
    z-index: -1;
}

@keyframes pulse {
    0%, 100% { transform: scale(1); opacity: 0.5; }
    50% { transform: scale(1.5); opacity: 0; }
}

/* 进度提示文字动画 */
.recog-status .hint {
    animation: fadeInOut 3s ease-in-out infinite;
}

@keyframes fadeInOut {
    0%, 100% { opacity: 0.5; }
    50% { opacity: 1; }
}
```

2. 给**识别结果卡片**添加入场动画：
```css
.font-result-item {
    animation: slideUp 0.3s ease-out;
    animation-fill-mode: both;
}
.font-result-item:nth-child(1) { animation-delay: 0.05s; }
.font-result-item:nth-child(2) { animation-delay: 0.15s; }
.font-result-item:nth-child(3) { animation-delay: 0.25s; }

@keyframes slideUp {
    from { opacity: 0; transform: translateY(16px); }
    to { opacity: 1; transform: translateY(0); }
}
```

3. 美化**科普卡片**的渐入效果：
```css
.kg-card {
    animation: fadeIn 0.4s ease-out;
}

@keyframes fadeIn {
    from { opacity: 0; }
    to { opacity: 1; }
}
```

---

## 环境和交付

### 运行环境

和上次一样：
```bash
cd font-tool
pip install -r requirements.txt
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

### 完成后发给我的文件

1. `workstream_b/data/seed_data.json` — 补充了配对建议的版本
2. `frontend/index.html` — 添加了字体对比 Tab 的版本
3. `frontend/css/style.css` — 包含对比页样式 + 动画美化的版本

### 测试方法

1. **字体配对** — 启动服务，去「字体库」Tab 点击任意字体，看科普卡片底部是否显示配对建议
2. **字体对比页面** — 看第四个 Tab「字体对比」的布局是否正确（两个下拉框 + 预览区 + 对比详情区）
3. **动画效果** — 上传图片识别，观察等待动画和结果卡片入场动画是否流畅

### 注意事项

- **不要修改** `frontend/js/app.js`，JS 逻辑我这边统一写
- **不要修改** `workstream_a/` 和 `workstream_b/` 下的 Python 文件
- `index.html` 中的缓存版本号不用改（如 `?v=9`），我合并时会统一更新
- CSS 新增内容请加在 `@media (max-width: 640px)` 之前
