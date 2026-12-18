"""Run a LangSmith evaluation against the stories_1_to_20 dataset.

Set LANGCHAIN_API_KEY in the project .env file before running this script.
"""
import os
import csv
from pathlib import Path

from dotenv import load_dotenv
from langsmith import Client, evaluate


load_dotenv()

DATASET_NAME = "stories_1_to_20"
CSV_PATH = Path(__file__).with_name("stories_1_to_20.csv")


def import_csv_to_langsmith(csv_path: Path | str = CSV_PATH, *, replace: bool = False):
    """Import prompt/story CSV rows as LangSmith examples.

    Each row becomes ``inputs={"prompt": ...}`` and
    ``outputs={"story": ...}``. Existing datasets are appended to by default;
    pass ``replace=True`` to delete and recreate the named dataset first.
    """
    if not os.getenv("LANGCHAIN_API_KEY"):
        raise RuntimeError("Set LANGCHAIN_API_KEY in .env before importing data.")

    source_path = Path(csv_path).expanduser()
    if not source_path.is_file():
        raise FileNotFoundError(f"CSV file not found: {source_path}")

    examples = []
    with source_path.open("r", encoding="utf-8-sig", newline="") as csv_file:
        reader = csv.DictReader(csv_file)
        if not reader.fieldnames or not {"prompt", "story"}.issubset(reader.fieldnames):
            raise ValueError("CSV must include 'prompt' and 'story' columns.")

        for row_number, row in enumerate(reader, start=2):
            prompt = (row.get("prompt") or "").strip()
            story = (row.get("story") or "").strip()
            if not prompt or not story:
                raise ValueError(f"CSV row {row_number} has an empty prompt or story.")
            examples.append({"inputs": {"prompt": prompt}, "outputs": {"story": story}})

    if not examples:
        raise ValueError("CSV contains no data rows.")

    client = Client()
    dataset = None
    try:
        dataset = client.read_dataset(dataset_name=DATASET_NAME)
    except Exception:
        pass

    if dataset is not None and replace:
        client.delete_dataset(dataset_id=dataset.id)
        dataset = None
    if dataset is None:
        dataset = client.create_dataset(
            dataset_name=DATASET_NAME,
            description="Story prompts and reference stories imported from CSV.",
        )

    client.create_examples(dataset_id=dataset.id, examples=examples)
    return dataset, len(examples)


def trace_csv_rows(csv_path: Path | str = CSV_PATH):
    """Send each existing prompt/story pair to LangSmith as a trace."""
    if not os.getenv("LANGCHAIN_API_KEY"):
        raise RuntimeError("Set LANGCHAIN_API_KEY in .env before creating traces.")

    source_path = Path(csv_path).expanduser()
    if not source_path.is_file():
        raise FileNotFoundError(f"CSV file not found: {source_path}")

    with source_path.open("r", encoding="utf-8-sig", newline="") as csv_file:
        reader = csv.DictReader(csv_file)
        if not reader.fieldnames or not {"prompt", "story"}.issubset(reader.fieldnames):
            raise ValueError("CSV must include 'prompt' and 'story' columns.")
        rows = [
            ((row.get("prompt") or "").strip(), (row.get("story") or "").strip())
            for row in reader
        ]

    rows = [(prompt, story) for prompt, story in rows if prompt and story]
    if not rows:
        raise ValueError("CSV contains no rows with both a prompt and story.")

    os.environ["LANGSMITH_TRACING"] = "true"
    os.environ.setdefault("LANGCHAIN_PROJECT", "TinyTales")
    from langsmith import traceable

    @traceable(name="CSV story example")
    def record_existing_story(prompt: str, story: str):
        return {"story": story}

    for index, (prompt, story) in enumerate(rows, start=1):
        record_existing_story(prompt, story)
        print(f"Created trace {index}/{len(rows)}")
    return len(rows)


def exact_match(outputs: dict, reference_outputs: dict) -> bool:
    """Return whether the prediction exactly matches the reference output."""
    return outputs == reference_outputs


def answer(inputs: dict) -> str:
    """Generate a story for the dataset's prompt input."""
    from monitor import generate_story

    return generate_story(inputs["prompt"])["story"]


def run_evaluation():
    if not os.getenv("LANGCHAIN_API_KEY"):
        raise RuntimeError("Set LANGCHAIN_API_KEY in .env before running evaluation.")

    client = Client()
    return evaluate(
        answer,
        data=DATASET_NAME,
        evaluators=[exact_match],
        experiment_prefix=f"{DATASET_NAME} experiment",
        client=client,
    )


def main():
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--import-csv",
        nargs="?",
        const="",
        metavar="PATH",
        help="Import a CSV into LangSmith; paste its path when prompted if omitted.",
    )
    parser.add_argument(
        "--trace-csv",
        nargs="?",
        const="",
        metavar="PATH",
        help="Trace existing prompt/story pairs from a CSV; prompts for path if omitted.",
    )
    parser.add_argument("--replace", action="store_true", help="Delete and recreate the dataset before importing.")
    args = parser.parse_args()

    if args.trace_csv is not None:
        csv_path = args.trace_csv.strip().strip('"') or input("Paste the CSV file path: ").strip().strip('"')
        count = trace_csv_rows(csv_path)
        print(f"Created {count} LangSmith traces in project '{os.getenv('LANGCHAIN_PROJECT', 'TinyTales')}'.")
    elif args.import_csv is not None:
        csv_path = args.import_csv.strip().strip('"') or input("Paste the CSV file path: ").strip().strip('"')
        dataset, count = import_csv_to_langsmith(csv_path, replace=args.replace)
        print(f"Imported {count} examples into dataset '{dataset.name}'.")
    else:
        run_evaluation()


if __name__ == "__main__":
    main()
