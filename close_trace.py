"""Mark a pending LangSmith trace as errored and closed."""
import argparse
import os
from datetime import datetime, timezone

from dotenv import load_dotenv
from langsmith import Client

load_dotenv()


def close_trace(run_id):
    if not os.getenv("LANGCHAIN_API_KEY"):
        raise RuntimeError("Set LANGCHAIN_API_KEY in .env before updating a trace.")
    Client().update_run(
        run_id=run_id,
        end_time=datetime.now(timezone.utc),
        error="Manually closed stuck pending trace",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_id", help="LangSmith run ID to close.")
    run_id = parser.parse_args().run_id
    close_trace(run_id)
    print(f"Closed LangSmith trace {run_id} as errored.")


if __name__ == "__main__":
    main()
