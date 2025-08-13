"""
推理模型驱动的研究编排器
利用推理模型的原生规划、执行、判断能力
"""

import asyncio
import json
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum

from ..tools.tool_registry import ToolRegistry
from ..models.research import ResearchSession, ResearchStep, StepResult
from .reasoning_client import ReasoningModelClient
from .self_reflection import SelfReflectionEngine


class ResearchPhase(Enum):
    PLANNING = "planning"
    INFORMATION_GATHERING = "information_gathering"
    ANALYSIS = "analysis"
    SYNTHESIS = "synthesis"
    VALIDATION = "validation"
    IMPROVEMENT = "improvement"


@dataclass
class ReasoningContext:
    """推理上下文"""
    query: str
    current_phase: ResearchPhase
    accumulated_results: List[StepResult]
    reasoning_history: List[Dict[str, Any]]
    quality_metrics: Dict[str, float]


class ReasoningOrchestrator:
    """推理模型驱动的研究编排器"""
    
    def __init__(self):
        self.reasoning_client = ReasoningModelClient()
        self.tool_registry = ToolRegistry()
        self.reflection_engine = SelfReflectionEngine()
        
    async def conduct_deep_research(self, query: str, session_id: str) -> ResearchSession:
        """推理模型驱动的深度研究"""
        
        # 初始化推理上下文
        context = ReasoningContext(
            query=query,
            current_phase=ResearchPhase.PLANNING,
            accumulated_results=[],
            reasoning_history=[],
            quality_metrics={}
        )
        
        # 推理模型制定研究策略
        research_strategy = await self._create_adaptive_strategy(context)
        
        # 执行推理驱动的研究流程
        final_results = await self._execute_reasoning_driven_research(
            context, research_strategy
        )
        
        # 推理模型自我验证和改进
        validated_results = await self._self_validate_and_improve(
            context, final_results
        )
        
        return ResearchSession(
            id=session_id,
            query=query,
            results=validated_results,
            reasoning_trace=context.reasoning_history,
            quality_score=context.quality_metrics.get('overall', 0.0)
        )
    
    async def _create_adaptive_strategy(self, context: ReasoningContext) -> Dict[str, Any]:
        """推理模型制定自适应研究策略"""
        
        strategy_prompt = f"""
        作为一个专业的研究策略专家，请为以下查询制定一个详细的研究策略。
        
        用户查询: {context.query}
        
        可用工具和能力:
        {self._get_available_capabilities()}
        
        请进行深度思考并制定策略，考虑以下方面:
        
        1. 查询分析:
           - 查询类型 (事实性/分析性/预测性/争议性)
           - 复杂度评估
           - 所需信息类型
           - 潜在挑战和难点
        
        2. 研究策略:
           - 信息收集策略 (多样性、权威性、时效性)
           - 分析方法选择 (定量/定性/比较/趋势)
           - 验证机制 (交叉验证、来源检查、逻辑验证)
           - 质量控制标准
        
        3. 执行计划:
           - 具体执行步骤
           - 工具使用策略
           - 风险控制措施
           - 成功标准定义
        
        请以JSON格式输出详细的研究策略。
        """
        
        strategy_response = await self.reasoning_client.deep_reasoning(
            prompt=strategy_prompt,
            context=context,
            reasoning_type="strategic_planning"
        )
        
        # 记录推理过程
        context.reasoning_history.append({
            "phase": "strategy_creation",
            "reasoning_trace": strategy_response.reasoning_trace,
            "decision": strategy_response.final_answer,
            "confidence": strategy_response.confidence
        })
        
        return json.loads(strategy_response.final_answer)
    
    async def _execute_reasoning_driven_research(
        self, 
        context: ReasoningContext, 
        strategy: Dict[str, Any]
    ) -> List[StepResult]:
        """推理模型驱动的研究执行"""
        
        results = []
        
        for phase in ResearchPhase:
            context.current_phase = phase
            
            # 推理模型决定当前阶段的执行策略
            phase_strategy = await self._plan_phase_execution(context, strategy, phase)
            
            # 执行当前阶段
            phase_results = await self._execute_phase_with_reasoning(
                context, phase_strategy
            )
            
            # 推理模型评估阶段结果
            phase_evaluation = await self._evaluate_phase_results(
                context, phase_results
            )
            
            # 根据评估结果决定下一步行动
            next_action = await self._decide_next_action(context, phase_evaluation)
            
            if next_action["type"] == "continue":
                results.extend(phase_results)
            elif next_action["type"] == "retry":
                # 推理模型指导的重试
                retry_results = await self._retry_with_reasoning_guidance(
                    context, phase_strategy, phase_evaluation
                )
                results.extend(retry_results)
            elif next_action["type"] == "pivot":
                # 推理模型决定策略调整
                strategy = await self._adjust_strategy_with_reasoning(
                    context, strategy, phase_evaluation
                )
                # 重新执行当前阶段
                phase_results = await self._execute_phase_with_reasoning(
                    context, phase_strategy
                )
                results.extend(phase_results)
            
            # 更新上下文
            context.accumulated_results.extend(phase_results)
            
        return results
    
    async def _plan_phase_execution(
        self, 
        context: ReasoningContext, 
        strategy: Dict[str, Any], 
        phase: ResearchPhase
    ) -> Dict[str, Any]:
        """推理模型规划阶段执行"""
        
        planning_prompt = f"""
        基于整体研究策略，请详细规划 {phase.value} 阶段的执行方案。
        
        整体策略: {json.dumps(strategy, ensure_ascii=False, indent=2)}
        当前阶段: {phase.value}
        已有结果: {self._summarize_results(context.accumulated_results)}
        
        请深度思考并制定详细的执行方案:
        
        1. 阶段目标: 明确这个阶段要达成什么目标
        2. 执行步骤: 具体的执行步骤和顺序
        3. 工具选择: 需要使用哪些工具，为什么选择这些工具
        4. 参数配置: 每个工具的具体参数设置
        5. 质量标准: 如何判断这个阶段是否成功完成
        6. 风险预案: 可能遇到的问题和应对方案
        
        请以JSON格式输出执行方案。
        """
        
        planning_response = await self.reasoning_client.deep_reasoning(
            prompt=planning_prompt,
            context=context,
            reasoning_type="tactical_planning",
            tools=self.tool_registry.get_tools_for_phase(phase)
        )
        
        # 记录推理过程
        context.reasoning_history.append({
            "phase": f"{phase.value}_planning",
            "reasoning_trace": planning_response.reasoning_trace,
            "decision": planning_response.final_answer,
            "confidence": planning_response.confidence
        })
        
        return json.loads(planning_response.final_answer)
    
    async def _execute_phase_with_reasoning(
        self, 
        context: ReasoningContext, 
        phase_strategy: Dict[str, Any]
    ) -> List[StepResult]:
        """推理模型指导的阶段执行"""
        
        results = []
        
        for step_config in phase_strategy.get("execution_steps", []):
            # 推理模型动态调整步骤参数
            adjusted_config = await self._adjust_step_config_with_reasoning(
                context, step_config
            )
            
            # 执行工具调用
            step_result = await self._execute_tool_with_reasoning(
                context, adjusted_config
            )
            
            # 推理模型实时评估步骤结果
            step_evaluation = await self._evaluate_step_with_reasoning(
                context, step_result
            )
            
            # 根据评估结果决定是否需要调整
            if step_evaluation["needs_adjustment"]:
                step_result = await self._adjust_step_result_with_reasoning(
                    context, step_result, step_evaluation
                )
            
            results.append(step_result)
            
        return results
    
    async def _self_validate_and_improve(
        self, 
        context: ReasoningContext, 
        results: List[StepResult]
    ) -> List[StepResult]:
        """推理模型自我验证和改进"""
        
        validation_prompt = f"""
        请对整个研究过程和结果进行全面的自我验证和改进。
        
        原始查询: {context.query}
        研究结果: {self._format_results_for_validation(results)}
        推理历史: {json.dumps(context.reasoning_history, ensure_ascii=False, indent=2)}
        
        请进行深度反思和验证:
        
        1. 完整性验证:
           - 是否完全回答了用户的问题?
           - 是否遗漏了重要的信息或角度?
           - 信息的广度和深度是否足够?
        
        2. 准确性验证:
           - 信息来源是否可靠和权威?
           - 是否存在事实错误或过时信息?
           - 引用和数据是否准确?
        
        3. 逻辑性验证:
           - 推理过程是否逻辑清晰?
           - 结论是否有充分的证据支持?
           - 是否存在逻辑漏洞或矛盾?
        
        4. 平衡性验证:
           - 是否考虑了多个角度和观点?
           - 是否存在明显的偏见或倾向?
           - 争议性话题是否得到平衡处理?
        
        5. 实用性验证:
           - 结果是否对用户有实际价值?
           - 信息的组织和呈现是否清晰?
           - 是否提供了可操作的建议?
        
        如果发现问题，请提出具体的改进方案并执行改进。
        请以JSON格式输出验证结果和改进后的最终结果。
        """
        
        validation_response = await self.reasoning_client.deep_reasoning(
            prompt=validation_prompt,
            context=context,
            reasoning_type="comprehensive_validation",
            tools=self.tool_registry.get_validation_tools()
        )
        
        # 记录验证推理过程
        context.reasoning_history.append({
            "phase": "self_validation",
            "reasoning_trace": validation_response.reasoning_trace,
            "decision": validation_response.final_answer,
            "confidence": validation_response.confidence
        })
        
        validation_result = json.loads(validation_response.final_answer)
        
        if validation_result.get("needs_improvement", False):
            # 执行推理模型指导的改进
            improved_results = await self._improve_results_with_reasoning(
                context, results, validation_result["improvement_plan"]
            )
            return improved_results
        
        return results
    
    async def _improve_results_with_reasoning(
        self, 
        context: ReasoningContext, 
        results: List[StepResult], 
        improvement_plan: Dict[str, Any]
    ) -> List[StepResult]:
        """推理模型指导的结果改进"""
        
        improvement_prompt = f"""
        基于验证发现的问题，请执行具体的改进措施。
        
        当前结果: {self._format_results_for_validation(results)}
        改进计划: {json.dumps(improvement_plan, ensure_ascii=False, indent=2)}
        
        请执行改进计划中的每一项措施，并生成改进后的结果。
        """
        
        improvement_response = await self.reasoning_client.deep_reasoning(
            prompt=improvement_prompt,
            context=context,
            reasoning_type="result_improvement",
            tools=self.tool_registry.get_all_tools()
        )
        
        # 记录改进推理过程
        context.reasoning_history.append({
            "phase": "result_improvement",
            "reasoning_trace": improvement_response.reasoning_trace,
            "decision": improvement_response.final_answer,
            "confidence": improvement_response.confidence
        })
        
        # 解析改进后的结果
        improved_data = json.loads(improvement_response.final_answer)
        
        # 转换为StepResult对象
        improved_results = []
        for item in improved_data.get("improved_results", []):
            improved_results.append(StepResult.from_dict(item))
        
        return improved_results
    
    def _get_available_capabilities(self) -> str:
        """获取可用能力描述"""
        tools = self.tool_registry.get_all_tools()
        capabilities = []
        
        for tool in tools:
            capabilities.append(f"- {tool.name}: {tool.description}")
        
        return "\n".join(capabilities)
    
    def _summarize_results(self, results: List[StepResult]) -> str:
        """总结已有结果"""
        if not results:
            return "暂无结果"
        
        summary = []
        for result in results[-3:]:  # 只显示最近3个结果
            summary.append(f"- {result.step_type}: {result.summary}")
        
        return "\n".join(summary)
    
    def _format_results_for_validation(self, results: List[StepResult]) -> str:
        """格式化结果用于验证"""
        formatted = []
        for result in results:
            formatted.append({
                "type": result.step_type,
                "summary": result.summary,
                "data": result.data,
                "sources": result.sources,
                "confidence": result.confidence
            })
        
        return json.dumps(formatted, ensure_ascii=False, indent=2)
    
    # 其他辅助方法...
    async def _adjust_step_config_with_reasoning(self, context, step_config):
        """推理模型动态调整步骤配置"""
        # 实现细节...
        pass
    
    async def _execute_tool_with_reasoning(self, context, config):
        """推理模型指导的工具执行"""
        # 实现细节...
        pass
    
    async def _evaluate_step_with_reasoning(self, context, step_result):
        """推理模型评估步骤结果"""
        # 实现细节...
        pass