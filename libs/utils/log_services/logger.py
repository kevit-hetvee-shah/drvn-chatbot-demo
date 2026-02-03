import logging
import boto3
import watchtower
from logging.handlers import RotatingFileHandler
import os
from os.path import basename
import zipfile
from colorlog import ColoredFormatter
from libs.utils import config as config

def create_folder_if_not_exists(folder_path):
    """
     Creates a folder at the specified path if it does not already exist.

    Args:
        folder_path (str): The path to the folder to be created.

    Raises:
        OSError: If the folder cannot be created due to system-related issues.
    """
    if not os.path.exists(folder_path):
        os.makedirs(folder_path)


def setup_logger(app_name):
    """
    Sets up a logger for the specified application.

    This function configures a logger that writes log messages to both a file and the console. 
    The log file is managed by a RotatingFileHandler, which compresses old log files into zip archives.

    Args:
        app_name (str): The name of the application, used to name the log file.

    Returns:
        logging.Logger: Configured logger for the application.
    """
    logger = logging.getLogger(app_name)
    logger.propagate = False  # Prevent propagation to the root logger

    logger.setLevel(logging.INFO)
    logger_path = os.path.join("logs")
    create_folder_if_not_exists(logger_path)
    log_file_path = os.path.join("logs", f"{app_name}.log")

    def rotator(source, dest):
        """
         Compresses the source log file into a zip archive and removes the original file.

        Args:
            source (str): Path to the source log file.
            dest (str): Path to the destination zip archive.
        """
        zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED).write(source, basename(source))
        os.remove(source)

    fileHandler = RotatingFileHandler(log_file_path, backupCount=10, maxBytes=10240)
    fileHandler.namer = lambda name: name.replace(".log", "") + ".zip"
    fileHandler.rotator = rotator

    logFormatter = logging.Formatter(
        "%(asctime)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    fileHandler.setFormatter(logFormatter)

    logger.addHandler(fileHandler)

    # Create a colored log formatter for the console
    consoleFormatter = ColoredFormatter(
        "%(log_color)s%(asctime)s - %(levelname)s - %(message)s%(reset)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        reset=True,
        log_colors={
            "DEBUG": "cyan",
            "INFO": "green",
            "WARNING": "yellow",
            "ERROR": "red",
            "CRITICAL": "red,bg_white",
        },
    )

    consoleHandler = logging.StreamHandler()
    consoleHandler.setFormatter(consoleFormatter)
    logger.addHandler(consoleHandler)

    # boto3_client = boto3.client(
    #             'logs',
    #             aws_access_key_id=config.AWS_ACCESS_KEY_ID,
    #             aws_secret_access_key=config.AWS_SECRET_ACCESS_KEY,
    #             region_name=config.AWS_REGION
    #     )

    # cloudwatch_handler = watchtower.CloudWatchLogHandler(
    #         boto3_client=boto3_client,
    #         log_group=config.LOG_GROUP,
    #         log_stream_name=config.LOG_STREAM_NAME
    #     )

    # logger.addHandler(cloudwatch_handler)

    return logger
