---
name: facebook_integration
description: Complete Facebook integration including watching page activity, posting content, and generating engagement summaries via Graph API v19.0.
---

# Facebook Integration Skill (Gold Tier)

## Purpose
Complete Facebook Business integration for the AI Assistant. Monitor page activity, post content, and analyze engagement metrics using Facebook Graph API v19.0.

## Components

### 1. Facebook Connector (`mcp/facebook_connector.py`)
Direct API integration for posting and reading data.

### 2. Facebook Watcher (`watchers/facebook_watcher.py`)
Polls Facebook for new posts, comments, and engagement metrics.

### 3. Social Media Skill (`skills/social_media_skill.py`)
High-level skill for cross-platform posting including Facebook.

## When to Use

### Facebook Watcher
- User wants to monitor Facebook page activity
- Collecting new posts and engagement data automatically
- Gathering insights for weekly reports

### Facebook Posting
- User wants to post an update to the Facebook page
- Sharing content across multiple social platforms
- Responding to events with automated posts

### Facebook Insights
- Generating weekly social media reports
- Analyzing page performance and engagement
- Preparing CEO briefing with social metrics

## Available Operations

### Run Facebook Watcher (CLI)
```bash
python cli_orchestrator.py --facebook-watcher
```
Collects recent posts and insights from the Facebook page.

### Post to Facebook (CLI)
```bash
python cli_orchestrator.py --post-social "Your message here 🚀"
```
Posts to Facebook and other configured platforms.

### Post to Facebook Only (Python)
```python
from mcp.facebook_connector import FacebookConnector

connector = FacebookConnector(config)
result = connector.post_to_page(
    message="Hello from AI Assistant! 🤖",
    link="https://example.com"  # Optional
)
```

### Get Recent Posts (Python)
```python
posts = connector.get_recent_posts(limit=10)
for post in posts:
    print(f"{post['message']} - {post['likes']['summary']['total_count']} likes")
```

### Get Page Insights (Python)
```python
insights = connector.get_page_insights()
print(f"Followers: {insights['followers']}")
print(f"Weekly Reach: {insights['post_reach_week']}")
```

### Generate Facebook Summary (Python)
```python
summary = connector.generate_summary()
# Returns markdown summary of page activity
```

## Configuration

Create `config/facebook_config.json`:
```json
{
  "page_access_token": "YOUR_PAGE_ACCESS_TOKEN",
  "page_id": "YOUR_PAGE_ID",
  "mock_mode": false
}
```

### Getting Facebook Credentials

1. **Create Facebook Business Account**
   - Go to [business.facebook.com](https://business.facebook.com)
   - Create or select your business

2. **Create Facebook Page**
   - Create a new Page or select existing one
   - Note the Page ID (found in Page Settings)

3. **Generate Page Access Token**
   - Go to [Facebook Graph API Explorer](https://developers.facebook.com/tools/explorer/)
   - Select your app
   - Request permissions: `pages_manage_posts`, `pages_read_engagement`, `pages_show_list`
   - Generate token and copy it

4. **Test in Mock Mode First**
   ```json
   {
     "page_access_token": "",
     "page_id": "",
     "mock_mode": true
   }
   ```

## Output Locations

- **Inbox Items**: `vault/Inbox/facebook_*.eml` (from watcher)
- **Post Log**: `vault/Social_Media/post_log.md`
- **Summaries**: `vault/Social_Media/social_media_summary_*.md`
- **Audit Reports**: `vault/Audit_Reports/weekly_audit_*.md` (includes Facebook metrics)

## Example Workflow

### 1. Monitor Facebook Activity
```bash
# Run Facebook watcher to collect recent activity
python cli_orchestrator.py --facebook-watcher

# Check inbox for collected items
ls vault/Inbox/
```

### 2. Post Update
```bash
# Post to all social platforms
python cli_orchestrator.py --post-social "Exciting news! Our AI assistant just hit 1000 users! 🎉 #AI #Milestone"
```

### 3. Generate Weekly Report
```bash
# Generate comprehensive weekly audit including Facebook
python cli_orchestrator.py --weekly-audit

# View the report
cat vault/Audit_Reports/weekly_audit_*.md
```

## Error Handling

All operations support graceful degradation:
- **Mock Mode**: Returns realistic fake data when no credentials
- **Retry Logic**: Automatic retries on API failures
- **Error Logging**: Failures logged to `vault/Needs_Action/`

## Best Practices

1. **Always test in mock mode first**
2. **Review posts before publishing** (use approval workflow)
3. **Monitor engagement metrics** weekly
4. **Keep access tokens secure** (never commit to git)
5. **Respect rate limits** (Graph API has hourly limits)

## Related Skills

- **social_poster**: Cross-platform posting
- **weekly_audit**: Includes Facebook metrics in reports
- **ceo_briefing**: Summarizes social media performance

---
*Generated for Gold-tier AI Assistant — Facebook Graph API v19.0*
