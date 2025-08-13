"""
统一的推理模型客户端
支持多种推理模型的统一接口
"""

import asyncio
import json
from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass
from enum import Enum
import openai
import anthropic
from abc import ABC, abstractmethod

from ..config import get_settings


class ReasoningModelType(Enum):
    OPENAI_O1 = "openai_o1"
    CLAUDE_3_5 = "claude_3_5"
    GEMINI_THINKING = "gemini_thinking"
    GPT4_REASONING = "gpt4_reasoning"


class ReasoningDepth(Enum):
    SHALLOW = "shallow"
    MEDIUM = "medium"
    DEEP = "deep"
    COMPREHENSIVE = "comprehensive"


@dataclass
class ReasoningResponse:
    """推理模型响应结果"""
    reasoning_trace: List[Dict[str, Any]]  # 推理过程追踪
    final_answer: str  # 最终答案
    confidence: float  # 置信度 (0-1)
    tool_calls: List[Dict[str, Any]]  # 工具调用记录
    reasoning_depth: ReasoningDepth  # 推理深度
    model_used: str  # 使用的模型
    tokens_used: int  # 使用的token数量
    reasoning_time: float  # 推理耗时


class BaseReasoningClient(ABC):
    """推理模型客户端基类"""
    
    def __init__(self, model_name: str, api_key: str):
        self.model_name = model_name
        self.api_key = api_key
        
    @abstractmethod
    async def reason_and_respond(
        self, 
        prompt: str, 
        context: Dict[str, Any] = None,
        tools: List[Dict[str, Any]] = None,
        reasoning_depth: ReasoningDepth = ReasoningDepth.MEDIUM
    ) -> ReasoningResponse:
        """执行推理并返回结果"""
        pass
    
    @abstractmethod
    def get_capabilities(self) -> Dict[str, Any]:
        """获取模型能力描述"""
        pass


