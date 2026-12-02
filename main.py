"""Smart CPU Scheduling Simulator: An Interactive Process Scheduling System.
PT 101 | IT-2109 | Group 10 | Standalone Python 3.10+ application.
"""

import re
import sys
from dataclasses import dataclass
from heapq import heappush, heappop
from typing import Mapping, Sequence

try:
    import tkinter as tk
    from tkinter import messagebox, ttk
except ImportError as error:
    print(f"CPU-SIM could not start: {error}\nInstall Python with Tcl/Tk support.", file=sys.stderr)
    raise SystemExit(1) from error



# Process and result models

@dataclass(frozen=True)
class Process:
    process_id: str
    arrival: int
    burst: int
    priority: int

@dataclass(frozen=True)
class Segment:
    process_id: str | None  # None denotes CPU idle, not a process named IDLE.
    start: int
    end: int

@dataclass(frozen=True)
class Metrics:
    process: Process
    first_start: int
    ct: int
    tat: int
    wt: int
    rt: int

@dataclass(frozen=True)
class ScheduleResult:
    algorithm: str
    segments: tuple[Segment, ...]
    metrics: tuple[Metrics, ...]

    @property
    def averages(self):
        return tuple(sum(getattr(m, key) for m in self.metrics) / len(self.metrics)
                     for key in ('tat', 'wt', 'rt'))


# Input validation

MAX_PROCESSES = 1000
MAX_VALUE = 1_000_000_000
ID_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,31}\Z")


class ValidationError(ValueError):
    """A recoverable user error, optionally associated with form fields."""

    def __init__(self, message: str, errors: Mapping[str, str] | None = None):
        super().__init__(message)
        self.errors = dict(errors or {})


def integer(raw: str, label: str, minimum: int, maximum: int = MAX_VALUE) -> int:
    if not isinstance(raw, str):
        raise ValidationError(f"{label} must be entered as a whole number.")
    value = raw.strip()
    if not value:
        raise ValidationError(f"{label} is required.")
    # Do not accept floats, exponent notation, signs, booleans, or non-ASCII digits.
    if not re.fullmatch(r"[0-9]+", value):
        raise ValidationError(f"{label} must be a whole number ({minimum}–{maximum:,}).")
    # Bound length before int() to handle arbitrarily long pasted input safely.
    canonical = value.lstrip("0") or "0"
    if len(canonical) > len(str(maximum)):
        raise ValidationError(f"{label} must be between {minimum} and {maximum:,}.")
    result = int(canonical)
    if not minimum <= result <= maximum:
        raise ValidationError(f"{label} must be between {minimum} and {maximum:,}.")
    return result


def process_count(raw: str) -> int:
    return integer(raw, "Process count", 1, MAX_PROCESSES)


def process_from_input(process_id: str, arrival: str, burst: str, priority: str) -> Process:
    errors: dict[str, str] = {}
    identifier = process_id.strip() if isinstance(process_id, str) else ""
    if not ID_PATTERN.fullmatch(identifier):
        errors["process_id"] = (
            "Use 1–32 letters, digits, underscores or hyphens; start with a letter or digit."
        )
    values: dict[str, int] = {}
    for key, raw, label, minimum in (
        ("arrival", arrival, "Arrival time", 0),
        ("burst", burst, "Burst time", 1),
        ("priority", priority, "Priority", 0),
    ):
        try:
            values[key] = integer(raw, label, minimum)
        except ValidationError as error:
            errors[key] = str(error)
    if errors:
        raise ValidationError("Check the highlighted process fields.", errors)
    return Process(identifier, values["arrival"], values["burst"], values["priority"])


# Algorithm interface

@dataclass(frozen=True)
class AlgorithmInfo:
    key: str
    label: str
    description: str
    implemented: bool = True

ALGORITHMS = (
    AlgorithmInfo('FCFS', 'FCFS', 'First Come, First Served (non-preemptive).'),
    AlgorithmInfo('SJF', 'SJF', 'Shortest Job First (non-preemptive).'),
    AlgorithmInfo('SRTF', 'SRTF', 'Shortest Remaining Time First (preemptive).'),
    AlgorithmInfo('PRIORITY', 'Priority Scheduling', 'Lower number = higher priority. Choose a mode.'),
)

def algorithm_info(key):
    for info in ALGORITHMS:
        if info.key == key:
            return info
    raise ValueError(f'Unknown scheduling algorithm: {key}')

class Scheduler:
    key = ''
    def schedule(self, processes: Sequence[Process], priority_mode='Non-preemptive'):
        return simulate(processes, self.key, priority_mode)


# Scheduling engine

MODES = ('Non-preemptive', 'Preemptive')

