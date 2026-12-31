# Release: whoever stands still sees a sharp picture

- Kind: fix
- Reason: on the operator's iPhone the office was drawn at a third of the screen's sharpness, and the writing on the CEO's screen was blurred
- Tests: run 52954536443 on 7553672

| Role | Commit | Verdict | Date |
|---|---|---|---|
| performance-tester | 7553672 | pass | 2026-12-31 |
| mobile-tester | 7553672 | pass | 2026-12-31 |
| accessibility-and-privacy | 7553672 | pass | 2026-12-31 |
| qa-tester | 7553672 | pass | 2026-12-31 |

**What changed**

1. At rest the scene has all the pixels of the screen: up to 3 for one, above 2 only while the whole picture stays under 4.5 million pixels.
2. While the view moves it is drawn smaller only where that is really slow, and larger again when it is quick. Before, an average above 33 ms over 60 moving pictures lowered it for good, the first seconds and every long gap included.
3. The smaller picture has smoothed edges. On a screen with 2 pixels for one and more the wall's texture and the names are finer.
4. Whatever moved, two more pictures follow the resting one, as a rule in one place. WebKit shows the last picture late: after a turn, after a press on the CEO's screen, and here after a movement the office had been empty, old or blurred for some seconds.

**Blocked and corrected (b2c01c6).** On 273f230 the mobile tester saw the blurred picture stay for 0.8 to 4.7 seconds after a movement, in WebKit, 6 of 6 times. The full run on that commit (52935863843) does not count for this one.

**Blocked again and corrected (765bb88).** The rule of point 4 first held up the still picture that covers a change of place: it waited for all movement to end and lay over the new view, the card of one person beside the place of another, for as long as anybody walked or a key was held (more than 20 seconds). Accessibility, the mobile tester and QA found it independently on 259bbb6. It counts three pictures of its own now. A look at the board that brings nothing new asks for one picture, as before this fix: a test's limit of two had been raised to three for it, and was put back.

**The touch on Android (259bbb6, run 52943039701, 16 of 17).** A journey compared a new press with the record of the one before it, because it did not wait for the new one. Now it waits for each touch, times it from Android's making it to the page's having it, and writes the times into the log. A touch that never comes, or takes more than 2 seconds, is a failure.

**A name used twice (e9765da, run 52948396739, 2 red of 18 parts).** The tests' own hook for a look at the board had the name of the one that says which look is on, and hid it. The page itself was right. The hook has a name of its own now.

**Where it came from.** The operator, on a real iPhone (2026-12-31, 10:49). What made the average so high on that phone is not known; it was not the low power mode. None of the emulated phones had shown it, because they had two pixels for one and their pictures were looked at made smaller; the mobile tester
looks at three for one now, at true size, and at the size of the drawing buffer.

**On Android:** run 52954536578 on 7553672, 17 of 17, first attempt. On e9765da (52948397469) the longest a touch waited was 47 ms; on the version before this one 18 ms (52946734627).

**Known:** how quick the full sharpness is on a real iPhone while walking is not known. Where it is too dear, it is lowered in motion only.

**By hand:** the comparison with the other project, 4 passed. One new test can be red by chance (a picture of the page's own every 5 seconds falls into its counting); its correction comes with the next version.

**Not checked:** a real iPhone, a real screen reader, real Windows high contrast and the private board from inside (the operator's standing decision of 2026-12-30, 15:21); a real Android phone (2026-12-31, 01:22).
