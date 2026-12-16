import json
import os
import sys

import pandas as pd
from dotenv import load_dotenv
from openai import OpenAI

from prompts import SYSTEM_PROMPT, TOOLS
from tools import (
    check_domain,
    check_duplicates,
    check_format,
    check_missing,
    check_range,
    check_type_consistency,
    get_column_stats,
    get_sample_rows,
)

load_dotenv()

client = OpenAI(
    api_key=os.getenv("LLM_API_KEY"),
    base_url=os.getenv("LLM_BASE_URL"),
)
MODEL = os.getenv("LLM_MODEL")

TOOL_MAP = {
    "get_column_stats": get_column_stats,
    "check_missing": check_missing,
    "check_duplicates": check_duplicates,
    "check_range": check_range,
    "check_format": check_format,
    "check_domain": check_domain,
    "check_type_consistency": check_type_consistency,
    "get_sample_rows": get_sample_rows,
}


def execute_tool(df, name, args):
    if name not in TOOL_MAP:
        return {"error": f"Неизвестный инструмент: {name}"}
    try:
        return TOOL_MAP[name](df, **args)
    except TypeError as e:
        return {"error": f"Неверные аргументы для {name}: {e}"}
    except Exception as e:
        return {"error": f"Ошибка выполнения {name}: {e}"}


def load_dataframe(path):
    df = pd.read_csv(path)
    # нормализуем имена колонок: убираем неразрывные пробелы
    df.columns = [str(c).replace("\xa0", " ").strip() for c in df.columns]
    return df


def run_agent(csv_path, max_steps=8, verbose=True):
    df = load_dataframe(csv_path)

    context = {
        "columns": list(df.columns),
        "dtypes": {c: str(df[c].dtype) for c in df.columns},
        "rows": len(df),
        "preview": df.head(5).to_dict(orient="records"),
    }

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (
                f"Файл: {csv_path}\n"
                f"Структура: {json.dumps(context, ensure_ascii=False, default=str)}"
            ),
        },
    ]

    for step in range(max_steps):
        if verbose:
            print(f"\n--- Шаг {step + 1} ---", file=sys.stderr)

        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
        )
        msg = response.choices[0].message
        messages.append(msg)

        if not msg.tool_calls:
            return msg.content

        for tc in msg.tool_calls:
            name = tc.function.name
            try:
                args = json.loads(tc.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {}
            if verbose:
                print(f"  -> {name}({args})", file=sys.stderr)
            result = execute_tool(df, name, args)
            if verbose:
                preview_result = json.dumps(result, ensure_ascii=False, default=str)
                print(f"     <- {preview_result[:200]}", file=sys.stderr)
            messages.append({
                "role": "tool",
                "tool_call_id": tc.id,
                "content": json.dumps(result, ensure_ascii=False, default=str),
            })

    return "Достигнут лимит шагов. Отчёт не сформирован."


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "data/my_file.csv"
    report = run_agent(path)
    print("\n" + "=" * 60)
    print(report)