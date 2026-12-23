import React from "react";
import { createRoot } from "react-dom/client";
import App from "./App";
import "./style.css";
import "./chat.css";

const params = new URLSearchParams(location.search);
if (params.has("state") && (params.has("code") || params.has("error"))) {
  history.replaceState(null, "", "/");
  const channel = new BroadcastChannel("jarvis-gmail");
  channel.postMessage({ state: params.get("state"), code: params.get("code") });
  channel.close();
  document.body.textContent = "Return to JARVIS to check your Gmail connection.";
  window.close();
} else createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
