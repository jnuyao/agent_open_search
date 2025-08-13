from typing import List, Dict, Any, Optional, Callable
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
import asyncio
import json

from .reasoning_engine import reasoning_engine, ReasoningStep, ReflectionResult
from .quality_checker import quality_checker, QualityAssessment
from .llm_integration import llm

class CheckpointType(Enum):
    QUERY_ANALYSIS = "query_analysis"
    DATA_COLLECTION = "data_collection"
    CONTENT_ANALYSIS = "content_analysis"
    REASONING_VALIDATION = "reasoning_validation"
    QUALITY_GATE = "quality_gate"
    FINAL_REVIEW = "final_review"

class CheckpointStatus(Enum):
    PENDING = "pending"
    PASSED = "passed"
    FAILED = "failed"
    REQUIRES_REVISION = "requires_revision"

@dataclass
class CheckpointResult:
    checkpoint_type: CheckpointType
    status: CheckpointStatus
    score: float
    feedback: str
    issues_found: List[str]
    recommendations: List[str]
    data: Dict[str, Any]
    timestamp: datetime

@dataclass
class RevisionPlan:
    target_checkpoint: CheckpointType
    revision_actions: List[str]
    expected_improvements: List[str]
    priority: str  # high/medium/low
    estimated_effort: str

