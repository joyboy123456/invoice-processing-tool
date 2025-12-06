import logging
import sys
from io import BytesIO

import streamlit as st

from config import DeepSeekConfig
from ocr.deepseek import (
    DeepSeekConfigurationError,
    DeepSeekError,
    DeepSeekOCRClient,
    DeepSeekRequestError,
    DeepSeekResponseError,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)

st.set_page_config(page_title="DeepSeek OCR", page_icon="🔍", layout="wide")


def init_session_state():
    if "deepseek_config" not in st.session_state:
        config = DeepSeekConfig()
        st.session_state.deepseek_config = config
        st.session_state.api_key_input = config.api_key or ""
        st.session_state.endpoint_input = config.endpoint or ""
        st.session_state.timeout_input = config.timeout
        st.session_state.max_retries_input = config.max_retries
        st.session_state.rate_limit_input = config.rate_limit_per_second
        st.session_state.ocr_client = DeepSeekOCRClient(config)
    else:
        if "api_key_input" not in st.session_state:
            st.session_state.api_key_input = st.session_state.deepseek_config.api_key or ""
        if "endpoint_input" not in st.session_state:
            st.session_state.endpoint_input = st.session_state.deepseek_config.endpoint or ""
        if "timeout_input" not in st.session_state:
            st.session_state.timeout_input = st.session_state.deepseek_config.timeout
        if "max_retries_input" not in st.session_state:
            st.session_state.max_retries_input = st.session_state.deepseek_config.max_retries
        if "rate_limit_input" not in st.session_state:
            st.session_state.rate_limit_input = st.session_state.deepseek_config.rate_limit_per_second
        if "ocr_client" not in st.session_state or st.session_state.ocr_client is None:
            st.session_state.ocr_client = DeepSeekOCRClient(st.session_state.deepseek_config)
    if "results" not in st.session_state:
        st.session_state.results = {}
    if "failed_files" not in st.session_state:
        st.session_state.failed_files = {}


def update_client():
    config = DeepSeekConfig(
        api_key=st.session_state.api_key_input,
        endpoint=st.session_state.endpoint_input,
        timeout=st.session_state.timeout_input,
        max_retries=st.session_state.max_retries_input,
        rate_limit_per_second=st.session_state.rate_limit_input,
    )
    st.session_state.deepseek_config = config
    st.session_state.ocr_client = DeepSeekOCRClient(config)


def validate_configuration():
    if st.session_state.ocr_client is None:
        st.error("请先配置 DeepSeek OCR 设置")
        return
    try:
        ok, message = st.session_state.ocr_client.validate_connection()
        if ok:
            st.success(f"✅ 配置校验成功: {message}")
        else:
            st.error(f"❌ 配置校验失败: {message}")
    except DeepSeekConfigurationError as exc:
        st.error(f"❌ 配置错误: {exc}")
    except Exception as exc:
        st.error(f"❌ 校验异常: {exc}")


def retry_single_file(filename: str):
    if filename not in st.session_state.failed_files:
        st.warning(f"文件 {filename} 不在失败列表中")
        return

    file_info = st.session_state.failed_files[filename]
    file_bytes = file_info["bytes"]
    mime_type = file_info["mime_type"]

    try:
        with st.spinner(f"重试 OCR: {filename}..."):
            result = st.session_state.ocr_client.extract_text(
                BytesIO(file_bytes),
                filename=filename,
                mime_type=mime_type,
            )
            st.session_state.results[filename] = result
            del st.session_state.failed_files[filename]
            st.success(f"✅ {filename} 重试成功")
            st.rerun()
    except DeepSeekError as exc:
        st.error(f"❌ {filename} 重试失败: {exc}")


