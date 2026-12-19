
import os
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler
from google import genai
from dotenv import load_dotenv

load_dotenv()

slack_app = App(token=os.environ["SLACK_BOT_TOKEN"])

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
If you do not know the answer, say so rather than inventing information.

Employee question:
{question}
"""
        )

        answer = response.text or "I couldn't generate an answer. Please try again."
        say(text=answer, thread_ts=event.get("ts"))

    except Exception:
        say(
            text="I'm having trouble answering right now. Please try again later.",
            thread_ts=event.get("ts")
        )


if __name__ == "__main__":
    SocketModeHandler(
        slack_app,
        os.environ["SLACK_APP_TOKEN"]
    ).start()
