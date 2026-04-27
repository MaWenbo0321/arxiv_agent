import json
import uuid
import asyncio
from datetime import datetime
from pathlib import Path
from config import settings

try:
    from memu import MemoryService
    _MEMU_AVAILABLE = True
except ImportError:
    _MEMU_AVAILABLE = False


class MemUClient:
    """memU 记忆客户端，负责对话的持久化存储与检索"""

    def __init__(self, user_id: str = "default"):
        self.user_id = user_id
        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:6]
        self.conv_file = settings.MEM_CONV_DIR / f"{self.session_id}.json"
        self._messages: list[dict] = []

        if _MEMU_AVAILABLE:
            self._service = MemoryService(
                llm_profiles={
                    "default": {
                        "base_url": settings.OPENAI_API_BASE,
                        "api_key": settings.OPENAI_API_KEY,
                        "chat_model": settings.OPENAI_MODEL,
                        "embed_model": settings.EMBED_MODEL,
                    }
                },
                output_dir=str(settings.MEM_OUT_DIR),
            )
        else:
            self._service = None
            print("[MemU] memu-py 未安装，将使用本地 JSON 文件作为记忆存储")

    def add_message(self, role: str, content: str):
        """追加一条消息到当前会话"""
        self._messages.append({"role": role, "content": content})

    def _save_conv_file(self):
        """将当前对话写入 JSON 文件"""
        with open(self.conv_file, "w", encoding="utf-8") as f:
            json.dump(self._messages, f, ensure_ascii=False, indent=2)

    async def memorize(self):
        """将当前会话提交给 memU 提取长期记忆"""
        if not self._messages:
            return
        self._save_conv_file()

        if self._service is not None:
            await self._service.memorize(
                resource_url=str(self.conv_file),
                modality="conversation",
                user={"user_id": self.user_id},
            )

    async def retrieve(self, query: str) -> str:
        """检索与 query 相关的历史记忆，返回拼接好的字符串供注入 prompt"""
        if self._service is None:
            return self._fallback_retrieve(query)

        result = await self._service.retrieve(
            queries=[{"role": "user", "content": {"text": query}}],
            where={"user_id": self.user_id},
            method="rag",
        )

        items = result.get("items", []) if isinstance(result, dict) else []
        if not items:
            return ""
        lines = [f"- {item}" if isinstance(item, str) else f"- {item.get('content', '')}" for item in items]
        return "【历史记忆】\n" + "\n".join(lines)

    def _fallback_retrieve(self, query: str) -> str:
        """无 memU 时，从最近对话文件中检索（简单关键词匹配）"""
        conv_files = sorted(settings.MEM_CONV_DIR.glob("*.json"), reverse=True)[:5]
        matched = []
        for f in conv_files:
            try:
                msgs = json.loads(f.read_text(encoding="utf-8"))
                for m in msgs:
                    if any(kw in m.get("content", "") for kw in query.split()):
                        matched.append(m["content"][:200])
            except Exception:
                continue
        if not matched:
            return ""
        return "【历史记忆（本地）】\n" + "\n".join(f"- {m}" for m in matched[:5])
