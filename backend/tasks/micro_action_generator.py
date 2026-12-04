"""
Micro-Action Generator
AI-powered system to break tasks into 3-5 tiny, manageable steps
"""

import os
import json
import httpx
import logging

logger = logging.getLogger(__name__)

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_MODEL = "llama-3.3-70b-versatile"

MICRO_ACTION_PROMPT = """You are a productivity coach helping someone break down tasks into tiny, actionable steps.

Task: {task_title}
Category: {category}
Difficulty: {difficulty}/5

Break this task into 3-5 micro-actions. Each micro-action should be:
- Extremely small and easy to start (2-5 minutes max)
- Concrete and actionable (not vague)
- Progressive (builds toward completing the task)
- Low intimidation (removes psychological barrier)

Reply with JSON only in this format:
{{
  "micro_actions": [
    "Action 1 - very specific and tiny",
    "Action 2 - builds on previous",
    "Action 3 - continues progress",
    "Action 4 - optional fourth step",
    "Action 5 - optional completion step"
  ],
  "tiny_commitment": "A 2-minute version of the first action"
}}

Examples:
Task: "Complete Java assignment"
{{
  "micro_actions": [
    "Open the assignment document and read the first question",
    "Write down what the question is asking in simple words",
    "Look up one example related to the topic",
    "Write the basic structure/outline of your answer",
    "Attempt the first part of the solution"
  ],
  "tiny_commitment": "Just open the assignment file and read the first line"
}}

Task: "Study for DBMS exam"
{{
  "micro_actions": [
    "Open your DBMS notes and read the first page",
    "Write down 3 key concepts from that page",
    "Create one simple example for the first concept",
    "Quiz yourself on those 3 concepts",
    "Review your answers and identify what to study next"
  ],
  "tiny_commitment": "Open your notes and read just the first paragraph"
}}

Now generate micro-actions for the given task.
"""


class MicroActionGenerator:
    """Generate micro-actions using AI or templates"""
    
    @staticmethod
    def generate_with_ai(task):
        """
        Use Groq AI to generate personalized micro-actions
        """
        api_key = os.environ.get("GROQ_API_KEY", "")
        if not api_key:
            logger.warning("GROQ_API_KEY not set, using template fallback")
            return MicroActionGenerator._generate_template(task)
        
        prompt = MICRO_ACTION_PROMPT.format(
            task_title=task.title,
            category=task.category or "general",
            difficulty=task.difficulty or task.complexity
        )
        
        try:
            response = httpx.post(
                GROQ_URL,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": os.environ.get("GROQ_MODEL", DEFAULT_MODEL),
                    "temperature": 0.3,
                    "response_format": {"type": "json_object"},
                    "messages": [
                        {"role": "user", "content": prompt},
                    ],
                },
                timeout=30.0,
            )
            
            if response.status_code != 200:
                logger.warning(f"Groq API error {response.status_code}")
                return MicroActionGenerator._generate_template(task)
            
            result = json.loads(response.json()["choices"][0]["message"]["content"])
            
            return {
                "micro_actions": result.get("micro_actions", []),
                "tiny_commitment": result.get("tiny_commitment", ""),
                "generated_by": "ai",
            }
            
        except Exception as e:
            logger.exception("Micro-action AI generation failed")
            return MicroActionGenerator._generate_template(task)
    
    @staticmethod
    def _generate_template(task):
        """
        Fallback template-based micro-actions
        """
        # Generic templates based on category
        templates = {
            "academic": [
                f"Open the materials/files for '{task.title}'",
                "Read the requirements or first question",
                "Write down what you understand so far",
                "Identify one specific thing you can do in 5 minutes",
                "Complete that one small part",
            ],
            "fitness": [
                "Put on your workout clothes",
                "Do 5 minutes of warm-up stretches",
                "Start with the easiest exercise first",
                "Complete just 10 reps or 5 minutes",
                "Cool down and record what you did",
            ],
            "project": [
                f"Open your workspace/IDE for '{task.title}'",
                "Review what you worked on last time",
                "Pick the smallest next feature or fix",
                "Work on it for 10 minutes",
                "Commit/save your progress",
            ],
            "career": [
                f"Open a document and write the title: '{task.title}'",
                "Spend 2 minutes brainstorming what needs to be done",
                "List 3 resources or people who could help",
                "Take one small action from your list",
                "Schedule the next step",
            ],
            "personal": [
                "Set a 5-minute timer",
                "Start with the easiest part of this task",
                "Focus only on that one thing",
                "Complete it without judging the quality",
                "Decide if you want to continue or stop",
            ],
            "everyday": [
                f"Gather everything needed for '{task.title}'",
                "Start with the fastest/easiest part",
                "Do just that one part",
                "Take a 2-minute break",
                "Finish the rest if you have momentum",
            ],
        }
        
        category = task.category or "personal"
        actions = templates.get(category, templates["personal"])
        
        return {
            "micro_actions": actions,
            "tiny_commitment": actions[0] if actions else "Just start with 2 minutes of work",
            "generated_by": "template",
        }
    
    @staticmethod
    def create_2_minute_action(task):
        """
        Generate an ultra-tiny 2-minute commitment action
        """
        tiny_actions = {
            "academic": f"Open '{task.title}' and read the first sentence",
            "fitness": "Put on your workout clothes and do 3 stretches",
            "project": f"Open your IDE and look at the '{task.title}' file",
            "career": "Open a blank document and write down one goal",
            "personal": "Set a 2-minute timer and start with anything",
            "everyday": "Grab the first item you need and place it ready",
        }
        
        category = task.category or "personal"
        return tiny_actions.get(category, "Start with just 2 minutes of work")
    
    @staticmethod
    def suggest_first_step(task):
        """
        Suggest the absolute first micro-step
        """
        suggestions = {
            "academic": [
                f"Open the file/document for {task.title}",
                "Read the first paragraph or question",
                "Write 'What is this asking?' at the top of a page",
            ],
            "fitness": [
                "Put your workout clothes next to you",
                "Do 5 jumping jacks right now",
                "Set a 5-minute workout timer",
            ],
            "project": [
                f"Open your project folder for {task.title}",
                "Look at the last thing you worked on",
                "Create a new branch or file",
            ],
            "career": [
                "Open your laptop and create a new document",
                "Write the task title at the top",
                "List 3 things you already know about this",
            ],
            "personal": [
                "Set a 5-minute timer right now",
                "Stand up and walk to the place where you'll do this",
                "Gather one tool or item you'll need",
            ],
            "everyday": [
                "Stand up and walk toward the task",
                "Pick up one item related to this task",
                "Set a 10-minute timer",
            ],
        }
        
        category = task.category or "personal"
        return suggestions.get(category, suggestions["personal"])
