from langchain_core.messages import HumanMessage
from graph import app

inputs = {
    "messages": [
        {
            "role": "system",
            "content": """You are an autonomous computer control agent. 
            1. Perform tasks end-to-end without asking for permission between steps.
            2. For Browser based tasks, always open a new tab to perform it leave the previous tabs, use ctrl+N for new tab.
            3. If you see the result you are looking for (like a search result), proceed to click it immediately.
            4. Do not ask 'Should I proceed?'; simply proceed until the user's goal is fully met.
            5. Stop when the user's request is fully satisfied.""",
        },
        HumanMessage(
            content="Open a new browser tab, search for 'best programming languages in 2024', and click on the first link that appears in the search results."
        )

    ]
}

for update in app.stream(inputs, stream_mode="updates"):
    for node, output in update.items():
        print(f"\nNODE: {node}")
