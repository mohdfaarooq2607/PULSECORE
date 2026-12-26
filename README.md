# PULSECORE Cross-Platform Edition

A Kivy application project designed for Windows desktop and Android phones.
It shares one Python codebase while adapting navigation and layout to the
available window width.

## Included screens
- Dashboard
- New educational analysis (13 Cleveland dataset fields)
- Logistic Regression and Random Forest model selection
- Model performance metrics
- Secure email/password account login and sign-up
- Cloud-synced personal analysis history (Supabase)
- Light/Dark theme setting

## Important educational limitation
This is a college-project demonstration of classification on the historical
UCI Cleveland dataset. The displayed probability is a model's probability for
the dataset's binary class, NOT an individual's personal risk, diagnosis,
screening result, or medical advice. Do not enter real patient information or
use outputs for health decisions. The cloud feature is intended for fictional/demo records only.

## Step 1 — Train/export portable models (Windows or Linux)
Install Python 3.11 64-bit and run:
```bash
py -3.11 -m venv .venv
.venv\\Scripts\\activate
python -m pip install --upgrade pip
pip install -r requirements-training.txt
python train_model.py
```
This downloads the UCI Cleveland processed dataset and creates
`models/model_bundle.json`. Internet is required for the first training run.
The app's prediction engine is pure Python; scikit-learn is not needed at
runtime on Android.

## Step 2 — Run the app on Windows for testing
```bash
pip install -r requirements-desktop.txt
python main.py
```

## Step 3 — Build Windows EXE
Double-click `build_windows.bat`. It creates `dist/PULSECORE/PULSECORE.exe`.
This is a folder-based PyInstaller build; distribute the complete
`dist/PULSECORE` folder, not only the EXE. Build and test on Windows.

## Step 4 — Build Android APK
Android packaging is best done in Ubuntu Linux or WSL2 on Windows.
Install Java, Git, build tools and Android SDK/NDK prerequisites required by
Buildozer, then:
```bash
python3 -m pip install --user --upgrade buildozer Cython
buildozer android debug
```
The APK is created in `bin/`. Copy `models/model_bundle.json` into `models/`
before building so the APK contains the trained model bundle.
For a release APK, configure signing before distribution.

## Responsive layout
The app switches between a five-column navigation row on wider windows and
a compact two-column navigation grid on narrow/mobile windows. All screens
use scrollable content and touch-sized controls.

## Step 0 — Configure cloud accounts (required before first launch)

PULSECORE uses Supabase Auth and a Supabase Postgres table. Create a Supabase
project, then open Project Settings -> API and copy the Project URL and the
public anon/publishable key. Put them in `supabase_config.json`:

```json
{
  "url": "https://YOUR_PROJECT_ID.supabase.co",
  "anon_key": "YOUR_SUPABASE_ANON_PUBLIC_KEY"
}
```

In Supabase Dashboard -> SQL Editor, run the contents of
`supabase_schema.sql`. This creates the cloud history table and enables
Row Level Security (RLS), with policies restricting reads and inserts to
the signed-in user's own `user_id`. Keep the Supabase service-role/secret key
private and NEVER place it in the app. The anon/public key is designed for
client apps and is safe only when RLS is correctly enabled.

In Supabase Authentication settings, configure the allowed email/redirect
settings for your project. If email confirmation is enabled, users must click
the confirmation link before signing in.

The app supports account creation, sign-in, sign-out, and cloud history sync.
The login session is held in memory only; users sign in again after restarting
the app. Passwords are sent over HTTPS directly to Supabase Auth and are not
stored by PULSECORE. The theme preference remains local to each device.

**Important:** `supabase_config.json` contains your project URL and public
client key. Do not commit your project's private service-role key. Configure
the same project URL/key in the Windows and Android app builds.

## Notes
- The current portable bundle exports Logistic Regression and Random Forest.
  The prior TensorFlow ANN is intentionally not carried into the mobile build:
  TensorFlow packaging for Android would add substantial complexity. The two
  exported models provide a consistent, offline inference path on both targets.
- Test the APK on a real Android device before presenting it.
- Analysis history is stored in the Supabase cloud database and protected by per-user Row Level Security policies. The app does not store real patient data.


## Sex and chest-pain input labels
The sex selector displays FEMALE, MALE and OTHERS. The original Cleveland
training dataset contains only female/male-coded records, so selecting OTHERS
shows a limitation notice and does not produce a prediction. It is not silently
re-coded to either category.

Chest-pain choices use the dataset's four original category codes:
1 Typical angina; 2 Atypical angina; 3 Non-anginal pain; 4 Asymptomatic.
These are dataset labels for the educational example, not a symptom guide.


## Human-readable binary choices
Binary dataset fields are shown as words instead of numeric codes:
- Fasting blood sugar: No (120 mg/dL or below) = 0; Yes (above 120 mg/dL) = 1.
- Exercise-induced angina: No = 0; Yes = 1.
The app maps these selections back to the original dataset codes internally.


## Updated visual identity
The `assets/` folder contains the PULSECORE logo lockup, square app icon,
Windows `.ico` icon and Android PNG icon. The interface uses a refreshed
navy/teal visual theme, branded header, card-based dashboard, quick actions,
and subtle button feedback. Navigation adapts to desktop and mobile widths.

## Cloud account setup
Cloud sign-in and cloud history use Supabase. Before running the app, create
a Supabase project, apply `supabase_schema.sql` in its SQL Editor, and place
the project's URL and anon public key in `supabase_config.json`. Never put a
Supabase service-role key in this client application. Cloud login will not
work until this configuration is completed. Use fictional demonstration data
only; this prototype is not intended to store real patient information.

## Build icons
Windows builds use `assets/pulsecore.ico`; Android builds use
`assets/icon.png`. Build each platform separately and test the generated
package on its target device.
