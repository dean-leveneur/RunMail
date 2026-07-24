import json
import requests
from utils import logger

def call_llm_api(system_prompt: str, user_content: str, model: str, api_url: str, api_key: str, stats: dict, **kwargs) -> str:
    """Appel à l'API LLM avec gestion des erreurs"""
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": model, 
        "messages": [
            {"role": "system", "content": system_prompt}, 
            {"role": "user", "content": user_content}
        ],
        "temperature": kwargs.get("temperature", 0.2), 
        "top_p": kwargs.get("top_p", 0.95),
        "max_output_tokens": kwargs.get("max_tokens", 2048), 
        "response_mime_type": kwargs.get("mime_type", "text/html")
    }
    try:
        response = requests.post(api_url, headers=headers, json=payload, timeout=90)
        response.raise_for_status()
        try:
            response_data = response.json()
        except json.JSONDecodeError as e:
            logger.error(f"Réponse LLM non-JSON: {response.text[:200]}")
            stats['last_error'] = "Réponse API LLM invalide (non-JSON)"
            return ""
        return response_data['choices'][0]['message']['content']
    except requests.RequestException as e:
        logger.error(f"Erreur de l'API LLM: {e}")
        stats['last_error'] = f"Erreur API LLM: {e}"
    except (KeyError, IndexError) as e:
        logger.error(f"Réponse inattendue de l'API LLM: {e}")
        stats['last_error'] = "Réponse API LLM invalide"
    return ""