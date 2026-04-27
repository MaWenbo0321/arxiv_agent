import asyncio
from memory import MemUClient
from agent import build_agent


async def main():
    print("=== arXivHelper Agent ===")
    print("输入论文检索需求，输入 'exit' 退出\n")

    mem = MemUClient(user_id="default")
    chat_history = []

    while True:
        user_input = input("你: ").strip()
        if not user_input:
            continue
        if user_input.lower() in ("exit", "quit", "退出"):
            # 退出前提交记忆
            await mem.memorize()
            print("已保存对话记忆，再见！")
            break

        # 检索历史记忆，注入 system prompt
        memory_context = await mem.retrieve(user_input)
        agent = build_agent(memory_context=memory_context)

        # 记录用户消息
        mem.add_message("user", user_input)

        try:
            result = agent.invoke({
                "input": user_input,
                "chat_history": chat_history,
            })
            answer = result["output"]
        except Exception as e:
            answer = f"[错误] {e}"

        print(f"\nAgent: {answer}\n")

        # 记录 AI 回复并更新对话历史
        mem.add_message("assistant", answer)
        chat_history.append(("human", user_input))
        chat_history.append(("ai", answer))

        # 异步提交记忆（不阻塞下一轮输入）
        asyncio.create_task(mem.memorize())


if __name__ == "__main__":
    asyncio.run(main())
