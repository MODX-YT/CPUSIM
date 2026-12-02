# Alignment with Final Project - Guideline PT101.pdf

Topic 1, page 1: CPU Scheduling – FCFS, SJF, SRTF, Priority Scheduling.

| Requirement | Implementation |
|---|---|
| FCFS, non-preemptive SJF, preemptive SRTF | Engine implements all three and exposes them through dashboard |
| Priority as specified by instructor | Both modes available; non-preemptive default, smaller number is higher priority. Confirm with instructor |
| Number, ID, AT, BT, priority, tie-breaking | Read-only count derived from saved rows, validated queue; tie-breaking rule shown and documented |
| Validate; simulate each algorithm | Workspace and engine validation, dynamic scheduling |
| Timeline / Gantt chart | Exact boundaries, CPU idle and preemption shown in results |
| Per-process AT, BT, priority, CT, TAT, WT, RT | Each result tab shows all eight columns |
| Average TAT, WT and RT; short comparison | Per-algorithm averages and comparison with lowest metrics |
| Simple interface, readable navigation | Tkinter dashboard, results and comparison tabs |
| No hard-coded outputs | Scheduler derives every value from input; no sample output is embedded in the application |

Page 4 deliverables: code ready for team GitHub upload; user guide included; at least three expected-vs-actual test cases supplied separately. Contribution record in instructor spreadsheet and demonstration materials are not included in this implementation: complete these separately using actual contributions. No false claim of publication or instructor acceptance.

References: Batangas State University, College of Informatics and Computing Sciences, PT 101 Final Project Guidelines, 1st Semester AY 2026–2027, pp. 1, 4. Python standard library documentation: https://docs.python.org/3/library/tkinter.html and https://docs.python.org/3/library/unittest.html (reference links for students). Assistance disclosure: OpenAI ChatGPT assisted with code repair, tests and documentation. Students should review, understand, verify and disclose assistance as required by their instructor. Record only genuine individual contributions.
