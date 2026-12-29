# GETTINGHOTTER2027

Your private Life Hub and 2027 planning retreat from **HOT GIRLS DONT WORK**. Start with a link, not another login.

https://github.com/Murthafro/GETTINGHOTTER2027

## Here for The Hot Girl Loop?

Stay in your private Holiday interview chat or paste your **One-Page 2027 Brief** into a new private chat with the repo link. A partial note works too. You don't need to do the retreat first.

> Read AGENTS.md and follow the [December 30 handoff](templates/07-hot-girl-loop.md). Use the answers I've shared. Don't restart the interview. Read back my 2026 wins and what I want to change. Help me pick one priority, then make the first useful piece of work once I approve the plan and tests. Give me the work, the proof and a Sunday check-in. Ask one question at a time.

## Want a weekly mantra?

Once you've picked your big goal and this week's move, try this in your private chat:

> Give me one line I'll actually say when it's time to make my move. Show me the [weekly mantra](templates/05-weekly-reset.md#weekly-mantra) and help me set up a private weekly notification on this platform. Let me approve it first.

Going for two free evenings a week? **“My evening gets a yes before another meeting does.”** This week: pick two nights before you answer Monday's invitations.

It's off by default. You turn on one recurring task in your AI if it supports private notifications. Otherwise ask “What's my mantra this week?” at your Sunday reset. Neither this repo nor the offline dashboard sends anything.

## Want the full retreat?

1. Paste the link into a private chat or project in whichever AI you already use: Muse, Devin, Grok Bot, Claude or ChatGPT. No extra account, clone, download or code is required to get started.
2. Copy a prompt below. If your AI can't open the repo, open the files on GitHub and paste the relevant text in private. Attach only the Context files you want it to read.
3. Take the half-day retreat or 90-minute sprint. Answer a question at a time. Pause, pass or pick it back up whenever.
4. Save both living files in your Context folder. Markdown is your editable master. Open the HTML in your browser for the offline, filterable view. Bring the latest Markdown back when you want an update.
5. Drop in a messy list whenever your brain is full. Come back on Sundays for a 10-minute reset. Check in quarterly and again at year-end.

**Start the retreat:** “Read everything listed in `AGENTS.md` and only the Context files I share. Give me the two itinerary options, then ask one question at a time. Help me review 2026 and choose up to three 2027 goals. Give me matching private Markdown and HTML after each chapter.”

**Sort my brain dump:** “Follow `AGENTS.md`. Read my latest Markdown if I have one. Sort my next unstructured note into the eight rooms. File what is clear, ask me about the biggest gap and give me both updated files. Nothing gets sent, bought, booked or canceled.”

**Do a Sunday reset:** “Use `templates/05-weekly-reset.md`. Read the next week's Google Calendar and relevant Gmail only if my tool already has read-only access and I approve. Otherwise ask me for a short manual summary. Show draft suggestions only.”

## The holidays and December 30

- **During the holidays:** Try the [short holiday interview](templates/06-holiday-interview.md). Take one win, one real want and a picture of a day you'd like to live into the new year. No full retreat or goal plan required.
- **December 30:** Bring your brief or short note to [The Hot Girl Loop](templates/07-hot-girl-loop.md). Keep the finished work private.

## The eight rooms

| Room | What's inside |
| --- | --- |
| Vision & 2027 Goals | Life Wheel, vision board and the Big Three |
| Weekly Plan | Priorities, deadlines, calendar drafts and to-dos |
| Brain Dump Sorter | Clear items routed, open items flagged |
| People & Birthdays | Important dates, gift ideas and follow-ups |
| Self-Care | Care tasks, rest and repeatable routines |
| Money | Spending reminders, subscriptions and decisions |
| Home & Meals | Groceries, meals and household tasks |
| Vault | Non-secret references worth remembering |

The Vault is not a password manager. No raw passwords, SSNs or credit card numbers. Keep your filled files out of GitHub. The agent never auto-sends messages, spends money, deletes files or changes live sites. Google Calendar and Gmail are optional and read-only. There's a manual fallback for either.

## Open your dashboard offline

1. **Save the file.** In your private chat, download the generated dashboard as `dashboard.html` to your device. If the AI provides code instead of a file, ask it for a downloadable HTML file or save the code in a plain-text editor with the `.html` extension, not `.txt`. To try the blank version, download [the dashboard source](templates/04-dashboard.html) using GitHub's download button. GitHub's file view and Raw view show code, not the dashboard.
2. **Open the saved file.** On Mac or Windows, double-click `dashboard.html` or right-click and open it with your browser. On iPhone, find the file in **Files** and use **Share** to open it in Safari if offered; on Android, find it in **Files** and select a browser. Some iPhone previews show static content or source instead of running filters. If so, use the Markdown export in Files or open the HTML on a desktop browser. No new account needed.

Keep filled HTML and [Markdown](templates/03-life-hub-data.md) offline in your Context folder. Never upload personal exports to GitHub Pages, a public preview service or any other public host.

## Local verification for reviewers

From the repo root, with a populated private terms file outside the repository:

```sh
python3 -m unittest discover
python3 -m unittest discover -s tests -v
python3 scripts/origin_audit.py . --terms-file /path/outside/repo/terms.txt
python3 scripts/validate_hub.py templates/04-dashboard.html
```

The validator also accepts filled HTML or JSON. It flags common sensitive patterns without printing their values. It is a last check, not a reason to paste secrets into any AI.

To reproduce the draft sorter locally, create a private folder outside the repo and save a synthetic note in a text file. Run `python3 scripts/sort_brain_dump.py /path/to/note.txt /path/to/private-folder`. This optional keyword-based tool needs no AI account. Ambiguous notes stay in Brain Dump Sorter. It creates two review files and never acts on the notes.
