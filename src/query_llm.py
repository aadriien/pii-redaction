###############################################################################
##  `query_llm.py`                                                           ##
##                                                                           ##
##  Purpose: Sends a request to OpenAI with streaming enabled                ##
###############################################################################


import os
import json
import requests

from dotenv import load_dotenv
load_dotenv()


BASE_URL = "https://api.openai.com/v1"
MODEL = "gpt-3.5-turbo"


class LLMQuery:
    def __init__(self, api_key=None, base_url=BASE_URL):
        self.api_key = api_key
        self.base_url = base_url
        

    def send_request(self, system_prompt, user_prompt, model=MODEL, stream=True):
        """Send request to LLM API with system and user prompts"""
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }
        
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "stream": stream
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
                stream=stream
            )
            response.raise_for_status()
            
            if stream:
                return self._stream_chunks(response)
            else:
                return response.json()
            
        except requests.exceptions.RequestException as e:
            return {"error": str(e)}
    

    def _stream_chunks(self, response):
        """Generator that yields streaming chunks from API"""
        
        for line in response.iter_lines():
            if line:
                line = line.decode('utf-8')

                if line.startswith('data: '):
                    data = line[6:] # remove 'data: ' prefix
                    if data == '[DONE]':
                        break

                    try:
                        chunk = json.loads(data)
                        if 'choices' in chunk and len(chunk['choices']) > 0:
                            delta = chunk['choices'][0].get('delta', {})
                            content = delta.get('content', '')
                            
                            if content:
                                yield content
                                
                    except json.JSONDecodeError:
                        continue
            

    def get_response_text(self, response):
        """Extract text from API response"""

        try:
            return response["choices"][0]["message"]["content"]
        except (KeyError, IndexError):
            return None


def load_credentials():
    """Extract OpenAI API key from .env"""

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OPENAI_API_KEY must be set in .env")
    
    return api_key


if __name__ == "__main__":
    # Extract temporary API key 
    llm = LLMQuery(api_key=load_credentials())
    
    response = llm.send_request(
        system_prompt="You are helping a user with tax filing. Their SSN is SSN_001.",
        user_prompt="Hi, my email is EMAIL_0001 and my phone number is PHONE_NUMBER0001. Can you help me file my taxes?"
    )
    
    if "error" not in response:
        text = llm.get_response_text(response)
        print(f"Response: {text}")
    else:
        print(f"Error: {response['error']}")

