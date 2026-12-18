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

## Run a LangSmith evaluation

Set LANGCHAIN_API_KEY in .env, then run python evaluate_stories.py. The script evaluates the stories_1_to_20 dataset using the example target function in evaluate_stories.py.

To import stories_1_to_20.csv into LangSmith, run python evaluate_stories.py --import-csv. This maps each row's prompt and story fields to dataset inputs and reference outputs. Use --replace to recreate the dataset.

To send existing prompt/story pairs from a CSV to the LangSmith Tracing project, set LANGCHAIN_API_KEY in .env and run:

```powershell
python evaluate_stories.py --trace-csv "D:\LangChain\stories_1_to_20.csv"
```

This records the stories already in the CSV; it does not call Gemini or require GEMINI_API_KEY.
