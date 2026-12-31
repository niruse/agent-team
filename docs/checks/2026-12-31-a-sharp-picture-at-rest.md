# Release: whoever stands still sees a sharp picture

- Kind: fix
- Reason: on the operator's iPhone the office was drawn at a third of the screen's sharpness, and the writing on the CEO's screen was blurred
- Tests:

| Role | Commit | Verdict | Date |
|---|---|---|---|

**What changed**

1. At rest the scene has all the pixels of the screen: up to 3 for one, above 2 only while the whole picture stays under 4.5 million pixels.
2. While the view moves it is drawn smaller only where that is really slow, and larger again when it is quick. Before, an average above 33 ms over 60 moving pictures lowered it for good, the first seconds and every long gap included.
3. The smaller picture has smoothed edges. On a screen with 2 pixels for one and more the wall's texture and the names are finer.
4. Whatever moved, two more pictures follow the resting one, as a rule in one place. WebKit shows the last picture late: after a turn, after a press on the CEO's screen, and here after a movement the office had been empty, old or blurred for some seconds.

**Blocked and corrected (b2c01c6).** On 273f230 the mobile tester saw the blurred picture stay for 0.8 to 4.7 seconds after a movement, in WebKit, 6 of 6 times. The full run on that commit (52935863843) does not count for this one.

**Where it came from.** The operator, on a real iPhone (2026-12-31, 10:49). What made the average so high on that phone is not known; it was not the low power mode. None of the emulated phones had shown it, because they had two pixels for one and their pictures were looked at made smaller; the mobile tester
looks at three for one now, at true size, and at the size of the drawing buffer.

**On Android:** run … on …

**Known:** how quick the full sharpness is on a real iPhone while walking is not known. Where it is too dear, it is lowered in motion only.

**Not checked:** a real iPhone, a real screen reader, real Windows high contrast and the private board from inside (the operator's standing decision of 2026-12-30, 15:21); a real Android phone (2026-12-31, 01:22).