def main():
    init_session_state()

    st.title("🔍 DeepSeek OCR 文档识别")
    st.markdown("支持 PDF、图片文档的 OCR 文字识别")

    with st.sidebar:
        st.header("⚙️ DeepSeek OCR 配置")

        api_key = st.text_input(
            "API Key",
            value=st.session_state.deepseek_config.api_key or "",
            type="password",
            key="api_key_input",
            on_change=update_client,
            help="从 https://platform.deepseek.com/ 获取 API Key",
        )

        endpoint = st.text_input(
            "API Endpoint",
            value=st.session_state.deepseek_config.endpoint or "",
            key="endpoint_input",
            on_change=update_client,
            help="DeepSeek OCR API 端点地址",
        )

        timeout = st.number_input(
            "请求超时 (秒)",
            min_value=5,
            max_value=300,
            value=st.session_state.deepseek_config.timeout,
            key="timeout_input",
            on_change=update_client,
        )

        max_retries = st.number_input(
            "最大重试次数",
            min_value=1,
            max_value=10,
            value=st.session_state.deepseek_config.max_retries,
            key="max_retries_input",
            on_change=update_client,
        )

        rate_limit = st.number_input(
            "速率限制 (请求/秒)",
            min_value=0.1,
            max_value=100.0,
            value=st.session_state.deepseek_config.rate_limit_per_second,
            step=0.1,
            key="rate_limit_input",
            on_change=update_client,
            help="控制每秒最多发送多少请求",
        )

        st.divider()

        if st.button("🔍 测试配置连接", use_container_width=True):
            validate_configuration()

        st.divider()

        if st.button("🗑️ 清空结果", use_container_width=True):
            st.session_state.results = {}
            st.session_state.failed_files = {}
            st.rerun()

    tab1, tab2 = st.tabs(["📄 上传文档", "📊 OCR 结果"])

    with tab1:
        st.subheader("上传文档进行 OCR 识别")
        uploaded_files = st.file_uploader(
            "选择文档 (支持 PDF, PNG, JPG, JPEG)",
            type=["pdf", "png", "jpg", "jpeg"],
            accept_multiple_files=True,
        )

        if uploaded_files and st.button("🚀 开始 OCR 识别", use_container_width=True):
            if st.session_state.ocr_client is None:
                st.error("❌ 请先在侧边栏配置 DeepSeek OCR 设置")
            else:
                progress_bar = st.progress(0)
                status_text = st.empty()

                for idx, uploaded_file in enumerate(uploaded_files):
                    filename = uploaded_file.name
                    status_text.text(f"正在处理: {filename} ({idx + 1}/{len(uploaded_files)})")

                    if filename in st.session_state.results:
                        st.info(f"⏭️ {filename} 已处理，跳过")
                        continue

                    try:
                        file_bytes = uploaded_file.read()
                        result = st.session_state.ocr_client.extract_text(
                            BytesIO(file_bytes),
                            filename=filename,
                            mime_type=uploaded_file.type,
                        )
                        st.session_state.results[filename] = result
                        st.success(f"✅ {filename} OCR 完成")

                        if filename in st.session_state.failed_files:
                            del st.session_state.failed_files[filename]

                    except DeepSeekConfigurationError as exc:
                        st.error(f"❌ {filename} 配置错误: {exc}")
                        st.session_state.failed_files[filename] = {
                            "error": str(exc),
                            "bytes": file_bytes,
                            "mime_type": uploaded_file.type,
                        }
                    except DeepSeekRequestError as exc:
                        st.error(f"❌ {filename} 请求失败: {exc}")
                        st.session_state.failed_files[filename] = {
                            "error": str(exc),
                            "bytes": file_bytes,
                            "mime_type": uploaded_file.type,
                        }
                    except DeepSeekResponseError as exc:
                        st.error(f"❌ {filename} 响应解析失败: {exc}")
                        st.session_state.failed_files[filename] = {
                            "error": str(exc),
                            "bytes": file_bytes,
                            "mime_type": uploaded_file.type,
                        }
                    except DeepSeekError as exc:
                        st.error(f"❌ {filename} OCR 错误: {exc}")
                        st.session_state.failed_files[filename] = {
                            "error": str(exc),
                            "bytes": file_bytes,
                            "mime_type": uploaded_file.type,
                        }
                    except Exception as exc:
                        logger.exception("Unexpected error during OCR for %s", filename)
                        st.error(f"❌ {filename} 未知错误: {exc}")
                        st.session_state.failed_files[filename] = {
                            "error": str(exc),
                            "bytes": file_bytes,
                            "mime_type": uploaded_file.type,
                        }

                    progress_bar.progress((idx + 1) / len(uploaded_files))

                status_text.text("✅ 所有文档处理完成")

        if st.session_state.failed_files:
            st.divider()
            st.subheader("❌ 失败的文档")
            for filename, info in st.session_state.failed_files.items():
                col1, col2 = st.columns([3, 1])
                with col1:
                    st.error(f"{filename}: {info['error']}")
                with col2:
                    if st.button("🔄 重试", key=f"retry_{filename}"):
                        retry_single_file(filename)

    with tab2:
        st.subheader("OCR 识别结果")

        if not st.session_state.results:
            st.info("暂无 OCR 结果，请先上传文档进行识别")
        else:
            for filename, result in st.session_state.results.items():
                with st.expander(f"📄 {filename} ({len(result.pages)} 页)", expanded=False):
                    st.markdown("**完整文本：**")
                    st.text_area(
                        f"text_{filename}",
                        value=result.full_text,
                        height=300,
                        label_visibility="collapsed",
                    )

                    st.markdown("**按页浏览：**")
                    for i, page_text in enumerate(result.pages, start=1):
                        with st.expander(f"第 {i} 页", expanded=False):
                            st.text(page_text)

                    with st.expander("🔍 原始响应", expanded=False):
                        st.json(result.raw_response)


if __name__ == "__main__":
    main()
