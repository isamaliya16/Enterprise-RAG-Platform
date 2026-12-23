
import { useState } from "react";
import { chatAPI } from "../services/api";
import "./ChatPage.css";

import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

function createThreadId() {
  return `chat-${crypto.randomUUID()}`;
}

function normalizeMarkdown(content) {
  return content.replace(/\\([*_`])/g, "$1");
}

function ChatPage({ isActive }) {
  const [threadId, setThreadId] = useState(createThreadId);
  const [question, setQuestion] = useState("");

  const [messages, setMessages] = useState([
    {
      role: "assistant",
      content:
        "Hello! I am your AI Knowledge Assistant. Ask me a question about your organization's documents or a general topic.",
    },
  ]);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(event) {
    event.preventDefault();

    const submittedQuestion = question.trim();

    if (!submittedQuestion || loading) return;

    if (submittedQuestion.length > 2000) {
      setError("Your question cannot exceed 2,000 characters.");
      return;
    }

    setQuestion("");
    setError("");

    setMessages((previous) => [
      ...previous,
      { role: "user", content: submittedQuestion },
    ]);

    setLoading(true);

    try {
      const result = await chatAPI.ask({
        question: submittedQuestion,
        thread_id: threadId,
        limit: 5,
      });

      const ragResult = result.rag_result;

      const answer =
        ragResult?.answer ||
        result.general_result ||
        result.message ||
        "The assistant did not return an answer.";

      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          content: answer,
          route: result.route,
          ragResult: ragResult || null,
        },
      ]);
    } catch (err) {
      setError(
        err.message || "Unable to contact the AI assistant."
      );
    } finally {
      setLoading(false);
    }
  }

  function startNewConversation() {
    if (loading) return;

    setThreadId(createThreadId());
    setQuestion("");
    setError("");

    setMessages([
      {
        role: "assistant",
        content: "New conversation started. What would you like to know?",
      },
    ]);
  }

  return (
    <section
      className="chat-page"
      aria-labelledby="chat-page-title"
      style={{ display: isActive ? "flex" : "none" }}
    >
      {/* Chat heading */}
      <div className="chat-heading">
        <div>
          <p className="eyebrow">ENTERPRISE AI ASSISTANT</p>

          <h1 id="chat-page-title">AI Knowledge Chat</h1>

          <p>
            Ask questions and get answers from your knowledge base.
          </p>
        </div>

        <button
          type="button"
          className="new-chat-button"
          onClick={startNewConversation}
          disabled={loading}
          aria-label="Start a new conversation"
        >
          + New conversation
        </button>
      </div>

      <div className="chat-workspace">
        {/* Chat toolbar */}
        <div className="chat-toolbar">
          <div>
            <span className="chat-status-dot" aria-hidden="true" />

            <strong>Knowledge Assistant</strong>

            <span className="chat-mode">Agentic RAG</span>
          </div>

          <span className="chat-limit">
            Maximum 2,000 characters
          </span>
        </div>

        {/* Conversation messages */}
        <div
          className="chat-messages"
          role="log"
          aria-label="Chat conversation"
          aria-live="polite"
          aria-relevant="additions"
          aria-atomic="false"
        >
          {messages.map((message, index) => (
            <article
              className={`chat-message ${message.role}`}
              key={`${index}-${message.role}`}
            >
              <div className="message-avatar" aria-hidden="true">
                {message.role === "assistant" ? "K" : "U"}
              </div>

              <div className="message-content">
                <span className="message-author">
                  {message.role === "assistant"
                    ? "KnowledgeAI"
                    : "You"}
                </span>

                <div className="message-bubble">
                  <ReactMarkdown remarkPlugins={[remarkGfm]}>
                    {normalizeMarkdown(message.content)}
                  </ReactMarkdown>
                </div>

                {/* Response metadata */}
                {message.role === "assistant" && message.route && (
                  <div className="response-details">
                    <span className="route-label">
                      {message.route.replaceAll("_", " ")}
                    </span>

                    {message.ragResult && (
                      <>
                        <span>
                          {message.ragResult.relevant_chunks} relevant chunks
                        </span>

                        <span>
                          {message.ragResult.retrieval_attempts} retrieval
                          attempts
                        </span>
                      </>
                    )}
                  </div>
                )}

                {/* Retrieved sources */}
                {message.ragResult?.sources?.length > 0 && (
                  <details className="source-details">
                    <summary>
                      View sources ({message.ragResult.sources.length})
                    </summary>

                    {message.ragResult.sources.map((source, sourceIndex) => (
                      <div
                        className="source-item"
                        key={`${source.document_id}-${source.chunk_id}-${sourceIndex}`}
                      >
                        <strong>
                          Source {sourceIndex + 1}:{" "}
                          {source.filename || "Unnamed document"}
                        </strong>

                        <span>
                          Access:{" "}
                          {source.access_scope === "company"
                            ? "Company-wide"
                            : source.access_scope === "department"
                              ? (typeof source.department_name === "string" && source.department_name.trim()
                                ? `${source.department_name} department`
                                : "Department-specific")
                              : "Access information unavailable"}
                        </span>

                        <span className="source-id">
                          Document ID: {source.document_id}
                        </span>

                        <span>
                          RRF score:{" "}
                          {typeof source.rrf_score === "number"
                            ? source.rrf_score.toFixed(4)
                            : "N/A"}
                        </span>
                      </div>
                    ))}
                  </details>
                )}
              </div>
            </article>
          ))}

          {/* Loading announcement */}
          {loading && (
            <div
              className="chat-loading"
              role="status"
              aria-live="polite"
            >
              <span className="loading-dot" aria-hidden="true" />
              <span className="loading-dot" aria-hidden="true" />
              <span className="loading-dot" aria-hidden="true" />

              <span>AI is preparing your answer...</span>
            </div>
          )}
        </div>

        {/* Error announcement */}
        {error && (
          <div
            className="chat-error"
            role="alert"
            aria-live="assertive"
          >
            {error}
          </div>
        )}

        {/* Question input */}
        <form
          className="chat-input-area"
          onSubmit={handleSubmit}
          aria-label="Send a chat message"
        >
          <label
            htmlFor="chat-question"
            className="sr-only"
          >
            Enter your question
          </label>

          <textarea
            id="chat-question"
            name="question"
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            placeholder="Ask a question about your organization..."
            maxLength={2000}
            rows={2}
            disabled={loading}
            aria-describedby="chat-character-count"
          />

          <div className="chat-input-footer">
            <span
              id="chat-character-count"
              aria-live="off"
            >
              {question.length}/2000
            </span>

            <button
              type="submit"
              className="send-button"
              disabled={loading || !question.trim()}
              aria-label={
                loading ? "Waiting for AI response" : "Send message"
              }
            >
              {loading ? "Thinking..." : "Send message"}

              <span aria-hidden="true">?</span>
            </button>
          </div>
        </form>
      </div>

      <p className="chat-disclaimer">
        AI-generated responses should be verified against official documents.
      </p>
    </section>
  );
}

export default ChatPage;
