"""
推理大脑模块
基于推理模型的智能Agent核心系统
"""

from .reasoning_client import (
    ReasoningModelClient,
    ReasoningModelType,
    ReasoningDepth,
    ReasoningResponse
)

from .reasoning_orchestrator import (
    ReasoningOrchestrator,
    ReasoningContext,
    ResearchPhase
)

from .self_reflection import (
    SelfReflectionEngine,
    ReflectionType,
    ReflectionResult,
    ComprehensiveReflection
)

from .planning_engine import (
    PlanningEngine,
    ExecutionPlan,
    PlanStep,
    PlanType,
    PlanComplexity
)

from .execution_monitor import (
    ExecutionMonitor,
    ExecutionSession,
    ExecutionStatus,
    ExecutionMetrics,
    StepExecution,
    StepStatus
)

__all__ = [
    # Reasoning Client
    "ReasoningModelClient",
    "ReasoningModelType", 
    "ReasoningDepth",
    "ReasoningResponse",
    
    # Orchestrator
    "ReasoningOrchestrator",
    "ReasoningContext",
    "ResearchPhase",
    
    # Self Reflection
    "SelfReflectionEngine",
    "ReflectionType",
    "ReflectionResult", 
    "ComprehensiveReflection",
    
    # Planning Engine
    "PlanningEngine",
    "ExecutionPlan",
    "PlanStep",
    "PlanType",
    "PlanComplexity",
    
    # Execution Monitor
    "ExecutionMonitor",
    "ExecutionSession",
    "ExecutionStatus",
    "ExecutionMetrics",
    "StepExecution",
    "StepStatus"
]


# 便捷的工厂函数
def create_reasoning_system():
    """创建完整的推理系统"""
    return {
        "orchestrator": ReasoningOrchestrator(),
        "reflection_engine": SelfReflectionEngine(),
        "planning_engine": PlanningEngine(),
        "execution_monitor": ExecutionMonitor(),
        "reasoning_client": ReasoningModelClient()
    }


def get_system_info():
    """获取推理系统信息"""
    return {
        "name": "DeepResearch Reasoning Brain",
        "version": "1.0.0",
        "description": "基于推理模型的智能研究系统",
        "capabilities": [
            "自主研究规划",
            "智能工具选择",
            "实时质量控制",
            "自我反思改进",
            "执行监控分析"
        ],
        "supported_models": [
            "OpenAI o1-preview",
            "Claude 3.5 Sonnet",
            "GPT-4 Reasoning"
        ]
    }