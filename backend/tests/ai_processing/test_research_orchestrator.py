import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
import sys
import os
from datetime import datetime

# Add the 'backend' directory to the Python path to allow for absolute imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../')))

from app.ai_processing.research_orchestrator import ResearchOrchestrator, ResearchStage
from app.ai_processing.llm_integration import ResearchQuery
from app.ai_processing.report_generator import ResearchReport
from app.ai_processing.checkpoint_system import CheckpointResult, CheckpointStatus

# Mock data classes that would normally be returned by dependencies
mock_research_query = ResearchQuery(
    original_query="test query",
    expanded_keywords=["test", "query", "example"],
    research_scope="A detailed test query",
    priority_areas=["testing", "mocking"],
    estimated_complexity="medium"
)

mock_analysis = MagicMock()
mock_analysis.key_points = ["point 1", "point 2"]

mock_checkpoint_result_passed = CheckpointResult(
    checkpoint_type=MagicMock(),
    status=CheckpointStatus.PASSED,
    score=0.9,
    feedback="Looks good.",
    issues_found=[],
    recommendations=[],
    data={},
    timestamp=datetime.now()
)

mock_checkpoint_result_failed = CheckpointResult(
    checkpoint_type=MagicMock(),
    status=CheckpointStatus.FAILED,
    score=0.3,
    feedback="Low quality content detected.",
    issues_found=["Content does not meet quality standards"],
    recommendations=["Re-run data collection"],
    data={},
    timestamp=datetime.now()
)

mock_quality_assessment = MagicMock()
mock_quality_assessment.overall_score = 0.9
mock_quality_assessment.quality_level = "High"

mock_report = ResearchReport(
    title="Test Report",
    executive_summary="This is a test summary.",
    sections=[],
    key_findings=["Finding 1", "Finding 2"],
    recommendations=["Recommendation 1"],
    citations=[],
    metadata={},
    created_at=datetime.now()
)

# We need to patch all the global instances of the modules used by the orchestrator.
@pytest.fixture
def mock_dependencies():
    """Fixture to mock all external dependencies of the ResearchOrchestrator."""
    with patch('app.ai_processing.research_orchestrator.llm', new_callable=AsyncMock) as mock_llm, \
         patch('app.ai_processing.research_orchestrator.content_analyzer', new_callable=AsyncMock) as mock_content_analyzer, \
         patch('app.ai_processing.research_orchestrator.report_generator', new_callable=AsyncMock) as mock_report_generator, \
         patch('app.ai_processing.research_orchestrator.reasoning_engine', new_callable=AsyncMock) as mock_reasoning_engine, \
         patch('app.ai_processing.research_orchestrator.quality_checker', new_callable=AsyncMock) as mock_quality_checker, \
         patch('app.ai_processing.research_orchestrator.checkpoint_system', new_callable=AsyncMock) as mock_checkpoint_system, \
         patch('app.ai_processing.research_orchestrator.ResearchOrchestrator._generate_simulated_content', new_callable=AsyncMock) as mock_simulated_content:

        # Configure the mocks to return appropriate values
        mock_llm.analyze_research_query.return_value = mock_research_query
        mock_llm._call_openai.return_value = MagicMock(content="Preliminary content")
        mock_simulated_content.return_value = "Simulated content about a keyword."
        mock_content_analyzer.analyze_content.return_value = mock_analysis
        mock_content_analyzer.synthesize_research_insights.return_value = []
        
        mock_reasoning_engine.multi_perspective_reasoning.return_value = [MagicMock(conclusion="reasoning conclusion")]
        mock_reasoning_engine.reflect_on_reasoning.return_value = MagicMock(improved_conclusion="reflection conclusion")
        mock_reasoning_engine.synthesize_reasoning.return_value = {"synthesized_conclusion": "synthesized conclusion"}

        mock_quality_checker.assess_content_quality.return_value = mock_quality_assessment
        
        mock_checkpoint_system.execute_checkpoint.return_value = mock_checkpoint_result_passed
        
        mock_report_generator.generate_comprehensive_report.return_value = mock_report
        mock_report_generator.format_report_as_html.return_value = "<html>Test Report</html>"

        yield {
            "llm": mock_llm,
            "content_analyzer": mock_content_analyzer,
            "report_generator": mock_report_generator,
            "checkpoint_system": mock_checkpoint_system,
        }


