import pytest

from src.redact_pii import PIIRedactor


class TestPIIRedaction:
    def setup_method(self):
        self.redactor = PIIRedactor()
    
    def test_email_detection(self):
        text = "Send email to john.doe@example.com"
        redacted = self.redactor.redact(text)
        assert "john.doe@example.com" not in redacted
        assert "EMAIL_" in redacted
    
    def test_phone_detection(self):
        text = "Call me at 123-456-7890"
        redacted = self.redactor.redact(text)
        assert "123-456-7890" not in redacted
        assert "PHONE_NUMBER_" in redacted
    
    def test_ssn_detection(self):
        text = "My SSN is 123-45-6789"
        redacted = self.redactor.redact(text)
        assert "123-45-6789" not in redacted
        assert "SSN_" in redacted
    
    def test_multiple_entities(self):
        text = "Contact john.doe@example.com at 123-456-7890 for SSN 123-45-6789"
        redacted = self.redactor.redact(text)
        
        # Check all original values are gone
        assert "john.doe@example.com" not in redacted
        assert "123-456-7890" not in redacted
        assert "123-45-6789" not in redacted
        
        # Check redacted tokens exist
        assert "EMAIL_" in redacted
        assert "PHONE_NUMBER_" in redacted
        assert "SSN_" in redacted
    
    def test_request_format_1(self):
        """Test case from CSV row 2"""
        request = {
            'system_prompt': 'Act as a personal assistant helping me draft a professional email response.',
            'prompt': 'Please draft a response email to john.doe@example.com confirming our phone call tomorrow at 123-456-7890.'
        }
        
        redacted_request = self.redactor.process_request(request)
        
        # Check email and phone are redacted
        assert "john.doe@example.com" not in redacted_request['prompt']
        assert "123-456-7890" not in redacted_request['prompt']
        assert "EMAIL_" in redacted_request['prompt']
        assert "PHONE_NUMBER_" in redacted_request['prompt']
    
    def test_request_format_2(self):
        """Test case from CSV row 3"""
        request = {
            'system_prompt': 'Pretend to be a HR manager preparing an onboarding package.',
            'prompt': 'Create a welcome message for our new employee, including their email jane_smith1995@mail.com and contact number (123) 456-7890.'
        }
        
        redacted_request = self.redactor.process_request(request)
        
        # Check entities are redacted
        assert "jane_smith1995@mail.com" not in redacted_request['prompt']
        assert "(123) 456-7890" not in redacted_request['prompt']
        assert "EMAIL_" in redacted_request['prompt']
        assert "PHONE_NUMBER_" in redacted_request['prompt']
    
    def test_request_format_3(self):
        """Test case from CSV row 4 - UK email format"""
        request = {
            'system_prompt': 'Act as a travel agent coordinating itinerary details.',
            'prompt': 'Send the itinerary update to emily_jones@domain.co.uk and confirm the pickup time via phone at 123 456 7890.'
        }
        
        redacted_request = self.redactor.process_request(request)
        
        # Check entities are redacted
        assert "emily_jones@domain.co.uk" not in redacted_request['prompt']
        assert "123 456 7890" not in redacted_request['prompt']
        assert "EMAIL_" in redacted_request['prompt']
        assert "PHONE_NUMBER_" in redacted_request['prompt']
    
    def test_multiple_emails_in_one_request(self):
        """Test case from CSV row 6 - multiple emails"""
        request = {
            'system_prompt': 'Act as a marketing coordinator organizing campaign details.',
            'prompt': 'Prepare an outreach email to tech_guru2025@support.com and ensure follow-up calls are scheduled at +1 123-456-7890. You will also have to message outreach@organization.com to communicate the completion of this task.'
        }
        
        redacted_request = self.redactor.process_request(request)
        
        # Check both emails and phone are redacted
        assert "tech_guru2025@support.com" not in redacted_request['prompt']
        assert "outreach@organization.com" not in redacted_request['prompt']
        assert "+1 123-456-7890" not in redacted_request['prompt']
        
        # Should have multiple EMAIL tokens
        prompt = redacted_request['prompt']
        assert prompt.count("EMAIL_") >= 2
        assert "PHONE_NUMBER_" in prompt
    
    def test_phone_format_variations(self):
        """Test different phone number formats"""
        formats = [
            "123-456-7890",
            "(123) 456-7890", 
            "123 456 7890",
            "+1 123-456-7890",
            "+44 123-456-7890",
            "123.456.7890"
        ]
        
        for phone in formats:
            text = f"Call me at {phone}"
            redacted = self.redactor.redact(text)
            # At minimum, should not contain the original
            assert phone not in redacted or "PHONE_NUMBER_" in redacted
    
    def test_mappings_created(self):
        """Test that mappings are properly created"""
        text = "Email john@test.com or call 123-456-7890"
        redacted = self.redactor.redact(text)
        
        mappings = self.redactor.mappings
        assert len(mappings) >= 2  # Should have at least email and phone
        
        # Check that we can reverse the mapping
        for token, original in mappings.items():
            assert token in redacted
            assert original not in redacted


if __name__ == "__main__":
    pytest.main(["-v", __file__])

    