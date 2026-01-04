# 日本本土涉华新闻（每小时更新）— 零服务器版

这是一个**完全免费**、**不需要你自己买服务器**的网站方案：
- 每小时从日本区 Google News RSS 拉取“涉华”标题
- 自动把标题翻译成中文（离线翻译，免费）
- 生成 `data/news.json`
- GitHub Pages 自动发布成网站

> 注意：本项目仅展示**标题/来源/链接**，不抓取全文，尽量降低版权风险。

---

## 你需要准备什么（适合完全零编程经验）

### 必备
1. 一个 GitHub 账号（免费）
2. 一台能上网的电脑 + 浏览器（Chrome/Edge 都行）

### 可选（不装也能做）
- VS Code（文本编辑器，写字更舒服）
- Git（命令行工具；如果你只用 GitHub 网页编辑，可不装）
- Python（仅用于你想在本地测试时；不测试可不装）

---

## 最快上手：只用浏览器完成

### 第 1 步：创建你的仓库
1. 登录 GitHub
2. 点右上角 `+` → `New repository`
3. 仓库名随意，比如 `jp-china-news`
4. 选择 `Public`（公开仓库更容易免费用 Pages/Actions）
5. Create repository

### 第 2 步：把本项目文件上传到仓库
方法 A（最简单）：在仓库页面点 `Add file` → `Upload files`，把本项目所有文件拖进去，Commit。

### 第 3 步：开启 GitHub Pages
仓库 → `Settings` → `Pages`
- `Build and deployment` → Source 选 `Deploy from a branch`
- Branch 选 `main`，folder 选 `/ (root)`，Save
稍等几分钟，Pages 会给你一个网址。

### 第 4 步：允许 Actions 写回仓库
仓库 → `Settings` → `Actions` → `General`
- `Workflow permissions` 选择 **Read and write permissions**，Save

### 第 5 步：手动跑一次（验证成功）
仓库 → `Actions` → `hourly-fetch`
- 点 `Run workflow`
- 运行结束后，仓库里会出现 `data/news.json`
- 打开你的 Pages 网址即可看到页面

---

## 如何改“分类关键词”（不懂编程也能改）
打开：`scripts/fetch_translate.py`

你只需要改这两块：
- `CHINA_KEYWORDS`：决定“是不是涉华”
- `TOPIC_RULES`：决定“政治外交 / 经济产业 / 科技 / 社会治安”等分类命中规则

改完 commit，下一次自动更新就会生效。

---

## 常见问题

### 1) 为什么更新时间不是整点（日本时间）？
GitHub Actions 的 `schedule cron` 使用 **UTC** 时间。日本时间是 UTC+9，所以看起来会有偏移，但依然是“每小时一次”。

### 2) 翻译结果偶尔不理想？
离线模型效果不如商业大模型，但免费、稳定、无 Key。
你也可以把中文标题仅作为参考，保留日文原标题方便核对。

### 3) 网站可以加域名吗？
可以。Pages 支持自定义域名（需要你有域名并做 DNS 设置）。

---

祝你玩得开心！
