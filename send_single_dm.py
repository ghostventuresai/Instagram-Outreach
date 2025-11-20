#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Send a single DM to a specific user"""

from instagram_client import InstagramClient

def send_single_dm(username, message):
    """Send a DM to a single user"""

    # Initialize Instagram client
    client = InstagramClient()
    if not client.login():
        print("[!] Login failed")
        return False

    print(f"[*] Sending DM to @{username}...")
    print(f"[*] Message: {message}")
    print()

    success, msg = client.send_dm(username, message)

    if success:
        print(f"[+] Message sent successfully!")
        return True
    else:
        print(f"[!] Failed: {msg}")
        return False

if __name__ == '__main__':
    username = "anushka._.das"
    message = "I love you"

    send_single_dm(username, message)
