# TinyTales

A small responsive Gemini story maker. Enter an idea, generate a short tale, and revisit it from the story shelf. Stories are saved in PostgreSQL.

## Run

1. Install Python 3.10 or newer.
2. Set GEMINI_API_KEY and DATABASE_URL in .env.
3. Install dependencies: pip install -r requirements.txt
4. Run: python app.py
5. Open http://localhost:8000.

The API key and database credentials stay on the server in the Git-ignored .env file.

Story generation uses LangChain's Google GenAI integration. To send traces to LangSmith,
add LANGSMITH_TRACING=true, your LANGCHAIN_API_KEY, and LANGCHAIN_PROJECT=TinyTales to .env.
Without a LangSmith key, the app still runs through LangChain and local story history continues to work.
