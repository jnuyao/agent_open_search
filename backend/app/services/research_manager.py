import logging
import uuid
import asyncio
import json
import threading
from datetime import datetime
from sqlalchemy.orm import Session
from ..database import crud, database, models
from ..refactored_v2.orchestrator_v2 import research_agent
from ..middleware.websocket_manager import ConnectionManager

logger = logging.getLogger(__name__)

class ResearchManager:
    def __init__(self, websocket_manager: ConnectionManager):
        self.websocket_manager = websocket_manager

    async def start_research_thread(self, query: str, options: dict, session_id: str):
        """
        This is the entry point called by the main application thread.
        It creates the DB record, launches the research agent in a new thread,
        and sends a confirmation message to the client.
        """
        logger.info(f"[{session_id}] ENTERING start_research_thread")
        # 1. Create the DB record synchronously
        try:
            logger.info(f"[{session_id}] STEP 1: Creating DB session.")
            db = database.SessionLocal()
            logger.info(f"[{session_id}] STEP 2: DB session created. Calling crud.create_research.")
            crud.create_research(db, session_id=session_id, query=query, options=options or {})
            logger.info(f"[{session_id}] STEP 3: crud.create_research finished successfully.")
        except Exception as e:
            logger.error(f"[{session_id}] FAILED during database creation: {e}", exc_info=True)
            # We must exit if the DB write fails.
            return
        finally:
            db.close()
            logger.info(f"[{session_id}] STEP 4: DB session closed.")

        # 2. Get the current (main) event loop to pass to the thread
        try:
            logger.info(f"[{session_id}] STEP 5: Getting main event loop.")
            main_loop = asyncio.get_running_loop()
        except RuntimeError:
            logger.error(f"[{session_id}] Could not get running event loop. Cannot start research thread.")
            return

        # 3. Create and start the new thread
        logger.info(f"[{session_id}] STEP 6: Creating and starting new thread.")
        thread = threading.Thread(
            target=self._thread_target,
            args=(session_id, query, main_loop)
        )
        thread.start()
        logger.info(f"[{session_id}] STEP 7: Research agent launched in a new thread.")

        # 4. Send confirmation message back to the client
        try:
            message = {
                "type": "research_started",
                "session_id": session_id,
                "timestamp": datetime.now().isoformat()
            }
            logger.info(f"[{session_id}] STEP 8: Sending 'research_started' message to client.")
            await self.websocket_manager.send_personal_message(json.dumps(message), session_id)
            logger.info(f"[{session_id}] STEP 9: 'research_started' message sent.")
        except Exception as e:
            logger.error(f"[{session_id}] FAILED to send 'research_started' message: {e}", exc_info=True)
        
        logger.info(f"[{session_id}] EXITING start_research_thread")

    def _thread_target(self, session_id: str, query: str, main_loop: asyncio.AbstractEventLoop):
        """
        The target function for the new thread. It sets up a new event loop
        and runs the async agent logic within it.
        """
        logger.info(f"THREAD: Starting new event loop for session {session_id}.")
        thread_loop = asyncio.new_event_loop()
        asyncio.set_event_loop(thread_loop)
        try:
            thread_loop.run_until_complete(self._run_agent_async(session_id, query, main_loop))
        finally:
            logger.info(f"THREAD: Closing event loop for session {session_id}.")
            thread_loop.close()

    async def _run_agent_async(self, session_id: str, query: str, main_loop: asyncio.AbstractEventLoop):
        """
        The core async task that runs the LangGraph agent.
        It uses the provided main_loop to safely schedule WebSocket messages.
        """
        logger.info(f"BACKGROUND TASK: _run_agent_async has started for session {session_id}.")
        
        db = database.SessionLocal()
        try:
            crud.update_research_status(db, session_id=session_id, status=models.ResearchStatus.ACTIVE)
            logger.info(f"[{session_id}] Research session status updated to ACTIVE.")
        except Exception as e:
            logger.error(f"CRITICAL: Failed to update session status to ACTIVE for {session_id}. Error: {e}", exc_info=True)
            self._send_message_threadsafe({"type": "error", "message": "Failed to initialize research state."}, session_id, main_loop)
            return
        finally:
            db.close()

        final_status = models.ResearchStatus.FAILED
        try:
            logger.info(f"[{session_id}] Starting LangGraph agent execution.")
            agent_input = {"query": query, "session_id": session_id}
            
            async for event in research_agent.astream_events(agent_input, version="v1"):
                event_type = event["event"]
                node_name = event.get("name")

                if event_type == "on_chain_end" and node_name in ["plan_research", "collect_data", "analyze_content", "reasoning", "generate_report"]:
                    progress_update = self._format_progress_update(session_id, node_name)
                    self._send_message_threadsafe(progress_update, session_id, main_loop)

            logger.info(f"[{session_id}] Agent execution finished successfully.")
            final_status = models.ResearchStatus.COMPLETED
        except Exception as e:
            logger.error(f"[{session_id}] An error occurred during agent execution: {e}", exc_info=True)
            self._send_message_threadsafe({"type": "error", "message": str(e)}, session_id, main_loop)
        
        finally:
            db = database.SessionLocal()
            try:
                crud.update_research_status(db, session_id=session_id, status=final_status)
                logger.info(f"[{session_id}] Final status '{final_status.value}' updated in the database.")
            finally:
                db.close()
            
            completion_message = self._format_completion_message(session_id, final_status)
            self._send_message_threadsafe(completion_message, session_id, main_loop)

    def _send_message_threadsafe(self, message: dict, session_id: str, loop: asyncio.AbstractEventLoop):
        """Schedules the sending of a message on the main event loop in a thread-safe manner."""
        message_str = json.dumps(message)
        coro = self.websocket_manager.send_personal_message(message_str, session_id)
        asyncio.run_coroutine_threadsafe(coro, loop)

    def _format_progress_update(self, session_id: str, node_name: str) -> dict:
        stage_map = {"plan_research": "planning_research", "collect_data": "collecting_data", "analyze_content": "analyzing_content", "reasoning": "performing_reasoning", "generate_report": "creating_report"}
        return {"type": "research_progress", "session_id": session_id, "stage": stage_map.get(node_name, "unknown"), "progress": 100, "step": f"Completed: {node_name}", "details": f"Finished stage: {node_name}"}

    def _format_completion_message(self, session_id: str, status: models.ResearchStatus) -> dict:
        is_complete = status == models.ResearchStatus.COMPLETED
        return {"type": "research_progress", "session_id": session_id, "stage": "completed" if is_complete else "failed", "progress": 100, "step": "Research Complete" if is_complete else "Research Failed", "details": "The research process has finished successfully." if is_complete else "The research process encountered an error."}

# Instantiate a single manager to be used across the application
research_manager = ResearchManager(ConnectionManager())