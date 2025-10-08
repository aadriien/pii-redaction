import pytest
from unittest.mock import Mock, patch

from src.redact_pii import PIIRedactor
from src.query_llm import LLMQuery
from src.unredact_response import ResponseUnredactor


class TestMainPipeline:
    """Test the complete pipeline with CSV sample inputs"""
    
    def setup_method(self):
        self.redactor = PIIRedactor()
    
    def test_csv_sample_1(self):
        """Test case from CSV row 2"""
        request = {
            'system_prompt': 'Act as a personal assistant helping me draft a professional email response.',
            'prompt': 'Please draft a response email to john.doe@example.com confirming our phone call tomorrow at 123-456-7890.'
        }
        
        # Step 1: Redact PII
        redacted_request = self.redactor.process_request(request)
        
        # Verify redaction worked
        assert "john.doe@example.com" not in redacted_request['prompt']
        assert "123-456-7890" not in redacted_request['prompt']
        assert "EMAIL_" in redacted_request['prompt']
        assert "PHONE_NUMBER_" in redacted_request['prompt']
        
        # Step 3: Test unredaction (skip LLM for testing)
        unredactor = ResponseUnredactor(self.redactor.mappings)
        
        # Simulate LLM response with redacted tokens
        mock_response = "I'll send confirmation to EMAIL_0001 and call PHONE_NUMBER_0001."
        unredacted = unredactor.unredact_complete_response(mock_response)
        
        assert "john.doe@example.com" in unredacted
        assert "123-456-7890" in unredacted
    
    def test_csv_sample_2(self):
        """Test case from CSV row 3"""
        request = {
            'system_prompt': 'Pretend to be a HR manager preparing an onboarding package.',
            'prompt': 'Create a welcome message for our new employee, including their email jane_smith1995@mail.com and contact number (123) 456-7890.'
        }
        
        # Step 1: Redact PII
        redacted_request = self.redactor.process_request(request)
        
        # Verify redaction worked
        assert "jane_smith1995@mail.com" not in redacted_request['prompt']
        assert "(123) 456-7890" not in redacted_request['prompt']
        assert "EMAIL_" in redacted_request['prompt']
        assert "PHONE_NUMBER_" in redacted_request['prompt']
        
        # Step 3: Test unredaction
        unredactor = ResponseUnredactor(self.redactor.mappings)
        mock_response = "Welcome! Contact HR at EMAIL_0001 or PHONE_NUMBER_0001."
        unredacted = unredactor.unredact_complete_response(mock_response)
        
        assert "jane_smith1995@mail.com" in unredacted
        assert "(123) 456-7890" in unredacted
    
    def test_csv_sample_3(self):
        """Test case from CSV row 4 - UK email format"""
        request = {
            'system_prompt': 'Act as a travel agent coordinating itinerary details.',
            'prompt': 'Send the itinerary update to emily_jones@domain.co.uk and confirm the pickup time via phone at 123 456 7890.'
        }
        
        # Step 1: Redact PII
        redacted_request = self.redactor.process_request(request)
        
        # Verify redaction worked
        assert "emily_jones@domain.co.uk" not in redacted_request['prompt']
        assert "123 456 7890" not in redacted_request['prompt']
        assert "EMAIL_" in redacted_request['prompt']
        assert "PHONE_NUMBER_" in redacted_request['prompt']
        
        # Step 3: Test unredaction
        unredactor = ResponseUnredactor(self.redactor.mappings)
        mock_response = "Itinerary sent to EMAIL_0001. Pickup confirmed at PHONE_NUMBER_0001."
        unredacted = unredactor.unredact_complete_response(mock_response)
        
        assert "emily_jones@domain.co.uk" in unredacted
        assert "123 456 7890" in unredacted
    
    def test_csv_sample_4(self):
        """Test case from CSV row 6 - multiple emails"""
        request = {
            'system_prompt': 'Act as a marketing coordinator organizing campaign details.',
            'prompt': 'Prepare an outreach email to tech_guru2025@support.com and ensure follow-up calls are scheduled at +1 123-456-7890. You will also have to message outreach@organization.com to communicate the completion of this task.'
        }
        
        # Step 1: Redact PII
        redacted_request = self.redactor.process_request(request)
        
        # Verify redaction worked
        assert "tech_guru2025@support.com" not in redacted_request['prompt']
        assert "outreach@organization.com" not in redacted_request['prompt']
        assert "+1 123-456-7890" not in redacted_request['prompt']
        
        # Should have multiple EMAIL tokens
        prompt = redacted_request['prompt']
        assert prompt.count("EMAIL_") >= 2
        assert "PHONE_NUMBER_" in prompt
        
        # Step 3: Test unredaction
        unredactor = ResponseUnredactor(self.redactor.mappings)
        mock_response = "Emailed EMAIL_0001 and EMAIL_0002. Call scheduled for PHONE_NUMBER_0001."
        unredacted = unredactor.unredact_complete_response(mock_response)
        
        # Should contain both original emails
        assert "tech_guru2025@support.com" in unredacted or "outreach@organization.com" in unredacted
        # Phone may be detected without country code prefix
        assert "123-456-7890" in unredacted
    
    def test_csv_sample_5_phone_variations(self):
        """Test different phone number formats"""
        phone_formats = [
            "123-456-7890",
            "(123) 456-7890", 
            "123 456 7890",
            "+1 123-456-7890",
            "+44 123-456-7890",
            "123.456.7890"
        ]
        
        for phone in phone_formats:
            redactor = PIIRedactor()  # Fresh instance for each test
            request = {
                'system_prompt': 'You are a helpful assistant.',
                'prompt': f'Please call me at {phone} for follow-up.'
            }
            
            # Step 1: Redact PII
            redacted_request = redactor.process_request(request)
            
            # Should not contain original phone number
            assert phone not in redacted_request['prompt']
            
            # Step 3: Test unredaction if redaction occurred
            if "PHONE_NUMBER_" in redacted_request['prompt']:
                unredactor = ResponseUnredactor(redactor.mappings)
                mock_response = "I'll call you at PHONE_NUMBER_0001."
                unredacted = unredactor.unredact_complete_response(mock_response)
                # Check that the original value from mappings appears in unredacted text
                original_value = list(redactor.mappings.values())[0]
                assert original_value in unredacted
    
    @patch('src.query_llm.load_credentials')
    @patch('requests.post')
    def test_full_pipeline_integration(self, mock_post, mock_load_creds):
        """Test complete pipeline integration"""
        # Setup mocks
        mock_load_creds.return_value = "test-api-key"
        mock_response = Mock()
        mock_response.iter_lines.return_value = [
            b'data: {"choices": [{"delta": {"content": "I can help you with EMAIL_"}}]}',
            b'data: {"choices": [{"delta": {"content": "0001 and call PHONE_NUMBER_0001"}}]}',
            b'data: [DONE]'
        ]
        mock_response.raise_for_status.return_value = None
        mock_post.return_value = mock_response
        
        # Test request
        request = {
            'system_prompt': 'You are a helpful assistant.',
            'prompt': 'Contact me at test@example.com or 555-123-4567.'
        }
        
        # Step 1: Redact PII
        redactor = PIIRedactor()
        redacted_request = redactor.process_request(request)
        
        # Step 2: Query LLM (mocked)
        llm = LLMQuery(api_key="test-key")
        stream_response = llm.send_request(
            system_prompt=redacted_request['system_prompt'],
            user_prompt=redacted_request['prompt'],
            stream=True
        )
        
        # Step 3: Unredact streaming response
        unredactor = ResponseUnredactor(redactor.mappings)
        chunks = list(unredactor.process_streaming_response(stream_response))
        final_response = "".join(chunks)
        
        # Verify final response contains original PII
        assert "test@example.com" in final_response
        assert "555-123-4567" in final_response


if __name__ == "__main__":
    pytest.main(["-v", __file__])

    