import os
import json
import base64
from datetime import datetime

def extract_computer_call(ai_msg):
    if not ai_msg.content:
        return None

    for item in ai_msg.content:
        if isinstance(item, dict) and item.get("type") == "computer_call":
            return item
    return None


class CUALogger:
    def __init__(self, task_name: str):
        # Create a folder name based on task and timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.log_dir = f"logs/{task_name.replace(' ', '_')[:20]}_{timestamp}"
        os.makedirs(self.log_dir, exist_ok=True)
        self.trace_file = os.path.join(self.log_dir, "trace.jsonl")

    def log_step(self, step_idx: int, action: dict, screenshot_b64: str, ai_msg: str):
        # Save the screenshot
        img_path = f"step_{step_idx}.png"
        with open(os.path.join(self.log_dir, img_path), "wb") as f:
            f.write(base64.b64decode(screenshot_b64))

        # Append the data to the JSONL trace
        entry = {
            "step": step_idx,
            "timestamp": datetime.now().isoformat(),
            "action": action,
            "screenshot": img_path,
            "ai_response": ai_msg
        }
        with open(self.trace_file, "a") as f:
            f.write(json.dumps(entry) + "\n")

    def finalize_eval(self, success: bool, notes: str):
        summary = {
            "final_success": success,
            "evaluation_notes": notes,
            "end_time": datetime.now().isoformat()
        }
        with open(os.path.join(self.log_dir, "eval_summary.json"), "w") as f:
            json.dump(summary, f, indent=4)