# 💻 AppSpector: Windows Resource Analyzer & Launcher

AppSpector is a modern, glassmorphic system diagnostics dashboard and application launcher for Windows hosts. It features real-time telemetry tracking, active task controls, custom resource alerts, and multi-user access levels. 

To make it easy for anyone to preview and use, the application runs in two modes: **Live Mode** (collects real operating system metrics using a Python bridge) and **Simulation Mode** (runs completely offline in the browser with zero setup).

---

## 🚀 Key Features

* **Dual Runtime Modes**: 
  - **Live Mode**: Directly queries the local Windows host to track active processes, memory usage, CPU load, and launch applications.
  - **Simulation Mode**: Runs safely in a browser sandbox using emulated processes and simulated telemetry fluctuations (ideal for GitHub previewing).
* **Smart App Launcher**: Instantly search system executable paths using Windows registry lookup, active processes cache, and fast breadth-first directory scanning.
* **Process Telemetry Grid**: Monitor memory in MBs, CPU percentages, and system owners with real-time sorting.
* **Interactive Controls**: Launch new executables or safely terminate running tasks (respects critical Windows core tasks).
* **Resource Alert Center**: Configure custom CPU and memory thresholds to get real-time toast notifications with quick-kill actions.
* **User & Admin Roles**: Unlock advanced administrator diagnostic tools using a secure pattern-lock pattern authentication overlay.
* **Diagnostic Report Generator**: Export text reports containing snapshot logs of active resources and processes.

---

## 🛠️ How to Run the Project

### Option A: Run in Simulation Mode (Zero Setup 🎮)
If you just want to preview the dashboard UI without installing anything:
1. Open the **`index.html`** file in any web browser (simply double-click it).
2. When prompted by the **System Access Authorization** modal, select **Simulation Mode**.
3. The dashboard will load immediately with dynamic simulated data.

---

### Option B: Run in Live Mode (Real Telemetry ⚡)
To query live data from your Windows operating system and launch local applications:

#### 1. Install Python Dependencies
Ensure you have Python installed, then open your terminal and run:
```bash
pip install Flask flask-cors psutil
```

#### 2. Start the Python Host Bridge
Start the backend listener that gathers metrics on your host system. Navigate to the project directory and run:
```bash
python backend.py
```
*Note: Keep this terminal window open while using the application.*

#### 3. Open the Dashboard
Open **`index.html`** in your browser. When prompted, select **Allow System Access (Live Mode)**. 
* *Recommendation: For the best experience, run a local web server to serve the page:*
  ```bash
  python -m http.server 8000
  ```
  *Then visit `http://localhost:8000/index.html` in your browser.*

---

## 📂 Project Structure

```text
├── index.html     # Single-page frontend app (React, Tailwind CSS, Lucide icons)
├── backend.py     # Python Flask local API server (system diagnostics, app launcher, process killer)
└── README.md      # Project documentation
```

---

## 🛡️ Privacy and Safety

* **Simulation Mode**: Runs purely in the browser. No network requests are made, and no local files or data are accessed.
* **Live Mode**: All telemetry collection and execution features run entirely on your **local machine (`127.0.0.1`)**. No data is ever uploaded to external servers.
