import React from "react";
import ReactDOM from "react-dom/client";
import "@/index.css";
import "@/lg.css";
import App from "@/App";
import { lgDetect } from "@/lib/lg";

lgDetect();

const root = ReactDOM.createRoot(document.getElementById("root"));
root.render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
