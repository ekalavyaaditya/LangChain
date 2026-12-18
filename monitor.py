"""LangChain Gemini generation with optional LangSmith tracing."""
import os
import base64
from langchain_google_genai import ChatGoogleGenerativeAI
from google import genai


def generate_story(prompt: str) -> dict:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("Set GEMINI_API_KEY in .env before generating a story.")

    if not (os.getenv("LANGSMITH_TRACING") or os.getenv("LANGCHAIN_TRACING_V2")):
        os.environ["LANGSMITH_TRACING"] = "true" if os.getenv("LANGCHAIN_API_KEY") else "false"
    os.environ.setdefault("LANGCHAIN_PROJECT", "TinyTales")

    model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    model_options = {"max_output_tokens": 900}
    if not model_name.lower().startswith("gemini-2.5"):
        model_options["temperature"] = 0.9
    model = ChatGoogleGenerativeAI(
        model=model_name,
        google_api_key=api_key,
        **model_options,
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


def generate_cover_image(story: str) -> str:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("Set GEMINI_API_KEY in .env before generating a cover.")
    client = genai.Client(api_key=api_key)
    try:
        response = client.models.generate_content(
            model=os.getenv("GEMINI_IMAGE_MODEL", "gemini-3.1-flash-image"),
            contents=(
                "Create a beautiful, original illustrated book-cover image inspired by this story. "
                "Portrait 3:4 composition, no words, no letters, no typography, polished storybook art.\n\n"
                f"{story[:5000]}"
            ),
            config={"response_modalities": ["TEXT", "IMAGE"], "image_config": {"aspect_ratio": "3:4"}},
        )
    except Exception as exc:
        raise RuntimeError(
            "Your story is ready, but its cover image couldn't be made right now. Please try again later."
        ) from exc
    for candidate in response.candidates or []:
        for part in candidate.content.parts if candidate.content else []:
            if part.inline_data:
                mime_type = part.inline_data.mime_type or "image/png"
                return f"data:{mime_type};base64,{base64.b64encode(part.inline_data.data).decode('ascii')}"
    raise RuntimeError("Gemini returned no cover image. Try generating it again.")