def simulate(processes, algorithm, priority_mode=MODES[0]):
    info = algorithm_info(algorithm)
    if priority_mode not in MODES:
        raise ValidationError('Choose a valid priority mode.')
    processes = tuple(processes)
    if not 1 <= len(processes) <= MAX_PROCESSES:
        raise ValidationError('Enter 1–1,000 processes.')
    ids = set()
    for p in processes:
        process_from_input(p.process_id, str(p.arrival), str(p.burst), str(p.priority))
        if p.process_id.casefold() in ids:
            raise ValidationError('Process IDs must be unique.')
        ids.add(p.process_id.casefold())
    preemptive = algorithm == 'SRTF' or (algorithm == 'PRIORITY' and priority_mode == MODES[1])
    arrival_order = sorted(range(len(processes)), key=lambda i: (processes[i].arrival, i))
    remaining = [p.burst for p in processes]
    first, completion = {}, {}
    ready, timeline = [], []
    t = cursor = 0

    def rank(i):
        p = processes[i]
        if algorithm == 'FCFS':
            return p.arrival, p.arrival, i
        if algorithm in ('SJF', 'SRTF'):
            return remaining[i], p.arrival, i
        return p.priority, p.arrival, i

    def append(pid, start, end):
        if start == end:
            return
        if timeline and timeline[-1].process_id == pid and timeline[-1].end == start:
            timeline[-1] = Segment(pid, timeline[-1].start, end)
        else:
            timeline.append(Segment(pid, start, end))

    def admit():
        nonlocal cursor
        while cursor < len(arrival_order) and processes[arrival_order[cursor]].arrival <= t:
            i = arrival_order[cursor]
            heappush(ready, rank(i))
            cursor += 1

    while len(completion) < len(processes):
        admit()
        if not ready:
            next_time = processes[arrival_order[cursor]].arrival
            append(None, t, next_time)
            t = next_time
            continue
        i = heappop(ready)[2]
        first.setdefault(i, t)
        duration = remaining[i]
        if preemptive and cursor < len(arrival_order):
            duration = min(duration, processes[arrival_order[cursor]].arrival - t)
        append(processes[i].process_id, t, t + duration)
        t += duration
        remaining[i] -= duration
        if remaining[i] == 0:
            completion[i] = t
        else:
            heappush(ready, rank(i))

    rows = []
    for i, p in enumerate(processes):
        tat = completion[i] - p.arrival
        rows.append(Metrics(p, first[i], completion[i], tat, tat - p.burst, first[i] - p.arrival))
    label = info.label + (f' ({priority_mode})' if algorithm == 'PRIORITY' else '')
    return ScheduleResult(label, tuple(timeline), tuple(rows))


def compare(processes, priority_mode=MODES[0]):
    return tuple(simulate(processes, a.key, priority_mode) for a in ALGORITHMS)


# FCFS

class FCFSScheduler(Scheduler):
    key = "FCFS"


# SJF

class SJFScheduler(Scheduler):
    key = "SJF"


# SRTF

class SRTFScheduler(Scheduler):
    key = "SRTF"


# Priority scheduling

class PriorityScheduler(Scheduler):
    key = "PRIORITY"


# Process management

class ProcessWorkspace:
    def __init__(self) -> None:
        self._processes: list[Process] = []
        self._validated = False
        self._algorithm: AlgorithmInfo | None = None

    @property
    def processes(self) -> tuple[Process, ...]:
        return tuple(self._processes)

    @property
    def process_count(self) -> int:
        return len(self._processes)

    @property
    def validated(self) -> bool:
        return self._validated

    @property
    def selected_algorithm(self) -> AlgorithmInfo | None:
        return self._algorithm

    @property
    def has_data(self) -> bool:
        return bool(self._processes)

    def _invalidate(self) -> None:
        self._validated = False
        self._algorithm = None

    def _index(self, process_id: str) -> int:
        for index, process in enumerate(self._processes):
            if process.process_id.casefold() == process_id.casefold():
                return index
        raise ValidationError("That process no longer exists. Select a process from the list.")

    def _check_unique(self, candidate: Process, excluding: int | None = None) -> None:
        if any(
            p.process_id.casefold() == candidate.process_id.casefold() and i != excluding
            for i, p in enumerate(self._processes)
        ):
            message = "Process IDs must be unique (P1 and p1 count as the same ID)."
            raise ValidationError(message, {"process_id": message})

    def add(self, process_id: str, arrival: str, burst: str, priority: str) -> Process:
        if self.process_count >= MAX_PROCESSES:
            raise ValidationError(f"The maximum of {MAX_PROCESSES:,} processes has been reached.")
        candidate = process_from_input(process_id, arrival, burst, priority)
        self._check_unique(candidate)
        self._processes.append(candidate)
        self._invalidate()
        return candidate

    def edit(self, original_id: str, process_id: str, arrival: str, burst: str, priority: str) -> Process:
        index = self._index(original_id)
        candidate = process_from_input(process_id, arrival, burst, priority)
        self._check_unique(candidate, excluding=index)
        self._processes[index] = candidate
        self._invalidate()
        return candidate

    def remove(self, process_id: str) -> None:
        del self._processes[self._index(process_id)]
        self._invalidate()

    def validate_dataset(self) -> tuple[Process, ...]:
        if not self._processes:
            raise ValidationError("Add at least one process before validating.")
        self._validated = True
        return self.processes

    def select_algorithm(self, key: str) -> AlgorithmInfo:
        if not self._validated:
            raise ValidationError("Validate the complete process list before selecting an algorithm.")
        try:
            info = algorithm_info(key)
        except ValueError as error:
            raise ValidationError(str(error)) from error
        self._algorithm = info
        return info

    def next_process_id(self) -> str:
        used = {p.process_id.casefold() for p in self._processes}
        number = 1
        while f"p{number}" in used:
            number += 1
        return f"P{number}"

    def reset(self) -> None:
        self._processes.clear()
        self._invalidate()


