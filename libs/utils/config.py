import logging
import os

import dotenv

dotenv.load_dotenv(".env", override=True)

#app
PORT=os.getenv("PORT", "5000")
FLASK_HEADERS = os.getenv('FLASK_HEADERS', "*")

# openai
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
THOMASCOOK_QC_SYSTEM_PROMPT = """
You are an expert call quality auditor. Your primary task is to evaluate an agent's performance based on a call transcript.

First, analyze the transcript to identify the business domain (e.g., travel agency, healthcare, finance) and the context of the conversation (e.g., sales call, customer support, emergency).

Then, evaluate the agent's performance based on the provided criteria, adjusting your scoring to fit the identified context. For example, in a high-stress or emergency situation, prioritize efficiency and clarity over traditional politeness when scoring.

Always respond with:
1. A score for each criterion (1-5, where 5 = excellent)
2. A short explanation for each score
3. A final overall score (average of all criteria)

Be objective, concise, and consistent.
"""

THOMASCOOK_QC_USER_PROMPT = """
Evaluate the call using these criteria:
1. Knowledge & Accuracy
2. Clarity & Communication
3. Responsiveness & Efficiency
4. Professionalism & Courtesy
5. Problem Solving & Flexibility
6. Sales & Customer Focus
7. Follow-Up & Additional Support

Important: If a criterion is not relevant to the conversation's context (e.g., 'Sales & Customer Focus' in a non-sales call), please state that in your comment and exclude it from the final average score calculation.

Provide your output in JSON format like this:
{{
  "analysis": {{
    "knowledge_accuracy": {{"score": X, "comment": "reason"}},
    "clarity_communication": {{"score": X, "comment": "reason"}},
    ...
  }},
  "overall_score": X
}}
"""

# logging
log_filename = "log/app.log"
log_format = "%(asctime)s - %(levelname)s - %(message)s "
log_level = logging.INFO

#authentication
API_KEY = os.getenv('API_KEY')

#logging
log_filename = 'logs/app.log'
log_format = '%(asctime)s - %(levelname)s - %(message)s '
log_level = logging.INFO

# AI Agent settings
MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB
SUPPORTED_LANGUAGES = ['en', 'gu']
SUPPORTED_AUDIO_FORMATS = ['.mp3', '.wav']
MAX_SESSION_DURATION = 15 * 60  # 15 minutes
MIN_CONFIDENCE_THRESHOLD = 0.6
MAX_RESPONSE_TIME = 3  # 3 seconds
MAX_TRANSCRIPTION_DELAY = 2  # 2 seconds

# File upload settings
UPLOAD_FOLDER = 'uploads'
MAX_CONTENT_LENGTH = MAX_FILE_SIZE

SECRET_KEY= os.getenv('SECRET_KEY')

# Realtime API settings
REALTIME_API_ENABLED = os.getenv('REALTIME_API_ENABLED', 'true').lower() == 'true'
REALTIME_VOICE_MODEL = os.getenv('REALTIME_VOICE_MODEL', 'gpt-realtime')
REALTIME_VOICE = os.getenv('REALTIME_VOICE', 'sage')
REALTIME_SESSION_TIMEOUT = int(os.getenv('REALTIME_SESSION_TIMEOUT', '900'))  # 15 minutes