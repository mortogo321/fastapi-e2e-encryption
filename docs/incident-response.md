# A national ID in the logs

Before the API writes a line to its log, it hides every number with 13 or more digits
([logs.py](../api/app/logs.py)), because it could be a Thai national ID. This does not help if
another program writes the ID, for example a proxy, or if the ID looks different, for example with
dots between the digits. This is what to do if one gets into a log.

## In the first hours

1. **Stop it.** Go back to the last version without the mistake, or fix it.
2. **Lock the logs.** Only the people who work on the problem may open them. This includes all
   copies, like backups, exports, tickets and chat messages.
3. **Find out what happened.** Since when, how many people are affected, where the lines went, and
   who has read them. Write down times and numbers, but never the IDs.
4. **Tell the people who have to know.** See below. The time runs from the moment when you know
   about the leak, not from the moment when you have all the answers.
5. **Delete the lines,** once nobody needs them for these answers. Many log services cannot delete
   a single line. Then delete everything from that time.

The keys can stay the same, because an ID says nothing about them. Only if the log also contains a
key, [change that one](../README.md#change-a-key).

## Who has to know

This is a summary and not legal advice, so first ask the person who is responsible for data
protection.

| | Thailand (PDPA, section 37) | European Union (GDPR, articles 33 and 34) |
|---|---|---|
| The authority, within 72 hours | Unless a risk for the people is unlikely | Unless a risk for the people is unlikely |
| The people with these IDs, without delay | If the risk for them is high | If the risk for them is high |

## So that it does not happen again

- Add the text of the line to [test_logs.py](../api/tests/test_logs.py), but never with the real ID.
  Write `1234567890121` in the same way instead. Then change `logs.py` until the test passes.
- Write the `id` of the record to the log instead of the national ID.
- Let your log service send an alert for 13 digits in a row.