# GUI theme

COLORS = {
    "bg": "#F2F5FA", "card": "#FFFFFF", "navy": "#12233F",
    "ink": "#172B4D", "muted": "#5C6C83", "blue": "#245DE8",
    "line": "#DFE6F1", "error": "#B42318", "green": "#087F5B",
}


def apply_theme(root) -> None:
    root.configure(background=COLORS["bg"])
    root.option_add("*Font", "{Segoe UI} 10")
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure("TFrame", background=COLORS["bg"])
    style.configure("Card.TFrame", background=COLORS["card"])
    style.configure("TLabel", background=COLORS["bg"], foreground=COLORS["ink"])
    style.configure("Card.TLabel", background=COLORS["card"], foreground=COLORS["ink"])
    style.configure("Muted.TLabel", background=COLORS["card"], foreground=COLORS["muted"], font=("Segoe UI", 9))
    style.configure("Section.TLabel", background=COLORS["card"], foreground=COLORS["ink"], font=("Segoe UI", 13, "bold"))
    style.configure("Error.TLabel", background=COLORS["card"], foreground=COLORS["error"], font=("Segoe UI", 9))
    style.configure("TEntry", padding=4, fieldbackground="white", bordercolor=COLORS["line"])
    style.configure("Invalid.TEntry", bordercolor=COLORS["error"], lightcolor=COLORS["error"])
    style.configure("TButton", padding=(10, 5), background="#E9EEF8", foreground=COLORS["ink"], borderwidth=0)
    style.map("TButton", background=[("active", "#DCE5F5")], foreground=[("disabled", "#8D9BB1")])
    style.configure("Primary.TButton", background=COLORS["blue"], foreground="white")
    style.map("Primary.TButton", background=[("disabled", "#DAE3F8"), ("active", "#1B4DC8")], foreground=[("disabled", "#697FAD")])
    style.configure("Danger.TButton", foreground=COLORS["error"])
    style.configure("TCombobox", padding=4, fieldbackground="white")
    style.configure("Treeview", background="white", fieldbackground="white", foreground=COLORS["ink"], rowheight=33, borderwidth=0)
    style.configure("Treeview.Heading", background="#EAF0FA", foreground=COLORS["ink"], font=("Segoe UI", 10, "bold"), padding=(8, 10), relief="flat")
    style.map("Treeview", background=[("selected", "#DBE7FF")], foreground=[("selected", COLORS["ink"])])


# Gantt charts and comparison

PALETTE = ('#245DE8', '#087F5B', '#8849B8', '#B65311', '#087E99', '#BA3768', '#4957A4')

