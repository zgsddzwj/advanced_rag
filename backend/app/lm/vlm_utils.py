"""
VLM 客户端封装（Qwen-VL-Plus via 百炼）
用于图片语义理解，生成图片文本描述
"""
import threading
from typing import Optional
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage
from app.core.logger import logger
from app.utils.retry_utils import with_retry
from app.conf.settings import settings

_vlm_client: Optional[ChatOpenAI] = None
_vlm_client_lock = threading.Lock()


def get_vlm_client() -> ChatOpenAI:
    """获取 VLM 客户端单例（线程安全双检锁）"""
    global _vlm_client
    if _vlm_client is None:
        with _vlm_client_lock:
            if _vlm_client is None:
                _vlm_client = ChatOpenAI(
                    model=settings.vlm_model_name,
                    api_key=settings.dashscope_api_key,
                    base_url=settings.vlm_base_url,
                    temperature=0.1,
                )
                logger.info(f"VLM 客户端初始化成功: {settings.vlm_model_name}")
    return _vlm_client


@with_retry(max_retries=2, base_delay=1.0)
def describe_image(image_url: str) -> str:
    """
    调用 VLM 对图片进行语义描述
    :param image_url: 图片 URL（MinIO URL 或本地路径）
    :return: 图片的文本描述
    """
    vlm = get_vlm_client()

    message = HumanMessage(content=[
        {"type": "text", "text": "请详细描述这张图片的内容，包括设备名称、外观、结构、按钮位置等关键信息。用一句话概括。"},
        {"type": "image_url", "image_url": {"url": image_url}},
    ])

    response = vlm.invoke([message])
    content = getattr(response, "content", "") or ""
    logger.info(f"VLM 图片描述完成: {content[:50]}...")
    return content
