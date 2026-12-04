"""
Intervention Engine - Personalized Procrastination Interventions
Provides specific recommendations based on resistance reasons
"""

from .models import Task, Intervention, MicroAction
from django.utils import timezone


class InterventionEngine:
    """Generate personalized interventions based on resistance reasons"""
    
    # Resistance reason definitions
    RESISTANCE_REASONS = {
        "overwhelm": {
            "label": "The task feels too overwhelming",
            "emoji": "😰",
            "description": "You feel stressed by the size or complexity of this task",
        },
        "confusion": {
            "label": "I don't understand what to do",
            "emoji": "🤔",
            "description": "You're unclear about the requirements or next steps",
        },
        "distraction": {
            "label": "I am getting distracted",
            "emoji": "📱",
            "description": "You have trouble focusing due to external distractions",
        },
        "fear": {
            "label": "I am afraid of making mistakes",
            "emoji": "😨",
            "description": "You're worried about not doing it perfectly",
        },
        "motivation": {
            "label": "I don't feel motivated",
            "emoji": "😑",
            "description": "You lack enthusiasm or interest in this task",
        },
        "energy": {
            "label": "I am tired or low on energy",
            "emoji": "😴",
            "description": "You feel physically or mentally drained",
        },
        "other": {
            "label": "Something else",
            "emoji": "🤷",
            "description": "There's another reason not listed above",
        },
    }
    
    @staticmethod
    def get_intervention(task, resistance_reason):
        """
        Get personalized intervention based on resistance reason
        Returns dict with intervention details
        """
        
        interventions = {
            "overwhelm": InterventionEngine._handle_overwhelm(task),
            "confusion": InterventionEngine._handle_confusion(task),
            "distraction": InterventionEngine._handle_distraction(task),
            "fear": InterventionEngine._handle_fear(task),
            "motivation": InterventionEngine._handle_motivation(task),
            "energy": InterventionEngine._handle_energy(task),
            "other": InterventionEngine._handle_other(task),
        }
        
        return interventions.get(resistance_reason, interventions["other"])
    
    @staticmethod
    def _handle_overwhelm(task):
        """Break task into smaller, manageable steps"""
        return {
            "type": "break_down",
            "title": "Let's break this down into smaller steps",
            "message": "Large tasks can feel overwhelming. Let's divide this into 3-5 tiny actions you can tackle one at a time.",
            "action": "create_micro_actions",
            "suggestions": [
                "Start with just 5 minutes of work",
                "Focus on the first small step only",
                "You don't need to finish everything today",
            ],
            "micro_action_prompt": f"What's the smallest first step for: {task.title}?",
            "examples": [
                f"Open the file/document for {task.title}",
                "Read the first requirement or instruction",
                "Write down what you already know",
            ],
        }
    
    @staticmethod
    def _handle_confusion(task):
        """Help user understand the task"""
        return {
            "type": "clarify",
            "title": "Let's clarify what needs to be done",
            "message": "It's hard to start when you're not sure what to do. Let's break down the requirements.",
            "action": "clarify_requirements",
            "suggestions": [
                "Write down what you understand so far",
                "List what you're confused about",
                "Identify one specific question to answer first",
            ],
            "questions": [
                "What exactly is this task asking for?",
                "What do you already understand?",
                "What specific part is confusing?",
                "Who could you ask for clarification?",
            ],
        }
    
    @staticmethod
    def _handle_distraction(task):
        """Reduce distractions and improve focus"""
        return {
            "type": "reduce_distraction",
            "title": "Let's minimize distractions",
            "message": "Distractions make it hard to focus. Let's create a better environment for this task.",
            "action": "focus_session",
            "suggestions": [
                "Put your phone in another room",
                "Close unnecessary browser tabs",
                "Use headphones or find a quiet space",
                "Try a 10-minute focus session",
            ],
            "focus_durations": [5, 10, 15, 25],
            "environment_tips": [
                "Change your physical location",
                "Turn off notifications",
                "Tell others you need focus time",
            ],
        }
    
    @staticmethod
    def _handle_fear(task):
        """Address perfectionism and fear of failure"""
        return {
            "type": "embrace_imperfection",
            "title": "It's okay to make it imperfect",
            "message": "Fear of mistakes keeps you stuck. The goal is progress, not perfection.",
            "action": "imperfect_start",
            "suggestions": [
                "Give yourself permission to make a 'rough draft'",
                "Aim for 60% quality on the first attempt",
                "Remember: you can always improve it later",
                "Done is better than perfect",
            ],
            "affirmations": [
                "Mistakes are part of learning",
                "No one gets it perfect the first time",
                "Starting imperfectly is better than not starting at all",
            ],
            "commitment": "I will work on this for just 10 minutes without judging the result",
        }
    
    @staticmethod
    def _handle_motivation(task):
        """Find intrinsic motivation and tiny wins"""
        return {
            "type": "find_motivation",
            "title": "Let's find a reason to start",
            "message": "Motivation often comes AFTER you start, not before. Let's create a tiny win.",
            "action": "tiny_action",
            "suggestions": [
                "Commit to just 2 minutes of work",
                "Focus on how good you'll feel when it's done",
                "Remember why this task matters to you",
            ],
            "questions": [
                "What happens if you don't do this task?",
                "How will you feel once it's completed?",
                "What's the smallest action you could take right now?",
            ],
            "tiny_commitments": [
                "Open the assignment for 2 minutes",
                "Write just one sentence",
                "Look at the first question only",
            ],
        }
    
    @staticmethod
    def _handle_energy(task):
        """Adjust workload or suggest recovery"""
        return {
            "type": "adjust_energy",
            "title": "Let's respect your energy level",
            "message": "Low energy makes everything harder. Let's either lighten the load or recharge first.",
            "action": "energy_check",
            "suggestions": [
                "Reduce your goal to 10 minutes of work",
                "Take a 5-minute break first (walk, stretch, water)",
                "Reschedule this for when you have more energy",
                "Work on an easier task first to build momentum",
            ],
            "energy_boosters": [
                "Take 5 deep breaths",
                "Do 10 jumping jacks",
                "Drink a glass of water",
                "Step outside for fresh air",
            ],
            "realistic_options": [
                "Reschedule to tomorrow morning",
                "Do just the easiest part today",
                "Take a 20-minute nap first (if possible)",
            ],
        }
    
    @staticmethod
    def _handle_other(task):
        """Generic intervention for unspecified reasons"""
        return {
            "type": "generic_support",
            "title": "Let's try to get started anyway",
            "message": "Sometimes the hardest part is just beginning. Let's lower the barrier to entry.",
            "action": "simple_start",
            "suggestions": [
                "Set a timer for just 5 minutes",
                "Focus only on starting, not finishing",
                "Tell yourself: 'I'll just take the first step'",
            ],
            "commitment": "I commit to working on this for 5 minutes. After that, I can decide to continue or stop.",
        }
    
    @staticmethod
    def apply_intervention(task, resistance_reason):
        """
        Apply an intervention and log it
        Returns the intervention details
        """
        # Update task with resistance reason
        task.resistance_reason = resistance_reason
        task.save(update_fields=['resistance_reason'])
        
        # Get the intervention recommendation
        intervention_data = InterventionEngine.get_intervention(task, resistance_reason)
        
        # Log the intervention
        intervention = Intervention.objects.create(
            task=task,
            user=task.user,
            resistance_reason=resistance_reason,
            intervention_type=intervention_data["type"],
        )
        
        # Add to task's intervention history
        history_entry = {
            "timestamp": timezone.now().isoformat(),
            "resistance_reason": resistance_reason,
            "intervention_type": intervention_data["type"],
            "intervention_id": str(intervention.id),
        }
        
        if not task.intervention_history:
            task.intervention_history = []
        
        task.intervention_history.append(history_entry)
        task.save(update_fields=['intervention_history'])
        
        return {
            "intervention_id": str(intervention.id),
            "intervention": intervention_data,
            "task": {
                "id": str(task.id),
                "title": task.title,
                "resistance_reason": task.resistance_reason,
            },
        }
    
    @staticmethod
    def record_intervention_feedback(intervention_id, was_helpful, user_started):
        """
        Record whether the intervention was effective
        """
        try:
            intervention = Intervention.objects.get(id=intervention_id)
            intervention.was_helpful = was_helpful
            intervention.user_started = user_started
            intervention.save()
            
            return True
        except Intervention.DoesNotExist:
            return False
    
    @staticmethod
    def get_intervention_effectiveness(user, resistance_reason=None):
        """
        Analyze which interventions work best for this user
        """
        interventions = Intervention.objects.filter(user=user)
        
        if resistance_reason:
            interventions = interventions.filter(resistance_reason=resistance_reason)
        
        total = interventions.count()
        helpful = interventions.filter(was_helpful=True).count()
        started = interventions.filter(user_started=True).count()
        
        if total == 0:
            return None
        
        return {
            "total_interventions": total,
            "helpful_count": helpful,
            "started_count": started,
            "helpfulness_rate": round((helpful / total) * 100, 1),
            "start_rate": round((started / total) * 100, 1),
        }