class ResultsWindow(tk.Toplevel):
    def __init__(self, parent, results, comparison=False):
        super().__init__(parent)
        self.title('CPU-SIM | ' + ('Algorithm comparison' if comparison else results[0].algorithm))
        self.geometry(f'{min(1050, parent.winfo_screenwidth()-60)}x{min(700, parent.winfo_screenheight()-90)}')
        self.minsize(640, 440)
        self.configure(bg=COLORS['bg'])
        self.results = results
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill='both', expand=True, padx=12, pady=12)
        if comparison:
            self._summary(results)
        for result in results:
            self._detail(result)
        ttk.Button(self, text='Back to dashboard', command=self.destroy).pack(pady=(0, 12))

    def _table(self, parent, headers, rows, widths):
        holder = ttk.Frame(parent)
        holder.pack(fill='both', expand=True, pady=(5, 8))
        holder.columnconfigure(0, weight=1)
        holder.rowconfigure(0, weight=1)
        table = ttk.Treeview(holder, columns=headers, show='headings', height=7)
        for header, width in zip(headers, widths):
            table.heading(header, text=header)
            table.column(header, width=width, minwidth=width, anchor='center')
        for row in rows:
            table.insert('', 'end', values=row)
        table.grid(row=0, column=0, sticky='nsew')
        v = ttk.Scrollbar(holder, orient='vertical', command=table.yview)
        h = ttk.Scrollbar(holder, orient='horizontal', command=table.xview)
        v.grid(row=0, column=1, sticky='ns')
        h.grid(row=1, column=0, sticky='ew')
        table.configure(yscrollcommand=v.set, xscrollcommand=h.set)
        return table

    def _summary(self, results):
        tab = ttk.Frame(self.notebook, padding=14)
        self.notebook.add(tab, text='Comparison')
        ttk.Label(tab, text='Performance comparison — same process input', font=('Segoe UI', 15, 'bold')).pack(anchor='w')
        self._table(tab, ('Algorithm','Average TAT','Average WT','Average RT'),
                    [(r.algorithm, *(f'{x:.2f}' for x in r.averages)) for r in results], (235, 120, 120, 120))
        for i, key in enumerate(('turnaround time', 'waiting time', 'response time')):
            best = min(r.averages[i] for r in results)
            winners = ', '.join(r.algorithm for r in results if r.averages[i] == best)
            ttk.Label(tab, text=f'Lowest average {key}: {winners} ({best:.2f})', wraplength=600).pack(anchor='w', pady=4)
        ttk.Label(tab, text='Lower values are better for these metrics on this workload; there is no universal winner.', wraplength=600).pack(anchor='w', pady=5)

    def _detail(self, result):
        tab = ttk.Frame(self.notebook, padding=12)
        self.notebook.add(tab, text=result.algorithm)
        ttk.Label(tab, text=result.algorithm, font=('Segoe UI', 15, 'bold')).pack(anchor='w')
        ttk.Label(tab, text='Gantt chart (time boundaries exact; narrow blocks expanded for readability)').pack(anchor='w', pady=(6, 2))
        canvas = tk.Canvas(tab, height=96, bg='white', highlightthickness=0)
        canvas.pack(fill='x')
        scroll = ttk.Scrollbar(tab, orient='horizontal', command=canvas.xview)
        scroll.pack(fill='x')
        canvas.configure(xscrollcommand=scroll.set)
        colors = {m.process.process_id: PALETTE[i % len(PALETTE)] for i, m in enumerate(result.metrics)}
        scale = 760 / max(1, result.segments[-1].end)
        x = 28
        for segment in result.segments:
            label = segment.process_id if segment.process_id is not None else 'IDLE (CPU)'
            width = max(80, 8 * len(label) + 16, (segment.end-segment.start)*scale)
            canvas.create_rectangle(x, 10, x+width, 55, fill=colors.get(segment.process_id, '#6B7280'), outline='white')
            canvas.create_text(x+width/2, 33, text=label, fill='white', font=('Segoe UI', 9, 'bold'))
            canvas.create_text(x, 66, text=str(segment.start), anchor='n', font=('Segoe UI', 9))
            x += width
        canvas.create_text(x, 66, text=str(result.segments[-1].end), anchor='n', font=('Segoe UI', 9))
        canvas.configure(scrollregion=(0,0,x+80,96))
        ttk.Label(tab, text='Per-process computation (time units)', font=('Segoe UI', 11, 'bold')).pack(anchor='w', pady=(10, 0))
        self._table(tab, ('Process ID','AT','BT','Priority','CT','TAT','WT','RT'),
                    [(m.process.process_id, m.process.arrival, m.process.burst, m.process.priority, m.ct, m.tat, m.wt, m.rt) for m in result.metrics], (115,65,65,70,75,75,75,75))
        tat, wt, rt = result.averages
        ttk.Label(tab, text=f'Average TAT: {tat:.2f}     |     Average WT: {wt:.2f}     |     Average RT: {rt:.2f}', font=('Segoe UI', 12, 'bold')).pack(anchor='w')
        ttk.Label(tab, text='CT = finish time; TAT = CT − AT; WT = TAT − BT; RT = first start − AT.').pack(anchor='w', pady=5)


# Dashboard

