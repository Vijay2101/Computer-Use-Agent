import base64
import io
import pyautogui
from PIL import ImageGrab
from typing import TypedDict, List, Annotated 

from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages 
from langchain_openai import ChatOpenAI
from langchain_core.messages import AnyMessage, AIMessage, ToolMessage

from utils import extract_computer_call

from dotenv import load_dotenv
import os
import time
load_dotenv()

# --------------------
# State
# --------------------
class State(TypedDict):
    # Use add_messages to APPEND to history instead of overwriting it
    messages: Annotated[List[AnyMessage], add_messages] 

# --------------------
# Helpers
# --------------------
# def screenshot_base64():
#     img = ImageGrab.grab()
#     buf = io.BytesIO()
#     img.save(buf, format="PNG")
#     return base64.b64encode(buf.getvalue()).decode()

def screenshot_base64() -> str:
    """Capture screenshot and return as base64 encoded string."""
    screenshot = ImageGrab.grab()
    buffer = io.BytesIO()
    screenshot.save(buffer, format="PNG")
    buffer.seek(0)
    return base64.b64encode(buffer.read()).decode("utf-8")

# --------------------
# Node: call_model
# --------------------
MAX_STEPS = 20
def call_model(state: State):
    if len(state["messages"]) > MAX_STEPS:
        # Force the agent to stop if it's stuck in a loop
        return {"messages": [AIMessage(content="Maximum steps reached. Task terminated.")]}
    messages = state["messages"]
    
    # We don't need the "CRITICAL DIFFERENCE" block. 
    # LLMs are stateless; they always need the full context (or at least the 
    # immediate history of AI Call -> Tool Result) to function.
    
    # Optional: Logic to find previous_response_id if needed for your specific model flavor
    # previous_response_id = None
    # if len(messages) > 1 and messages[-2].type == "ai":
    #      previous_response_id = messages[-2].response_metadata.get("id")

    llm = ChatOpenAI(
        model="computer-use-preview", # Ensure this model name is supported by your endpoint
        model_kwargs={
            "truncation": "auto",
            # "previous_response_id": previous_response_id,
        },
    )

    tool = {
        "type": "computer_use_preview",
        "display_width": pyautogui.size()[0],
        "display_height": pyautogui.size()[1],
        "environment": "linux",
    }

    llm = llm.bind_tools([tool])

    # FIX: Always invoke with the full message history so the API sees:
    # 1. Human: "Move mouse..."
    # 2. AI: "Call tool..."
    # 3. Tool: "Here is the screenshot..."
    response = llm.invoke(messages)

    return {"messages": [response]}

# --------------------
# Node: take_computer_action
# --------------------
# --------------------
# Key Mapping
# --------------------
import time
import pyautogui
from langchain_core.messages import ToolMessage