@pytest.mark.asyncio
async def test_full_research_pipeline_success(mock_dependencies):
    """
    Test the full research pipeline from start to completion, ensuring it runs successfully
    with mocked dependencies.
    """
    orchestrator = ResearchOrchestrator()
    
    # Mock the database save method to avoid external dependencies
    orchestrator._save_report_to_database = AsyncMock()

    test_query = "What is the impact of AI on climate change?"
    
    # Use an asyncio.Event to wait for the pipeline to complete
    pipeline_finished = asyncio.Event()
    
    async def progress_callback(progress):
        # Set the event when the pipeline reaches a terminal stage
        if progress.stage in [ResearchStage.COMPLETED, ResearchStage.FAILED]:
            pipeline_finished.set()

    # Start the session
    session_id = await orchestrator.start_research_session(
        query=test_query, 
        progress_callback=progress_callback
    )

    assert session_id in orchestrator.active_sessions
    session = orchestrator.active_sessions[session_id]
    assert session.original_query == test_query
    assert session.status == "active"

    # Wait for the background task to complete, with a timeout
    try:
        await asyncio.wait_for(pipeline_finished.wait(), timeout=10)
    except asyncio.TimeoutError:
        pytest.fail("The research pipeline did not complete within the timeout period.")

    # Assertions after the pipeline has finished
    assert session.status == "completed"
    assert session.completed_at is not None
    assert session.final_report is not None
    assert session.final_report.title == "Test Report"

    # Verify that key methods of dependencies were called
    mock_dependencies["llm"].analyze_research_query.assert_called_once_with(test_query)
    mock_dependencies["content_analyzer"].analyze_content.assert_called()
    mock_dependencies["report_generator"].generate_comprehensive_report.assert_called_once()
    # There are 4 checkpoints in the success path
    assert mock_dependencies["checkpoint_system"].execute_checkpoint.call_count == 4
    
    # Verify the report was "saved"
    orchestrator._save_report_to_database.assert_called_once()


@pytest.mark.asyncio
async def test_research_pipeline_failure_at_checkpoint(mock_dependencies):
    """
    Test that the research pipeline correctly handles a failure at a checkpoint
    and terminates gracefully.
    """
    # Configure the checkpoint system to fail on the first call
    mock_dependencies["checkpoint_system"].execute_checkpoint.return_value = mock_checkpoint_result_failed

    orchestrator = ResearchOrchestrator()
    orchestrator._save_report_to_database = AsyncMock()
    
    test_query = "Test query that will fail"
    
    pipeline_finished = asyncio.Event()
    
    async def progress_callback(progress):
        if progress.stage in [ResearchStage.COMPLETED, ResearchStage.FAILED]:
            pipeline_finished.set()

    session_id = await orchestrator.start_research_session(
        query=test_query, 
        progress_callback=progress_callback
    )

    session = orchestrator.active_sessions[session_id]

    try:
        await asyncio.wait_for(pipeline_finished.wait(), timeout=10)
    except asyncio.TimeoutError:
        pytest.fail("The research pipeline did not terminate within the timeout period.")

    # Assertions for a failed pipeline
    assert session.status == "failed"
    assert session.completed_at is None
    assert session.final_report is None

    # Verify that the pipeline stopped after the first checkpoint
    mock_dependencies["checkpoint_system"].execute_checkpoint.assert_called_once()
    
    # Verify that later stages were not executed
    mock_dependencies["report_generator"].generate_comprehensive_report.assert_not_called()
    orchestrator._save_report_to_database.assert_not_called()
