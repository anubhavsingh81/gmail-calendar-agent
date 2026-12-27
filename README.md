# Gmail-Calender-Agent
\
Gmail-Calender-Agent is a FastAPI-based personal assistant for Gmail and Google Calendar.\
\
It uses LangGraph and Groq to understand natural-language requests, read inbox messages, inspect upcoming calendar events, draft email replies, and send drafts only after explicit human confirmation.\
\
\## Features\
\
\- OAuth 2.0 authentication with Google\
\- Gmail inbox and message reading\
\- Context-aware Gmail reply drafts\
\- Explicit confirmation before sending email\
\- Upcoming Google Calendar event lookup\
\- Conversation threading\
\- MongoDB-backed credentials and session storage\
\- Guardrails against prompt injection and unapproved tool usage\
\- Structured FastAPI endpoints\
\
\## Tech Stack\
\
\- Python\
\- FastAPI\
\- LangGraph\
\- LangChain\
\- Groq\
\- Google Gmail API\
\- Google Calendar API\
\- MongoDB\
\- Pydantic\
\- Google OAuth 2.0\
\
\## Prerequisites\
\
\- Python 3.10+\
\- MongoDB\
\- A Groq API key\
\- A Google Cloud OAuth client\
\- Gmail and Google Calendar APIs enabled in Google Cloud\
\
\## Installation\
\
\`\`\`bash\
git clone https\://github.com/omjaiswal45/MailCalendarAgent.git\
cd MailCalendarAgent\
\
python -m venv .venv\
source .venv/bin/activate\
\
pip install -r requirements.txt