"""
执行监控器
实时监控推理模型的执行过程和性能
"""

import asyncio
import time
import json
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
import logging

from .reasoning_client import ReasoningModelClient
from .planning_engine import ExecutionPlan, PlanStep


class ExecutionStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    PAUSED = "paused"
    CANCELLED = "cancelled"


class StepStatus(Enum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class ExecutionMetrics:
    """执行指标"""
    start_time: float
    end_time: Optional[float] = None
    duration: Optional[float] = None
    steps_completed: int = 0
    steps_failed: int = 0
    total_steps: int = 0
    success_rate: float = 0.0
    average_step_time: float = 0.0
    resource_usage: Dict[str, Any] = field(default_factory=dict)
    quality_scores: List[float] = field(default_factory=list)
    error_count: int = 0
    warning_count: int = 0


@dataclass
class StepExecution:
    """步骤执行记录"""
    step: PlanStep
    status: StepStatus
    start_time: Optional[float] = None
    end_time: Optional[float] = None
    duration: Optional[float] = None
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    quality_score: Optional[float] = None
    resource_usage: Dict[str, Any] = field(default_factory=dict)
    retry_count: int = 0
    max_retries: int = 3


@dataclass
class ExecutionSession:
    """执行会话"""
    session_id: str
    plan: ExecutionPlan
    status: ExecutionStatus
    metrics: ExecutionMetrics
    step_executions: List[StepExecution]
    current_step_index: int = 0
    context: Dict[str, Any] = field(default_factory=dict)
    callbacks: List[Callable] = field(default_factory=list)


class ExecutionMonitor:
    """执行监控器"""
    
    def __init__(self):
        self.reasoning_client = ReasoningModelClient()
        self.active_sessions: Dict[str, ExecutionSession] = {}
        self.execution_history: List[ExecutionSession] = []
        self.logger = logging.getLogger(__name__)
        
    async def start_execution(
        self, 
        plan: ExecutionPlan, 
        session_id: str = None,
        context: Dict[str, Any] = None,
        callbacks: List[Callable] = None
    ) -> ExecutionSession:
        """开始执行计划"""
        
        if not session_id:
            session_id = f"exec_{int(time.time())}"
        
        # 创建执行会话
        session = ExecutionSession(
            session_id=session_id,
            plan=plan,
            status=ExecutionStatus.PENDING,
            metrics=ExecutionMetrics(
                start_time=time.time(),
                total_steps=len(plan.steps)
            ),
            step_executions=[
                StepExecution(step=step, status=StepStatus.NOT_STARTED)
                for step in plan.steps
            ],
            context=context or {},
            callbacks=callbacks or []
        )
        
        # 注册会话
        self.active_sessions[session_id] = session
        
        # 开始执行
        asyncio.create_task(self._execute_plan(session))
        
        return session
    
    async def _execute_plan(self, session: ExecutionSession):
        """执行计划"""
        
        try:
            session.status = ExecutionStatus.RUNNING
            await self._notify_callbacks(session, "execution_started")
            
            for i, step_execution in enumerate(session.step_executions):
                session.current_step_index = i
                
                # 检查是否应该停止执行
                if session.status in [ExecutionStatus.CANCELLED, ExecutionStatus.PAUSED]:
                    break
                
                # 执行步骤
                await self._execute_step(session, step_execution)
                
                # 更新指标
                self._update_metrics(session)
                
                # 通知回调
                await self._notify_callbacks(session, "step_completed", step_execution)
                
                # 检查是否需要暂停或调整
                should_continue = await self._check_execution_health(session)
                if not should_continue:
                    break
            
            # 完成执行
            session.status = ExecutionStatus.COMPLETED
            session.metrics.end_time = time.time()
            session.metrics.duration = session.metrics.end_time - session.metrics.start_time
            
            await self._notify_callbacks(session, "execution_completed")
            
        except Exception as e:
            session.status = ExecutionStatus.FAILED
            self.logger.error(f"执行失败: {str(e)}")
            await self._notify_callbacks(session, "execution_failed", {"error": str(e)})
        
        finally:
            # 移动到历史记录
            self.execution_history.append(session)
            if session.session_id in self.active_sessions:
                del self.active_sessions[session.session_id]
    
    async def _execute_step(self, session: ExecutionSession, step_execution: StepExecution):
        """执行单个步骤"""
        
        step = step_execution.step
        step_execution.status = StepStatus.IN_PROGRESS
        step_execution.start_time = time.time()
        
        try:
            # 检查前置条件
            prerequisites_met = await self._check_prerequisites(session, step)
            if not prerequisites_met:
                step_execution.status = StepStatus.SKIPPED
                step_execution.error = "前置条件未满足"
                return
            
            # 准备执行上下文
            execution_context = {
                "session_context": session.context,
                "step_context": {
                    "step_name": step.step_name,
                    "description": step.description,
                    "tools_required": step.tools_required
                },
                "previous_results": self._get_previous_results(session)
            }
            
            # 推理模型指导的步骤执行
            execution_prompt = f"""
            请执行以下研究步骤:
            
            步骤信息:
            - 名称: {step.step_name}
            - 描述: {step.description}
            - 所需工具: {step.tools_required}
            - 成功标准: {step.success_criteria}
            
            执行上下文:
            {json.dumps(execution_context, ensure_ascii=False, indent=2)}
            
            请详细执行这个步骤并返回结果。
            """
            
            response = await self.reasoning_client.deep_reasoning(
                prompt=execution_prompt,
                context=execution_context,
                reasoning_type="step_execution",
                tools=self._get_tools_for_step(step)
            )
            
            # 处理执行结果
            step_execution.result = {
                "output": response.final_answer,
                "reasoning_trace": response.reasoning_trace,
                "tool_calls": response.tool_calls,
                "confidence": response.confidence
            }
            
            # 评估步骤质量
            step_execution.quality_score = await self._evaluate_step_quality(
                step, step_execution.result
            )
            
            step_execution.status = StepStatus.COMPLETED
            
        except Exception as e:
            step_execution.error = str(e)
            step_execution.status = StepStatus.FAILED
            session.metrics.error_count += 1
            
            # 尝试重试
            if step_execution.retry_count < step_execution.max_retries:
                step_execution.retry_count += 1
                step_execution.status = StepStatus.IN_PROGRESS
                await asyncio.sleep(1)  # 短暂延迟后重试
                await self._execute_step(session, step_execution)
        
        finally:
            step_execution.end_time = time.time()
            if step_execution.start_time:
                step_execution.duration = step_execution.end_time - step_execution.start_time
    
    async def _check_prerequisites(self, session: ExecutionSession, step: PlanStep) -> bool:
        """检查步骤前置条件"""
        
        if not step.prerequisites:
            return True
        
        # 检查前置步骤是否完成
        for prerequisite in step.prerequisites:
            prerequisite_completed = any(
                exec.step.step_name == prerequisite and exec.status == StepStatus.COMPLETED
                for exec in session.step_executions
            )
            if not prerequisite_completed:
                return False
        
        return True
    
    def _get_previous_results(self, session: ExecutionSession) -> List[Dict[str, Any]]:
        """获取之前步骤的结果"""
        
        results = []
        for step_exec in session.step_executions:
            if step_exec.status == StepStatus.COMPLETED and step_exec.result:
                results.append({
                    "step_name": step_exec.step.step_name,
                    "result": step_exec.result,
                    "quality_score": step_exec.quality_score
                })
        
        return results
    
    def _get_tools_for_step(self, step: PlanStep) -> List[Dict[str, Any]]:
        """获取步骤所需的工具"""
        # 这里应该从工具注册表获取实际工具
        # 简化实现
        return [{"name": tool, "description": f"{tool}工具"} for tool in step.tools_required]
    
    async def _evaluate_step_quality(
        self, 
        step: PlanStep, 
        result: Dict[str, Any]
    ) -> float:
        """评估步骤执行质量"""
        
        evaluation_prompt = f"""
        请评估以下步骤的执行质量 (0-10分):
        
        步骤信息:
        - 名称: {step.step_name}
        - 成功标准: {step.success_criteria}
        
        执行结果:
        {json.dumps(result, ensure_ascii=False, indent=2)}
        
        评估维度:
        1. 是否满足成功标准?
        2. 结果的准确性如何?
        3. 结果的完整性如何?
        4. 执行过程是否合理?
        
        请给出0-10的评分。
        """
        
        try:
            response = await self.reasoning_client.deep_reasoning(
                prompt=evaluation_prompt,
                reasoning_type="quality_assessment"
            )
            
            # 尝试从响应中提取评分
            import re
            scores = re.findall(r'(\d+(?:\.\d+)?)\s*分', response.final_answer)
            if scores:
                return float(scores[0]) / 10.0
            
        except Exception as e:
            self.logger.warning(f"质量评估失败: {str(e)}")
        
        return 0.7  # 默认评分
    
    async def _check_execution_health(self, session: ExecutionSession) -> bool:
        """检查执行健康状况"""
        
        # 计算失败率
        completed_steps = sum(1 for exec in session.step_executions 
                            if exec.status in [StepStatus.COMPLETED, StepStatus.FAILED])
        
        if completed_steps > 0:
            failure_rate = session.metrics.steps_failed / completed_steps
            
            # 如果失败率过高，建议暂停
            if failure_rate > 0.5:
                self.logger.warning(f"执行失败率过高: {failure_rate:.2%}")
                return False
        
        # 检查平均质量分数
        quality_scores = [exec.quality_score for exec in session.step_executions 
                         if exec.quality_score is not None]
        
        if quality_scores:
            avg_quality = sum(quality_scores) / len(quality_scores)
            if avg_quality < 0.5:
                self.logger.warning(f"执行质量过低: {avg_quality:.2f}")
                return False
        
        return True
    
    def _update_metrics(self, session: ExecutionSession):
        """更新执行指标"""
        
        metrics = session.metrics
        
        # 统计步骤状态
        metrics.steps_completed = sum(1 for exec in session.step_executions 
                                    if exec.status == StepStatus.COMPLETED)
        metrics.steps_failed = sum(1 for exec in session.step_executions 
                                 if exec.status == StepStatus.FAILED)
        
        # 计算成功率
        total_processed = metrics.steps_completed + metrics.steps_failed
        if total_processed > 0:
            metrics.success_rate = metrics.steps_completed / total_processed
        
        # 计算平均步骤时间
        completed_durations = [exec.duration for exec in session.step_executions 
                              if exec.duration is not None]
        if completed_durations:
            metrics.average_step_time = sum(completed_durations) / len(completed_durations)
        
        # 收集质量分数
        metrics.quality_scores = [exec.quality_score for exec in session.step_executions 
                                 if exec.quality_score is not None]
    
    async def _notify_callbacks(
        self, 
        session: ExecutionSession, 
        event_type: str, 
        data: Any = None
    ):
        """通知回调函数"""
        
        for callback in session.callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(session, event_type, data)
                else:
                    callback(session, event_type, data)
            except Exception as e:
                self.logger.error(f"回调函数执行失败: {str(e)}")
    
    async def pause_execution(self, session_id: str) -> bool:
        """暂停执行"""
        
        if session_id in self.active_sessions:
            session = self.active_sessions[session_id]
            session.status = ExecutionStatus.PAUSED
            await self._notify_callbacks(session, "execution_paused")
            return True
        
        return False
    
    async def resume_execution(self, session_id: str) -> bool:
        """恢复执行"""
        
        if session_id in self.active_sessions:
            session = self.active_sessions[session_id]
            if session.status == ExecutionStatus.PAUSED:
                session.status = ExecutionStatus.RUNNING
                await self._notify_callbacks(session, "execution_resumed")
                # 重新启动执行任务
                asyncio.create_task(self._execute_plan(session))
                return True
        
        return False
    
    async def cancel_execution(self, session_id: str) -> bool:
        """取消执行"""
        
        if session_id in self.active_sessions:
            session = self.active_sessions[session_id]
            session.status = ExecutionStatus.CANCELLED
            await self._notify_callbacks(session, "execution_cancelled")
            return True
        
        return False
    
    def get_execution_status(self, session_id: str) -> Optional[Dict[str, Any]]:
        """获取执行状态"""
        
        session = self.active_sessions.get(session_id)
        if not session:
            # 检查历史记录
            for hist_session in self.execution_history:
                if hist_session.session_id == session_id:
                    session = hist_session
                    break
        
        if not session:
            return None
        
        return {
            "session_id": session.session_id,
            "status": session.status.value,
            "progress": {
                "current_step": session.current_step_index,
                "total_steps": len(session.step_executions),
                "completion_percentage": (session.current_step_index / len(session.step_executions)) * 100
            },
            "metrics": {
                "duration": time.time() - session.metrics.start_time if session.status == ExecutionStatus.RUNNING else session.metrics.duration,
                "steps_completed": session.metrics.steps_completed,
                "steps_failed": session.metrics.steps_failed,
                "success_rate": session.metrics.success_rate,
                "average_quality": sum(session.metrics.quality_scores) / len(session.metrics.quality_scores) if session.metrics.quality_scores else 0.0
            },
            "current_step": {
                "name": session.step_executions[session.current_step_index].step.step_name if session.current_step_index < len(session.step_executions) else None,
                "status": session.step_executions[session.current_step_index].status.value if session.current_step_index < len(session.step_executions) else None
            }
        }
    
    def get_step_details(self, session_id: str, step_index: int) -> Optional[Dict[str, Any]]:
        """获取步骤详细信息"""
        
        session = self.active_sessions.get(session_id)
        if not session or step_index >= len(session.step_executions):
            return None
        
        step_exec = session.step_executions[step_index]
        
        return {
            "step_info": {
                "step_id": step_exec.step.step_id,
                "step_name": step_exec.step.step_name,
                "description": step_exec.step.description,
                "tools_required": step_exec.step.tools_required,
                "success_criteria": step_exec.step.success_criteria
            },
            "execution_info": {
                "status": step_exec.status.value,
                "start_time": step_exec.start_time,
                "end_time": step_exec.end_time,
                "duration": step_exec.duration,
                "retry_count": step_exec.retry_count,
                "quality_score": step_exec.quality_score,
                "error": step_exec.error
            },
            "result": step_exec.result
        }
    
    async def get_performance_analytics(self, session_id: str = None) -> Dict[str, Any]:
        """获取性能分析"""
        
        if session_id:
            sessions = [self.active_sessions.get(session_id)] + [
                s for s in self.execution_history if s.session_id == session_id
            ]
            sessions = [s for s in sessions if s is not None]
        else:
            sessions = list(self.active_sessions.values()) + self.execution_history
        
        if not sessions:
            return {"error": "未找到执行会话"}
        
        # 计算总体统计
        total_sessions = len(sessions)
        completed_sessions = sum(1 for s in sessions if s.status == ExecutionStatus.COMPLETED)
        failed_sessions = sum(1 for s in sessions if s.status == ExecutionStatus.FAILED)
        
        # 计算平均指标
        avg_duration = sum(s.metrics.duration for s in sessions if s.metrics.duration) / max(1, sum(1 for s in sessions if s.metrics.duration))
        avg_success_rate = sum(s.metrics.success_rate for s in sessions) / max(1, len(sessions))
        
        # 质量分析
        all_quality_scores = []
        for session in sessions:
            all_quality_scores.extend(session.metrics.quality_scores)
        
        avg_quality = sum(all_quality_scores) / max(1, len(all_quality_scores))
        
        # 错误分析
        total_errors = sum(s.metrics.error_count for s in sessions)
        common_errors = {}
        
        for session in sessions:
            for step_exec in session.step_executions:
                if step_exec.error:
                    error_type = step_exec.error.split(':')[0] if ':' in step_exec.error else step_exec.error
                    common_errors[error_type] = common_errors.get(error_type, 0) + 1
        
        return {
            "overview": {
                "total_sessions": total_sessions,
                "completed_sessions": completed_sessions,
                "failed_sessions": failed_sessions,
                "success_rate": completed_sessions / max(1, total_sessions)
            },
            "performance": {
                "average_duration": avg_duration,
                "average_success_rate": avg_success_rate,
                "average_quality": avg_quality
            },
            "error_analysis": {
                "total_errors": total_errors,
                "common_errors": dict(sorted(common_errors.items(), key=lambda x: x[1], reverse=True)[:5])
            },
            "recommendations": await self._generate_performance_recommendations(sessions)
        }
    
    async def _generate_performance_recommendations(self, sessions: List[ExecutionSession]) -> List[str]:
        """生成性能改进建议"""
        
        recommendations = []
        
        # 分析失败率
        failed_sessions = [s for s in sessions if s.status == ExecutionStatus.FAILED]
        if len(failed_sessions) / max(1, len(sessions)) > 0.2:
            recommendations.append("失败率较高，建议检查计划制定和工具配置")
        
        # 分析质量分数
        all_quality_scores = []
        for session in sessions:
            all_quality_scores.extend(session.metrics.quality_scores)
        
        if all_quality_scores and sum(all_quality_scores) / len(all_quality_scores) < 0.7:
            recommendations.append("整体质量偏低，建议加强质量控制和验证机制")
        
        # 分析执行时间
        durations = [s.metrics.duration for s in sessions if s.metrics.duration]
        if durations:
            avg_duration = sum(durations) / len(durations)
            if avg_duration > 1800:  # 30分钟
                recommendations.append("执行时间较长，建议优化工具使用和并行处理")
        
        # 分析重试次数
        total_retries = sum(
            sum(step_exec.retry_count for step_exec in session.step_executions)
            for session in sessions
        )
        
        if total_retries > len(sessions) * 2:
            recommendations.append("重试次数较多，建议改进错误处理和容错机制")
        
        if not recommendations:
            recommendations.append("执行表现良好，继续保持当前策略")
        
        return recommendations
    
    def get_active_sessions(self) -> List[str]:
        """获取活跃会话列表"""
        return list(self.active_sessions.keys())
    
    def get_execution_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """获取执行历史"""
        
        recent_history = self.execution_history[-limit:] if limit > 0 else self.execution_history
        
        return [
            {
                "session_id": session.session_id,
                "plan_objective": session.plan.objective,
                "status": session.status.value,
                "start_time": session.metrics.start_time,
                "duration": session.metrics.duration,
                "success_rate": session.metrics.success_rate,
                "steps_completed": session.metrics.steps_completed,
                "steps_failed": session.metrics.steps_failed
            }
            for session in recent_history
        ]
    
    async def cleanup_old_sessions(self, max_history_size: int = 100):
        """清理旧的执行记录"""
        
        if len(self.execution_history) > max_history_size:
            # 保留最近的记录
            self.execution_history = self.execution_history[-max_history_size:]
            self.logger.info(f"清理执行历史，保留最近 {max_history_size} 条记录")
    
    async def export_execution_data(self, session_id: str = None) -> Dict[str, Any]:
        """导出执行数据"""
        
        if session_id:
            session = self.active_sessions.get(session_id)
            if not session:
                for hist_session in self.execution_history:
                    if hist_session.session_id == session_id:
                        session = hist_session
                        break
            
            if not session:
                return {"error": "会话未找到"}
            
            sessions_to_export = [session]
        else:
            sessions_to_export = list(self.active_sessions.values()) + self.execution_history
        
        export_data = {
            "export_time": time.time(),
            "sessions": []
        }
        
        for session in sessions_to_export:
            session_data = {
                "session_id": session.session_id,
                "plan": {
                    "plan_id": session.plan.plan_id,
                    "objective": session.plan.objective,
                    "complexity": session.plan.complexity.value,
                    "total_steps": len(session.plan.steps)
                },
                "execution": {
                    "status": session.status.value,
                    "start_time": session.metrics.start_time,
                    "end_time": session.metrics.end_time,
                    "duration": session.metrics.duration,
                    "success_rate": session.metrics.success_rate,
                    "average_quality": sum(session.metrics.quality_scores) / max(1, len(session.metrics.quality_scores))
                },
                "steps": [
                    {
                        "step_name": step_exec.step.step_name,
                        "status": step_exec.status.value,
                        "duration": step_exec.duration,
                        "quality_score": step_exec.quality_score,
                        "retry_count": step_exec.retry_count,
                        "error": step_exec.error
                    }
                    for step_exec in session.step_executions
                ]
            }
            export_data["sessions"].append(session_data)
        
        return export_data
