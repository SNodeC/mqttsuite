
  import { createRoot } from "react-dom/client";
  import App from "./App.tsx";
  import "./index.css";

  const theme = window.matchMedia("(prefers-color-scheme: dark)");
  const applyTheme = () => document.documentElement.classList.toggle("dark", theme.matches);
  applyTheme();
  theme.addEventListener("change", applyTheme);

  createRoot(document.getElementById("root")!).render(<App />);
