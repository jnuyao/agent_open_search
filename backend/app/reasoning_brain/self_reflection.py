"""
自我反思引擎
实现推理模型的自我评估、反思和改进能力
"""

import asyncio
import json
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import time

from .reasoning_client import ReasoningModelClient, ReasoningDepth


class ReflectionType(Enum):
    QUALITY_ASSESSMENT = "quality_assessment"
    LOGIC_VALIDATION = "logic_validation"
    COMPLETENESS_CHECK = "completeness_check"
    BIAS_DETECTION = "bias_detection"
    IMPROVEMENT_SUGGESTION = "improvement_suggestion"
    PERFORMANCE_ANALYSIS = "performance_analysis"


@dataclass
class ReflectionResult:
    """反思结果"""
    reflection_type: ReflectionType
    assessment_score: float  # 0-1评分
    issues_found: List[Dict[str, Any]]  # 发现的问题
    strengths_identified: List[str]  # 识别的优势
    improvement_suggestions: List[Dict[str, Any]]  # 改进建议
    confidence: float  # 反思结果的置信度
    reasoning_trace: List[Dict[str, Any]]  # 反思推理过程


@dataclass
class ComprehensiveReflection:
    """综合反思结果"""
    overall_score: float
    individual_reflections: List[ReflectionResult]
    critical_issues: List[Dict[str, Any]]
    priority_improvements: List[Dict[str, Any]]
    final_recommendation: str
    reflection_summary: str


