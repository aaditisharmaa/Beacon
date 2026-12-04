"""
Gamification Engine - XP, Leveling, and Reward System
Awards experience points for meaningful productivity actions
"""

from django.utils import timezone
from django.db import transaction
from .models import UserProfile, XPTransaction, Task, FocusSession, MicroAction
import logging

logger = logging.getLogger(__name__)


class GamificationEngine:
    """Manage XP awards, leveling, and gamification mechanics"""
    
    # XP Award Values
    XP_VALUES = {
        "task_started_on_time": 10,      # Started at preferred_start_time
        "task_started_early": 15,        # Started before preferred_start_time
        "micro_action_completed": 5,     # Completed a micro-action
        "task_completed": 20,            # Finished a task
        "task_completed_early": 30,      # Finished before deadline
        "focus_session_completed": 15,   # Completed a focus session
        "focus_session_25min": 20,       # Completed 25-min Pomodoro
        "daily_goal_achieved": 10,       # Completed all daily tasks
        "weekly_goal_achieved": 50,      # Completed weekly goal
        "overcame_procrastination": 25,  # Started after multiple postponements
        "consistency_bonus": 10,         # Active for consecutive days
        "quick_starter": 15,             # Started within 5 min of reminder
        "first_time_user": 50,           # First task ever completed
    }
    
    # Level thresholds (XP needed to reach each level)
    LEVEL_THRESHOLDS = [
        0,      # Level 1
        100,    # Level 2
        250,    # Level 3
        500,    # Level 4
        850,    # Level 5
        1300,   # Level 6
        1850,   # Level 7
        2500,   # Level 8
        3250,   # Level 9
        4100,   # Level 10
        5050,   # Level 11
        6100,   # Level 12
        7250,   # Level 13
        8500,   # Level 14
        10000,  # Level 15
        12000,  # Level 16
        14500,  # Level 17
        17500,  # Level 18
        21000,  # Level 19
        25000,  # Level 20
    ]
    
    # Level names
    LEVEL_NAMES = {
        1: "Beginner",
        2: "Getting Started",
        3: "Task Tackler",
        4: "Focus Builder",
        5: "Consistency Seeker",
        6: "Momentum Master",
        7: "Discipline Developer",
        8: "Productive Pro",
        9: "Goal Getter",
        10: "Habit Hero",
        11: "Procrastination Crusher",
        12: "Time Warrior",
        13: "Achievement Hunter",
        14: "Execution Expert",
        15: "Unstoppable",
        16: "Legendary",
        17: "Elite Achiever",
        18: "Master of Discipline",
        19: "Productivity Titan",
        20: "Ultimate Champion",
    }
    
    @staticmethod
    def get_or_create_profile(user):
        """Get or create user's gamification profile"""
        profile, created = UserProfile.objects.get_or_create(
            user=user,
            defaults={
                "total_xp": 0,
                "level": 1,
                "current_streak": 0,
                "longest_streak": 0,
            }
        )
        return profile
    
    @staticmethod
    def award_xp(user, reason, task=None, amount=None):
        """
        Award XP to a user for a specific action
        Returns: (xp_awarded, level_up, new_level)
        """
        if amount is None:
            amount = GamificationEngine.XP_VALUES.get(reason, 0)
        
        if amount <= 0:
            return 0, False, None
        
        with transaction.atomic():
            profile = GamificationEngine.get_or_create_profile(user)
            
            # Record transaction
            XPTransaction.objects.create(
                user=user,
                amount=amount,
                reason=reason,
                task=task,
            )
            
            # Update total XP
            old_level = profile.level
            profile.total_xp += amount
            
            # Check for level up
            new_level = GamificationEngine.calculate_level(profile.total_xp)
            level_up = new_level > old_level
            
            if level_up:
                profile.level = new_level
            
            profile.save()
            
            logger.info(f"Awarded {amount} XP to {user.username} for {reason}")
            
            return amount, level_up, new_level if level_up else None
    
    @staticmethod
    def calculate_level(total_xp):
        """Calculate user level based on total XP"""
        level = 1
        for threshold in GamificationEngine.LEVEL_THRESHOLDS:
            if total_xp >= threshold:
                level += 1
            else:
                break
        return min(level - 1, 20)  # Cap at level 20
    
    @staticmethod
    def xp_for_next_level(current_level):
        """Get XP needed for next level"""
        if current_level >= 20:
            return 0  # Max level
        
        if current_level < len(GamificationEngine.LEVEL_THRESHOLDS):
            return GamificationEngine.LEVEL_THRESHOLDS[current_level]
        
        return 999999
    
    @staticmethod
    def get_level_progress(profile):
        """Get progress toward next level"""
        current_level = profile.level
        total_xp = profile.total_xp
        
        if current_level >= 20:
            return {
                "current_level": 20,
                "level_name": GamificationEngine.LEVEL_NAMES.get(20),
                "current_xp": total_xp,
                "xp_for_current_level": GamificationEngine.LEVEL_THRESHOLDS[-1],
                "xp_for_next_level": None,
                "xp_progress": 0,
                "progress_percentage": 100,
                "is_max_level": True,
            }
        
        xp_current = GamificationEngine.LEVEL_THRESHOLDS[current_level - 1] if current_level > 1 else 0
        xp_next = GamificationEngine.xp_for_next_level(current_level)
        
        xp_progress = total_xp - xp_current
        xp_needed = xp_next - xp_current
        progress_percentage = (xp_progress / xp_needed * 100) if xp_needed > 0 else 0
        
        return {
            "current_level": current_level,
            "level_name": GamificationEngine.LEVEL_NAMES.get(current_level, f"Level {current_level}"),
            "current_xp": total_xp,
            "xp_for_current_level": xp_current,
            "xp_for_next_level": xp_next,
            "xp_progress": xp_progress,
            "xp_needed": xp_needed,
            "progress_percentage": round(progress_percentage, 1),
            "is_max_level": False,
        }
    
    @staticmethod
    def handle_task_started(task):
        """Award XP when user starts a task"""
        if not task.preferred_start_time or task.actual_start_time:
            return  # Already handled or no preferred start time
        
        now = timezone.now()
        
        # Calculate how early/late they started
        if task.preferred_start_time:
            diff_minutes = (now - task.preferred_start_time).total_seconds() / 60
            
            if diff_minutes < 0:  # Started early
                amount, level_up, new_level = GamificationEngine.award_xp(
                    task.user,
                    "task_started_early",
                    task
                )
            elif diff_minutes <= 5:  # Started on time (within 5 min)
                amount, level_up, new_level = GamificationEngine.award_xp(
                    task.user,
                    "task_started_on_time",
                    task
                )
            elif diff_minutes <= 15:  # Quick starter
                amount, level_up, new_level = GamificationEngine.award_xp(
                    task.user,
                    "quick_starter",
                    task
                )
            
            # Bonus if they overcame procrastination
            if task.postponement_count >= 3:
                GamificationEngine.award_xp(
                    task.user,
                    "overcame_procrastination",
                    task
                )
    
    @staticmethod
    def handle_task_completed(task):
        """Award XP when user completes a task"""
        # Base completion XP
        amount, level_up, new_level = GamificationEngine.award_xp(
            task.user,
            "task_completed",
            task
        )
        
        # Bonus for completing before deadline
        if task.deadline > timezone.now():
            GamificationEngine.award_xp(
                task.user,
                "task_completed_early",
                task
            )
        
        # Check if first task ever
        profile = GamificationEngine.get_or_create_profile(task.user)
        if profile.tasks_completed == 0:
            GamificationEngine.award_xp(
                task.user,
                "first_time_user",
                task
            )
        
        # Update profile stats
        profile.tasks_completed += 1
        profile.save(update_fields=['tasks_completed'])
    
    @staticmethod
    def handle_micro_action_completed(micro_action):
        """Award XP when user completes a micro-action"""
        GamificationEngine.award_xp(
            micro_action.task.user,
            "micro_action_completed",
            micro_action.task
        )
    
    @staticmethod
    def handle_focus_session_completed(focus_session):
        """Award XP when user completes a focus session"""
        # Base focus session XP
        reason = "focus_session_completed"
        
        # Bonus for Pomodoro (25 min)
        if focus_session.actual_duration and focus_session.actual_duration >= 25:
            reason = "focus_session_25min"
        
        GamificationEngine.award_xp(
            focus_session.user,
            reason,
            focus_session.task
        )
        
        # Update profile total focus time
        profile = GamificationEngine.get_or_create_profile(focus_session.user)
        profile.total_focus_time += (focus_session.actual_duration or 0)
        profile.save(update_fields=['total_focus_time'])
    
    @staticmethod
    def get_xp_history(user, limit=10):
        """Get recent XP transactions"""
        transactions = XPTransaction.objects.filter(user=user).order_by('-created_at')[:limit]
        
        return [{
            "id": str(t.id),
            "amount": t.amount,
            "reason": t.reason,
            "task_title": t.task.title if t.task else None,
            "created_at": t.created_at.isoformat(),
        } for t in transactions]
