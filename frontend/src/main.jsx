import "./styles.css";
import { createRoot } from "react-dom/client";
import App from "./App.jsx";
import PasswordReset from "./PasswordReset.jsx";

createRoot(document.getElementById("root")).render(["/forgot-password", "/reset-password"].includes(location.pathname) ? <PasswordReset /> : <App />);

import Sky from "./Sky.jsx";
const skyRoot = document.body.appendChild(document.createElement("div"));
createRoot(skyRoot).render(<Sky />);
