---
name: social_poster
description: Post content to Facebook, Instagram, Twitter/X, and LinkedIn simultaneously. Generate cross-platform social media summaries.
---

# Social Media Poster Skill

## Purpose
Cross-platform social media posting and activity summarization. All platforms support mock mode when credentials are not configured.

## When to Use
- User wants to post an update to social media
- Generating a weekly social media summary
- Posting the same content across multiple platforms
- Reviewing recent social media activity

## Available Operations

### Post to All Platforms
```python
from skills.social_media_skill import SocialMediaSkill
skill = SocialMediaSkill(vault_manager, config)
results = skill.post_to_all_platforms("Your message here")
# Returns dict with success/failure per platform
```

### Post to Single Platform
```python
result = skill.post_to_platform("twitter", "Tweet text (max 280 chars)")
```

### Generate Combined Summary
```python
filepath = skill.generate_all_summaries()
# Saves to vault/Social_Media/social_media_summary_<date>.md
```

## Configuration
```json
{
  "facebook": {"page_access_token": "...", "page_id": "...", "mock_mode": true},
  "instagram": {"access_token": "...", "instagram_account_id": "...", "mock_mode": true},
  "twitter": {"bearer_token": "...", "api_key": "...", "mock_mode": true}
}
```

## Output Location
- Post logs: `vault/Social_Media/post_log.md`
- Summaries: `vault/Social_Media/social_media_summary_<date>.md`

## Platform Limits
- Twitter: 280 characters
- Instagram: 2200 characters (requires image for most post types)
- Facebook: 63,206 characters
- LinkedIn: 3000 characters
