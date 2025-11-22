import openai
import json
import base64
import os
import tempfile
import time
from PIL import Image

class GPT4oMiniAgent:
    def __init__(self, api_key):
        self.client = openai.OpenAI(api_key=api_key)
        self.model = "gpt-4o-mini"
        self.action_history = []
        self.task_results = []

    def run_task(self, task_config, env,initial_obs=None, max_steps=15):
        """
        Executes a single OSWorld task from start to completion.
        
        Manages the task execution loop:
        - Resets VM to clean state for the task
        - Runs step-by-step interaction with the desktop
        - Gets actions from LLM based on current screen state
        - Executes actions via pyautogui in the VM
        - Tracks progress until task completion or step limit
        
        Args:
            task_config (dict): Task definition with ID, instruction, evaluator
            env (DesktopEnv): OSWorld virtual machine environment
            max_steps (int): Maximum actions allowed before task failure
            
        Returns:
            dict: Task results including success status and step history
        """
        task_id = task_config["id"]
        category = task_config["category"]
        instruction = task_config["instruction"]
        
        print(f"\n{'='*50}")
        print(f"Starting Task: {task_id} ({category})")
        print(f"Instruction: {instruction}")
        print(f"{'='*50}")
        
        self.action_history = []
        
        if initial_obs is None:
            obs = env.reset(task_config=task_config)
        else:
            obs = initial_obs
            print("Continuing from previous state...")
        
        for step in range(1, max_steps + 1):
            print(f"\n--- Step {step} ---")
            
            action_code = self.get_action(obs, instruction, step)
            print(f"Executing: {action_code}")
            
            obs, reward, done, info = env.step(action_code)
            print(f"Reward: {reward}, Done: {done}")
            
            self.action_history.append({
                "step": step,
                "action": action_code,
                "reward": reward,
                "done": done
            })
            
            if done:
                print(f"Task completed successfully in {step} steps!")
                break
                
            if step == max_steps:
                print(f"Task failed - reached maximum steps ({max_steps})")
                
            import time
            time.sleep(2)  
        
        return {
            "task_id": task_id,
            "category": category,
            "solved": done,
            "steps_taken": step,
            "total_steps": len(self.action_history),
            "final_reward": reward,
            "action_history": self.action_history.copy()
        }

    def get_action(self, observation, task_instruction, step_count):
        """
        Gets the next action from GPT-4o-mini based on current screen state.
        
        Implements the core agent reasoning:
        - Captures current desktop screenshot manually
        - Constructs multimodal prompt with task context
        - Sends screenshot + text to GPT-4o-mini for analysis
        - Parses JSON response into executable action
        - Handles API errors and parsing failures gracefully
        
        Args:
            observation (dict): OSWorld observation with UI text
            task_instruction (str): Current task description
            step_count (int): Current step number for context
            
        Returns:
            str: Executable pyautogui code for the next action
        """
        screenshot_b64 = None
        saved_image_path = None
        
        try:
            import pyautogui
            # Capture screenshot
            screenshot = pyautogui.screenshot()
            
            # Save to saved_screenshots folder for analysis
            os.makedirs("saved_screenshots", exist_ok=True)
            timestamp = int(time.time())
            saved_image_path = f"saved_screenshots/step_{step_count}_{timestamp}.png"
            screenshot.save(saved_image_path)
            print(f"📸 Screenshot saved: {saved_image_path}")
            
            # Convert to base64 for OpenAI
            from io import BytesIO
            buffer = BytesIO()
            screenshot.save(buffer, format="PNG")
            screenshot_b64 = base64.b64encode(buffer.getvalue()).decode("utf-8")
            
            print(f"Screenshot captured and encoded: {len(screenshot_b64)} chars")
            
        except Exception as e:
            print(f"Failed to capture screenshot: {e}")
            screenshot_b64 = None

        # Get UI text from observation (this should exist)
        ui_text = observation.get("ui_text", "")
        print(f"UI text from observation: {ui_text}")
        
        # Continue with your existing prompt construction
        prompt = self._construct_prompt(observation, task_instruction, step_count, ui_text)
        #prompt, screenshot_b64 = self._construct_prompt(observation, task_instruction, step_count)
        
        messages = [{"role": "user", "content": [{"type": "text", "text": prompt}]}]
        
        if screenshot_b64:
            messages[0]["content"].append({
                "type": "image_url", 
                "image_url": {"url": f"data:image/png;base64,{screenshot_b64}"}
            })
            print("Screenshot included ")
        else:
            print("No Screenshot included agent is blind")
        
        print(f"Sending prompt to LLM...")
        
        try:
            resp = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=800,  # Increased for detailed reasoning
                temperature=0.0,
            )
            raw = resp.choices[0].message.content
            
            # Enhanced cleaning
            cleaned_raw = raw.replace('```json', '').replace('```', '').strip()
            cleaned_raw = '\n'.join([line for line in cleaned_raw.split('\n') if not line.strip().startswith('//')])
            
            print(f"Raw LLM response: {cleaned_raw}")
            
            # Default values
            observation = "No observation provided"
            reasoning = "No reasoning provided"
            action_type = "keyboard"
            parameters = {"keys": ["enter"]}
            
            try:
                parsed = json.loads(cleaned_raw)
                observation = parsed.get("observation", "No observation")
                reasoning = parsed.get("reasoning", "No reasoning")
                action_type = parsed.get("action_type", "keyboard")
                parameters = parsed.get("parameters", {"keys": ["enter"]})
                
                action_code = self._format_osworld_action(action_type, parameters)
                
            except json.JSONDecodeError as e:
                print(f"JSON parse error: {e}")
                observation = f"JSON parse failed: {e}"
                reasoning = "Using fallback action"
                action_code = "pyautogui.press('enter')"
            
            print(f"[Step {step_count}] Observation: {observation}")
            print(f"[Step {step_count}] Reasoning: {reasoning}")
            print(f"[Step {step_count}] Action Type: {action_type}")
            print(f"[Step {step_count}] Parameters: {parameters}")
            print(f"[Step {step_count}] Executable Code: {action_code}")

            self.action_history.append({
                "observation": observation,
                "reasoning": reasoning,
                "action_type": action_type,
                "parameters": parameters,
                "executable_code": action_code
            })
            return action_code
            
        except Exception as e:
            print(f"Error in get_action: {e}")
            return "pyautogui.press('enter')"

    def _construct_prompt(self, observation, task_instruction, step_count, ui_text=""):
        
        """
        Builds multimodal prompt for GPT-4o-mini with task context.
        
        Creates comprehensive prompt that enables human-like reasoning:
        - Provides task instruction and current step context
        - Includes previous action history for continuity
        - Guides LLM to observe screenshot before acting
        - Suggests common Ubuntu desktop interaction patterns
        - Enforces structured JSON response format
        
        Args:
            observation (dict): Contains UI text from current screen
            task_instruction (str): Description of what needs to be accomplished
            step_count (int): Current step in the task sequence
            
        Returns:
            str: Formatted prompt text for LLM consumption
        """
        recent_actions = self.action_history[-3:] if self.action_history else []

        prompt = f"""
        # TASK: {task_instruction}
        # STEP: {step_count}
        # PREVIOUS ACTIONS: {recent_actions}
        # UI TEXT: {ui_text}

        You are a human computer user. Think and act like a real person would.

        **STRATEGY: Use Terminal First When Possible**
        - Terminal works for: installations, file operations, opening apps
        - Fastest: Ctrl+Alt+T

        **For this task: {task_instruction}**

        Look at screenshot and answer:
        1. Is terminal already open?
        2. If not, open terminal first (Ctrl+Alt+T)
        3. Then run appropriate commands

        **TERMINAL COMMANDS FOR COMMON TASKS:**
        - Install Spotify: sudo snap install spotify
        - Open Firefox: firefox
        - Open Calculator: gnome-calculator  
        - Open System Monitor: gnome-system-monitor
        - Take screenshot: gnome-screenshot
        - Create file: touch filename.txt
        - Edit file: nano filename.txt

        ## CRITICAL: MOST TASKS REQUIRE OPENING APPLICATIONS FIRST
        - If the task needs an app that's not open: OPEN IT FIRST
        - Common ways to open applications:
        - Open a terminal and type the command to the application
        - Use terminal for command-line apps
        - Use right-click menus for file operations

        ## HOW TO OPEN DIFFERENT APPLICATIONS:

        ### For BROWSER tasks (Firefox):
        - Use terminal to open the firefox and search 
        - If not found: Press Super → type "firefox" → press Enter

        ### For TERMINAL tasks (installations, commands):
        - Use Ctrl+Alt+T shortcut (fastest)
        - Or search for "terminal" in application menu

        ### For FILE MANAGER tasks (create files, organize):
        - Look for "Files" icon on dock
        - Or right-click desktop for context menu

        ### For SYSTEM TOOLS (calculator, system info, screenshot):
        - Press Super key → type app name → press Enter
        - Calculator: search "calculator"
        - System info: search "system monitor" 
        - Screenshot: search "screenshot" or use Print Screen key

        ### For SETTINGS (change wallpaper):
        - Right-click desktop → "Change Background"
        - Or search "settings" in application menu

        ## CURRENT ANALYSIS:
        1. What do I see on screen right now?
        2. What application do I need for this task?
        3. Is that application already open?
        4. If not, what's the fastest way to open it?

        ## AVAILABLE ACTIONS:
        - mouse_click: Click {{"x": number, "y": number}}
        - keyboard: Type {{"text": "string"}} or press {{"keys": ["key"]}}
        - hotkey: Shortcut {{"keys": ["ctrl", "alt", "t"]}}
        - right_click: Right-click {{"x": number, "y": number}}
        - wait: Wait {{"seconds": number}}

        Return JSON:
        {{
        "observation": "Brief: What's on screen? What apps are open?",
        "human_reasoning": "What app do I need? How do I open it? What's the first step?",
        "action_type": "mouse_click|keyboard|hotkey|right_click|wait",
        "parameters": {{...}}
        }}

        
        """
        return prompt
        

    def _format_osworld_action(self, action_type, parameters):
        """
        Converts structured action description to executable pyautogui code.
        
        Translates LLM's JSON response into actual desktop interactions:
        - Maps action types (click, keyboard, hotkey) to pyautogui commands
        - Handles coordinate-based mouse interactions
        - Converts key sequences to keyboard shortcuts
        - Automatically adds Enter key for command execution
        - Provides fallback actions for error recovery
        
        Args:
            action_type (str): Type of action (mouse_click, keyboard, hotkey, etc.)
            parameters (dict): Action-specific parameters (coordinates, keys, text)
            
        Returns:
            str: Executable Python code string for OSWorld environment
        """
        if not action_type or not parameters:
            return "pyautogui.press('enter')"
        
        try:
            if action_type == "mouse_click":
                x = parameters.get('x', 960)
                y = parameters.get('y', 540)
                return f"pyautogui.click({x}, {y})"
            
            elif action_type == "right_click":
                x = parameters.get('x', 960)
                y = parameters.get('y', 540)
                return f"pyautogui.rightClick({x}, {y})"
            
            elif action_type == "keyboard":
                if "text" in parameters:
                    text = parameters['text'].replace("'", "\\'")
                    # AUTO-ADD ENTER for commands that need execution
                    if text in ["firefox", "sudo snap install spotify", "gnome-calculator", 
                            "gnome-system-monitor", "gnome-screenshot", "spotify"]:
                        return f"pyautogui.write('{text}'); time.sleep(0.5); pyautogui.press('enter')"
                    else:
                        return f"pyautogui.write('{text}')"
                elif "keys" in parameters:
                    keys = parameters["keys"]
                    if len(keys) == 1:
                        return f"pyautogui.press('{keys[0]}')"
                    else:
                        key_str = ', '.join([f"'{k}'" for k in keys])
                        return f"pyautogui.hotkey({key_str})"
            
            elif action_type == "hotkey":
                keys = parameters.get("keys", [])
                key_str = ', '.join([f"'{k}'" for k in keys])
                return f"pyautogui.hotkey({key_str})"
            
            elif action_type == "wait":
                seconds = parameters.get('seconds', 2)
                return f"time.sleep({seconds})"
            
            else:
                return "pyautogui.press('enter')"
                
        except Exception as e:
            print(f"Error formatting action: {e}")
            return "pyautogui.press('enter')"