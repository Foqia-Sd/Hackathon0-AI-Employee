#!/usr/bin/env python3
"""Test Facebook production posting"""

import json
import urllib.request
import urllib.error

# Load config
with open('config/facebook_config.json') as f:
    config = json.load(f)

token = config['page_access_token']
page_id = config['page_id']

print(f"Page ID: {page_id}")
print(f"Mock mode: {config['mock_mode']}")
print()

# Test 1: Verify page access
print("Test 1: Verifying page access...")
url = f'https://graph.facebook.com/v19.0/{page_id}?access_token={token}'
try:
    resp = urllib.request.urlopen(url, timeout=10)
    page_info = json.loads(resp.read())
    print(f"✓ Page found: {page_info.get('name', 'Unknown')}")
    print(f"  Link: {page_info.get('link', 'N/A')}")
except Exception as e:
    print(f"✗ Error: {e}")

# Test 2: Post to page
print()
print("Test 2: Posting to page...")
message = f"🎉 Gold Tier AI Assistant Test Post - {json.dumps({'test': True})}"
url = f'https://graph.facebook.com/v19.0/{page_id}/feed'
data = {
    'message': message,
    'access_token': token
}
payload = json.dumps(data).encode('utf-8')
req = urllib.request.Request(url, data=payload, headers={'Content-Type': 'application/json'})

try:
    resp = urllib.request.urlopen(req, timeout=10)
    result = json.loads(resp.read())
    post_id = result.get('id')
    if post_id:
        print(f"✓ SUCCESS! Post created with ID: {post_id}")
        print(f"  View at: https://www.facebook.com/{post_id}")
    else:
        print(f"✓ Request succeeded but no post ID returned: {result}")
except urllib.error.HTTPError as e:
    print(f"✗ HTTP Error {e.code}: {e.reason}")
    try:
        error_body = json.loads(e.read().decode())
        print(f"  Error details: {json.dumps(error_body, indent=2)}")
    except:
        print(f"  Could not parse error response")
except Exception as e:
    print(f"✗ Exception: {type(e).__name__}: {e}")

print()
print("Test complete!")
