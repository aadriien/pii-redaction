###############################################################################
##  `redact_pii.py`                                                          ##
##                                                                           ##
##  Purpose: Redacts sensitive info (PII) from text prompt                   ##
###############################################################################


import re
from presidio_analyzer import AnalyzerEngine


class PIIRedactor:
    def __init__(self):
        self.analyzer = AnalyzerEngine()
        self.entities = [
            "US_SSN", 
            "PHONE_NUMBER", 
            "EMAIL_ADDRESS"
        ]
        self.counters = {
            "SSN": 0, 
            "EMAIL": 0, 
            "PHONE_NUMBER": 0
        }
        self.mappings = {} # redacted_token -> original_value
        
    
    def find_pii(self, text):
        """Find PII entities in text"""

        # Get presidio results
        results = self.analyzer.analyze(
            text=text, 
            entities=self.entities, 
            language="en", 
            score_threshold=0.1 # lower threshold for more attentive detection
        )
        
        # Add manual SSN detection with regex (in case missed by presidio)
        ssn_pattern = r"\b\d{3}-\d{2}-\d{4}\b"

        for match in re.finditer(ssn_pattern, text):
            # Create a fake result object for SSN
            class FakeResult:
                def __init__(self, entity_type, start, end, score=0.9):
                    self.entity_type = entity_type
                    self.start = start
                    self.end = end
                    self.score = score
            
            results.append(FakeResult("US_SSN", match.start(), match.end()))

        return results
    

    def make_token(self, entity_type):
        """Generate a redacted token like SSN_0001"""

        if entity_type == "US_SSN":
            self.counters["SSN"] += 1
            return f"SSN_{self.counters["SSN"]:04d}"
        
        elif entity_type == "EMAIL_ADDRESS":
            self.counters["EMAIL"] += 1
            return f"EMAIL_{self.counters["EMAIL"]:04d}"
        
        elif entity_type == "PHONE_NUMBER":
            self.counters["PHONE_NUMBER"] += 1
            return f"PHONE_NUMBER_{self.counters["PHONE_NUMBER"]:04d}"
    

    def redact(self, text):
        """Replace PII with tokens, then save mapping"""

        results = self.find_pii(text)
        redacted_text = text
        
        # Process from end to beginning to maintain positions 
        for result in sorted(results, key=lambda x: x.start, reverse=True):
            original = text[result.start:result.end]
            token = self.make_token(result.entity_type)
            
            # Save mapping and replace in text
            self.mappings[token] = original
            redacted_text = redacted_text[:result.start] + token + redacted_text[result.end:]
        
        return redacted_text
    

    def process_request(self, request):
        """Redact both system_prompt and prompt fields"""

        result = {}
        
        if "system_prompt" in request:
            result["system_prompt"] = self.redact(request["system_prompt"])
        
        if "prompt" in request:
            result["prompt"] = self.redact(request["prompt"])
        
        return result


if __name__ == "__main__":
    redactor = PIIRedactor()
    
    test_request = {
        "system_prompt": "You are helping a user with tax filing. Their SSN is 123-45-6789.",
        "prompt": "Hi, my email is john.doe@email.com and my phone number is 555 1234567. Can you help me file my taxes?"
    }
    
    redacted = redactor.process_request(test_request)
    
    print("Original:")
    print(test_request)
    print("\nRedacted:")
    print(redacted)
    print("\nMappings:")
    print(redactor.mappings)