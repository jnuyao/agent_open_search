import os
import json
import asyncio
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from openai import AsyncOpenAI
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

logger = logging.getLogger(__name__)

class LLMResponse(BaseModel):
    content: str
    tokens_used: int
    model: str
    timestamp: datetime

class ResearchQuery(BaseModel):
    original_query: str
    expanded_keywords: List[str]
    research_scope: str
    priority_areas: List[str]
    estimated_complexity: str

class LLMIntegration:
    def __init__(self):
        self.api_key = os.getenv("DEEPSEEK_API_KEY")
        if not self.api_key:
            raise ValueError("DEEPSEEK_API_KEY not found in environment variables.")
        # Use the OpenAI client, pointing it to the Deepseek API endpoint
        self.client = AsyncOpenAI(
            api_key=self.api_key,
            base_url="https://api.deepseek.com/v1"
        )
        self.model = "deepseek-chat"

    async def _call_llm(self, prompt: str, json_mode: bool = False) -> LLMResponse:
        """Calls the configured LLM API asynchronously, with optional JSON mode."""
        logger.info(f"Sending prompt to LLM (JSON mode: {json_mode}): '{prompt[:150]}...'")
        try:
            params = {
                "model": self.model,
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 4096,
                "temperature": 0.7,
            }
            if json_mode:
                params["response_format"] = {"type": "json_object"}

            response = await self.client.chat.completions.create(**params)
            logger.info("Successfully received response from LLM.")
            content = response.choices[0].message.content
            logger.info(f"LLM response content: {content[:500]}...")
            
            return LLMResponse(
                content=content,
                tokens_used=response.usage.total_tokens,
                model=self.model,
                timestamp=datetime.now()
            )
        except Exception as e:
            logger.error(f"LLM API error: {e}", exc_info=True)
            return LLMResponse(
                content=json.dumps({"error": "Failed to call LLM API", "details": str(e)}),
                tokens_used=0,
                model=self.model,
                timestamp=datetime.now()
            )

    async def analyze_research_query(self, query: str) -> ResearchQuery:
        """Analyzes user query and generates a research plan using the configured LLM."""
        prompt = f"""
        As a professional research analyst, analyze the following query and provide a detailed research plan.
        Query: "{query}"
        You MUST provide the information in a valid JSON object with these keys:
        - expanded_keywords: List of at least 5 expanded keywords.
        - research_scope: A description of the research scope.
        - priority_areas: List of 3-5 priority research areas.
        - estimated_complexity: Complexity assessment (simple/medium/complex).
        """
        response = await self._call_llm(prompt, json_mode=True)
        try:
            analysis_data = json.loads(response.content)
            return ResearchQuery(original_query=query, **analysis_data)
        except (json.JSONDecodeError, TypeError) as e:
            print(f"Error decoding research query analysis: {e}")
            return ResearchQuery(
                original_query=query,
                expanded_keywords=query.split(),
                research_scope=f"General research on {query}",
                priority_areas=["Key Facts", "Current Trends"],
                estimated_complexity="medium"
            )

    async def generate_chat_response(self, user_message: str, context: List[Dict] = None) -> LLMResponse:
        """Generates a chat response using the configured LLM."""
        context_str = "\n".join([f"{msg['type']}: {msg['message']}" for msg in (context or [])[-5:]])
        prompt = f"""
        You are DeepResearch Agent, a professional AI research assistant.
        History:
        {context_str}
        User: "{user_message}"
        Provide a helpful response. If the user asks a research-related question, suggest starting a research session.
        """
        return await self._call_llm(prompt)

    async def summarize_content(self, content: str, max_length: int = 500) -> str:
        """Summarizes content using the configured LLM."""
        prompt = f"Summarize the following content to under {max_length} words, retaining key information:\n\n{content}"
        response = await self._call_llm(prompt)
        return response.content

    async def extract_key_points(self, content: str) -> List[str]:
        """Extracts key points from content using the configured LLM."""
        prompt = f'Extract 5-10 key points from the following content. You MUST return a valid JSON object with a single key "key_points" containing a list of strings.\n\n{content}'
        response = await self._call_llm(prompt, json_mode=True)
        try:
            return json.loads(response.content).get("key_points", [])
        except (json.JSONDecodeError, TypeError):
            return []

    async def analyze_source_credibility(self, source_url: str, content: str) -> Dict[str, Any]:
        """Analyzes source credibility using the configured LLM."""
        prompt = f"""
        Analyze the credibility of the source below. You MUST return a valid JSON object with these keys: credibility_score (1-10), source_type, reliability_factors, potential_bias, recommendation.
        URL: {source_url}
        Content (first 500 chars): {content[:500]}...
        """
        response = await self._call_llm(prompt, json_mode=True)
        try:
            return json.loads(response.content)
        except (json.JSONDecodeError, TypeError):
            return {"credibility_score": 0, "recommendation": "Could not analyze source."}

    async def generate_research_questions(self, topic: str) -> List[str]:
        """Generates research questions using the configured LLM."""
        prompt = f'Generate 5-8 insightful research questions about "{topic}". You MUST return a valid JSON object with a single key "research_questions" containing a list of strings.'
        response = await self._call_llm(prompt, json_mode=True)
        try:
            return json.loads(response.content).get("research_questions", [])
        except (json.JSONDecodeError, TypeError):
            return [f"What is the significance of {topic}?"]

# Global LLM instance
llm = LLMIntegration()