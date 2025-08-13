import logging
from typing import TypedDict, List, Dict, Any
from langgraph.graph import StateGraph, END

from ..database import crud, database
from .llm_chains import (
    analyze_research_query_chain,
    extract_key_points_chain,
    analyze_credibility_chain,
    query_analyzer_parser,
    key_points_parser,
    credibility_parser
)
from .data_tools import web_search_tool

logger = logging.getLogger(__name__)

# 1. Define the State for the Research Agent
# This TypedDict represents the shared state that will be passed between all the nodes in our graph.
# Each node can read from and write to this state.
class ResearchState(TypedDict):
    session_id: str
    query: str
    research_plan: Dict[str, Any]
    collected_data: List[Dict[str, Any]]
    analyzed_content: List[Dict[str, Any]]
    reasoning_results: Dict[str, Any]
    quality_assessment: Dict[str, Any]
    final_report: str
    error_message: str # To handle failures gracefully

# 2. Define the Nodes of the Graph
# Each node is a function that performs a specific step in the research process.
# It takes the current state as input and returns a dictionary with the fields to update.

async def plan_research_stage(state: ResearchState):
    """
    Node 1: Analyzes the initial query and creates a research plan.
    This node uses the LangChain chain we created earlier.
    """
    logger.info(f"[{state['session_id']}] STAGE: Planning Research")
    query = state["query"]
    
    try:
        # Invoke the chain to get a structured, validated research plan
        research_plan_obj = await analyze_research_query_chain.ainvoke({
            "query": query,
            "format_instructions": query_analyzer_parser.get_format_instructions()
        })
        
        # Convert the Pydantic object to a dictionary for the state
        research_plan = research_plan_obj.dict()
        
        return {"research_plan": research_plan}
    except Exception as e:
        logger.error(f"[{state['session_id']}] Error during research planning: {e}")
        return {"error_message": "Failed to create a research plan."}

async def collect_data_stage(state: ResearchState):
    """
    Node 2: Collects data from sources using the web_search_tool.
    """
    logger.info(f"[{state['session_id']}] STAGE: Collecting Data")
    plan = state.get("research_plan", {})
    keywords = plan.get("expanded_keywords", [])
    
    # For now, we'll use a fixed set of URLs. A real agent would use a search engine tool.
    urls_to_search = [
        "https://www.deeplearning.ai/the-batch/a-chatbot-that-can-see-and-hear-googles-project-astra-goes-head-to-head-with-openais-gpt-4o/",
        "https://www.wired.com/story/google-ai-search-gemini-project-astra-io-2024/",
        "https://blog.google/technology/ai/google-io-2024-key-announcements/"
    ]
    
    collected_data = []
    for url in urls_to_search:
        logger.info(f"[{state['session_id']}] - Searching URL: {url}")
        content = web_search_tool.invoke(url)
        collected_data.append({"url": url, "content": content})
        
    return {"collected_data": collected_data}


async def analyze_content_stage(state: ResearchState):
    """
    Node 3: Analyzes the collected content using our LangChain chains.
    """
    logger.info(f"[{state['session_id']}] STAGE: Analyzing Content")
    analyzed_content = []
    for item in state["collected_data"]:
        logger.info(f"[{state['session_id']}] - Analyzing content from: {item['url']}")
        try:
            # In a real implementation, we might run these analyses in parallel
            key_points_obj = await extract_key_points_chain.ainvoke({
                "content": item["content"],
                "format_instructions": key_points_parser.get_format_instructions()
            })
            
            credibility_obj = await analyze_credibility_chain.ainvoke({
                "source_url": item["url"],
                "content": item["content"],
                "format_instructions": credibility_parser.get_format_instructions()
            })
            
            analyzed_content.append({
                "url": item["url"],
                "key_points": key_points_obj.key_points,
                "credibility": credibility_obj.dict()
            })
        except Exception as e:
            logger.error(f"Error analyzing content from {item['url']}: {e}")
            analyzed_content.append({
                "url": item["url"],
                "key_points": [],
                "credibility": {"error": str(e)}
            })
            
    return {"analyzed_content": analyzed_content}


