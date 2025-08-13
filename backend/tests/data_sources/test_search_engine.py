import pytest
import asyncio
from datetime import datetime
import sys
import os

# Add the 'backend' directory to the Python path to allow for absolute imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../')))

from app.data_sources.search_engine import SearchEngine, SearchResult

@pytest.mark.asyncio
async def test_search_falls_back_to_simulation_mode():
    """
    Test that the search engine falls back to simulation mode when no API keys are provided.
    This test explicitly unsets the environment variables to ensure the condition.
    """
    # Temporarily unset environment variables
    original_google_key = os.environ.pop('GOOGLE_SEARCH_API_KEY', None)
    original_bing_key = os.environ.pop('BING_SEARCH_API_KEY', None)

    try:
        search_engine = SearchEngine()
        query = "test query"
        num_results = 4
        
        async with search_engine as engine:
            results = await engine.search(query, num_results=num_results)
        
        assert isinstance(results, list)
        assert len(results) == num_results
        assert all(isinstance(r, SearchResult) for r in results)
        assert "comprehensive" in results[0].title.lower() # Check if simulation was used

    finally:
        # Restore environment variables
        if original_google_key:
            os.environ['GOOGLE_SEARCH_API_KEY'] = original_google_key
        if original_bing_key:
            os.environ['BING_SEARCH_API_KEY'] = original_bing_key

def test_enhance_query_logic():
    """
    Test the query enhancement logic for various search types.
    """
    search_engine = SearchEngine()
    query = "AI in healthcare"

    # Test 'academic' type
    academic_queries = search_engine._enhance_query(query, 'academic')
    assert len(academic_queries) <= 3
    assert query in academic_queries
    assert any("site:arxiv.org" in q for q in academic_queries)

    # Test 'news' type
    news_queries = search_engine._enhance_query(query, 'news')
    assert len(news_queries) <= 3
    assert query in news_queries
    assert any("site:reuters.com" in q for q in news_queries)

def test_deduplicate_results_logic():
    """
    Test the deduplication of search results based on URL.
    """
    search_engine = SearchEngine()
    
    now = datetime.now()
    result1 = SearchResult(title="A", url="http://example.com/a", snippet="", domain="example.com", publish_date=now, relevance_score=0.8, source_type="commercial", authority_score=0.5)
    result2 = SearchResult(title="B", url="http://example.com/b", snippet="", domain="example.com", publish_date=now, relevance_score=0.8, source_type="commercial", authority_score=0.5)
    result3 = SearchResult(title="A Duplicate", url="http://example.com/a", snippet="different snippet", domain="example.com", publish_date=now, relevance_score=0.7, source_type="commercial", authority_score=0.5)
    
    results = [result1, result2, result3]
    
    unique_results = search_engine._deduplicate_results(results)
    
    assert len(unique_results) == 2
    urls = {r.url for r in unique_results}
    assert "http://example.com/a" in urls
    assert "http://example.com/b" in urls

def test_authority_score_calculation():
    """
    Test the authority score calculation for known and unknown domains.
    """
    search_engine = SearchEngine()
    
    # Test known high-authority domain
    score_nature = search_engine._calculate_authority_score("https://www.nature.com/articles/123")
    assert score_nature == 0.95

    # Test known mid-authority domain
    score_github = search_engine._calculate_authority_score("https://github.com/project/repo")
    assert score_github == 0.8

    # Test domain with .edu TLD
    score_edu = search_engine._calculate_authority_score("https://some.university.edu/paper")
    assert score_edu == 0.8

    # Test unknown commercial domain
    score_unknown = search_engine._calculate_authority_score("https://www.randomblog.com/article")
    assert score_unknown == 0.5