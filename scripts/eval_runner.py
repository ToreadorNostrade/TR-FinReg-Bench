#!/usr/bin/env python3
"""
TR-FinEcon-Bench otomatik değerlendirme (eval) çalıştırıcısı.
Harici paket gerektirmez (yalnızca Python standart kütüphanesi).

Desteklenen sağlayıcılar:
  - openai_compat : OpenAI, OpenRouter, Groq, Ollama (/v1/chat/completions)
  - gemini        : Google Gemini API (generateContent)

Kullanım örnekleri:
  # OpenRouter ile (Llama / Qwen / GPT-4o-mini vb.):
  OPENROUTER_API_KEY=... python3 scripts/eval_runner.py \
      --provider openai_compat \
      --base-url https://openrouter.ai/api/v1 \
      --api-key-env OPENROUTER_API_KEY \
      --model meta-llama/llama-3.1-8b-instruct

  # Yerel Ollama ile:
  python3 scripts/eval_runner.py \
      --provider openai_compat \
      --base-url http://localhost:11434/v1 \
      --model qwen2.5:7b

  # Google Gemini API ile:
  GEMINI_API_KEY=... python3 scripts/eval_runner.py \
      --provider gemini \
      --api-key-env GEMINI_API_KEY \
      --model gemini-2.5-flash-lite
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data" / "v0.1"
RESULTS_DIR = ROOT / "results"

SYSTEM_PROMPT = (
    "Sen finans, sermaye piyasaları mevzuatı, ekonometri ve yöneylem araştırması "
    "konularında uzman bir asistansın. Soruları doğrudan, net, sayısal adımlarını "
    "göstererek ve Türkçe yanıtla."
)


def load_questions(subset_filter: str | None = None, input_file: str | None = None) -> list[dict]:
    items: list[dict] = []
    if input_file:
        path = Path(input_file)
        with path.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    items.append(json.loads(line))
        return items
    for path in sorted(DATA_DIR.glob("*.jsonl")):
        if subset_filter and path.stem != subset_filter:
            continue
        with path.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    items.append(json.loads(line))
    return items


def call_openai_compat(base_url: str, api_key: str | None, model: str, question: str) -> str:
    url = base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": model,
        "temperature": 0.0,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": question},
        ],
    }
    headers = {"Content-Type": "application/json", "User-Agent": "curl/8.0"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=90) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"].strip()


def call_gemini(api_key: str, model: str, question: str) -> str:
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{model}:generateContent?key={api_key}"
    )
    payload = {
        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"role": "user", "parts": [{"text": question}]}],
        "generationConfig": {"temperature": 0.0},
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=90) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["candidates"][0]["content"]["parts"][0]["text"].strip()


def main() -> int:
    parser = argparse.ArgumentParser(description="TR-FinEcon-Bench eval çalıştırıcı")
    parser.add_argument("--provider", choices=["openai_compat", "gemini"], required=True)
    parser.add_argument("--model", required=True, help="Test edilecek model kimliği")
    parser.add_argument("--base-url", default="https://api.openai.com/v1")
    parser.add_argument("--api-key-env", default=None, help="API anahtarını tutan env değişken adı")
    parser.add_argument("--subset", default=None, help="Yalnızca tek alt küme çalıştırmak için")
    parser.add_argument("--input-file", default=None, help="Belirli bir JSONL dosyasını doğrudan çalıştırmak için")
    parser.add_argument("--sleep", type=float, default=0.5, help="İstekler arası bekleme (sn)")
    args = parser.parse_args()

    api_key = os.environ.get(args.api_key_env) if args.api_key_env else None
    if args.provider == "gemini" and not api_key:
        print("HATA: --provider gemini için geçerli bir --api-key-env gerekli.", file=sys.stderr)
        return 1

    questions = load_questions(args.subset, args.input_file)
    if not questions:
        print("HATA: Yüklenecek soru bulunamadı.", file=sys.stderr)
        return 1

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    safe_model = args.model.replace("/", "_").replace(":", "_")
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    out_path = RESULTS_DIR / f"run_{safe_model}_{ts}.jsonl"

    print(f"Başlatılıyor: model={args.model} ({len(questions)} soru) -> {out_path.name}")
    with out_path.open("w", encoding="utf-8") as out_fh:
        for idx, item in enumerate(questions, start=1):
            t0 = time.time()
            answer = ""
            error = None
            for attempt in range(4):
                try:
                    if args.provider == "gemini":
                        answer = call_gemini(api_key or "", args.model, item["question"])
                    else:
                        answer = call_openai_compat(args.base_url, api_key, args.model, item["question"])
                    error = None
                    break
                except urllib.error.HTTPError as exc:
                    if exc.code == 429 and attempt < 3:
                        wait_s = 15 * (attempt + 1)
                        print(f"    -> 429 rate limit, {wait_s}s bekleniyor...")
                        time.sleep(wait_s)
                        continue
                    error = str(exc)
                    break
                except (urllib.error.URLError, KeyError, TimeoutError) as exc:
                    error = str(exc)
                    break

            elapsed = round(time.time() - t0, 2)
            record = {
                "id": item["id"],
                "subset": item["subset"],
                "difficulty": item["difficulty"],
                "model": args.model,
                "latency_sec": elapsed,
                "model_answer": answer,
                "error": error,
                "reference_answer": item["reference_answer"],
                "common_trap": item["common_trap"],
                "rubric": item["rubric"],
            }
            out_fh.write(json.dumps(record, ensure_ascii=False) + "\n")
            out_fh.flush()
            status = "OK" if not error else f"HATA ({error[:60]})"
            print(f"[{idx:02d}/{len(questions):02d}] {item['id']} — {elapsed}s — {status}")
            if idx < len(questions) and args.sleep > 0:
                time.sleep(args.sleep)

    print(f"\nTamamlandı. Çıktı: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