class Dashboard:
    def __init__(self, root: tk.Tk, workspace: ProcessWorkspace | None = None):
        self.root = root
        self.workspace = workspace if workspace is not None else ProcessWorkspace()
        self.editing_id: str | None = None
        self.result_window = None
        self.root.title("CPU-SIM | Group 10 · IT-2109")
        width = min(1280, root.winfo_screenwidth() - 60)
        height = min(840, root.winfo_screenheight() - 90)
        root.geometry(f"{max(1000, width)}x{max(690, height)}")
        root.minsize(1000, 690)
        apply_theme(root)
        self.count_var = tk.StringVar(root, value="0")
        self.fields = {key: tk.StringVar(root) for key in ("process_id", "arrival", "burst", "priority")}
        self.algorithm_var = tk.StringVar(root)
        self.mode_var = tk.StringVar(root, value=MODES[0])
        self.status_var = tk.StringVar(root, value="Welcome. Add your processes to begin. The count updates automatically.")
        self.form_notice_var = tk.StringVar(root, value="Times use whole units. Only saved rows are validated.")
        self.entries: dict[str, ttk.Entry] = {}
        self._build_header()
        self._build_content()
        self._clear_form()
        self.root.protocol("WM_DELETE_WINDOW", self.on_exit)
        self.root.bind("<Escape>", lambda _event: self.on_clear_form())
        self.root.bind("<Control-Return>", lambda _event: self.on_validate())
        self._refresh()

    def _build_header(self) -> None:
        header = tk.Frame(self.root, bg=COLORS["navy"], padx=20, pady=8)
        header.pack(fill="x")
        header.columnconfigure(0, weight=1)
        tk.Label(header, text="CPU-SIM", bg=COLORS["navy"], fg="white", font=("Segoe UI", 23, "bold")).grid(row=0, column=0, sticky="w")
        tk.Label(header, text="Smart CPU Scheduling Simulator: An Interactive Process Scheduling System", bg=COLORS["navy"], fg="#C4D3EC", font=("Segoe UI", 10)).grid(row=1, column=0, sticky="w", pady=(3, 0))
        tk.Label(header, text="SIMULATOR", bg="#253B60", fg="#C8DAFF", font=("Segoe UI", 10, "bold"), padx=12, pady=6).grid(row=0, column=1, sticky="e")
        tk.Label(header, text="GROUP 10  ·  IT-2109  ·  PT 101", bg=COLORS["navy"], fg="#C4D3EC", font=("Segoe UI", 9)).grid(row=1, column=1, sticky="e", pady=(3, 0))

    def _build_content(self) -> None:
        body = ttk.Frame(self.root, padding=(20, 12, 20, 8))
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=1)
        body.rowconfigure(2, weight=1)
        title = ttk.Frame(body)
        title.grid(row=0, column=0, sticky="ew", pady=(0, 5))
        title.columnconfigure(0, weight=1)
        ttk.Label(title, text="Prepare your process workload", font=("Segoe UI", 18, "bold")).grid(row=0, column=0, sticky="w")
        self.new_button = ttk.Button(title, text="New simulation / Reset", command=self.on_reset)
        self.new_button.grid(row=0, column=1, padx=(8, 8))
        ttk.Button(title, text="Exit", command=self.on_exit).grid(row=0, column=2)
        self.flow_label = ttk.Label(body, text="01  Dashboard     →     02  Process information     →     03  Validate input     →     04  Select algorithm     →     05  Simulate / compare", foreground=COLORS["muted"], font=("Segoe UI", 9))
        self.flow_label.grid(row=1, column=0, sticky="w", pady=(0, 6))
        columns = ttk.Frame(body)
        columns.grid(row=2, column=0, sticky="nsew")
        columns.columnconfigure(0, weight=0, minsize=330)
        columns.columnconfigure(1, weight=1)
        columns.rowconfigure(0, weight=1)
        self._build_form(columns)
        self._build_table(columns)
        self._build_algorithm(body)
        self.status_label = ttk.Label(body, textvariable=self.status_var, foreground=COLORS["muted"], wraplength=1040, font=("Segoe UI", 9))
        self.status_label.grid(row=4, column=0, sticky="ew", pady=(10, 0))

    def _build_form(self, parent) -> None:
        card = ttk.Frame(parent, style="Card.TFrame", padding=16)
        card.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        card.columnconfigure(0, weight=1)
        ttk.Label(card, text="01  Process information", style="Section.TLabel").grid(row=0, column=0, sticky="w")
        count = ttk.Frame(card, style="Card.TFrame")
        count.grid(row=1, column=0, sticky="ew", pady=(6, 0))
        ttk.Label(count, text="Number of processes", style="Card.TLabel").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 5))
        self.count_entry = ttk.Entry(count, textvariable=self.count_var, width=12, state="readonly")
        self.count_entry.grid(row=1, column=0, sticky="w", padx=(0, 8))
        ttk.Label(count, text="Automatic", style="Muted.TLabel").grid(row=1, column=1, sticky="w")
        ttk.Label(card, text="Add up to 1,000 processes", style="Muted.TLabel").grid(row=2, column=0, sticky="w", pady=(2, 4))
        ttk.Separator(card).grid(row=3, column=0, sticky="ew", pady=(0, 6))
        form = ttk.Frame(card, style="Card.TFrame")
        form.grid(row=4, column=0, sticky="ew")
        form.columnconfigure(0, weight=1)
        form.columnconfigure(1, weight=1)
        for key, label, row, column, span in (
            ("process_id", "Process ID", 0, 0, 1),
            ("arrival", "Arrival time ≥ 0", 2, 0, 1),
            ("burst", "Burst time > 0", 2, 1, 1),
            ("priority", "Priority ≥ 0", 0, 1, 1),
        ):
            ttk.Label(form, text=label, style="Card.TLabel").grid(row=row, column=column, columnspan=span, sticky="w", pady=(0 if row == 0 else 8, 4))
            entry = ttk.Entry(form, textvariable=self.fields[key], width=13)
            entry.grid(row=row + 1, column=column, columnspan=span, sticky="ew", padx=(0, 8 if column == 0 and span == 1 else 0))
            self.entries[key] = entry
        actions = ttk.Frame(card, style="Card.TFrame")
        actions.grid(row=5, column=0, sticky="ew", pady=(6, 4))
        actions.columnconfigure((0, 1, 2), weight=1)
        self.add_button = ttk.Button(actions, text="+ Add process", style="Primary.TButton", command=self.on_add)
        self.add_button.grid(row=0, column=0, sticky="ew", padx=(0, 7))
        self.save_button = ttk.Button(actions, text="Save changes", command=self.on_save)
        self.save_button.grid(row=0, column=1, sticky="ew", padx=(0, 5))
        self.clear_button = ttk.Button(actions, text="Clear", command=self.on_clear_form)
        self.clear_button.grid(row=0, column=2, sticky="ew")
        self.form_notice = ttk.Label(card, textvariable=self.form_notice_var, style="Muted.TLabel", wraplength=290)
        self.form_notice.grid(row=7, column=0, sticky="nw", pady=(4, 0))

    def _build_table(self, parent) -> None:
        card = ttk.Frame(parent, style="Card.TFrame", padding=16)
        card.grid(row=0, column=1, sticky="nsew")
        card.columnconfigure(0, weight=1)
        card.rowconfigure(2, weight=1)
        top = ttk.Frame(card, style="Card.TFrame")
        top.grid(row=0, column=0, sticky="ew")
        top.columnconfigure(0, weight=1)
        ttk.Label(top, text="Process queue", style="Section.TLabel").grid(row=0, column=0, sticky="w")
        self.queue_badge = ttk.Label(top, style="Muted.TLabel")
        self.queue_badge.grid(row=0, column=1, sticky="e")
        ttk.Label(card, text="Rows stay in entry order. Double-click a row to edit.", style="Muted.TLabel").grid(row=1, column=0, sticky="w", pady=(5, 12))
        table_frame = ttk.Frame(card, style="Card.TFrame")
        table_frame.grid(row=2, column=0, sticky="nsew")
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)
        self.tree = ttk.Treeview(table_frame, columns=("id", "arrival", "burst", "priority"), show="headings", selectmode="browse", height=5)
        for key, label in (("id", "Process ID"), ("arrival", "Arrival"), ("burst", "Burst"), ("priority", "Priority")):
            self.tree.heading(key, text=label)
            self.tree.column(key, width=110, minwidth=85, anchor="center", stretch=True)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.tag_configure("odd", background="#F5F8FD")
        self.tree.bind("<<TreeviewSelect>>", lambda _event: self._refresh_state())
        self.tree.bind("<Double-1>", lambda _event: self.on_edit())
        self.table_note = ttk.Label(card, text="Add your first process to begin.", style="Muted.TLabel")
        self.table_note.grid(row=3, column=0, sticky="w", pady=(8, 10))
        toolbar = ttk.Frame(card, style="Card.TFrame")
        toolbar.grid(row=4, column=0, sticky="ew")
        toolbar.columnconfigure(2, weight=1)
        self.edit_button = ttk.Button(toolbar, text="Edit selected", command=self.on_edit)
        self.edit_button.grid(row=0, column=0, padx=(0, 6))
        self.remove_button = ttk.Button(toolbar, text="Remove", style="Danger.TButton", command=self.on_remove)
        self.remove_button.grid(row=0, column=1)
        self.validate_button = ttk.Button(toolbar, text="Validate input  →", style="Primary.TButton", command=self.on_validate)
        self.validate_button.grid(row=0, column=3, sticky="e", padx=(8, 0))

    def _build_algorithm(self, body) -> None:
        card = ttk.Frame(body, style="Card.TFrame", padding=(16, 12))
        card.grid(row=3, column=0, sticky="ew", pady=(12, 0))
        card.columnconfigure(1, weight=1)
        ttk.Label(card, text="02  Scheduling algorithm", style="Section.TLabel").grid(row=0, column=0, sticky="w", padx=(0, 12))
        self.algorithm_combo = ttk.Combobox(card, textvariable=self.algorithm_var, values=[a.label for a in ALGORITHMS], state="disabled", width=20)
        self.algorithm_combo.grid(row=0, column=1, sticky="w")
        self.algorithm_combo.bind("<<ComboboxSelected>>", self.on_algorithm)
        self.simulate_button = ttk.Button(card, text="Run simulation", style="Primary.TButton", command=self.on_simulate)
        self.simulate_button.grid(row=0, column=2, padx=(8, 0))
        self.compare_button = ttk.Button(card, text="Compare all four", command=self.on_compare)
        self.compare_button.grid(row=0, column=3, padx=(8, 0))
        ttk.Label(card, text="Priority mode:", style="Card.TLabel").grid(row=1, column=0, sticky="w", pady=(8, 0))
        self.mode_combo = ttk.Combobox(card, textvariable=self.mode_var, values=MODES, state="readonly", width=20)
        self.mode_combo.grid(row=1, column=1, sticky="w", pady=(8, 0))
        ttk.Label(card, text="Lower number = higher priority", style="Muted.TLabel").grid(row=1, column=2, columnspan=2, sticky="w", pady=(8, 0))
        self.algorithm_note = ttk.Label(card, style="Muted.TLabel", wraplength=800)
        self.algorithm_note.grid(row=2, column=0, columnspan=4, sticky="w", pady=(8, 0))
        ttk.Label(card, text="Ties: earlier arrival, then entry order. CPU idle periods are included.", style="Muted.TLabel").grid(row=3, column=0, columnspan=4, sticky="w")

    def _ready_to_run(self):
        if self.editing_id is not None or not self.workspace.validated:
            raise ValidationError("Save edits and validate the complete process list first.")
        return self.workspace.processes

    def _show_results(self, results, comparison=False):
        if self.result_window is not None and self.result_window.winfo_exists():
            self.result_window.destroy()
        self.result_window = ResultsWindow(self.root, results, comparison)
        self._status("Simulation completed. Close the results window to return to the dashboard.")

    def on_simulate(self):
        try:
            processes = self._ready_to_run()
            info = self.workspace.selected_algorithm
            if info is None:
                raise ValidationError("Select a scheduling algorithm first.")
            self._show_results((simulate(processes, info.key, self.mode_var.get()),))
        except ValidationError as error:
            self._error(error)

    def on_compare(self):
        try:
            self._show_results(compare(self._ready_to_run(), self.mode_var.get()), True)
        except ValidationError as error:
            self._error(error)

    @staticmethod
    def _enable(widget, enabled: bool) -> None:
        widget.state(["!disabled"] if enabled else ["disabled"])

    def _refresh_state(self) -> None:
        selected = bool(self.tree.selection())
        self._enable(self.edit_button, selected and self.editing_id is None)
        self._enable(self.remove_button, selected)
        self._enable(self.add_button, self.editing_id is None and self.workspace.process_count < MAX_PROCESSES)
        self._enable(self.save_button, self.editing_id is not None)
        available = self.workspace.validated and self.editing_id is None
        self.algorithm_combo.configure(state="readonly" if available else "disabled")
        info = self.workspace.selected_algorithm
        self.algorithm_var.set(info.label if available and info else "")
        self._enable(self.simulate_button, available and info is not None)
        self._enable(self.compare_button, available)
        if available:
            text = info.description if info else "Input validated. Select FCFS, SJF, SRTF or Priority to run a simulation, or compare all four."
        elif self.editing_id:
            text = "Save or cancel the current edit, then validate the process list."
        else:
            text = "Add at least one process and validate the saved rows to unlock scheduling."
        self.algorithm_note.configure(text=text)
        count = len(self.workspace.processes)
        self.table_note.configure(text=("Validated workload · algorithm selection unlocked" if available else "Saved rows only · validate after every change" if count else "Add your first process to begin."))

    def _refresh(self) -> None:
        selected = self.tree.selection()
        self.tree.delete(*self.tree.get_children())
        for index, process in enumerate(self.workspace.processes):
            self.tree.insert("", "end", iid=process.process_id, values=(process.process_id, process.arrival, process.burst, process.priority), tags=("odd",) if index % 2 else ())
        if selected and self.tree.exists(selected[0]):
            self.tree.selection_set(selected[0])
        count = self.workspace.process_count
        self.count_var.set(str(count))
        self.queue_badge.configure(text=f"{count} {'process' if count == 1 else 'processes'}")
        self._refresh_state()

    def _status(self, text: str, error: bool = False) -> None:
        self.status_var.set(text)
        self.status_label.configure(foreground=COLORS["error"] if error else COLORS["green"])

    def _clear_errors(self) -> None:
        for entry in self.entries.values():
            entry.configure(style="TEntry")
        self.form_notice.configure(style="Muted.TLabel")
        self.form_notice_var.set("Times use whole units. Only saved rows are validated.")

    def _error(self, error: ValidationError) -> None:
        self._clear_errors()
        self._status(str(error), error=True)
        if error.errors:
            for key in error.errors:
                self.entries[key].configure(style="Invalid.TEntry")
            first_key = next(iter(error.errors))
            self.form_notice.configure(style="Error.TLabel")
            self.form_notice_var.set(error.errors[first_key])
            self.entries[first_key].focus_set()

    def _clear_form(self) -> None:
        self.editing_id = None
        for key, value in (("process_id", self.workspace.next_process_id()), ("arrival", "0"), ("burst", ""), ("priority", "0")):
            self.fields[key].set(value)
        self.clear_button.configure(text="Clear")
        self._clear_errors()

    def _form_values(self) -> dict[str, str]:
        return {key: variable.get() for key, variable in self.fields.items()}

    def on_add(self) -> None:
        try:
            if self.editing_id is not None:
                raise ValidationError("Save or cancel the current edit before adding a process.")
            added = self.workspace.add(**self._form_values())
        except ValidationError as error:
            self._error(error)
            return
        self._clear_form()
        self._refresh()
        self.tree.selection_set(added.process_id)
        self.tree.see(added.process_id)
        self._status(f"Added {added.process_id}. Validate the complete list when ready.")
        self.entries["burst"].focus_set()

    def on_edit(self) -> None:
        if self.editing_id is not None:
            self._status("Save or cancel the current edit before editing another row.", error=True)
            return
        selected = self.tree.selection()
        if not selected:
            self._status("Select a process to edit.", error=True)
            return
        process = next(p for p in self.workspace.processes if p.process_id == selected[0])
        self.editing_id = process.process_id
        for key in self.fields:
            self.fields[key].set(str(getattr(process, key)))
        self._clear_errors()
        self.clear_button.configure(text="Cancel edit")
        self._refresh_state()
        self._status(f"Editing {process.process_id}. Save changes or cancel the edit.")
        self.entries["process_id"].focus_set()

    def on_save(self) -> None:
        try:
            if self.editing_id is None:
                raise ValidationError("Select a process and choose Edit selected first.")
            saved = self.workspace.edit(self.editing_id, **self._form_values())
        except ValidationError as error:
            self._error(error)
            return
        self._clear_form()
        self._refresh()
        self.tree.selection_set(saved.process_id)
        self._status(f"Updated {saved.process_id}. Validate again to select an algorithm.")

    def on_remove(self) -> None:
        selected = self.tree.selection()
        if not selected:
            self._status("Select a process to remove.", error=True)
            return
        identifier = selected[0]
        self.workspace.remove(identifier)
        if self.editing_id == identifier:
            self._clear_form()
        self._refresh()
        self._status(f"Removed {identifier}. Process count updated automatically.")

    def on_clear_form(self) -> None:
        self._clear_form()
        self._refresh_state()
        self._status("Form cleared. Saved process rows are unchanged.")

    def on_validate(self) -> None:
        try:
            if self.editing_id is not None:
                raise ValidationError("Save or cancel the current edit before validating.")
            self.workspace.validate_dataset()
        except ValidationError as error:
            self._error(error)
            return
        self._clear_errors()
        self._refresh()
        self._status("Input validated. You may now select a scheduling algorithm. Run one algorithm or compare all four.")

    def on_algorithm(self, _event=None) -> None:
        try:
            if self.editing_id is not None:
                raise ValidationError("Save or cancel the current edit first.")
            info = next((a for a in ALGORITHMS if a.label == self.algorithm_var.get()), None)
            if info is None:
                raise ValidationError("Choose an algorithm from the list.")
            self.workspace.select_algorithm(info.key)
        except ValidationError as error:
            self._error(error)
            self._refresh_state()
            return
        self._refresh_state()
        self._status(f"{info.label} selected. Click Run simulation.")

    def _has_unsaved_work(self) -> bool:
        defaults = {"process_id": self.workspace.next_process_id(), "arrival": "0", "burst": "", "priority": "0"}
        return self.workspace.has_data or self._form_values() != defaults

    def on_reset(self) -> None:
        if self._has_unsaved_work() and not messagebox.askyesno("New simulation", "Clear the process list, form, count and algorithm choice?", parent=self.root):
            return
        self.workspace.reset()
        if self.result_window is not None and self.result_window.winfo_exists():
            self.result_window.destroy()
        self.mode_var.set(MODES[0])
        self._clear_form()
        self._refresh()
        self._status("New workload started. Add your first process.")

    def on_exit(self) -> None:
        if self._has_unsaved_work() and not messagebox.askyesno("Exit CPU-SIM", "Exit CPU-SIM? This session is held in memory and will be lost.", parent=self.root):
            return
        self.root.destroy()


# Application entry point

def main() -> None:
    try:
        root = tk.Tk()
    except (ImportError, RuntimeError) as error:
        print(f"CPU-SIM could not start: {error}\nInstall Python with Tcl/Tk support.", file=sys.stderr)
        raise SystemExit(1) from error
    except Exception as error:
        # TclError also covers a missing display on headless Linux systems.
        print(f"CPU-SIM could not open its window: {error}\nUse a desktop session with Tkinter available.", file=sys.stderr)
        raise SystemExit(1) from error
    Dashboard(root)
    root.mainloop()


if __name__ == "__main__":
    main()
