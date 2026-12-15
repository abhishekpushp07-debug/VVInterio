import React from "react";
import ReactDOM from "react-dom/client";
import "@/index.css";
import "@/lg.css";
import App from "@/App";
import { lgBusyWhileInteracting, lgDetect, lgSilkAfterPaint } from "@/lib/lg";
import silk from "@/lg/silk.svg";

lgDetect();
lgSilkAfterPaint(silk);
lgBusyWhileInteracting();

const root = ReactDOM.createRoot(document.getElementById("root"));
root.render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
