# audit/ollama_client.py (the only file that talks to Ollama)
import json
import os
import ollama

MODELS = ["qwen3-vl:2b-instruct", "qwen3:4b-instruct"]    # read from settings.toml later
OPTIONS = {"temperature": 0, "seed": 7, "num_ctx": 4096, "num_predict": 400}


def client():
    return ollama.Client(host=os.environ.get("OLLAMA_ADDRESS", "http://127.0.0.1:11434"), timeout=300)


def ask(model: str, system: str, question: dict, schema: dict, image: str | None = None):
    """One question, one image at most. Returns None if there is no valid answer."""
    message = {"role": "user", "content": json.dumps(question, ensure_ascii=False)}
    if image:
        message["images"] = [image]
    for _ in range(2):                        # one more try, then "unclear"
        try:
            reply = client().chat(model=model, format=schema, options=OPTIONS, keep_alive="5m",
                                  messages=[{"role": "system", "content": system}, message])
            answer = json.loads(reply.message.content)
            if isinstance(answer, dict) and set(schema["required"]) <= set(answer):
                return answer
        except Exception as problem:
            print("Qwen gave no valid answer:", problem)
    return None


def unload() -> None:
    """Free the memory. Stopping our stage does not stop Ollama."""
    for model in MODELS:
        try:
            client().generate(model=model, prompt="", keep_alive=0)
        except Exception as problem:
            print("could not unload", model, problem)
