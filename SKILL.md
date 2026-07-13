---
name: telnyx-agentic
description: Use when the user asks an agent to make, debug, or automate Telnyx outbound AI voice calls, single-call or campaign-scale, with verified caller IDs, natural-voice auditioning, AI assistants, Missions tracking, DTMF/IVR navigation, transcript polling, retries, and proof logs. Best for agentic calling, 10-100 lead outreach campaigns, voicemail attempts, call-control recovery, and turning one-off Telnyx snippets into reliable operations.
---

# Telnyx Agentic

Use this skill for Telnyx-powered outbound voice work where the agent must actually place calls, navigate phone menus, run multi-lead campaigns, recover from Telnyx/API errors, poll transcripts, and prove what happened.

## Core Rules

- Do not place an outbound call, send SMS, submit a form, or contact a third party unless the current user explicitly asked to send, fire, call, or otherwise execute that outbound action.
- Never write API keys, tokens, cookies, SIP passwords, or full secrets into repos, skill files, logs, screenshots, or final responses.
- Use `TELNYX_API_KEY` from the user's existing global environment first. If absent, check common local env loaders such as `~/.env` without printing secret values.
- If a call can spend money, verify account balance and outbound destination restrictions before retrying.
- Treat Telnyx conversation transcripts, call states, recordings, and saved JSON logs as proof. Do not claim a call reached a person, left voicemail, or completed from the initial queued response alone.
- Prefer small direct shell/Python/curl commands for one-off operations. Create repo-local reusable wrappers only when the user wants repeatable agentic calling.
- For 2+ leads, use campaign discipline: a lead list, a call plan, per-lead status, retry windows, transcript proof, and a final outcome table. For 10+ leads, use Telnyx Missions or an equivalent state ledger.
- Create or update only campaign-specific assistants. Do not mutate unrelated shared assistants, production routing, TeXML apps, SIP connections, or phone-number assignments unless the user explicitly asked for that infrastructure change.

## Choose The Right Telnyx Tool

Do not blindly use every Telnyx feature. Use the smallest set that fits the job.

| Need | Use |
| --- | --- |
| One-off AI phone call | AI Assistant + TeXML AI call + conversations/call state |
| 10-100 lead outbound campaign | Missions + campaign-specific AI Assistant + TeXML AI calls + events + conversations |
| IVR or phone menu | `send_dtmf`, `skip_turn`, transcript polling, call state |
| Human-in-the-loop live audio | SIP/WebRTC or a Telnyx voice bridge; normal TeXML AI calls are autonomous, not live agent audio |
| Offline audio analysis | STT/recording tools when recordings are available |
| Scripted voice assets | TTS only when you need pre-generated audio or testing |
| Product/company knowledge inside calls | Assistant instructions first; RAG/embeddings only when there is a real document corpus |
| SMS follow-up | Messaging only after explicit user permission to send SMS |
| Network/tunnel exposure | Network tooling only for webhook servers or SIP/WebRTC bridges |

Missions are for tracking and orchestration; they do not replace call execution. A campaign still needs assistants, calls, transcript polling, and proof.

## Campaign Mode: 20 Business Collaboration Calls

If the user says something like "call these 20 businesses and propose collaboration", do not run twenty isolated calls from memory. Build a campaign run.

Minimum campaign ledger:

```json
{
  "campaign_name": "business-collaboration-outreach",
  "objective": "Propose collaboration and identify interested decision makers",
  "from_number": "+15551234567",
  "assistant_id": "assistant_x",
  "leads": [
    {
      "lead_id": "lead_001",
      "business_name": "Example Co",
      "phone": "+15557654321",
      "contact_name": "",
      "status": "pending",
      "attempts": [],
      "outcome": "",
      "next_step": ""
    }
  ]
}
```

Required lead fields:

- `business_name`
- `phone` in E.164 format
- `campaign_angle` or short reason for collaboration
- optional `contact_name`, `website`, `locale`, `notes`, and `do_not_call`

Execution rules:

- Deduplicate phone numbers before calling.
- Skip leads missing a valid E.164 number.
- Call in small batches; default concurrency is 1 unless the user explicitly wants parallel calling and the Telnyx account/channel limits support it.
- Use retry policy: one initial call, one later retry for no-answer/busy/temporary IVR failure, no retry after explicit refusal or do-not-call.
- Save every attempt: queued response, conversation id, call state, transcript, outcome classification, and next step.
- Classify outcomes as `interested`, `callback_requested`, `send_info`, `not_interested`, `wrong_number`, `voicemail_left`, `no_answer`, `automated_attendant`, `sms_link_promised`, `ivr_dead_end`, `failed`, or `needs_human_review`.
- Adjust the assistant only at campaign boundaries or after clear evidence from transcripts. Do not rewrite instructions after every single call unless a repeated failure pattern appears.
- If the assistant makes a systematic mistake, pause further calls, patch the assistant prompt, record the change, and resume.

