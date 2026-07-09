"""
Direct OpenRouter free model tester (no SDK dependency, pure httpx).
Tests which free models return valid structured JSON for agent tasks.
"""

import httpx
import json
import time

import os
API_KEY = os.environ.get("OPENROUTER_API_KEY", "")
BASE = "https://openrouter.ai/api/v1/chat/completions"
HEADERS = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json",
}

TASKS = [
    {
        "name": "lead_qualification",
        "system": "You are a B2B lead qualification AI. Return ONLY valid JSON. Keys: score (0-100), intent (purchase/partnership/demo/support), confidence (0-1), summary, recommended_action.",
        "user": "Name: John Doe, Company: Acme Corp, Role: CTO, Message: Need AI automation for sales pipeline, budget $50k.",
    },
    {
        "name": "intent_classification",
        "system": "You are an intent classifier. Return ONLY valid JSON. Keys: intent, confidence (0-1), urgency (low/medium/high/critical), sentiment (positive/neutral/negative).",
        "user": "Your API keeps returning 500 errors and we are losing customers! Fix it now.",
    },
    {
        "name": "document_summary",
        "system": "You are a document processor. Return ONLY valid JSON. Keys: summary, key_points (list), action_items (list), word_count.",
        "user": "Q3 results: 25% revenue growth. Customer acquisition cost dropped 15%. Need to hire 3 engineers. EU expansion by Q4.",
    },
    {
        "name": "meeting_summary",
        "system": "You are a meeting summarizer. Return ONLY valid JSON. Keys: summary, decisions (list), action_items (list of {owner, task}).",
        "user": "Sprint planning: Alice to draft API v2 spec. Bob to start migration. Launch target: November.",
    },
]

MODELS = [
    "google/gemma-2-27b-it",
    "meta-llama/llama-3.2-3b-instruct",
    "qwen/qwen-2.5-7b-instruct",
    "gryphe/mythomax-l2-13b",
]


def test_model(model: str) -> dict:
    print(f"\n{'='*60}")
    print(f"  Model: {model}")
    print(f"{'='*60}")

    results = []
    for task in TASKS:
        body = {
            "model": model,
            "messages": [
                {"role": "system", "content": task["system"]},
                {"role": "user", "content": task["user"]},
            ],
            "max_tokens": 500,
            "temperature": 0.1,
        }

        try:
            t0 = time.time()
            r = httpx.post(BASE, headers=HEADERS, json=body, timeout=30)
            duration = round(time.time() - t0, 2)

            if r.status_code != 200:
                err = r.json().get("error", {}).get("message", str(r.status_code))
                results.append({"task": task["name"], "success": False, "error": err, "duration": duration})
                print(f"  [FAIL] {task['name']:20s} HTTP {r.status_code}: {err[:60]}")
                continue

            content = r.json()["choices"][0]["message"]["content"]
            parsed = False
            try:
                json.loads(content)
                parsed = True
            except json.JSONDecodeError:
                pass

            results.append({
                "task": task["name"],
                "success": True,
                "parsed_json": parsed,
                "duration": duration,
                "content_preview": content[:100],
            })

            icon = "JSON" if parsed else "TEXT"
            print(f"  [{icon:4s}] {task['name']:20s} {duration:.1f}s  {content[:80].strip()}...")

        except Exception as e:
            results.append({"task": task["name"], "success": False, "error": str(e)[:80], "duration": 0})
            print(f"  [FAIL] {task['name']:20s} ERROR: {str(e)[:60]}")

    return {"model": model, "results": results}


def main():
    print("=" * 60)
    print("  OPENROUTER FREE MODEL TEST - AGENT TASKS")
    print("=" * 60)

    all_results = []
    for model in MODELS:
        all_results.append(test_model(model))

    print("\n\n" + "=" * 60)
    print("  SUMMARY")
    print("=" * 60)
    print(f"{'Model':<40} {'Tasks':<8} {'JSON':<8} {'Avg Time':<10}")
    print("-" * 60)

    best_model = None
    best_score = -1

    for r in all_results:
        total = len(r["results"])
        success = sum(1 for t in r["results"] if t["success"])
        json_ok = sum(1 for t in r["results"] if t.get("parsed_json"))
        avg_time = sum(t.get("duration", 0) for t in r["results"]) / max(total, 1)

        label = f"{r['model']}"
        print(f"{label:<40} {success}/{total:<5} {json_ok}/{total:<5} {avg_time:.1f}s")

        if json_ok > best_score:
            best_score = json_ok
            best_model = r["model"]

    if best_model:
        print(f"\n  BEST MODEL FOR AGENT TASKS: {best_model}")
        print(f"  JSON outputs: {best_score}/{len(TASKS)}")


if __name__ == "__main__":
    main()
