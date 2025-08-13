import pytest
import os
from app.ai_processing.llm_integration import LLMIntegration, LLMResponse

# This test requires a valid DEEPSEEK_API_KEY to be set in the environment
# The test will be skipped if the key is not found.
pytestmark = pytest.mark.skipif(
    not os.getenv("DEEPSEEK_API_KEY"), reason="DEEPSEEK_API_KEY not set in environment"
)

@pytest.mark.asyncio
async def test_deepseek_api_call_successful():
    """
    Tests the integration with the Deepseek API by making a simple call.
    This implicitly validates the API key.
    """
    try:
        # Initialize the LLM integration class
        llm = LLMIntegration()
    except ValueError as e:
        pytest.fail(f"Failed to initialize LLMIntegration: {e}")

    # Define a simple test prompt
    test_message = "Hello! This is a test."

    # Call the chat response generator
    response = await llm.generate_chat_response(user_message=test_message)

    # 1. Check if the response is of the correct type
    assert isinstance(response, LLMResponse), "Response should be an LLMResponse object"

    # 2. Check that the API call did not return our custom error message
    assert "error" not in response.content.lower(), f"API call returned an error: {response.content}"
    
    # 3. Check that the response content is not empty
    assert response.content, "Response content should not be empty"

    # 4. Check that tokens were used, indicating a successful transaction
    assert response.tokens_used > 0, "Tokens used should be greater than zero for a successful call"

    print(f"\nTest successful! Received response from Deepseek: '{response.content[:80]}...'")