class OpenAIReasoningClient(BaseReasoningClient):
    """OpenAI推理模型客户端 (o1-preview, o1-mini)"""
    
    def __init__(self):
        settings = get_settings()
        super().__init__("o1-preview", settings.OPENAI_API_KEY)
        self.client = openai.AsyncOpenAI(api_key=self.api_key)
        
    async def reason_and_respond(
        self, 
        prompt: str, 
        context: Dict[str, Any] = None,
        tools: List[Dict[str, Any]] = None,
        reasoning_depth: ReasoningDepth = ReasoningDepth.MEDIUM
    ) -> ReasoningResponse:
        """使用OpenAI o1模型进行推理"""
        
        # 构建推理提示
        reasoning_prompt = self._build_reasoning_prompt(
            prompt, context, tools, reasoning_depth
        )
        
        try:
            # 调用o1模型 (注意o1模型有特殊的调用方式)
            response = await self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {
                        "role": "user", 
                        "content": reasoning_prompt
                    }
                ],
                # o1模型会自动进行推理，不需要额外参数
            )
            
            # 解析响应
            content = response.choices[0].message.content
            
            # 提取推理过程 (o1模型的推理过程在content中)
            reasoning_trace = self._extract_reasoning_trace(content)
            final_answer = self._extract_final_answer(content)
            
            return ReasoningResponse(
                reasoning_trace=reasoning_trace,
                final_answer=final_answer,
                confidence=0.85,  # o1模型通常有较高置信度
                tool_calls=[],
                reasoning_depth=reasoning_depth,
                model_used=self.model_name,
                tokens_used=response.usage.total_tokens,
                reasoning_time=0.0  # 需要计时
            )
            
        except Exception as e:
            # 错误处理
            return ReasoningResponse(
                reasoning_trace=[{"error": str(e)}],
                final_answer=f"推理过程中出现错误: {str(e)}",
                confidence=0.0,
                tool_calls=[],
                reasoning_depth=reasoning_depth,
                model_used=self.model_name,
                tokens_used=0,
                reasoning_time=0.0
            )
    
    def _build_reasoning_prompt(
        self, 
        prompt: str, 
        context: Dict[str, Any], 
        tools: List[Dict[str, Any]], 
        depth: ReasoningDepth
    ) -> str:
        """构建推理提示"""
        
        reasoning_instructions = {
            ReasoningDepth.SHALLOW: "请进行基础分析和推理",
            ReasoningDepth.MEDIUM: "请进行深入的分析和推理，考虑多个角度",
            ReasoningDepth.DEEP: "请进行全面深入的分析和推理，包括多角度思考、假设验证、逻辑推导",
            ReasoningDepth.COMPREHENSIVE: "请进行最全面的分析和推理，包括多维度思考、反思验证、创新性探索"
        }
        
        reasoning_prompt = f"""
{reasoning_instructions[depth]}

任务: {prompt}

上下文信息:
{json.dumps(context or {}, ensure_ascii=False, indent=2)}

可用工具:
{json.dumps(tools or [], ensure_ascii=False, indent=2)}

请按以下格式进行推理和回答:

1. 问题分析:
   - 核心问题识别
   - 复杂度评估
   - 关键要素提取

2. 推理过程:
   - 逐步推理
   - 假设验证
   - 多角度思考

3. 工具使用策略:
   - 工具选择理由
   - 使用顺序规划
   - 参数配置方案

4. 质量控制:
   - 结果验证方法
   - 潜在风险识别
   - 改进建议

5. 最终方案:
   - 具体执行计划
   - 预期结果
   - 成功标准

请确保推理过程清晰、逻辑严密、结论可靠。
"""
        
        return reasoning_prompt
    
    def _extract_reasoning_trace(self, content: str) -> List[Dict[str, Any]]:
        """提取推理过程"""
        # 简化版本，实际需要更复杂的解析
        trace = []
        
        sections = ["问题分析", "推理过程", "工具使用策略", "质量控制", "最终方案"]
        
        for section in sections:
            if section in content:
                # 提取该部分内容
                start = content.find(section)
                end = content.find(sections[sections.index(section) + 1]) if sections.index(section) < len(sections) - 1 else len(content)
                section_content = content[start:end].strip()
                
                trace.append({
                    "step": section,
                    "content": section_content,
                    "type": "reasoning"
                })
        
        return trace
    
    def _extract_final_answer(self, content: str) -> str:
        """提取最终答案"""
        # 查找最终方案部分
        if "最终方案" in content:
            start = content.find("最终方案")
            return content[start:].strip()
        
        return content
    
    def get_capabilities(self) -> Dict[str, Any]:
        """获取OpenAI o1模型能力"""
        return {
            "model_type": "reasoning",
            "strengths": [
                "深度推理能力",
                "逻辑分析",
                "问题分解",
                "多步骤规划"
            ],
            "limitations": [
                "不支持实时工具调用",
                "响应时间较长",
                "成本较高"
            ],
            "best_for": [
                "复杂问题分析",
                "策略规划",
                "逻辑推理",
                "质量验证"
            ]
        }


