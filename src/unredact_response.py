###############################################################################
##  `unredact_response.py`                                                   ##
##                                                                           ##
##  Purpose: Constructs unredacted text for user to see (post-LLM)           ##
###############################################################################


import time


class ResponseUnredactor:
    def __init__(self, mappings):
        """
        Initialize with mappings from redacted tokens to original values
        mappings: dict like {"EMAIL_0001": "john@example.com", "PHONE_NUMBER_0001": "123-456-7890"}
        This will be pulled from PIIRedactor.mappings
        """

        self.mappings = mappings
        self.buffer = ""
        self.last_safe_output = ""
        

    def process_streaming_response(self, stream_generator):
        """
        Process streaming chunks while ensuring no partial redacted tokens shown
        """

        for chunk in stream_generator:
            self.buffer += chunk
            safe_text = self._get_safe_output()
            
            # Only yield new content since last safe output
            if len(safe_text) > len(self.last_safe_output):
                new_content = safe_text[len(self.last_safe_output):]
                self.last_safe_output = safe_text
                yield new_content
                
                time.sleep(0.01) # simulate streaming delay visualization
        
        # Process any remaining buffer content at the end
        final_text = self._unredact_text(self.buffer)

        if len(final_text) > len(self.last_safe_output):
            yield final_text[len(self.last_safe_output):]
    
    
    def _get_safe_output(self):
        """
        Return only the portion of buffer that doesn't contain partial redacted tokens
        """
        
        # Find all potential token patterns in buffer
        token_patterns = []
        for token in self.mappings.keys():
            
            # Look for partial matches of this token
            for i in range(1, len(token) + 1):
                partial = token[:i]

                if partial in self.buffer:
                    # Find the last occurrence
                    last_pos = self.buffer.rfind(partial)
                    if last_pos != -1:
                        token_patterns.append((last_pos, partial, token))
        
        if not token_patterns:
            # No partial tokens, safe to return everything unredacted
            return self._unredact_text(self.buffer)
        
        # Find earliest position where partial token might start
        earliest_partial_pos = min(pos for pos, _, _ in token_patterns)
        
        # Check if any partial token at that position could be complete
        safe_end_pos = len(self.buffer)
        for pos, partial, full_token in token_patterns:
            if pos == earliest_partial_pos:
                # If this partial could be the start of a complete token,
                # only return content up to this position
                if self.buffer[pos:pos+len(partial)] == partial and len(partial) < len(full_token):
                    safe_end_pos = min(safe_end_pos, pos)
        
        # Return unredacted version of the safe portion
        safe_buffer = self.buffer[:safe_end_pos]
        return self._unredact_text(safe_buffer)
    

    def _unredact_text(self, text):
        """
        Replace redacted tokens with original values
        """

        result = text
        for token, original in self.mappings.items():
            result = result.replace(token, original)

        return result
    

    def unredact_complete_response(self, response_text):
        """
        Unredact a complete (non-streaming) response
        """

        return self._unredact_text(response_text)


def simulate_streaming_output(unredacted_chunks):
    """
    Helper function to simulate streaming output to console
    """

    print("\n=== Streaming Response ===")
    full_response = ""
    
    for chunk in unredacted_chunks:
        full_response += chunk
        print(chunk, end='', flush=True)
    
    print("\n=== End of Stream ===")
    return full_response


if __name__ == "__main__":
    # Simulate mappings that would come from PIIRedactor 
    # (main.py would pass redactor.mappings to this class)
    mappings = {
        "EMAIL_0001": "john.doe@example.com",
        "PHONE_NUMBER_0001": "123-456-7890",
        "SSN_0001": "123-45-6789"
    }
    
    print("Mappings from Redactor:", mappings)
    
    # Simulate streaming chunks from LLM that contain redacted tokens
    def mock_stream():
        chunks = [
            "Hello! I can help you with that. Please contact ",
            "EMAIL_",
            "0001 or call ",
            "PHONE_NUMBER_0001",
            " for assistance. Your SSN ",
            "SSN_0001",
            " is on file."
        ]
        for chunk in chunks:
            yield chunk
            time.sleep(0.1) # simulate network delay
    
    # Note that main.py would create unredactor with mappings 
    unredactor = ResponseUnredactor(mappings)
    unredacted_stream = unredactor.process_streaming_response(mock_stream())
    final_response = simulate_streaming_output(unredacted_stream)
    
    print(f"\nFinal response: {final_response}")
    
