"""
DRVN Router
Flask routes and SocketIO handlers for bilingual translation system
"""

from flask import Blueprint, render_template, request, jsonify
from flask_socketio import emit, join_room, leave_room
from apps.drvn.services.drvn_translation_service import drvn_translation_service
from libs.utils.log_services.logger import setup_logger
import libs.utils.config as config

logger = setup_logger("drvn-router")

# Create Blueprint
drvn_bp = Blueprint('drvn', __name__, url_prefix='/drvn')

# Track connected clients
connected_clients = {}

# Global socketio instance - will be set from drvn_app.py
_socketio = None

def set_socketio(socketio_instance):
    """Set the socketio instance for event handlers"""
    global _socketio
    _socketio = socketio_instance
    _register_socketio_handlers(socketio_instance)

def _register_socketio_handlers(socketio_instance):
    """Register SocketIO event handlers"""
    from flask import request as flask_request

    @socketio_instance.on('connect')
    def handle_connect():
        """Handle client connection"""
        try:
            client_id = flask_request.sid
            logger.info(f"DRVN client connected: {client_id}")

            connected_clients[client_id] = {
                'connected_at': None,
                'session_id': None
            }

            emit('connection_status', {
                'status': 'connected',
                'client_id': client_id,
                'message': 'Connected to DRVN translation service'
            })

        except Exception as e:
            logger.error(f"Connection error: {str(e)}")
            emit('connection_error', {'message': f'Connection error: {str(e)}'})

    @socketio_instance.on('disconnect')
    def handle_disconnect():
        """Handle client disconnection"""
        try:
            client_id = flask_request.sid
            logger.info(f"DRVN client disconnected: {client_id}")

            if client_id in connected_clients:
                session_id = connected_clients[client_id].get('session_id')
                if session_id:
                    session = drvn_translation_service.get_session(session_id)
                    if session and session.is_active:
                        drvn_translation_service.stop_session(session_id)
                        logger.info(f"Auto-stopped session {session_id} on disconnect")
                del connected_clients[client_id]

        except Exception as e:
            logger.error(f"Disconnect error: {str(e)}")

    @socketio_instance.on('join_session')
    def handle_join_session(data):
        """Handle client joining a session"""
        try:
            client_id = flask_request.sid
            session_id = data.get('session_id')

            if not session_id:
                emit('error', {'message': 'session_id is required'})
                return

            session = drvn_translation_service.get_session(session_id)
            if not session or not session.is_active:
                emit('error', {'message': 'Invalid session ID or session not active'})
                return

            join_room(f"drvn_{session_id}")

            if client_id in connected_clients:
                connected_clients[client_id]['session_id'] = session_id
                session.client_sid = client_id

            emit('session_joined', {
                'session_id': session_id,
                'instructor_language': session.instructor_language,
                'student_language': session.student_language,
                'status': 'active' if not session.is_paused else 'paused'
            })

            logger.info(f"Client {client_id} joined DRVN session {session_id}")

        except Exception as e:
            logger.error(f"Join session error: {str(e)}")
            emit('error', {'message': f'Failed to join session: {str(e)}'})

    @socketio_instance.on('leave_session')
    def handle_leave_session(data):
        """Handle client leaving a session"""
        try:
            client_id = flask_request.sid
            session_id = data.get('session_id')

            if session_id:
                leave_room(f"drvn_{session_id}")

            if client_id in connected_clients:
                connected_clients[client_id]['session_id'] = None

            emit('session_left', {'session_id': session_id})
            logger.info(f"Client {client_id} left DRVN session {session_id}")

        except Exception as e:
            logger.error(f"Leave session error: {str(e)}")

    @socketio_instance.on('start_translation')
    def handle_start_translation(data):
        """Handle start translation request"""
        try:
            client_id = flask_request.sid
            session_id = data.get('session_id')

            if not session_id:
                emit('error', {'message': 'session_id is required'})
                return

            result = drvn_translation_service.resume_session(session_id)

            if result.get('success'):
                emit('translation_started', {
                    'session_id': session_id,
                    'status': 'active'
                })

                socketio_instance.emit('session_status', {
                    'session_id': session_id,
                    'status': 'active'
                }, room=f"drvn_{session_id}")

                logger.info(f"Translation started for session {session_id}")
            else:
                emit('error', result)

        except Exception as e:
            logger.error(f"Start translation error: {str(e)}")
            emit('error', {'message': f'Failed to start translation: {str(e)}'})

    @socketio_instance.on('pause_translation')
    def handle_pause_translation(data):
        """Handle pause translation request"""
        try:
            client_id = flask_request.sid
            session_id = data.get('session_id')

            if not session_id:
                emit('error', {'message': 'session_id is required'})
                return

            result = drvn_translation_service.pause_session(session_id)

            if result.get('success'):
                emit('translation_paused', {
                    'session_id': session_id,
                    'status': 'paused'
                })

                socketio_instance.emit('session_status', {
                    'session_id': session_id,
                    'status': 'paused'
                }, room=f"drvn_{session_id}")

                logger.info(f"Translation paused for session {session_id}")
            else:
                emit('error', result)

        except Exception as e:
            logger.error(f"Pause translation error: {str(e)}")
            emit('error', {'message': f'Failed to pause translation: {str(e)}'})

    @socketio_instance.on('stop_translation')
    def handle_stop_translation(data):
        """Handle stop translation request"""
        try:
            client_id = flask_request.sid
            session_id = data.get('session_id')

            if not session_id:
                emit('error', {'message': 'session_id is required'})
                return

            result = drvn_translation_service.stop_session(session_id)

            if result.get('success'):
                emit('translation_stopped', {
                    'session_id': session_id,
                    'status': 'stopped'
                })

                socketio_instance.emit('session_status', {
                    'session_id': session_id,
                    'status': 'stopped'
                }, room=f"drvn_{session_id}")

                logger.info(f"Translation stopped for session {session_id}")
            else:
                emit('error', result)

        except Exception as e:
            logger.error(f"Stop translation error: {str(e)}")
            emit('error', {'message': f'Failed to stop translation: {str(e)}'})

    @socketio_instance.on('session_heartbeat')
    def handle_session_heartbeat(data):
        """Handle session heartbeat to keep session alive"""
        try:
            session_id = data.get('session_id')
            if session_id:
                session = drvn_translation_service.get_session(session_id)
                if session:
                    session.update_activity()
                    emit('heartbeat_ack', {'session_id': session_id})

        except Exception as e:
            logger.error(f"Heartbeat error: {str(e)}")

    @socketio_instance.on('webrtc_offer')
    def handle_webrtc_offer(data):
        """Handle WebRTC offer from client"""
        try:
            client_id = flask_request.sid
            session_id = data.get('session_id')
            sdp = data.get('sdp')

            if not session_id or not sdp:
                emit('error', {'message': 'session_id and sdp are required'})
                return

            logger.info(f"Received WebRTC offer from client {client_id} for session {session_id}")

            # Forward to OpenAI Realtime API
            result = drvn_translation_service.create_webrtc_session(session_id, sdp)

            if result.get('success'):
                # Send the answer back to the client
                emit('webrtc_answer', {
                    'session_id': session_id,
                    'sdp': result.get('sdp')
                })
                logger.info(f"Sent WebRTC answer to client {client_id}")
            else:
                emit('error', {'message': result.get('message', 'Failed to create WebRTC session')})

        except Exception as e:
            logger.error(f"WebRTC offer error: {str(e)}")
            emit('error', {'message': f'WebRTC error: {str(e)}'})

    @socketio_instance.on('webrtc_answer')
    def handle_webrtc_answer(data):
        """Handle WebRTC answer from client"""
        try:
            client_id = flask_request.sid
            session_id = data.get('session_id')
            sdp = data.get('sdp')

            logger.info(f"Received WebRTC answer from client {client_id} for session {session_id}")

            # Store the answer for the session
            session = drvn_translation_service.get_session(session_id)
            if session:
                session.webrtc_answer = sdp
                logger.info(f"Stored WebRTC answer for session {session_id}")

        except Exception as e:
            logger.error(f"WebRTC answer error: {str(e)}")

    @socketio_instance.on('ice_candidate')
    def handle_ice_candidate(data):
        """Handle ICE candidate from client"""
        try:
            client_id = flask_request.sid
            session_id = data.get('session_id')
            candidate = data.get('candidate')

            logger.debug(f"Received ICE candidate from client {client_id}")

            # Store ICE candidate for the session
            session = drvn_translation_service.get_session(session_id)
            if session:
                if not hasattr(session, 'ice_candidates'):
                    session.ice_candidates = []
                session.ice_candidates.append(candidate)

        except Exception as e:
            logger.error(f"ICE candidate error: {str(e)}")


