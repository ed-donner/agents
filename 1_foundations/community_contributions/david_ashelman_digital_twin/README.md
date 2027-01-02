# Professional AI Digital Twin

## Author
David Ashelman - Software Engineering and IT Veteran with 27+ years of experience.

## Overview
An enhanced implementation of Ed Donner's Week 1 Digital Twin exercise, emphasizing reliability, maintainability, defensive programming, and professional context engineering.

## Enhancements
- Flexible email and telephone contact capture.
- Optional visitor name and professional notes.
- Preservation of original telephone number formatting.
- Explicit authorized tool registry instead of unrestricted globals().
- Tool execution exception handling.
- Multiple tool-call processing.
- Professional system prompt and prompt injection precautions.
- Pushover notification integration.
- Modular Python architecture.
- Cloud deployment using Render.

## Local Installation
1. Install dependencies: `pip install -r requirements.txt`
2. Configure OPENAI_API_KEY, PUSHOVER_USER, and PUSHOVER_TOKEN in your local environment.
3. Replace linkedin.pdf and summary.txt with your own professional information.
4. Start the application: `python app.py`

## Live Demonstration
https://agents-akxo.onrender.com/

## Security and Privacy
Never commit API keys, .env files, credentials, confidential documents, or visitor contact records.

## Acknowledgments
Special thanks to Edward Donner for his excellent AI Engineer Agentic Track course and original Digital Twin exercise.
