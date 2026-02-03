"""
DRVN Translation Service
Bilingual speech-to-speech translation system for two people speaking different languages.
"""

import json
import base64
import uuid
import threading
import queue
import requests
import time
from typing import Dict, Any, Optional, Callable
from datetime import datetime, timedelta

import libs.utils.config as config
from apps.drvn.services.DRVN_SYSTEM_PROMPT import get_translation_system_prompt
from libs.utils.log_services.logger import setup_logger

logger = setup_logger("drvn-translation-service")


class DRVNSession:
    """Represents an active DRVN translation session"""

    def __init__(self, session_id: str, instructor_language: str, student_language: str):
        self.session_id = session_id
        self.instructor_language = instructor_language
        self.student_language = student_language
        self.created_at = datetime.now()
        self.last_activity = datetime.now()
        self.is_active = True
        self.is_paused = False
        self.stop_event = threading.Event()
        self.client_sid = None

    def update_activity(self):
        """Update last activity timestamp"""
        self.last_activity = datetime.now()

    def is_expired(self, timeout_seconds: int = 1800) -> bool:
        """Check if session has expired (default 30 minutes)"""
        if not self.is_active:
            return True
        elapsed = (datetime.now() - self.last_activity).total_seconds()
        return elapsed > timeout_seconds


