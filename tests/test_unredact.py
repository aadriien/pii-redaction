import pytest

from src.unredact_response import ResponseUnredactor, simulate_streaming_output


class TestResponseUnredactor:
    def setup_method(self):
        self.mappings = {
            "EMAIL_0001": "john.doe@example.com",
            "PHONE_NUMBER_0001": "555-123-4567",
            "SSN_0001": "123-45-6789"
        }
        self.unredactor = ResponseUnredactor(self.mappings)
    
    def test_initialization(self):
        """Test ResponseUnredactor initialization"""
        assert self.unredactor.mappings == self.mappings
        assert self.unredactor.buffer == ""
        assert self.unredactor.last_safe_output == ""
    
    def test_unredact_complete_response(self):
        """Test complete response unredaction"""
        redacted_text = "Please contact EMAIL_0001 or call PHONE_NUMBER_0001. Your SSN_0001 is on file."
        expected = "Please contact john.doe@example.com or call 555-123-4567. Your 123-45-6789 is on file."
        
        result = self.unredactor.unredact_complete_response(redacted_text)
        assert result == expected
    
    def test_unredact_no_tokens(self):
        """Test unredaction when no redacted tokens present"""
        text = "This is a normal response with no PII tokens."
        result = self.unredactor.unredact_complete_response(text)
        assert result == text
    
    def test_streaming_safe_chunks(self):
        """Test streaming with chunks that don't split tokens"""
        def safe_stream():
            chunks = [
                "Hello! Contact ",
                "EMAIL_0001",
                " or call ",
                "PHONE_NUMBER_0001",
                " for help."
            ]
            for chunk in chunks:
                yield chunk
        
        result_chunks = list(self.unredactor.process_streaming_response(safe_stream()))
        full_result = "".join(result_chunks)
        
        expected = "Hello! Contact john.doe@example.com or call 555-123-4567 for help."
        assert full_result == expected
    
    def test_streaming_partial_tokens(self):
        """Test streaming handles partial tokens correctly"""
        def partial_stream():
            chunks = [
                "Contact ",
                "EMAIL_",  # Partial token - should be held back
                "0001 for help"
            ]
            for chunk in chunks:
                yield chunk
        
        result_chunks = list(self.unredactor.process_streaming_response(partial_stream()))
        full_result = "".join(result_chunks)
        
        # Should not show "EMAIL_" partially, only complete unredacted result
        expected = "Contact john.doe@example.com for help"
        assert full_result == expected
        
        # Verify no partial tokens in any individual chunk
        for chunk in result_chunks:
            assert "EMAIL_" not in chunk  # Should never show partial token
    
    def test_streaming_multiple_partial_tokens(self):
        """Test streaming with multiple overlapping partial tokens"""
        def complex_stream():
            chunks = [
                "Your info: ",
                "EMAIL_",
                "0001 and ",
                "PHONE_NUMBER_",
                "0001. SSN: ",
                "SSN_",
                "0001"
            ]
            for chunk in chunks:
                yield chunk
        
        result_chunks = list(self.unredactor.process_streaming_response(complex_stream()))
        full_result = "".join(result_chunks)
        
        expected = "Your info: john.doe@example.com and 555-123-4567. SSN: 123-45-6789"
        assert full_result == expected
        
        # Verify no partial tokens appear
        for chunk in result_chunks:
            assert "EMAIL_" not in chunk
            assert "PHONE_NUMBER_" not in chunk
            assert "SSN_" not in chunk
    
    def test_streaming_edge_case_token_boundary(self):
        """Test edge case where token appears at chunk boundaries"""
        def boundary_stream():
            chunks = [
                "Call ",
                "EMAIL_",  # Start of real token - should be held back
                "0001 or contact ",
                "PHONE_NUMBER_0001",  # Complete token
                " today"
            ]
            for chunk in chunks:
                yield chunk
        
        result_chunks = list(self.unredactor.process_streaming_response(boundary_stream()))
        full_result = "".join(result_chunks)
        
        expected = "Call john.doe@example.com or contact 555-123-4567 today"
        assert full_result == expected
        
        # Verify no partial tokens appear in any chunk
        for chunk in result_chunks:
            assert "EMAIL_" not in chunk
    
    def test_streaming_no_redacted_content(self):
        """Test streaming with content that has no redacted tokens"""
        def normal_stream():
            chunks = [
                "This is ",
                "a normal ",
                "response with ",
                "no PII tokens."
            ]
            for chunk in chunks:
                yield chunk
        
        result_chunks = list(self.unredactor.process_streaming_response(normal_stream()))
        full_result = "".join(result_chunks)
        
        expected = "This is a normal response with no PII tokens."
        assert full_result == expected
    
    def test_empty_mappings(self):
        """Test unredactor with empty mappings"""
        empty_unredactor = ResponseUnredactor({})
        
        text = "EMAIL_0001 and PHONE_NUMBER_0001"
        result = empty_unredactor.unredact_complete_response(text)
        
        # Should return unchanged since no mappings exist
        assert result == text
    
    def test_simulate_streaming_output_function(self):
        """Test the simulate_streaming_output helper function"""
        def test_chunks():
            return ["Hello ", "world", "!"]
        
        # This function prints to console, so we just verify it doesn't crash
        # and returns the expected combined result
        result = simulate_streaming_output(test_chunks())
        assert result == "Hello world!"


if __name__ == "__main__":
    pytest.main(["-v", __file__])

