#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Campaign Manager - CRUD operations for Instagram outreach campaigns"""

import json
import os
import time
from datetime import datetime
from typing import Dict, List, Optional
import re
import copy


CAMPAIGNS_DIR = 'campaigns'


def ensure_campaigns_dir():
    """Ensure campaigns directory exists"""
    if not os.path.exists(CAMPAIGNS_DIR):
        os.makedirs(CAMPAIGNS_DIR)


def generate_campaign_id() -> str:
    """Generate unique campaign ID based on timestamp"""
    return f"camp_{int(time.time())}"


def detect_variables(text: str) -> List[str]:
    """
    Detect variables in message text using %Variable% pattern

    Args:
        text: Message text with variables

    Returns:
        List of unique variable names (without % symbols)
    """
    # Find all %Variable% patterns
    pattern = r'%([a-zA-Z0-9_]+)%'
    variables = re.findall(pattern, text)
    # Return unique variables, preserving case
    return list(dict.fromkeys(variables))


def detect_campaign_variables(messages: List[Dict]) -> List[str]:
    """
    Detect all variables used across all messages in campaign

    Args:
        messages: List of message objects

    Returns:
        List of unique variable names used in campaign
    """
    all_variables = []
    for msg in messages:
        body = msg.get('body', '')
        variables = detect_variables(body)
        all_variables.extend(variables)

    # Return unique variables
    return list(dict.fromkeys(all_variables))


def validate_campaign_data(data: Dict) -> tuple[bool, Optional[str]]:
    """
    Validate campaign data structure

    Args:
        data: Campaign data dictionary

    Returns:
        (is_valid, error_message)
    """
    # Required fields
    if 'campaign_name' not in data or not data['campaign_name']:
        return False, 'Campaign name is required'

    if 'messages' not in data or not isinstance(data['messages'], list):
        return False, 'Messages must be a list'

    if len(data['messages']) == 0:
        return False, 'Campaign must have at least 1 message'

    if len(data['messages']) > 10:
        return False, 'Campaign can have maximum 10 messages'

    # Validate each message
    for i, msg in enumerate(data['messages']):
        if 'body' not in msg or not msg['body']:
            return False, f'Message {i+1} body is required'

        if len(msg['body']) > 1000:
            return False, f'Message {i+1} body exceeds 1000 characters'

    return True, None


def create_campaign(name: str, messages: List[Dict], description: str = '',
                    rate_limits: Optional[Dict] = None) -> Dict:
    """
    Create and save a new campaign

    Args:
        name: Campaign name
        messages: List of message objects
        description: Optional campaign description
        rate_limits: Optional (deprecated, ignored for new campaigns)

    Returns:
        Campaign object with campaign_id
    """
    ensure_campaigns_dir()

    # Generate ID and timestamps
    campaign_id = generate_campaign_id()
    now = datetime.utcnow().isoformat() + 'Z'

    # Rate limits are now set at execution time in outreach page, not stored in campaign
    # Ignore rate_limits parameter (kept for backward compatibility)

    # Add sequence numbers and message IDs to messages
    for i, msg in enumerate(messages):
        msg['message_id'] = f"msg_{i+1}"
        msg['sequence_number'] = i + 1
        if 'message_type' not in msg:
            msg['message_type'] = 'intro' if i == 0 else 'follow_up'

    # Detect variables
    variables = detect_campaign_variables(messages)

    # Create campaign object
    # Note: rate_limits are now set at execution time (in outreach page), not stored in campaign
    campaign = {
        'campaign_id': campaign_id,
        'campaign_name': name,
        'description': description,
        'created_at': now,
        'updated_at': now,
        'active': True,
        'messages': messages,
        'variables': variables,
        'stats': {
            'total_sent': 0,
            'total_success': 0,
            'total_failed': 0
        }
    }

    # Validate
    is_valid, error = validate_campaign_data(campaign)
    if not is_valid:
        raise ValueError(error)

    # Save to file
    filename = os.path.join(CAMPAIGNS_DIR, f'{campaign_id}.json')
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(campaign, f, indent=2)

    return campaign


def load_campaign(campaign_id: str) -> Optional[Dict]:
    """
    Load campaign from JSON file

    Args:
        campaign_id: Campaign ID

    Returns:
        Campaign object or None if not found
    """
    filename = os.path.join(CAMPAIGNS_DIR, f'{campaign_id}.json')
    if not os.path.exists(filename):
        return None

    with open(filename, 'r', encoding='utf-8') as f:
        return json.load(f)