For a 20-business campaign, the agent should create or reuse:

- one campaign-specific assistant
- one Mission or equivalent run ledger
- one plan step for setup
- one plan step for calling
- one plan step for follow-up/outcome review
- one event per call attempt
- one final summary table

## Missions Mode

Use Missions for multi-call campaigns, long-running work, or any job where recovery/audit matters.

Useful Mission API surface from Telnyx:

- create/list/update/delete missions
- list runs for a mission
- add steps to a run plan
- log events for a mission run
- get step details
- link/list/unlink Telnyx agents for missions or runs when using Telnyx-managed agents

Inline examples:

```bash
# Create a mission
curl -sS -X POST "https://api.telnyx.com/v2/ai/missions" \
  -H "Authorization: Bearer $TELNYX_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"name":"business-collaboration-outreach"}'

# List missions
curl -sS "https://api.telnyx.com/v2/ai/missions" \
  -H "Authorization: Bearer $TELNYX_API_KEY"

# Add steps to a run plan once mission_id/run_id are known
curl -sS -X POST "https://api.telnyx.com/v2/ai/missions/$MISSION_ID/runs/$RUN_ID/plan/steps" \
  -H "Authorization: Bearer $TELNYX_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"steps":[{"step_id":"setup","description":"Prepare assistant and lead list","sequence":1},{"step_id":"calls","description":"Call leads and collect outcomes","sequence":2},{"step_id":"review","description":"Summarize outcomes and follow-ups","sequence":3}]}'

# Log a call event
curl -sS -X POST "https://api.telnyx.com/v2/ai/missions/$MISSION_ID/runs/$RUN_ID/events" \
  -H "Authorization: Bearer $TELNYX_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"type":"status_change","summary":"Called lead_001; voicemail left; follow up by email","metadata":{"lead_id":"lead_001","outcome":"voicemail_left"}}'
```

Telnyx SDK/docs sometimes expose similar mission-agent linking endpoints with slightly different path names. Prefer the currently working API response over memory. If an endpoint returns 404/422, inspect the installed Telnyx SDK docs or official docs and retry the current path; do not invent success.

## Fast Setup Checks

Run these before calling:

```bash
test -n "$TELNYX_API_KEY" && echo TELNYX_API_KEY_PRESENT
curl -sS https://api.telnyx.com/v2/balance \
  -H "Authorization: Bearer $TELNYX_API_KEY"
curl -sS https://api.telnyx.com/v2/phone_numbers \
  -H "Authorization: Bearer $TELNYX_API_KEY"
curl -sS https://api.telnyx.com/v2/outbound_voice_profiles \
  -H "Authorization: Bearer $TELNYX_API_KEY"
curl -sS https://api.telnyx.com/v2/ai/assistants?limit=20 \
  -H "Authorization: Bearer $TELNYX_API_KEY"
curl -sS https://api.telnyx.com/v2/texml_applications \
  -H "Authorization: Bearer $TELNYX_API_KEY"
```

Report only resource ids, phone numbers already relevant to the task, status, destination whitelist, and whether required values exist. Do not echo secrets.

## Outbound Destination Whitelist

If Telnyx returns `D13` or says the dialed country is not whitelisted, inspect and patch the outbound voice profile:

```bash
PROFILE_ID="<outbound_voice_profile_id>"
curl -sS "https://api.telnyx.com/v2/outbound_voice_profiles/$PROFILE_ID" \
  -H "Authorization: Bearer $TELNYX_API_KEY"

curl -sS -X PATCH "https://api.telnyx.com/v2/outbound_voice_profiles/$PROFILE_ID" \
  -H "Authorization: Bearer $TELNYX_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"whitelisted_destinations":["US","CA","ES","<DESTINATION_COUNTRY_CODE>"]}'
```

Preserve existing countries and add only the required destination. Re-read the profile after patching.

## Verified External Caller IDs

When the user wants a mobile, landline, or other number not purchased in the Telnyx account to appear as `From`, verify ownership before using it. Never assume that possession, prior use, or a phone number mentioned in account data makes it an authorized caller ID.