@drvn_bp.route('/')
def index():
    """DRVN home page"""
    return render_template('drvn.html')


@drvn_bp.route('/api/languages', methods=['GET'])
def get_languages():
    """Get available languages"""
    result = drvn_translation_service.get_available_languages()
    return jsonify(result)


@drvn_bp.route('/api/session/create', methods=['POST'])
def create_session():
    """Create a new DRVN translation session"""
    try:
        data = request.get_json()
        instructor_language = data.get('instructor_language')
        student_language = data.get('student_language')

        if not instructor_language or not student_language:
            return jsonify({
                'success': False,
                'error': 'missing_languages',
                'message': 'Both instructor_language and student_language are required'
            }), 400

        # Get client ID from request (will be set after socket connection)
        client_sid = data.get('client_sid')

        result = drvn_translation_service.create_session(
            instructor_language,
            student_language,
            client_sid
        )

        if result.get('success'):
            return jsonify(result)
        else:
            return jsonify(result), 400

    except Exception as e:
        logger.error(f"Error creating session: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'server_error',
            'message': f'Failed to create session: {str(e)}'
        }), 500


@drvn_bp.route('/api/session/<session_id>/token', methods=['POST'])
def generate_token(session_id):
    """Generate ephemeral token for a session"""
    try:
        result = drvn_translation_service.generate_ephemeral_token(session_id)

        if result.get('success'):
            return jsonify(result)
        else:
            return jsonify(result), 400

    except Exception as e:
        logger.error(f"Error generating token: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'server_error',
            'message': f'Failed to generate token: {str(e)}'
        }), 500


@drvn_bp.route('/api/session/<session_id>/webrtc', methods=['POST'])
def create_webrtc(session_id):
    """Create WebRTC session"""
    try:
        data = request.get_json()
        sdp_data = data.get('sdp')

        if not sdp_data:
            return jsonify({
                'success': False,
                'error': 'missing_sdp',
                'message': 'SDP data is required'
            }), 400

        result = drvn_translation_service.create_webrtc_session(session_id, sdp_data)

        if result.get('success'):
            return jsonify(result)
        else:
            return jsonify(result), 400

    except Exception as e:
        logger.error(f"Error creating WebRTC session: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'server_error',
            'message': f'Failed to create WebRTC session: {str(e)}'
        }), 500