def update_campaign(campaign_id: str, data: Dict) -> Dict:
    """
    Update existing campaign

    Args:
        campaign_id: Campaign ID
        data: Updated campaign data (partial or full)

    Returns:
        Updated campaign object
    """
    # Load existing campaign
    campaign = load_campaign(campaign_id)
    if not campaign:
        raise ValueError(f'Campaign {campaign_id} not found')

    # Update fields
    if 'campaign_name' in data:
        campaign['campaign_name'] = data['campaign_name']
    if 'description' in data:
        campaign['description'] = data['description']
    if 'active' in data:
        campaign['active'] = data['active']
    if 'messages' in data:
        # Re-process messages
        messages = data['messages']
        for i, msg in enumerate(messages):
            msg['message_id'] = f"msg_{i+1}"
            msg['sequence_number'] = i + 1
            if 'message_type' not in msg:
                msg['message_type'] = 'intro' if i == 0 else 'follow_up'
        campaign['messages'] = messages
        # Re-detect variables
        campaign['variables'] = detect_campaign_variables(messages)
    # Note: rate_limits are no longer stored in campaigns (set at execution time)
    # Ignore if provided in data for backward compatibility

    # Update timestamp
    campaign['updated_at'] = datetime.utcnow().isoformat() + 'Z'

    # Validate
    is_valid, error = validate_campaign_data(campaign)
    if not is_valid:
        raise ValueError(error)

    # Save
    filename = os.path.join(CAMPAIGNS_DIR, f'{campaign_id}.json')
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(campaign, f, indent=2)

    return campaign


def delete_campaign(campaign_id: str) -> bool:
    """
    Delete campaign file

    Args:
        campaign_id: Campaign ID

    Returns:
        True if deleted, False if not found
    """
    filename = os.path.join(CAMPAIGNS_DIR, f'{campaign_id}.json')
    if not os.path.exists(filename):
        return False

    os.remove(filename)
    return True


def list_campaigns(active_only: bool = False) -> List[Dict]:
    """
    Get all campaigns

    Args:
        active_only: If True, only return active campaigns

    Returns:
        List of campaign objects
    """
    ensure_campaigns_dir()

    campaigns = []
    for filename in os.listdir(CAMPAIGNS_DIR):
        if filename.endswith('.json'):
            campaign_id = filename.replace('.json', '')
            campaign = load_campaign(campaign_id)
            if campaign:
                if active_only and not campaign.get('active', True):
                    continue
                campaigns.append(campaign)

    # Sort by updated_at (most recent first)
    campaigns.sort(key=lambda c: c.get('updated_at', ''), reverse=True)

    return campaigns


def duplicate_campaign(campaign_id: str, new_name: Optional[str] = None) -> Dict:
    """
    Duplicate an existing campaign

    Args:
        campaign_id: ID of campaign to duplicate
        new_name: Optional new name, defaults to "Copy of {original name}"

    Returns:
        New campaign object
    """
    # Load original
    original = load_campaign(campaign_id)
    if not original:
        raise ValueError(f'Campaign {campaign_id} not found')

    # Create new campaign
    if new_name is None:
        new_name = f"Copy of {original['campaign_name']}"

    return create_campaign(
        name=new_name,
        messages=copy.deepcopy(original['messages']),
        description=original.get('description', ''),
        rate_limits=copy.deepcopy(original.get('rate_limits'))
    )


def get_campaign_summary(campaign_id: str) -> Optional[Dict]:
    """
    Get campaign summary (for list display)

    Args:
        campaign_id: Campaign ID

    Returns:
        Summary object or None
    """
    campaign = load_campaign(campaign_id)
    if not campaign:
        return None

    return {
        'campaign_id': campaign['campaign_id'],
        'campaign_name': campaign['campaign_name'],
        'description': campaign.get('description', ''),
        'message_count': len(campaign.get('messages', [])),
        'active': campaign.get('active', True),
        'created_at': campaign.get('created_at'),
        'updated_at': campaign.get('updated_at'),
        'total_sent': campaign.get('stats', {}).get('total_sent', 0),
        'total_success': campaign.get('stats', {}).get('total_success', 0),
        'total_failed': campaign.get('stats', {}).get('total_failed', 0)
    }
