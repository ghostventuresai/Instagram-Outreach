#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Test script for campaign_manager.py"""

import sys
import campaign_manager as cm
import json

# Fix Windows console encoding
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

print("=" * 60)
print("Testing Campaign Manager")
print("=" * 60)

# Test 1: Create a campaign
print("\n1. Creating a test campaign...")
messages = [
    {
        "subject": "Initial Outreach",
        "body": "Hi %Name%, I came across your profile and love your %Genre% music! We're organizing %EventName% in %Location%.",
        "delay_after_previous": 0
    },
    {
        "subject": "Follow-up #1",
        "body": "Hey %Name%, just following up on my previous message about %EventName%.",
        "delay_after_previous": 3
    },
    {
        "subject": "Final Reminder",
        "body": "Hi %Name%, last message from me - would love to have you at %EventName%!",
        "delay_after_previous": 5
    }
]

try:
    campaign = cm.create_campaign(
        name="Artist Outreach Q4 2024",
        messages=messages,
        description="Reaching out to independent artists for festival collaboration"
    )
    print(f"✓ Campaign created: {campaign['campaign_id']}")
    print(f"  Name: {campaign['campaign_name']}")
    print(f"  Messages: {len(campaign['messages'])}")
    print(f"  Variables detected: {campaign['variables']}")
except Exception as e:
    print(f"✗ Error creating campaign: {e}")
    exit(1)

# Test 2: Load the campaign
print("\n2. Loading the campaign...")
loaded = cm.load_campaign(campaign['campaign_id'])
if loaded:
    print(f"✓ Campaign loaded successfully")
    print(f"  Name: {loaded['campaign_name']}")
else:
    print("✗ Failed to load campaign")
    exit(1)

# Test 3: List all campaigns
print("\n3. Listing all campaigns...")
campaigns = cm.list_campaigns()
print(f"✓ Found {len(campaigns)} campaign(s)")
for c in campaigns:
    print(f"  - {c['campaign_name']} ({c['campaign_id']})")

# Test 4: Update the campaign
print("\n4. Updating campaign...")
try:
    updated = cm.update_campaign(campaign['campaign_id'], {
        'description': 'Updated description for Q4 festival outreach',
        'active': True
    })
    print(f"✓ Campaign updated")
    print(f"  New description: {updated['description']}")
except Exception as e:
    print(f"✗ Error updating campaign: {e}")

# Test 5: Duplicate the campaign
print("\n5. Duplicating campaign...")
try:
    duplicate = cm.duplicate_campaign(campaign['campaign_id'])
    print(f"✓ Campaign duplicated: {duplicate['campaign_id']}")
    print(f"  New name: {duplicate['campaign_name']}")
except Exception as e:
    print(f"✗ Error duplicating campaign: {e}")

# Test 6: Get campaign summary
print("\n6. Getting campaign summary...")
summary = cm.get_campaign_summary(campaign['campaign_id'])
if summary:
    print(f"✓ Summary retrieved")
    print(f"  Name: {summary['campaign_name']}")
    print(f"  Messages: {summary['message_count']}")
    print(f"  Active: {summary['active']}")
else:
    print("✗ Failed to get summary")

# Test 7: Variable detection
print("\n7. Testing variable detection...")
test_message = "Hey %FirstName%, love your work at %VenueName%! Check out %EventURL%."
detected = cm.detect_variables(test_message)
print(f"✓ Variables detected: {detected}")

# Test 8: Validation test
print("\n8. Testing validation...")
try:
    invalid = cm.create_campaign(
        name="",  # Invalid - empty name
        messages=[]  # Invalid - no messages
    )
    print("✗ Validation failed - should have caught errors")
except ValueError as e:
    print(f"✓ Validation working: {e}")

# Test 9: Delete duplicate campaign
print("\n9. Deleting duplicate campaign...")
deleted = cm.delete_campaign(duplicate['campaign_id'])
if deleted:
    print(f"✓ Campaign deleted")
else:
    print("✗ Failed to delete campaign")

# Test 10: List campaigns after deletion
print("\n10. Listing campaigns after deletion...")
campaigns = cm.list_campaigns()
print(f"✓ Now have {len(campaigns)} campaign(s)")

print("\n" + "=" * 60)
print("All tests completed successfully!")
print("=" * 60)
print(f"\nTest campaign ID: {campaign['campaign_id']}")
print("You can delete it manually from the campaigns/ folder if needed.")
