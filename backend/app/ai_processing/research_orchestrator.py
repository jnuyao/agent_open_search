import logging
from typing import List, Dict, Any, Optional, Callable, Coroutine
from dataclasses import dataclass
from datetime import datetime
import asyncio
import uuid
from enum import Enum
from sqlalchemy.orm import Session

from ..database import crud, database
from ..models.research import ResearchRequest
from .llm_integration import llm, ResearchQuery
from .content_analyzer import content_analyzer, ContentAnalysis, ResearchInsight
from .report_generator import report_generator, ResearchReport
from .reasoning_engine import reasoning_engine
from .quality_checker import quality_checker
from .checkpoint_system import checkpoint_system, CheckpointType
from ..data_sources.data_orchestrator import data_orchestrator

logger = logging.getLogger(__name__)

class ResearchStage(Enum):
    INITIALIZING = "initializing"
    ANALYZING_QUERY = "analyzing_query"
    PLANNING_RESEARCH = "planning_research"
    COLLECTING_DATA = "collecting_data"
    ANALYZING_CONTENT = "analyzing_content"
    PERFORMING_REASONING = "performing_reasoning"
    QUALITY_CHECKING = "quality_checking"
    GENERATING_INSIGHTS = "generating_insights"
    CREATING_REPORT = "creating_report"
    FINAL_VALIDATION = "final_validation"
    COMPLETED = "completed"
    FAILED = "failed"

@dataclass
class ResearchProgress:
    session_id: str
    stage: ResearchStage
    progress_percentage: int
    current_step: str
    details: Dict[str, Any]
    timestamp: datetime

# The ResearchSession dataclass has been removed as its state is now managed
# by the database via SQLAlchemy models and CRUD operations.

