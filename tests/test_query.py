import pytest
import requests

from unittest.mock import Mock, patch

from src.query_llm import LLMQuery, load_credentials, BASE_URL


class TestLLMQuery:
    def setup_method(self):
        self.llm = LLMQuery(api_key="test-api-key")
    
    def test_initialization(self):
        """Test LLMQuery initialization with valid inputs"""
        llm = LLMQuery(api_key="test-key", base_url="https://api.example.com")
        assert llm.api_key == "test-key"
        assert llm.base_url == "https://api.example.com"
    
    def test_initialization_default_url(self):
        """Test LLMQuery initialization with default base URL"""
        llm = LLMQuery(api_key="test-key")
        assert llm.api_key == "test-key"
        assert llm.base_url == BASE_URL
    
    @patch('requests.post')
    def test_send_request_success(self, mock_post):
        """Test successful API request"""
        # Mock successful response
        mock_response = Mock()
        mock_response.json.return_value = {
            "choices": [{
                "message": {
                    "content": "Hello! I'm doing great, thank you for asking."
                }
            }]
        }
        mock_response.raise_for_status.return_value = None
        mock_post.return_value = mock_response
        
        result = self.llm.send_request(
            system_prompt="You are a helpful assistant.",
            user_prompt="How are you today?",
            stream=False
        )
        
        # Verify the request was made correctly
        mock_post.assert_called_once()
        call_args = mock_post.call_args
        assert call_args[0][0] == f"{BASE_URL}/chat/completions"
        assert call_args[1]["headers"]["Authorization"] == "Bearer test-api-key"
        assert call_args[1]["json"]["messages"][0]["role"] == "system"
        assert call_args[1]["json"]["messages"][1]["role"] == "user"
        
        # Verify response
        assert "choices" in result
        assert result["choices"][0]["message"]["content"] == "Hello! I'm doing great, thank you for asking."
    
    @patch('requests.post')
    def test_send_request_network_error(self, mock_post):
        """Test API request with network error"""
        mock_post.side_effect = requests.exceptions.ConnectionError("Network error")
        
        result = self.llm.send_request(
            system_prompt="You are helpful.",
            user_prompt="Test prompt"
        )
        
        assert "error" in result
        assert "Network error" in result["error"]
    
    @patch('requests.post')
    def test_send_request_http_error(self, mock_post):
        """Test API request with HTTP error (like 401, 429, etc.)"""
        mock_response = Mock()
        mock_response.raise_for_status.side_effect = requests.exceptions.HTTPError("401 Unauthorized")
        mock_post.return_value = mock_response
        
        result = self.llm.send_request(
            system_prompt="You are helpful.",
            user_prompt="Test prompt"
        )
        
        assert "error" in result
        assert "401 Unauthorized" in result["error"]
    
    def test_get_response_text_valid(self):
        """Test extracting text from valid API response"""
        valid_response = {
            "choices": [{
                "message": {
                    "content": "This is the AI response text."
                }
            }]
        }
        
        text = self.llm.get_response_text(valid_response)
        assert text == "This is the AI response text."
    
    def test_get_response_text_invalid_structure(self):
        """Test extracting text from malformed API response"""
        invalid_responses = [
            {},  # Empty response
            {"choices": []},  # Empty choices
            {"choices": [{}]},  # Missing message
            {"choices": [{"message": {}}]},  # Missing content
            {"error": "Some error"}  # Error response
        ]
        
        for invalid_response in invalid_responses:
            text = self.llm.get_response_text(invalid_response)
            assert text is None
    
    def test_send_request_custom_model(self):
        """Test that custom model parameter is used correctly"""
        with patch('requests.post') as mock_post:
            mock_response = Mock()
            mock_response.json.return_value = {"choices": [{"message": {"content": "test"}}]}
            mock_response.raise_for_status.return_value = None
            mock_post.return_value = mock_response
            
            self.llm.send_request(
                system_prompt="Test system",
                user_prompt="Test user",
                model="gpt-4"
            )
            
            # Check that the custom model was used
            call_args = mock_post.call_args
            assert call_args[1]["json"]["model"] == "gpt-4"
    
    @patch('os.getenv')
    def test_load_credentials_success(self, mock_getenv):
        """Test successful loading of API credentials"""
        mock_getenv.return_value = "test-api-key-12345"
        
        api_key = load_credentials()
        assert api_key == "test-api-key-12345"
        mock_getenv.assert_called_once_with("OPENAI_API_KEY")
    
    @patch('os.getenv')
    def test_load_credentials_missing_key(self, mock_getenv):
        """Test load_credentials when API key is not set"""
        mock_getenv.return_value = None
        
        with pytest.raises(ValueError, match="OPENAI_API_KEY must be set in .env"):
            load_credentials()
    
    @patch('requests.post')
    def test_send_request_streaming_enabled(self, mock_post):
        """Test streaming request returns generator"""
        # Mock streaming response
        mock_response = Mock()
        mock_response.iter_lines.return_value = [
            b'data: {"choices": [{"delta": {"content": "Hello"}}]}',
            b'data: {"choices": [{"delta": {"content": " there!"}}]}',
            b'data: [DONE]'
        ]
        mock_response.raise_for_status.return_value = None
        mock_post.return_value = mock_response
        
        result = self.llm.send_request(
            system_prompt="Test system",
            user_prompt="Test user",
            stream=True
        )
        
        # Verify it's a generator
        chunks = list(result)
        assert chunks == ["Hello", " there!"]
        
        # Verify streaming was enabled in request
        call_args = mock_post.call_args
        assert call_args[1]["json"]["stream"] is True
        assert call_args[1]["stream"] is True
    
    @patch('requests.post')
    def test_send_request_streaming_disabled(self, mock_post):
        """Test non-streaming request returns JSON response"""
        mock_response = Mock()
        mock_response.json.return_value = {
            "choices": [{"message": {"content": "Complete response"}}]
        }
        mock_response.raise_for_status.return_value = None
        mock_post.return_value = mock_response
        
        result = self.llm.send_request(
            system_prompt="Test system",
            user_prompt="Test user",
            stream=False
        )
        
        # Verify it's a dict, not a generator
        assert isinstance(result, dict)
        assert result["choices"][0]["message"]["content"] == "Complete response"
        
        # Verify streaming was disabled in request
        call_args = mock_post.call_args
        assert call_args[1]["json"]["stream"] is False
        assert call_args[1]["stream"] is False
    
    @patch('requests.post')
    def test_streaming_chunks_parsing(self, mock_post):
        """Test streaming response chunk parsing handles various formats"""
        mock_response = Mock()
        mock_response.iter_lines.return_value = [
            b'data: {"choices": [{"delta": {"content": "First"}}]}',
            b'data: {"choices": [{"delta": {}}]}',  # Empty delta
            b'data: {"choices": [{"delta": {"content": ""}}]}',  # Empty content
            b'data: {"choices": [{"delta": {"content": " chunk"}}]}',
            b'data: invalid json',  # Invalid JSON should be ignored
            b'data: {"choices": [{"delta": {"content": "!"}}]}',
            b'data: [DONE]'
        ]
        mock_response.raise_for_status.return_value = None
        mock_post.return_value = mock_response
        
        result = self.llm.send_request(
            system_prompt="Test",
            user_prompt="Test",
            stream=True
        )
        
        chunks = list(result)
        # Should only get chunks with actual content, ignoring empty/invalid ones
        assert chunks == ["First", " chunk", "!"]
    
    @patch('requests.post')
    def test_streaming_network_error(self, mock_post):
        """Test streaming request with network error"""
        mock_post.side_effect = requests.exceptions.ConnectionError("Stream connection failed")
        
        result = self.llm.send_request(
            system_prompt="Test",
            user_prompt="Test",
            stream=True
        )
        
        # Should return error dict, not generator
        assert isinstance(result, dict)
        assert "error" in result
        assert "Stream connection failed" in result["error"]
    
    @patch('requests.post')
    def test_streaming_partial_tokens(self, mock_post):
        """Test streaming handles partial token scenarios like redacted PII"""
        mock_response = Mock()
        # Simulate chunks that might split redacted tokens
        mock_response.iter_lines.return_value = [
            b'data: {"choices": [{"delta": {"content": "Contact "}}]}',
            b'data: {"choices": [{"delta": {"content": "EMAIL_"}}]}',
            b'data: {"choices": [{"delta": {"content": "0001"}}]}',
            b'data: {"choices": [{"delta": {"content": " for help"}}]}',
            b'data: [DONE]'
        ]
        mock_response.raise_for_status.return_value = None
        mock_post.return_value = mock_response
        
        result = self.llm.send_request(
            system_prompt="Test",
            user_prompt="Test",
            stream=True
        )
        
        chunks = list(result)
        assert chunks == ["Contact ", "EMAIL_", "0001", " for help"]
        
        # Reconstruct full response
        full_response = "".join(chunks)
        assert full_response == "Contact EMAIL_0001 for help"


if __name__ == "__main__":
    pytest.main(["-v", __file__])

    