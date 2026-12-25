import React from "react";
import ReactDOM from "react-dom/client";
import "@/index.css";
import "@/lg.css";
import App from "@/App";
import { lgBusyWhileInteracting, lgDetect, lgSilkAfterPaint } from "@/lib/lg";
import silk from "@/lg/silk.svg";
import { errMsg } from "@/lib/api";

// REL3: a page opened by a role that may not use it (403) or after sign-out (401) shows the server's plain reason once — never an uncaught error
window.addEventListener("unhandledrejection", (e) => {
  const s = e.reason?.response?.status;
  if (s === 401 || s === 403) {
    e.preventDefault();
    if (s === 403) import("sonner").then(({ toast }) => toast.error(errMsg(e.reason, "You don't have access to this page"), { id: "forbidden" }));
  }
});

lgDetect();
lgSilkAfterPaint(silk);
lgBusyWhileInteracting();

const root = ReactDOM.createRoot(document.getElementById("root"));
root.render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
