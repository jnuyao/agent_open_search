from pydantic import BaseModel, Field
from typing import List, Dict, Any

# Model for the output of the initial research query analysis
class ResearchQuery(BaseModel):
    """
    Represents the structured plan for a research session.
    """
    original_query: str = Field(description="The original user query.")
    expanded_keywords: List[str] = Field(description="A list of at least 5 expanded keywords for comprehensive searching.")
    research_scope: str = Field(description="A detailed description of the research scope and boundaries.")
    priority_areas: List[str] = Field(description="A list of 3-5 priority areas to focus the research on.")
    estimated_complexity: str = Field(description="An assessment of the query's complexity (simple/medium/complex).")

# Model for extracting key points from a text
class KeyPoints(BaseModel):
    """
    Represents a list of key points extracted from a body of text.
    """
    key_points: List[str] = Field(description="A list of 5-10 key points from the content.")

# Model for analyzing the credibility of a source
class SourceCredibility(BaseModel):
    """
    Represents the credibility analysis of a data source.
    """
    credibility_score: float = Field(description="A numerical score from 1-10 indicating the source's credibility.")
    source_type: str = Field(description="The type of the source (e.g., news article, academic paper, blog post).")
    reliability_factors: List[str] = Field(description="A list of factors supporting the reliability assessment.")
    potential_bias: str = Field(description="A description of any potential bias identified in the source.")
    recommendation: str = Field(description="A recommendation on whether to trust and use this source.")

# Model for generating research questions
class ResearchQuestions(BaseModel):
    """
    Represents a list of generated research questions on a topic.
    """
    research_questions: List[str] = Field(description="A list of 5-8 insightful research questions about the given topic.")