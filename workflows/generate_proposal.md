# Generate Proposal

## How Proposal Refinement Works

After AI generates a raw `proposal_draft`, `generate_proposal_draft.py` applies deterministic post-processing:

1. **Strip generic greetings** — Removes "Dear Hiring Manager", "Hello", "I am writing to..."
2. **Remove avoided phrases** — Applies `avoid_phrases` from freelancer profile
3. **Tone adjustments** — Formal tone expands contractions; casual tone left as-is
4. **Ensure CTA** — If no call-to-action detected, appends a gentle one
5. **Inject include_elements** — Adds any missing required elements from profile
6. **Normalize spacing** — Cleans up paragraph formatting

## Editing in Dashboard

1. Open the dashboard (click "Dashboard" in popup or visit the extension page)
2. Find the matched job card
3. The **Proposal Studio** section shows:
   - Opening hook (italic callout)
   - Talking points (bullet list)
   - Objections with rebuttals
   - **Editable textarea** with the proposal draft
4. Edit the proposal directly in the textarea
5. Click **Copy Proposal** to copy to clipboard
6. Paste into Upwork's proposal submission form

## IMPORTANT

**Proposals are NEVER auto-submitted.** The system generates drafts only. You always review, edit, and manually submit on Upwork. This is a hard requirement (FR-018).

## Tips

- Always customize the first paragraph — it's what clients read first
- Reference specific details from the job posting
- Keep proposals under 2000 characters for Upwork's limits
- Use the talking points as conversation starters for interviews
