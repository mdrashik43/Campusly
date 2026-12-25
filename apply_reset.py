"""Run once next to manage.py: python apply_reset.py
If any expected line is missing, nothing is changed."""
import sys

files = {}


def sub(path, old, new):
    if path not in files:
        with open(path, encoding="utf-8") as f:
            files[path] = f.read()
    if old not in files[path]:
        sys.exit(f"STOPPED, nothing changed. Expected text not found in {path}:\n{old}")
    files[path] = files[path].replace(old, new, 1)


with open("accounts/urls.py", encoding="utf-8") as f:
    if "password_reset" in f.read():
        sys.exit("Already applied. Nothing to do.")

p = "accounts/urls.py"
sub(p, "from . import views\n", "from . import password_reset, views\n")
sub(p, "urlpatterns = [\n", '''urlpatterns = [
    path("password/forgot/", password_reset.ForgotPasswordView.as_view(), name="password-forgot"),
    path("password/reset/", password_reset.ResetPasswordView.as_view(), name="password-reset"),
''')
p = "frontend/src/main.jsx"
sub(p, 'import App from "./App.jsx";', 'import App from "./App.jsx";\nimport PasswordReset from "./PasswordReset.jsx";')
sub(p, "render(<App />);", 'render(["/forgot-password", "/reset-password"].includes(location.pathname) ? <PasswordReset /> : <App />);')
p = "frontend/src/App.jsx"
sub(p, '"New here? Sign up" : "Have an account? Log in"}\n      </button>\n',
    '"New here? Sign up" : "Have an account? Log in"}\n      </button>\n      {mode === "login" && <a className="btn link" href="/forgot-password">Forgot password?</a>}\n')

for path, text in files.items():
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
print("Done.")
