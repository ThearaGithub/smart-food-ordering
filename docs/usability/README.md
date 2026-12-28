# Usability test - System Usability Scale

The rubric scores a usability test and an SUS score of **85 or above**. This kit
is the instrument, the protocol and the scoring; **no participants have been run
yet**, so there is no score to report. Do not quote a number until the table
below is filled from real sessions.

## Participants

Target 8 (SUS is stable from about 8 respondents). Recruit outside the group -
classmates from other groups are fine, group members are not.

## Protocol (10–12 minutes per person, one at a time)

1. Open the ordering app at `<UAT_URL>/menu` on the participant's own phone or the demo laptop (the `/` page is the static storefront, not the app under test).
2. Read the task sheet aloud - no explanation of the UI, no pointing.
3. Say nothing while they work. Note where they hesitate, in the table.
4. Print one set of `forms/Group06_SUS_forms.docx` per participant (briefing,
   ten statements, facilitator sheet) - regenerate with
   `python scripts/make_usability_forms.py`. After the three tasks, hand over the ten SUS statements (Google Form version
   of `sus-questions.md`, or paper) and let them answer alone.
5. Ask the two follow-up questions and write the answers down.

### Tasks

1. "Find a spicy dish and add it to your cart."
2. "You want about 1,500 calories today. Check whether this order fits."
3. "Place the order and tell me the total you paid."

Success is measured only by the outcome (cart contains a spicy dish, the calorie
figure is compared with 1,500, an order number exists) - not by how they got there.

## Recording

`responses.csv` has one row per participant: `participant,q1..q10`, answers on the
1–5 scale (1 = strongly disagree, 5 = strongly agree) in the statement order of
`sus-questions.md`.

```bash
python scripts/sus_score.py docs/usability/responses.csv
```

The script applies the standard SUS formula (odd items `answer − 1`, even items
`5 − answer`, sum × 2.5) and prints each participant's score plus mean and SD.

| Participant | Date | Device | Score | Tasks completed | Where they hesitated |
|---|---|---|---|---|---|
| - | - | - | - | - | not run yet |

## Result

Not measured. The score goes in `docs/report-ch4.md` §4.4 once the sessions are
done; if the mean lands below 85, the fix list goes there too, not in a footnote.
