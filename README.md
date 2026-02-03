## Getting Started (Development Setup)

### Prerequisites

- **Python 3.8+**
- **pip** for package management
- **ffmpeg** for audio processing

### Installation Steps

1. **Clone the repository:**
   ```bash
   git clone git@github.com:kevit-hetvee-shah/drvn-chatbot-demo.git
2. **Create and activate a virtual environment:**
    ```bash
    python3 -m venv .venv
    source .venv/bin/activate
3. **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

    ffmpeg:
    Install via package manager (Linux)
    ```bash
    sudo apt install ffmpeg
    ```
    OR from [ffmpeg.org](https://ffmpeg.org/download.html)

    OR run the following:
    ```bash
    chmod +x install_ffmpeg.sh && sudo ./install_ffmpeg.sh
    ```
    The shell script provides a convenient way to install ffmpeg on Debian-based systems.
4. **Set up environment variables:**
    Copy and configure .env file:
    ```bash
    cp example.env .env
    Add your required keys (e.g., OPENAI_API_KEY).
5. **Pre-commit Setup:**
    This project uses pre-commit hooks to maintain code quality. To install and activate pre-commit, run:
    ```bash
    pre-commit install
6. **Run the application:**
    ```bash
    # Run Thomas Cook Agent Assist with VAD
    python drvn_app.py
    ```

## App
- The app will run at localhost:5001/drvn
