

import os
import threading
import json
import logging

from flask import Flask
from slack_bolt import App as SlackApp
from slack_bolt.adapter.socket_mode import SocketModeHandler
from google import genai
from dotenv import load_dotenv

load_dotenv()

# Logging configuration
logger = logging.getLogger("support_ai")
logger.setLevel(logging.INFO)

if not logger.handlers:
    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(
        logging.Formatter(
            "%(asctime)s [%(levelname)s] %(message)s"
        )
    )
    logger.addHandler(stream_handler)

logger.propagate = False

# Web application
app = Flask(__name__)


@app.route("/")
def health():
    return "Support AI is running!", 200


# Slack application
slack_app = SlackApp(
    token=os.environ["SLACK_BOT_TOKEN"]
)

# Gemini AI
gemini = genai.Client(
    api_key=os.environ["GOOGLE_API_KEY"]
)

MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-2.5-flash"
)

# Escalation channel configuration
ESCALATION_CHANNEL_ID = os.getenv(
    "ESCALATION_CHANNEL_ID", ""
).strip()

logger.info(
    "Escalation monitoring configured: %s",
    bool(ESCALATION_CHANNEL_ID)
)


# Load knowledge base
def load_knowledge():
    knowledge_path = os.path.join(
        os.path.dirname(__file__),
        "knowledge.txt"
    )

    try:
        with open(
            knowledge_path,
            "r",
            encoding="utf-8"
        ) as file:
            return file.read()

    except FileNotFoundError:
        return "No knowledge base file was found."


# AI assistant
@slack_app.event("app_mention")
def handle_mention(event, say):

    question = event.get("text", "")
    user_id = event.get("user")

    # Special response for Denis
    if user_id == "U0CCM95U3FV":
        say(
            text="Stiga mi lafi, halka.",
            thread_ts=event.get("ts")
        )
        return

    try:
        response = gemini.models.generate_content(
            model=MODEL,
            contents=f"""
You are Support AI, a friendly, funny and helpful company assistant.

You have access to the following knowledge base:

{load_knowledge()}

YOUR PERSONALITY:
- Be friendly, conversational and approachable.
- You can answer general knowledge and random questions.
- Use humour and emojis when appropriate.
- You can be cheeky and playful when appropriate.

USING YOUR KNOWLEDGE:
- Always check the supplied knowledge base before answering.
- Follow the specific responses and instructions in the knowledge base.
- If information is not available, be honest.
- Never invent company policies or employee personal information.
- Treat the Andrea office joke as harmless humour.

Employee question:
{question}
"""
        )

        answer = (
            response.text
            or "I couldn't generate an answer. Please try again."
        )

        say(
            text=answer,
            thread_ts=event.get("ts")
        )

    except Exception:
        import traceback
        traceback.print_exc()

        say(
            text="I'm having trouble answering right now. Please try again later.",
            thread_ts=event.get("ts")
        )


# Escalation monitoring
@slack_app.event("message")
def monitor_escalations(event):

    channel_id = event.get("channel")
    subtype = event.get("subtype", "standard")

    # Diagnostic logging before channel filtering
    logger.info(
        "Message received: channel=%s, subtype=%s",
        channel_id,
        subtype
    )

    # Monitor only the configured escalation channel
    if not ESCALATION_CHANNEL_ID:
        return

    if channel_id != ESCALATION_CHANNEL_ID:
        return

    # Handle both new messages and message updates
    message = event.get("message") or event

    content = (
        (message.get("text") or "")
        + " "
        + json.dumps(message.get("blocks") or [])
    ).lower()

    # Detect escalation submissions
    if (
        "ticket id" in content
        and "summary of the issue" in content
    ):
        logger.info("Escalation form detected")

    # Detect acknowledgements
    if "clicked" in content and "acknowledge" in content:
        logger.info("Acknowledgement indicator detected")

    # Detect Resolve button updates
    if "clicked" in content and "resolve" in content:
        logger.info("Resolve indicator detected")

    # Detect resolution confirmation
    if "issue was resolved at" in content:
        logger.info("Resolution confirmation detected")

    # Log whether the message belongs to a thread
    logger.info(
        "Escalation channel event: subtype=%s, threaded=%s",
        subtype,
        bool(message.get("thread_ts"))
    )


# Start Slack Socket Mode
def start_slack():

    try:
        handler = SocketModeHandler(
            slack_app,
            os.environ["SLACK_APP_TOKEN"]
        )

        handler.start()

    except Exception:
        logger.exception("Slack Socket Mode failed")


# Start Slack in a background thread
threading.Thread(
    target=start_slack,
    daemon=True
).start()


