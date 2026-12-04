import { useEffect, useState } from "react";
import { getTodos, createTodo, updateTodo, deleteTodo } from "./api";

export default function TodoList({ token, taskId, onExpired }) {
  const [todos, setTodos] = useState([]);
  const [newText, setNewText] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    loadTodos();
  }, [taskId]);

  async function loadTodos() {
    setLoading(true);
    setError("");
    try {
      const data = await getTodos(token, taskId);
      setTodos(data);
    } catch (e) {
      if (e.message === "SESSION_EXPIRED") onExpired();
      else setError("Could not load todos");
    } finally {
      setLoading(false);
    }
  }

  async function handleAdd() {
    const text = newText.trim();
    if (!text) return;

    try {
      const todo = await createTodo(token, taskId, text);
      setTodos([...todos, todo]);
      setNewText("");
    } catch (e) {
      if (e.message === "SESSION_EXPIRED") onExpired();
      else setError("Could not add todo");
    }
  }

  async function handleToggle(todo) {
    try {
      const updated = await updateTodo(token, taskId, todo.id, {
        is_done: !todo.is_done,
      });
      setTodos(todos.map((t) => (t.id === todo.id ? updated : t)));
    } catch (e) {
      if (e.message === "SESSION_EXPIRED") onExpired();
      else setError("Could not update todo");
    }
  }

  async function handleDelete(todoId) {
    try {
      await deleteTodo(token, taskId, todoId);
      setTodos(todos.filter((t) => t.id !== todoId));
    } catch (e) {
      if (e.message === "SESSION_EXPIRED") onExpired();
      else setError("Could not delete todo");
    }
  }

  if (loading) {
    return (
      <div style={{ marginTop: 12, fontSize: 13, color: "var(--muted)" }}>
        Loading todos...
      </div>
    );
  }

  const doneCount = todos.filter((t) => t.is_done).length;
  const totalCount = todos.length;

  return (
    <div style={{ marginTop: 16 }}>
      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          marginBottom: 8,
        }}
      >
        <h4 style={{ margin: 0, fontSize: 14, fontWeight: 600 }}>
          Todo List
          {totalCount > 0 && (
            <span
              style={{
                marginLeft: 8,
                fontSize: 12,
                color: "var(--muted)",
                fontWeight: 400,
              }}
            >
              {doneCount}/{totalCount} done
            </span>
          )}
        </h4>
      </div>

      {error && (
        <p style={{ fontSize: 12, color: "var(--error)", marginBottom: 8 }}>
          {error}
        </p>
      )}

      <div style={{ display: "flex", gap: 8, marginBottom: 12 }}>
        <input
          type="text"
          placeholder="Add a todo item..."
          value={newText}
          onChange={(e) => setNewText(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter") handleAdd();
          }}
          style={{
            flex: 1,
            fontSize: 13,
            padding: "6px 10px",
            borderRadius: 4,
            border: "1px solid var(--line)",
            background: "var(--card)",
            color: "var(--ink)",
          }}
        />
        <button
          className="ghost small"
          onClick={handleAdd}
          style={{ padding: "6px 12px" }}
        >
          Add
        </button>
      </div>

      <ul
        style={{
          listStyle: "none",
          padding: 0,
          margin: 0,
          display: "flex",
          flexDirection: "column",
          gap: 6,
        }}
      >
        {todos.map((todo) => (
          <li
            key={todo.id}
            style={{
              display: "flex",
              alignItems: "center",
              gap: 8,
              padding: "6px 8px",
              borderRadius: 4,
              background: todo.is_done
                ? "var(--line)"
                : "var(--card)",
              border: "1px solid var(--line)",
            }}
          >
            <input
              type="checkbox"
              checked={todo.is_done}
              onChange={() => handleToggle(todo)}
              style={{ cursor: "pointer" }}
            />
            <span
              style={{
                flex: 1,
                fontSize: 13,
                textDecoration: todo.is_done ? "line-through" : "none",
                color: todo.is_done ? "var(--muted)" : "var(--ink)",
              }}
            >
              {todo.text}
            </span>
            <button
              className="ghost small"
              onClick={() => handleDelete(todo.id)}
              style={{
                fontSize: 11,
                padding: "2px 6px",
                color: "var(--coral)",
              }}
            >
              ✕
            </button>
          </li>
        ))}
      </ul>

      {todos.length === 0 && (
        <p
          style={{
            fontSize: 12,
            color: "var(--muted)",
            textAlign: "center",
            padding: 12,
          }}
        >
          No todos yet. Add one above!
        </p>
      )}
    </div>
  );
}