async def reasoning_stage(state: ResearchState):
    """
    Node 4: Synthesizes information and performs reasoning. Placeholder for now.
    """
    logger.info(f"[{state['session_id']}] STAGE: Performing Reasoning")
    # In a real implementation, this would involve complex chains to find patterns,
    # contradictions, and generate high-level insights from the analyzed_content.
    reasoning_results = {
        "summary": "The analyzed content suggests a strong trend towards multimodal AI assistants.",
        "key_insights": ["Google's Project Astra and OpenAI's GPT-4o are direct competitors.", "Real-time video and audio processing is the new frontier."]
    }
    return {"reasoning_results": reasoning_results}


async def report_generation_stage(state: ResearchState):
    """
    Node 5: Generates the final report from the synthesized information.
    """
    logger.info(f"[{state['session_id']}] STAGE: Generating Final Report")
    
    research_plan = state.get("research_plan", {})
    report_title = research_plan.get("research_title", state.get("query", "Untitled Report"))
    reasoning_results = state.get("reasoning_results", {})
    summary = reasoning_results.get("summary", "No summary was generated.")
    insights = reasoning_results.get("key_insights", [])
    analyzed_content = state.get("analyzed_content", [])
    
    # Build the report using a list of strings for clean formatting
    report_parts = [
        f"# Research Report: {report_title}",
        "## Executive Summary",
        summary,
        "## Key Insights"
    ]
    
    if insights:
        for insight in insights:
            report_parts.append(f"- {insight}")
    else:
        report_parts.append("No key insights were generated.")
        
    report_parts.append("## Sources Cited")
    
    citations = []
    if analyzed_content:
        for item in analyzed_content:
            url = item.get('url', 'Source URL not available')
            credibility = item.get('credibility', {})
            score = credibility.get('score', 0.0)
            justification = credibility.get('justification', 'No justification provided.')
            # Create a clean, formatted citation string for each source
            citation = f"- Source: {url} (Credibility: {score:.1f}/10)\n  - Justification: {justification}"
            citations.append(citation)
            
    if not citations:
        report_parts.append("No sources were analyzed for this report.")
    else:
        # Join all individual citation strings into one block
        report_parts.append("\n".join(citations))
        
    # Join all parts of the report with double newlines for spacing
    final_report = "\n\n".join(report_parts)
    
    # Persist the final report and title to the database
    db = database.SessionLocal()
    try:
        logger.info(f"[{state['session_id']}] Saving final report and title to the database.")
        crud.update_research_report(db, session_id=state['session_id'], report=final_report, title=report_title)
    except Exception as e:
        logger.error(f"[{state['session_id']}] Failed to save report to DB: {e}")
    finally:
        db.close()
        
    return {"final_report": final_report.strip()}


# 3. Define the Graph
# We instantiate the StateGraph with our ResearchState and add the nodes.
workflow = StateGraph(ResearchState)

# Add the nodes to the graph
workflow.add_node("plan_research", plan_research_stage)
workflow.add_node("collect_data", collect_data_stage)
workflow.add_node("analyze_content", analyze_content_stage)

# 4. Define the Edges & Conditional Logic
# This determines the flow of the research process.

def should_continue(state: ResearchState):
    """
    Conditional Edge: Decides whether to continue or end the process based on errors.
    """
    if state.get("error_message"):
        logger.error(f"[{state['session_id']}] Halting due to error: {state['error_message']}")
        return "end"
    return "continue"

# Set the entry point for the graph
workflow.set_entry_point("plan_research")

# Add the new nodes to the graph
workflow.add_node("reasoning", reasoning_stage)
workflow.add_node("generate_report", report_generation_stage)

# Add a conditional edge from planning. If it fails, end. Otherwise, continue.
workflow.add_conditional_edges(
    "plan_research",
    should_continue,
    {
        "continue": "collect_data",
        "end": END,
    },
)

# Connect the rest of the nodes in a sequence
workflow.add_edge("collect_data", "analyze_content")
workflow.add_edge("analyze_content", "reasoning")
workflow.add_edge("reasoning", "generate_report")
workflow.add_edge("generate_report", END)


# 5. Compile the Graph into a Runnable Agent
research_agent = workflow.compile()

# To run this agent:
# from orchestrator_v2 import research_agent, ResearchState
# initial_state = ResearchState(session_id="123", query="AI trends", ...)
# result = await research_agent.ainvoke(initial_state)
