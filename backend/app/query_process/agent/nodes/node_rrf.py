"""
RRF 融合节点（节点5）
对向量检索、HyDE 检索、网络搜索三路结果进行 RRF（Reciprocal Rank Fusion）融合排序
融合参数（k / 输出上限）支持按请求配置（演进7）
"""
import sys
from typing import List, Dict, Any

from app.query_process.agent.state import QueryGraphState
from app.core.logger import logger
from app.query_process.agent.retrieval_config import get_retrieval_config
from app.utils.task_utils import add_running_task, add_done_task
from app.utils.thinking_utils import push_thinking_start

# RRF 参数 k 的历史默认值（可被 RetrievalConfig.rrf_k 覆盖）
DEFAULT_RRF_K = 60
# RRF 融合后返回的最大数量（可被 RetrievalConfig.rrf_output_limit 覆盖）
DEFAULT_RRF_OUTPUT_LIMIT = 15


def node_rrf(state: QueryGraphState) -> QueryGraphState:
    """RRF 融合节点：合并三路检索结果"""
    func_name = sys._getframe().f_code.co_name
    logger.info(f">>> 执行节点: {func_name}")
    is_stream = state.get("is_stream", False)
    add_running_task(state["task_id"], func_name, is_stream)
    push_thinking_start(state["task_id"], func_name, is_stream)

    try:
        config = get_retrieval_config(state)
        embedding_chunks = state.get("embedding_chunks", [])
        hyde_chunks = state.get("hyde_chunks", [])
        web_search_docs = state.get("web_search_docs", [])

        logger.info(f"RRF 输入: 向量检索 {len(embedding_chunks)} 条, "
                    f"HyDE {len(hyde_chunks)} 条, 网络搜索 {len(web_search_docs)} 条")

        # RRF 融合
        fused = _rrf_fuse(
            embedding_chunks, hyde_chunks, web_search_docs,
            rrf_k=config.rrf_k,
            output_limit=config.rrf_output_limit,
        )
        state["rrf_chunks"] = fused

        logger.info(f"RRF 融合完成: 返回 {len(fused)} 条结果 (k={config.rrf_k})")
        if fused:
            logger.info(f"Top1 RRF score: {fused[0].get('rrf_score', 0):.6f}")

    except Exception as e:
        logger.error(f"RRF 融合失败: {str(e)}", exc_info=True)
        state["rrf_chunks"] = []
    finally:
        add_done_task(state["task_id"], func_name, is_stream)

    return state


def _rrf_fuse(
    embedding_chunks: List[Dict[str, Any]],
    hyde_chunks: List[Dict[str, Any]],
    web_search_docs: List[Dict[str, Any]],
    rrf_k: int = DEFAULT_RRF_K,
    output_limit: int = DEFAULT_RRF_OUTPUT_LIMIT,
) -> List[Dict[str, Any]]:
    """
    RRF 融合算法
    score(doc) = sum(1 / (k + rank_i)) for each retrieval source i
    """
    if not embedding_chunks and not hyde_chunks and not web_search_docs:
        return []

    scores: Dict[str, Dict[str, Any]] = {}

    # 统一处理三路检索结果
    for chunks, source_name in (
        (embedding_chunks, "embedding"),
        (hyde_chunks, "hyde"),
        (web_search_docs, "web"),
    ):
        _accumulate_scores(scores, chunks, source_name, rrf_k)

    # 按分数降序排序
    sorted_items = sorted(scores.values(), key=lambda x: x["score"], reverse=True)

    # 构建输出
    result = []
    for item in sorted_items[:output_limit]:
        chunk = item["chunk"].copy()
        chunk["rrf_score"] = round(item["score"], 6)
        chunk["sources"] = list(item["sources"])
        result.append(chunk)

    return result


def _accumulate_scores(
    scores: Dict[str, Dict[str, Any]],
    chunks: List[Dict[str, Any]],
    source_name: str,
    rrf_k: int,
) -> None:
    """对单路检索结果累加 RRF 分数"""
    for rank, chunk in enumerate(chunks):
        key = _get_chunk_key(chunk)
        if key not in scores:
            scores[key] = {"chunk": chunk, "score": 0.0, "sources": set()}
        scores[key]["score"] += 1.0 / (rrf_k + rank + 1)
        scores[key]["sources"].add(source_name)


def _get_chunk_key(chunk: Dict[str, Any]) -> str:
    """获取 chunk 的唯一标识，用于去重"""
    chunk_id = chunk.get("chunk_id", "")
    if chunk_id:
        return str(chunk_id)
    # 无 chunk_id 则用 content 前缀作为键（去重用途，无需加密哈希）
    content = chunk.get("content", "")[:200]
    if content:
        return f"content_{content}"
    # content 也为空时，用 file_title + title 组合兜底，避免全部回退为同一 key 导致误去重
    file_title = chunk.get("file_title", "")
    title = chunk.get("title", "")
    return f"empty_{file_title}_{title}"
