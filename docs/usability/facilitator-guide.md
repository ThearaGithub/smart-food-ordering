# SUS session - facilitator guide

For whoever runs the eight sessions. The protocol is in `README.md`; this file is
the part that is read aloud and the part that is easy to get wrong.

Time: **10–12 minutes per participant**. Two people make it easier - a facilitator
who reads and a note-taker who writes.

## Before each session

- [ ] Laptop charged, UAT awake (open the URL once, wait for the menu)
- [ ] Phone available if the participant prefers it (the layout is responsive)
- [ ] `sus-questions.md` or the equivalent form open, one per participant
- [ ] A blank row prepared in `responses.csv`: `participant,q1,q2,...,q10`
- [ ] Timer ready; you are not allowed to help for the first 3 minutes of a task
- [ ] The participant has not seen the app before, and is **not** a group member

## Read this aloud, exactly

> "Thanks for helping. I'm testing the app, not you - there are no wrong answers.
> You'll do three short tasks on this food ordering site, then answer ten questions
> about how it felt. I can't answer questions about the interface during the tasks,
> because I need to see how it reads to someone new. Please think aloud if it's
> comfortable. It takes about ten minutes. Nothing you do is recorded against your
> name except a participant number, and you can stop at any point."

Then open the ordering app at `<UAT_URL>/menu` and start the timer.

## The three tasks

Say each one, then **stop talking**.

1. "Find a spicy dish and add it to your cart."
2. "You want about 1,500 calories today. Check whether this order fits."
3. "Place the order and tell me the total you paid."

Success is the **outcome**, not the route:

| Task | Passes when |
|---|---|
| 1 | the cart contains a dish whose tags include `spicy` |
| 2 | the participant changes the target to 1500 and reads out a remaining/over figure |
| 3 | an order page exists and they can say the total |

## What you may and may not do

**May:** repeat the task wording once, answer "how long will this take", stop the
session on request.

**May not:** point at the screen, name a button, say "it's under the picture", or
explain the calorie target. If they are stuck for 3 minutes, mark the task failed,
move on and write down exactly where they stopped - that sentence is the useful
data.

While they work, write down **only what you see**, in their words where possible:
what they said, where the pointer went, what they re-read. Not your interpretation.

## Afterwards

Hand over the ten statements (paper or form). They answer **alone**. Do not read
their answers in front of them.

Then ask, and write the answers verbatim:

1. "What was the most confusing moment?"
2. "If you could change one thing, what would it be?"

## Recording

Append one row per participant to `responses.csv` - answers on the 1–5 scale
(1 = strongly disagree … 5 = strongly agree) in the order of `sus-questions.md`.
Then add the line to the table in `README.md`:

```
| P01 | 2026-12-09 | Pixel 8 | 87.5 | 3/3 | looked for calories on the banner |
```

Score after each session so a broken row is caught immediately:

```bash
python scripts/sus_score.py docs/usability/responses.csv
```

The script prints each participant's score plus mean and SD. **Do not** report the
mean before eight valid rows exist, and never edit a row after the fact.

## Pitfalls that invalidate a session

- **A group member as participant** - they know the UI; the score becomes a
  courtesy score.
- **Explaining the interface** - turns a usability test into a tutorial.
- **Leading the SUS** - reading the statements aloud invites them to agree; hand
  over the paper/form and stay quiet.
- **Missing answers** - a blank item cannot be scored; ask them to complete it
  before they leave.
- **Same person twice** - that is one participant, not two.

## How to read the result

SUS scores are not percentages. Reference points: ~68 is average across the
instruments in the literature, 85+ is "excellent" in the adjective scale used by
Bangor et al. (2008), and the rubric asks for 85.

If the mean lands below 85, do not bury it: put the number and the top hesitation
patterns in `docs/report-ch4.md` §4.4, and turn them into a short, prioritised fix
list. A measured 78 with a clear fix list scores better than an unmeasured claim of
90.
