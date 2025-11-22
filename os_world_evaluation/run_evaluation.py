import json
import time
from datetime import datetime
from desktop_env.desktop_env import DesktopEnv
from gpt_agent import GPT4oMiniAgent
from tasks import TASKS

def run_evaluation(api_key):
    """
        Main evaluation runner that executes all tasks sequentially.
        
        Orchestrates the complete evaluation pipeline:
        - Initializes VM environment and GPT-4o-mini agent
        - Iterates through all predefined tasks
        - Manages VM lifecycle (start/reset/close)
        - Collects and saves results after each task
        - Handles errors gracefully to continue evaluation
        
        Args:
            api_key (str): OpenAI API key for GPT-4o-mini access
            
        Returns:
            dict: Comprehensive results with success rates and task details
    """
    
    # Initialize agent and environment
    agent = GPT4oMiniAgent(api_key)
    env = DesktopEnv(
        provider_name="vmware",
        path_to_vm=None, 
        os_type="Ubuntu",
        action_space="pyautogui",
        headless=False
    )
    
    results = {
        "evaluation_date": datetime.now().isoformat(),
        "agent_model": "gpt-4o-mini",
        "total_tasks": len(TASKS),
        "tasks": []
    }
    
    try:
        # Run each task
        obs = env.reset()
        for i, task in enumerate(TASKS, 1):
            print(f"\n\n{'='*60}")
            print(f"TASK {i}/{len(TASKS)}: {task['id']} ({task['category']})")
            print(f"INSTRUCTION: {task['instruction']}")
            print(f"{'='*60}")

            if i == 1:
                # First task - reset with task config to properly start VM
                task_result = agent.run_task(task, env)
                initial_obs = task_result.get('final_observation')
            else:
                # Subsequent tasks - continue from previous state
                task_result = agent.run_task(task, env, initial_obs=initial_obs)
                initial_obs = task_result.get('final_observation', initial_obs)
            
            task_result = agent.run_task(task, env,initial_obs=obs)
            results["tasks"].append(task_result)
            
            # Save progress after each task
            with open('results/raw_results.json', "w") as f:
                json.dump(results, f, indent=2)
            
            print(f"Completed task {i}/{len(TASKS)}: {task['id']}")
            print(f"Result: {'SOLVED' if task_result['solved'] else 'FAILED'} in {task_result['steps_taken']} steps")
            
            # Reset agent state for next task
            agent.action_history = []
            agent.task_results = []
            
            # Longer pause between tasks to ensure clean state
            print("Preparing for next task...")
            time.sleep(5)
            
    except Exception as e:
        print(f"Evaluation interrupted by error: {e}")
    finally:
        env.close()
        print("All tasks completed! Environment closed.")
    
    return results
if __name__ == "__main__":
    api_key = "api-key"
    results = run_evaluation(api_key)
    
    from results_analyzer import generate_report
    generate_report(results)