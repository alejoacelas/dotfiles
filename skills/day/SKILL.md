---
name: day
description: Gather what Alejo did on a given day from agent sessions, BB's focus log, commits, the plans app, Chrome history, calendar and calls. Use when he asks what he worked on, where his time went, or wants a summary, log or update covering one or more days.
---

# Day

1. Run `activity.py [YYYY-MM-DD | -N]` from this skill's folder (default today,
   `-1` yesterday) once per day asked about. Add `--json` for the same data as
   JSON. It prints:
   - Focus for the day in BB: total minutes of keyboard focus, first and last
     focus, and breaks of 30 minutes or more. Focus is the best measure of
     where his attention went. It comes from the Later plugin's activity log
     (`bb later log-path`), which also records shortcuts and clicks. Days
     before 27 Nov 2026, when he worked in Umi, have no focus.
   - Per project (the repository under `~/best`), largest focus first: agent
     sessions with their title, first and last prompt, focus minutes and the
     agent's last answer ("ended with"); other focus, such as BB threads he
     only looked at; commits. Each BB thread he wrote in is one session ("Claude
     in BB", "Codex in BB"); Claude Code and Codex sessions run outside BB show
     as "Claude" or "Codex". BB threads he didn't write in, sessions in
     temporary folders and scripted `claude -p` runs appear only as counts.
   - That day's page from the plans app: his priorities, then notes and his
     evening reflection.
   - Filtered Chrome visits from the private history store on agent-server, grouped by device and site, with page titles and rough time.

   The day timeline at https://agent-server.tail622085.ts.net/day shows the last 14 days by topic and task;
   its code is in `~/best/systems/day-timeline`.

   For a page of the last days, run `view.py [--days N]`: it writes
   `~/.local/share/day/index.html` and opens it (← → between days, T today, E
   expands prompts).
2. Add what the script can't reach:
   - Calendar events from every calendar: `gog calendar events --account
     alejoacelas@gmail.com --all --all-pages --max 250 --from YYYY-MM-DD --to
     YYYY-MM-DD` (the same date twice covers that one day; `-j` for JSON).
   - Call summaries filed that day: `find ~/best/systems/desk -name 'YYYY-MM-DD-*-sum.md'`.
3. Answer the question Alejo asked, in the form he asked for. Without a stated
   form, lead with the main threads of work, then meetings, then everything else.
   When the plans page lists priorities, say how much focus each one got, by
   matching it to projects and sessions, and name the work that took time
   without being a priority.
4. When he asks for a draft of his evening reflection, answer the plans page's
   first question ("What did you work on today?") in his voice from the data:
   what he worked on, in order of time, and how it compared with his
   priorities. Show the draft to him; the plans page is his to edit.

Focus covers only BB. Time in other apps shows up only through Chrome history,
the calendar and call summaries.

The output includes private browsing and personal notes. Show it to Alejo, but
write it into a file only when he asks, and only into a private repository.
