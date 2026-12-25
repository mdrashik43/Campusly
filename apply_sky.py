"""Run once next to manage.py: python apply_sky.py"""
path = "frontend/src/main.jsx"
with open(path, encoding="utf-8") as f:
    text = f.read()
if "./Sky" in text:
    raise SystemExit("Already applied. Nothing to do.")
# styles.css must load first, so that the newer design can override it
line = 'import "./styles.css";\n'
if line in text:
    text = line + text.replace(line, "")
text += '''
import Sky from "./Sky.jsx";
const skyRoot = document.body.appendChild(document.createElement("div"));
createRoot(skyRoot).render(<Sky />);
'''
with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("Done. Refresh the browser.")
