"""
OpenRouter Free Model Tester
Tests which free models work with agents and structured outputs.

Run: python test_free_models.py
"""

import asyncio
import json
import sys
from services.openai_service import LLMClient


FREE_MODELS = [
    "google/gemma-2-9b-it:free",
    "google/gemma-2-27b-it:free",
    "microsoft/phi-3.5-mini-128k-instruct:free",
    "microsoft/Phi-3.5-mini-128k-instruct:free",
    "mistralai/mistral-7b-instruct:free",
    "mistralai/mistral-7b-instruct-v0.3:free",
    "meta-llama/llama-3.2-3b-instruct:free",
    "meta-llama/llama-3.1-8b-instruct:free",
    "qwen/qwen-2-7b-instruct:free",
    "qwen/qwen-2.5-7b-instruct:free",
    "gryphe/mythomax-l2-13b:free",
    "huggingfaceh4/zephyr-7b-beta:free",
]

TEST_PROMPTS = [
    {
        "name": "lead_qualification",
        "system": "You are a B2B lead qualification AI. Return JSON with: score (0-100), intent (purchase/partnership/demo/support/information), confidence (0-1), summary, recommended_action.",
        "user": "Qualify this lead:\nName: John Doe\nCompany: Acme Corp\nRole: CTO\nMessage: We need an AI automation solution for our sales pipeline. Budget is $50k.",
    },
    {
        "name": "intent_classification",
        "system": "You are an intent classification AI. Return JSON with: intent (purchase/partnership/demo/support/information/other), confidence (0-1), urgency (low/medium/high/critical), sentiment (positive/neutral/negative).",
        "user": "Classify: I'm having trouble with your API, it keeps returning 500 errors and we're losing customers!",
    },
    {
        "name": "document_summary",
        "system": "You are a document processing AI. Return JSON with: summary, key_points (list), action_items (list), word_count.",
        "user": "Summarize: Our Q3 results show 25% revenue growth. Customer acquisition cost dropped 15%. We need to hire 3 more engineers and expand to EU market by Q4.",
    },
    {
        "name": "meeting_summary",
        "system": "You are a meeting summarization AI. Return JSON with: summary, key_discussions (list), decisions (list), action_items (list of {owner, task}).",
        "user": "Meeting: Sprint Planning\nAttendees: Alice, Bob, Carol\nDiscussed: Q4 roadmap, API v2 timeline, hiring needs. Decision: Launch API v2 in Nov. Action: Alice to draft spec, Bob to start migration planning.",
    },
    {
        "name": "support_reply",
        "system": "You are a customer support AI. Draft a helpful, empathetic reply. Return JSON with: reply, tone, suggested_actions (list).",
        "user": "Customer: Your billing system charged me twice this month. I need a refund immediately.",
    },
]


async def test_model(client: LLMClient, model: str) -> dict:
    print(f"  Testing {model}...", end=" ", flush=True)

    tasks = []
    for tp in TEST_PROMPTS[:2]:
        tasks.append(
            client.chat_completion(
                system_prompt=tp["system"],
                user_prompt=tp["user"],
                model_override=model,
            )
        )

    results = []
    for i, task in enumerate(asyncio.as_completed(tasks)):
        try:
            r = await task
            parsed = False
            try:
                j = json.loads(r)
                parsed = True
            except json.JSONDecodeError:
                pass
            results.append({"prompt": TEST_PROMPTS[i]["name"], "success": True, "parsed_json": parsed, "length": len(r)})
        except Exception as e:
            results.append({"prompt": TEST_PROMPTS[i]["name"], "success": False, "error": str(e)[:100]})

    success_count = sum(1 for r in results if r["success"])
    json_count = sum(1 for r in results if r.get("parsed_json"))
    status = "OK" if success_count == len(results) else f"PARTIAL ({success_count}/{len(results)})"

    print(f"{status} | JSON: {json_count}/{len(results)}")
    return {
        "model": model,
        "status": status,
        "success_count": success_count,
        "total": len(results),
        "json_outputs": json_count,
        "details": results,
    }


async def main():
    print("=" * 70)
    print("OpenRouter Free Model Tester")
    print("Tests which free models work for agent tasks (structured JSON)")
    print("=" * 70)

    client = LLMClient()

    results = []
    for model in FREE_MODELS:
        result = await test_model(client, model)
        results.append(result)

    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"{'Model':<50} {'Status':<10} {'JSON':<8}")
    print("-" * 70)
    for r in results:
        print(f"{r['model']:<50} {r['status']:<10} {r['json_outputs']}/{r['total']:<4}")

    working = [r for r in results if r["success_count"] == r["total"]]
    print(f"\n✅ Fully working models: {len(working)}")
    for w in working:
        print(f"   - {w['model']}")

    print("\nRecommendation for .env:")
    if working:
        print(f'  OPENROUTER_MODEL={working[0]["model"]}')
        fallbacks = ",".join(w["model"] for w in working[1:4])
        print(f"  OPENROUTER_FALLBACK_MODELS={fallbacks}")


if __name__ == "__main__":
    asyncio.run(main())