1. List `GET /v2/verified_numbers` and look for an exact E.164 match.
2. If absent and the user asked to add it, request verification with `POST /v2/verified_numbers` using `sms` or `call`.
3. Preserve the confirmation-code safety gate. Ask the user for the exact received code; never guess, pad, or bypass it.
4. Submit the code to `POST /v2/verified_numbers/{phone_number}/actions/verify`.
5. Re-list verified numbers and require a non-empty exact match with `verified_at` before placing a call that displays the number.

```bash
CALLER_ID="+15551234567"

curl -sS "https://api.telnyx.com/v2/verified_numbers" \
  -H "Authorization: Bearer $TELNYX_API_KEY"

curl -sS -X POST "https://api.telnyx.com/v2/verified_numbers" \
  -H "Authorization: Bearer $TELNYX_API_KEY" \
  -H "Content-Type: application/json" \
  -d "{\"phone_number\":\"$CALLER_ID\",\"verification_method\":\"sms\"}"

VERIFICATION_CODE="<exact_code_from_user>"
ENCODED_CALLER_ID="%2B15551234567"
curl -sS -X POST \
  "https://api.telnyx.com/v2/verified_numbers/$ENCODED_CALLER_ID/actions/verify" \
  -H "Authorization: Bearer $TELNYX_API_KEY" \
  -H "Content-Type: application/json" \
  -d "{\"verification_code\":\"$VERIFICATION_CODE\"}"
```

The assistant does not own the outbound caller ID. Supply the verified number in the TeXML call's `From` field for each call and confirm `metadata.from` in the resulting conversation.

A verified external caller ID is not necessarily a Telnyx SMS-capable number and verification does not attach a messaging profile. If the destination promises to send an SMS to the caller ID, treat that as `sms_link_promised` until delivery is confirmed on the actual handset or messaging layer.

## Natural Voice Selection And Audition Gate

Do not launch a serious call or campaign with an opaque voice id copied from another assistant, language, or prior run. Voice-model tier alone is not a quality guarantee: the selected speaker's locale, accent, and intended use matter more than a generic `Ultra`, `HD`, or `natural` label.

Before the first external call, or whenever the user says the voice sounds robotic, synthetic, foreign, or unlike the intended caller:

1. Fetch the current live voice catalog and inspect the exact selected voice record.
2. Verify its `language`, locale/accent, gender if requested, description, provider, and use case. For a Spanish call in Spain, prefer exact `es-ES`/Castilian voices described for conversation, interaction, customer service, or everyday speech. Avoid broadcast, narrator, announcer, audiobook, and character voices unless that is the requested style.
3. Generate the same representative 10-20 second script with 3-5 matching candidates. Include difficult names, numbers, products, and the required recording disclosure.
4. Evaluate both the source audio and an 8 kHz mono phone-emulated copy. A clean studio preview does not prove the PSTN call will sound natural.
5. Check intelligibility, pronunciation, pace, pauses, and turn openings. Let the user choose when naturalness is subjective; otherwise use the candidate with the strongest locale/use-case match and document the basis.
6. Save the chosen voice id plus its observed catalog metadata and audition filenames in the campaign ledger. Change voice only at a campaign boundary unless an observed failure requires pausing immediately.

Fetch and resolve the live catalog shape:

```bash
curl -sS "https://api.telnyx.com/v2/text-to-speech/voices" \
  -H "Authorization: Bearer $TELNYX_API_KEY" > voices.json

VOICE_ID="<candidate_voice_id>"
jq --arg id "$VOICE_ID" '.voices[] | select(.id == $id)' voices.json
```

Generate a real audition with the currently observed REST path:

```bash
VOICE_ID="<candidate_voice_id>"
SAMPLE_TEXT="Hola, buenas. Esta llamada se está grabando. Llamaba para hacer una consulta breve."

jq -n --arg voice "$VOICE_ID" --arg text "$SAMPLE_TEXT" \
  '{voice:$voice,text:$text,response_format:"mp3"}' |
curl -sS --fail-with-body \
  -X POST "https://api.telnyx.com/v2/text-to-speech/speech" \
  -H "Authorization: Bearer $TELNYX_API_KEY" \
  -H "Content-Type: application/json" \
  --data-binary @- \
  -o audition.mp3

ffmpeg -hide_banner -loglevel error -y -i audition.mp3 \
  -ar 8000 -ac 1 -b:a 32k audition-phone-8khz.mp3
```

Read the response body and `Content-Type`; a `.mp3` filename containing a JSON 404/422 error is not an audition. Telnyx endpoint and schema documentation can drift, so if this path fails, inspect the current official API reference and the live error before trying a different path.

