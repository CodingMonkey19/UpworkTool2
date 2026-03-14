# Configure Search Profiles

## File Location

`.tmp/search_profiles.json` — an array of profile objects.

## Schema

```json
{
  "id": "unique_id",
  "name": "Python Backend",
  "enabled": true,
  "keywords": {
    "include": ["python", "flask", "django", "fastapi"],
    "exclude": ["wordpress", "shopify", "wix"]
  },
  "budget": {
    "min_fixed": 500,
    "max_fixed": 50000,
    "min_hourly": 30,
    "max_hourly": 200
  },
  "experience_levels": ["Expert", "Intermediate"],
  "location": {
    "whitelist": ["United States", "Canada", "United Kingdom"],
    "blacklist": []
  },
  "max_proposals": 50,
  "require_payment_verified": true
}
```

## How Filtering Works

A job **passes** if it satisfies **at least one** enabled profile. Each profile applies these hard filters in order:

1. **Budget floor**: Fixed amount or hourly rate below minimum → rejected
2. **Budget ceiling**: Above maximum → rejected
3. **Experience level**: Not in allowed list → rejected
4. **Excluded keywords**: Found in title or description (case-insensitive) → rejected
5. **Location**: Client country not in whitelist (if set) or in blacklist → rejected
6. **Max proposals**: Job has more proposals than limit → rejected
7. **Payment verified**: Client payment not verified when required → rejected

## Tips

- Start with broad filters, then narrow as you see irrelevant matches
- Use multiple profiles for different niches (e.g., "Python Backend", "Data Engineering")
- Set `"enabled": false` to disable a profile without deleting it
- Profiles reload on each server request — no restart needed after editing
