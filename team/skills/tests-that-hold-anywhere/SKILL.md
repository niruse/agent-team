---
name: tests-that-hold-anywhere
description: Use it when you write, repair or review an automated test, above all a browser test. How a test keeps its meaning on another machine, in other letters and at another speed, and how to know that it can fail.
---

# Tests that hold anywhere

Fourteen tests passed on one machine and failed on another. The page was right on both; the tests asked for the wrong thing.

1. **Ask for what matters to the visitor,** not for the number you happened to measure. "Every button can be reached
   and is whole", not "the button is at 312 px". Where a number is needed, say in the test why it is that one.
2. **Other machines have other letters,** often wider. Run what depends on the length of a text in the machine's own
   letters and in wide ones, **both before the push**: in this repository, once without `LETTERS` and once with
   `LETTERS="DejaVu Sans"`. A new test of a layout has both built in. If the wide font is not installed the test must
   fail; quietly using another one proves nothing.
3. **Prove that the test can fail.** Put the fault back, see it red, take the fault out, see it green (rule 17). Write
   in the report that you did.
4. **Count at the server.** What the page tells about its own requests is not complete. A test about sending, fetching or
   logging reads what arrived.
5. **Do not wait for a time, wait for a state.** Where time itself is tested, give the page a clock you control. No
   test depends on the hour of the day.
6. **A test that passes at the second try is a finding,** not a pass. Look for the reason; do not repeat it until it is green.
7. **Use a touch where a finger is meant,** and a key where a key is meant. A click by script goes through what covers the button.
8. **The rule does not mark its own work.** When the page works out a number, the test works it out again from what is
   on the screen.
9. **Never loosen a test to make it pass** before you can say why it failed. If the test was wrong, say so in the
   commit; if the page was wrong, repair the page.
10. **Test the first load, with each file late in turn.** Hold a stylesheet, a script or a picture back for a second or two and look
    at the page then. A script that reads colours or sizes from a stylesheet waits for it: engines differ in what runs first,
    and what is kept from the last visit hides the fault.

**Check before handing over:** can you name, for each new test, the fault it catches? Did you see it catch it? Did it run
in both engines (rule 14), and is what did not run written down as "not run"?
