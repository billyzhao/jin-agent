# Jin Agent

“玑哥 · 数字分身”是一个轻量级 AI 对话网页。后端仅使用 Python
标准库，将 `system_prompt.md` 作为系统提示词，并调用 DeepSeek Chat
Completions API。

## 文件说明

- `app_compat.py`：HTTP 服务及 DeepSeek API 调用
- `index.html`：单页聊天界面
- `system_prompt.md`：数字分身系统提示词

## 本地运行

需要 Python 3.6 或更高版本。

PowerShell：

```powershell
$env:DEEPSEEK_API_KEY = "你的 DeepSeek API Key"
python .\app_compat.py
```

可选配置：

```powershell
$env:DEEPSEEK_MODEL = "deepseek-chat"
$env:PORT = "9002"
```

启动后访问：

```text
http://127.0.0.1:9002/
```

## 安全提示

- 不要把 API Key 写入源码或提交到 Git。
- 公网部署前请增加访问鉴权、限流和 HTTPS。
- 建议让应用仅监听回环地址，并通过 Nginx 等反向代理对外提供服务。

