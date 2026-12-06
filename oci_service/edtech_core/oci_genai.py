"""Unified AI Inference Adapter: Deterministic Engine + OCI Generative AI + OpenAI/Gemini Compatible HTTP."""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from typing import Any


def extract_json_object(raw_text: str) -> dict[str, Any]:
    """Extract a JSON object from an LLM response, stripping markdown code fences if present."""
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", cleaned, flags=re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1)
    else:
        first_brace = cleaned.find("{")
        last_brace = cleaned.rfind("}")
        if first_brace != -1 and last_brace != -1 and last_brace > first_brace:
            cleaned = cleaned[first_brace : last_brace + 1]
    return json.loads(cleaned)


def resolve_ai_mode(requested_mode: str | None, llm_config: dict[str, Any] | None = None) -> str:
    """Resolve effective AI mode: 'local', 'oci_genai', or 'llm' (OpenAI/Gemini compatible)."""
    mode = (requested_mode or os.getenv("DEFAULT_AI_MODE") or "local").strip().lower()
    cfg = llm_config or {}
    if mode in ("oci", "oci_genai", "genai"):
        return "oci_genai"
    if mode in ("llm", "openai", "openai_compatible", "gemini") or (cfg.get("endpoint") and cfg.get("model") and mode != "local"):
        return "llm"
    return "local"


def invoke_chat_completion(
    system_prompt: str,
    user_prompt: str,
    *,
    mode: str = "local",
    llm_config: dict[str, Any] | None = None,
    temperature: float = 0.2,
) -> str:
    """Invoke OCI Generative AI or OpenAI/Gemini compatible endpoint and return raw assistant text."""
    cfg = llm_config or {}
    effective = resolve_ai_mode(mode, cfg)

    if effective == "oci_genai":
        return _call_oci_genai(system_prompt, user_prompt, cfg, temperature=temperature)
    if effective == "llm":
        return _call_openai_compatible(system_prompt, user_prompt, cfg, temperature=temperature)
    raise ValueError("Deterministic 'local' mode does not invoke external LLM chat completions.")


def _call_openai_compatible(
    system_prompt: str,
    user_prompt: str,
    llm_config: dict[str, Any],
    *,
    temperature: float = 0.2,
) -> str:
    endpoint = str(llm_config.get("endpoint") or os.getenv("LLM_ENDPOINT") or "").strip()
    model = str(llm_config.get("model") or os.getenv("LLM_MODEL") or "").strip()
    api_key = str(llm_config.get("apiKey") or os.getenv("LLM_API_KEY") or "").strip()
    if not endpoint or not model:
        raise ValueError("OpenAI-compatible LLM mode requires 'endpoint' and 'model'.")

    body = json.dumps(
        {
            "model": model,
            "temperature": temperature,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
    ).encode("utf-8")

    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    req = urllib.request.Request(endpoint, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"LLM HTTP {exc.code}: {err_body[:300]}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"LLM connection failed: {exc.reason}") from exc

    return str(raw["choices"][0]["message"]["content"])


def _get_oci_signer_and_config() -> tuple[dict[str, Any], Any]:
    """Resolve OCI SDK config/signer via Instance Principal, Resource Principal, or ~/.oci/config."""
    import oci  # type: ignore

    auth_mode = os.getenv("OCI_AUTH_MODE", "auto").lower()
    if auth_mode == "instance_principal":
        signer = oci.auth.signers.InstancePrincipalsSecurityTokenSigner()
        return {"region": os.getenv("OCI_GENAI_REGION", "us-chicago-1")}, signer
    if auth_mode == "resource_principal":
        signer = oci.auth.signers.get_resource_principals_signer()
        return {"region": os.getenv("OCI_GENAI_REGION", "us-chicago-1")}, signer

    # Auto-detect: try local ~/.oci/config first, then instance principal
    try:
        cfg = oci.config.from_file()
        if os.getenv("OCI_GENAI_REGION"):
            cfg["region"] = os.getenv("OCI_GENAI_REGION")
        return cfg, None
    except Exception:
        signer = oci.auth.signers.InstancePrincipalsSecurityTokenSigner()
        return {"region": os.getenv("OCI_GENAI_REGION", "us-chicago-1")}, signer


def _call_oci_genai(
    system_prompt: str,
    user_prompt: str,
    llm_config: dict[str, Any],
    *,
    temperature: float = 0.2,
) -> str:
    """Invoke Oracle Cloud Infrastructure Generative AI Inference service."""
    try:
        import oci  # type: ignore
    except ImportError as exc:
        raise RuntimeError(
            "OCI SDK ('oci') is not installed. Install requirements.txt or use 'local' / 'llm' mode."
        ) from exc

    compartment_id = str(llm_config.get("compartmentId") or os.getenv("OCI_COMPARTMENT_OCID") or "").strip()
    model_id = str(
        llm_config.get("model")
        or llm_config.get("modelId")
        or os.getenv("OCI_GENAI_MODEL_ID")
        or "meta.llama-3.3-70b-instruct"
    ).strip()
    region = str(llm_config.get("region") or os.getenv("OCI_GENAI_REGION") or "us-chicago-1").strip()

    if not compartment_id:
        raise ValueError("OCI GenAI mode requires 'compartmentId' or OCI_COMPARTMENT_OCID.")

    cfg, signer = _get_oci_signer_and_config()
    endpoint = str(
        llm_config.get("endpoint")
        or os.getenv("OCI_GENAI_ENDPOINT")
        or f"https://inference.generativeai.{region}.oci.oraclecloud.com"
    )
    kwargs: dict[str, Any] = {"service_endpoint": endpoint}
    if signer is not None:
        kwargs["signer"] = signer
    client = oci.generative_ai_inference.GenerativeAiInferenceClient(cfg, **kwargs)

    prompt_text = f"SYSTEM:\n{system_prompt}\n\nUSER:\n{user_prompt}"
    chat_detail = oci.generative_ai_inference.models.ChatDetails(
        compartment_id=compartment_id,
        serving_mode=oci.generative_ai_inference.models.OnDemandServingMode(model_id=model_id),
        chat_request=oci.generative_ai_inference.models.GenericChatRequest(
            api_format=oci.generative_ai_inference.models.BaseChatRequest.API_FORMAT_GENERIC,
            messages=[
                oci.generative_ai_inference.models.UserMessage(
                    content=[oci.generative_ai_inference.models.TextContent(text=prompt_text)]
                )
            ],
            max_tokens=2000,
            temperature=temperature,
        ),
    )
    resp = client.chat(chat_detail)
    choices = resp.data.chat_response.choices
    return str(choices[0].message.content[0].text)
