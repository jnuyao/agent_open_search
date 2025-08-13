from fastapi import APIRouter, HTTPException, status
from typing import Dict, List
from datetime import datetime

from ..models.chat import ChatMessageRequest, ChatMessageResponse
from ..ai_processing.llm_integration import llm

router = APIRouter()

# In-memory chat storage for demo purposes.
# In a production environment, this should be replaced with a persistent database (e.g., Redis, PostgreSQL).
chat_sessions: Dict[str, List[Dict[str, str]]] = {}

@router.post("/message", 
             response_model=ChatMessageResponse,
             summary="Send a chat message and get an AI response")
async def send_chat_message(request: ChatMessageRequest):
    """
    Handles an incoming chat message, gets a response from the AI,
    and maintains a simple session history.
    """
    session_id = request.session_id
    
    # Initialize chat session if it's new
    if session_id not in chat_sessions:
        chat_sessions[session_id] = []
    
    # Store user message
    chat_sessions[session_id].append({
        "role": "user",
        "content": request.message
    })
    
    # Get chat context for the AI (last 10 messages)
    context = chat_sessions[session_id][-10:]
    
    try:
        # Generate AI response using the actual LLM integration
        llm_response = await llm.generate_chat_response(request.message, context)
        ai_response_content = llm_response.content
    except Exception as e:
        # Fallback in case of an error with the LLM service
        print(f"AI response error: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The AI service is currently unavailable."
        )

    # Store AI response
    chat_sessions[session_id].append({
        "role": "assistant",
        "content": ai_response_content
    })
    
    return ChatMessageResponse(
        message=ai_response_content,
        session_id=session_id
    )

@router.get("/history/{session_id}", 
            response_model=List[Dict[str, str]],
            summary="Get chat history for a session")
async def get_chat_history(session_id: str):
    """Retrieves the chat history for a given session."""
    if session_id not in chat_sessions:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat session not found.")
    
    return chat_sessions[session_id]

@router.delete("/history/{session_id}", 
               response_model=Dict[str, str],
               summary="Clear chat history for a session")
async def clear_chat_history(session_id: str):
    """Clears the chat history for a given session."""
    if session_id in chat_sessions:
        del chat_sessions[session_id]
        return {"message": "Chat history cleared successfully."}
    
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat session not found.")