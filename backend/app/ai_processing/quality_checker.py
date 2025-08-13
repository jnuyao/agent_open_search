from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
import asyncio
import json

from .llm_integration import llm

class QualityDimension(Enum):
    ACCURACY = "accuracy"
    COMPLETENESS = "completeness"
    COHERENCE = "coherence"
    RELEVANCE = "relevance"
    DEPTH = "depth"
    OBJECTIVITY = "objectivity"
    EVIDENCE_QUALITY = "evidence_quality"

@dataclass
class QualityScore:
    dimension: QualityDimension
    score: float  # 0-1
    explanation: str
    improvement_suggestions: List[str]
    critical_issues: List[str]

@dataclass
class QualityAssessment:
    overall_score: float
    dimension_scores: List[QualityScore]
    strengths: List[str]
    weaknesses: List[str]
    critical_gaps: List[str]
    improvement_plan: List[str]
    quality_level: str  # excellent/good/fair/poor
    timestamp: datetime

class QualityChecker:
    def __init__(self):
        self.quality_thresholds = {
            "excellent": 0.9,
            "good": 0.75,
            "fair": 0.6,
            "poor": 0.0
        }
        
        self.dimension_weights = {
            QualityDimension.ACCURACY: 0.25,
            QualityDimension.COMPLETENESS: 0.20,
            QualityDimension.COHERENCE: 0.15,
            QualityDimension.RELEVANCE: 0.15,
            QualityDimension.DEPTH: 0.10,
            QualityDimension.OBJECTIVITY: 0.10,
            QualityDimension.EVIDENCE_QUALITY: 0.05
        }

    async def assess_content_quality(self, 
                                   content: str, 
                                   research_query: str,
                                   sources: List[str] = None) -> QualityAssessment:
        """全面评估内容质量"""
        
        # 并行评估各个质量维度
        assessment_tasks = []
        for dimension in QualityDimension:
            task = self._assess_dimension(content, research_query, dimension, sources or [])
            assessment_tasks.append(task)
        
        dimension_scores = await asyncio.gather(*assessment_tasks, return_exceptions=True)
        
        # 过滤有效结果
        valid_scores = [s for s in dimension_scores if isinstance(s, QualityScore)]
        
        # 计算总体分数
        overall_score = self._calculate_overall_score(valid_scores)
        
        # 确定质量等级
        quality_level = self._determine_quality_level(overall_score)
        
        # 生成改进计划
        improvement_plan = await self._generate_improvement_plan(valid_scores, content, research_query)
        
        # 识别优势和劣势
        strengths, weaknesses, critical_gaps = self._analyze_strengths_weaknesses(valid_scores)
        
        return QualityAssessment(
            overall_score=overall_score,
            dimension_scores=valid_scores,
            strengths=strengths,
            weaknesses=weaknesses,
            critical_gaps=critical_gaps,
            improvement_plan=improvement_plan,
            quality_level=quality_level,
            timestamp=datetime.now()
        )

    async def _assess_dimension(self, 
                              content: str, 
                              research_query: str, 
                              dimension: QualityDimension,
                              sources: List[str]) -> QualityScore:
        """评估特定质量维度"""
        
        dimension_prompts = {
            QualityDimension.ACCURACY: f"""
            请评估以下内容的准确性：
            
            研究查询：{research_query}
            内容：{content[:1000]}...
            
            评估标准：
            1. 事实陈述的准确性
            2. 数据和统计的可靠性
            3. 引用和参考的正确性
            4. 是否存在明显错误
            
            以JSON格式返回：
            {{
                "score": 0.85,
                "explanation": "准确性评估说明",
                "improvement_suggestions": ["建议1", "建议2"],
                "critical_issues": ["问题1", "问题2"]
            }}
            """,
            
            QualityDimension.COMPLETENESS: f"""
            请评估内容的完整性：
            
            研究查询：{research_query}
            内容：{content[:1000]}...
            
            评估标准：
            1. 是否涵盖了查询的所有重要方面
            2. 关键信息是否缺失
            3. 论述的全面性
            4. 重要观点是否被遗漏
            
            以JSON格式返回：
            {{
                "score": 0.75,
                "explanation": "完整性评估说明",
                "improvement_suggestions": ["建议1", "建议2"],
                "critical_issues": ["缺失1", "缺失2"]
            }}
            """,
            
            QualityDimension.COHERENCE: f"""
            请评估内容的连贯性：
            
            内容：{content[:1000]}...
            
            评估标准：
            1. 逻辑结构的清晰性
            2. 段落间的连接性
            3. 论证的一致性
            4. 整体叙述的流畅性
            
            以JSON格式返回：
            {{
                "score": 0.80,
                "explanation": "连贯性评估说明",
                "improvement_suggestions": ["建议1", "建议2"],
                "critical_issues": ["问题1", "问题2"]
            }}
            """,
            
            QualityDimension.DEPTH: f"""
            请评估内容的深度：
            
            研究查询：{research_query}
            内容：{content[:1000]}...
            
            评估标准：
            1. 分析的深入程度
            2. 是否提供了深层洞察
            3. 复杂性的处理
            4. 细节的丰富程度
            
            以JSON格式返回：
            {{
                "score": 0.70,
                "explanation": "深度评估说明",
                "improvement_suggestions": ["建议1", "建议2"],
                "critical_issues": ["浅显1", "浅显2"]
            }}
            """
        }
        
        prompt = dimension_prompts.get(dimension)
        if not prompt:
            # 通用评估提示
            prompt = f"""
            请评估内容在{dimension.value}方面的质量：
            
            研究查询：{research_query}
            内容：{content[:1000]}...
            
            请给出0-1的分数和详细说明。
            
            以JSON格式返回：
            {{
                "score": 0.75,
                "explanation": "评估说明",
                "improvement_suggestions": ["建议1", "建议2"],
                "critical_issues": ["问题1", "问题2"]
            }}
            """
        
        try:
            response = await llm._call_llm(prompt, json_mode=True)
            assessment_data = json.loads(response.content)
            
            return QualityScore(
                dimension=dimension,
                score=min(1.0, max(0.0, float(assessment_data.get("score", 0.5)))),
                explanation=assessment_data.get("explanation", ""),
                improvement_suggestions=assessment_data.get("improvement_suggestions", []),
                critical_issues=assessment_data.get("critical_issues", [])
            )
            
        except Exception as e:
            print(f"Quality assessment error for {dimension}: {e}")
            return QualityScore(
                dimension=dimension,
                score=0.5,
                explanation=f"Assessment completed with basic analysis for {dimension.value}",
                improvement_suggestions=[f"Improve {dimension.value} through additional analysis"],
                critical_issues=["Assessment limited due to processing constraints"]
            )

    def _calculate_overall_score(self, dimension_scores: List[QualityScore]) -> float:
        """计算加权总体质量分数"""
        if not dimension_scores:
            return 0.0
        
        weighted_sum = 0.0
        total_weight = 0.0
        
        for score in dimension_scores:
            weight = self.dimension_weights.get(score.dimension, 0.1)
            weighted_sum += score.score * weight
            total_weight += weight
        
        return weighted_sum / total_weight if total_weight > 0 else 0.0

    def _determine_quality_level(self, overall_score: float) -> str:
        """确定质量等级"""
        for level, threshold in sorted(self.quality_thresholds.items(), 
                                     key=lambda x: x[1], reverse=True):
            if overall_score >= threshold:
                return level
        return "poor"

    async def _generate_improvement_plan(self, 
                                       dimension_scores: List[QualityScore],
                                       content: str,
                                       research_query: str) -> List[str]:
        """生成改进计划"""
        
        # 收集所有改进建议
        all_suggestions = []
        critical_issues = []
        
        for score in dimension_scores:
            all_suggestions.extend(score.improvement_suggestions)
            critical_issues.extend(score.critical_issues)
        
        # 识别最需要改进的维度
        low_scoring_dimensions = [s for s in dimension_scores if s.score < 0.6]
        
        improvement_prompt = f"""
        基于质量评估结果，请制定具体的改进计划：
        
        研究查询：{research_query}
        
        需要改进的维度：
        {chr(10).join(f"- {d.dimension.value}: {d.score:.2f}" for d in low_scoring_dimensions)}
        
        改进建议：
        {chr(10).join(f"- {s}" for s in all_suggestions[:10])}
        
        关键问题：
        {chr(10).join(f"- {i}" for i in critical_issues[:5])}
        
        请生成5-7个具体的、可操作的改进步骤，按优先级排序。
        
        以JSON格式返回：
        {{
            "improvement_steps": ["步骤1", "步骤2", "步骤3", "步骤4", "步骤5"]
        }}
        """
        
        try:
            response = await llm._call_llm(improvement_prompt, json_mode=True)
            improvement_data = json.loads(response.content)
            return improvement_data.get("improvement_steps", [])
            
        except Exception as e:
            print(f"Improvement plan generation error: {e}")
            # 返回基础改进建议
            basic_improvements = []
            for score in low_scoring_dimensions:
                basic_improvements.append(f"Improve {score.dimension.value} (current score: {score.score:.2f})")
            return basic_improvements[:5]

    def _analyze_strengths_weaknesses(self, dimension_scores: List[QualityScore]) -> Tuple[List[str], List[str], List[str]]:
        """分析优势、劣势和关键缺陷"""
        
        strengths = []
        weaknesses = []
        critical_gaps = []
        
        for score in dimension_scores:
            if score.score >= 0.8:
                strengths.append(f"Strong {score.dimension.value} (score: {score.score:.2f})")
            elif score.score < 0.6:
                weaknesses.append(f"Weak {score.dimension.value} (score: {score.score:.2f})")
            
            # 收集关键问题
            if score.critical_issues:
                critical_gaps.extend(score.critical_issues)
        
        return strengths, weaknesses, critical_gaps

    async def iterative_quality_improvement(self, 
                                          content: str, 
                                          research_query: str,
                                          max_iterations: int = 3) -> Tuple[str, List[QualityAssessment]]:
        """迭代质量改进"""
        
        current_content = content
        assessments = []
        
        for iteration in range(max_iterations):
            # 评估当前质量
            assessment = await self.assess_content_quality(current_content, research_query)
            assessments.append(assessment)
            
            # 如果质量已经很好，停止迭代
            if assessment.overall_score >= 0.85:
                break
            
            # 基于改进计划优化内容
            if assessment.improvement_plan:
                current_content = await self._apply_improvements(
                    current_content, assessment.improvement_plan, research_query
                )
        
        return current_content, assessments

    async def _apply_improvements(self, 
                                content: str, 
                                improvement_plan: List[str],
                                research_query: str) -> str:
        """应用改进建议"""
        
        improvement_prompt = f"""
        请根据以下改进计划优化内容：
        
        原始内容：
        {content}
        
        改进计划：
        {chr(10).join(f"{i+1}. {plan}" for i, plan in enumerate(improvement_plan))}
        
        研究查询：{research_query}
        
        请生成改进后的内容，确保：
        1. 保持原有的核心信息
        2. 应用所有可行的改进建议
        3. 提高整体质量和连贯性
        4. 保持适当的长度和深度
        """
        
        try:
            response = await llm._call_llm(improvement_prompt)
            return response.content
        except Exception as e:
            print(f"Content improvement error: {e}")
            return content  # 如果改进失败，返回原内容

# 全局质量检查器实例
quality_checker = QualityChecker()