# tax-calculator-lite

一款绿色、轻量、极速的 **税费与价款双向推导计算器**（提供 **Web 多模式单页版 v3.0** 与 **Windows 桌面版**）

- **当前版本**：Web `v3.0` / Desktop `v2.0`
- **作者 (Author)**：`jason-vr3`

---

## 📝 项目简介

在处理发票、填写税务台账、核对多份合同或进行商务报价时，经常需要在 **「价款（不含税）」「税款」「总价（含税）」「税率」** 之间反复双向换算与多组对比。

本工具摒弃繁琐的单向计算器操作，采用 **“输入即所得”** 的实时双向推导逻辑，并在 Web `v3.0` 中升级支持 **多组数据对比、三种视图模式自由切换、实时汇总合计以及纯前端原生 `.xlsx` Excel 导出**。

---

## ✨ 核心特性

### 🌐 Web 版 v3.0（[`web/index.html`](web/index.html)）
* **🔀 三大展示模式无缝切换（共享数据不丢失）**：
  * **🗂️ 卡片模式**：双列并排卡片展示，点击可无限往下新增计算卡片，6 套低饱和护眼底色自动轮换。
  * **☰ 横向模式（按行纵向对齐）**：每组数据占一行，各金额字段按列严格纵向对齐；左右完整收纳在一屏宽度内，超出屏幕行数向下滚动查看（表头自动吸顶）。
  * **☷ 纵向模式（按列横向对齐）**：每组数据占一列，左侧项目标题列固定悬停，右侧各列数据严格横向对齐；上下完整收纳在一屏高度内，超出列数支持鼠标滚轮或拖动向右平滑查看。
* **💴 默认实时显示人民币大写结果**：输入任意金额推导总价时，自动实时同步生成规范财务中文大写（支持负数与角分厘，也可手动输入独立转换金额或一键切换显示/隐藏）。
* **📊 多组实时合计 & 备注标记**：每组卡片/行/列均支持填写备注（如“专票A / 合同1”），顶部实时汇总所有组的不含税价款、税款与含税总价合计。
* **📥 原生 `.xlsx` Excel 导出（单 HTML 零外部依赖）**：纯前端二进制打包标准 OpenXML `.xlsx` 文件（无需联网、无外网 CDN 依赖），自带 **「横向明细台账」** 与 **「纵向多列对比」** 双工作表及 Excel 原生 `=SUM(...)` 求和公式。
* **📋 一键复制 / 粘贴**：所有金额栏均配独立「复制 / 粘贴」按钮，粘贴自动清洗 `¥`、`￥`、`元` 与空格。

### 🖥️ Windows 桌面版（[`tax_calculator-lite v2.0.py`](tax_calculator-lite%20v2.0.py)）
* **⚡ Decimal 财务级精度**：采用 `Decimal` 四舍五入（`ROUND_HALF_UP`），杜绝浮点误差。
* **🖱️ 免右键交互 & 内置双屏计算器**：输入框旁与快捷小键盘均提供一键复制/粘贴，内置安全四则运算小计算器，支持高分屏 DPI 自适应。

---

## 🚀 部署与更新指南

### 1. Cloudflare Pages 部署与更新步骤（推荐，自带全球 HTTPS）

> Cloudflare Pages 默认提供 `https://` 安全域名，浏览器首次点击「粘贴」按钮仅需点一次「允许」，之后即可永久免弹窗一键粘贴。

#### 方式 A：绑定 GitHub 仓库自动部署（推荐）
* **首次部署设置**：
  1. 登录 [Cloudflare Dashboard](https://dash.cloudflare.com/) -> 进入左侧 **`Workers & Pages`** -> 点击 **`Create`** -> 选择 **`Pages`** -> **`Connect to Git`**。
  2. 选择本仓库 `jason-vr3/tax-calculator-lite`。
  3. 构建配置填写如下：
     * **Framework preset（框架预设）**：`None`
     * **Build command（构建命令）**：留空
     * **Build output directory（构建输出目录）**：填写 `web`
  4. 点击 **`Save and Deploy`** 即可完成上线。
* **版本如何更新**：
  * **全自动更新**：只要将最新代码 `git push` 推送到 GitHub 的 `main` 分支，Cloudflare Pages 会在 **10~30 秒内自动拉取最新代码并完成重新部署**，无需任何手动操作！
  * 若更新后打开网页仍是旧版，按 **`Ctrl + F5`**（Mac 按 `Cmd + Shift + R`）强制刷新浏览器缓存即可。
  * 也可以在 Cloudflare 控制台 `Workers & Pages` -> 点击你的项目 -> **`Deployments`** 标签页查看最新一次部署状态。

#### 方式 B：Direct Upload（手动拖拽上传）更新步骤
如果你当初是通过手动上传网页文件创建的 Cloudflare Pages 项目，按以下步骤更新到 `v3.0`：
1. 从本仓库下载最新的 [`web/index.html`](web/index.html)（放入本地一个名为 `web` 的文件夹中，确保文件夹根目录直接是 `index.html`）。
2. 登录 [Cloudflare Dashboard](https://dash.cloudflare.com/) -> 左侧点击 **`Workers & Pages`**。
3. 点击进入你之前创建的 Pages 项目名称。
4. 点击页面右上角的 **`Create new deployment`（创建新部署）** 按钮。
5. 选择上传文件夹，将本地的 **`web` 文件夹** 拖入上传区域，点击 **`Save and Deploy`（保存并部署）**。
6. 等待几秒提示成功后，访问你的 Pages 域名并按 `Ctrl + F5` 刷新即可看到最新的 `v3.0` 页面。

#### 方式 C：使用 Wrangler CLI 命令行一键更新（可选）
```bash
npx wrangler pages deploy web --project-name=你的Pages项目名称
```

---

### 2. Nginx 静态服务器部署与更新步骤

[`web/index.html`](web/index.html) 为纯静态零依赖单文件，直接放入 Nginx 任意静态目录即可运行：

```nginx
server {
    listen 80;
    server_name your-domain-or-ip;

    location /tax/ {
        alias /usr/share/nginx/html/tax/;
        index index.html;
    }
}
```
* **Nginx 如何更新**：直接用新版 [`web/index.html`](web/index.html) 覆盖服务器上的 `/usr/share/nginx/html/tax/index.html` 文件即可（静态文件替换**无需重启 Nginx**），浏览器按 `Ctrl + F5` 刷新生效。

---

### 3. Windows 桌面版运行方式
* 进入项目的 [Releases](https://github.com/jason-vr3/tax-calculator-lite/releases) 页面下载最新 `.exe` 可执行文件，双击即用，无需安装 Python。
* 或使用 Python 3 直接运行源码：
  ```bash
  python "tax_calculator-lite v2.0.py"
  ```

---

<img width="640" height="400" alt="image" src="https://github.com/user-attachments/assets/2fa11f87-ed65-471d-8024-24be58652e12" />
