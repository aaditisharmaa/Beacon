import { useEffect, useState } from "react";

/**
 * Feature 3: Live countdown timer
 * Shows time left until deadline, turns red when < 24h
 */
export default function Countdown({ deadline }) {
  const [now, setNow] = useState(Date.now());

  useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(id);
  }, []);

  const ms = new Date(deadline) - now;
  if (ms <= 0) return <span className="countdown urgent" style={{ fontSize: 16, fontWeight: 700 }}>⚠️ OVERDUE</span>;

  const totalSeconds = Math.floor(ms / 1000);
  const days = Math.floor(totalSeconds / 86400);
  const hours = Math.floor((totalSeconds % 86400) / 3600);
  const mins = Math.floor((totalSeconds % 3600) / 60);

  const urgent = ms < 24 * 3600 * 1000;
  const text =
    days > 0
      ? `⏰ ${days}d ${hours}h left`
      : hours > 0
      ? `⏰ ${hours}h ${mins}m left`
      : `⚠️ ${mins}m left!`;

  return <span className={urgent ? "countdown urgent" : "countdown"} style={{ fontSize: 15, fontWeight: 700 }}>{text}</span>;
}
