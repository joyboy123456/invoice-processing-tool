# DeepSeek OCR 工具

该项目提供基于 Streamlit 的界面，用于调用 DeepSeek OCR 接口完成票据等文档的 OCR 识别。支持图片、PDF（含多页），并内置超时重试、速率限制、错误提示以及按页展示结果。

## 功能特性

- 🔒 读取本地或 Streamlit 输入的 DeepSeek OCR API Key 与 Endpoint 配置
- 📄 支持上传 PNG/JPG/JPEG/PDF 文件，多页 PDF 自动处理
- 🔁 超时、5xx 错误自动指数退避重试（最多 3 次）
- 🚦 简易速率限制（最小请求间隔）避免触发服务限流
- 🧩 统一文本标准化：按页拼接显示，同时保留原始响应
- 🧪 Streamlit 中提供“一键配置校验”按钮，快速验证 API Key 与 Endpoint 是否可用
- ♻️ 失败文件可单独重试，避免整批重跑

## 快速开始

### 1. 准备运行环境

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. 获取 DeepSeek OCR API Key

1. 访问 [DeepSeek 平台](https://platform.deepseek.com/)
2. 登录后在控制台创建或复制 OCR 接口的 API Key
3. 记录 API Endpoint（示例：`https://api.deepseek.com/v1/ocr`）

### 3. 配置环境变量（可选）

可复制 `.env.example` 为 `.env`，或直接在 shell 中导出变量：

```bash
export DEEPSEEK_API_KEY="your-api-key"
export DEEPSEEK_OCR_ENDPOINT="https://api.deepseek.com/v1/ocr"
```

这些配置也可以在 Streamlit 侧边栏输入覆盖。

### 4. 启动 Streamlit 应用

```bash
streamlit run app.py
```

打开浏览器访问提示的本地地址，上传 5-10 张票据或 PDF，即可发起 OCR。

### 5. 使用命令行工具（可选）

也可以通过命令行直接处理文件：

```bash
python example_cli.py receipt1.pdf receipt2.jpg
```

## 使用说明

1. 侧边栏输入（或自动读取） DeepSeek OCR 配置
2. 点击“测试配置连接”按钮，验证是否能连通 DeepSeek API
3. 上传待识别文档，点击“开始 OCR 识别”
4. 识别成功的文档会展示完整文本及分页内容，失败的文件可点击“重试”单独重新识别

## 单元测试

项目使用 `pytest`，覆盖以下关键场景：

- 缺失配置参数（API Key / Endpoint）
- 请求超时触发重试逻辑
- DeepSeek 返回的 JSON 结构异常

运行测试：

```bash
pytest
```

## 注意事项

- 若需要处理大量文档，可在侧边栏调节“速率限制”控制请求节奏
- 建议在非生产环境先用少量样例文档确认识别效果
- 当 DeepSeek 返回异常结构时，系统会保留页级占位符，便于后续排查
