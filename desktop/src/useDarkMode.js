/**
 * Feature 2: Dark mode hook
 */
import { useEffect, useState } from "react";

const KEY = "beacon_dark_mode";

export function useDarkMode() {
  const [dark, setDark] = useState(() => {
    try {
      return localStorage.getItem(KEY) === "1";
    } catch {
      return false;
    }
  });

  useEffect(() => {
    if (dark) {
      document.body.classList.add("dark-mode");
    } else {
      document.body.classList.remove("dark-mode");
    }
    try {
      localStorage.setItem(KEY, dark ? "1" : "0");
    } catch {
      // ignore
    }
  }, [dark]);

  return [dark, setDark];
}
