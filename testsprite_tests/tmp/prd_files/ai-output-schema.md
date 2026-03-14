# Contract: AI Analysis Output Schema

**Date**: 2026-03-14
**Parties**: build_ai_prompt.py (producer) → analyze_job_ai.py (consumer) → render_job_card.py (renderer)

## JSON Schema

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "AIAnalysisOutput",
  "type": "object",
  "required": [
    "opportunity_summary",
    "likely_pain_points",
    "client_cares_most_about",
    "urgency_level",
    "ideal_freelancer_type",
    "proposal_hook",
    "suggested_talking_points",
    "likely_objections",
    "proposal_draft"
  ],
  "properties": {
    "opportunity_summary": {
      "type": "string",
      "description": "2-sentence executive summary of the opportunity",
      "minLength": 20,
      "maxLength": 500
    },
    "likely_pain_points": {
      "type": "array",
      "description": "3 inferred business problems the client is facing",
      "items": { "type": "string" },
      "minItems": 3,
      "maxItems": 3
    },
    "client_cares_most_about": {
      "type": "string",
      "description": "The primary value driver for this client",
      "minLength": 5,
      "maxLength": 200
    },
    "urgency_level": {
      "type": "string",
      "description": "Assessment of how urgent the hire is",
      "enum": ["Low", "Medium", "High", "Critical"]
    },
    "ideal_freelancer_type": {
      "type": "string",
      "description": "Description of the ideal candidate profile",
      "minLength": 10,
      "maxLength": 300
    },
    "proposal_hook": {
      "type": "string",
      "description": "1-sentence personalized opener for the proposal",
      "minLength": 10,
      "maxLength": 300
    },
    "suggested_talking_points": {
      "type": "array",
      "description": "3 strategic questions or suggestions to include",
      "items": { "type": "string" },
      "minItems": 3,
      "maxItems": 3
    },
    "likely_objections": {
      "type": "array",
      "description": "2 anticipated objections with rebuttals",
      "items": {
        "type": "object",
        "required": ["objection", "rebuttal"],
        "properties": {
          "objection": { "type": "string" },
          "rebuttal": { "type": "string" }
        }
      },
      "minItems": 2,
      "maxItems": 2
    },
    "proposal_draft": {
      "type": "string",
      "description": "Full 3-paragraph personalized proposal",
      "minLength": 200,
      "maxLength": 3000
    }
  },
  "additionalProperties": false
}
```

## Validation Rules

1. The AI output MUST be valid JSON parseable by `json.loads()`.
2. The parsed JSON MUST validate against the schema above using `jsonschema.validate()`.
3. `proposal_draft` MUST NOT contain generic greetings ("Dear Hiring Manager", "Dear Sir/Madam", "Hello there").
4. `proposal_draft` MUST reference at least 2 specific details from the job posting.
5. `opportunity_summary` MUST be exactly 2 sentences (contain exactly 1 period followed by a space and a capital letter, plus a terminal period).

## Retry Policy

If the AI output fails validation:
1. Log the validation error and the raw AI output.
2. Retry the AI call with an additional system prompt note: "Your previous response failed validation: {error}. Please fix and respond with valid JSON only."
3. Maximum 3 retries.
4. After 3 failures, mark the analysis as failed and store the error in the ledger.

## Prompt Structure

The system prompt sent to Claude MUST include:
1. The JSON schema above (so the model knows the exact structure)
2. The freelancer profile (skills, tone, specialization)
3. Explicit instruction: "Respond ONLY with a JSON object matching the schema. No markdown, no code fences, no explanation."

The user message MUST include:
1. Job title and full description
2. Client data (spend, feedback, location, hire history, payment verification)
3. Budget details
4. Skills required
5. Proposal count and posting date
