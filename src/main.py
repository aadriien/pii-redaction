###############################################################################
##  `main.py`                                                                ##
##                                                                           ##
##  Purpose: Orchestrates complete PII redaction pipeline                    ##
##  Steps: 1) Redact PII —> 2) Query LLM —> 3) Unredact Response             ##
###############################################################################


from redact_pii import PIIRedactor
from query_llm import LLMQuery, load_credentials, BASE_URL
from unredact_response import ResponseUnredactor, simulate_streaming_output


def main():
    # Test sample
    user_request = {
        'system_prompt': 'You are helping a user with tax filing. Their SSN is 123-45-6789.',
        'prompt': 'Hi, my email is john.doe@email.com and my phone number is (555) 123-4567. Can you help me file my taxes?'
    }
    
    # Step 1: Redact PII
    redactor = PIIRedactor()
    redacted_request = redactor.process_request(user_request)
    print(f"Redacted: {redacted_request}")
    print(f"Mappings: {redactor.mappings}")
    
    # Step 2: Query LLM
    try:
        api_key = load_credentials()
        llm = LLMQuery(api_key=api_key, base_url=BASE_URL)
        stream_response = llm.send_request(
            system_prompt=redacted_request['system_prompt'],
            user_prompt=redacted_request['prompt'],
            stream=True
        )
        
        if isinstance(stream_response, dict) and "error" in stream_response:
            print(f"Error: {stream_response['error']}")
            return
            
        # Step 3: Unredact streaming response
        unredactor = ResponseUnredactor(redactor.mappings)
        unredacted_stream = unredactor.process_streaming_response(stream_response)
        final_response = simulate_streaming_output(unredacted_stream)
        
        print()
        print("Final unredacted response:")
        print(final_response)
        
    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    main()


    