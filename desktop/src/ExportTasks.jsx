/**
 * Feature 11: Export tasks to CSV / PDF
 */
export function exportCSV(tasks) {
  const rows = [
    ["Title", "Deadline", "Complexity", "Priority", "Status", "Tags"],
    ...tasks.map((t) => [
      t.title,
      new Date(t.deadline).toLocaleString(),
      t.complexity,
      t.priority_score,
      t.status,
      (t.tags || []).join("; "),
    ]),
  ];

  const csv = rows.map((r) => r.map((c) => `"${c}"`).join(",")).join("\n");
  const blob = new Blob([csv], { type: "text/csv" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `beacon_tasks_${Date.now()}.csv`;
  a.click();
  URL.revokeObjectURL(url);
}

export function exportPDF(tasks) {
  // Simple HTML-to-print approach (browser's print dialog → save as PDF)
  const html = `
<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8"/>
  <title>BEACON Tasks</title>
  <style>
    body { font-family: system-ui, sans-serif; margin: 40px; }
    h1 { font-size: 24px; }
    table { width: 100%; border-collapse: collapse; margin-top: 20px; }
    th, td { border: 1px solid #ccc; padding: 8px; text-align: left; }
    th { background: #f0f0f0; font-weight: 600; }
  </style>
</head>
<body>
  <h1>BEACON Tasks</h1>
  <p>Exported on ${new Date().toLocaleString()}</p>
  <table>
    <tr>
      <th>Title</th>
      <th>Deadline</th>
      <th>Complexity</th>
      <th>Priority</th>
      <th>Tags</th>
    </tr>
    ${tasks
      .map(
        (t) => `
      <tr>
        <td>${t.title}</td>
        <td>${new Date(t.deadline).toLocaleString()}</td>
        <td>${t.complexity}</td>
        <td>${t.priority_score}</td>
        <td>${(t.tags || []).join(", ")}</td>
      </tr>
    `
      )
      .join("")}
  </table>
</body>
</html>
  `;

  const win = window.open("", "_blank");
  win.document.write(html);
  win.document.close();
  setTimeout(() => win.print(), 500);
}

export default function ExportTasks({ tasks }) {
  return (
    <div style={{ display: "flex", gap: 8, marginTop: 12 }}>
      <button className="ghost small" onClick={() => exportCSV(tasks)}>
        Export CSV
      </button>
      <button className="ghost small" onClick={() => exportPDF(tasks)}>
        Export PDF
      </button>
    </div>
  );
}
