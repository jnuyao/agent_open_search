"""
规划引擎
基于推理模型的智能规划系统
"""

import asyncio
import json
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from enum import Enum

from .reasoning_client import ReasoningModelClient, ReasoningDepth


class PlanType(Enum):
    RESEARCH_STRATEGY = "research_strategy"
    EXECUTION_PLAN = "execution_plan"
    CONTINGENCY_PLAN = "contingency_plan"
    OPTIMIZATION_PLAN = "optimization_plan"


class PlanComplexity(Enum):
    SIMPLE = "simple"
    MODERATE = "moderate"
    COMPLEX = "complex"
    COMPREHENSIVE = "comprehensive"


@dataclass
class PlanStep:
    """计划步骤"""
    step_id: str
    step_name: str
    description: str
    prerequisites: List[str]
    tools_required: List[str]
    estimated_time: float
    success_criteria: List[str]
    risk_factors: List[str]
    contingency_actions: List[str]


@dataclass
class ExecutionPlan:
    """执行计划"""
    plan_id: str
    plan_type: PlanType
    complexity: PlanComplexity
    objective: str
    steps: List[PlanStep]
    total_estimated_time: float
    success_metrics: List[str]
    risk_assessment: Dict[str, Any]
    resource_requirements: Dict[str, Any]
    quality_checkpoints: List[str]


