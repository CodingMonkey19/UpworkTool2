# AI Job Analysis

## Prerequisites

Set `ANTHROPIC_API_KEY` in `.env` (get one at https://console.anthropic.com/).

## How It Works

After scoring, the top N jobs above the relevance threshold are sent to Claude for analysis:

1. **Selection**: Top `MAX_AI_ANALYSES_PER_CYCLE` jobs (default: 3) by score
2. **Cache check**: If `.tmp/ai_cache/{job_id}.json` exists, use cached result
3. **Prompt construction**: `build_ai_prompt.py` assembles system + user prompts with:
   - JSON output schema
   - Freelancer profile (skills, tone, proof points)
   - Job details (title, description, budget, client data, skills)
   - Few-shot examples for calibration
4. **API call**: Claude analyzes the job and returns structured JSON
5. **Validation**: Output validated against AI_OUTPUT_SCHEMA via jsonschema
6. **Retry**: Up to 3 attempts on malformed output
7. **Cache**: Valid results saved to `.tmp/ai_cache/{job_id}.json`

## AI Output Fields

| Field | Description |
|-------|-------------|
| `opportunity_summary` | 2-sentence executive summary |
| `likely_pain_points` | 3 inferred client business problems |
| `client_cares_most_about` | Primary value driver |
| `urgency_level` | Low / Medium / High / Critical |
| `ideal_freelancer_type` | Description of ideal candidate |
| `proposal_hook` | 1-sentence personalized opener |
| `suggested_talking_points` | 3 strategic questions/suggestions |
| `likely_objections` | 2 anticipated objections with rebuttals |
| `proposal_draft` | 3-paragraph personalized proposal |

## Cost Management

- Default: 3 analyses per cycle (`MAX_AI_ANALYSES_PER_CYCLE` in `.env`)
- Caching prevents re-analyzing the same job
- Estimated cost: ~$0.02-0.05 per analysis with Claude Sonnet
- Clear cache: delete files in `.tmp/ai_cache/`