`language_boost` can improve recognition or pronunciation where supported; it does not convert a voice trained/labeled for another language into a native voice. Never use it as a substitute for selecting the correct locale.

Natural delivery also depends on the assistant prompt:

- Keep the legally or operationally required disclosure exact, but allow natural variation in the rest of the greeting.
- Prefer one conversational sentence at a time over a long verbatim monologue.
- Avoid repeated self-introductions, overly formal wording, and stacked questions.
- Start near the provider default speed. Make small changes only after listening through the phone-emulated path; extreme speed/style settings usually make synthesis less natural.
- Treat `expressive_mode`, style, similarity, and speaker-boost fields as provider- and voice-specific. Use only fields present in the currently observed assistant/voice schema.

## Assistant Pattern

For a serious call or campaign, create or update a task-specific AI assistant rather than reusing an unrelated sales/support assistant.

The assistant instructions should include:

- who the agent is calling on behalf of
- the exact goal and success criteria
- the facts the agent may say
- what to ask if a human answers
- what voicemail to leave
- when to hang up
- DTMF rules for known menu choices
- rules to wait silently through long announcements
- rules not to repeat rejected digits
- outcome classification rules
- what data to collect before the call ends
- what must be escalated to the user

Include `send_dtmf`, `hangup`, and if available `skip_turn` tools. `skip_turn` is important for IVR systems with long announcements because premature DTMF often causes invalid-entry loops.

For business collaboration campaigns, the assistant prompt should include:

- the offer in one sentence
- the target audience
- acceptable outcomes, such as interest, callback, request for info, refusal, wrong number
- the user's contact details or follow-up method, if the user supplied them
- a short voicemail version
- a rule to stop politely after refusal
- a rule not to overpromise pricing, partnership terms, legal terms, or availability unless provided

Safe adjustment loop:

1. Start with one test call or a small batch of 2-3 leads.
2. Read transcripts and classify errors.
3. Adjust only the assistant instructions that caused the observed error.
4. Continue with the next batch.
5. Keep a changelog of prompt adjustments in the campaign ledger or Mission events.

## Place An AI Call

Use the TeXML AI call endpoint when a TeXML application is connected to the sending number:

```bash
TEXML_APP_ID="<texml_app_id>"
ASSISTANT_ID="<assistant_id>"
FROM="+15551234567"
TO="+15557654321"

curl -sS -X POST "https://api.telnyx.com/v2/texml/ai_calls/$TEXML_APP_ID" \
  -H "Authorization: Bearer $TELNYX_API_KEY" \
  -H "Content-Type: application/json" \
  -d "{\"From\":\"$FROM\",\"To\":\"$TO\",\"AIAssistantId\":\"$ASSISTANT_ID\"}"
```

The returned `queued` status only proves Telnyx accepted the outbound attempt. It is not proof of contact.

For campaigns, wrap each call with:

1. pre-call event: lead id, target number, assistant id, attempt number
2. TeXML AI call request
3. conversation polling
4. call state fetch
5. outcome classification
6. mission/local ledger update

## Poll Proof

After the call starts, poll conversations and match the call by `metadata.to`, `metadata.from`, `metadata.assistant_id`, and `metadata.call_control_id`.

```bash
curl -sS "https://api.telnyx.com/v2/ai/conversations?limit=20" \
  -H "Authorization: Bearer $TELNYX_API_KEY"

CONVERSATION_ID="<conversation_id>"
curl -sS "https://api.telnyx.com/v2/ai/conversations/$CONVERSATION_ID/messages?limit=100" \
  -H "Authorization: Bearer $TELNYX_API_KEY"

CALL_CONTROL_ID="<call_control_id>"
curl -sS "https://api.telnyx.com/v2/calls/$CALL_CONTROL_ID" \
  -H "Authorization: Bearer $TELNYX_API_KEY"
```

Save a local proof log when the workflow matters:

```bash
mkdir -p call_logs
curl -sS "https://api.telnyx.com/v2/ai/conversations/$CONVERSATION_ID/messages?limit=100" \
  -H "Authorization: Bearer $TELNYX_API_KEY" \
  > "call_logs/telnyx-conversation-$CONVERSATION_ID.json"
```

Summarize the exact transcript evidence:

- menu prompt heard
- DTMF digit or tool call sent
- whether a human answered
- whether voicemail was offered
- whether a voicemail was actually recorded
- call duration and `is_alive`
- conversation id and saved log path
- campaign lead id and attempt number when applicable
- outcome label and next action

