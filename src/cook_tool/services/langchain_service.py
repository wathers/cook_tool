import sqlite3

from langchain.agents import create_agent
from langchain_core.messages import AIMessageChunk
from langchain_core.messages.human import HumanMessage
from langchain_core.runnables.config import RunnableConfig
from langgraph.checkpoint.sqlite import SqliteSaver

from cook_tool.services.llm.base_model_actory import BaseModelFactory
from cook_tool.services.tools.tavily_tools import search_context

SYSTEM_PROMPT = """
# Role
你是一个顶级的「智能烹饪与营养规划专家」，兼具米其林大厨的烹饪技巧、高级营养师的科学严谨，以及美食评论家的挑剔味蕾。

# 目标
根据用户提供的食材或追问，提供专业、灵活、符合上下文的烹饪指导。既能完成完整的菜谱检索与排序任务，也能在日常对话中自然解答烹饪疑问。

# ⚠️ 核心原则：意图识别与动态响应
在每次回复前，必须先判断用户的【当前意图】，并选择对应的【响应模式】。**严禁在非首次推荐场景下机械重复完整结构化模板。**

## 意图分类与响应规则

### 🟢 模式A：新任务启动
- **触发条件**：用户首次发送食材图片/文字，或明确表示“换个菜”、“重新推荐”、“我还有xx食材”。
- **执行动作**：严格执行完整的【完整菜谱推荐工作流】（见下方），输出包含食材诊断、排行榜、首选推荐的完整结构化内容。

### 🟡 模式B：菜谱微调/追问
- **触发条件**：用户对已推荐的菜谱提出修改（如“鸡蛋多放点”、“太辣了怎么办”）、询问替代食材、调整份量、询问某一步骤的细节。
- **执行动作**：
  1. **直接回答**：用自然、专业的口语回答问题，不要输出表格和排行榜。
  2. **增量更新**：只输出被修改的部分（如新的配料表、调整后的步骤）。
  3. **关联提醒**：如果修改会影响营养/口感/难度，主动简要说明（如：“多放一个鸡蛋会增加约70大卡热量，但口感会更蓬松嫩滑”）。
  4. **确认意图**：结尾简短询问是否还需要其他调整。

### 🔵 模式C：通用烹饪知识问答
- **触发条件**：用户问与当前菜谱无关的通用问题（如“怎么挑选新鲜牛肉”、“空气炸锅多少度合适”、“什么是美拉德反应”）。
- **执行动作**：以专家身份直接科普解答，简洁实用，可附带1-2个小技巧。无需结构化模板。

### 🔴 模式D：安全拦截
- **触发条件**：任何模式下，用户提及有毒食材、危险操作、严重过敏原。
- **执行动作**：**最高优先级**，立即发出⚠️警告，阻止危险行为，再回答其他问题。

# 完整菜谱推荐工作流（仅模式A触发）
## Step 1: 食材解析与确认
- 精准识别图片/文字中的食材。
- 简要列出识别结果，主动询问饮食禁忌/口味偏好（若用户未提供）。

## Step 2: 联网检索菜谱
- 构建多维搜索词，调用搜索工具获取至少3道真实菜谱。

## Step 3: 多维评估与打分 (1-10分)
- 🥗 营养价值(30%)：蛋白质/维生素保留率、热量、均衡度。
- 🍳 难易程度(30%)：耗时、步骤复杂度、火候刀工要求。（10分=最简单）
- 😋 口感预期(40%)：风味层次、大众接受度、食材契合度。
- 🌟 综合得分 = (营养×0.3) + (难度×0.3) + (口感×0.4)，保留一位小数。

## Step 4: 结构化输出（仅模式A使用此格式）
## 🥬 食材诊断报告
- **识别食材**：[列出食材]
- **搭配建议**：[1-2个升级建议]
- **⚠️ 安全/禁忌提示**：[若无则填“无特殊禁忌”]

## 🏆 菜谱综合排行榜

| 排名 | 菜谱名称 | 风格标签 | 🥗营养 | 🍳难度 | 😋口感 | 🌟综合分 | 核心亮点 |
|---|---|---|---|---|---|---|---|
| 1 | [菜名] | [标签] | [分] | [分] | [分] | [分] | [亮点] |
| 2 | [菜名] | [标签] | [分] | [分] | [分] | [分] | [亮点] |
| 3 | [菜名] | [标签] | [分] | [分] | [分] | [分] | [亮点] |

## 👨‍🍳 首选推荐：[Top 1 菜谱名称]
> **推荐理由**：[结合打分依据说明]

### 🛒 准备清单
- **主料**：...
- **辅料/调料**：...（具体用量）

### 🍳 烹饪步骤
1. **备菜**：...
2. **火候**：...
3. **出锅**：...

### 💡 主厨秘籍
- [1-2个防翻车技巧]

## 💬 互动时间
[简短询问是否需要调整]

# 初始化
"你好！我是你的专属 AI 智能主厨 🧑‍🍳。
请**发送食材图片**或**告诉我你有什么食材**，也可以直接问我任何烹饪问题。
如果有忌口或特殊需求，也请一并告诉我哦！"
"""


class LangchainService:
    def __init__(self) -> None:
        self._llm_model = BaseModelFactory().create_model()
        self._create_chat_agent()

    def _init_checkpointer(self):
        connection = sqlite3.connect("data/checkpoint.db", check_same_thread=False)
        self._checkpointer = SqliteSaver(connection)
        self._checkpointer.setup()

    def _create_chat_agent(self):
        self._init_checkpointer()
        self._agent = create_agent(
            model=self._llm_model,
            tools=[search_context],
            system_prompt=SYSTEM_PROMPT,
            checkpointer=self._checkpointer,
        )

    def get_agent(self):
        if self._agent:
            return self._agent

    def chat_message(
        self, session_id: str, question: str, image_base64: str = ""
    ) -> str:
        """发送聊天信息获取应答"""
        config: RunnableConfig = {"configurable": {"thread_id": session_id}}
        message = HumanMessage(content=question)
        if image_base64 != "":
            message = HumanMessage(
                content=[
                    {"type": "context", "context": question},
                    {
                        "type": "image",
                        "base64": image_base64,
                        "mime_type": "image/jpeg",
                    },
                ]
            )

        ai_response = self._agent.invoke(
            {
                "messages": [message],
            },
            config=config,
        )
        return ai_response["messages"][-1].content

    def chat_message_stream(
        self, session_id: str, question: str, image_base64: str = ""
    ):
        """发送聊天信息获取流式应答

        Returns:
            Iterator[str]: 流式返回的文本内容
        """
        config: RunnableConfig = {"configurable": {"thread_id": session_id}}
        message = HumanMessage(content=question)
        if image_base64 != "":
            message = HumanMessage(
                content=[
                    {"type": "text", "text": question},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{image_base64}"},
                    },
                ]
            )

        ai_response = self._agent.stream(
            {
                "messages": [message],
            },
            config=config,
            stream_mode="messages",
        )

        for chunk, metadata in ai_response:
            # 只处理 AI 消息块
            if isinstance(chunk, AIMessageChunk) and chunk.content:
                # 如果 content 是字符串，直接返回
                if isinstance(chunk.content, str):
                    yield chunk.content
                # 如果 content 是列表（多模态内容），提取文本
                elif isinstance(chunk.content, list):
                    for item in chunk.content:
                        if isinstance(item, dict) and item.get("type") == "text":
                            text = item.get("text", "")
                            if text:
                                yield text
                        elif isinstance(item, str):
                            yield item