class DRVNTranslationService:
    """Service for managing bilingual speech-to-speech translation"""

    # Language code to name mapping
    LANGUAGES = {
        'en': 'English',
        'es': 'Spanish',
        'fr': 'French',
        'de': 'German',
        'it': 'Italian',
        'pt': 'Portuguese',
        'ru': 'Russian',
        'zh': 'Chinese (Mandarin)',
        'ja': 'Japanese',
        'ko': 'Korean',
        'ar': 'Arabic',
        'hi': 'Hindi',
        'nl': 'Dutch',
        'pl': 'Polish',
        'sv': 'Swedish',
        'da': 'Danish',
        'no': 'Norwegian',
        'fi': 'Finnish',
        'tr': 'Turkish',
        'vi': 'Vietnamese',
        'th': 'Thai',
        'id': 'Indonesian',
        'ms': 'Malay',
        'uk': 'Ukrainian',
        'cs': 'Czech',
        'el': 'Greek',
        'he': 'Hebrew',
        'ro': 'Romanian',
        'hu': 'Hungarian',
    }

    # Language code to ISO 639-1 mapping for OpenAI
    OPENAI_LANGUAGE_CODES = {
        'en': 'english',
        'es': 'spanish',
        'fr': 'french',
        'de': 'german',
        'it': 'italian',
        'pt': 'portuguese',
        'ru': 'russian',
        'zh': 'chinese',
        'ja': 'japanese',
        'ko': 'korean',
        'ar': 'arabic',
        'hi': 'hindi',
        'nl': 'dutch',
        'pl': 'polish',
        'sv': 'swedish',
        'da': 'danish',
        'no': 'norwegian',
        'fi': 'finnish',
        'tr': 'turkish',
        'vi': 'vietnamese',
        'th': 'thai',
        'id': 'indonesian',
        'ms': 'malay',
        'uk': 'ukrainian',
        'cs': 'czech',
        'el': 'greek',
        'he': 'hebrew',
        'ro': 'romanian',
        'hu': 'hungarian',
    }

    def __init__(self):
        self.openai_api_key = config.OPENAI_API_KEY
        self.base_url = "https://api.openai.com/v1"
        # Use the correct model name for OpenAI Realtime API
        self.realtime_model = getattr(config, 'REALTIME_VOICE_MODEL', 'gpt-realtime')
        self.voice = getattr(config, 'REALTIME_VOICE', 'sage')
        self.session_timeout = getattr(config, 'REALTIME_SESSION_TIMEOUT', 900)  # 15 minutes

        # Session management
        self.sessions: Dict[str, DRVNSession] = {}
        self.session_lock = threading.Lock()

        # Translation audio queue (for playing translated speech)
        self.audio_queues: Dict[str, queue.Queue] = {}

        if not self.openai_api_key:
            logger.error("OpenAI API key not configured for DRVN service")
            raise ValueError("OPENAI_API_KEY is required for DRVN service")

        logger.info("DRVN Translation Service initialized successfully")

    def _build_translation_instructions(self, instructor_lang: str, student_lang: str) -> str:
        """Build translation instructions for the session"""
        instructor_language = self.LANGUAGES.get(instructor_lang, instructor_lang)
        student_language = self.LANGUAGES.get(student_lang, student_lang)

        return get_translation_system_prompt(instructor_language, student_language).strip()

    def create_session(self, instructor_language: str, student_language: str, client_sid: str) -> Dict[str, Any]:
        """
        Create a new DRVN translation session

        Args:
            instructor_language: Language code for Person 1 (Instructor)
            student_language: Language code for Person 2 (Student)
            client_sid: SocketIO client session ID

        Returns:
            Session creation result
        """
        try:
            session_id = str(uuid.uuid4())

            # Validate language codes
            if instructor_language not in self.LANGUAGES:
                return {
                    'success': False,
                    'error': 'invalid_instructor_language',
                    'message': f'Invalid instructor language: {instructor_language}'
                }
            if student_language not in self.LANGUAGES:
                return {
                    'success': False,
                    'error': 'invalid_student_language',
                    'message': f'Invalid student language: {student_language}'
                }

            # Create session
            session = DRVNSession(session_id, instructor_language, student_language)
            session.client_sid = client_sid

            with self.session_lock:
                self.sessions[session_id] = session
                self.audio_queues[session_id] = queue.Queue()

            logger.info(f"Created DRVN session {session_id}: {instructor_language} <-> {student_language}")

            return {
                'success': True,
                'session_id': session_id,
                'instructor_language': instructor_language,
                'student_language': student_language,
                'instructor_language_name': self.LANGUAGES[instructor_language],
                'student_language_name': self.LANGUAGES[student_language],
                'created_at': session.created_at.isoformat()
            }

        except Exception as e:
            logger.error(f"Error creating DRVN session: {str(e)}")
            return {
                'success': False,
                'error': 'session_creation_failed',
                'message': f'Failed to create session: {str(e)}'
            }

    def generate_ephemeral_token(self, session_id: str) -> Dict[str, Any]:
        """
        Generate ephemeral API token for a DRVN session

        Args:
            session_id: DRVN session identifier

        Returns:
            Ephemeral token result
        """
        with self.session_lock:
            session = self.sessions.get(session_id)

        if not session:
            return {
                'success': False,
                'error': 'session_not_found',
                'message': 'Session not found or expired'
            }

        logger.info(f"Generating ephemeral token for DRVN session {session_id}")

        # Build translation instructions
        instructions = self._build_translation_instructions(
            session.instructor_language,
            session.student_language
        )

        # Session configuration for ephemeral token - matches official OpenAI docs
        # https://platform.openai.com/docs/guides/realtime-webrtc
        session_config = {
            "session": {
                "type": "realtime",
                "model": self.realtime_model,
                "instructions": instructions,
                "audio": {
                    "output": {
                        "voice": self.voice
                    }
                }
            }
        }

        try:
            response = requests.post(
                f"{self.base_url}/realtime/client_secrets",
                headers={
                    "Authorization": f"Bearer {self.openai_api_key}",
                    "Content-Type": "application/json"
                },
                json=session_config,
                timeout=10
            )

            if response.status_code == 200:
                data = response.json()
                logger.info(f"Ephemeral token generated for session {session_id}")

                return {
                    'success': True,
                    'token': data.get('value'),
                    'expires_at': (datetime.now() + timedelta(seconds=self.session_timeout)).isoformat(),
                    'session_config': session_config['session']
                }
            else:
                logger.error(f"Failed to generate ephemeral token: {response.status_code} - {response.text}")
                return {
                    'success': False,
                    'error': f"OpenAI API error: {response.status_code}",
                    'message': response.text
                }

        except Exception as e:
            logger.error(f"Error generating ephemeral token: {str(e)}")
            return {
                'success': False,
                'error': 'token_generation_failed',
                'message': f'Failed to generate token: {str(e)}'
            }

    def create_webrtc_session(self, session_id: str, sdp_data: str) -> Dict[str, Any]:
        """
        Create WebRTC session for DRVN

        Args:
            session_id: DRVN session identifier
            sdp_data: Session Description Protocol data from client

        Returns:
            WebRTC session result
        """
        with self.session_lock:
            session = self.sessions.get(session_id)

        if not session:
            return {
                'success': False,
                'error': 'session_not_found',
                'message': 'Session not found or expired'
            }

        logger.info(f"Creating WebRTC session for DRVN {session_id}")
        logger.info(f"Language pair: {session.instructor_language} (Instructor) <-> {session.student_language} (Student)")

        # Build translation instructions
        instructions = self._build_translation_instructions(
            session.instructor_language,
            session.student_language
        )
        # Session configuration - correct structure for OpenAI API
        session_config = {
            "session": {
                "type": "realtime",
                "model": self.realtime_model,
                "instructions": instructions,
                "audio": {
                    "output": {
                        "voice": self.voice
                    }
                }
            }
        }

        try:
            session_json = json.dumps(session_config['session'])
            files = {
                'sdp': (None, sdp_data),
                'session': (None, session_json)
            }

            logger.info(f"Sending WebRTC session config for {session_id} with transcription enabled")

            response = requests.post(
                f"{self.base_url}/realtime/calls",
                headers={
                    "Authorization": f"Bearer {self.openai_api_key}"
                },
                files=files,
                timeout=15
            )

            if response.status_code in [200, 201]:
                logger.info(f"WebRTC session created for DRVN {session_id}")

                return {
                    'success': True,
                    'sdp': response.text,
                    'session_id': session_id
                }
            else:
                logger.error(f"Failed to create WebRTC session: {response.status_code} - {response.text}")
                return {
                    'success': False,
                    'error': f"OpenAI API error: {response.status_code}",
                    'message': response.text
                }

        except Exception as e:
            logger.error(f"Error creating WebRTC session: {str(e)}")
            return {
                'success': False,
                'error': 'webrtc_failed',
                'message': f'Failed to create WebRTC session: {str(e)}'
            }

    def pause_session(self, session_id: str) -> Dict[str, Any]:
        """Pause a DRVN session"""
        with self.session_lock:
            session = self.sessions.get(session_id)

        if not session:
            return {
                'success': False,
                'error': 'session_not_found',
                'message': 'Session not found or expired'
            }

        session.is_paused = True
        session.update_activity()

        logger.info(f"Paused DRVN session {session_id}")

        return {
            'success': True,
            'session_id': session_id,
            'status': 'paused'
        }

    def resume_session(self, session_id: str) -> Dict[str, Any]:
        """Resume a paused DRVN session"""
        with self.session_lock:
            session = self.sessions.get(session_id)

        if not session:
            return {
                'success': False,
                'error': 'session_not_found',
                'message': 'Session not found or expired'
            }

        session.is_paused = False
        session.update_activity()

        logger.info(f"Resumed DRVN session {session_id}")

        return {
            'success': True,
            'session_id': session_id,
            'status': 'active'
        }

    def stop_session(self, session_id: str) -> Dict[str, Any]:
        """Stop a DRVN session"""
        with self.session_lock:
            session = self.sessions.get(session_id)

        if not session:
            return {
                'success': False,
                'error': 'session_not_found',
                'message': 'Session not found or expired'
            }

        session.is_active = False
        session.stop_event.set()

        # Clean up audio queue
        if session_id in self.audio_queues:
            del self.audio_queues[session_id]

        # Mark for removal (will be cleaned up by cleanup task)
        session.update_activity()

        logger.info(f"Stopped DRVN session {session_id}")

        return {
            'success': True,
            'session_id': session_id,
            'status': 'stopped'
        }

    def get_session(self, session_id: str) -> Optional[DRVNSession]:
        """Get a session by ID"""
        with self.session_lock:
            return self.sessions.get(session_id)

    def get_available_languages(self) -> Dict[str, Any]:
        """Get list of available languages"""
        return {
            'success': True,
            'languages': self.LANGUAGES
        }

    def cleanup_expired_sessions(self):
        """Clean up expired sessions"""
        with self.session_lock:
            expired_sessions = [
                sid for sid, session in self.sessions.items()
                if session.is_expired()
            ]

            for session_id in expired_sessions:
                session = self.sessions[session_id]
                session.is_active = False
                session.stop_event.set()
                del self.sessions[session_id]

                if session_id in self.audio_queues:
                    del self.audio_queues[session_id]

                logger.info(f"Cleaned up expired DRVN session {session_id}")

            if expired_sessions:
                logger.info(f"Cleaned up {len(expired_sessions)} expired DRVN sessions")


# Create singleton instance
drvn_translation_service = DRVNTranslationService()