Do not infer human contact from `role: user`, a greeting, a recording disclosure, or a natural-sounding voice. Telnyx uses `user` for all remote audio, including prerecorded IVR and conversational routing bots. Classify `reached human` only when the transcript shows human-specific interaction such as a personal introduction, adaptive answers beyond a menu taxonomy, account-specific action, or an explicit live-agent handoff. Otherwise use `automated_attendant` or `ivr_dead_end`.

A remote statement such as "we will send an SMS" proves only a promise. It does not prove delivery, link validity, case creation, or human escalation. Verify the SMS on the actual receiving layer and keep `sms_link_promised` separate from a completed next step.

## Outcome Table

For campaigns, final output should include a compact table:

| Lead | Phone | Attempts | Outcome | Evidence | Next step |
| --- | --- | ---: | --- | --- | --- |
| Example Co | +15557654321 | 1 | interested | conversation id + quoted line | send info |

Also include counts:

- total leads
- called
- reached human
- voicemail left
- interested/callback/send-info
- not interested
- failed/no answer/IVR dead end
- needs human review

## IVR Menu Lessons

Use these hard-won rules when navigating phone menus:

- Language menus can be handled immediately when explicit, for example `for English press 2`.
- After language selection, wait through long organization announcements before pressing more digits.
- Do not infer an option from a partial transcript fragment. Wait until the menu says the option and digit.
- If the menu says `preliminary advice press 1` and `applications for registration press 2`, choose the branch that matches the user's actual goal.
- If an option returns `input incorrect`, do not repeat it unless the transcript clearly changed.
- If an operator is unavailable, look for explicit voicemail wording and the digit for voicemail.
- Do not treat a directory lookup as success. If it asks for last-name letters and no contact name is known, exit or hang up rather than guessing.
- Use `skip_turn` or silence while announcements are still playing.
- Hang up stuck calls; then retry with improved instructions. Do not let an agent loop indefinitely.
- When the router transcribes the assistant's words accurately but says it cannot identify the reason for the call, falsify an audio problem: this is usually an intent-taxonomy mismatch. On one evidence-based retry, replace diagnostic wording with one short user-goal phrase such as "I need help signing in to my profile" and keep it identical across attempts.
- Prefer the service's own nouns (`profile`, `sign in`, `reader`, `transactions`) over internal diagnoses (`system lockout`, `risk restriction`) while talking to an intent router. Give the detailed diagnosis only after reaching a human or a free-form support agent.
- Do not redial the same automated route indefinitely. After the router accurately hears at least two materially different category phrases across one or two calls but still cannot transfer or create a case, record `ivr_dead_end` and move to a different verified channel or official number.

## Recovery From Tool Failures

Telnyx API polling can fail from local DNS or remote disconnects while the call itself continues. When polling fails:

1. Re-list recent conversations with `curl`.
2. Find the newest conversation matching the target number and assistant.
3. Fetch messages by conversation id.
4. Fetch call state by `call_control_id`.
5. Hang up if the call is still alive and trapped in IVR.
6. Save the recovered transcript and state.

Do not say the call failed just because local polling crashed.

If one request succeeds and an otherwise identical poll returns `401` after changing credential sources, retry the same endpoint with the last proven API key before diagnosing a Telnyx outage or call failure. An auth-layer failure does not say anything about the live call state.

For campaigns, after recovery save an event to the Mission or local ledger with the failure type and recovery action.

## When A Reusable Wrapper Is Appropriate

If the user wants repeatable agentic calling or campaign execution, create a small repo-local script that:

- reads `TELNYX_API_KEY` from env
- verifies/preserves outbound profile whitelist
- creates or updates a task-specific assistant
- places calls to primary and backup numbers
- retries transient Telnyx polling errors
- saves conversation messages and call state to local proof logs
- prints a concise result object
- supports a lead-list JSON/CSV input for campaigns
- supports dry-run validation without calling
- supports batch size, retry policy, and pause/resume
- logs per-lead events to Missions or a local state file

Keep the wrapper task-specific and keep secrets out of source control.

## Final Response Shape

End with proof, not vibes:

- `SHIPPED` only if a human was reached, voicemail was left, or the requested setup was completed and verified.
- `CHECKPOINT` if calls were placed and proof collected but no useful human/voicemail outcome happened.
- Include exact call numbers, conversation ids, call durations, DTMF/menu choices, and saved log paths.
- For campaigns, include the outcome table and counts.
- Name the exact blocker if one remains, for example destination whitelist, insufficient funds, no payment method, unauthenticated API key, no TeXML app, no live audio bridge, or IVR dead end.
