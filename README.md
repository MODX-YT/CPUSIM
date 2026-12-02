# Smart CPU Scheduling Simulator: An Interactive Process Scheduling System

**CPU-SIM | PT 101 – Platform Technologies | IT-2109 | Group 10**

A desktop Python application for Topic 1, with working FCFS, non-preemptive SJF, preemptive SRTF and Priority Scheduling. No third-party libraries, internet connection or database required.

## Run in VS Code (Windows)

1. Extract the ZIP. Open the folder containing `main.py` with VS Code (File > Open Folder).
2. Install Python 3.10 or newer with Tcl/Tk support, and the Python VS Code extension. Select the interpreter via `Python: Select Interpreter`.
3. Open Terminal > New Terminal. Confirm `python --version`, then run `python -m tkinter` to verify Tkinter works. Close the test window.
4. Run `python main.py` (or `py main.py` on Windows if `python` is not recognized).

Do not run directly from inside the ZIP. Run from the extracted root, or run the standalone main.py from any folder. On Debian/Ubuntu, Tkinter may require `sudo apt install python3-tk`. A desktop display is needed. See `docs/USER_GUIDE.md` for operation and troubleshooting.

## Algorithms and assumptions

- FCFS: earliest arrival, then input order. Runs until completion.
- SJF: among arrived processes, shortest burst first; runs until completion.
- SRTF: among arrived processes, shortest remaining burst first; may preempt at new arrivals.
- Priority Scheduling: smaller priority number means higher priority; both preemptive and non-preemptive modes are offered because instructor's required mode and direction are not specified. Default: non-preemptive. Select the instructor-approved mode for presentation. No extra scheduling algorithm is included.
- For equal scheduling keys, earlier arrival wins, then input order. No context-switch cost; one CPU; integer time units; all jobs are CPU-bound; idle intervals are included.
- The read-only process count automatically reflects saved rows (1–1,000 for a simulation); add/remove rows without setting a target. Input supports 1–1,000 processes, unique IDs (case-insensitive), arrival and priority ≥ 0, burst > 0, and values up to 1,000,000,000. These limits are implementation decisions rather than guideline requirements.

## Testing evidence

The release ZIP contains application source and user documentation only. The expected-versus-actual testing evidence is supplied separately for the PT 101 submission.

## Source structure

- `main.py` – complete standalone Python application: process models, validation, four scheduling algorithms, scheduling engine, dashboard, Gantt charts, results and comparison.
- `docs/` – user guide and guideline alignment (documentation only).

The engine advances between arrivals and completion events instead of looping once per time unit. All results come from the live workload. The Gantt chart labels exact time boundaries; very narrow blocks are expanded for legibility.

## Course submission

The project is GitHub-ready but not published; the team must create/upload to its repository. The contribution record and presentation materials are separate team deliverables and are not fabricated. Follow the course policy on external references and AI assistance; see `docs/PT101_ALIGNMENT.md`.
