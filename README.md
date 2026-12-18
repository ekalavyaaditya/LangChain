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

## LangSmith data tools

To import a CSV into a LangSmith dataset, run `python import_stories.py "D:\LangChain\stories_1_to_20.csv"`. Each row's prompt and story become dataset input and reference output. Use `--replace` to recreate the dataset. If the path is omitted, the script prompts for it.

To send existing prompt/story pairs from a CSV to the LangSmith Tracing project, set LANGCHAIN_API_KEY in .env and run:

```powershell
python trace_stories.py "D:\LangChain\stories_1_to_20.csv"
```

This records the stories already in the CSV; it does not call Gemini or require GEMINI_API_KEY.

To close the stuck LangSmith trace `01a28a23-e35c-72f4-a3de-91c790e6dfe4` as errored, run:

```powershell
python close_trace.py
```

You can pass a different run ID with `python close_trace.py RUN_ID`.
