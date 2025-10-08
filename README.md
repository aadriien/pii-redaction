# 📨🔐 PII Redaction

This pipeline allows users to interact with LLMs in a way that preserves privacy and security. 

When a user sends a request, any sensitive information within the text content is redacted, and mappings are stored to preserve references to those identifiers. This safe / clean version of the prompt is then relayed to the LLM, which processes the request as usual, but with support for streaming enabled. The response is then processed (as a stream), with the key pieces of information un-redacted / restored to ensure a smooth experience for the user.   


## Approaching the Problem

### Steps Taken 

>**Setup**
>
>1. Initialized repo with basic structure (src, tests, Makefile, Poetry, etc)

>**Part 1**
>
>2. Implemented redaction (step 1) with `presidio-analyzer` 
>3. Tested redaction using example from instructions
>4. Noticed SSN was missed by spaCy NLP, so added Regex as secondary check
>5. Had Claude generate tests for redaction, pulling examples from CSV

>**Part 2**
>
>6. Moved OpenAI API key into `.env`, then used `dotenv` to extract
>7. Implemented LLM query (step 2) with key, without streaming at first
>8. Confirmed valid response with example from instructions
>9. Had Claude generate tests for querying, with `MagicMock` to avoid hitting real endpoint
>10. Revised LLM query to instead enable streaming
>11. Had Claude elaborate on tests for querying to verify streaming approach

>**Part 3**
>
>12. Implemented un-redaction (part 3), iterating with Claude for precision (given the nuance in processing)
>13. Noticed Claude wanted to recreate existing logic (from `Redactor`), so adjusted my setup for modularity
>14. Had Claude generate tests for un-redaction, with streaming in mind

>**Final**
>
>15. Wrote `main.py`, bringing logic together as cohesive pipeline
>16. Generated tests for `main.py`, with real examples from provided CSV


### Design Choices

- Comprehensive tests were a big focus for me given the nature of the problem / the importance of protecting sensitive data
- I debated incorporating `presidio-anonymizer` after seeing it referenced in documentation, but the output was of format `<PERSON>`, so I opted for a manual approach for redacted text  
- I leveraged Poetry for managing Python dependencies and packaging, as it's a tool I often use in my workflows



