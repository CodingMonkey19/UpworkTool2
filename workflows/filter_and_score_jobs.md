# Filter and Score Jobs

## Hard Filters (filter_jobs.py)

Jobs are rejected immediately if they fail any of these checks:

| Filter | Example | Config Key |
|--------|---------|------------|
| Budget below floor | Fixed $100 < min_fixed $500 | `budget.min_fixed` |
| Budget above ceiling | Fixed $100K > max_fixed $50K | `budget.max_fixed` |
| Excluded keyword | "wordpress" in title | `keywords.exclude` |
| Wrong experience level | "Entry" not in ["Expert"] | `experience_levels` |
| Too many proposals | 60 > max_proposals 50 | `max_proposals` |
| Wrong location | "India" not in whitelist | `location.whitelist` |
| Payment unverified | Client unverified when required | `require_payment_verified` |

A job passes if it matches **at least one** enabled search profile.

## Relevance Scoring (score_jobs.py)

Jobs that pass hard filters are scored 0.0–1.0 using weighted components:

| Component | Weight | Logic |
|-----------|--------|-------|
| **Keyword match** | 30% | Title match = 2x weight, description = 1x |
| **Client quality** | 25% | Spent tiers, feedback rating, payment verified, hire rate |
| **Skill overlap** | 20% | Jaccard similarity between job skills and freelancer skills |
| **Budget attractiveness** | 15% | How much the budget exceeds the profile minimum |
| **Proposal competition** | 10% | Fewer proposals = higher score (exponential decay) |

### Client Quality Tiers

| Total Spent | Score |
|-------------|-------|
| >= $10,000 | 1.0 |
| >= $1,000 | 0.7 |
| >= $100 | 0.4 |
| < $100 | 0.1 |

## Tuning

- **Adjust threshold**: Set `RELEVANCE_SCORE_THRESHOLD` in `.env` (default: 0.6)
- **Improve keyword matching**: Add specific terms to `keywords.include` in search profiles
- **Reduce noise**: Add common irrelevant terms to `keywords.exclude`
- **Budget sensitivity**: Adjust `min_fixed`/`min_hourly` to filter low-value jobs