# Map keys to PyAutoGUI names
CUA_KEY_TO_PYAUTOGUI_KEY = {
    "/": "/", "\\": "\\", 
    "arrowdown": "down", "arrowleft": "left", "arrowright": "right", "arrowup": "up",
    "backspace": "backspace", 
    "delete": "delete",
    "enter": "enter", "return": "enter",
    "page_down": "pagedown", "pagedown": "pagedown",
    "page_up": "pageup", "pageup": "pageup",
    "cmd": "win", "command": "win", "win": "win",
    "alt": "alt", "option": "alt",
    "ctrl": "ctrl", "control": "ctrl",
    "space": "space",
}
current_logger = None
def take_computer_action(state: State):
    # 1. Get the last AI message
    ai_msg = state["messages"][-1]
    call = extract_computer_call(ai_msg)

    if not call:
        return {"messages": []}

    # 1. EXTRACT SAFETY CHECKS
    # The API requires us to send these back exactly as received
    pending_safety_checks = call.get("pending_safety_checks", [])

    action = call.get("action", {})
    t = action.get("type")
    x, y = action.get("x"), action.get("y")
    
    # Extract call_id for the ToolMessage response
    call_id = call.get("call_id")

    try:
        if t == "click":
            pyautogui.click(x, y, button=action.get("button", "left"))
        elif t == "double_click":
            pyautogui.doubleClick(x, y)
        elif t == "move":
            pyautogui.moveTo(x, y)
        elif t == "drag":
            path = action.get("path", [])
            if len(path) >= 2:
                pyautogui.moveTo(path[0].get("x"), path[0].get("y"))
                pyautogui.dragTo(path[-1].get("x"), path[-1].get("y"), duration=0.5)
        elif t == "keypress":
            keys = action.get("keys", [])
            mapped_keys = [CUA_KEY_TO_PYAUTOGUI_KEY.get(k.lower().replace(" ", ""), k.lower()) for k in keys]
            
            if len(mapped_keys) > 1:
                # Handle combinations like ['ctrl', 'a']
                pyautogui.hotkey(*mapped_keys)
            else:
                # Handle single keys
                pyautogui.press(mapped_keys[0])
        elif t == "type":
            pyautogui.typewrite(action.get("text", ""), interval=0.05)
        elif t == "scroll":
            # 1. Move to the location
            pyautogui.moveTo(x, y)
            
            # 2. Focus the window (crucial for Linux browsers)
            pyautogui.click()
            time.sleep(0.1)
            
            # 3. Handle Direction Inversion
            # OpenAI positive = Down, PyAutoGUI negative = Down
            scroll_y = action.get("scroll_y", 0)
            
            # We invert the value so that 'positive' from the LLM 
            # actually moves the page down.
            pyautogui_amount = -scroll_y 
            
            print(f"[SCROLL DEBUG] Model sent {scroll_y}, PyAutoGUI using {pyautogui_amount}")
            if scroll_y > 0:
                pyautogui.scroll(-5)
            elif scroll_y < 0:
                pyautogui.scroll(5)
            
            # 4. Give the browser a moment to animate the scroll
            time.sleep(0.8)
        elif t == "wait":
            time.sleep(2)
        elif t == "screenshot":
            pass

        # Allow OS animation time before capturing the result
        time.sleep(0.5)

    except Exception as e:
        print(f"[ERROR] PyAutoGUI failed: {e}")

    # 2. CAPTURE SCREENSHOT
    img_b64 = screenshot_base64()

    # 3. 🔑 CONSTRUCT ADDITIONAL KWARGS WITH SAFETY ACKNOWLEDGMENT
    additional_kwargs = {
        "type": "computer_call_output",
    }
    
    # If the model sent safety checks, we MUST send them back
    if pending_safety_checks:
        additional_kwargs["pending_safety_checks"] = pending_safety_checks

    tool_message = ToolMessage(
        tool_call_id=call["call_id"],
        content=[
            {
                "type": "input_image",
                "image_url": f"data:image/png;base64,{img_b64}",
            }
        ],
        additional_kwargs=additional_kwargs,
    )
    # --- LOGGING START ---
    if current_logger:
        step_idx = len(state["messages"])
        current_logger.log_step(step_idx, call.get("action"), img_b64, ai_msg.content)
    # --- LOGGING END ---

    return {"messages": [tool_message]}
# --------------------
# Routing
# --------------------
def route_after_model(state: State):
    msg = state["messages"][-1]
    print(f"DEBUG: AI Message content: {msg.content}")
    print(f"DEBUG: AI Message tool_calls: {getattr(msg, 'tool_calls', 'None')}")
    # ... rest of your code
    call = extract_computer_call(msg)
    return "take_computer_action" if call else END

# --------------------
# Graph
# --------------------
graph = StateGraph(State)

graph.add_node("call_model", call_model)
graph.add_node("take_computer_action", take_computer_action)

graph.add_edge(START, "call_model")
graph.add_conditional_edges("call_model", route_after_model)
graph.add_edge("take_computer_action", "call_model")

app = graph.compile()