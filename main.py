from pathlib import Path
import json, datetime, math, urllib.request, urllib.error, urllib.parse
from kivy.app import App
from kivy.metrics import dp
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.spinner import Spinner
from kivy.uix.popup import Popup
from kivy.uix.switch import Switch
from kivy.uix.widget import Widget
from kivy.uix.image import Image as KivyImage
from kivy.animation import Animation

ROOT = Path(__file__).resolve().parent
MODEL_FILE = ROOT / "models" / "model_bundle.json"
CLOUD_CONFIG_FILE = ROOT / "supabase_config.json"
SETTINGS_FILE = ROOT / "settings.json"

FIELDS = [
    ("age", "Age", "number", 1, 120),
    ("sex", "Sex", "sex", ["FEMALE", "MALE", "OTHERS"]),
    ("cp", "Chest pain category", "chestpain", [
        "1 - Typical angina",
        "2 - Atypical angina",
        "3 - Non-anginal pain",
        "4 - Asymptomatic"
    ]),
    ("trestbps", "Resting blood pressure", "number", 50, 250),
    ("chol", "Serum cholesterol", "number", 80, 700),
    ("fbs", "Fasting blood sugar above 120 mg/dL", "mapped", [
        ("No (120 mg/dL or below)", 0),
        ("Yes (above 120 mg/dL)", 1)
    ]),
    ("restecg", "Resting ECG (0–2)", "choice", ["0", "1", "2"]),
    ("thalach", "Maximum heart rate achieved", "number", 50, 250),
    ("exang", "Exercise-induced angina", "mapped", [
        ("No", 0),
        ("Yes", 1)
    ]),
    ("oldpeak", "ST depression (e.g. 1.0)", "number", 0, 10),
    ("slope", "Slope (0–2)", "choice", ["0", "1", "2"]),
    ("ca", "Major vessels (0–3)", "choice", ["0", "1", "2", "3"]),
    ("thal", "Thal (1, 2 or 3)", "choice", ["1", "2", "3"]),
]
THEMES = {
    "dark": {"bg": (0.025,0.055,0.10,1), "panel": (0.055,0.105,0.16,1), "text": (0.94,0.97,1,1), "muted": (0.62,0.72,0.80,1), "accent": (0.02,0.78,0.82,1), "field": (0.075,0.14,0.20,1)},
    "light": {"bg": (0.94,0.97,0.985,1), "panel": (1,1,1,1), "text": (0.055,0.12,0.19,1), "muted": (0.34,0.46,0.54,1), "accent": (0.00,0.57,0.64,1), "field": (0.88,0.94,0.95,1)}
}

def load_json(path, default):
    try: return json.loads(path.read_text(encoding="utf-8"))
    except Exception: return default

def save_json(path, obj):
    path.write_text(json.dumps(obj, indent=2), encoding="utf-8")

def sigmoid(z):
    if z >= 0:
        e = math.exp(-min(z, 700)); return 1/(1+e)
    e = math.exp(max(z, -700)); return e/(1+e)

def infer(bundle, values):
    med = bundle["imputer_medians"]
    means = bundle["scaler_mean"]
    scales = bundle["scaler_scale"]
    x = []
    for i, v in enumerate(values):
        v = med[i] if v is None else float(v)
        s = scales[i] if scales[i] else 1.0
        x.append((v-means[i])/s)
    models = bundle["models"]
    output = {}
    lr = models.get("Logistic Regression")
    if lr:
        z = lr["intercept"] + sum(a*b for a,b in zip(lr["coefficients"], x))
        output["Logistic Regression"] = sigmoid(z)
    rf = models.get("Random Forest")
    if rf:
        total = 0.0
        trees = rf.get("trees", [])
        for tree in trees:
            node = 0
            while tree["left"][node] != -1:
                f = tree["feature"][node]
                node = tree["left"][node] if x[f] <= tree["threshold"][node] else tree["right"][node]
            counts = tree["value"][node]
            denom = sum(counts) or 1.0
            total += counts[1] / denom
        if trees: output["Random Forest"] = total / len(trees)
    return output