class ClaudeReasoningClient(BaseReasoningClient):
    """Claude 3.5推理客户端"""
    
    def __init__(self):
        settings = get_settings()
        super().__init__("claude-3-5-sonnet-20241022", settings.ANTHROPIC_API_KEY)
        self.client = anthropic.AsyncAnthropic(api_key=self.api_key)
        
    async def reason_and_respond(
        self, 
        prompt: str, 
        context: Dict[str, Any] = None,
        tools: List[Dict[str, Any]] = None,
        reasoning_depth: ReasoningDepth = ReasoningDepth.MEDIUM
    ) -> ReasoningResponse:
        """使用Claude进行推理"""
        
        reasoning_prompt = self._build_claude_reasoning_prompt(
            prompt, context, tools, reasoning_depth
        )
        
        try:
            response = await self.client.messages.create(
                model=self.model_name,
                max_tokens=4000,
                messages=[
                    {
                        "role": "user",
                        "content": reasoning_prompt
                    }
                ],
                tools=tools or []
            )
            
            content = response.content[0].text
            
            # 解析Claude的推理过程
            reasoning_trace = self._parse_claude_reasoning(content)
            final_answer = self._extract_claude_answer(content)
            
            return ReasoningResponse(
                reasoning_trace=reasoning_trace,
                final_answer=final_answer,
                confidence=0.80,
                tool_calls=self._extract_tool_calls(response),
                reasoning_depth=reasoning_depth,
                model_used=self.model_name,
                tokens_used=response.usage.input_tokens + response.usage.output_tokens,
                reasoning_time=0.0
            )
            
        except Exception as e:
            return ReasoningResponse(
                reasoning_trace=[{"error": str(e)}],
                final_answer=f"推理过程中出现错误: {str(e)}",
                confidence=0.0,
                tool_calls=[],
                reasoning_depth=reasoning_depth,
                model_used=self.model_name,
                tokens_used=0,
                reasoning_time=0.0
            )
    
    def _build_claude_reasoning_prompt(
        self, 
        prompt: str, 
        context: Dict[str, Any], 
        tools: List[Dict[str, Any]], 
        depth: ReasoningDepth
    ) -> str:
        """构建Claude推理提示"""
        
        depth_instructions = {
            ReasoningDepth.SHALLOW: "进行基础分析",
            ReasoningDepth.MEDIUM: "进行深入分析，考虑多个维度",
            ReasoningDepth.DEEP: "进行全面深入分析，包括反思和验证",
            ReasoningDepth.COMPREHENSIVE: "进行最全面的分析，包括创新性思考"
        }
        
        return f"""
请{depth_instructions[depth]}以下任务:

{prompt}

上下文: {json.dumps(context or {}, ensure_ascii=False)}

请使用<thinking>标签展示你的推理过程，然后给出最终答案。

<thinking>
在这里展示你的详细推理过程:
1. 问题理解和分解
2. 信息分析和整合
3. 多角度思考
4. 假设验证
5. 结论推导
</thinking>

最终答案: [在这里给出具体的执行方案]
"""
    
    def _parse_claude_reasoning(self, content: str) -> List[Dict[str, Any]]:
        """解析Claude的推理过程"""
        trace = []
        
        # 提取thinking标签内容
        if "<thinking>" in content and "</thinking>" in content:
            start = content.find("<thinking>") + len("<thinking>")
            end = content.find("</thinking>")
            thinking_content = content[start:end].strip()
            
            # 按步骤分解
            steps = thinking_content.split("\n")
            for i, step in enumerate(steps):
                if step.strip():
                    trace.append({
                        "step": f"推理步骤{i+1}",
                        "content": step.strip(),
                        "type": "thinking"
                    })
        
        return trace
    
    def _extract_claude_answer(self, content: str) -> str:
        """提取Claude的最终答案"""
        if "最终答案:" in content:
            return content.split("最终答案:")[1].strip()
        elif "</thinking>" in content:
            return content.split("</thinking>")[1].strip()
        return content
    
    def _extract_tool_calls(self, response) -> List[Dict[str, Any]]:
        """提取工具调用"""
        tool_calls = []
        
        for content_block in response.content:
            if hasattr(content_block, 'type') and content_block.type == 'tool_use':
                tool_calls.append({
                    "tool_name": content_block.name,
                    "parameters": content_block.input,
                    "tool_use_id": content_block.id
                })
        
        return tool_calls
    
    def get_capabilities(self) -> Dict[str, Any]:
        """获取Claude能力"""
        return {
            "model_type": "reasoning_with_tools",
            "strengths": [
                "工具调用能力",
                "长文本处理",
                "多轮对话",
                "代码生成"
            ],
            "limitations": [
                "推理深度有限",
                "需要明确指导"
            ],
            "best_for": [
                "工具调用任务",
                "内容生成",
                "代码分析",
                "文档处理"
            ]
        }


