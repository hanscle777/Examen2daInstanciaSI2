# Integración de Proveedor de IA SubQ (OpenAI-compatible)

**Fecha:** 2026-12-21  
**Estado:** Implementado y validado en entorno local.

## 1. Solicitud y alcance
Incorporar soporte nativo para **SubQ AI** (`https://api.subq.ai/v1`) como proveedor seleccionable mediante `AI_PROVIDER=subq` en reemplazo de DeepSeek para pruebas locales (y futura activación por variables de entorno en producción), preservando 100 % de compatibilidad con `deepseek` y `gemini`.

## 2. Capas y archivos afectados
- `backend/app/config.py`: agrega variables de entorno `SUBQ_API_KEY`, `SUBQ_BASE_URL` (default `https://api.subq.ai/v1`), `SUBQ_MODEL` (default `subq-savant-latest`), `SUBQ_CHAT_MODEL`, `SUBQ_VISION_MODEL` y `SUBQ_REASONER_MODEL`. Ninguna clave se almacena en el repositorio.
- `backend/app/services/ai/providers.py`: añade `SubQProvider(DeepSeekProvider)` aprovechando el protocolo OpenAI Chat Completions (`/chat/completions`, `json_mode`, `tools/tool_calls` y visión) y enruta tanto `get_provider()` como `get_deepseek_provider()` hacia `SubQProvider` cuando `AI_PROVIDER=subq`.
- Aislamiento multi-tenant y permisos: sin cambios; los contextos autorizados, cupos de suscripción y auditoría siguen ejecutándose en los servicios antes de invocar al adaptador.

## 3. Validación realizada
- Verificación de catálogo en `GET https://api.subq.ai/v1/models` (`HTTP 200`): modelos disponibles `subq-savant-latest`, `subq-savant-1.4` (soporta `chat/completions` con `role: system`, `json_object` y `tools`).
- Ajuste de compatibilidad en `SubQProvider._normalize_payload()`: `subq-savant-latest` exige `temperature = 1`, por lo que se normaliza antes de enviar sin alterar el comportamiento de `DeepSeekProvider`.
- Pruebas en vivo ejecutadas en local con `AI_PROVIDER=subq` configurado exclusivamente en `backend/.env` (no versionado):
  - `SubQProvider().complete(...)` → **OK**.
  - `SubQProvider().chat_structured(...)` (JSON mode) → **OK** (`{'ok': True, 'proveedor': 'SubQ'}`).
  - `SubQProvider().chat_with_tools(...)` → **OK** (`finish_reason: stop`).