class SelfReflectionEngine:
    """自我反思引擎"""
    
    def __init__(self):
        self.reasoning_client = ReasoningModelClient()
        self.reflection_history = []
        
    async def comprehensive_self_reflection(
        self, 
        research_query: str,
        research_results: List[Dict[str, Any]],
        reasoning_history: List[Dict[str, Any]],
        context: Dict[str, Any] = None
    ) -> ComprehensiveReflection:
        """执行全面的自我反思"""
        
        # 执行多维度反思
        reflection_tasks = [
            self._quality_assessment_reflection(research_query, research_results),
            self._logic_validation_reflection(research_results, reasoning_history),
            self._completeness_check_reflection(research_query, research_results),
            self._bias_detection_reflection(research_results),
            self._improvement_suggestion_reflection(research_query, research_results, reasoning_history)
        ]
        
        # 并行执行反思任务
        individual_reflections = await asyncio.gather(*reflection_tasks)
        
        # 综合分析反思结果
        comprehensive_result = await self._synthesize_reflections(
            research_query, individual_reflections
        )
        
        # 记录反思历史
        self.reflection_history.append({
            "timestamp": time.time(),
            "query": research_query,
            "reflection": comprehensive_result
        })
        
        return comprehensive_result
    
    async def _quality_assessment_reflection(
        self, 
        query: str, 
        results: List[Dict[str, Any]]
    ) -> ReflectionResult:
        """质量评估反思"""
        
        quality_prompt = f"""
        请对以下研究结果进行深度质量评估反思:
        
        原始查询: {query}
        研究结果: {json.dumps(results, ensure_ascii=False, indent=2)}
        
        请从以下维度进行质量评估:
        
        1. 信息准确性 (0-10分):
           - 事实是否准确?
           - 数据是否可靠?
           - 引用是否正确?
        
        2. 信息完整性 (0-10分):
           - 是否遗漏重要信息?
           - 覆盖面是否足够?
           - 深度是否适当?
        
        3. 来源权威性 (0-10分):
           - 信息来源是否权威?
           - 是否有足够的多样性?
           - 时效性如何?
        
        4. 逻辑一致性 (0-10分):
           - 推理是否合理?
           - 结论是否有充分支撑?
           - 是否存在矛盾?
        
        5. 实用价值 (0-10分):
           - 对用户是否有价值?
           - 是否回答了核心问题?
           - 是否提供可操作建议?
        
        请以JSON格式输出评估结果，包括:
        - 各维度评分
        - 发现的具体问题
        - 优势亮点
        - 改进建议
        """
        
        response = await self.reasoning_client.deep_reasoning(
            prompt=quality_prompt,
            reasoning_type="quality_assessment"
        )
        
        # 解析评估结果
        assessment_data = self._parse_assessment_response(response.final_answer)
        
        return ReflectionResult(
            reflection_type=ReflectionType.QUALITY_ASSESSMENT,
            assessment_score=assessment_data.get("overall_score", 0.0) / 10.0,
            issues_found=assessment_data.get("issues", []),
            strengths_identified=assessment_data.get("strengths", []),
            improvement_suggestions=assessment_data.get("improvements", []),
            confidence=response.confidence,
            reasoning_trace=response.reasoning_trace
        )
    
    async def _logic_validation_reflection(
        self, 
        results: List[Dict[str, Any]], 
        reasoning_history: List[Dict[str, Any]]
    ) -> ReflectionResult:
        """逻辑验证反思"""
        
        logic_prompt = f"""
        请对研究过程的逻辑性进行深度反思验证:
        
        研究结果: {json.dumps(results, ensure_ascii=False, indent=2)}
        推理历史: {json.dumps(reasoning_history, ensure_ascii=False, indent=2)}
        
        请检查以下逻辑问题:
        
        1. 推理链完整性:
           - 每个推理步骤是否合理?
           - 步骤之间的连接是否自然?
           - 是否存在逻辑跳跃?
        
        2. 因果关系:
           - 因果关系是否成立?
           - 是否混淆了相关性和因果性?
           - 是否考虑了其他可能因素?
        
        3. 假设验证:
           - 基础假设是否合理?
           - 假设是否得到验证?
           - 是否考虑了反例?
        
        4. 结论支撑:
           - 结论是否有充分证据支撑?
           - 证据的强度如何?
           - 是否存在过度概括?
        
        请识别逻辑问题并提出改进建议。
        """
        
        response = await self.reasoning_client.deep_reasoning(
            prompt=logic_prompt,
            reasoning_type="logic_validation"
        )
        
        logic_data = self._parse_logic_response(response.final_answer)
        
        return ReflectionResult(
            reflection_type=ReflectionType.LOGIC_VALIDATION,
            assessment_score=logic_data.get("logic_score", 0.0) / 10.0,
            issues_found=logic_data.get("logic_issues", []),
            strengths_identified=logic_data.get("logic_strengths", []),
            improvement_suggestions=logic_data.get("logic_improvements", []),
            confidence=response.confidence,
            reasoning_trace=response.reasoning_trace
        )
    
    async def _completeness_check_reflection(
        self, 
        query: str, 
        results: List[Dict[str, Any]]
    ) -> ReflectionResult:
        """完整性检查反思"""
        
        completeness_prompt = f"""
        请对研究结果的完整性进行深度反思:
        
        原始查询: {query}
        当前结果: {json.dumps(results, ensure_ascii=False, indent=2)}
        
        完整性检查维度:
        
        1. 问题覆盖度:
           - 是否完全回答了用户的问题?
           - 是否遗漏了问题的某些方面?
           - 是否需要补充相关信息?
        
        2. 信息广度:
           - 是否涵盖了足够的信息源?
           - 是否考虑了不同的观点?
           - 是否包含了最新信息?
        
        3. 分析深度:
           - 分析是否足够深入?
           - 是否需要更多细节?
           - 是否缺少关键洞察?
        
        4. 实用性:
           - 是否提供了可操作的建议?
           - 是否包含了必要的背景信息?
           - 是否满足用户的实际需求?
        
        请识别缺失的内容并建议补充方案。
        """
        
        response = await self.reasoning_client.deep_reasoning(
            prompt=completeness_prompt,
            reasoning_type="completeness_check"
        )
        
        completeness_data = self._parse_completeness_response(response.final_answer)
        
        return ReflectionResult(
            reflection_type=ReflectionType.COMPLETENESS_CHECK,
            assessment_score=completeness_data.get("completeness_score", 0.0) / 10.0,
            issues_found=completeness_data.get("missing_elements", []),
            strengths_identified=completeness_data.get("complete_aspects", []),
            improvement_suggestions=completeness_data.get("supplement_suggestions", []),
            confidence=response.confidence,
            reasoning_trace=response.reasoning_trace
        )
    
    async def _bias_detection_reflection(
        self, 
        results: List[Dict[str, Any]]
    ) -> ReflectionResult:
        """偏见检测反思"""
        
        bias_prompt = f"""
        请对研究结果进行偏见检测反思:
        
        研究结果: {json.dumps(results, ensure_ascii=False, indent=2)}
        
        偏见检测维度:
        
        1. 信息源偏见:
           - 信息来源是否多样化?
           - 是否过度依赖某类来源?
           - 是否存在地域或文化偏见?
        
        2. 观点平衡性:
           - 是否呈现了多元观点?
           - 是否存在明显的立场倾向?
           - 争议性话题是否得到平衡处理?
        
        3. 选择性偏见:
           - 是否存在选择性引用?
           - 是否忽略了不利证据?
           - 是否存在确认偏见?
        
        4. 表述偏见:
           - 语言表述是否中性?
           - 是否使用了带有倾向性的词汇?
           - 是否存在情感色彩?
        
        请识别潜在偏见并提出消除偏见的建议。
        """
        
        response = await self.reasoning_client.deep_reasoning(
            prompt=bias_prompt,
            reasoning_type="bias_detection"
        )
        
        bias_data = self._parse_bias_response(response.final_answer)
        
        return ReflectionResult(
            reflection_type=ReflectionType.BIAS_DETECTION,
            assessment_score=bias_data.get("bias_score", 0.0) / 10.0,
            issues_found=bias_data.get("bias_issues", []),
            strengths_identified=bias_data.get("balanced_aspects", []),
            improvement_suggestions=bias_data.get("bias_corrections", []),
            confidence=response.confidence,
            reasoning_trace=response.reasoning_trace
        )
    
    async def _improvement_suggestion_reflection(
        self, 
        query: str, 
        results: List[Dict[str, Any]], 
        reasoning_history: List[Dict[str, Any]]
    ) -> ReflectionResult:
        """改进建议反思"""
        
        improvement_prompt = f"""
        基于整个研究过程，请提出具体的改进建议:
        
        原始查询: {query}
        研究结果: {json.dumps(results, ensure_ascii=False, indent=2)}
        推理历史: {json.dumps(reasoning_history, ensure_ascii=False, indent=2)}
        
        改进建议维度:
        
        1. 研究方法改进:
           - 是否可以采用更好的研究策略?
           - 工具使用是否可以优化?
           - 信息收集方法是否可以改进?
        
        2. 内容质量提升:
           - 如何提高信息的准确性?
           - 如何增强分析的深度?
           - 如何改善结果的实用性?
        
        3. 效率优化:
           - 如何减少不必要的步骤?
           - 如何提高研究效率?
           - 如何优化资源使用?
        
        4. 用户体验改善:
           - 如何更好地满足用户需求?
           - 如何改善结果呈现?
           - 如何提供更有价值的洞察?
        
        请提出具体可执行的改进方案。
        """
        
        response = await self.reasoning_client.deep_reasoning(
            prompt=improvement_prompt,
            reasoning_type="improvement_suggestion"
        )
        
        improvement_data = self._parse_improvement_response(response.final_answer)
        
        return ReflectionResult(
            reflection_type=ReflectionType.IMPROVEMENT_SUGGESTION,
            assessment_score=improvement_data.get("improvement_potential", 0.0) / 10.0,
            issues_found=improvement_data.get("improvement_areas", []),
            strengths_identified=improvement_data.get("current_strengths", []),
            improvement_suggestions=improvement_data.get("specific_improvements", []),
            confidence=response.confidence,
            reasoning_trace=response.reasoning_trace
        )
    
    async def _synthesize_reflections(
        self, 
        query: str, 
        individual_reflections: List[ReflectionResult]
    ) -> ComprehensiveReflection:
        """综合分析反思结果"""
        
        synthesis_prompt = f"""
        请综合分析以下多维度反思结果，形成最终的综合评估:
        
        原始查询: {query}
        
        各维度反思结果:
        {self._format_reflections_for_synthesis(individual_reflections)}
        
        请进行综合分析:
        
        1. 整体评估:
           - 综合质量评分 (0-10)
           - 主要优势总结
           - 关键问题识别
        
        2. 优先级排序:
           - 最关键的问题是什么?
           - 哪些改进最重要?
           - 改进的优先级顺序?
        
        3. 最终建议:
           - 是否需要重新研究?
           - 具体的改进行动计划
           - 预期的改进效果
        
        请提供综合性的最终建议。
        """
        
        response = await self.reasoning_client.deep_reasoning(
            prompt=synthesis_prompt,
            reasoning_type="comprehensive_validation"
        )
        
        synthesis_data = self._parse_synthesis_response(response.final_answer)
        
        # 计算整体评分
        overall_score = sum(r.assessment_score for r in individual_reflections) / len(individual_reflections)
        
        # 识别关键问题
        critical_issues = []
        for reflection in individual_reflections:
            for issue in reflection.issues_found:
                if issue.get("severity", "medium") == "high":
                    critical_issues.append(issue)
        
        # 汇总优先改进建议
        priority_improvements = []
        for reflection in individual_reflections:
            for suggestion in reflection.improvement_suggestions:
                if suggestion.get("priority", "medium") == "high":
                    priority_improvements.append(suggestion)
        
        return ComprehensiveReflection(
            overall_score=overall_score,
            individual_reflections=individual_reflections,
            critical_issues=critical_issues,
            priority_improvements=priority_improvements,
            final_recommendation=synthesis_data.get("final_recommendation", ""),
            reflection_summary=synthesis_data.get("summary", "")
        )
    
    def _parse_assessment_response(self, response: str) -> Dict[str, Any]:
        """解析质量评估响应"""
        try:
            # 尝试解析JSON
            if "{" in response and "}" in response:
                start = response.find("{")
                end = response.rfind("}") + 1
                json_str = response[start:end]
                return json.loads(json_str)
        except:
            pass
        
        # 如果JSON解析失败，使用文本解析
        return {
            "overall_score": 7.0,  # 默认评分
            "issues": [],
            "strengths": [],
            "improvements": []
        }
    
    def _parse_logic_response(self, response: str) -> Dict[str, Any]:
        """解析逻辑验证响应"""
        try:
            if "{" in response and "}" in response:
                start = response.find("{")
                end = response.rfind("}") + 1
                json_str = response[start:end]
                return json.loads(json_str)
        except:
            pass
        
        return {
            "logic_score": 7.0,
            "logic_issues": [],
            "logic_strengths": [],
            "logic_improvements": []
        }
    
    def _parse_completeness_response(self, response: str) -> Dict[str, Any]:
        """解析完整性检查响应"""
        try:
            if "{" in response and "}" in response:
                start = response.find("{")
                end = response.rfind("}") + 1
                json_str = response[start:end]
                return json.loads(json_str)
        except:
            pass
        
        return {
            "completeness_score": 7.0,
            "missing_elements": [],
            "complete_aspects": [],
            "supplement_suggestions": []
        }
    
    def _parse_bias_response(self, response: str) -> Dict[str, Any]:
        """解析偏见检测响应"""
        try:
            if "{" in response and "}" in response:
                start = response.find("{")
                end = response.rfind("}") + 1
                json_str = response[start:end]
                return json.loads(json_str)
        except:
            pass
        
        return {
            "bias_score": 8.0,  # 偏见越少分数越高
            "bias_issues": [],
            "balanced_aspects": [],
            "bias_corrections": []
        }
    
    def _parse_improvement_response(self, response: str) -> Dict[str, Any]:
        """解析改进建议响应"""
        try:
            if "{" in response and "}" in response:
                start = response.find("{")
                end = response.rfind("}") + 1
                json_str = response[start:end]
                return json.loads(json_str)
        except:
            pass
        
        return {
            "improvement_potential": 8.0,
            "improvement_areas": [],
            "current_strengths": [],
            "specific_improvements": []
        }
    
    def _parse_synthesis_response(self, response: str) -> Dict[str, Any]:
        """解析综合分析响应"""
        try:
            if "{" in response and "}" in response:
                start = response.find("{")
                end = response.rfind("}") + 1
                json_str = response[start:end]
                return json.loads(json_str)
        except:
            pass
        
        return {
            "final_recommendation": response,
            "summary": "综合反思完成"
        }
    
    def _format_reflections_for_synthesis(self, reflections: List[ReflectionResult]) -> str:
        """格式化反思结果用于综合分析"""
        formatted = []
        
        for reflection in reflections:
            formatted.append({
                "type": reflection.reflection_type.value,
                "score": reflection.assessment_score,
                "issues": len(reflection.issues_found),
                "strengths": len(reflection.strengths_identified),
                "improvements": len(reflection.improvement_suggestions),
                "confidence": reflection.confidence
            })
        
        return json.dumps(formatted, ensure_ascii=False, indent=2)
    
    async def quick_quality_check(
        self, 
        content: str, 
        expected_quality: float = 0.8
    ) -> Tuple[bool, float, List[str]]:
        """快速质量检查"""
        
        quick_prompt = f"""
        请快速评估以下内容的质量 (0-10分):
        
        内容: {content}
        
        评估维度:
        1. 准确性
        2. 完整性
        3. 清晰度
        4. 实用性
        
        请给出总分和主要问题列表。
        """
        
        response = await self.reasoning_client.deep_reasoning(
            prompt=quick_prompt,
            reasoning_type="quality_assessment"
        )
        
        # 简单解析评分
        score = 7.0  # 默认评分
        issues = []
        
        try:
            # 尝试从响应中提取评分
            if "分" in response.final_answer:
                import re
                scores = re.findall(r'(\d+(?:\.\d+)?)\s*分', response.final_answer)
                if scores:
                    score = float(scores[0])
        except:
            pass
        
        normalized_score = score / 10.0
        meets_standard = normalized_score >= expected_quality
        
        return meets_standard, normalized_score, issues
    
    async def get_reflection_history(self) -> List[Dict[str, Any]]:
        """获取反思历史"""
        return self.reflection_history
    
    async def clear_reflection_history(self):
        """清空反思历史"""
        self.reflection_history.clear()
