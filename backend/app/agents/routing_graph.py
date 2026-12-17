
import sqlite3
from pathlib import Path

from typing import TypedDict, Literal

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import StateGraph, START, END
from sympy import limit

from app.services.query_router import classify_query
from app.services.llm import generate_response
from app.agents.corrective_rag_graph import run_corrective_rag


CHECKPOINT_DB = (
    Path(__file__).resolve().parents[1]
    / "storage"
    / "conversation_memory.db"
)

connection = sqlite3.connect(
    CHECKPOINT_DB,
    check_same_thread=False,
)

memory = SqliteSaver(connection)


class RoutingState(TypedDict):
    question: str
    standalone_question: str
    conversation_history: list[dict]
    route: str
    message: str
    rag_result: dict | None
    general_result: str | None
    retrieval_limit: int

    # Trusted security context
    user_id: int
    department_id: int | None
    is_admin: bool


# 1. Classify question
def classify_query_node(state: RoutingState) -> dict:
    question = state["standalone_question"].strip()

    if not question:
        raise ValueError("Question cannot be empty.")

    route = classify_query(question)

    print(f"Query classified as: {route}")

    return {"route": route}


# 2. Rewrite follow-up question
def rewrite_followup_node(state: RoutingState) -> dict:
    history = state.get("conversation_history", [])
    question = state["question"].strip()

    if not history:
        standalone_question = question

    else:
        history_text = "\n".join(
            f"{item['role']}: {item['content']}"
            for item in history[-6:]
        )

        prompt = f"""
You are a conversation-aware search assistant.

Rewrite the latest user question into a clear,
standalone question using conversation history.

Conversation History:
{history_text}

Latest User Question:
{question}

Rules:
- Resolve references such as "it", "they", and "that".
- Preserve the original meaning.
- Do not answer the question.
- Do not invent information.
- Return only the standalone question.
"""

        try:
            standalone_question = generate_response(prompt).strip()
            standalone_question = (
                standalone_question.strip('"').strip("'")
            )

            if (
                not standalone_question
                or len(standalone_question) > 500
            ):
                standalone_question = question

        except RuntimeError:
            standalone_question = question

    print("Original question:", question)
    print("Standalone question:", standalone_question)

    return {
        "standalone_question": standalone_question,
        "message": "",
        "rag_result": None,
        "general_result": None,
    }


# 3. Select route
def select_route(
    state: RoutingState,
) -> Literal[
    "document_search",
    "general_query",
    "unsupported",
]:
    return state["route"]


# 4. Secure document search
def document_search_node(state: RoutingState) -> dict:
    print("Document Search Agent: Starting Corrective RAG.")

    # Never allow non-admin users without a department.
    if not state["is_admin"] and (
        state["department_id"] is None
        or state["department_id"] <= 0
    ):
        raise PermissionError(
            "You must be assigned to a department "
            "to use document search."
        )

    result = run_corrective_rag(
        question=state["standalone_question"],
        department_id=state["department_id"],
        is_admin=state["is_admin"],
        limit=state["retrieval_limit"],
)

    print("Corrective RAG status:", result["status"])
    print("Retrieval attempts:", result["retrieval_attempts"])
    print("Relevant chunks:", result["relevant_chunks"])

    return {
        "message": "Corrective document search completed.",
        "rag_result": result,
    }


# 5. General query agent
def general_query_node(state: RoutingState) -> dict:
    print("General Query Agent: Generating response.")

    prompt = f"""
You are a helpful AI assistant.

Answer the user's general knowledge question clearly
and accurately.

Rules:
- Use simple and understandable language.
- Keep the answer focused on the question.
- Do not invent facts.
- Use examples when helpful.

User Question:
{state['standalone_question']}

Answer:
"""

    answer = generate_response(prompt)

    return {
        "message": "General query completed.",
        "general_result": answer,
    }


# 6. Unsupported query
def unsupported_node(state: RoutingState) -> dict:
    print("Unsupported Query Node: Selected.")

    return {
        "message": "This question is unsupported or unclear.",
    }


# 7. Save conversation
def save_conversation_node(state: RoutingState) -> dict:
    history = list(state.get("conversation_history", []))

    if state.get("rag_result"):
        assistant_answer = state["rag_result"].get(
            "answer",
            "No answer generated.",
        )

    elif state.get("general_result"):
        assistant_answer = state["general_result"]

    else:
        assistant_answer = state.get(
            "message",
            "Unsupported question.",
        )

    history.append({
        "role": "user",
        "content": state["question"],
    })

    history.append({
        "role": "assistant",
        "content": assistant_answer,
    })

    history = history[-10:]

    print("Conversation history messages:", len(history))

    return {"conversation_history": history}


# 8. Build workflow
workflow = StateGraph(RoutingState)

workflow.add_node("classify_query", classify_query_node)
workflow.add_node("document_search", document_search_node)
workflow.add_node("general_query", general_query_node)
workflow.add_node("unsupported", unsupported_node)
workflow.add_node("rewrite_followup", rewrite_followup_node)
workflow.add_node("save_conversation", save_conversation_node)

workflow.add_edge(START, "rewrite_followup")
workflow.add_edge("rewrite_followup", "classify_query")

workflow.add_conditional_edges(
    "classify_query",
    select_route,
    {
        "document_search": "document_search",
        "general_query": "general_query",
        "unsupported": "unsupported",
    },
)

workflow.add_edge("document_search", "save_conversation")
workflow.add_edge("general_query", "save_conversation")
workflow.add_edge("unsupported", "save_conversation")

workflow.add_edge("save_conversation", END)


# 9. Compile graph
routing_graph = workflow.compile(
    checkpointer=memory
)


# 10. Execute with mandatory authenticated identity
def run_routing_graph(
    question: str,
    *,
    user_id: int,
    department_id: int | None,
    is_admin: bool,
    thread_id: str = "main",
    limit: int = 5,
) -> dict:

    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    if user_id <= 0:
        raise ValueError("A valid user ID is required.")

    if not thread_id or not thread_id.strip():
        raise ValueError("Thread ID cannot be empty.")

    if not isinstance(is_admin, bool):
        raise ValueError("Invalid admin access value.")

    if not is_admin and department_id is not None and department_id <= 0:
        raise ValueError("Invalid department ID.")

    # Namespace every thread using the authenticated user ID.
    secure_thread_id = f"user-{user_id}:{thread_id.strip()}"

    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 10:
        raise ValueError("Retrieval limit must be between 1 and 10.")

    config = {
        "configurable": {
            "thread_id": secure_thread_id,
        }
    }

    initial_state = {
        "question": question.strip(),
        "user_id": user_id,
        "department_id": department_id,
        "is_admin": is_admin,
        "retrieval_limit": limit,
    }

    return routing_graph.invoke(
        initial_state,
        config=config,
    )