class HeartwiseApp(App):
    def build(self):
        self.title = "PULSECORE"
        app_icon = ROOT / "assets" / "heartwise_icon.png"
        if app_icon.exists():
            self.icon = str(app_icon)
        self.settings = load_json(SETTINGS_FILE, {"theme":"dark"})
        self.theme_name = self.settings.get("theme","dark")
        if self.theme_name not in THEMES: self.theme_name = "dark"
        self.c = THEMES[self.theme_name]
        self.bundle = load_json(MODEL_FILE, {})
        self.page = "Dashboard"
        self.inputs = {}
        self.session = None
        self.auth_mode = "login"
        self.auth_email = None
        self.auth_password = None
        self.auth_name = None
        self.auth_message = "Sign in to access your private PULSECORE account."
        Window.clearcolor = self.c["bg"]
        self.root_box = BoxLayout(orientation="vertical", spacing=dp(8), padding=dp(12))
        self.render()
        self._wide_layout = Window.width > dp(700)
        Window.bind(size=self.on_window_size)
        return self.root_box

    def on_window_size(self, *_):
        wide = Window.width > dp(700)
        if wide != self._wide_layout:
            self._wide_layout = wide
            self.render()

    def style_label(self, text, size=15, color=None, bold=False, height=None):
        w = Label(text=text, color=color or self.c["text"], font_size=dp(size),
                  bold=bold, halign="left", valign="middle", size_hint_y=None,
                  height=dp(height or max(28, size*2.0)))
        w.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))
        return w

    def make_button(self, text, callback, primary=False, height=46):
        from kivy.graphics import Color, RoundedRectangle
        b = Button(text=text, size_hint_y=None, height=dp(height),
                   background_normal="", background_down="", background_color=(0,0,0,0),
                   color=(0.02,0.09,0.12,1) if primary else self.c["text"],
                   bold=True, font_size=dp(13))
        fill = self.c["accent"] if primary else self.c["panel"]
        with b.canvas.before:
            Color(*fill)
            b._rounded_bg = RoundedRectangle(pos=b.pos, size=b.size, radius=[dp(13)])
        b.bind(pos=lambda w,p: setattr(b._rounded_bg,"pos",p),
               size=lambda w,s: setattr(b._rounded_bg,"size",s))
        def pressed(*_): Animation(opacity=0.78,duration=0.07).start(b)
        def released(*_):
            Animation(opacity=1,duration=0.12).start(b)
            callback()
        b.bind(on_press=pressed,on_release=released)
        return b

    def make_input(self, hint, default=""):
        w = TextInput(text=str(default), hint_text=hint, multiline=False,
                      size_hint_y=None, height=dp(46), padding=[dp(12),dp(12)],
                      background_normal="", background_active="",
                      background_color=self.c["field"], foreground_color=self.c["text"],
                      hint_text_color=self.c["muted"], cursor_color=self.c["accent"])
        return w

    def card(self, parent, title, value, note=""):
        box = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(5),
                        size_hint_y=None, height=dp(112))
        from kivy.graphics import Color, RoundedRectangle
        with box.canvas.before:
            Color(*self.c["panel"]); box.bg = RoundedRectangle(pos=box.pos, size=box.size, radius=[dp(12)])
        box.bind(pos=lambda w,p: setattr(box.bg,"pos",p), size=lambda w,s: setattr(box.bg,"size",s))
        box.add_widget(self.style_label(title.upper(), 11, self.c["muted"], True, 20))
        box.add_widget(self.style_label(value, 24, self.c["text"], True, 38))
        if note: box.add_widget(self.style_label(note, 10, self.c["muted"], False, 20))
        parent.add_widget(box)

    def branded_header(self):
        row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(66),
                        spacing=dp(12), padding=[dp(3), dp(2)])
        logo_path = ROOT / "assets" / "heartwise_icon.png"
        if logo_path.exists():
            row.add_widget(KivyImage(source=str(logo_path), size_hint=(None,None),
                                     size=(dp(58),dp(58)), allow_stretch=True, keep_ratio=True))
        labels = BoxLayout(orientation="vertical", spacing=dp(0))
        labels.add_widget(self.style_label("PULSECORE",21,self.c["text"],True,32))
        labels.add_widget(self.style_label("HEART HEALTH INTELLIGENCE",9,self.c["accent"],True,20))
        row.add_widget(labels)
        row.add_widget(Widget())
        return row

    def section_heading(self, title, subtitle=""):
        box = BoxLayout(orientation="vertical", size_hint_y=None,
                        height=dp(58 if subtitle else 34), spacing=dp(1))
        box.add_widget(self.style_label(title,20,self.c["text"],True,30))
        if subtitle: box.add_widget(self.style_label(subtitle,11,self.c["muted"],False,24))
        return box

    def render(self):
        self.c = THEMES[self.theme_name]
        Window.clearcolor = self.c["bg"]
        self.root_box.clear_widgets()
        self.root_box.padding = dp(10)
        self.root_box.add_widget(self.branded_header())
        if not self.session:
            self.auth_screen()
            return

        # Responsive navigation: horizontal on wider windows, stacked menu on phones.
        nav = GridLayout(cols=5 if Window.width > dp(700) else 2, spacing=dp(5),
                         size_hint_y=None, row_default_height=dp(40), row_force_default=True)
        nav.height = dp((40 if Window.width > dp(700) else 80))
        for name in ["Dashboard","New Analysis","Performance","History","Settings"]:
            nav.add_widget(self.make_button(name, lambda n=name: self.go(n), self.page==name, 40))
        self.root_box.add_widget(nav)
        account_row = BoxLayout(size_hint_y=None, height=dp(34), spacing=dp(8))
        account_row.add_widget(self.style_label("Signed in: " + (self.auth_email or "Account"), 10, self.c["muted"], False, 30))
        account_row.add_widget(self.make_button("Log out", self.logout, False, 32))
        self.root_box.add_widget(account_row)

        sc = ScrollView(do_scroll_x=False)
        body = BoxLayout(orientation="vertical", spacing=dp(10), padding=[dp(3),dp(8)],
                         size_hint_y=None)
        body.bind(minimum_height=body.setter("height"))
        sc.add_widget(body)
        self.root_box.add_widget(sc)

        if self.page == "Dashboard": self.dashboard(body)
        elif self.page == "New Analysis": self.analysis(body)
        elif self.page == "Performance": self.performance(body)
        elif self.page == "History": self.history(body)
        else: self.settings_page(body)

        body.add_widget(Widget(size_hint_y=None, height=dp(12)))
        self.root_box.add_widget(self.style_label(
            "Educational demonstration only • Not a medical diagnosis", 10, self.c["muted"], False, 24))

    def supabase_config(self):
        cfg = load_json(CLOUD_CONFIG_FILE, {})
        url = str(cfg.get("url", "")).strip().rstrip("/")
        key = str(cfg.get("anon_key", "")).strip()
        if not url.startswith("https://") or not key or "YOUR_" in url or "YOUR_" in key:
            raise RuntimeError("Cloud login is not configured yet. Add your Supabase Project URL and anon public key to supabase_config.json, then restart PULSECORE.")
        return url, key

    def cloud_request(self, path, method="GET", payload=None, authenticated=True):
        url, anon = self.supabase_config()
        headers = {"apikey": anon, "Content-Type": "application/json"}
        if authenticated:
            if not self.session or not self.session.get("access_token"):
                raise RuntimeError("Your session has expired. Please sign in again.")
            headers["Authorization"] = "Bearer " + self.session["access_token"]
        else:
            headers["Authorization"] = "Bearer " + anon
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url + path, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=18) as response:
                raw = response.read().decode("utf-8")
                return json.loads(raw) if raw else None
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            try:
                detail_obj = json.loads(detail)
                detail = detail_obj.get("msg") or detail_obj.get("message") or detail_obj.get("error_description") or detail
            except Exception:
                pass
            raise RuntimeError(str(detail)[:500])
        except Exception as exc:
            raise RuntimeError("Could not reach the cloud service. Check your internet connection and Supabase configuration. " + str(exc)[:180])

    def auth_screen(self):
        body = BoxLayout(orientation="vertical", spacing=dp(10), padding=[dp(8),dp(18)])
        body.add_widget(self.section_heading("Welcome back" if self.auth_mode == "login" else "Create your account",
                                              "Your personal PULSECORE space • synced across devices"))
        body.add_widget(self.style_label(self.auth_message,12,self.c["muted"],False,44))
        self.auth_name_widget = None
        if self.auth_mode == "signup":
            body.add_widget(self.style_label("Full name", 12, self.c["muted"], True, 22))
            self.auth_name_widget = self.make_input("Full name")
            body.add_widget(self.auth_name_widget)
        body.add_widget(self.style_label("Email", 12, self.c["muted"], True, 22))
        self.auth_email_widget = self.make_input("Email address")
        body.add_widget(self.auth_email_widget)
        body.add_widget(self.style_label("Password", 12, self.c["muted"], True, 22))
        self.auth_password_widget = self.make_input("Password")
        self.auth_password_widget.password = True
        body.add_widget(self.auth_password_widget)
        if self.auth_mode == "signup":
            body.add_widget(self.make_button("Create account", self.signup, True, 50))
            body.add_widget(self.make_button("Already have an account? Sign in", lambda:self.set_auth_mode("login")))
        else:
            body.add_widget(self.make_button("Sign in", self.login, True, 50))
            body.add_widget(self.make_button("Create a new account", lambda:self.set_auth_mode("signup")))
        body.add_widget(self.style_label("Your account is used to sync your demo history across Windows and Android. Use fictional sample data only; do not upload real medical or patient information.", 11, self.c["muted"], False, 90))
        self.root_box.add_widget(body)

    def set_auth_mode(self, mode):
        self.auth_mode = mode
        self.auth_message = "Create an account to keep your demo records synced." if mode == "signup" else "Sign in to access your private PULSECORE account."
        self.render()

    def login(self):
        email = self.auth_email_widget.text.strip()
        password = self.auth_password_widget.text
        if not email or not password:
            self.popup("Missing details", "Enter your email address and password.")
            return
        try:
            result = self.cloud_request("/auth/v1/token?grant_type=password", "POST", {"email":email, "password":password}, authenticated=False)
            self.session = result
            self.auth_email = (result.get("user") or {}).get("email", email)
            self.page = "Dashboard"
            self.render()
        except Exception as exc:
            self.popup("Sign-in failed", str(exc))

    def signup(self):
        name = self.auth_name_widget.text.strip() if self.auth_name_widget else ""
        email = self.auth_email_widget.text.strip()
        password = self.auth_password_widget.text
        if not name or not email or len(password) < 8:
            self.popup("Check your details", "Enter your name and email. Use a password with at least 8 characters.")
            return
        try:
            result = self.cloud_request("/auth/v1/signup", "POST", {"email":email, "password":password, "data":{"full_name":name}}, authenticated=False)
            if result and result.get("access_token"):
                self.session = result
                self.auth_email = (result.get("user") or {}).get("email", email)
                self.page = "Dashboard"
                self.render()
            else:
                self.auth_mode = "login"
                self.auth_message = "Account created. Check your email for the confirmation link, then sign in."
                self.render()
        except Exception as exc:
            self.popup("Account creation failed", str(exc))

    def logout(self):
        try:
            if self.session:
                self.cloud_request("/auth/v1/logout", "POST", {}, authenticated=True)
        except Exception:
            pass
        self.session = None
        self.auth_email = None
        self.auth_mode = "login"
        self.auth_message = "You have been signed out. Sign in to continue."
        self.page = "Dashboard"
        self.render()

    def fetch_history(self):
        rows = self.cloud_request("/rest/v1/analyses?select=created_at,label,model,probability,classification&order=created_at.desc&limit=100")
        return rows or []

    def go(self, page):
        self.page = page
        self.render()

    def dashboard(self, body):
        body.add_widget(self.section_heading("Your health insights", "A personal space for exploring educational health-data analysis"))
        hero = BoxLayout(orientation="vertical",padding=dp(16),spacing=dp(7),
                         size_hint_y=None,height=dp(124))
        from kivy.graphics import Color, RoundedRectangle
        with hero.canvas.before:
            Color(0.035,0.24,0.29,1) if self.theme_name=="dark" else Color(0.80,0.94,0.94,1)
            hero._hero_bg=RoundedRectangle(pos=hero.pos,size=hero.size,radius=[dp(18)])
        hero.bind(pos=lambda w,p:setattr(hero._hero_bg,"pos",p),
                  size=lambda w,s:setattr(hero._hero_bg,"size",s))
        hero.add_widget(self.style_label("Understand your data.\nExplore model outputs.",20,self.c["text"],True,58))
        hero.add_widget(self.style_label("Educational estimates only — not a medical assessment.",10,self.c["muted"],False,25))
        body.add_widget(hero)
        try:
            count = len(self.fetch_history())
            count_text = str(count)
        except Exception:
            count_text = "Unavailable"
        stats=GridLayout(cols=2,spacing=dp(9),size_hint_y=None,row_default_height=dp(112),row_force_default=True)
        self.card(stats,"Cloud records",count_text,"Private to your account")
        self.card(stats,"ML models",str(len(self.bundle.get("models",{}))),"Available on this device")
        body.add_widget(stats)
        body.add_widget(self.section_heading("Quick actions"))
        body.add_widget(self.make_button("＋   Start a new analysis",lambda:self.go("New Analysis"),True,52))
        body.add_widget(self.make_button("View saved history",lambda:self.go("History"),False,46))
        if not self.bundle.get("models"):
            body.add_widget(self.style_label("Model not installed yet. Run train_model.py on a computer, then copy models/model_bundle.json into this project before packaging.", 12, self.c["muted"], False, 65))

    def analysis(self, body):
        body.add_widget(self.section_heading("New analysis", "Enter sample values to explore the model's dataset classification"))
        body.add_widget(self.style_label("Use fictional demonstration data only.",11,self.c["muted"],False,26))
        self.inputs = {}
        label_input = self.make_input("Demo record label (optional)", "Sample")
        self.inputs["_label"] = label_input
        body.add_widget(label_input)
        for key, title, kind, *args in FIELDS:
            body.add_widget(self.style_label(title, 12, self.c["muted"], True, 24))
            if kind in ("choice", "sex", "chestpain", "mapped"):
                choices = args[0]
                display_choices = [item[0] for item in choices] if kind == "mapped" else choices
                widget = Spinner(text=display_choices[0], values=display_choices, size_hint_y=None, height=dp(48),
                                 background_normal="", background_color=self.c["field"],
                                 color=self.c["text"])
            else:
                widget = self.make_input(title)
            self.inputs[key] = widget
            body.add_widget(widget)
        model_names = list(self.bundle.get("models",{}).keys())
        self.model_spinner = Spinner(text=model_names[0] if model_names else "No model available",
            values=model_names or ["No model available"], size_hint_y=None, height=dp(44),
            background_normal="", background_color=self.c["field"], color=self.c["text"])
        body.add_widget(self.style_label("Prediction model", 12, self.c["muted"], True, 24))
        body.add_widget(self.model_spinner)
        body.add_widget(self.make_button("Run educational analysis", self.run_analysis, True, 50))

    def run_analysis(self):
        if not self.bundle.get("models"):
            self.popup("Model unavailable", "Train the model on a computer and place model_bundle.json in the models folder.")
            return
        values=[]
        try:
            for key, title, kind, *args in FIELDS:
                raw = self.inputs[key].text
                if kind == "mapped":
                    value = float(dict(args[0])[raw])
                elif kind == "sex":
                    if raw == "OTHERS":
                        self.popup("Model limitation",
                            "The training dataset used by this educational model contains only FEMALE and MALE categories. It has no validated OTHERS category, so this model cannot generate a meaningful result for that selection.")
                        return
                    value = 0.0 if raw == "FEMALE" else 1.0
                elif kind == "chestpain":
                    value = float(raw.split(" - ", 1)[0])
                else:
                    value = float(raw)
                if not math.isfinite(value): raise ValueError()
                if kind == "choice" and str(int(value)) not in args[0]: raise ValueError()
                if kind == "chestpain" and not (1 <= value <= 4): raise ValueError()
                if kind == "number" and not (args[0] <= value <= args[1]): raise ValueError()
                values.append(value)
        except Exception:
            self.popup("Check the entries", "Please enter valid values for every field. Use the allowed ranges shown in the labels.")
            return
        results = infer(self.bundle, values)
        model = self.model_spinner.text
        probability = results.get(model)
        if probability is None:
            self.popup("Model unavailable", "The selected model could not produce a result.")
            return
        classification = "Higher model-estimated class" if probability >= .5 else "Lower model-estimated class"
        label = self.inputs["_label"].text.strip() or "Sample"
        try:
            self.cloud_request("/rest/v1/analyses", "POST", {
                "label": label, "model": model, "probability": probability,
                "classification": classification
            })
        except Exception as exc:
            self.popup("Cloud save failed", "The analysis was not saved to your account. " + str(exc))
            return
        self.popup("Educational model output",
            f"Model: {model}\nDataset-class probability: {probability*100:.1f}%\nOutput category: {classification}\n\nThis is a dataset classification result, NOT your personal heart-disease risk or a diagnosis.")
        self.go("History")

    def performance(self, body):
        body.add_widget(self.section_heading("Model performance","Evaluation metrics from the historical dataset"))
        body.add_widget(self.style_label("Metrics are from a held-out split of the historical training dataset, not clinical validation.", 12, self.c["muted"], False, 55))
        metrics = self.bundle.get("metrics", {})
        if not metrics:
            body.add_widget(self.style_label("No metrics found. Train the models first.", 13))
        for name, vals in metrics.items():
            body.add_widget(self.style_label(name, 16, self.c["accent"], True, 30))
            for metric, value in vals.items():
                body.add_widget(self.style_label(f"{metric.replace('_',' ').title()}: {value:.3f}", 13, self.c["text"], False, 26))

    def history(self, body):
        body.add_widget(self.section_heading("Your history","Saved demonstration outputs linked to your account"))
        try:
            rows = self.fetch_history()
        except Exception as exc:
            body.add_widget(self.style_label("Could not load cloud history: " + str(exc), 12, self.c["muted"], False, 60))
            return
        if not rows:
            body.add_widget(self.style_label("No saved demonstration records yet.", 13, self.c["muted"]))
        for row in rows:
            created, label, model = row.get("created_at", ""), row.get("label", "Sample"), row.get("model", "")
            prob, cls = float(row.get("probability", 0)), row.get("classification", "")
            body.add_widget(self.style_label(f"{label}  •  {created}", 13, self.c["accent"], True, 27))
            body.add_widget(self.style_label(f"{model}  |  dataset-class probability {prob*100:.1f}%  |  {cls}", 12, self.c["text"], False, 42))

    def settings_page(self, body):
        body.add_widget(self.section_heading("Settings","Make PULSECORE feel right for you"))
        body.add_widget(self.style_label("Choose your preferred appearance.", 13, self.c["muted"], False, 28))
        body.add_widget(self.make_button("Switch to " + ("Light" if self.theme_name=="dark" else "Dark") + " mode", self.toggle_theme, True))
        body.add_widget(self.style_label("Your theme preference is stored on this device. Your account's demo history is stored in the secured cloud database and syncs across devices.", 12, self.c["muted"], False, 65))

    def toggle_theme(self):
        self.theme_name = "light" if self.theme_name=="dark" else "dark"
        save_json(SETTINGS_FILE, {"theme":self.theme_name})
        self.render()

    def popup(self, title, message):
        box = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))
        box.add_widget(Label(text=message, color=self.c["text"]))
        btn = Button(text="OK", size_hint_y=None, height=dp(44), background_normal="", background_color=self.c["accent"])
        pop = Popup(title=title, content=box, size_hint=(.88,.55), auto_dismiss=False)
        btn.bind(on_release=pop.dismiss)
        box.add_widget(btn); pop.open()

if __name__ == "__main__":
    HeartwiseApp().run()
