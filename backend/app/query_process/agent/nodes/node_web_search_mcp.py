"""
网络搜索节点（节点4）
调用百炼 MCP 进行联网搜索，获取互联网实时信息
"""
import sys
from typing import List, Dict, Any

from app.query_process.agent.state import QueryGraphState
from app.core.logger import logger
from app.lm.web_search_utils import web_search
from app.core.app_caches import web_search_cache
from app.query_process.agent.retrieval_config import get_retrieval_config
from app.utils.task_utils import add_running_task, add_done_task
from app.utils.thinking_utils import push_thinking_start


def node_web_search_mcp(state: QueryGraphState) -> QueryGraphState:
    """网络搜索节点：调用百炼 MCP 联网搜索"""
    func_name = sys._getframe().f_code.co_name
    logger.info(f">>> 执行节点: {func_name}")
    is_stream = state.get("is_stream", False)
    add_running_task(state["task_id"], func_name, is_stream)
    push_thinking_start(state["task_id"], func_name, is_stream)

    try:
        query = state.get("rewritten_query") or state.get("query", "")
        if not query:
            logger.warning("查询文本为空，跳过网络搜索")
            state["web_search_docs"] = []
            return state

        # 调用百炼 MCP 网络搜索（结果数按请求配置；命中缓存免外部调用，空结果不缓存）
        config = get_retrieval_config(state)
        cache_key = f"{query}::{config.web_search_count}"
        docs = web_search_cache.get(cache_key)
        if docs is None:
            docs = web_search(query, count=config.web_search_count)
            if docs:
                web_search_cache.set(cache_key, docs)

        # 规范化结果格式，与向量检索结果统一
        normalized_docs = _normalize_web_results(docs)
        state["web_search_docs"] = normalized_docs

        logger.info(f"网络搜索完成: 返回 {len(normalized_docs)} 条结果")

    except Exception as e:
        logger.error(f"网络搜索失败: {str(e)}", exc_info=True)
        state["web_search_docs"] = []
    finally:
        add_done_task(state["task_id"], func_name, is_stream)

    return state


def _normalize_web_results(docs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """将网络搜索结果规范化为统一格式"""
    normalized = []
    total = len(docs)
    for idx, doc in enumerate(docs):
        item = {
            "chunk_id": f"web_{idx}",
            "content": doc.get("content", ""),
            "title": doc.get("title", ""),
            "parent_title": "",
            "part": 0,
            "file_title": doc.get("title", ""),
            "item_name": "",
            "url": doc.get("url", ""),
            "score": 1.0 - idx / total if total else 0.0,
            "source": "web",
        }
        normalized.append(item)

    return normalized
