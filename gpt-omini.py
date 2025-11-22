import openai
import json
import base64
import os
import time
from desktop_env.desktop_env import DesktopEnv

class GPT4oMiniAgent:
    def __init__(self, api_key):
        self.client = openai.OpenAI(api_key=api_key)
        self.model = "gpt-4o-mini"
        self.action_history = []

    def get_action(self, observation, task_instruction, step_count):
        prompt = self._construct_prompt(observation, task_instruction, step_count)
        
        resp = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=300,
            temperature=0.0,
        )
        raw = resp.choices[0].message.content
        
        cleaned_raw = raw.replace('```json', '').replace('```', '').strip()
        print(cleaned_raw)
        
        try:
            parsed = json.loads(cleaned_raw)
            action_code = parsed.get("action")
            reasoning = parsed.get("reasoning", "")
        except json.JSONDecodeError:
            action_code = cleaned_raw
            reasoning = "Failed to parse JSON"

        print(f"[Step {step_count}] Reasoning: {reasoning}")
        print(f"[Step {step_count}] Action: {action_code}")

        self.action_history.append({"reasoning": reasoning, "action": action_code})
        return action_code

    def _construct_prompt(self, observation, task_instruction, step_count):
        screenshot_b64 = None
        screenshot_path = observation.get("screenshot_path")
        if screenshot_path and os.path.exists(screenshot_path):
            os.makedirs("savedSS", exist_ok=True)
            
            timestamp = int(time.time())
            saved_image_path = f"savedSS/step_{step_count}_{timestamp}.png"
            
            try:
                import shutil
                shutil.copy2(screenshot_path, saved_image_path)
                print(f"Screenshot saved: {saved_image_path}")
                
                with open(screenshot_path, "rb") as f:
                    screenshot_b64 = base64.b64encode(f.read()).decode("utf-8")
                    
            except Exception as e:
                print(f"Error saving screenshot: {e}")
                saved_image_path = None

        ui_text = observation.get("ui_text", "")

        prompt = f"""
        TASK: {task_instruction}
        STEP: {step_count}
        PREVIOUS ACTIONS: {self.action_history[-3:] if self.action_history else 'None'}

        Choose ONE action from this list:
        1. OPEN_TERMINAL - pyautogui.hotkey('ctrl', 'alt', 't')
        2. TYPE_COMMAND - pyautogui.write("sudo snap install spotify")
        3. PRESS_ENTER - pyautogui.press('enter')
        4. OPEN_MENU - pyautogui.hotkey('super')
        5. SEARCH_APPS - pyautogui.write("software")
        6. CLICK_CENTER - pyautogui.click(960, 540)
        7. TYPE_PASSWORD - pyautogui.write("password")

        Return JSON:
        {{
        "reasoning": "Why choose this action now",
        "action": "pyautogui.command(parameters)"
        }}
        """
        if screenshot_b64:
            prompt += f"\nScreenshot: data:image/png;base64,{screenshot_b64}"

        return prompt

def run_spotify_installation():
    api_key = "api-key"    
    
    agent = GPT4oMiniAgent(api_key)

    
    spotify_task = {
        "id": "spotify-installation",
        "instruction": "Install Spotify using the terminal",
        "config": [
            {
                "type": "execute",
                "parameters": {
                    "command": [
                        "python",
                        "-c",
                        "import pyautogui; import time; pyautogui.hotkey('ctrl', 'alt', 't'); time.sleep(2);"
                    ]
                }
            }
        ],
        "evaluator": {
            "func": "check_include_exclude",
            "result": {
                "type": "vm_command_line",
                "command": "which spotify"
            },
            "expected": {
                "type": "rule", 
                "rules": {
                    "include": ["spotify"],
                    "exclude": ["not found"]
                }
            }
        }
    }

    print("Starting Spotify installation task...")
    env = DesktopEnv(
        provider_name="vmware",
        path_to_vm=None,
        os_type="Ubuntu",
        action_space="pyautogui",
        headless=False
    )
    
    obs = env.reset(task_config=spotify_task)
    print("Environment reset complete!")

    # Agent takes over from step 2 onwards
    max_steps = 6
    for step in range(0, max_steps):
        print(f"\n--- Step {step} ---")
        action_code = agent.get_action(obs, spotify_task["instruction"], step)
        obs, reward, done, info = env.step(action_code)
        print(f"Reward: {reward}, Done: {done}")
        
        if done:
            print("Spotify installed successfully!")
            break
            
        import time
        time.sleep(2)  # Wait between actions

    env.close()
    print("Task completed!")

if __name__ == "__main__":
    run_spotify_installation()