"""
DRVN - Bilingual Speech-to-Speech Translation System
Real-time translation system for two people speaking different languages.
"""

from flask import Flask
from flask_cors import CORS
from flask_socketio import SocketIO

# Create Flask app
drvn_app = Flask(__name__)
drvn_app.config['SECRET_KEY'] = 'drvn-secret-key-change-in-production'

# Enable CORS
CORS(drvn_app, resources={r"/*": {"origins": "*"}})

# Initialize SocketIO - let it auto-detect async mode
# Use eventlet if available, otherwise fallback to threading
socketio = SocketIO(
    cors_allowed_origins="*",
    logger=False,
    engineio_logger=False,
    ping_timeout=60,
    ping_interval=25
)

# Import routes after app initialization to avoid circular imports
from .routes import drvn_router
