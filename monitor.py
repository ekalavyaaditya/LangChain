"""LangChain Gemini generation with optional LangSmith tracing."""
import os
from langchain_google_genai import ChatGoogleGenerativeAI


def generate_story(prompt: str) -> dict:
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise RuntimeError("Set GEMINI_API_KEY in .env before generating a story.")

    if not (os.getenv("LANGSMITH_TRACING") or os.getenv("LANGCHAIN_TRACING_V2")):
        os.environ["LANGSMITH_TRACING"] = "true" if os.getenv("LANGCHAIN_API_KEY") else "false"
    os.environ.setdefault("LANGCHAIN_PROJECT", "TinyTales")

    model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    model = ChatGoogleGenerativeAI(
        model=model_name,
        google_api_key=api_key,
        temperature=0.9,
        max_output_tokens=900,
    )
    message = model.invoke(
        "Write a vivid, imaginative short story based on this idea. "
        "Aim for around 400 words, add a fitting title, and use clear paragraphs.\n\n"
        f"Story idea: {prompt}",
        config={"run_name": "TinyTales story generation"},
    )
    content = message.content
    if isinstance(content, list):
        story = "\n".join(
            part.get("text", "") for part in content if isinstance(part, dict)
        ).strip()
    else:
        story = str(content).strip()
    if not story:
        raise RuntimeError("Gemini returned no story. Try a different idea.")

    usage = message.usage_metadata or {}
    provider = message.response_metadata or {}
    token_details = usage.get("output_token_details", {})
    input_details = usage.get("input_token_details", {})
    details = {"usage": usage, "provider_response": provider, "message_id": message.id}
    return {
        "story": story,
        "usage_metadata": {
            "promptTokenCount": usage.get("input_tokens"),
            "candidatesTokenCount": usage.get("output_tokens"),
            "totalTokenCount": usage.get("total_tokens"),
            "thoughtsTokenCount": token_details.get("reasoning"),
            "cachedContentTokenCount": input_details.get("cache_read"),
        },
        "model_version": provider.get("model_name", model_name),
        "response_id": message.id,
        "finish_reason": provider.get("finish_reason"),
        "llm_metadata": details,
    }
