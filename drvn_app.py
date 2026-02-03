"""
DRVN App Runner
Standalone entry point for the DRVN Bilingual Translation System
"""

import libs.utils.config as config
from libs.utils.log_services.logger import setup_logger

logger = setup_logger("drvn-app")

# Configure DRVN to run on a different port (5001 by default)
DRVN_PORT = getattr(config, 'DRVN_PORT', 5001)


def start_drvn_server():
    """Start DRVN server with WebSocket support"""
    logger.info(f"Starting DRVN Bilingual Translation System on port {DRVN_PORT}")
    logger.info("Features enabled: Real-time speech-to-speech translation, Multi-language support")

    # Import here to avoid circular imports
    from apps.drvn import drvn_app, socketio
    from apps.drvn.routes.drvn_router import drvn_bp, set_socketio

    # Register the blueprint with the app
    drvn_app.register_blueprint(drvn_bp)

    # Initialize SocketIO with the app
    socketio.init_app(drvn_app)

    # Register SocketIO event handlers after initialization
    set_socketio(socketio)

    logger.info("DRVN app initialized with SocketIO support")

    # Use SocketIO run method to support WebSocket
    # Use more compatible settings
    socketio.run(
        drvn_app,
        host='0.0.0.0',
        port=int(DRVN_PORT),
        debug=False,  # Changed to False for stability
        use_reloader=False,  # Disable reloader to prevent duplicate initialization
        log_output=True,
        allow_unsafe_werkzeug=True
    )


if __name__ == "__main__":
    logger.info("Starting DRVN server!!!🚀")
    start_drvn_server()
