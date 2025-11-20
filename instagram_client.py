import os
import time
import json
from datetime import datetime, timedelta
from instagrapi import Client
from instagrapi.exceptions import LoginRequired, ChallengeRequired, PleaseWaitFewMinutes
from dotenv import load_dotenv
from database import get_db, close_db, Prospect, AccountHealth, Activity

load_dotenv()

class InstagramClient:
    def __init__(self):
        self.client = Client()
        self.username = os.getenv('INSTAGRAM_USERNAME')
        self.password = os.getenv('INSTAGRAM_PASSWORD')
        self.dm_per_hour = int(os.getenv('DM_PER_HOUR', 10))
        self.dm_per_day = int(os.getenv('DM_PER_DAY', 50))
        self.delay_between_dms = int(os.getenv('DELAY_BETWEEN_DMS', 180))
        self.session_file = 'session.json'

    def login(self):
        """Login to Instagram with session persistence"""
        try:
            # Try to load existing session
            if os.path.exists(self.session_file):
                self.client.load_settings(self.session_file)
                self.client.login(self.username, self.password)
                print(f"[+] Logged in as {self.username} using saved session")
            else:
                self.client.login(self.username, self.password)
                self.client.dump_settings(self.session_file)
                print(f"[+] Logged in as {self.username}")
            return True
        except Exception as e:
            print(f"[!] Login failed: {str(e)}")
            self._log_error('login_failed', str(e))
            return False

    def check_rate_limits(self):
        """Check if we're within safe rate limits"""
        db = get_db()
        now = datetime.utcnow()
        hour_ago = now - timedelta(hours=1)
        day_ago = now - timedelta(days=1)

        # Count DMs sent in last hour and day
        hour_count = db.query(Activity).filter(
            Activity.action == 'dm_sent',
            Activity.timestamp >= hour_ago,
            Activity.success == True
        ).count()

        day_count = db.query(Activity).filter(
            Activity.action == 'dm_sent',
            Activity.timestamp >= day_ago,
            Activity.success == True
        ).count()

        close_db(db)

        if hour_count >= self.dm_per_hour:
            return False, f"Hourly limit reached ({hour_count}/{self.dm_per_hour})"
        if day_count >= self.dm_per_day:
            return False, f"Daily limit reached ({day_count}/{self.dm_per_day})"

        return True, f"Safe to send (Hour: {hour_count}/{self.dm_per_hour}, Day: {day_count}/{self.dm_per_day})"

    def send_dm(self, username, message):
        """Send a DM to a prospect"""
        try:
            # Check rate limits
            can_send, limit_msg = self.check_rate_limits()
            if not can_send:
                print(f"[!] Rate limit: {limit_msg}")
                return False, limit_msg

            # Get user ID - try multiple methods
            user_id = None
            try:
                # Method 1: Try private API first (more reliable)
                user_id = self.client.user_id_from_username(username)
            except:
                try:
                    # Method 2: Try v1 API
                    user_info = self.client.user_info_v1(self.client.user_id_from_username(username))
                    user_id = str(user_info.pk)
                except:
                    try:
                        # Method 3: Search for user
                        users = self.client.search_users(username)
                        if users:
                            for user in users:
                                if user.username.lower() == username.lower():
                                    user_id = str(user.pk)
                                    break
                    except:
                        pass

            if not user_id:
                raise Exception(f"Could not find user @{username}")

            user_id = str(user_id)

            # Send message
            self.client.direct_send(message, [user_id])

            # Update database
            db = get_db()
            prospect = db.query(Prospect).filter(Prospect.username == username).first()
            if not prospect:
                prospect = Prospect(username=username)
                db.add(prospect)

            prospect.user_id = user_id
            prospect.dm_sent = True
            prospect.dm_sent_at = datetime.utcnow()
            prospect.message_sent = message
            prospect.status = 'sent'

            # Log activity
            activity = Activity(
                action='dm_sent',
                username=username,
                details=f"Sent: {message[:50]}...",
                success=True
            )
            db.add(activity)
            db.commit()
            close_db(db)

            print(f"[+] DM sent to @{username}")
            time.sleep(self.delay_between_dms)  # Rate limit protection
            return True, "DM sent successfully"

        except PleaseWaitFewMinutes as e:
            error_msg = "Instagram rate limit detected. Please wait."
            print(f"[!] {error_msg}")
            self._log_error('rate_limited', error_msg)
            return False, error_msg
        except Exception as e:
            error_msg = f"Failed to send DM: {str(e)}"
            print(f"[!] {error_msg}")
            self._log_error('dm_failed', error_msg, username)
            return False, error_msg

    def check_thread_status(self, thread_id, dm_sent_at=None):
        """Check if message was read and if there are new replies"""
        try:
            thread = self.client.direct_thread(thread_id)

            # Check if last message (ours) was seen
            items = thread.messages
            if not items:
                return None, None

            # Find the last message sent by us
            our_last_message = None
            our_last_message_index = -1
            for idx, item in enumerate(items):
                if str(item.user_id) == str(self.client.user_id):
                    our_last_message = item
                    our_last_message_index = idx
                    break

            # Check if read using thread.last_seen_at (correct method)
            is_read = False
            read_time = None
            if our_last_message and hasattr(thread, 'last_seen_at') and thread.last_seen_at:
                # Get the other user's ID (first user that's not us)
                other_user_id = None
                if thread.users:
                    for user in thread.users:
                        if str(user.pk) != str(self.client.user_id):
                            other_user_id = str(user.pk)
                            break

                if other_user_id and other_user_id in thread.last_seen_at:
                    our_msg_timestamp = int(our_last_message.timestamp.timestamp() * 1000000)
                    their_last_seen = thread.last_seen_at[other_user_id]

                    # Handle both dict and object formats for timestamp
                    if isinstance(their_last_seen, dict) and 'timestamp' in their_last_seen:
                        their_seen_timestamp = int(their_last_seen['timestamp'])
                    elif hasattr(their_last_seen, 'timestamp'):
                        their_seen_timestamp = int(their_last_seen.timestamp.timestamp() * 1000000)
                    else:
                        their_seen_timestamp = 0

                    # If their last seen timestamp >= our message timestamp, they've seen it
                    if their_seen_timestamp >= our_msg_timestamp:
                        is_read = True
                        read_time = datetime.utcnow()

            # Check for replies - any message from OTHER party that came AFTER the original DM
            reply = None
            reply_time = None

            # Look for ANY message from the other party that came after the original cold outreach
            for idx, item in enumerate(items):
                # MUST be from the other party, not us
                if str(item.user_id) == str(self.client.user_id):
                    continue

                # Check timestamp - must be AFTER our original DM (dm_sent_at)
                if dm_sent_at and item.timestamp:
                    # Make both timezone-naive for proper comparison
                    item_ts = item.timestamp.replace(tzinfo=None) if hasattr(item.timestamp, 'tzinfo') else item.timestamp
                    sent_ts = dm_sent_at.replace(tzinfo=None) if hasattr(dm_sent_at, 'tzinfo') else dm_sent_at

                    # Only count as reply if it came AFTER we sent the original DM (at least 10 seconds after)
                    if (item_ts - sent_ts).total_seconds() < 10:
                        continue

                    # This is a reply from the other party after our original DM
                    reply = item.text if hasattr(item, 'text') and item.text else '[Media/Reaction/Voice]'
                    reply_time = item.timestamp
                    break
                elif not dm_sent_at:
                    # If no dm_sent_at provided, just find their most recent message
                    reply = item.text if hasattr(item, 'text') and item.text else '[Media/Reaction/Voice]'
                    reply_time = item.timestamp
                    break

            return {
                'is_read': is_read,
                'read_time': read_time,
                'reply': reply,
                'reply_time': reply_time
            }
        except Exception as e:
            print(f"[!] Error checking thread: {str(e)}")
            return None

    def get_direct_threads(self, amount=20):
        """Get recent direct message threads"""
        try:
            threads = self.client.direct_threads(amount=amount)
            return threads
        except Exception as e:
            print(f"[!] Error getting threads: {str(e)}")
            return []

    def update_account_health(self):
        """Update account health metrics"""
        try:
            db = get_db()
            now = datetime.utcnow()
            hour_ago = now - timedelta(hours=1)
            day_ago = now - timedelta(days=1)

            hour_count = db.query(Activity).filter(
                Activity.action == 'dm_sent',
                Activity.timestamp >= hour_ago,
                Activity.success == True
            ).count()

            day_count = db.query(Activity).filter(
                Activity.action == 'dm_sent',
                Activity.timestamp >= day_ago,
                Activity.success == True
            ).count()

            # Get account stats
            user_info = self.client.user_info(self.client.user_id)

            health = AccountHealth(
                dms_sent_today=day_count,
                dms_sent_this_hour=hour_count,
                followers_count=user_info.follower_count,
                following_count=user_info.following_count
            )
            db.add(health)
            db.commit()
            close_db(db)

            return True
        except Exception as e:
            print(f"[!] Error updating account health: {str(e)}")
            return False

    def _log_error(self, action, error, username=None):
        """Log error to database"""
        db = get_db()
        activity = Activity(
            action=action,
            username=username or 'system',
            details=error,
            success=False
        )
        db.add(activity)

        # Update account health with error
        health = AccountHealth(
            action_blocked=True,
            last_error=error
        )
        db.add(health)
        db.commit()
        close_db(db)
