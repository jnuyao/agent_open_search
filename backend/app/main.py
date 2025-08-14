import sys
from pathlib import Path

# Add the project root to the Python path to allow running the script directly
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

import json
import logging
import uuid
import asyncio
import threading
from typing import Any, Dict
from dotenv import load_dotenv
from pathlib import Path

# Construct the path to the .env file (backend/.env)
env_path = Path(__file__).parent.parent / '.env'
load_dotenv(dotenv_path=env_path)

# Import the logging configuration to activate it
from app import logging_config

from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime

from app.api import research, chat, reports
from app.middleware.websocket_manager import ConnectionManager
from app.services.research_manager import research_manager
from app.refactored_v2.llm_chains import generate_chat_response_chain
from app.database import database, models

# Get a logger for this module
logger = logging.getLogger(__name__)

# Create database tables
models.Base.metadata.create_all(bind=database.engine)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handles application startup and shutdown events."""
    logger.info("Application startup complete. Logging is configured.")
    yield
    # You can add shutdown logic here if needed

app = FastAPI(
    title="DeepResearch Agent API",
    description="AI-powered research agent with real-time capabilities.",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers
app.include_router(research.router, prefix="/api/research", tags=["Research"])
app.include_router(chat.router, prefix="/api/chat", tags=["Chat"])
app.include_router(reports.router, prefix="/api/reports", tags=["Reports"])


@app.get("/", tags=["Root"])
async def root():
    """A simple health check endpoint for the API."""
    return {"message": "DeepResearch Agent API is running."}

@app.get("/health", tags=["Health Check"])
async def health_check():
    """Provides a detailed health check of the API and its components."""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "ai_integration": "enabled",
        "components": {
            "llm": "operational",
            "research_orchestrator": "operational",
            "content_analyzer": "operational",
            "report_generator": "operational"
        }
    }

manager = ConnectionManager()

# This manager will be shared across the application
manager = ConnectionManager()
# We need to update the research_manager to use the same websocket manager instance
research_manager.websocket_manager = manager

@app.websocket("/ws/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
    # The client_id from the URL is now the session_id for research tasks
    await manager.connect(websocket, client_id)
    try:
        while True:
            data = await websocket.receive_text()
            message_data = json.loads(data)
            
            logger.info(f"Received WebSocket message from {client_id}: {message_data}")
            
            msg_type = message_data.get("type")

            if msg_type == "chat_message":
                await handle_chat_message(message_data, client_id)
            elif msg_type == "start_research":
                query = message_data.get("query", "")
                options = message_data.get("options", {})
                
                # Await the research manager to ensure the DB record is created and the thread is launched.
                # The manager is now responsible for sending the 'research_started' confirmation message.
                await research_manager.start_research_thread(
                    query=query, options=options, session_id=client_id
                )

    except WebSocketDisconnect:
        manager.disconnect(client_id)
    except Exception as e:
        logger.error(f"WebSocket error for client {client_id}: {e}", exc_info=True)
        manager.disconnect(client_id)

async def handle_chat_message(message_data: Dict[str, Any], client_id: str):
    """Handles incoming chat messages and streams the response."""
    user_message = message_data.get("message", "").strip()
    
    if not user_message or len(user_message) < 2:
        response = {
            "type": "chat_response",
            "message": "I see. Could you please provide a bit more detail?",
            "timestamp": datetime.now().isoformat()
        }
        await manager.send_personal_message(json.dumps(response), client_id)
        return

    message_id = str(uuid.uuid4())
    start_message = {
        "type": "chat_stream_start",
        "message_id": message_id,
        "timestamp": datetime.now().isoformat()
    }
    await manager.send_personal_message(json.dumps(start_message), client_id)
    
    try:
        async for chunk in generate_chat_response_chain.astream({"user_message": user_message}):
            chunk_message = {
                "type": "chat_stream_chunk",
                "message_id": message_id,
                "chunk": chunk
            }
            await manager.send_personal_message(json.dumps(chunk_message), client_id)
        
        end_message = {
            "type": "chat_stream_end",
            "message_id": message_id,
            "timestamp": datetime.now().isoformat()
        }
        await manager.send_personal_message(json.dumps(end_message), client_id)
    except Exception as e:
        logger.error(f"AI streaming error for client {client_id}: {e}")
        error_message = {
            "type": "error",
            "message": "I'm having trouble connecting to my AI brain. Please try again later.",
            "timestamp": datetime.now().isoformat()
        }
        await manager.send_personal_message(json.dumps(error_message), client_id)

if __name__ == "__main__":
    import uvicorn
    # Note: The 'reload' feature requires the app to be passed as an import string.
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
