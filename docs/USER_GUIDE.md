# CPU-SIM User Guide

## Workflow

1. Launch `python main.py` from the extracted folder. The dashboard opens.
2. The read-only Number of processes starts at 0 and updates automatically. No manual count is needed.
3. Enter Process ID (suggested automatically), Arrival time, Burst time and Priority. Click **Add process** after every entry. Repeat until all desired processes are saved.
4. Select a saved row to Edit selected / Remove. Click Save changes after editing. Removing a row automatically decreases the count; editing preserves the count.
5. Click **Validate input**. Invalid values are rejected, and at least one saved process is required. Correct the input and retry.
6. Choose FCFS, SJF, SRTF, or Priority Scheduling. For Priority, choose non-preemptive or preemptive. A lower priority number means higher priority.
7. Click **Run simulation**. A results window displays the generated Gantt chart, per-process metrics and averages. Scroll horizontally for longer charts or wide tables.
8. Close results to return to the dashboard. Click **Compare all four** to run the same validated workload through all algorithms; the first tab compares averages and remaining tabs show each result. Priority uses the selected mode.
9. Choose **New simulation / Reset** to clear all data, or **Exit** to close the application. Data is kept only in the current session.

## Interpret results

AT: arrival time; BT: original burst time; CT: time at which the process completes; TAT = CT − AT; WT = TAT − BT; RT = first start − AT. Average TAT, WT and RT are arithmetic means across all processes (displayed to 2 decimals). A preempted process may have WT greater than RT. IDLE (CPU) denotes an interval with no ready process. Compare average values for the same workload; there is no universally best algorithm.

## Try this workload

| Process | AT | BT | Priority |
|---|---:|---:|---:|
| P1 | 0 | 5 | 2 |
| P2 | 1 | 2 | 1 |
| P3 | 2 | 1 | 0 |

For SRTF the chart should read P1 0–1, P2 1–3, P3 3–4, P1 4–8. Average TAT 4.00; WT 1.33; RT 0.33. See the separately supplied test evidence for every algorithm.

## Troubleshooting

- Python not recognized: install Python, add to PATH or try `py main.py`.
- ModuleNotFoundError for tkinter: install Python with Tcl/Tk support. The main.py file is standalone and has no project-specific imports.
- Tkinter unavailable: test `python -m tkinter` and install Python with Tcl/Tk support.
- Disabled Run button: add at least one row, validate, then select an algorithm. Save or cancel an ongoing edit first.
- If a result window is behind the dashboard, use the operating system's window switcher or run again to reopen it.
- Display is designed for desktop resolution of at least approximately 1000 × 690 client pixels. Scrollable results accommodate long timelines and large tables.
