
from typing import TypedDict

from langgraph.graph import StateGraph, START, END


# 1. Define the graph state.
class AgentState(TypedDict):
    question: str
    status: str
    response: str


# 2. Node 1: Receive the question.
def receive_question(state: AgentState) -> dict:
    question = state["question"].strip()

    if not question:
        raise ValueError("Question cannot be empty.")

    print("Node 1: Question received.")

    return {
        "question": question,
        "status": "received",
    }


# 3. Node 2: Prepare a response.
def prepare_response(state: AgentState) -> dict:
    print("Node 2: Preparing response.")

    return {
        "response": (
            f"Your question was received: {state['question']}"
        ),
        "status": "completed",
    }


# 4. Build the LangGraph workflow.
workflow = StateGraph(AgentState)

workflow.add_node("receive_question", receive_question)
workflow.add_node("prepare_response", prepare_response)

workflow.add_edge(START, "receive_question")
workflow.add_edge("receive_question", "prepare_response")
workflow.add_edge("prepare_response", END)

# 5. Compile the graph.
agent_graph = workflow.compile()


# 6. Reusable execution function.
def run_basic_agent(question: str) -> dict:
    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    initial_state = {
        "question": question,
        "status": "pending",
        "response": "",
    }

    return agent_graph.invoke(initial_state)
