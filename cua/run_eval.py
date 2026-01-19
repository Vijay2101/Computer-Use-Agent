import graph
from utils import CUALogger, extract_computer_call  
import json
import os
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage
from datetime import datetime
import base64
import time
from dotenv import load_dotenv
import os
import pyautogui

load_dotenv()

# 1. Define your 10 Tasks
TASKS = [
    # {"id": "T1", "goal": "Search for 'Python' on Wikipedia"},
    # {"id": "T2", "goal": "In chrome and calculate 999/3."},
    # {"id": "T3", "goal": "search for 'latest tech news' and click on the first article."},
    # {"id": "T4", "goal": "Go to YouTube and search for 'cute cat videos', then play the first video."},
    {"id": "T5", "goal": "Open a new browser tab and search Future AGI website and open home page."},
    # {"id": "T6", "goal": "Find the weather forecast for New York City for today."},
    # {"id": "T7", "goal": "go to chatgpt and login using google and start a new chat about CUA models"},
    # {"id": "T8", "goal": "Search for 'top 10 movies of 2024' and click on the first link."},
    # {"id": "T9", "goal": "Find the latest stock price for Apple Inc. and note it down."},
    # {"id": "T10", "goal": "go to gmail and compose a new email to kumarvijay2003.vk@gmail.com with subject 'Test Email'"},
]

def automated_judge(goal, screenshot_path):
    """Uses Vision LLM to verify success without human input."""
    judge = ChatOpenAI(model="gpt-4o", temperature=0.2)
    
    with open(screenshot_path, "rb") as f:
        img_base64 = base64.b64encode(f.read()).decode("utf-8")

    prompt = f"""Task: {goal}
    
    You are an expert auditor. Look at the screenshot and decide if the user's intent was met.
    
    Rubric:
    - If the goal was to 'search and click', is the correct website visible? If the page does not match exactly, check if the query ask for specific page or click any link after search.
    - If the page can be considered correct even if not exact (like search results)
    - If the goal was 'calculate', is the correct number visible?
    - If the goal was 'YouTube', is the video player visible?
    - Ignore minor UI artifacts like cookie banners or pop-ups unless they completely blocked the task.Return ONLY 'YES' or 'NO' followed by a brief reason."
    """
    response = judge.invoke([
        HumanMessage(content=[
            {"type": "text", "text": prompt},
            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{img_base64}"}}
        ])
    ])
    return response.content

def print_summary_table(results):
    """Prints a clean, formatted table of evaluation results."""
    print("\n" + "="*90)
    print(f"{'ID':<5} | {'Success':<8} | {'Steps':<6} | {'Goal':<30} | {'Judge Reason'}")
    print("-" * 90)
    for res in results:
        # Truncate strings for table neatness
        goal = (res['goal'][:27] + '..') if len(res['goal']) > 30 else res['goal']
        reason = res.get('judge_raw_output', 'N/A').replace('\n', ' ')[:40]
        
        success_icon = "✅" if res['success'] else "❌"
        print(f"{res['task_id']:<5} | {success_icon:<8} | {res['total_steps']:<6} | {goal:<30} | {reason}")
    print("="*90 + "\n")

def capture_judge_screenshot(log_dir):
    """Captures a clean final screenshot for the judge."""
    # Ensure the directory exists
    os.makedirs(log_dir, exist_ok=True)
    
    # Define filename
    filename = os.path.join(log_dir, "judge_final_state.png")
    
    # Take the screenshot
    screenshot = pyautogui.screenshot()
    screenshot.save(filename)
    return filename

def run_auto_eval():
    results_summary = []

    for t in TASKS:
        print(f"\n--- Running {t['id']}: {t['goal']} ---")
        logger = CUALogger(t['id'])
        graph.current_logger = logger 

        # 1. Execute the Agent
        inputs = {
            "messages": [
                {
                    "role": "system",
                    "content": """You are an autonomous computer control agent. 
                    1. Perform tasks end-to-end without asking for permission between steps.
                    2. If you see the result you are looking for (like a search result), proceed to click it immediately.
                    3. Do not ask 'Should I proceed?'; simply proceed until the user's goal is fully met.
                    4. Stop when the user's request is fully satisfied.""",
                },
                HumanMessage(
                    content=t['goal']
                )

            ]
        }
        final_state = graph.app.invoke(inputs, config={"recursion_limit": 25})
        
        # 2. WAIT FOR UI TO SETTLE
        print("Waiting 5 seconds for UI to settle for the judge...")
        time.sleep(5)

        # 3. TAKE A FRESH SCREENSHOT FOR THE JUDGE
        print(f"Capturing final screen for {t['id']}...")
        final_eval_img = capture_judge_screenshot(logger.log_dir)

        # 4. Automatic Judging
        print(f"⚖️ Judging {t['id']}...")
        judge_output = automated_judge(t['goal'], final_eval_img)
        success = "YES" in judge_output.upper()

        # 5. Store Eval Result
        eval_data = {
            "task_id": t['id'],
            "goal": t['goal'],
            "success": success,
            "judge_raw_output": judge_output,
            "total_steps": len(final_state["messages"]),
            "timestamp": datetime.now().isoformat(),
            "final_screenshot": final_eval_img
        }
        
        verdict_path = os.path.join(logger.log_dir, "evaluation_verdict.json")
        with open(verdict_path, "w") as f:
            json.dump(eval_data, f, indent=4)

        results_summary.append(eval_data)

    # 6. Final Report
    print_summary_table(results_summary)

if __name__ == "__main__":
    run_auto_eval()