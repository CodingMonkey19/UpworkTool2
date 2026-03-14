# Configure Freelancer Profile

## File Location

`.tmp/freelancer_profile.json`

## Schema

```json
{
  "name": "Your Name",
  "skills": ["Python", "Flask", "PostgreSQL", "Docker", "AWS"],
  "niche_statement": "Backend Python developer specializing in data pipelines and APIs",
  "proof_points": [
    "Built a 10M-record ETL pipeline processing $2M daily transactions",
    "Scaled a Flask API from 100 to 10K requests/second",
    "5 years experience with PostgreSQL performance tuning"
  ],
  "portfolio_links": [
    "https://github.com/yourname/project1"
  ],
  "preferred_engagement": "Fixed-price projects $2K-$15K or hourly $50-$100/hr",
  "proposal_style": "Direct, specific, evidence-based. Lead with relevant experience.",
  "tone": "professional",
  "avoid_phrases": [
    "Dear Hiring Manager",
    "I am writing to express my interest",
    "I would love the opportunity"
  ],
  "include_elements": [
    "specific past project reference",
    "clear next step / call to action"
  ]
}
```

## How It's Used

The freelancer profile is injected into the Claude AI system prompt when analyzing jobs. It helps the AI:

- **Personalize proposals** using your specific skills, tone, and proof points
- **Match your style** by following tone preferences and avoiding banned phrases
- **Include required elements** like portfolio references and CTAs
- **Calibrate urgency** based on your preferred engagement type

## Tips

- Be specific in `proof_points` — include numbers, outcomes, technologies
- Keep `avoid_phrases` up to date — generic greetings hurt proposal quality
- Set `tone` to "professional", "casual", or "technical" depending on your brand
- The profile reloads on each request — edit and see results immediately
