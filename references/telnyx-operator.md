# Telnyx operator reference

Confirm current endpoint names, limits, and permissions in [the Telnyx API reference](https://developers.telnyx.com/api-reference) or [the official OpenAPI source](https://github.com/team-telnyx/openapi). Use environment variables for identifiers and an authorized secret provider for the API key. Keep the public skill independent of any account, sender, phone number, customer record, or live assistant.

## Prepare and launch

| Check | Native evidence |
| --- | --- |
| Balance and outbound settings | `GET /v2/balance`, `GET /v2/outbound_voice_profiles` and the selected profile |
| Owned or externally verified caller ID | `GET /v2/phone_numbers` or `GET /v2/verified_numbers` |
| Effective assistant and app | `GET /v2/ai/assistants/{assistant_id}` and selected TeXML application |
| In-flight attempt | `GET /v2/connections/{app_id}/active_calls`, call events and recent conversations |
| Start one outbound AI call | `POST /v2/texml/ai_calls/{app_id}` |
| Confirm the result | `GET /v2/call_events`, `GET /v2/ai/conversations`, and `GET /v2/ai/conversations/{conversation_id}/messages` |

For assisted setup use a task-specific assistant. Configure its language, natural local voice, transcription language, and supported tools such as `skip_turn`, `send_dtmf`, and `hangup`. Read the updated assistant back. Use an owned-line test or TTS audition for unfamiliar voices. Test a greeting, digits, pronunciation, interruptions and silence. TeXML plus transcript supervision supports text direction. Human audio handoff or a listen-in bridge requires a separate supported SIP, Voice API or WebRTC design.

### Default natural voice & telephony profile (Spanish / general)

Unless the task or user specifies another voice, create or update outbound assistants with this verified natural-sounding baseline:

```json
{
  "voice_settings": {
    "voice": "Azure.es-ES-Marta:MAI-Voice-2-Flash",
    "voice_speed": 1.0,
    "background_audio": {
      "type": "predefined_media",
      "value": "office",
      "volume": 0.5
    },
    "similarity_boost": 0.5,
    "style": 0.0,
    "use_speaker_boost": true,
    "expressive_mode": false
  },
  "transcription": {
    "model": "soniox/stt-rt-v6",
    "fallback_models": [{"model": "deepgram/nova-3"}],
    "language": "auto",
    "settings": {
      "enable_endpoint_detection": true,
      "max_endpoint_delay_ms": 1100
    }
  },
  "telephony_settings": {
    "noise_suppression": "aicoustics",
    "greeting_delay_ms": 450,
    "user_idle_reply_secs": 10,
    "recording_settings": {
      "enabled": true,
      "channels": "dual",
      "format": "mp3",
      "stop_on_conversation_end": false
    }
  }
}
```

When an IVR asks for a time-sensitive numeric code or phone number and accepts keypad entry, inject a silent `send_dtmf` + `skip_turn` via `steer.py` as soon as the authorized code arrives rather than stalling with filler phrases (which can trigger IVR timeouts) or speaking digits aloud (which IVRs frequently misrecognize).

If a dial is blocked because the caller ID or destination is not permitted, inspect the existing verified routes first. Caller-ID enrollment and shared voice profile changes require separate authorization. After an authorized change, read back the exact number and verification status or country list. A verified caller ID does not imply it can receive SMS through the application.

After checking that no equivalent call is already open or recently launched, POST once. The sample omits personal dynamic variables. If verified facts are needed, transmit only approved fields in the documented `AIAssistantDynamicVariables` mapping.

```bash
: "${TELNYX_API_KEY:?}" "${TELNYX_TEXML_APP_ID:?}" "${TELNYX_ASSISTANT_ID:?}"
: "${TELNYX_FROM_NUMBER:?}" "${TELNYX_TO_NUMBER:?}" "${TELNYX_CALL_LIMIT_SECONDS:?}"
jq -n --arg from "$TELNYX_FROM_NUMBER" --arg to "$TELNYX_TO_NUMBER" \
  --arg assistant "$TELNYX_ASSISTANT_ID" --argjson limit "$TELNYX_CALL_LIMIT_SECONDS" \
  '{From:$from,To:$to,AIAssistantId:$assistant,Timeout:35,TimeLimit:$limit}' |
  curl -fsS --max-time 20 -H "Authorization: Bearer $TELNYX_API_KEY" \
    -H 'Content-Type: application/json' --data-binary @- \
    "https://api.telnyx.com/v2/texml/ai_calls/$TELNYX_TEXML_APP_ID"
```

A client timeout can occur after acceptance. Reconcile active calls, call events and conversations before any retry. Use a single controller per enquiry. TeXML response IDs and conversation IDs have different meanings. Read the actual call-control ID, call-session ID and leg ID from the exact active call record. Filter call events by verified leg and use the native conversation metadata to cross-check the session, source, destination and assistant. Page through the messages and sort by recorded time when a busy or long session grows past the first page.

## Steer the active call

Use [steer.py](../scripts/steer.py) after binding the conversation to the correct app, session and leg. The helper uses the native [Add Messages API](https://github.com/team-telnyx/knowledge-base/blob/main/wiki/dev-docs/ai-assistants--part-2.md) and checks that the session and leg are still active together before posting. The same command ID identifies the same one intervention when reconciling an uncertain response. Failed binding or ambiguous matches prevent injection. The controller reads the instruction on stdin so regular coaching is not exposed as a shell argument. Never use this example to persist or log a time-sensitive authentication value.

```bash
python3 scripts/steer.py --app "$TELNYX_TEXML_APP_ID" \
  --session "$TELNYX_CALL_SESSION_ID" --leg "$TELNYX_CALL_LEG_ID" \
  --command-id "$TELNYX_STEER_COMMAND_ID" --mode next <<'INSTRUCTION'
Wait quietly while the adviser checks. Ask whether the quoted monthly total includes all existing lines.
INSTRUCTION
```

Use `--mode now` only after a short requested response is ready and the recipient is waiting. A conversation may end between the active check and injection. Reconcile a provider rejection or timeout and inspect the next transcript turn before sending another intervention. Do not mix in low-level call-control actions on a TeXML-managed leg without documented compatibility.

## Multi-recipient outreach

Use the same call flow with an authorized, deduplicated lead list and one ledger covering target, number provenance, objective, time window, attempt history, status and next action. Use one active call by default. For larger approved campaigns, use Telnyx Missions or the existing equivalent ledger to track runs, stages and events. Missions track work while the call API places calls. Reconfirm current Mission create/run/step/event schemas from the API reference before use. Pause between targets if transcripts reveal a systematic error. Respect opt-outs, wrong numbers and approved callback windows. Track any SMS, email or voicemail as a distinct authorized action and read back actual delivery where possible.

## Proof layers

| Observation | Supported claim |
| --- | --- |
| Dial accepted or queued | Dispatch |
| Call answered | Connection, including possible IVR or machine |
| Recipient turns after transfer | Human conversation when the content supports it |
| Injection accepted | Context submission, with spoken effect still pending |
| Unambiguous recipient confirmation | Verbal terms |
| Native delivered document | Written proposal or the document's actual state |
| Provider receipt and readback | Exact confirmed account action |
