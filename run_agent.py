import asyncio
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Set mock credentials if no project is configured to avoid crashes
if not os.environ.get("GOOGLE_CLOUD_PROJECT") and not os.environ.get("PROJECT_ID"):
    try:
        import google.auth
        google.auth.default()
    except Exception:
        os.environ["GOOGLE_CLOUD_PROJECT"] = "mock-project"

from app.agent import root_agent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

async def main():
    print("Initializing DevOps Sentry Agent...")
    session_service = InMemorySessionService()
    session = await session_service.create_session(user_id="operator", app_name="devops-sentry")
    runner = Runner(agent=root_agent, session_service=session_service, app_name="devops-sentry")
    
    # Example input prompt for the agent
    prompt = "Please analyze the server.log file for any errors."
    print(f"\nUser: {prompt}\n")
    print("Agent thinking and executing tools...")
    
    message = types.Content(
        role="user", parts=[types.Part.from_text(text=prompt)]
    )
    
    try:
        # Run the agent and stream the events (reasoning, tool calls, final output)
        async for event in runner.run_async(
            new_message=message,
            user_id="operator",
            session_id=session.id
        ):
            # Print agent reasoning and intermediate output
            if event.content and event.content.parts:
                for part in event.content.parts:
                    if part.text:
                        print(part.text, end="", flush=True)
        print("\n\nExecution complete.")
    except Exception as e:
        print(f"\n\nError during execution: {e}")
        if "429" in str(e) or "quota" in str(e).lower():
            print("\n💡 Tip: Your Gemini API key is currently rate-limited (daily quota of 20 requests exceeded). Please update the GOOGLE_API_KEY in your .env file with a key that has active billing/higher limits to run this agent.")

if __name__ == "__main__":
    asyncio.run(main())
