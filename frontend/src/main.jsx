import "./styles.css";
import { createRoot } from "react-dom/client";
import App from "./App.jsx";
import AdminPanel from "./AdminPanel.jsx";
import PasswordReset from "./PasswordReset.jsx";

createRoot(document.getElementById("root")).render(["/forgot-password", "/reset-password"].includes(location.pathname) ? <PasswordReset /> : location.pathname.startsWith("/admin-panel") ? <AdminPanel /> : <App />);

import Sky from "./Sky.jsx";
if (!location.pathname.startsWith("/admin-panel")) {
  const skyRoot = document.body.appendChild(document.createElement("div"));
  createRoot(skyRoot).render(<Sky />);
}
