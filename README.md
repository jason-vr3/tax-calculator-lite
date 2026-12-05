# tax-calculator-lite
一款绿色、轻量、极速的 Windows 税费与价款双向推导计算器


# 税费及价款实时计算工具 (Tax & Price Calculator)

一款专为财务填表、商务报价以及日常计算设计的轻量级桌面工具。

## 📝 项目简介

在处理发票、填写税务表格或进行商务报价时，我们经常需要在“价款（不含税）”、“税款”、“总价（含税）”和“税率”之间进行反复换算。
本工具摒弃了繁琐的单向计算器操作，采用**“输入即所得”**的动态推导逻辑。

## ✨ 核心特性

* **⚡ 实时双向推导**：基于输入队列，智能判断最后修改的两个参数并自动计算；采用 `Decimal` 财务四舍五入，杜绝浮点精度误差。
* **📋 便捷一键复制/粘贴**：每个输入框旁及小键盘底部均集成「复制 / 粘贴」按钮，无需右键即可一键操作；粘贴自动清理 `¥`/`￥`/元/空格。
* **🔢 强制千分位排版 & 财务大写**：专为财务场景优化，支持一键填入总价转人民币中文大写（支持负数与角分厘）。
* **🧮 内置“双屏”计算器**：内置安全四则运算计算器，支持算式轨迹与一键复制结果。
* **🌐 纯静态单文件网页版 (`web/index.html`)**：零外部依赖，一屏紧凑排版，直接放入 Nginx 即可部署使用（支持桌面与手机端）。

## 🚀 快速使用

### 1. Windows 桌面版
* 进入项目的 [Releases](#) 页面，下载最新的 `.exe` 可执行文件，双击直接运行。
* 或使用 Python 3 直接运行源码：
  ```bash
  python "tax_calculator-lite v2.0.py"
  ```

### 2. 网页版（Nginx 静态部署）
直接将 [`web/index.html`](web/index.html) 放入 Nginx 静态目录即可运行：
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
> 提示：建议为 Nginx 配置 HTTPS，浏览器首次点击「粘贴」授权一次后即可长期免弹窗一键粘贴（`Ctrl+V` 与「复制」按钮在 HTTP/HTTPS 下均免授权直接使用）。


<img width="640" height="400" alt="image" src="https://github.com/user-attachments/assets/2fa11f87-ed65-471d-8024-24be58652e12" />


