import os
from dotenv import load_dotenv
from typing import List
from pydantic import SecretStr

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser, StrOutputParser

from .llm_models import (
    ResearchQuery,
    KeyPoints,
    SourceCredibility,
    ResearchQuestions
)

# Load environment variables from .env file
load_dotenv()

# --- Environment and API Key Validation ---
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
if not DEEPSEEK_API_KEY:
    raise ValueError("DEEPSEEK_API_KEY not found in environment variables. Please ensure it is set in your .env file.")

# 1. Initialize the LLM Client
# We use the ChatOpenAI class and point it to the Deepseek API endpoint.
# This standardizes our interaction with the LLM.
llm = ChatOpenAI(
    api_key=SecretStr(DEEPSEEK_API_KEY),
    base_url="https://api.deepseek.com/v1",
    model="deepseek-chat",
    temperature=0.7,
)

# 2. Refactor: Analyze Research Query
# This chain replaces the original `analyze_research_query` function.
# It's more robust because it uses a Pydantic parser for automatic validation.

# 2a. Define the desired output structure using our Pydantic model
query_analyzer_parser = PydanticOutputParser(pydantic_object=ResearchQuery)

# 2b. Create the prompt template
query_analyzer_prompt = ChatPromptTemplate.from_messages([
    ("system", (
        "You are a professional research analyst. Your task is to analyze a user's query "
        "and create a detailed research plan. Respond using the following format instructions:\n"
        "{format_instructions}"
    )),
    ("human", "Analyze the following research query: '{query}'")
])

# 2c. Build the LCEL Chain
# This chain pipes together the prompt, the LLM, and the parser.
# LangChain handles the logic of passing the formatted prompt to the LLM
# and then passing the LLM's output to the parser.
analyze_research_query_chain = query_analyzer_prompt | llm | query_analyzer_parser

# Example of how to invoke this chain:
# result = await analyze_research_query_chain.ainvoke({
#     "query": "What are the latest trends in AI?",
#     "format_instructions": query_analyzer_parser.get_format_instructions()
# })
# `result` will be a validated ResearchQuery object.

# 3. Refactor: Generate Chat Response (Simple String Output)
chat_response_prompt = ChatPromptTemplate.from_messages([
    ("system", (
        "You are DeepResearch Agent, a professional AI research assistant. "
        "Provide a helpful response. If the user asks a research-related question, "
        "suggest starting a research session."
    )),
    ("human", "{user_message}")
])
generate_chat_response_chain = chat_response_prompt | llm | StrOutputParser()


# 4. Refactor: Summarize Content (Simple String Output)
summarize_content_prompt = ChatPromptTemplate.from_template(
    "Summarize the following content to under {max_length} words, retaining key information:\n\n{content}"
)
summarize_content_chain = summarize_content_prompt | llm | StrOutputParser()


# 5. Refactor: Extract Key Points
key_points_parser = PydanticOutputParser(pydantic_object=KeyPoints)
extract_key_points_prompt = ChatPromptTemplate.from_template(
    "Extract 5-10 key points from the following content.\n"
    "{format_instructions}\n\n"
    "Content:\n{content}"
)
extract_key_points_chain = extract_key_points_prompt | llm | key_points_parser


# 6. Refactor: Analyze Source Credibility
credibility_parser = PydanticOutputParser(pydantic_object=SourceCredibility)
analyze_credibility_prompt = ChatPromptTemplate.from_template(
    "Analyze the credibility of the source below.\n"
    "{format_instructions}\n\n"
    "URL: {source_url}\n"
    "Content (first 500 chars): {content}..."
)
analyze_credibility_chain = analyze_credibility_prompt | llm | credibility_parser


# 7. Refactor: Generate Research Questions
questions_parser = PydanticOutputParser(pydantic_object=ResearchQuestions)
generate_questions_prompt = ChatPromptTemplate.from_template(
    "Generate 5-8 insightful research questions about '{topic}'.\n{format_instructions}"
)
generate_questions_chain = generate_questions_prompt | llm | questions_parser
