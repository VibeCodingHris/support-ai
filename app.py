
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
def load_knowledge():
    knowledge_path = os.path.join(
        os.path.dirname(__file__),
        "knowledge.txt"
    )

    try:
        with open(knowledge_path, "r", encoding="utf-8") as file:
            return file.read()
    except FileNotFoundError:
        return "No knowledge base file was found."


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

