"""
Interactive chat session with Vortex DevOps Sentry Agent.
Run: .venv\Scripts\python.exe chat.py

Then type prompts like:
  - Analyze the logs/server.log file for errors
  - Check the gateway service logs at logs/gateway.log
  - Run a system diagnostics check
"""

import asyncio
import os
import sys

# Force UTF-8 output on Windows to avoid cp1252 UnicodeEncodeError
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from dotenv import load_dotenv

load_dotenv()

os.environ.setdefault("GOOGLE_GENAI_USE_VERTEXAI", "False")
if not os.environ.get("GOOGLE_CLOUD_PROJECT") and not os.environ.get("PROJECT_ID"):
    os.environ["GOOGLE_CLOUD_PROJECT"] = "mock-project"

from app.agent import root_agent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

BANNER = """
==========================================================
  VORTEX DEVOPS SENTRY  --  INTERACTIVE CHAT MODE
==========================================================
  Example prompts:
  - Analyze the logs/server.log file for errors
  - Check the gateway service logs at logs/gateway.log
  - Run a system diagnostics check

  Type 'exit' or 'quit' to stop
==========================================================
"""


async def chat():
    print(BANNER)

    session_service = InMemorySessionService()
    session = await session_service.create_session(
        user_id="operator", app_name="devops-sentry"
    )
    runner = Runner(
        agent=root_agent,
        session_service=session_service,
        app_name="devops-sentry"
    )

    while True:
        # Get user input
        try:
            user_input = input("\n[You]: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n\nGoodbye!")
            break

        if user_input.lower() in ("exit", "quit", "q"):
            print("Goodbye!")
            break

        if not user_input:
            continue

        print("\n[Agent]:\n" + "-" * 50)

        message = types.Content(
            role="user",
            parts=[types.Part.from_text(text=user_input)]
        )

        try:
            async for event in runner.run_async(
                new_message=message,
                user_id="operator",
                session_id=session.id,
            ):
                # Print any text content streamed from the agent
                if event.content and event.content.parts:
                    for part in event.content.parts:
                        if part.text and part.text.strip():
                            print(part.text, flush=True)

        except Exception as e:
            err = str(e)
            print(f"\n[ERROR]: {err}")
            if "429" in err or "quota" in err.lower():
                print("[TIP] API rate limit hit. Wait a moment and try again.")

        print("-" * 50)


if __name__ == "__main__":
    asyncio.run(chat())
