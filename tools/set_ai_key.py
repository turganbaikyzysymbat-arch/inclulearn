"""Write AI settings into .env (keeps every other line). Used by AI_Kilt_Kosu.command / set_ai_key.bat."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV = os.path.join(ROOT, ".env")
PROVIDERS = {"1": "gemini", "2": "openai", "3": "anthropic", "4": "deepseek", "5": "openrouter"}


def main():
    print("\n  IncluLearn AI — AI кілтін қосу / подключение ключа AI\n")
    print("  1) Google Gemini   2) OpenAI   3) Anthropic (Claude)   4) DeepSeek   5) OpenRouter")
    choice = input("  Провайдер нөмірі / номер провайдера [1]: ").strip() or "1"
    provider = PROVIDERS.get(choice, choice if choice in PROVIDERS.values() else "gemini")
    key = input("  API кілті / API-ключ: ").strip().strip('"').strip("'")
    if not key:
        print("  Кілт бос — ештеңе өзгерген жоқ. / Ключ пустой — ничего не изменено.")
        return 1
    lines = []
    if os.path.exists(ENV):
        lines = open(ENV, encoding="utf-8").read().splitlines()
    elif os.path.exists(os.path.join(ROOT, ".env.example")):
        lines = open(os.path.join(ROOT, ".env.example"), encoding="utf-8").read().splitlines()
    values = {"AI_MODE": "auto", "AI_PROVIDER": provider, "AI_API_KEY": key, "AI_MODEL": "", "AI_BASE_URL": ""}
    seen = set()
    out = []
    for line in lines:
        name = line.split("=", 1)[0].strip()
        if name in values and "=" in line and not line.lstrip().startswith("#"):
            out.append(f"{name}={values[name]}")
            seen.add(name)
        else:
            out.append(line)
    out += [f"{k}={v}" for k, v in values.items() if k not in seen]
    with open(ENV, "w", encoding="utf-8") as fh:
        fh.write("\n".join(out) + "\n")
    try:
        os.chmod(ENV, 0o600)
    except OSError:
        pass
    print(f"\n  ✓ Сақталды / Сохранено: AI_PROVIDER={provider}, AI_API_KEY=…{key[-4:]}")
    print("  Енді Start_IncluLearn файлын қайта іске қосыңыз. / Теперь перезапустите Start_IncluLearn.\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
