import requests
import libs.utils.config as config
from libs.utils.log_services.logger import setup_logger

def send_teams(data: dict, app_name: str) -> int:
    logger = setup_logger("app")
    logger.info(f"Sending message to teams: {data}")
    if data["logLevel"] == "ERROR":
        theme_color = "E50E0E"
        url = config.TEAMS_ERROR_WEBHOOK
    else:
        theme_color = "3099BD"
        url = config.TEAMS_INFO_WEBHOOK
    content = f"""
    {{
        "occur_from": {data['occurFrom']},
        "server_name": {data['serverName']},
        "message":{data['message']}
    }}"""
    response = requests.post(
        url=url,
        headers={"Content-Type": "application/json"},
        json={
            "themeColor": theme_color,
            "summary": app_name,
            "sections": [{"activityTitle": app_name, "activitySubtitle": content}],
        },
    )
    if response.status_code != 200:
        logger.error(f"Error sending message to teams: {response.content}")
