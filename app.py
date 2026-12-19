
import os
import threading

from flask import Flask
from slack_bolt import App as SlackApp
from slack_bolt.adapter.socket_mode import SocketModeHandler
from google import genai
from dotenv import load_dotenv

load_dotenv()

# Web application
app = Flask(__name__)

@app.route("/")
def health():
    return "Support AI is running!", 200


# Slack application
slack_app = SlackApp(token=os.environ["SLACK_BOT_TOKEN"])

# Gemini AI
gemini = genai.Client(
    api_key=os.environ["GOOGLE_API_KEY"]
)

MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")


@slack_app.event("app_mention")
def handle_mention(event, say):
    question = event.get("text", "")

    try:
        response = gemini.models.generate_content(
            model=MODEL,
            contents=f"""
You are Support AI, a helpful company knowledge assistant.
Answer clearly and professionally.
If you do not know the answer, say so.
Never invent company policies or procedures.

Employee question:
{question}
"""
        )

        answer = response.text or "I couldn't generate an answer. Please try again."

        say(text=answer, thread_ts=event.get("ts"))

       except Exception as e:
        import traceback
        traceback.print_exc()

        say(
            text="I'm having trouble answering right now. Please try again later.",
            thread_ts=event.get("ts")
        )


def start_slack():
    handler = SocketModeHandler(
        slack_app,
        os.environ["SLACK_APP_TOKEN"]
    )
    handler.start()


threading.Thread(target=start_slack, daemon=True).start()