class CheckpointSystem:
    def __init__(self):
        self.checkpoint_thresholds = {
            CheckpointType.QUERY_ANALYSIS: 0.7,
            CheckpointType.DATA_COLLECTION: 0.6,
            CheckpointType.CONTENT_ANALYSIS: 0.75,
            CheckpointType.REASONING_VALIDATION: 0.8,
            CheckpointType.QUALITY_GATE: 0.85,
            CheckpointType.FINAL_REVIEW: 0.9
        }
        
        self.checkpoint_callbacks: Dict[CheckpointType, List[Callable]] = {}

    async def execute_checkpoint(self, 
                               checkpoint_type: CheckpointType,
                               data: Dict[str, Any],
                               context: Dict[str, Any] = None) -> CheckpointResult:
        """执行特定检查点"""
        
        context = context or {}
        
        checkpoint_methods = {
            CheckpointType.QUERY_ANALYSIS: self._check_query_analysis,
            CheckpointType.DATA_COLLECTION: self._check_data_collection,
            CheckpointType.CONTENT_ANALYSIS: self._check_content_analysis,
            CheckpointType.REASONING_VALIDATION: self._check_reasoning_validation,
            CheckpointType.QUALITY_GATE: self._check_quality_gate,
            CheckpointType.FINAL_REVIEW: self._check_final_review
        }
        
        check_method = checkpoint_methods.get(checkpoint_type)
        if not check_method:
            raise ValueError(f"Unknown checkpoint type: {checkpoint_type}")
        
        result = await check_method(data, context)
        
        # 触发回调
        await self._trigger_callbacks(checkpoint_type, result)
        
        return result

    async def _check_query_analysis(self, data: Dict[str, Any], context: Dict[str, Any]) -> CheckpointResult:
        """检查查询分析质量"""
        
        research_query = data.get("research_query")
        expanded_keywords = data.get("expanded_keywords", [])
        research_scope = data.get("research_scope", "")
        
        if not research_query:
            return CheckpointResult(
                checkpoint_type=CheckpointType.QUERY_ANALYSIS,
                status=CheckpointStatus.FAILED,
                score=0.0,
                feedback="Missing research query",
                issues_found=["No research query provided"],
                recommendations=["Provide a clear research query"],
                data={},
                timestamp=datetime.now()
            )
        
        # 评估查询分析质量
        analysis_prompt = f"""
        请评估以下查询分析的质量：
        
        原始查询：{research_query}
        扩展关键词：{expanded_keywords}
        研究范围：{research_scope}
        
        评估标准：
        1. 关键词扩展的相关性和完整性
        2. 研究范围的清晰度和合理性
        3. 查询理解的准确性
        4. 研究方向的可行性
        
        以JSON格式返回：
        {{
            "score": 0.85,
            "feedback": "查询分析质量评估",
            "issues": ["问题1", "问题2"],
            "recommendations": ["建议1", "建议2"]
        }}
        """
        
        try:
            response = await llm._call_openai(analysis_prompt)
            assessment = json.loads(response.content)
            
            score = float(assessment.get("score", 0.5))
            threshold = self.checkpoint_thresholds[CheckpointType.QUERY_ANALYSIS]
            
            status = CheckpointStatus.PASSED if score >= threshold else CheckpointStatus.REQUIRES_REVISION
            
            return CheckpointResult(
                checkpoint_type=CheckpointType.QUERY_ANALYSIS,
                status=status,
                score=score,
                feedback=assessment.get("feedback", ""),
                issues_found=assessment.get("issues", []),
                recommendations=assessment.get("recommendations", []),
                data={"threshold": threshold, "analysis": assessment},
                timestamp=datetime.now()
            )
            
        except Exception as e:
            return CheckpointResult(
                checkpoint_type=CheckpointType.QUERY_ANALYSIS,
                status=CheckpointStatus.FAILED,
                score=0.3,
                feedback=f"Analysis error: {str(e)}",
                issues_found=["Failed to analyze query"],
                recommendations=["Review query analysis process"],
                data={},
                timestamp=datetime.now()
            )

    async def _check_data_collection(self, data: Dict[str, Any], context: Dict[str, Any]) -> CheckpointResult:
        """检查数据收集质量"""
        
        collected_sources = data.get("sources", [])
        source_diversity = data.get("source_diversity", 0)
        coverage_score = data.get("coverage_score", 0)
        
        # 评估数据收集质量
        collection_score = 0.0
        issues = []
        recommendations = []
        
        # 检查源数量
        if len(collected_sources) < 3:
            issues.append("Insufficient number of sources")
            recommendations.append("Collect more diverse sources")
        else:
            collection_score += 0.3
        
        # 检查源多样性
        if source_diversity < 0.5:
            issues.append("Low source diversity")
            recommendations.append("Include sources from different types and perspectives")
        else:
            collection_score += 0.4
        
        # 检查覆盖度
        if coverage_score < 0.6:
            issues.append("Incomplete topic coverage")
            recommendations.append("Expand search to cover missing aspects")
        else:
            collection_score += 0.3
        
        threshold = self.checkpoint_thresholds[CheckpointType.DATA_COLLECTION]
        status = CheckpointStatus.PASSED if collection_score >= threshold else CheckpointStatus.REQUIRES_REVISION
        
        return CheckpointResult(
            checkpoint_type=CheckpointType.DATA_COLLECTION,
            status=status,
            score=collection_score,
            feedback=f"Data collection assessment: {len(collected_sources)} sources with {source_diversity:.2f} diversity",
            issues_found=issues,
            recommendations=recommendations,
            data={"sources_count": len(collected_sources), "diversity": source_diversity},
            timestamp=datetime.now()
        )

    async def _check_content_analysis(self, data: Dict[str, Any], context: Dict[str, Any]) -> CheckpointResult:
        """检查内容分析质量"""
        
        content_analyses = data.get("content_analyses", [])
        research_query = context.get("research_query", "")
        
        if not content_analyses:
            return CheckpointResult(
                checkpoint_type=CheckpointType.CONTENT_ANALYSIS,
                status=CheckpointStatus.FAILED,
                score=0.0,
                feedback="No content analyses provided",
                issues_found=["Missing content analyses"],
                recommendations=["Perform content analysis on collected sources"],
                data={},
                timestamp=datetime.now()
            )
        
        # 计算平均可信度分数
        avg_credibility = sum(analysis.credibility_score for analysis in content_analyses) / len(content_analyses)
        
        # 检查关键点提取质量
        total_key_points = sum(len(analysis.key_points) for analysis in content_analyses)
        key_points_score = min(1.0, total_key_points / (len(content_analyses) * 3))  # 期望每个分析至少3个关键点
        
        # 综合评分
        analysis_score = (avg_credibility / 10.0 * 0.6) + (key_points_score * 0.4)
        
        issues = []
        recommendations = []
        
        if avg_credibility < 6.0:
            issues.append("Low average source credibility")
            recommendations.append("Include more authoritative sources")
        
        if key_points_score < 0.5:
            issues.append("Insufficient key points extracted")
            recommendations.append("Improve key point extraction process")
        
        threshold = self.checkpoint_thresholds[CheckpointType.CONTENT_ANALYSIS]
        status = CheckpointStatus.PASSED if analysis_score >= threshold else CheckpointStatus.REQUIRES_REVISION
        
        return CheckpointResult(
            checkpoint_type=CheckpointType.CONTENT_ANALYSIS,
            status=status,
            score=analysis_score,
            feedback=f"Content analysis: {len(content_analyses)} analyses with avg credibility {avg_credibility:.1f}",
            issues_found=issues,
            recommendations=recommendations,
            data={"avg_credibility": avg_credibility, "key_points_score": key_points_score},
            timestamp=datetime.now()
        )

    async def _check_reasoning_validation(self, data: Dict[str, Any], context: Dict[str, Any]) -> CheckpointResult:
        """检查推理验证质量"""
        
        reasoning_steps = data.get("reasoning_steps", [])
        reflection_result = data.get("reflection_result")
        research_query = context.get("research_query", "")
        
        if not reasoning_steps:
            return CheckpointResult(
                checkpoint_type=CheckpointType.REASONING_VALIDATION,
                status=CheckpointStatus.FAILED,
                score=0.0,
                feedback="No reasoning steps provided",
                issues_found=["Missing reasoning analysis"],
                recommendations=["Perform multi-perspective reasoning analysis"],
                data={},
                timestamp=datetime.now()
            )
        
        # 评估推理质量
        reasoning_quality_score = 0.0
        issues = []
        recommendations = []
        
        # 检查推理步骤数量和多样性
        reasoning_types = set(step.reasoning_type for step in reasoning_steps)
        if len(reasoning_types) < 2:
            issues.append("Limited reasoning perspectives")
            recommendations.append("Include multiple reasoning approaches (logical, causal, critical)")
        else:
            reasoning_quality_score += 0.3
        
        # 检查置信度
        avg_confidence = len([s for s in reasoning_steps if s.confidence.value in ['high', 'very_high']]) / len(reasoning_steps)
        if avg_confidence < 0.5:
            issues.append("Low reasoning confidence")
            recommendations.append("Strengthen reasoning with better evidence")
        else:
            reasoning_quality_score += 0.3
        
        # 检查反思质量
        if reflection_result and reflection_result.reasoning_quality_score > 0.7:
            reasoning_quality_score += 0.4
        else:
            issues.append("Insufficient reflection quality")
            recommendations.append("Improve reflection and self-criticism")
        
        threshold = self.checkpoint_thresholds[CheckpointType.REASONING_VALIDATION]
        status = CheckpointStatus.PASSED if reasoning_quality_score >= threshold else CheckpointStatus.REQUIRES_REVISION
        
        return CheckpointResult(
            checkpoint_type=CheckpointType.REASONING_VALIDATION,
            status=status,
            score=reasoning_quality_score,
            feedback=f"Reasoning validation: {len(reasoning_steps)} steps with {len(reasoning_types)} perspectives",
            issues_found=issues,
            recommendations=recommendations,
            data={"reasoning_types": list(reasoning_types), "avg_confidence": avg_confidence},
            timestamp=datetime.now()
        )

    async def _check_quality_gate(self, data: Dict[str, Any], context: Dict[str, Any]) -> CheckpointResult:
        """质量门检查"""
        
        draft_content = data.get("draft_content", "")
        research_query = context.get("research_query", "")
        
        if not draft_content:
            return CheckpointResult(
                checkpoint_type=CheckpointType.QUALITY_GATE,
                status=CheckpointStatus.FAILED,
                score=0.0,
                feedback="No draft content provided",
                issues_found=["Missing draft content"],
                recommendations=["Generate draft content before quality gate"],
                data={},
                timestamp=datetime.now()
            )
        
        # 使用质量检查器进行全面评估
        quality_assessment = await quality_checker.assess_content_quality(draft_content, research_query)
        
        threshold = self.checkpoint_thresholds[CheckpointType.QUALITY_GATE]
        status = CheckpointStatus.PASSED if quality_assessment.overall_score >= threshold else CheckpointStatus.REQUIRES_REVISION
        
        return CheckpointResult(
            checkpoint_type=CheckpointType.QUALITY_GATE,
            status=status,
            score=quality_assessment.overall_score,
            feedback=f"Quality gate: {quality_assessment.quality_level} quality ({quality_assessment.overall_score:.2f})",
            issues_found=quality_assessment.critical_gaps,
            recommendations=quality_assessment.improvement_plan,
            data={"quality_assessment": quality_assessment},
            timestamp=datetime.now()
        )

    async def _check_final_review(self, data: Dict[str, Any], context: Dict[str, Any]) -> CheckpointResult:
        """最终审查检查"""
        
        final_report = data.get("final_report")
        research_query = context.get("research_query", "")
        
        if not final_report:
            return CheckpointResult(
                checkpoint_type=CheckpointType.FINAL_REVIEW,
                status=CheckpointStatus.FAILED,
                score=0.0,
                feedback="No final report provided",
                issues_found=["Missing final report"],
                recommendations=["Generate final report"],
                data={},
                timestamp=datetime.now()
            )
        
        # 最终审查提示
        review_prompt = f"""
        请对以下研究报告进行最终审查：
        
        研究查询：{research_query}
        报告标题：{final_report.title}
        执行摘要：{final_report.executive_summary[:500]}...
        
        最终审查标准：
        1. 报告是否完全回答了研究问题
        2. 结论是否有充分支撑
        3. 报告结构是否清晰专业
        4. 引用和参考是否完整
        5. 整体质量是否达到发布标准
        
        以JSON格式返回：
        {{
            "score": 0.92,
            "feedback": "最终审查反馈",
            "issues": ["问题1", "问题2"],
            "recommendations": ["建议1", "建议2"],
            "publication_ready": true
        }}
        """
        
        try:
            response = await llm._call_openai(review_prompt)
            review_data = json.loads(response.content)
            
            score = float(review_data.get("score", 0.7))
            threshold = self.checkpoint_thresholds[CheckpointType.FINAL_REVIEW]
            
            status = CheckpointStatus.PASSED if score >= threshold else CheckpointStatus.REQUIRES_REVISION
            
            return CheckpointResult(
                checkpoint_type=CheckpointType.FINAL_REVIEW,
                status=status,
                score=score,
                feedback=review_data.get("feedback", ""),
                issues_found=review_data.get("issues", []),
                recommendations=review_data.get("recommendations", []),
                data={"publication_ready": review_data.get("publication_ready", False)},
                timestamp=datetime.now()
            )
            
        except Exception as e:
            return CheckpointResult(
                checkpoint_type=CheckpointType.FINAL_REVIEW,
                status=CheckpointStatus.FAILED,
                score=0.5,
                feedback=f"Review error: {str(e)}",
                issues_found=["Failed to complete final review"],
                recommendations=["Manual review required"],
                data={},
                timestamp=datetime.now()
            )

    async def create_revision_plan(self, failed_checkpoints: List[CheckpointResult]) -> List[RevisionPlan]:
        """创建修订计划"""
        
        revision_plans = []
        
        for checkpoint in failed_checkpoints:
            if checkpoint.status in [CheckpointStatus.FAILED, CheckpointStatus.REQUIRES_REVISION]:
                
                # 确定优先级
                priority = "high" if checkpoint.score < 0.5 else "medium"
                
                # 估算工作量
                effort = "high" if len(checkpoint.issues_found) > 3 else "medium"
                
                plan = RevisionPlan(
                    target_checkpoint=checkpoint.checkpoint_type,
                    revision_actions=checkpoint.recommendations,
                    expected_improvements=[f"Improve {checkpoint.checkpoint_type.value} score to >{self.checkpoint_thresholds[checkpoint.checkpoint_type]}"],
                    priority=priority,
                    estimated_effort=effort
                )
                
                revision_plans.append(plan)
        
        # 按优先级排序
        revision_plans.sort(key=lambda x: (x.priority == "high", x.priority == "medium"))
        
        return revision_plans

    async def execute_checkpoint_pipeline(self, 
                                        research_data: Dict[str, Any],
                                        context: Dict[str, Any]) -> Dict[str, Any]:
        """执行完整的检查点管道"""
        
        checkpoint_results = {}
        failed_checkpoints = []
        
        # 按顺序执行检查点
        checkpoint_order = [
            CheckpointType.QUERY_ANALYSIS,
            CheckpointType.DATA_COLLECTION,
            CheckpointType.CONTENT_ANALYSIS,
            CheckpointType.REASONING_VALIDATION,
            CheckpointType.QUALITY_GATE,
            CheckpointType.FINAL_REVIEW
        ]
        
        for checkpoint_type in checkpoint_order:
            try:
                result = await self.execute_checkpoint(checkpoint_type, research_data, context)
                checkpoint_results[checkpoint_type.value] = result
                
                if result.status in [CheckpointStatus.FAILED, CheckpointStatus.REQUIRES_REVISION]:
                    failed_checkpoints.append(result)
                    
                    # 如果是关键检查点失败，可能需要停止
                    if checkpoint_type in [CheckpointType.QUERY_ANALYSIS, CheckpointType.FINAL_REVIEW] and result.status == CheckpointStatus.FAILED:
                        break
                        
            except Exception as e:
                print(f"Checkpoint {checkpoint_type} error: {e}")
                failed_checkpoints.append(CheckpointResult(
                    checkpoint_type=checkpoint_type,
                    status=CheckpointStatus.FAILED,
                    score=0.0,
                    feedback=f"Checkpoint execution failed: {str(e)}",
                    issues_found=[f"System error in {checkpoint_type.value}"],
                    recommendations=["Review system configuration"],
                    data={},
                    timestamp=datetime.now()
                ))
        
        # 创建修订计划
        revision_plans = await self.create_revision_plan(failed_checkpoints) if failed_checkpoints else []
        
        # 计算总体通过率
        passed_checkpoints = [r for r in checkpoint_results.values() if r.status == CheckpointStatus.PASSED]
        pass_rate = len(passed_checkpoints) / len(checkpoint_results) if checkpoint_results else 0
        
        return {
            "checkpoint_results": checkpoint_results,
            "failed_checkpoints": failed_checkpoints,
            "revision_plans": revision_plans,
            "pass_rate": pass_rate,
            "overall_status": "passed" if pass_rate >= 0.8 else "requires_revision",
            "summary": f"Passed {len(passed_checkpoints)}/{len(checkpoint_results)} checkpoints"
        }

    async def _trigger_callbacks(self, checkpoint_type: CheckpointType, result: CheckpointResult):
        """触发检查点回调"""
        if checkpoint_type in self.checkpoint_callbacks:
            for callback in self.checkpoint_callbacks[checkpoint_type]:
                try:
                    await callback(result)
                except Exception as e:
                    print(f"Checkpoint callback error: {e}")

    def register_callback(self, checkpoint_type: CheckpointType, callback: Callable):
        """注册检查点回调"""
        if checkpoint_type not in self.checkpoint_callbacks:
            self.checkpoint_callbacks[checkpoint_type] = []
        self.checkpoint_callbacks[checkpoint_type].append(callback)

# 全局检查点系统实例
checkpoint_system = CheckpointSystem()