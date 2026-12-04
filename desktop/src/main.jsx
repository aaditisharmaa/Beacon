import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "./index.css";
import App from "./App.jsx";
import Avatar from "./Avatar.jsx";
import Widget from "./Widget.jsx";
import SpriteTest from "./SpriteTest.jsx";

const hash = window.location.hash;
const isAvatar = hash === "#/avatar";
const isWidget = hash === "#/widget";

if (isAvatar) document.documentElement.classList.add("avatar-mode");
if (isWidget) document.documentElement.classList.add("widget-mode");

const page = isAvatar ? (
  <Avatar />
) : isWidget ? (
  <Widget />
) : hash === "#/sprite-test" ? (
  <SpriteTest />
) : (
  <App />
);

createRoot(document.getElementById("root")).render(
  <StrictMode>{page}</StrictMode>
);