"""Import prompt/story rows from a CSV into a LangSmith dataset."""
import argparse
import csv
import os
from pathlib import Path

from dotenv import load_dotenv
from langsmith import Client

load_dotenv()



def import_csv_to_langsmith(csv_path, dataset_name, *, replace=False):
    if not os.getenv("LANGCHAIN_API_KEY"):
        raise RuntimeError("Set LANGCHAIN_API_KEY in .env before importing data.")
    examples = []
    with Path(csv_path).expanduser().open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames or not {"prompt", "story"}.issubset(reader.fieldnames):
            raise ValueError("CSV must include 'prompt' and 'story' columns.")
        for number, row in enumerate(reader, start=2):
            prompt, story = (row.get("prompt") or "").strip(), (row.get("story") or "").strip()
            if not prompt or not story:
                raise ValueError(f"CSV row {number} has an empty prompt or story.")
            examples.append({"inputs": {"prompt": prompt}, "outputs": {"story": story}})
    if not examples:
        raise ValueError("CSV contains no data rows.")

    client = Client()
    try:
        dataset = client.read_dataset(dataset_name=dataset_name)
    except Exception:
        dataset = None
    if dataset is not None and replace:
        client.delete_dataset(dataset_id=dataset.id)
        dataset = None
    if dataset is None:
        dataset = client.create_dataset(
            dataset_name=dataset_name,
            description="Story prompts and reference stories imported from CSV.",
        )
    client.create_examples(dataset_id=dataset.id, examples=examples)
    return dataset, len(examples)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_path", nargs="?", help="CSV path; prompted if omitted.")
    parser.add_argument("dataset_name", help="Name for the LangSmith dataset.")
    parser.add_argument("--replace", action="store_true", help="Delete and recreate the dataset first.")
    args = parser.parse_args()
    path = args.csv_path or input("Paste CSV path: ").strip().strip('"')
    if not path:
        parser.error("A CSV file path is required.")
    dataset, count = import_csv_to_langsmith(path, args.dataset_name, replace=args.replace)
    print(f"Imported {count} examples into dataset '{dataset.name}'.")


if __name__ == "__main__":
    main()
