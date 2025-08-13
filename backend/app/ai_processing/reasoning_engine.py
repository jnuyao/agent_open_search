from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
import asyncio
import json

from .llm_integration import llm

class ReasoningType(Enum):
    LOGICAL = "logical"
    CAUSAL = "causal"
    COMPARATIVE = "comparative"
    CRITICAL = "critical"
    SYNTHESIS = "synthesis"

class ConfidenceLevel(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    VERY_HIGH = "very_high"

@dataclass
class ReasoningStep:
    step_id: str
    reasoning_type: ReasoningType
    premise: str
    conclusion: str
    evidence: List[str]
    confidence: ConfidenceLevel
    reasoning_chain: List[str]
    potential_flaws: List[str]
    timestamp: datetime

@dataclass
class ReflectionResult:
    original_conclusion: str
    reflection_points: List[str]
    identified_gaps: List[str]
    improved_conclusion: str
    confidence_change: float
    reasoning_quality_score: float

class ReasoningEngine:
    def __init__(self):
        self.reasoning_templates = {
            ReasoningType.LOGICAL: {
                "prompt_template": """
                请进行逻辑推理分析：
                
                前提条件：{premise}
                证据：{evidence}
                
                请按照以下步骤进行逻辑推理：
                1. 识别关键假设
                2. 评估证据的逻辑一致性
                3. 检查推理链的完整性
                4. 得出逻辑结论
                5. 识别潜在的逻辑漏洞
                
                以JSON格式返回：
                {{
                    "key_assumptions": ["假设1", "假设2"],
                    "evidence_consistency": "high/medium/low",
                    "reasoning_chain": ["步骤1", "步骤2", "步骤3"],
                    "conclusion": "逻辑结论",
                    "potential_flaws": ["潜在问题1", "潜在问题2"],
                    "confidence": "high/medium/low"
                }}
                """
            },
            ReasoningType.CAUSAL: {
                "prompt_template": """
                请进行因果关系分析：
                
                现象/事件：{premise}
                相关证据：{evidence}
                
                请分析：
                1. 识别可能的原因
                2. 评估因果关系强度
                3. 考虑替代解释
                4. 分析因果链条
                5. 识别混淆因素
                
                以JSON格式返回：
                {{
                    "possible_causes": ["原因1", "原因2"],
                    "causal_strength": "strong/moderate/weak",
                    "alternative_explanations": ["解释1", "解释2"],
                    "causal_chain": ["环节1", "环节2"],
                    "confounding_factors": ["因素1", "因素2"],
                    "conclusion": "因果结论",
                    "confidence": "high/medium/low"
                }}
                """
            },
            ReasoningType.CRITICAL: {
                "prompt_template": """
                请进行批判性思维分析：
                
                论点/观点：{premise}
                支持证据：{evidence}
                
                请批判性地评估：
                1. 论点的有效性
                2. 证据的可靠性
                3. 潜在的偏见
                4. 反驳观点
                5. 论证的局限性
                
                以JSON格式返回：
                {{
                    "argument_validity": "valid/questionable/invalid",
                    "evidence_reliability": "high/medium/low",
                    "potential_biases": ["偏见1", "偏见2"],
                    "counter_arguments": ["反驳1", "反驳2"],
                    "limitations": ["局限1", "局限2"],
                    "critical_assessment": "批判性评估",
                    "confidence": "high/medium/low"
                }}
                """
            }
        }

    async def perform_reasoning(self, 
                              premise: str, 
                              evidence: List[str], 
                              reasoning_type: ReasoningType) -> ReasoningStep:
        """执行特定类型的推理"""
        
        template = self.reasoning_templates.get(reasoning_type)
        if not template:
            raise ValueError(f"Unsupported reasoning type: {reasoning_type}")
        
        # 构建推理提示
        prompt = template["prompt_template"].format(
            premise=premise,
            evidence="\n".join(f"- {e}" for e in evidence)
        )
        
        try:
            response = await llm._call_llm(prompt, json_mode=True)
            reasoning_data = json.loads(response.content)
            
            # 解析置信度
            confidence_str = reasoning_data.get("confidence", "medium")
            confidence = self._parse_confidence(confidence_str)
            
            # 创建推理步骤
            step = ReasoningStep(
                step_id=f"reasoning_{datetime.now().timestamp()}",
                reasoning_type=reasoning_type,
                premise=premise,
                conclusion=reasoning_data.get("conclusion", ""),
                evidence=evidence,
                confidence=confidence,
                reasoning_chain=reasoning_data.get("reasoning_chain", []),
                potential_flaws=reasoning_data.get("potential_flaws", []),
                timestamp=datetime.now()
            )
            
            return step
            
        except Exception as e:
            print(f"Reasoning error: {e}")
            # 返回基础推理结果
            return ReasoningStep(
                step_id=f"reasoning_{datetime.now().timestamp()}",
                reasoning_type=reasoning_type,
                premise=premise,
                conclusion=f"Basic analysis of {premise}",
                evidence=evidence,
                confidence=ConfidenceLevel.LOW,
                reasoning_chain=["Basic analysis performed"],
                potential_flaws=["Limited reasoning due to processing error"],
                timestamp=datetime.now()
            )

    async def multi_perspective_reasoning(self, 
                                        premise: str, 
                                        evidence: List[str]) -> List[ReasoningStep]:
        """从多个角度进行推理分析"""
        
        reasoning_tasks = []
        for reasoning_type in [ReasoningType.LOGICAL, ReasoningType.CAUSAL, ReasoningType.CRITICAL]:
            task = self.perform_reasoning(premise, evidence, reasoning_type)
            reasoning_tasks.append(task)
        
        reasoning_results = await asyncio.gather(*reasoning_tasks, return_exceptions=True)
        
        # 过滤掉异常结果
        valid_results = [r for r in reasoning_results if isinstance(r, ReasoningStep)]
        
        return valid_results

    async def reflect_on_reasoning(self, reasoning_steps: List[ReasoningStep]) -> ReflectionResult:
        """对推理结果进行反思"""
        
        # 汇总所有结论
        conclusions = [step.conclusion for step in reasoning_steps]
        all_flaws = []
        for step in reasoning_steps:
            all_flaws.extend(step.potential_flaws)
        
        reflection_prompt = f"""
        请对以下推理结果进行深度反思：
        
        推理结论：
        {chr(10).join(f"- {c}" for c in conclusions)}
        
        已识别的潜在问题：
        {chr(10).join(f"- {f}" for f in all_flaws)}
        
        请进行反思分析：
        1. 结论之间的一致性
        2. 推理过程中的知识空白
        3. 可能被忽略的重要因素
        4. 改进的推理方向
        5. 综合后的更优结论
        
        以JSON格式返回：
        {{
            "consistency_analysis": "一致性分析",
            "knowledge_gaps": ["空白1", "空白2"],
            "missed_factors": ["因素1", "因素2"],
            "improvement_directions": ["方向1", "方向2"],
            "improved_conclusion": "改进后的结论",
            "reflection_quality_score": 0.85
        }}
        """
        
        try:
            response = await llm._call_llm(reflection_prompt, json_mode=True)
            reflection_data = json.loads(response.content)
            
            return ReflectionResult(
                original_conclusion="; ".join(conclusions),
                reflection_points=[reflection_data.get("consistency_analysis", "")],
                identified_gaps=reflection_data.get("knowledge_gaps", []),
                improved_conclusion=reflection_data.get("improved_conclusion", ""),
                confidence_change=0.1,  # 反思通常提高置信度
                reasoning_quality_score=reflection_data.get("reflection_quality_score", 0.7)
            )
            
        except Exception as e:
            print(f"Reflection error: {e}")
            return ReflectionResult(
                original_conclusion="; ".join(conclusions),
                reflection_points=["Reflection analysis completed"],
                identified_gaps=["Further analysis needed"],
                improved_conclusion=conclusions[0] if conclusions else "No conclusion available",
                confidence_change=0.0,
                reasoning_quality_score=0.5
            )

    async def synthesize_reasoning(self, 
                                 reasoning_steps: List[ReasoningStep], 
                                 reflection: ReflectionResult) -> Dict[str, Any]:
        """综合推理结果和反思，生成最终分析"""
        
        synthesis_prompt = f"""
        基于多角度推理和反思结果，请生成综合分析：
        
        推理结果：
        {chr(10).join(f"- {step.reasoning_type.value}: {step.conclusion}" for step in reasoning_steps)}
        
        反思改进：
        - 改进结论：{reflection.improved_conclusion}
        - 识别空白：{', '.join(reflection.identified_gaps)}
        
        请生成：
        1. 综合性结论
        2. 关键洞察
        3. 置信度评估
        4. 建议的后续研究方向
        
        以JSON格式返回：
        {{
            "synthesized_conclusion": "综合结论",
            "key_insights": ["洞察1", "洞察2"],
            "overall_confidence": "high/medium/low",
            "research_recommendations": ["建议1", "建议2"],
            "reasoning_strength": 0.85
        }}
        """
        
        try:
            response = await llm._call_llm(synthesis_prompt, json_mode=True)
            synthesis_data = json.loads(response.content)
            
            return {
                "synthesized_conclusion": synthesis_data.get("synthesized_conclusion", ""),
                "key_insights": synthesis_data.get("key_insights", []),
                "overall_confidence": synthesis_data.get("overall_confidence", "medium"),
                "research_recommendations": synthesis_data.get("research_recommendations", []),
                "reasoning_strength": synthesis_data.get("reasoning_strength", 0.7),
                "reasoning_steps": len(reasoning_steps),
                "reflection_applied": True
            }
            
        except Exception as e:
            print(f"Synthesis error: {e}")
            return {
                "synthesized_conclusion": reflection.improved_conclusion,
                "key_insights": ["Analysis completed with basic reasoning"],
                "overall_confidence": "medium",
                "research_recommendations": ["Continue research with additional sources"],
                "reasoning_strength": 0.6,
                "reasoning_steps": len(reasoning_steps),
                "reflection_applied": True
            }

    def _parse_confidence(self, confidence_str: str) -> ConfidenceLevel:
        """解析置信度字符串"""
        confidence_map = {
            "very_high": ConfidenceLevel.VERY_HIGH,
            "high": ConfidenceLevel.HIGH,
            "medium": ConfidenceLevel.MEDIUM,
            "low": ConfidenceLevel.LOW
        }
        return confidence_map.get(confidence_str.lower(), ConfidenceLevel.MEDIUM)

# 全局推理引擎实例
reasoning_engine = ReasoningEngine()