import json
import os
import re
import time

from datasets import load_dataset
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
import pandas as pd

load_dotenv()

DATASET_ID = (
    "haoxianc/"
    "hajraamir21_ai-flashcards-300k-qa-for-edtech-and-nlp"
)

MAX_ROWS = 2000

BATCH_SIZE = 5

CHECKPOINT_PATH = "data/translation_checkpoint.jsonl"

OUTPUT_PATH = "data/flashcards_bilingual.parquet"

llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite")

os.makedirs("data", exist_ok=True)

translated_data = {}

if os.path.exists(CHECKPOINT_PATH):
    print("Loading existing checkpoint...")

    with open(CHECKPOINT_PATH, "r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            line = line.strip()

            if not line:
                continue

            try:
                row = json.loads(line)

                required_fields = [
                    "id",
                    "source_text_id",
                    "summary_id",
                    "question_id",
                    "answer_id",
                ]

                if not all(field in row for field in required_fields):
                    print(f"Skipping incomplete record at line {line_number}")
                    continue

                if not all(
                    isinstance(row[field], str) for field in required_fields[1:]
                ):
                    print(
                        f"Skipping invalid translation at line {line_number}"
                    )
                    continue

                translated_data[str(row["id"])] = row

            except (json.JSONDecodeError, KeyError, TypeError) as e:
                print(
                    f"Skipping corrupted checkpoint line {line_number}: {e}"
                )

    print("Existing translations:", len(translated_data))

else:
    print("No existing checkpoint found.")


def load_english_data():
    print("\nConnecting to Hugging Face...")

    dataset = load_dataset(DATASET_ID, split="train", streaming=True)

    dataset = dataset.shuffle(seed=42, buffer_size=10000)

    selected_rows = []

    for row in dataset:
        if row["language"] != "en":
            continue

        selected_rows.append(row)

        if len(selected_rows) >= MAX_ROWS:
            break

    print("English records selected:", len(selected_rows))

    return selected_rows


def translate_batch(batch):
    prompt_data = []

    for row in batch:
        prompt_data.append({
            "id": row["id"],
            "source_text": row["source_text"],
            "summary": row["summary"],
            "question": row["question"],
            "answer": row["answer"],
        })

    prompt = f"""
You are a professional English to Indonesian
educational translator.

Translate the following educational records
into natural Indonesian.

Instructions:
1. Preserve the original meaning.
2. Use clear academic Indonesian.
3. Preserve technical terms when appropriate.
4. Do not remove important information.
5. Keep the original record ID unchanged.
6. Return valid JSON only.
7. Do not add explanations outside the JSON.
8. Do not use trailing commas.
9. Include all required fields for every record.
10. Return exactly {len(batch)} translated records.

Translate these fields:
- source_text -> source_text_id
- summary -> summary_id
- question -> question_id
- answer -> answer_id

Input records:

{json.dumps(prompt_data, ensure_ascii=False)}

Required output format:

[
  {{
    "id": 1,
    "source_text_id": "...",
    "summary_id": "...",
    "question_id": "...",
    "answer_id": "..."
  }}
]
"""

    for attempt in range(3):
        try:
            response = llm.invoke(prompt)

            result_text = response.content

            if isinstance(result_text, list):
                result_text = "".join(
                    str(item.get("text", ""))
                    if isinstance(item, dict)
                    else str(item)
                    for item in result_text
                )

            result_text = result_text.strip()

            result_text = re.sub(
                r"^```(?:json)?\s*|\s*```$", "", result_text, flags=re.IGNORECASE
            ).strip()

            start = result_text.find("[")

            end = result_text.rfind("]")

            if start == -1 or end == -1:
                raise ValueError("JSON array not found.")

            result_text = result_text[start : end + 1]

            cleaned_text = re.sub(r",\s*([}\]])", r"\1", result_text)

            translations = json.loads(cleaned_text)

            if not isinstance(translations, list):
                raise ValueError("Output must be a JSON list.")

            if len(translations) != len(batch):
                raise ValueError(
                    "Translation count does not match batch size."
                )

            expected_ids = {str(row["id"]) for row in batch}

            received_ids = [str(row["id"]) for row in translations]

            if len(received_ids) != len(set(received_ids)):
                raise ValueError("Duplicate IDs found in translation.")

            if set(expected_ids) != set(received_ids):
                raise ValueError("Translation IDs do not match.")

            required_fields = [
                "source_text_id",
                "summary_id",
                "question_id",
                "answer_id",
            ]

            for item in translations:
                if not isinstance(item, dict):
                    raise ValueError(
                        "Each translation must be a JSON object."
                    )

                for field in required_fields:
                    if field not in item or not isinstance(item[field], str):
                        raise ValueError(f"Missing or invalid field: {field}")

            return translations

        except Exception as e:
            print(f"Translation attempt {attempt + 1} failed: {e}")

            if attempt == 2:
                raise

            time.sleep(3)


def save_parquet(original_data):
    selected_ids = {str(row["id"]) for row in original_data}

    final_data = [
        translated_data[row_id]
        for row_id in selected_ids
        if row_id in translated_data
    ]

    df = pd.DataFrame(final_data)

    df.to_parquet(OUTPUT_PATH, index=False)

    print("\n=================================")
    print("BILINGUAL DATASET SAVED!")
    print("=================================")
    print("Total records:", len(df))
    print("Saved to:", OUTPUT_PATH)


def build_bilingual_dataset():
    original_data = load_english_data()

    remaining_data = [
        row for row in original_data if str(row["id"]) not in translated_data
    ]

    print("\nAlready translated:", len(translated_data))

    print("Records remaining:", len(remaining_data))

    save_parquet(original_data)

    if len(remaining_data) == 0:
        print("\nAll selected records have already been translated.")

    total_batches = (len(remaining_data) + BATCH_SIZE - 1) // BATCH_SIZE

    for i in range(0, len(remaining_data), BATCH_SIZE):
        batch = remaining_data[i : i + BATCH_SIZE]

        translations = translate_batch(batch)

        translation_map = {str(item["id"]): item for item in translations}

        with open(CHECKPOINT_PATH, "a", encoding="utf-8") as file:
            for original in batch:
                translated = translation_map[str(original["id"])]

                bilingual_row = {
                    **original,
                    "source_text_id": translated["source_text_id"],
                    "summary_id": translated["summary_id"],
                    "question_id": translated["question_id"],
                    "answer_id": translated["answer_id"],
                    "translation_language": "id",
                }

                translated_data[str(original["id"])] = bilingual_row

                file.write(
                    json.dumps(bilingual_row, ensure_ascii=False) + "\n"
                )

                file.flush()

        print(f"Completed batch {i // BATCH_SIZE + 1}/{total_batches}")

        time.sleep(1)

    save_parquet(original_data)


if __name__ == "__main__":
    build_bilingual_dataset()