class ReasoningModelClient:
    """统一的推理模型客户端管理器"""
    
    def __init__(self):
        self.clients = {
            ReasoningModelType.OPENAI_O1: OpenAIReasoningClient(),
            ReasoningModelType.CLAUDE_3_5: ClaudeReasoningClient(),
            # 可以添加更多模型
        }
        self.default_model = ReasoningModelType.OPENAI_O1
        
    async def deep_reasoning(
        self, 
        prompt: str, 
        context: Dict[str, Any] = None,
        reasoning_type: str = "general",
        tools: List[Dict[str, Any]] = None,
        model_preference: ReasoningModelType = None
    ) -> ReasoningResponse:
        """执行深度推理"""
        
        # 选择最适合的模型
        selected_model = self._select_best_model(
            reasoning_type, model_preference
        )
        
        # 确定推理深度
        reasoning_depth = self._determine_reasoning_depth(reasoning_type)
        
        # 执行推理
        client = self.clients[selected_model]
        response = await client.reason_and_respond(
            prompt=prompt,
            context=context,
            tools=tools,
            reasoning_depth=reasoning_depth
        )
        
        return response
    
    def _select_best_model(
        self, 
        reasoning_type: str, 
        preference: ReasoningModelType = None
    ) -> ReasoningModelType:
        """选择最适合的推理模型"""
        
        if preference:
            return preference
        
        # 根据推理类型选择模型
        model_mapping = {
            "strategic_planning": ReasoningModelType.OPENAI_O1,
            "tactical_planning": ReasoningModelType.OPENAI_O1,
            "comprehensive_validation": ReasoningModelType.OPENAI_O1,
            "tool_execution": ReasoningModelType.CLAUDE_3_5,
            "content_generation": ReasoningModelType.CLAUDE_3_5,
            "general": ReasoningModelType.OPENAI_O1
        }
        
        return model_mapping.get(reasoning_type, self.default_model)
    
    def _determine_reasoning_depth(self, reasoning_type: str) -> ReasoningDepth:
        """确定推理深度"""
        
        depth_mapping = {
            "strategic_planning": ReasoningDepth.COMPREHENSIVE,
            "tactical_planning": ReasoningDepth.DEEP,
            "comprehensive_validation": ReasoningDepth.COMPREHENSIVE,
            "tool_execution": ReasoningDepth.MEDIUM,
            "content_generation": ReasoningDepth.MEDIUM,
            "general": ReasoningDepth.DEEP
        }
        
        return depth_mapping.get(reasoning_type, ReasoningDepth.MEDIUM)
    
    async def get_model_status(self) -> Dict[str, Any]:
        """获取所有模型状态"""
        status = {}
        
        for model_type, client in self.clients.items():
            try:
                capabilities = client.get_capabilities()
                status[model_type.value] = {
                    "available": True,
                    "capabilities": capabilities
                }
            except Exception as e:
                status[model_type.value] = {
                    "available": False,
                    "error": str(e)
                }
        
        return status
    
    async def benchmark_models(self, test_prompt: str) -> Dict[str, ReasoningResponse]:
        """对比不同模型的推理能力"""
        results = {}
        
        for model_type, client in self.clients.items():
            try:
                response = await client.reason_and_respond(
                    prompt=test_prompt,
                    reasoning_depth=ReasoningDepth.MEDIUM
                )
                results[model_type.value] = response
            except Exception as e:
                results[model_type.value] = ReasoningResponse(
                    reasoning_trace=[{"error": str(e)}],
                    final_answer=f"模型不可用: {str(e)}",
                    confidence=0.0,
                    tool_calls=[],
                    reasoning_depth=ReasoningDepth.MEDIUM,
                    model_used=model_type.value,
                    tokens_used=0,
                    reasoning_time=0.0
                )
        
        return results