class ResearchOrchestrator:
    def __init__(self):
        self.progress_callbacks: Dict[str, List[Callable]] = {}
        # The active_sessions dictionary is now replaced by the database.

    async def start_research_session(self,
                                   db: Session,
                                   query: str,
                                   options: Optional[Dict[str, Any]] = None,
                                   progress_callback: Optional[Callable[[Any], Coroutine[Any, Any, None]]] = None) -> str:
        """Starts a new research session and saves it to the database."""
        
        session_id = str(uuid.uuid4())
        options = options or {}

        # Create research record in the database using the session from the API endpoint
        crud.create_research(db, session_id=session_id, query=query, options=options)
        
        # Register progress callback
        if progress_callback:
            if session_id not in self.progress_callbacks:
                self.progress_callbacks[session_id] = []
            self.progress_callbacks[session_id].append(progress_callback)
        
        # Start the background research task, which will create its own DB session
        asyncio.create_task(self._execute_research_pipeline(session_id, query, options))
        
        return session_id

    async def _execute_research_pipeline(self, session_id: str, query: str, options: Dict[str, Any]):
        """Executes the research pipeline, managing state via the database."""
        logger.info(f"[{session_id}] Starting research pipeline for query: '{query}'")
        db = database.SessionLocal()
        try:
            logger.info(f"[{session_id}] STAGE 1: Analyzing query and planning.")
            research_query = await self._stage_analyze_and_plan(db, session_id, query)
            if not research_query:
                raise Exception("Failed to analyze research query.")

            logger.info(f"[{session_id}] STAGE 2: Collecting data.")
            collected_data = await self._stage_collect_data(db, session_id, research_query)
            
            logger.info(f"[{session_id}] STAGE 3: Analyzing content.")
            content_analyses = await self._stage_analyze_content(db, session_id, query, collected_data)
            
            logger.info(f"[{session_id}] STAGE 4: Performing reasoning.")
            reasoning_results = await self._stage_perform_reasoning(db, session_id, query, content_analyses)

            logger.info(f"[{session_id}] STAGE 5: Performing quality check.")
            quality_results = await self._stage_quality_check(db, session_id, query, content_analyses, reasoning_results)

            logger.info(f"[{session_id}] STAGE 6: Generating insights.")
            insights = await self._stage_generate_insights(db, session_id, query, content_analyses, reasoning_results)
            
            logger.info(f"[{session_id}] STAGE 7: Creating final report.")
            final_report = await self._stage_create_report(db, session_id, query, content_analyses, insights, quality_results, options)

            logger.info(f"[{session_id}] STAGE 8: Performing final validation.")
            await self._stage_final_validation(db, session_id, query, final_report)
            
            logger.info(f"[{session_id}] Research pipeline completed successfully.")

        except Exception as e:
            logger.error(f"[{session_id}] Research pipeline error: {e}", exc_info=True)
            crud.update_research_status(db, session_id, ResearchStage.FAILED.value)
            await self._update_progress(session_id, ResearchStage.FAILED, 0, f"Research failed: {str(e)}")
        finally:
            db.close()

    async def _stage_analyze_and_plan(self, db: Session, session_id: str, original_query: str) -> ResearchQuery:
        """Pipeline Stage 1: Analyzes the user query and creates a research plan."""
        crud.update_research_status(db, session_id, ResearchStage.ANALYZING_QUERY.value)
        await self._update_progress(session_id, ResearchStage.ANALYZING_QUERY, 10, "Analyzing research query...")
        research_query = await llm.analyze_research_query(original_query)
        
        crud.update_research_status(db, session_id, ResearchStage.PLANNING_RESEARCH.value)
        await self._update_progress(session_id, ResearchStage.PLANNING_RESEARCH, 20, "Planning research strategy...")
        return research_query

    async def _stage_collect_data(self, db: Session, session_id: str, research_query: ResearchQuery) -> List[Dict[str, Any]]:
        """Pipeline Stage 2: Collects data from various sources."""
        crud.update_research_status(db, session_id, ResearchStage.COLLECTING_DATA.value)
        await self._update_progress(session_id, ResearchStage.COLLECTING_DATA, 30, "Collecting information from sources...")
        research_plan = await self._create_research_plan(research_query)
        return await self._simulate_data_collection(research_query, research_plan)

    async def _stage_analyze_content(self, db: Session, session_id: str, original_query: str, collected_data: List[Dict[str, Any]]) -> List[ContentAnalysis]:
        """Pipeline Stage 3: Analyzes collected content and runs the first checkpoint."""
        crud.update_research_status(db, session_id, ResearchStage.ANALYZING_CONTENT.value)
        await self._update_progress(session_id, ResearchStage.ANALYZING_CONTENT, 40, "Analyzing collected content...")
        analyses = [
            await content_analyzer.analyze_content(item["content"], item.get("source_url", ""))
            for item in collected_data
        ]
        
        checkpoint_result = await checkpoint_system.execute_checkpoint(
            CheckpointType.CONTENT_ANALYSIS,
            {"content_analyses": analyses},
            {"research_query": original_query}
        )
        if checkpoint_result.status.value == "failed":
            raise Exception(f"Content analysis checkpoint failed: {checkpoint_result.feedback}")
        
        return analyses

    async def _stage_perform_reasoning(self, db: Session, session_id: str, original_query: str, content_analyses: List[ContentAnalysis]) -> Dict[str, Any]:
        """Pipeline Stage 4: Performs reasoning and runs the second checkpoint."""
        crud.update_research_status(db, session_id, ResearchStage.PERFORMING_REASONING.value)
        await self._update_progress(session_id, ResearchStage.PERFORMING_REASONING, 55, "Performing multi-perspective reasoning...")
        all_key_points = [kp for analysis in content_analyses for kp in analysis.key_points]
        
        reasoning_steps = await reasoning_engine.multi_perspective_reasoning(original_query, all_key_points[:15])
        reflection_result = await reasoning_engine.reflect_on_reasoning(reasoning_steps)
        synthesized_reasoning = await reasoning_engine.synthesize_reasoning(reasoning_steps, reflection_result)
        
        results = {
            "reasoning_steps": reasoning_steps,
            "reflection_result": reflection_result,
            "synthesized_reasoning": synthesized_reasoning
        }

        reasoning_checkpoint = await checkpoint_system.execute_checkpoint(
            CheckpointType.REASONING_VALIDATION, results, {"research_query": original_query}
        )
        if reasoning_checkpoint.status.value == "failed":
            raise Exception(f"Reasoning validation checkpoint failed: {reasoning_checkpoint.feedback}")
            
        return results

    async def _stage_quality_check(self, db: Session, session_id: str, original_query: str, content_analyses: List[ContentAnalysis], reasoning_results: Dict[str, Any]) -> Dict[str, Any]:
        """Pipeline Stage 5: Performs quality checks and runs the third checkpoint."""
        crud.update_research_status(db, session_id, ResearchStage.QUALITY_CHECKING.value)
        await self._update_progress(session_id, ResearchStage.QUALITY_CHECKING, 70, "Performing quality assessment...")
        preliminary_content = await self._generate_preliminary_content(
            original_query, content_analyses, reasoning_results["reasoning_steps"], reasoning_results["reflection_result"]
        )
        quality_assessment = await quality_checker.assess_content_quality(preliminary_content, original_query)
        
        if quality_assessment.overall_score < 0.8:
            await self._update_progress(session_id, ResearchStage.QUALITY_CHECKING, 75, "Improving content quality...")
            preliminary_content, history = await quality_checker.iterative_quality_improvement(preliminary_content, original_query)
            quality_assessment = history[-1]

        await checkpoint_system.execute_checkpoint(
            CheckpointType.QUALITY_GATE,
            {"draft_content": preliminary_content},
            {"research_query": original_query}
        )
        
        return {"preliminary_content": preliminary_content, "quality_assessment": quality_assessment}

    async def _stage_generate_insights(self, db: Session, session_id: str, original_query: str, content_analyses: List[ContentAnalysis], reasoning_results: Dict[str, Any]) -> List[ResearchInsight]:
        """Pipeline Stage 6: Synthesizes final insights."""
        crud.update_research_status(db, session_id, ResearchStage.GENERATING_INSIGHTS.value)
        await self._update_progress(session_id, ResearchStage.GENERATING_INSIGHTS, 85, "Synthesizing final insights...")
        insights = await content_analyzer.synthesize_research_insights(content_analyses, original_query)
        
        return insights + [
            ResearchInsight(
                insight_type="reasoning_synthesis",
                content=reasoning_results["synthesized_reasoning"].get("synthesized_conclusion", ""),
                confidence=0.9,
                sources=["multi_perspective_reasoning"],
                timestamp=datetime.now()
            )
        ]

    async def _stage_create_report(self, db: Session, session_id: str, original_query: str, content_analyses: List[ContentAnalysis], insights: List[ResearchInsight], quality_results: Dict[str, Any], options: Dict[str, Any]) -> ResearchReport:
        """Pipeline Stage 7: Creates the final comprehensive report."""
        crud.update_research_status(db, session_id, ResearchStage.CREATING_REPORT.value)
        await self._update_progress(session_id, ResearchStage.CREATING_REPORT, 90, "Generating comprehensive research report...")
        final_report = await report_generator.generate_comprehensive_report(
            original_query, content_analyses, insights, options.get("template", "comprehensive")
        )
        
        final_report.metadata.update({
            "quality_score": quality_results["quality_assessment"].overall_score,
            "quality_level": quality_results["quality_assessment"].quality_level,
        })
        return final_report

    async def _stage_final_validation(self, db: Session, session_id: str, original_query: str, final_report: ResearchReport):
        """Pipeline Stage 8: Performs final validation and completes the session."""
        crud.update_research_status(db, session_id, ResearchStage.FINAL_VALIDATION.value)
        await self._update_progress(session_id, ResearchStage.FINAL_VALIDATION, 95, "Performing final validation...")
        final_checkpoint = await checkpoint_system.execute_checkpoint(
            CheckpointType.FINAL_REVIEW, {"final_report": final_report}, {"research_query": original_query}
        )

        if final_checkpoint.status.value == "failed":
            crud.update_research_status(db, session_id, "completed_with_issues")
            await self._update_progress(session_id, ResearchStage.COMPLETED, 100, f"Research completed with issues: {final_checkpoint.feedback}")
        else:
            crud.update_research_status(db, session_id, ResearchStage.COMPLETED.value)
            await self._update_progress(session_id, ResearchStage.COMPLETED, 100, "High-quality research completed successfully!")
        
        await self._save_report_to_database(db, session_id, final_report)

    async def _create_research_plan(self, research_query: ResearchQuery) -> Dict[str, Any]:
        """创建研究计划"""
        return {
            "keywords": research_query.expanded_keywords,
            "priority_areas": research_query.priority_areas,
            "estimated_sources": 5 + len(research_query.expanded_keywords),
            "complexity": research_query.estimated_complexity,
            "estimated_time": "15-30 minutes"
        }

    async def _simulate_data_collection(self, 
                                      research_query: ResearchQuery, 
                                      research_plan: Dict[str, Any]) -> List[Dict[str, Any]]:
        """模拟数据收集（实际应用中会调用真实的数据源）"""
        
        # 模拟收集的数据
        simulated_data = []
        
        for i, keyword in enumerate(research_query.expanded_keywords[:5]):
            # 为每个关键词生成模拟内容
            content = await self._generate_simulated_content(keyword, research_query.original_query)
            
            simulated_data.append({
                "source_url": f"https://example-source-{i+1}.com",
                "title": f"Research on {keyword}",
                "content": content,
                "source_type": "web",
                "collected_at": datetime.now().isoformat()
            })
        
        return simulated_data

    async def _generate_simulated_content(self, keyword: str, original_query: str) -> str:
        """生成模拟内容用于演示"""
        prompt = f"""
        Generate a realistic 300-400 word research content about "{keyword}" 
        in the context of "{original_query}". 
        
        The content should:
        1. Be informative and factual
        2. Include relevant details and examples
        3. Mention current trends or developments
        4. Be suitable for research analysis
        
        Write in a professional, informative style.
        """
        
        response = await llm._call_llm(prompt)
        return response.content

    async def _generate_preliminary_content(self, 
                                          research_query: str,
                                          content_analyses: List[ContentAnalysis],
                                          reasoning_steps: List,
                                          reflection_result) -> str:
        """生成初步报告内容用于质量检查"""
        
        # 汇总关键信息
        key_points = []
        for analysis in content_analyses:
            key_points.extend(analysis.key_points[:3])
        
        reasoning_conclusions = [step.conclusion for step in reasoning_steps]
        
        preliminary_prompt = f"""
        基于研究分析结果，生成初步的研究报告内容：
        
        研究查询：{research_query}
        
        关键发现：
        {chr(10).join(f"- {point}" for point in key_points[:10])}
        
        推理结论：
        {chr(10).join(f"- {conclusion}" for conclusion in reasoning_conclusions)}
        
        反思改进：{reflection_result.improved_conclusion if reflection_result else ""}
        
        请生成一个结构化的研究报告内容，包括：
        1. 执行摘要
        2. 主要发现
        3. 分析和讨论
        4. 结论和建议
        
        内容应该专业、准确、有逻辑性。
        """
        
        try:
            response = await llm._call_llm(preliminary_prompt)
            return response.content
        except Exception as e:
            print(f"Preliminary content generation error: {e}")
            # 返回基础内容
            return f"""
            # Research Report: {research_query}
            
            ## Executive Summary
            This report presents findings from comprehensive research on {research_query}.
            
            ## Key Findings
            {chr(10).join(f"- {point}" for point in key_points[:5])}
            
            ## Analysis
            Based on the collected evidence and multi-perspective reasoning analysis, 
            several important patterns and insights have emerged.
            
            ## Conclusions
            The research provides valuable insights into {research_query} with 
            implications for further study and practical applications.
            """

    async def _save_report_to_database(self, db: Session, session_id: str, report: ResearchReport):
        """Saves the final report to the database."""
        report_html = report_generator.format_report_as_html(report)
        crud.update_research_report(db, session_id=session_id, report=report, report_html=report_html)

    async def _update_progress(self,
                             session_id: str,
                             stage: ResearchStage,
                             percentage: int,
                             step_description: str,
                             details: Optional[Dict[str, Any]] = None):
        """Updates research progress and notifies clients via callbacks."""
        progress = ResearchProgress(
            session_id=session_id,
            stage=stage,
            progress_percentage=percentage,
            current_step=step_description,
            details=details or {},
            timestamp=datetime.now()
        )
        
        if session_id in self.progress_callbacks:
            for callback in self.progress_callbacks[session_id]:
                try:
                    await callback(progress)
                except Exception as e:
                    print(f"Progress callback error: {e}")

    def get_session_status(self, db: Session, session_id: str) -> Optional[Dict[str, Any]]:
        """Gets the status of a research session from the database."""
        research = crud.get_research(db, session_id)
        if not research:
            return None
        
        return {
            "session_id": research.session_id,
            "status": research.status,
            "report_available": bool(research.report),
            "created_at": research.created_at.isoformat(),
            "updated_at": research.updated_at.isoformat() if research.updated_at else None,
        }

    async def pause_session(self, db: Session, session_id: str) -> bool:
        """Pauses a research session."""
        research = crud.update_research_status(db, session_id, "paused")
        return research is not None

    async def resume_session(self, db: Session, session_id: str) -> bool:
        """Resumes a research session."""
        research = crud.update_research_status(db, session_id, "active")
        return research is not None

    async def cancel_session(self, db: Session, session_id: str) -> bool:
        """Cancels a research session."""
        research = crud.update_research_status(db, session_id, "cancelled")
        if research:
            if session_id in self.progress_callbacks:
                del self.progress_callbacks[session_id]
            return True
        return False

    def add_progress_callback(self, session_id: str, callback: Callable[[Any], Coroutine[Any, Any, None]]):
        """Adds a progress callback for a session."""
        if session_id not in self.progress_callbacks:
            self.progress_callbacks[session_id] = []
        self.progress_callbacks[session_id].append(callback)

    def remove_progress_callback(self, session_id: str, callback: Callable[[Any], Coroutine[Any, Any, None]]):
        """Removes a progress callback from a session."""
        if session_id in self.progress_callbacks:
            try:
                self.progress_callbacks[session_id].remove(callback)
            except ValueError:
                pass

# 全局研究协调器实例
research_orchestrator = ResearchOrchestrator()