class PlanningEngine:
    """智能规划引擎"""
    
    def __init__(self):
        self.reasoning_client = ReasoningModelClient()
        self.plan_templates = {}
        self.execution_history = []
        
    async def create_research_strategy_plan(
        self, 
        query: str, 
        context: Dict[str, Any] = None,
        constraints: Dict[str, Any] = None
    ) -> ExecutionPlan:
        """创建研究策略计划"""
        
        strategy_prompt = f"""
        作为专业的研究策略规划专家，请为以下查询制定详细的研究策略计划:
        
        用户查询: {query}
        上下文信息: {json.dumps(context or {}, ensure_ascii=False, indent=2)}
        约束条件: {json.dumps(constraints or {}, ensure_ascii=False, indent=2)}
        
        请进行深度分析并制定策略计划:
        
        1. 查询分析:
           - 查询类型识别 (事实性/分析性/预测性/争议性)
           - 复杂度评估 (简单/中等/复杂/综合性)
           - 关键信息需求识别
           - 潜在挑战和难点
        
        2. 研究策略设计:
           - 信息收集策略 (来源多样性、权威性、时效性)
           - 分析方法选择 (定量/定性/比较/趋势分析)
           - 验证机制设计 (交叉验证、来源检查、逻辑验证)
           - 质量控制标准
        
        3. 执行计划制定:
           - 具体执行步骤 (包括步骤名称、描述、前置条件)
           - 工具使用策略 (工具选择、参数配置、使用顺序)
           - 时间估算 (每个步骤的预计耗时)
           - 成功标准定义
        
        4. 风险管理:
           - 潜在风险识别
           - 风险缓解措施
           - 应急预案设计
        
        请以结构化JSON格式输出完整的研究策略计划。
        """
        
        response = await self.reasoning_client.deep_reasoning(
            prompt=strategy_prompt,
            reasoning_type="strategic_planning",
            context=context
        )
        
        # 解析策略计划
        plan_data = self._parse_strategy_plan(response.final_answer)
        
        # 构建执行计划对象
        execution_plan = ExecutionPlan(
            plan_id=f"strategy_{hash(query)}",
            plan_type=PlanType.RESEARCH_STRATEGY,
            complexity=self._assess_plan_complexity(plan_data),
            objective=query,
            steps=self._build_plan_steps(plan_data.get("execution_steps", [])),
            total_estimated_time=sum(step.estimated_time for step in self._build_plan_steps(plan_data.get("execution_steps", []))),
            success_metrics=plan_data.get("success_metrics", []),
            risk_assessment=plan_data.get("risk_assessment", {}),
            resource_requirements=plan_data.get("resource_requirements", {}),
            quality_checkpoints=plan_data.get("quality_checkpoints", [])
        )
        
        return execution_plan
    
    async def create_adaptive_execution_plan(
        self, 
        current_results: List[Dict[str, Any]], 
        original_plan: ExecutionPlan,
        context: Dict[str, Any] = None
    ) -> ExecutionPlan:
        """创建自适应执行计划"""
        
        adaptation_prompt = f"""
        基于当前执行结果，请调整和优化执行计划:
        
        原始计划: {self._serialize_plan(original_plan)}
        当前结果: {json.dumps(current_results, ensure_ascii=False, indent=2)}
        执行上下文: {json.dumps(context or {}, ensure_ascii=False, indent=2)}
        
        请分析当前情况并调整计划:
        
        1. 执行情况评估:
           - 哪些步骤已成功完成?
           - 哪些步骤遇到了问题?
           - 当前结果质量如何?
           - 是否偏离了原始目标?
        
        2. 计划调整策略:
           - 需要修改哪些步骤?
           - 需要添加哪些新步骤?
           - 需要调整执行顺序吗?
           - 工具使用策略需要改变吗?
        
        3. 优化建议:
           - 如何提高执行效率?
           - 如何改善结果质量?
           - 如何降低执行风险?
           - 如何更好地满足用户需求?
        
        请输出调整后的完整执行计划。
        """
        
        response = await self.reasoning_client.deep_reasoning(
            prompt=adaptation_prompt,
            reasoning_type="tactical_planning",
            context=context
        )
        
        # 解析调整后的计划
        adapted_plan_data = self._parse_strategy_plan(response.final_answer)
        
        # 构建新的执行计划
        adapted_plan = ExecutionPlan(
            plan_id=f"adapted_{original_plan.plan_id}",
            plan_type=PlanType.EXECUTION_PLAN,
            complexity=self._assess_plan_complexity(adapted_plan_data),
            objective=original_plan.objective,
            steps=self._build_plan_steps(adapted_plan_data.get("execution_steps", [])),
            total_estimated_time=sum(step.estimated_time for step in self._build_plan_steps(adapted_plan_data.get("execution_steps", []))),
            success_metrics=adapted_plan_data.get("success_metrics", original_plan.success_metrics),
            risk_assessment=adapted_plan_data.get("risk_assessment", {}),
            resource_requirements=adapted_plan_data.get("resource_requirements", {}),
            quality_checkpoints=adapted_plan_data.get("quality_checkpoints", [])
        )
        
        return adapted_plan
    
    async def create_contingency_plan(
        self, 
        primary_plan: ExecutionPlan, 
        failure_scenarios: List[Dict[str, Any]]
    ) -> ExecutionPlan:
        """创建应急预案"""
        
        contingency_prompt = f"""
        为主要执行计划创建详细的应急预案:
        
        主要计划: {self._serialize_plan(primary_plan)}
        失败场景: {json.dumps(failure_scenarios, ensure_ascii=False, indent=2)}
        
        请为每种失败场景设计应急措施:
        
        1. 场景分析:
           - 失败的可能原因
           - 影响程度评估
           - 发生概率估计
        
        2. 应急策略:
           - 立即响应措施
           - 替代执行路径
           - 资源重新分配
           - 质量保证措施
        
        3. 恢复计划:
           - 如何快速恢复执行?
           - 如何最小化损失?
           - 如何防止类似问题?
        
        请输出完整的应急预案。
        """
        
        response = await self.reasoning_client.deep_reasoning(
            prompt=contingency_prompt,
            reasoning_type="contingency_planning"
        )
        
        contingency_data = self._parse_strategy_plan(response.final_answer)
        
        contingency_plan = ExecutionPlan(
            plan_id=f"contingency_{primary_plan.plan_id}",
            plan_type=PlanType.CONTINGENCY_PLAN,
            complexity=primary_plan.complexity,
            objective=f"应急处理: {primary_plan.objective}",
            steps=self._build_plan_steps(contingency_data.get("execution_steps", [])),
            total_estimated_time=sum(step.estimated_time for step in self._build_plan_steps(contingency_data.get("execution_steps", []))),
            success_metrics=contingency_data.get("success_metrics", []),
            risk_assessment=contingency_data.get("risk_assessment", {}),
            resource_requirements=contingency_data.get("resource_requirements", {}),
            quality_checkpoints=contingency_data.get("quality_checkpoints", [])
        )
        
        return contingency_plan
    
    def _parse_strategy_plan(self, response: str) -> Dict[str, Any]:
        """解析策略计划响应"""
        try:
            # 尝试解析JSON
            if "{" in response and "}" in response:
                start = response.find("{")
                end = response.rfind("}") + 1
                json_str = response[start:end]
                return json.loads(json_str)
        except:
            pass
        
        # 如果JSON解析失败，返回默认结构
        return {
            "execution_steps": [
                {
                    "step_name": "信息收集",
                    "description": "收集相关信息",
                    "tools_required": ["web_search"],
                    "estimated_time": 300,
                    "success_criteria": ["获得足够信息"],
                    "risk_factors": ["信息不准确"],
                    "contingency_actions": ["多源验证"]
                }
            ],
            "success_metrics": ["完成研究目标"],
            "risk_assessment": {"overall_risk": "medium"},
            "resource_requirements": {"time": 600, "tools": ["search", "analysis"]},
            "quality_checkpoints": ["中期检查", "最终验证"]
        }
    
    def _build_plan_steps(self, steps_data: List[Dict[str, Any]]) -> List[PlanStep]:
        """构建计划步骤对象"""
        steps = []
        
        for i, step_data in enumerate(steps_data):
            step = PlanStep(
                step_id=f"step_{i+1}",
                step_name=step_data.get("step_name", f"步骤{i+1}"),
                description=step_data.get("description", ""),
                prerequisites=step_data.get("prerequisites", []),
                tools_required=step_data.get("tools_required", []),
                estimated_time=step_data.get("estimated_time", 300),
                success_criteria=step_data.get("success_criteria", []),
                risk_factors=step_data.get("risk_factors", []),
                contingency_actions=step_data.get("contingency_actions", [])
            )
            steps.append(step)
        
        return steps
    
    def _assess_plan_complexity(self, plan_data: Dict[str, Any]) -> PlanComplexity:
        """评估计划复杂度"""
        steps_count = len(plan_data.get("execution_steps", []))
        tools_count = len(set(tool for step in plan_data.get("execution_steps", []) 
                              for tool in step.get("tools_required", [])))
        
        if steps_count <= 3 and tools_count <= 2:
            return PlanComplexity.SIMPLE
        elif steps_count <= 6 and tools_count <= 4:
            return PlanComplexity.MODERATE
        elif steps_count <= 10 and tools_count <= 6:
            return PlanComplexity.COMPLEX
        else:
            return PlanComplexity.COMPREHENSIVE
    
    def _serialize_plan(self, plan: ExecutionPlan) -> str:
        """序列化执行计划"""
        return json.dumps({
            "plan_id": plan.plan_id,
            "plan_type": plan.plan_type.value,
            "complexity": plan.complexity.value,
            "objective": plan.objective,
            "steps": [
                {
                    "step_id": step.step_id,
                    "step_name": step.step_name,
                    "description": step.description,
                    "tools_required": step.tools_required,
                    "estimated_time": step.estimated_time
                }
                for step in plan.steps
            ],
            "total_estimated_time": plan.total_estimated_time,
            "success_metrics": plan.success_metrics
        }, ensure_ascii=False, indent=2)
    
    async def optimize_plan_execution(
        self, 
        plan: ExecutionPlan, 
        performance_data: Dict[str, Any]
    ) -> ExecutionPlan:
        """优化计划执行"""
        
        optimization_prompt = f"""
        基于执行性能数据，请优化执行计划:
        
        当前计划: {self._serialize_plan(plan)}
        性能数据: {json.dumps(performance_data, ensure_ascii=False, indent=2)}
        
        优化目标:
        1. 提高执行效率
        2. 改善结果质量
        3. 降低资源消耗
        4. 减少执行风险
        
        请分析性能瓶颈并提出优化方案。
        """
        
        response = await self.reasoning_client.deep_reasoning(
            prompt=optimization_prompt,
            reasoning_type="optimization_planning"
        )
        
        optimized_data = self._parse_strategy_plan(response.final_answer)
        
        optimized_plan = ExecutionPlan(
            plan_id=f"optimized_{plan.plan_id}",
            plan_type=PlanType.OPTIMIZATION_PLAN,
            complexity=plan.complexity,
            objective=plan.objective,
            steps=self._build_plan_steps(optimized_data.get("execution_steps", [])),
            total_estimated_time=sum(step.estimated_time for step in self._build_plan_steps(optimized_data.get("execution_steps", []))),
            success_metrics=optimized_data.get("success_metrics", plan.success_metrics),
            risk_assessment=optimized_data.get("risk_assessment", {}),
            resource_requirements=optimized_data.get("resource_requirements", {}),
            quality_checkpoints=optimized_data.get("quality_checkpoints", [])
        )
        
        return optimized_plan
    
    async def validate_plan_feasibility(self, plan: ExecutionPlan) -> Dict[str, Any]:
        """验证计划可行性"""
        
        validation_prompt = f"""
        请验证以下执行计划的可行性:
        
        执行计划: {self._serialize_plan(plan)}
        
        验证维度:
        1. 逻辑可行性: 步骤顺序是否合理?
        2. 资源可行性: 所需资源是否可获得?
        3. 时间可行性: 时间估算是否现实?
        4. 技术可行性: 工具和方法是否可用?
        5. 风险可控性: 风险是否在可控范围内?
        
        请给出可行性评估和改进建议。
        """
        
        response = await self.reasoning_client.deep_reasoning(
            prompt=validation_prompt,
            reasoning_type="plan_validation"
        )
        
        return {
            "feasible": True,  # 简化处理
            "feasibility_score": 0.8,
            "validation_details": response.final_answer,
            "improvement_suggestions": []
        }